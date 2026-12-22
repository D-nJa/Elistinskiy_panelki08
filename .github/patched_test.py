"""TEMPORARY: the usual test, but with main.py from this commit put into an older debug APK."""
import sys

sys.path.insert(0, ".github")
import emulator_test as t

adb = t.adb
prop = lambda name: adb("shell", "getprop", name).strip()
adb("shell", "settings", "put", "global", "hide_error_dialogs", "1")
adb("shell", "settings", "put", "secure", "show_ime_with_hard_keyboard", "1")


def host_screen():
    """A picture made by the emulator itself: on Android 17 screencap crashes."""
    import glob
    import tempfile
    from PIL import Image
    for _ in range(10):
        with tempfile.TemporaryDirectory() as folder:
            answer = adb("emu", "screenrecord", "screenshot", folder)
            t.time.sleep(1)
            files = glob.glob(folder + "/**/*", recursive=True)
            if files:
                return Image.open(files[0]).convert("RGB")
            print("no picture:", answer.strip()[:300], flush=True)
            t.time.sleep(2)
    sys.exit("no pictures")


if b"PNG" not in adb("exec-out", "screencap", "-p", binary=True)[:2000]:
    t.screen = host_screen
    print("pictures are made by the emulator:", t.screen().size, flush=True)
print("Android", prop("ro.build.version.release"), prop("ro.product.cpu.abilist"), "| page size", adb("shell", "getconf", "PAGE_SIZE").strip(), "| ABI", t.abi, flush=True)
t.install()
adb("logcat", "-c")
t.launch()
t.check(t.wait_buttons(lambda n: n >= 12, 240), "the old game starts")
adb("push", "main.py", "/data/local/tmp/main.py")
print(adb("shell", "run-as " + t.PACKAGE + " sh -c 'cp /data/local/tmp/main.py files/app/main.py && rm -f files/app/main.pyc && ls -l files/app/main.py'"), flush=True)
adb("shell", "am", "force-stop", t.PACKAGE)
t.install = lambda: True
if int(prop("ro.build.version.sdk")) < 30:
    # Android 7 keeps the surface while the screen is off, so look at the power state as well.
    surface = t.gone
    t.gone = lambda: surface() + ("mWakefulness=Asleep" in adb("shell", "dumpsys", "power"))
t.main()

# Typing on the on-screen keyboard, one letter after another, and its Enter key.
w, h = t.screen().size
key = lambda x, y: adb("shell", "input", "tap", str(int(w * x)), str(int(h * y)))
send = t.boxes(t.screen(), t.SEND)[0]
t.tap((40, send[1], send[0] - 20, send[3]))
t.wait_for(lambda: t.boxes(t.screen(), t.SEND) and t.boxes(t.screen(), t.SEND)[0][1] < send[1], 30)
for x in (0.055, 0.157, 0.255):
    key(x, 0.713)
    t.time.sleep(0.5)
t.time.sleep(2)
t.shot("8-typed")
key(0.92, 0.907)
t.time.sleep(3)
t.shot("9-entered")
adb("shell", "input", "keyevent", "KEYCODE_BACK")
t.time.sleep(3)
t.shot("A-back")
# Back while the keyboard is open must close only the keyboard.
send = t.boxes(t.screen(), t.SEND)[0]
t.tap((40, send[1], send[0] - 20, send[3]))
t.wait_for(lambda: t.boxes(t.screen(), t.SEND) and t.boxes(t.screen(), t.SEND)[0][1] < send[1], 30)
adb("shell", "input", "keyevent", "KEYCODE_BACK")
t.time.sleep(3)
t.shot("B-keyboard-closed")
print("typed; errors:", bool(t.crashed()))
