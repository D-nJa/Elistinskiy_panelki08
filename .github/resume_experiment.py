"""TEMPORARY: which on_resume brings the picture back? Replaces main.py inside the installed debug app."""
import re, sys, time
sys.path.insert(0, ".github")
from emulator_test import *

HEAD = "    def on_stop(self):\n"
V = {
    "none": "",
    "once": "    def on_resume(self):\n        Window.canvas.ask_update()\n\n",
    "viewport": "    def on_resume(self):\n        from kivy.clock import Clock\n        Clock.schedule_once(lambda dt: Window.update_viewport(), 0)\n\n",
    "half-second-later": "    def on_resume(self):\n        from kivy.clock import Clock\n        Clock.schedule_once(lambda dt: Window.canvas.ask_update(), 0.5)\n\n",
    "series-2s": "    def on_resume(self):\n        from kivy.clock import Clock\n        redraw = Clock.schedule_interval(lambda dt: Window.canvas.ask_update(), 0.1)\n        Clock.schedule_once(lambda dt: redraw.cancel(), 2)\n\n",
}
source = open("main.py", encoding="utf-8").read()
assert source.count(HEAD) == 1
if not install():
    print("NOT INSTALLED"); print(adb("shell", "getprop", "ro.product.cpu.abilist")); sys.exit(1)
print("installed", re.findall(r"primaryCpuAbi=\S+", adb("shell", "dumpsys", "package", PACKAGE)), flush=True)
adb("logcat", "-c"); launch()
print("first start", wait_buttons(lambda n: n >= 12, 240), flush=True)
for name, code in V.items():
    open("/tmp/main.py", "w", encoding="utf-8").write(source.replace(HEAD, code + HEAD))
    adb("push", "/tmp/main.py", "/data/local/tmp/main.py")
    print(name, "|", adb("shell", "run-as " + PACKAGE + " sh -c 'cp /data/local/tmp/main.py files/app/main.py && rm -f files/app/main.pyc && ls files/app | grep main | tr \"\\n\" \" \"'").strip(), end=" | ")
    adb("shell", "am", "force-stop", PACKAGE); adb("logcat", "-c"); launch()
    ok = wait_buttons(lambda n: n >= 12, 120); res = []
    for k in range(8):
        adb("shell", "input", "keyevent", "KEYCODE_HOME" if k % 2 else "KEYCODE_BACK"); time.sleep(2 + k % 3)
        launch(); time.sleep(4)
        n = len(boxes(screen(), BUTTON)); res.append(n)
        if n < 12 and name == "none" and k < 2:
            adb("shell", "input", "tap", "300", "300"); time.sleep(2); res.append("tap->%d" % len(boxes(screen(), BUTTON)))
    print("start", ok, res, "crash" if crashed() else "", flush=True)
