"""TEMPORARY: the usual test, but with main.py from this commit put into an older debug APK."""
import os
import sys
import time

sys.path.insert(0, ".github")
import emulator_test as t

adb = t.adb
abi = os.environ.get("TEST_ABI")
print("Android", adb("shell", "getprop", "ro.build.version.release").strip(), adb("shell", "getprop", "ro.product.cpu.abilist").strip(), "forced ABI:", abi, flush=True)
if abi:
    for _ in range(12):
        answer = adb("install", "-r", "--abi", abi, str(t.apk))
        if "Success" in answer:
            break
        print(answer.strip()[-400:], flush=True)
        time.sleep(10)
else:
    t.install()
adb("shell", "settings", "put", "global", "hide_error_dialogs", "1")
adb("logcat", "-c")
t.launch()
started = t.wait_buttons(lambda n: n >= 12, 240)
print("the old game starts:", started, flush=True)
if started:
    adb("push", "main.py", "/data/local/tmp/main.py")
    print(adb("shell", "run-as " + t.PACKAGE + " sh -c 'cp /data/local/tmp/main.py files/app/main.py && rm -f files/app/main.pyc && ls -l files/app/main.py'"), flush=True)
    adb("shell", "am", "force-stop", t.PACKAGE)
    t.install = lambda: True
    t.main()
else:
    t.screen().save(t.shots / "failure.png")
    print(adb("logcat", "-d", "-s", "python:*", "ndk_translation:*", "AndroidRuntime:E", "DEBUG:F", "libc:F")[-9000:])
