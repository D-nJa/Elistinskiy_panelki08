"""TEMPORARY: a newer build installed over an older one must keep the progress.

Usage: python .github/update_test.py <old.apk> <new.apk> <folder for screenshots> <ABI>
"""
import sys
from pathlib import Path

sys.path.insert(0, ".github")
import emulator_test as t

old, new, shots, abi = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
t.shots = Path(shots)
t.shots.mkdir(parents=True, exist_ok=True)
t.abi = abi


def build():
    return t.adb("shell", "run-as " + t.PACKAGE + " sh -c 'ls -l files/app/main.py* files/city.db'").strip()


def launch(apk):
    t.apk = apk
    t.check(t.install(), f"{apk.name} installs")
    t.check(f"primaryCpuAbi={abi}" in t.adb("shell", "dumpsys", "package", t.PACKAGE), f"its {abi} part is used")
    t.adb("logcat", "-c")
    t.launch()


t.adb("shell", "settings", "put", "global", "hide_error_dialogs", "1")
launch(old)
t.check(t.wait_buttons(lambda n: n >= 12, 240), "the older build starts")
menu = t.boxes(t.shot("1-older"), t.BUTTON)
before = t.player()
t.tap(menu[1])
t.check(t.wait_buttons(lambda n: n != len(menu)), "a button opens another screen")
t.tap(t.boxes(t.screen(), t.BUTTON)[0])
t.time.sleep(3)
t.check(t.wait_for(lambda: t.player()[1] == before[1] + 1, 30), "a shift is worked and saved")
after = t.player()
print(build(), flush=True)

launch(new)
t.check(t.wait_buttons(lambda n: n == len(menu), 240), "the newer build starts over it")
t.shot("2-newer")
print(build(), flush=True)
t.check(t.player() == after, f"progress is kept: {before} -> {after} -> {t.player()}")
t.check(not t.crashed(), "no errors in the log")
t.annotate("notice", f"Android test passed ({abi}, update)", "\n".join(t.passed))
