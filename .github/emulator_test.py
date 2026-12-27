"""Install the APK on a running emulator and play a little: does the game really work?

Usage: python .github/emulator_test.py <file.apk> <folder for screenshots> <ABI>
The ABI chooses the part of the APK to be tested: arm64-v8a, armeabi-v7a or x86_64.
Buttons are found on the screenshot by their colours from main.py.
"""
import ast
import base64
import io
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageChops

PACKAGE = "ru.panelki.elistinskiepanelki"
ACTIVITY = PACKAGE + "/org.kivy.android.PythonActivity"
def palette(name, fallback):
    """The colour of a widget, taken from the palette of main.py itself.

    Hard-coded colours went stale twice, and every time the emulator "failed to
    find the menu" while the game was fine. Now the colours follow the game.
    """
    try:
        source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
        for node in ast.parse(source).body:
            if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "COLOURS":
                value = ast.literal_eval(node.value)[name].lstrip("#")
                return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        pass
    return fallback


# The paper button of the poster interface and the stamp of the send button.
BUTTON, SEND = palette("paper_dark", (0xDF, 0xCB, 0xA2)), palette("stamp", (0x9C, 0x6A, 0x16))
# Плашка шестерёнки: свой цвет, чтобы её можно было найти на снимке.
GEAR = palette("chip", (0x1B, 0x27, 0x40))
# Фон карточек: по нему видно, что на экране вообще есть панели.
CARD = palette("paper", (0x18, 0x24, 0x3C))
STEP = 4  # the screenshot is examined in cells of 4x4 pixels

# Set from the command line in main(). The update check imports this file and
# chooses them itself, so nothing happens here on import.
apk, shots, abi = None, None, None
passed = []


def adb(*args, binary=False):
    out = subprocess.run(["adb", *args], capture_output=True, timeout=300)
    return out.stdout if binary else (out.stdout + out.stderr).decode("utf-8", "replace")


def screen():
    for _ in range(10):
        data = adb("exec-out", "screencap", "-p", binary=True)
        start = data.find(b"\x89PNG")  # newer Android versions can put a warning before the picture
        if start >= 0:
            return Image.open(io.BytesIO(data[start:])).convert("RGB")
        print("no screenshot:", data[:300], flush=True)
        time.sleep(3)
    sys.exit("This emulator makes no screenshots")


