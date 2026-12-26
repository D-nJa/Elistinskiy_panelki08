"""Макет экрана загрузки: как выглядит старт игры, пока город просыпается.

Kivy на этом компьютере не рисует (нет libGL), поэтому композицию видно только
макетом. Запуск из корня репозитория:

    python docs/loading_mock.py

Эмодзи Pillow не рисует — на телефоне их даёт Twemoji, здесь их просто нет.
"""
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


canvas = Image.new("RGBA", (W, H), DEEP + (255,))

# Тёплое пятно за названием: свет из окна панельки.
halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
hd = ImageDraw.Draw(halo)
hd.ellipse([-d(120), H // 2 - d(330), W + d(120), H // 2 + d(120)], fill=AMBER + (46,))
halo = halo.filter(ImageFilter.GaussianBlur(d(40)))
canvas = Image.alpha_composite(canvas, halo)

draw = ImageDraw.Draw(canvas, "RGBA")
cx = W // 2

draw.text((cx, H // 2 - d(40)), "ЭЛИСТИНСКИЕ", font=font(30), fill=GOLD + (255,), anchor="mm")
draw.text((cx, H // 2 - d(4)), "ПАНЕЛЬКИ", font=font(30), fill=GOLD + (255,), anchor="mm")
draw.text((cx, H // 2 + d(34)), "Элиста · девяностые", font=font(13, bold=False),
          fill=SOFT + (255,), anchor="mm")

track = [cx - d(90), H // 2 + d(66), cx + d(90), H // 2 + d(72)]
draw.rounded_rectangle(track, radius=d(3), fill=LINE + (255,))
fill = [track[0], track[1], track[0] + int((track[2] - track[0]) * 0.62), track[3]]
draw.rounded_rectangle(fill, radius=d(3), fill=GOLD + (255,))

draw.text((cx, H // 2 + d(92)), "город просыпается…", font=font(11, bold=False),
          fill=SOFT + (255,), anchor="mm")

canvas.convert("RGB").save("docs/loading-preview.png")
print("saved docs/loading-preview.png")
