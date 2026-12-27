"""Макет экрана загрузки: как выглядит старт игры, пока город просыпается.

Kivy на этом компьютере не рисует (нет libGL), поэтому композицию видно только
макетом. Запуск из корня репозитория:

    python docs/loading_mock.py

Эмодзи Pillow не рисует — на телефоне их даёт Twemoji, здесь их просто нет.
"""
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, S = 1080, 2400, 3
FONTS = "/usr/share/fonts/truetype/dejavu/"

DEEP, LINE, INK, SOFT = (11, 18, 32), (49, 69, 107), (234, 240, 250), (147, 163, 191)
GOLD, AMBER = (245, 196, 90), (224, 166, 60)


def d(value):
    return int(round(value * S))


def font(size_dp, bold=True):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(FONTS + name, d(size_dp))


def snow(count, seed=4):
    """Хлопья заставки: те же, что падают в игре (winter-снег, но без сцены)."""
    flakes = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    paint = ImageDraw.Draw(flakes)
    rng = random.Random(seed)
    for _ in range(count):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        size = d(rng.uniform(1.4, 3.4))
        paint.ellipse([x, y, x + size, y + size],
                      fill=(255, 255, 255, int(255 * rng.uniform(0.18, 0.52))))
    return flakes


def start_screen(step=0.62, flakes=30, note="город просыпается…"):
    """Экран запуска: фон, тёплое пятно, название, полоска и подпись.

    step — сколько полоски залито золотом (0 — только дорожка, как на картинке
    запуска, которую показывает Android до первого кадра игры).
    """
    canvas = Image.new("RGBA", (W, H), DEEP + (255,))

    # Тёплое пятно за названием: свет из окна панельки.
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse([-d(120), H // 2 - d(330), W + d(120), H // 2 + d(120)], fill=AMBER + (46,))
    halo = halo.filter(ImageFilter.GaussianBlur(d(40)))
    canvas = Image.alpha_composite(canvas, halo)
    # Края остаются ровно цвета фона: по ним телефон стыкует картинку запуска
    # с первым кадром игры (и это же проверяет сборка).
    edge = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(edge).rectangle([0, 0, W - 1, d(6)], fill=DEEP + (255,))
    ImageDraw.Draw(edge).rectangle([0, W and H - 1 - d(6), W - 1, H - 1], fill=DEEP + (255,))
    ImageDraw.Draw(edge).rectangle([0, 0, d(4), H - 1], fill=DEEP + (255,))
    ImageDraw.Draw(edge).rectangle([W - 1 - d(4), 0, W - 1, H - 1], fill=DEEP + (255,))
    canvas = Image.alpha_composite(canvas, edge)

    if flakes:
        canvas = Image.alpha_composite(canvas, snow(flakes))

    draw = ImageDraw.Draw(canvas, "RGBA")
    cx = W // 2

    draw.text((cx, H // 2 - d(40)), "ЭЛИСТИНСКИЕ", font=font(30), fill=GOLD + (255,), anchor="mm")
    draw.text((cx, H // 2 - d(4)), "ПАНЕЛЬКИ", font=font(30), fill=GOLD + (255,), anchor="mm")
    draw.text((cx, H // 2 + d(34)), "Элиста · девяностые", font=font(13, bold=False),
              fill=SOFT + (255,), anchor="mm")

    track = [cx - d(90), H // 2 + d(66), cx + d(90), H // 2 + d(72)]
    draw.rounded_rectangle(track, radius=d(3), fill=LINE + (255,))
    if step:
        filled = [track[0], track[1], track[0] + int((track[2] - track[0]) * step), track[3]]
        draw.rounded_rectangle(filled, radius=d(3), fill=GOLD + (255,))

    draw.text((cx, H // 2 + d(92)), note, font=font(11, bold=False),
              fill=SOFT + (255,), anchor="mm")
    return canvas


# Макет заставки: полоска уже ползёт, снег идёт.
start_screen(0.62).convert("RGB").save("docs/loading-preview.png")
print("saved docs/loading-preview.png")

# Та же композиция, но пустая дорожка и без снега — это картинка запуска:
# её показывает Android, пока Python ещё не поднялся. Раньше тут была картина
# с хурулом, то есть «картинка как в иконке»; теперь с первого мгновения виден
# экран загрузки, и живая заставка продолжает его без стыка.
start_screen(0.0, flakes=0).convert("RGB").save("icons/presplash.jpg", quality=92)
print("saved icons/presplash.jpg")
