"""TEMPORARY: what happens to the picture after the return from the background?

Replaces main.py inside the installed debug app: the game itself and an empty Kivy app, both with diagnostics."""
import re
import subprocess
import sys
import time

sys.path.insert(0, ".github")
from emulator_test import *

DIAG = '''
import ctypes as _c, os as _o, sys as _s, threading as _t, time as _tm, traceback as _tb
def _diag():
    from kivy.clock import Clock
    from kivy.core.window import Window
    from kivy.graphics.opengl import glGetError, glReadPixels, glIsProgram, glIsTexture
    main = _t.get_ident(); n = {"tick": 0, "draw": 0}; last = [0]
    sdl, egl = _c.CDLL("libSDL2.so"), _c.CDLL("libEGL.so")
    sdl.SDL_GetError.restype = _c.c_char_p
    for f in (sdl.SDL_GL_GetCurrentWindow, sdl.SDL_GL_GetCurrentContext, egl.eglGetCurrentContext, egl.eglGetCurrentSurface, egl.eglGetCurrentDisplay):
        f.restype = _c.c_void_p
    def say(*a): print("DIAG", "%.2f" % (_tm.time() % 1000), *a, flush=True)
    def state():
        d, s, v, w = egl.eglGetCurrentDisplay(), egl.eglGetCurrentSurface(0x3059), _c.c_int(-1), _c.c_int(-1)
        if d and s:
            egl.eglQuerySurface(_c.c_void_p(d), _c.c_void_p(s), 0x3057, _c.byref(w)); egl.eglQuerySurface(_c.c_void_p(d), _c.c_void_p(s), 0x3056, _c.byref(v))
        return "ctx=%s sdlctx=%s surf=%s %sx%s egl=%x sdlerr=%s" % (hex(egl.eglGetCurrentContext() or 0), hex(sdl.SDL_GL_GetCurrentContext() or 0), hex(s or 0), w.value, v.value, egl.eglGetError(), sdl.SDL_GetError())
    def tick(dt):
        n["tick"] += 1
        if _tm.time() - last[0] > 1:
            last[0] = _tm.time(); say("tick", n, "win", Window.size, "pause", Window._pause_loop, state())
    def flip(*a):
        n["draw"] += 1
        if n["draw"] < 4 or _tm.time() - flip.t > .7:
            flip.t = _tm.time(); e = glGetError()
            px = [tuple(glReadPixels(int(Window.width * x), int(Window.height * y), 1, 1, 0x1908, 0x1401))[:3] for x, y in ((.5, .06), (.2, .45), (.5, .3))]
            say("flip", n["draw"], "glerr", hex(e), hex(glGetError()), "pixels", px)
    flip.t = 0
    old = Window._event_filter
    def filt(action, *a):
        say("filter", action, a, "thread", "main" if _t.get_ident() == main else "OTHER", state() if _t.get_ident() == main else "")
        r = old(action, *a); say("filter done", action); return r
    Window._win.set_event_filter(filt)
    Clock.schedule_interval(tick, 0); Window.bind(on_flip=flip)
    for e in ("on_restore", "on_minimize", "on_show", "on_hide", "on_resize"):
        Window.bind(**{e: lambda *a, e=e: say(e, a[1:])})
    def watch():
        seen = -1
        while True:
            _tm.sleep(1)
            if n["tick"] == seen:
                f = _s._current_frames().get(main)
                say("STILL", n, " < ".join("%s:%s:%s" % (_o.path.basename(x.filename), x.lineno, x.name) for x in reversed(_tb.extract_stack(f)[-5:])))
            seen = n["tick"]
    _t.Thread(target=watch, daemon=True).start()
'''
EMPTY = DIAG + '''
from kivy.app import App
from kivy.uix.button import Button
class T(App):
    def build(self):
        return Button(text="empty", background_normal="", background_color=(0x26/255, 0x37/255, 0x46/255, 1))
    def on_start(self): _diag()
T().run()
'''
game = open("main.py", encoding="utf-8").read()
HEAD = "    def on_stop(self):\n"
assert game.count(HEAD) == 1
GAME = DIAG + game.replace(HEAD, "    def on_start(self): _diag()\n\n" + HEAD)

print(subprocess.run("$ANDROID_HOME/emulator/emulator -version | head -1; ps ax | grep -o 'qemu-system.*' | head -1 | cut -c1-600; adb shell getprop ro.product.cpu.abilist; adb shell getprop ro.hardware.egl; adb shell getprop debug.hwui.renderer",
                     shell=True, capture_output=True, text=True).stdout, flush=True)
if not install():
    print("NOT INSTALLED")
    sys.exit(1)
adb("logcat", "-G", "16M")
adb("logcat", "-c")
launch()
print("first start of the untouched game:", wait_buttons(lambda n: n >= 12, 240), flush=True)

for name, code, need in (("GAME", GAME, 12), ("EMPTY", EMPTY, 1)):
    open("/tmp/main.py", "w", encoding="utf-8").write(code)
    adb("push", "/tmp/main.py", "/data/local/tmp/main.py")
    adb("shell", f"run-as {PACKAGE} sh -c 'cp /data/local/tmp/main.py files/app/main.py && rm -f files/app/main.pyc'")
    adb("shell", "am", "force-stop", PACKAGE)
    adb("logcat", "-c")
    launch()
    started = wait_buttons(lambda n: n >= need, 120)
    time.sleep(3)
    result, logs = [], []
    for k in range(6):
        adb("logcat", "-c")
        adb("shell", "input", "keyevent", "KEYCODE_HOME")
        time.sleep(4)
        launch()
        time.sleep(6)
        image = screen()
        n = len(boxes(image, BUTTON))
        result.append(n)
        if k < 2:
            image.save(shots / f"{name}-{k}.png")
            pid = adb("shell", "pidof", PACKAGE).strip()
            text = adb("logcat", "-d", "-v", "time", f"--pid={pid}") if pid else adb("logcat", "-d", "-v", "time")
            logs.append((k, n, [line[6:300] for line in text.splitlines() if not re.search(r"extracting|Accessing hidden|nativeloader|ziparchive", line)]))
    print(f"##### {name}: started {started}, buttons after each return {result}", "CRASH" if crashed() else "", flush=True)
    for k, n, lines in logs:
        print(f"===== {name}, return {k}: {n} buttons, {len(lines)} lines")
        print("\n".join(lines[:110]), flush=True)
    print("layers:", adb("shell", "dumpsys SurfaceFlinger --list | grep -i panelki")[:800], flush=True)
