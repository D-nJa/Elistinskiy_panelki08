"""TEMPORARY: which redraws after the return from the background bring the picture back?"""
import sys
import time

sys.path.insert(0, ".github")
from emulator_test import *

APP = '''
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.button import Button
draw = lambda *a: Window.canvas.ask_update()
class T(App):
    flips = 0
    def build(self):
        Window.bind(on_flip=self.count)
        self.b = Button(text="empty", background_normal="", background_color=(0x26/255, 0x37/255, 0x46/255, 1))
        return self.b
    def count(self, *a):
        self.flips += 1
        print("DIAG flip", self.flips, flush=True)
    def on_resume(self):
        print("DIAG resume", flush=True)
        %s
T().run()
'''
VARIANTS = {
    "one frame": "pass",
    "two frames": "Clock.schedule_once(lambda dt: Clock.schedule_once(draw, 0), 0)",
    "again in 0.5 s": "Clock.schedule_once(draw, .5)",
    "again in 2 s": "Clock.schedule_once(draw, 2)",
    "3 s of redrawing": "e = Clock.schedule_interval(draw, .1); Clock.schedule_once(lambda dt: e.cancel(), 3)",
    "changed text": "Clock.schedule_once(lambda dt: setattr(self.b, 'text', self.b.text + '!'), .5)",
}

if not install():
    print("NOT INSTALLED")
    sys.exit(1)
print("Android", adb("shell", "getprop", "ro.build.version.release").strip(), re.findall(r"primaryCpuAbi=\S+", adb("shell", "dumpsys", "package", PACKAGE)))
adb("shell", "settings", "put", "global", "hide_error_dialogs", "1")
launch()
print("the untouched game starts:", wait_buttons(lambda n: n >= 12, 240), flush=True)
for name, code in VARIANTS.items():
    open("/tmp/main.py", "w", encoding="utf-8").write(APP % code)
    adb("push", "/tmp/main.py", "/data/local/tmp/main.py")
    adb("shell", f"run-as {PACKAGE} sh -c 'cp /data/local/tmp/main.py files/app/main.py && rm -f files/app/main.pyc'")
    adb("shell", "am", "force-stop", PACKAGE)
    launch()
    started = wait_buttons(lambda n: n >= 1, 90)
    result = []
    for k in range(5):
        adb("logcat", "-c")
        adb("shell", "input", "keyevent", "KEYCODE_HOME")
        time.sleep(4)
        launch()
        time.sleep(6)
        image = screen()
        text = adb("logcat", "-d", "-s", "python:*", "SDL:*")
        after = text[text.rfind("DIAG resume"):] if "DIAG resume" in text else ""
        result.append(("ok" if boxes(image, BUTTON) else "BLACK" if image.getpixel((540, 1500)) == (0, 0, 0) else str(image.getpixel((540, 1500))))
                      + f" {after.count('DIAG flip')} frames" + ("" if "surfaceDestroyed" in text else " (surface kept)"))
    image.save(shots / f"{name.replace(' ', '-').replace('.', '')}.png")
    print(f"{name:18} started {started}: {result}", "CRASH" if crashed() else "", flush=True)