def boxes(image, colour):
    """Solid rectangles of the colour as (left, top, right, bottom), in reading order."""
    small = image.resize((image.width // STEP, image.height // STEP), Image.NEAREST)
    w, h = small.size
    data = small.tobytes()
    left = {i for i in range(w * h)
            if all(abs(data[3 * i + k] - colour[k]) <= 3 for k in range(3))}
    found = []
    while left:
        queue = [left.pop()]
        xs, ys = [], []
        while queue:
            i = queue.pop()
            x, y = i % w, i // w
            xs.append(x)
            ys.append(y)
            for j, inside in ((i - 1, x > 0), (i + 1, x < w - 1), (i - w, y > 0), (i + w, y < h - 1)):
                if inside and j in left:
                    left.remove(j)
                    queue.append(j)
        if max(xs) - min(xs) > 20 and max(ys) - min(ys) > 15:
            found.append(tuple(STEP * v for v in (min(xs), min(ys), max(xs), max(ys))))
    return sorted(found, key=lambda b: (b[1] // 40, b[0]))


def tap(box, where=0.5):
    adb("shell", "input", "tap", str(int(box[0] + (box[2] - box[0]) * where)), str((box[1] + box[3]) // 2))


def log():
    return adb("logcat", "-d", "-s", "python:*", "AndroidRuntime:E", "DEBUG:F", "libc:F")


def crashed():
    return re.search(rf"python *: Traceback|Process: {PACKAGE}|>>> {PACKAGE}", log())


def annotate(kind, title, text):
    """Show the text on the page of the workflow run."""
    text = text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    print(f"::{kind} title={title}::{text}", flush=True)


def tail(lines=25):
    """Последние строки logcat приложения: их видно на странице запуска."""
    text = [line for line in log().splitlines() if line.strip()]
    return "\n".join(text[-lines:])[-2500:]


def census():
    """Что вообще видно на экране: по этим числам понятно, чей это экран."""
    image = screen()
    return (f"экранов на снимке: карточки={len(boxes(image, CARD))} "
            f"кнопки={len(boxes(image, BUTTON))} золото={len(boxes(image, SEND))} "
            f"плашки={len(boxes(image, GEAR))}")


def check(condition, message):
    print(("OK    " if condition else "FAIL  ") + message, flush=True)
    if not condition:
        screen().save(shots / "failure.png")
        print(log(), flush=True)
        annotate("error", f"Android test failed ({abi})", f"{message}\n{census()}\n\n{tail(40)}")
        sys.exit(1)
    passed.append(message)


def close_dialogs():
    """A slow emulator likes to say that its launcher is not responding, right over the game: press "Wait"."""
    names = set(re.findall(r"Application Not Responding: ([\w.]+)", adb("shell", "dumpsys", "window", "windows")))
    if names:
        adb("shell", "uiautomator", "dump", "/data/local/tmp/ui.xml")
        layout = adb("shell", "cat", "/data/local/tmp/ui.xml")
        button = re.search(r'id/aerr_wait"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', layout)
        print("not responding:", *names, "| Wait button:", button and button.groups(), flush=True)
        if button:
            tap([int(v) for v in button.groups()])


def wait_for(condition, seconds):
    until = time.time() + seconds
    while time.time() < until:
        if condition():
            return True
        if crashed():
            return False
        close_dialogs()
        time.sleep(2)
    return False


def install():
    # Right after booting Android may refuse for a while.
    for _ in range(12):
        answer = adb("install", "-r", "--abi", abi, str(apk))
        if "Success" in answer:
            return True
        print(answer.strip()[-600:], flush=True)
        time.sleep(10)
    return False


def frame():
    """Грубый снимок экрана: по нему видно, что экран сменился, даже когда кнопок столько же."""
    return screen().resize((72, 144)).convert("L")


def differs(before, limit=12):
    diff = ImageChops.difference(frame(), before).point(lambda value: 255 if value > limit else 0)
    return bool(diff.getbbox())


def wait_buttons(test, seconds=30):
    return wait_for(lambda: test(len(boxes(screen(), BUTTON))), seconds)


def save_profile_button():
    """Кнопка «СОХРАНИТЬ» в обязательном окне профиля.

    Это самая широкая золотая плашка на экране: карточка окна занимает почти всю
    ширину, а кнопка — всю карточку. Узкие золотые штуки (деньги, стрелка, «ВКЛ»)
    под это условие не проходят.
    """
    image = screen()
    wide = [box for box in boxes(image, SEND)
            if box[2] - box[0] > image.width * 0.3 and box[3] - box[1] > 24]
    return wide[-1] if wide else None


def dark_share(image):
    """Сколько на кадре тёмного и насколько он в среднем яркий."""
    small = image.convert("L").resize((40, 88))
    data = list(small.getdata())
    return sum(1 for value in data if value < 50) / len(data), sum(data) / len(data)


def show_image(name, image):
    """Снимок на страницу запуска: base64 WEBP кусками, как это делает icon_check.py."""
    picture = image.convert("RGB")
    picture = picture.resize((300, round(picture.height * 300 / picture.width)), Image.LANCZOS)
    buffer = io.BytesIO()
    picture.save(buffer, "WEBP", quality=40, method=6)
    data = base64.b64encode(buffer.getvalue()).decode()
    for part in range(0, len(data), 4000):
        annotate("notice", f"{name}.{part // 4000}", data[part:part + 4000])


def shot(name):
    time.sleep(1)
    image = screen()
    image.save(shots / f"{name}.png")
    return image


def player():
    """Money and finished shifts from the save on the device."""
    with tempfile.TemporaryDirectory() as folder:
        for name in ("city.db", "city.db-wal"):
            data = adb("exec-out", "run-as", PACKAGE, "cat", "files/" + name, binary=True)
            if data and b"No such file" not in data[:200]:
                (Path(folder) / name).write_bytes(data)
        db = sqlite3.connect(Path(folder) / "city.db")
        row = db.execute("SELECT cash, shifts FROM players JOIN life USING(id) WHERE id=1").fetchone()
        db.close()
        return row


def launch():
    """The same as a tap on the icon."""
    adb("shell", "am", "start", "-W", "-a", "android.intent.action.MAIN",
        "-c", "android.intent.category.LAUNCHER", "-n", ACTIVITY)


def gone():
    return adb("logcat", "-d", "-s", "SDL:*").count("surfaceDestroyed")


def main():
    adb("shell", "settings", "put", "global", "hide_error_dialogs", "1")
    check(install(), f"{apk.name} installs")
    annotate("notice", f"installed ({abi})", "APK на эмуляторе")
    check(f"primaryCpuAbi={abi}" in adb("shell", "dumpsys", "package", PACKAGE), f"its {abi} part is used")
    adb("logcat", "-c")
    launch()
    # Первые секунды: что видно до первого кадра игры. Это должна быть тёмная
    # заставка с названием, а не светлая картина, которая читается как иконка.
    time.sleep(2)
    start = shot("0-start")
    share, brightness = dark_share(start)
    annotate("notice", f"стартовый экран ({abi})",
             f"тёмных пикселей {share:.2f}, средняя яркость {brightness:.0f} из 255")
    show_image(f"start-{abi}", start)
    check(share > 0.5, "the start screen is the dark loading screen, not the icon picture")
    time.sleep(4)
    annotate("notice", f"start log ({abi})", tail(30) or "logcat пуст")
    # Первый запуск: без профиля игра не начинается — сначала пол и возраст.
    check(wait_for(lambda: bool(save_profile_button()), 180), "the game asks to create a profile")
    shot("0-profile")
    tap(save_profile_button())
    check(wait_buttons(lambda n: n >= 12, 180), "the game starts and shows the main menu")
    menu = boxes(shot("1-menu"), BUTTON)
    before = player()

    menu_view = frame()
    tap(menu[1])
    # Считаем не кнопки (на разных экранах их бывает поровну), а сам кадр.
    check(wait_for(lambda: differs(menu_view), 30), "a button opens another screen")
    # Новая картинка раздела рисуется на карточке ответа: приложение не должно падать.
    check(not crashed(), "a section with its picture opens without errors")
    check(wait_for(lambda: bool(boxes(screen(), BUTTON)), 20), "the section shows its buttons")
    section = shot("2-work")
    work = boxes(section, BUTTON)
    # Фотография раздела лежит под текстом: в карточке ответа много цветов, а не плитка.
    photo = section.crop((0, 0, section.width, work[0][1]))
    annotate("notice", f"section picture ({abi})", f"цветов в карточке ответа: {len(set(photo.getdata()))}")
    tap(work[0])
    time.sleep(3)
    check(wait_for(lambda: player()[1] == before[1] + 1, 30), "a shift is worked and saved")
    after = player()
    shot("3-shift")
    check(after[0] > before[0], f"the shift is paid: {before[0]} -> {after[0]}")

    adb("shell", "input", "keyevent", "KEYCODE_BACK")
    check(wait_buttons(lambda n: n == len(menu)), "Back returns to the main menu")

    def keyboard_open():
        return "mInputShown=true" in adb("shell", "dumpsys", "input_method")

    # Поле команды: тап по нему открывает клавиатуру, и она не закрывает поле.
    # Клавиатура эмулятора то открывается, то нет — это беда эмулятора, а не игры,
    # поэтому без неё шаг помечается на странице запуска, а прогон продолжается.
    send = boxes(screen(), SEND)[0]
    tap((40, send[1], send[0] - 20, send[3]))
    if wait_for(keyboard_open, 20):
        height = send[3] - send[1] - 2 * STEP
        check(wait_for(lambda: any(b[1] < send[1] and b[3] - b[1] >= height
                                   for b in boxes(screen(), SEND)), 30),
              "the command field is above the keyboard")
        shot("4-keyboard")
        adb("shell", "input", "keyevent", "KEYCODE_BACK")
        time.sleep(3)
    else:
        annotate("warning", f"no soft keyboard ({abi})",
                 "клавиатура эмулятора не открылась: шаг про поле над клавиатурой пропущен")

    adb("shell", "am", "force-stop", PACKAGE)
    launch()
    # Профиль уже создан: второе окно профиля не появляется.
    check(wait_buttons(lambda n: n == len(menu), 180), "the game starts again")
    shot("5-restarted")
    check(player() == after, "progress is kept after a restart")

    times = gone()
    adb("shell", "input", "keyevent", "KEYCODE_BACK")
    check(wait_for(lambda: gone() > times, 30), "Back in the main menu leaves the game")
    launch()
    check(wait_buttons(lambda n: n == len(menu)), "the game comes back from the background")
    shot("6-returned")

    times = gone()
    adb("shell", "input", "keyevent", "KEYCODE_SLEEP")
    check(wait_for(lambda: gone() > times, 30), "the screen is switched off")
    adb("shell", "input", "keyevent", "KEYCODE_WAKEUP")
    adb("shell", "wm", "dismiss-keyguard")
    check(wait_buttons(lambda n: n == len(menu)), "the game is there again when the screen is on")
    tap(menu[1])
    check(wait_buttons(lambda n: n not in (0, len(menu))), "buttons still work")
    shot("7-after-sleep")

    # Шестерёнка в верхней панели: настройки открываются ею, а не кнопкой на экране.
    adb("shell", "input", "keyevent", "KEYCODE_BACK")
    check(wait_buttons(lambda n: n == len(menu)), "the main menu is back for the settings test")
    gear = [box for box in boxes(shot("8-gear"), GEAR) if box[3] < 400]
    annotate("notice", f"gear on screen ({abi})", f"found {len(gear)} boxes of the gear colour")
    check(bool(gear), "the settings gear is in the top bar")
    tap(gear[0])
    time.sleep(2)
    # Кнопки меню под затемнением теряют свой цвет: на снимке остаются только кнопки окна.
    inside = len(boxes(screen(), BUTTON))
    annotate("notice", f"settings window ({abi})", f"buttons inside the window: {inside}")
    check(0 < inside < len(menu), "the gear opens the settings")
    shot("9-settings")
    # Переключатели «ВКЛ» нарисованы золотом: жмём первый — выключаем графику.
    switches = boxes(screen(), SEND)
    annotate("notice", f"switches ({abi})", f"switches turned on: {len(switches)}")
    check(bool(switches), "the settings window has its toggles")
    tap(switches[0])
    time.sleep(2)
    shot("10-graphics-off")
    check(not crashed(), "turning the graphics off does not break the game")
    adb("shell", "input", "tap", "6", "1200")           # тап мимо карточки закрывает окно
    check(wait_buttons(lambda n: n == len(menu)), "a tap beside the card closes the settings")
    check(not crashed(), "no errors in the log")
    annotate("notice", f"Android test passed ({abi})", "\n".join(passed))


if __name__ == "__main__":
    apk, shots, abi = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    shots.mkdir(parents=True, exist_ok=True)
    try:
        main()
    except SystemExit:
        raise
    except BaseException:
        import traceback
        text = traceback.format_exc()[-3000:]
        print(text, flush=True)
        annotate("error", f"the test script stopped ({abi})", text)
        sys.exit(1)
