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
MOVING = DIAG + '''
from kivy.app import App
from kivy.clock import Clock
from kivy.uix.button import Button
class T(App):
    k = 0
    def build(self):
        self.b = Button(text="0", font_size="60sp", background_normal="", background_color=(0x26/255, 0x37/255, 0x46/255, 1))
        Clock.schedule_interval(self.step, .1)
        return self.b
    def step(self, dt): self.k += 1; self.b.text = str(self.k)
    def on_start(self): _diag()
T().run()
'''


def sh(command):
    return subprocess.run(command, shell=True, capture_output=True, text=True, errors="replace").stdout


def cut(text, n=230):
    return "\n".join(line[:n] for line in text.splitlines())


def crash_report():
    """Where exactly did the process die?"""
    print("--- app log before the crash")
    text = adb("logcat", "-d", "-v", "time", "-s", "python:*", "SDL:*", "PythonActivity:*", "ndk_translation:*", "libc:F", "linker:*", "DEBUG:*", "AndroidRuntime:E")
    print(cut("\n".join(l for l in text.splitlines() if "extracting" not in l)[-9000:]))
    adb("root")
    time.sleep(6)
    adb("wait-for-device")
    print("--- tombstones", adb("shell", "ls -la /data/tombstones"))
    tomb = adb("shell", "cat $(ls -t /data/tombstones/tombstone_* | grep -v pb | head -1)")
    print(cut(tomb[:7000]))
    maps = [l for l in tomb.splitlines() if re.search(r"\.so|--->", l) and "panelki" in l]
    print("--- maps\n" + cut("\n".join(maps[:80]), 200))
    objdump = sh("ls $ANDROID_NDK_LATEST_HOME/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-objdump $ANDROID_HOME/ndk/*/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-objdump | tail -1").strip()
    sh("mkdir -p /tmp/libs && cd /tmp/libs && unzip -qo $OLDPWD/apk/*.apk 'lib/*'")
    abi = "arm64-v8a" if "arm64-v8a" in adb("shell", "dumpsys package " + PACKAGE + " | grep primaryCpuAbi") else "x86_64"
    for pc, lib in re.findall(r"#\d\d pc ([0-9a-f]+)\s+\S*?(lib\w[\w.]*\.so)", tomb)[:6]:
        for f in sh(f"find /tmp/libs/lib/{abi} -name {lib}").split():
            print("--- code at", lib, pc)
            print(sh(f"{objdump} -d --start-address={int(pc, 16) - 32} --stop-address={int(pc, 16) + 16} {f} | tail -14"))
    if abi != "arm64-v8a":
        return
    print("--- instructions newer than ARMv8.0, by library")
    print(sh(f"""cd /tmp/libs/lib/arm64-v8a; for f in *.so; do echo "$f: $({objdump} -d --mattr=+v8.5a,+sve,+sve2,+sm4,+sha3,+sme $f | awk -F'\\t' '$3 ~ /^(ldadd|ldset|ldclr|ldeor|swp|cas|sdot|udot|sha512|eor3|bcax|rax1|sm3|sm4|smull2h|bfdot|ptrue|whilelo|cntb|ldapr|mrs)/ || $2 ~ /^(ldadd|ldset|ldclr|ldeor|swp|cas|sdot|udot|sha512|eor3|bcax|rax1|sm3|sm4|bfdot|ptrue|whilelo|cntb|ldapr|mrs)/ {{split($0,a,"\\t"); print a[2]=="" ? a[3] : a[2]}}' | sort | uniq -c | sort -rn | head -12 | tr '\\n' ' ')"; done"""))


print(sh("ps ax | grep -o 'qemu-system.*' | head -1 | cut -c1-300; adb shell getprop ro.product.cpu.abilist; adb shell getprop ro.build.version.release"), flush=True)
if not install():
    print("NOT INSTALLED")
    sys.exit(1)
adb("logcat", "-G", "16M")
adb("logcat", "-c")
launch()
started = wait_buttons(lambda n: n >= 12, 150)
print("first start of the untouched game:", started, "CRASH" if crashed() else "", flush=True)
if crashed():
    crash_report()
    sys.exit(1)

for name, code in (("EMPTY", EMPTY), ("MOVING", MOVING)):
    open("/tmp/main.py", "w", encoding="utf-8").write(code)
    adb("push", "/tmp/main.py", "/data/local/tmp/main.py")
    adb("shell", f"run-as {PACKAGE} sh -c 'cp /data/local/tmp/main.py files/app/main.py && rm -f files/app/main.pyc'")
    adb("shell", "am", "force-stop", PACKAGE)
    adb("logcat", "-c")
    launch()
    started = wait_buttons(lambda n: n >= 1, 120)
    time.sleep(8)
    dumps = [adb("shell", "dumpsys", "SurfaceFlinger")]
    screen().save(shots / f"{name}-start.png")
    result = []
    for k in range(3):
        adb("logcat", "-c")
        adb("shell", "input", "keyevent", "KEYCODE_HOME")
        time.sleep(5)
        launch()
        time.sleep(7)
        image = screen()
        result.append(len(boxes(image, BUTTON)))
        if k == 0:
            image.save(shots / f"{name}-return.png")
            dumps.append(adb("shell", "dumpsys", "SurfaceFlinger"))
            text = adb("logcat", "-d", "-v", "time")
    print(f"##### {name}: started {started}, buttons after each return {result}", "CRASH" if crashed() else "", flush=True)
    text = "\n".join(l[6:] for l in text.splitlines() if re.search(r"DIAG|SDL|PythonAct|BLAST|SurfaceFl|SurfaceView|BufferQueue|EGL|egl|HWComposer|SurfaceSync|gralloc|Gralloc|mapper|RenderEngine", l))
    print("--- log of the first return\n" + cut(text[:14000]))
    for title, dump in zip(("before", "after the return"), dumps):
        blocks = re.split(r"\n(?=\s*[+*] )|\n(?=RequestedLayerState|Layer \[)", dump)
        print(f"--- SurfaceFlinger {title}: {len(dump)} characters")
        print(cut("\n".join(b[:1500] for b in blocks if "SurfaceView" in b[:200])[:9000]))
        lines = dump.splitlines()
        near = [l for l in lines if re.search(r"SurfaceView|panelki", l)]
        print("--- all lines about the game\n" + cut("\n".join(near[:60]), 260), flush=True)
