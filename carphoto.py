"""Фотографии машин: студийный кадр → прозрачный PNG для витрины магазина.

Исходники — сгенерированные фото машины на ровном малиновом фоне — лежат в
`art_src/` (папка вне репозитория, в .gitignore): в APK едут только готовые
480×256 PNG. Скрипт:

1. вырезает малиновый фон по цвету (только связные с краем области, чтобы внутри
   машины ничего не пропало);
2. гасит малиновый отблеск по кромке и мягко подчищает альфу;
3. ставит машину в кадр 480×256 так, чтобы колёса стояли на одной линии
   (`GROUND`), и добавляет мягкую тень под кузовом.

Запуск: `python3 carphoto.py` (все кадры из art_src) или `python3 carphoto.py 3 7`.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).parent
SOURCE = HERE / "art_src"
TARGET = HERE / "pictures"

W, H = 480, 256
GROUND = 202          # на этой линии стоят колёса
MAX_W, MAX_H = 456, 152
MAGENTA = 55          # насколько «малиновее» зелёного должен быть пиксель фона


def background(rgb):
    """Маска малинового фона: связные с краем кадра области, а не любой розовый пиксель."""
    from scipy import ndimage

    data = rgb.astype(np.int16)
    red, green, blue = data[..., 0], data[..., 1], data[..., 2]
    keyed = (((red + blue) // 2 - green) > MAGENTA) & (red > 110) & (blue > 110)
    labels, count = ndimage.label(keyed)
    if not count:
        return np.zeros(keyed.shape, bool)
    border = set(labels[0, :]) | set(labels[-1, :]) | set(labels[:, 0]) | set(labels[:, -1])
    border.discard(0)
    return np.isin(labels, list(border))


def cut_out(photo):
    """Машина без фона: RGB и альфа-канал с мягкой кромкой."""
    rgb = photo.convert("RGB")
    array = np.asarray(rgb).astype(np.int16)
    mask = background(array)
    alpha = np.where(mask, 0, 255).astype(np.uint8)

    # Малиновый отблеск по кромке гасим: красный и синий подтягиваем к зелёному.
    spill = ((array[..., 0] + array[..., 2]) // 2 - array[..., 1]) > 12
    edge = spill & ~mask
    for channel in (0, 2):
        array[..., channel] = np.where(edge, array[..., 1], array[..., channel])
    array = np.clip(array, 0, 255).astype(np.uint8)

    soft = Image.fromarray(alpha).filter(ImageFilter.GaussianBlur(1.1))
    return Image.fromarray(array, "RGB"), soft


def place(car, alpha):
    """Машина в кадре 480×256: по центру, колёсами на GROUND, с мягкой тенью."""
    box = alpha.point(lambda value: 255 if value > 24 else 0).getbbox()
    if not box:
        raise SystemExit("на кадре нет машины: всё ушло в фон")
    car, alpha = car.crop(box), alpha.crop(box)
    scale = min(MAX_W / car.width, MAX_H / car.height)
    size = (max(1, round(car.width * scale)), max(1, round(car.height * scale)))
    car = car.resize(size, Image.LANCZOS)
    alpha = alpha.resize(size, Image.LANCZOS)

    frame = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow = Image.new("L", (W, H), 0)
    order = Image.new("L", (W, H), 0)
    left = (W - size[0]) // 2
    top = GROUND - size[1]

    # Тень: тёмное пятно под кузовом, размытое, чуть уже машины.
    plate = Image.new("L", (max(1, size[0] - 8), 18), 0)
    for x in range(plate.width):
        shade = int(96 * (1 - abs(x - plate.width / 2) / (plate.width / 2)) ** 0.6)
        for y in range(plate.height):
            plate.putpixel((x, y), max(plate.getpixel((x, y)), shade))
    plate = plate.filter(ImageFilter.GaussianBlur(5))
    shadow.paste(plate, (left + 4, GROUND - 9))
    order.paste(255, (left, top, left + size[0], top + size[1]))

    frame.paste((14, 20, 32, 255), (0, 0), shadow)
    frame.paste(car, (left, top), alpha)
    del order
    return frame


def source_for(number):
    """Исходник кадра: art_src/carN.png или сжатый art_src/carN.jpg."""
    for suffix in (".png", ".jpg"):
        candidate = SOURCE / f"car{number}{suffix}"
        if candidate.exists():
            return candidate
    raise SystemExit(f"нет исходника art_src/car{number}.png")


def shrink(source):
    """Студийный PNG на 3 МБ на кадр не нужен: рядом остаётся JPEG q90 для пересборки."""
    if source.suffix.lower() != ".png":
        return source
    small = source.with_suffix(".jpg")
    Image.open(source).convert("RGB").save(small, quality=90, optimize=True)
    source.unlink()
    return small


def build(number, source=None, keep=False):
    """Один кадр: art_src/carN.png → pictures/carN.png (480×256, прозрачный фон)."""
    source = source or source_for(number)
    photo = Image.open(source)
    car, alpha = cut_out(photo)
    frame = place(car, alpha)
    # 160 цветов достаточно для фото и держит файл маленьким: APK не пухнет.
    small = frame.quantize(colors=160, method=Image.FASTOCTREE)
    target = TARGET / f"car{number}.png"
    small.save(target, optimize=True)
    if not keep:
        shrink(source)
    return target


def main(argv=None):
    import sys

    numbers = [int(value) for value in (argv if argv is not None else sys.argv[1:])]
    if not numbers:
        numbers = sorted(int(path.stem[3:]) for path in SOURCE.glob("car*.png"))
    total = 0
    for number in numbers:
        target = build(number)
        total += target.stat().st_size
        print(f"{target.name}: {target.stat().st_size // 1024} КБ")
    print(f"итого {len(numbers)} кадров, {total // 1024} КБ")


if __name__ == "__main__":
    main()
