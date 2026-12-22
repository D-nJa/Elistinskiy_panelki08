"""TEMPORARY: a newer build installed over an older one must keep the progress."""
import sys
from pathlib import Path

sys.path.insert(0, ".github")
import emulator_test as t

build = lambda: t.adb("shell", "run-as " + t.PACKAGE + " sh -c 'ls -l files/app/main.py* files/city.db; cat files/app/private.version files/private.version 2>/dev/null; head -c 0 /dev/null'").strip()
t.adb("shell", "settings", "put", "global", "hide_error_dialogs", "1")
t.check(t.install(), f"the older build installs: {t.apk.name}")
t.adb("logcat", "-c")
t.launch()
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
t.apk, t.abi = Path(sys.argv[4]), sys.argv[5]
t.check(t.install(), f"the newer build installs over it: {t.apk.name}")
t.check(f"primaryCpuAbi={t.abi}" in t.adb("shell", "dumpsys", "package", t.PACKAGE), f"its {t.abi} part is used")
t.launch()
t.check(t.wait_buttons(lambda n: n == len(menu), 240), "the newer build starts")
t.shot("2-newer")
print(build(), flush=True)
t.check(t.player() == after, f"progress is kept: {before} -> {after} -> {t.player()}")
t.annotate("notice", f"Android test passed ({t.abi})", "\n".join(t.passed))
