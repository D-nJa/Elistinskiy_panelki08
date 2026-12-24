"""Макет окна «вышло обновление» для превью.

Запуск из корня репозитория: python docs/update_mock.py
"""
import json
from PIL import Image, ImageDraw, ImageFont

W, H, S = 1080, 2400, 3
FONTS = "/usr/share/fonts/truetype/dejavu/"
DEEP, PANEL, TILE = (11, 18, 32), (24, 36, 60), (34, 48, 77)
LINE, INK, SOFT, GOLD = (49, 69, 107), (234, 240, 250), (147, 163, 191), (245, 196, 90)


def d(value):
    return int(round(value * S))


def font(size_dp, bold=True):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(FONTS + name, d(size_dp))


card = json.load(open("version.json", encoding="utf-8"))

canvas = Image.open("pictures/scene_night.jpg").convert("RGB").resize((W, H), Image.LANCZOS)
veil = Image.new("RGBA", (W, H), (5, 8, 18, 200))
canvas = Image.alpha_composite(canvas.convert("RGBA"), veil)
draw = ImageDraw.Draw(canvas)

box = [d(18), H // 2 - d(136), W - d(18), H // 2 + d(136)]
draw.rounded_rectangle([box[0], box[1] + d(3), box[2], box[3] + d(3)], radius=d(20), fill=(5, 8, 18, 160))
draw.rounded_rectangle(box, radius=d(20), fill=PANEL + (255,), outline=GOLD + (255,), width=d(1))

x, y = box[0] + d(18), box[1] + d(16)
draw.text((x, y), f"ВЫШЛО ОБНОВЛЕНИЕ {card['version']}", font=font(17), fill=GOLD, anchor="la")
y += d(34)
words, line = card["notes"].split(), ""
for word in words:
    probe = (line + " " + word).strip()
    if draw.textlength(probe, font=font(13, bold=False)) > box[2] - box[0] - d(36):
        draw.text((x, y), line, font=font(13, bold=False), fill=INK)
        y += d(22)
        line = word
    else:
        line = probe
if line:
    draw.text((x, y), line, font=font(13, bold=False), fill=INK)

buttons_y = box[3] - d(16) - d(46)
half = (box[2] - box[0] - d(36) - d(9)) // 2
for index, (label, fill, ink) in enumerate((("ПОЗЖЕ", TILE, INK), ("СКАЧАТЬ", GOLD, DEEP))):
    left = box[0] + d(18) + index * (half + d(9))
    draw.rounded_rectangle([left, buttons_y, left + half, buttons_y + d(46)], radius=d(14),
                           fill=fill + (255,), outline=LINE + (255,), width=d(1))
    draw.text((left + half // 2, buttons_y + d(23)), label, font=font(13), fill=ink, anchor="mm")

canvas.convert("RGB").save("docs/update-preview.png")
print("saved docs/update-preview.png")
