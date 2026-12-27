"""Живые окна и фонари на сцене: где в кадре горит свет.

Сцена — нарисованная Элиста. Чтобы город дышал, поверх картинки зажигаются и
гаснут окна. Координаты этих окон не выдуманы вручную: скрипт находит тёплые
яркие пятна в самой картинке (это и есть светящиеся окна и фонари) и складывает
их в `pictures/windows.json`. Игра читает готовый JSON и ничего не сканирует —
телефону это ни к чему.

Пересобрать координаты (нужен Pillow и scipy, только на компьютере):

    python windows.py

Без картинок и без Pillow файл тоже читается: `load()` пустой — просто нет
живых окон, сцена остаётся сцена.
"""
import json
import random
from pathlib import Path

FOLDER = Path(__file__).with_name("pictures")
FILE = FOLDER / "windows.json"
SCENES = ("scene_day.jpg", "scene_evening.jpg", "scene_night.jpg")
WARM_RED, WARM_BLUE, WARM_GREEN = 140, 45, 85   # тёплое пятно: r высокий, b далеко ниже
MIN_AREA = 5                                    # меньше — это блик, а не окно
BIG = 0.035                                     # больше — это прожектор на хуруле, а не окно
MAX_SPOTS = 60


def load(path=None):
    """Окна из JSON: {"scene_day.jpg": [[x, y, size], ...], ...} в долях кадра."""
    path = Path(path) if path else FILE
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    spots = {}
    for name, values in (raw or {}).items():
        clean = []
        for item in values or []:
            try:
                x, y, size = (float(value) for value in item)
            except (TypeError, ValueError):
                continue
            if 0.0 <= x <= 1.0 and 0.0 <= y <= 0.0 + 1.0:
                clean.append((x, y, max(0.004, min(0.05, size))))
        if clean:
            spots[name] = clean
    return spots


# Где окно может быть, а где нет: у самого края кадра свет обрезался бы
# наполовину, а внизу кадра — это уже фонари и сугробы, а не окна панелек.
EDGE, GROUND, SMALLEST = 0.05, 0.68, 0.007


def fits(x, y, size):
    """Годится ли пятно в живые окна: не у края, не на земле, не пылинка."""
    return EDGE < x < 1.0 - EDGE and y < GROUND and size >= SMALLEST


def pick(spots, scene, count, rng=None):
    """Какие окна сейчас мигают: не больше count штук, вперемешку по всему кадру."""
    rng = rng or random.Random(7)
    values = [spot for spot in ((spots or {}).get(scene) or []) if fits(*spot)]
    if not values:
        return []
    rng.shuffle(values)
    return values[:max(0, count)]


def scan(path=None, folder=None):
    """Найти тёплые пятна на картинках сцены и записать pictures/windows.json."""
    from PIL import Image
    from scipy import ndimage

    folder = Path(folder) if folder else FOLDER
    gathered = {}
    for name in SCENES:
        source = Path(folder) / name
        if not source.exists():
            continue
        small = Image.open(source).convert("RGB")
        small = small.resize((small.width // 4, small.height // 4), Image.LANCZOS)
        width, height = small.size
        pixels = small.load()
        mask = [[False] * width for _ in range(height)]
        for y in range(height):
            for x in range(width):
                red, green, blue = pixels[x, y]
                if red >= WARM_RED and red - blue >= WARM_BLUE and green >= WARM_GREEN:
                    mask[y][x] = True
        labels, count = ndimage.label(mask)
        if not count:
            continue
        boxes = ndimage.find_objects(labels)
        spots = []
        for index, box in enumerate(boxes, start=1):
            if box is None:
                continue
            rows, cols = box
            area = int((labels[box] == index).sum())
            if area < MIN_AREA:
                continue
            size = max(rows.stop - rows.start, cols.stop - cols.start) / float(width)
            if size > BIG:
                continue
            spots.append((round((cols.start + cols.stop) / 2 / width, 4),
                          round((rows.start + rows.stop) / 2 / height, 4),
                          round(min(0.05, max(0.006, size * 0.8)), 4)))
        spots.sort(key=lambda item: (item[1], item[0]))
        gathered[name] = spots[:MAX_SPOTS]
    Path(path or FILE).write_text(json.dumps(gathered, ensure_ascii=False), encoding="utf-8")
    return gathered


if __name__ == "__main__":
    found = scan()
    for scene, values in found.items():
        print(f"{scene}: {len(values)} окон")
