"""Элиста девяностых: рисунки для интерфейса.

Рисуем сами, без фотографий: панельки первого микрорайона, пагода «Семь дней»,
водонапорная башня, кибитка, верблюды и степь за околицей. Всё плоскими
пятнами, в палитре игры — такие картинки не спорят с текстом и весят мало.

Запуск: python3 elista_art.py
"""
import math
import random
from PIL import Image, ImageDraw, ImageFilter

OUT = "pictures"
INK = (16, 30, 39)          # силуэт для слоя поверх неба
FAR = (24, 46, 56)          # дальние холмы
PANEL = (34, 52, 60)        # панельки
PANEL_DARK = (26, 41, 48)
WARM = (201, 145, 63)       # свет в окнах
GOLD = (184, 135, 60)       # крыша хурула
STEPPE = (44, 50, 40)
GROUND = (32, 34, 27)


def gradient(size, top, bottom):
    w, h = size
    img = Image.new("RGB", (1, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        k = y / max(1, h - 1)
        d.point((0, y), tuple(round(a + (b - a) * k) for a, b in zip(top, bottom)))
    return img.resize((w, h), Image.BILINEAR)


def hills(d, w, base, seed=3):
    """Три гряды холмов: степь у Элисты плоская, но не до горизонта."""
    rnd = random.Random(seed)
    for layer, (amp, lift) in enumerate(((26, 26), (18, 12), (10, 4))):
        pts = [(0, base + lift)]
        x = 0
        while x < w:
            x += rnd.randint(120, 260)
            pts.append((x, base + lift - rnd.randint(0, amp)))
        pts += [(w, base + lift), (w, base + 400), (0, base + 400)]
        d.polygon(pts, fill=tuple(min(255, c + layer * 6) for c in STEPPE))


def panel_house(d, x, y, w, h, floors, color=PANEL, lights=0.0, seed=0):
    """Панелька: коробка, сетка окон, балконы через этаж."""
    rnd = random.Random(seed)
    d.rectangle([x, y, x + w, y + h], fill=color)
    d.rectangle([x, y, x + w, y + 6], fill=tuple(min(255, c + 10) for c in color))
    cols = max(3, w // 26)
    step_x = (w - 12) / cols
    step_y = (h - 14) / floors
    for f in range(floors):
        for c in range(cols):
            wx = x + 8 + c * step_x
            wy = y + 10 + f * step_y
            lit = rnd.random() < lights
            d.rectangle([wx, wy, wx + step_x * 0.55, wy + step_y * 0.55],
                        fill=WARM if lit else tuple(max(0, c - 12) for c in color))
        if f % 2 and w > 60:
            d.rectangle([x + w * 0.55, y + 10 + f * step_y, x + w * 0.55 + w * 0.3,
                         y + 10 + f * step_y + step_y * 0.7],
                        fill=tuple(max(0, c - 6) for c in color))


def pagoda(d, x, y, s=1.0, color=GOLD):
    """Хурул: широкий храм, три яруса золотой кровли с загнутыми краями, шпиль."""
    def roof(cx, top, w, h):
        d.polygon([(cx - w / 2, top + h), (cx - w / 2 - 8 * s, top + h - 3 * s),
                   (cx - w * 0.34, top), (cx + w * 0.34, top),
                   (cx + w / 2 + 8 * s, top + h - 3 * s), (cx + w / 2, top + h)], fill=color)
    # стены храма
    d.rectangle([x - 46 * s, y - 44 * s, x + 46 * s, y], fill=tuple(max(0, c - 40) for c in color))
    for k in range(4):
        d.rectangle([x - 34 * s + k * 19 * s, y - 32 * s, x - 26 * s + k * 19 * s, y - 6 * s],
                    fill=tuple(max(0, c - 70) for c in color))
    # три яруса кровли
    roof(x, y - 62 * s, 118 * s, 22 * s)
    roof(x, y - 88 * s, 92 * s, 20 * s)
    roof(x, y - 112 * s, 66 * s, 18 * s)
    d.line([(x, y - 130 * s), (x, y - 152 * s)], fill=color, width=max(2, int(3 * s)))
    d.ellipse([x - 5 * s, y - 162 * s, x + 5 * s, y - 152 * s], fill=color)


def water_tower(d, x, y, h, color=PANEL_DARK):
    d.rectangle([x - 3, y - h, x + 3, y], fill=color)
    d.line([(x - 22, y), (x, y - h * 0.65)], fill=color, width=3)
    d.line([(x + 22, y), (x, y - h * 0.65)], fill=color, width=3)
    d.rectangle([x - 24, y - h - 26, x + 24, y - h], fill=color)


def camel(d, x, y, s=1.0, color=(20, 32, 40)):
    """Верблюд: два горба, шея дугой, четыре ноги."""
    body = [(x, y - 6 * s), (x + 4 * s, y - 30 * s), (x + 16 * s, y - 40 * s), (x + 28 * s, y - 33 * s),
            (x + 40 * s, y - 41 * s), (x + 54 * s, y - 30 * s), (x + 58 * s, y - 8 * s)]
    d.polygon(body, fill=color)
    d.line([(x + 56 * s, y - 32 * s), (x + 64 * s, y - 56 * s), (x + 72 * s, y - 62 * s)],
           fill=color, width=max(3, int(5 * s)))
    d.ellipse([x + 66 * s, y - 70 * s, x + 80 * s, y - 57 * s], fill=color)
    for lx in (6, 18, 42, 52):
        d.line([(x + lx * s, y - 8 * s), (x + lx * s, y + 14 * s)], fill=color, width=max(2, int(4 * s)))
    d.line([(x, y - 20 * s), (x - 7 * s, y - 30 * s)], fill=color, width=max(2, int(3 * s)))


def yurt(d, x, y, s=1.0, color=INK):
    d.polygon([(x - 30 * s, y), (x - 22 * s, y - 26 * s), (x + 22 * s, y - 26 * s), (x + 30 * s, y)], fill=color)
    d.polygon([(x - 26 * s, y - 24 * s), (x, y - 44 * s), (x + 26 * s, y - 24 * s)], fill=color)


def make_skyline(path="pictures/elista_sky.png", w=1600, h=260):
    """Силуэт Элисты без неба: его подкладывает виджет погоды."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ground = h - 16
    hills(d, w, ground - 10)
    x = 40
    rnd = random.Random(8)
    for k in range(8):
        hh = rnd.randint(150, 220)
        ww = rnd.randint(62, 96)
        panel_house(d, x, ground - hh, ww, hh, max(6, hh // 24), color=PANEL_DARK, lights=0.0, seed=k)
        x += ww + rnd.randint(26, 64)
    water_tower(d, x + 50, ground, 110)
    pagoda(d, w - 300, ground, 1.05, GOLD)
    yurt(d, w - 620, ground, 1.0, PANEL_DARK)
    camel(d, w - 520, ground, 1.05, PANEL_DARK)
    camel(d, w - 700, ground - 4, 0.8, PANEL_DARK)
    d.rectangle([0, ground, w, h], fill=STEPPE)
    img.save(path)
    return path


def poplar(d, x, y, h, color=(18, 28, 22)):
    """Одинокий тополь — их много вдоль элистинских дорог."""
    d.line([(x, y), (x, y - h)], fill=color, width=4)
    for k in range(7):
        yy = y - h * (0.25 + k * 0.11)
        ww = h * (0.16 - k * 0.012)
        d.line([(x - ww, yy + 8), (x, yy - 10)], fill=color, width=3)
        d.line([(x + ww, yy + 8), (x, yy - 10)], fill=color, width=3)


def make_background(path="pictures/elista_bg.jpg", w=1080, h=1920):
    """Полный фон интерфейса: вечерняя степь, Элиста вдали."""
    horizon = int(h * 0.56)
    sky = gradient((w, horizon), (10, 18, 30), (126, 96, 62))
    img = Image.new("RGB", (w, h), (24, 30, 24))
    img.paste(sky, (0, 0))
    d = ImageDraw.Draw(img)
    # низкое солнце и его отсвет
    sun = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sun)
    for r, al in ((240, 22), (150, 34), (86, 60), (46, 255)):
        ds.ellipse([w * 0.70 - r, horizon - 210 - r, w * 0.70 + r, horizon - 210 + r],
                   fill=(232, 182, 108, al))
    img = Image.alpha_composite(img.convert("RGBA"), sun.filter(ImageFilter.GaussianBlur(3))).convert("RGB")
    d = ImageDraw.Draw(img)
    # дальняя гряда и панельки второго плана
    hills(d, w, horizon - 14)
    rnd = random.Random(21)
    for k in range(7):
        hh = rnd.randint(80, 170)
        panel_house(d, rnd.randint(-40, w - 100), horizon - 6 - hh, rnd.randint(70, 120), hh,
                    max(4, hh // 28), color=FAR, lights=0.12, seed=100 + k)
    # первый план: панельки микрорайона
    x = -30
    for k in range(9):
        hh = rnd.randint(160, 300)
        ww = rnd.randint(96, 150)
        panel_house(d, x, horizon - hh, ww, hh, max(6, hh // 28), color=PANEL, lights=0.22, seed=k)
        x += ww + rnd.randint(20, 52)
    # земля
    ground = Image.new("RGB", (w, h - horizon), (30, 32, 25))
    gd = ImageDraw.Draw(ground)
    for y in range(h - horizon):
        k = y / max(1, h - horizon - 1)
        gd.line([(0, y), (w, y)], fill=(int(32 + 8 * k), int(33 + 4 * k), int(26 + 2 * k)))
    img.paste(ground, (0, horizon))
    d = ImageDraw.Draw(img)
    # дорога в степь
    d.polygon([(w * 0.42, horizon), (w * 0.58, horizon), (w * 0.98, h), (w * 0.04, h)], fill=(40, 38, 31))
    # хурул, башня, столбы, тополь
    pagoda(d, w - 170, horizon + 60, 1.15, GOLD)
    water_tower(d, w * 0.16, horizon + 40, 130)
    for k in range(2):
        px = w * 0.30 + k * 190
        d.line([(px, horizon + 120), (px, horizon - 150)], fill=(20, 26, 30), width=4)
        d.line([(px - 22, horizon - 140), (px + 22, horizon - 140)], fill=(20, 26, 30), width=3)
    poplar(d, w * 0.86, horizon + 200, 240)
    # фонари вдоль дороги
    for k in range(4):
        lx = w * 0.52 + k * 90
        ly = horizon + 150 + k * 120
        d.line([(lx, ly), (lx, ly - 110)], fill=(28, 34, 36), width=3)
        d.ellipse([lx - 9, ly - 124, lx + 9, ly - 106], fill=(240, 206, 140))
    # караван и кибитка
    yurt(d, w * 0.42, horizon + 470, 1.5, (40, 48, 50))
    camel(d, w * 0.62, horizon + 430, 1.5, (38, 46, 48))
    camel(d, w * 0.50, horizon + 520, 1.1, (34, 42, 44))
    camel(d, w * 0.74, horizon + 560, 0.9, (30, 38, 40))
    # мягкая дымка, чтобы текст поверх читался
    veil = Image.new("RGBA", (w, h), (10, 18, 24, 58))
    img = Image.alpha_composite(img.convert("RGBA"), veil).convert("RGB")
    img = img.filter(ImageFilter.GaussianBlur(0.8))
    img.save(path, quality=80, optimize=True)
    return path


if __name__ == "__main__":
    import os
    os.makedirs(OUT, exist_ok=True)
    for p in (make_skyline(), make_background()):
        print(p, os.path.getsize(p) // 1024, "KB")
