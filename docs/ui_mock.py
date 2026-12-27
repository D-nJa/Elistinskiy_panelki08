"""Макет экрана игры для превью: тот же кадр, только нарисован Pillow.

Нужен, чтобы видеть композицию без телефона. Запуск из корня репозитория:

    python docs/ui_mock.py

Pillow не рисует эмодзи, поэтому на макете вместо них пустые квадраты —
на телефоне их даёт Twemoji.
"""
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, S = 1080, 2400, 3
SCENE = "pictures/scene_evening.jpg"
FONTS = "/usr/share/fonts/truetype/dejavu/"


def d(value):
    return int(round(value * S))


def font(size_dp, bold=True):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(FONTS + name, d(size_dp))


DEEP, PANEL, TILE, PRESS = (11, 18, 32), (24, 36, 60), (34, 48, 77), (44, 61, 96)
LINE, INK, SOFT = (49, 69, 107), (234, 240, 250), (147, 163, 191)
GOLD, PINK, AMBER = (245, 196, 90), (242, 113, 122), (224, 166, 60)

canvas = Image.open(SCENE).convert("RGB").resize((W, H), Image.LANCZOS)

overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
od = ImageDraw.Draw(overlay)
band = int(H * 0.075)
for i, alpha in enumerate((92, 66, 41, 20)):
    od.rectangle([0, i * band, W, (i + 1) * band], fill=(5, 10, 23, alpha))
for i, alpha in enumerate((87, 56, 31, 13)):
    od.rectangle([0, H - (i + 1) * band, W, H - i * band], fill=(5, 10, 23, alpha))
canvas = Image.alpha_composite(canvas.convert("RGBA"), overlay)

rng = random.Random(3)
d3 = ImageDraw.Draw(canvas, "RGBA")
for _ in range(90):
    fx, fy = rng.uniform(0, W), rng.uniform(0, H)
    size = rng.uniform(1.6, 3.4)
    d3.ellipse([fx, fy, fx + size, fy + size], fill=(255, 255, 255, int(255 * rng.uniform(0.25, 0.7))))
for _ in range(16):
    fx, fy = rng.uniform(0, W), rng.uniform(0, H)
    size = rng.uniform(5, 10)
    d3.ellipse([fx, fy, fx + size, fy + size], fill=(255, 255, 255, 55))

ui = Image.new("RGBA", (W, H), (0, 0, 0, 0))
du = ImageDraw.Draw(ui)


def panel(box, fill, radius=16, shadow=2, frame=LINE, width=1):
    if shadow:
        du.rounded_rectangle([box[0], box[1] + d(shadow), box[2], box[3] + d(shadow)],
                             radius=d(radius), fill=(5, 8, 18, 150))
    du.rounded_rectangle(box, radius=d(radius), fill=fill + (255,), outline=frame + (255,), width=d(width))


def text(xy, word, face, colour, anchor="la"):
    du.text(xy, word, font=face, fill=colour + (255,), anchor=anchor)


left, top = d(10), d(6)
panel([left, top, left + d(44), top + d(44)], AMBER, radius=12, shadow=2, frame=AMBER)
text((left + d(22), top + d(22)), "25", font(19), DEEP, "mm")
text((left + d(56), top + d(10)), "НОЧЬ", font(10), GOLD)
text((left + d(56), top + d(28)), "01:16", font(13), INK)
text((W - d(64), top + d(23)), "27 711 ₽", font(15), GOLD, "rm")
panel([W - d(54), top, W - d(10), top + d(44)], PANEL, radius=12, shadow=2)
text((W - d(32), top + d(22)), "⚙", font(17), GOLD, "mm")

y = top + d(50)
text((left, y), "НОЧЬ · ❄ СНЕГ · −5°C", font(10), GOLD)
text((left, y + d(14)), "ЭЛИСТА", font(26), INK)
text((left, y + d(50)), "1-й микрорайон", font(11, bold=False), SOFT)

cy = y + d(70)
panel([left, cy, W - left, cy + d(60)], PANEL, radius=18, shadow=3)
du.ellipse([left + d(8), cy + d(8), left + d(52), cy + d(52)], fill=PRESS, outline=GOLD, width=d(1.5))
text((left + d(30), cy + d(30)), "👤", font(15), GOLD, "mm")
bx = left + d(64)
for i, (name, tint, share, value) in enumerate((("Здоровье", PINK, 1.0, "100%"), ("Энергия", GOLD, 1.0, "100/100"))):
    by = cy + d(8) + i * d(25)
    text((bx, by), name, font(10.5, bold=False), SOFT)
    text((W - left - d(10), by), value, font(11), tint, "ra")
    du.rounded_rectangle([bx, by + d(14), W - left - d(10), by + d(19)], radius=d(3), fill=PRESS)
    du.rounded_rectangle([bx, by + d(14), bx + int((W - left - d(10) - bx) * share), by + d(19)],
                         radius=d(3), fill=tint)

ay = cy + d(68)
card = [left, ay, W - left, ay + d(150)]
panel(card, PANEL, radius=18, shadow=3)
px, py = card[0] + d(16), card[1] + d(12)
text((px, py), "⏳ ОСТАЛОСЬ 7 СЕК.", font(19), GOLD)
py += d(30)
text((px, py), "—————————", font(13), SOFT)
py += d(24)
for key, value in (("📋 Общий стаж", "3 смены"), ("🎓 Школа · Права", "нет"),
                   ("⭐ Очки навыков", "1"), ("💼 По профессии", "3 смены")):
    text((px, py), key, font(15, bold=False), SOFT)
    text((px + d(160), py), value, font(15), INK)
    py += d(23)

tiles = [("📋", "ПОДРОБНЕЕ"), ("📦", "ИНВЕНТАРЬ"), ("👕", "ГАРДЕРОБ"),
         ("🔑", "ГАРАЖ"), ("📈", "КАРЬЕРА"), ("⚖", "РЕПУТАЦИЯ"),
         ("🎁", "НАГРАДЫ"), ("🏆", "ДОСТИЖЕНИЯ"), ("👑", "VIP"),
         ("⚙", "НАСТРОЙКИ"), ("🏠", "МЕНЮ")]
bh, gap, cols = d(52), d(7), 3
pw = (W - 2 * left - gap * (cols - 1)) // cols
ty = card[3] + d(8)
for i, (icon, label) in enumerate(tiles[:9]):
    col, row = i % cols, i // cols
    x0 = left + col * (pw + gap)
    y0 = ty + row * (bh + gap)
    panel([x0, y0, x0 + pw, y0 + bh], TILE, radius=14, shadow=2)
    text((x0 + pw // 2, y0 + d(19)), icon, font(18), INK, "mm")
    text((x0 + pw // 2, y0 + d(37)), label, font(10.5), INK, "mm")

iy = H - d(8) - d(48)
panel([left, iy, W - left - d(56) - d(9), iy + d(48)], PANEL, radius=16, shadow=2)
text((left + d(14), iy + d(24)), "КОМАНДА", font(15, bold=False), SOFT, "lm")
sx0 = W - left - d(56)
panel([sx0, iy, sx0 + d(56), iy + d(48)], GOLD, radius=16, shadow=2, frame=GOLD)
text((sx0 + d(28), iy + d(24)), "→", font(20), DEEP, "mm")

canvas = Image.alpha_composite(canvas.convert("RGBA"), ui).convert("RGB")
canvas.save("docs/ui-preview.png")
print("saved docs/ui-preview.png")


# --- Обязательное окно профиля (v1.8) --------------------------------------------
# Первый запуск: игра не начинается, пока не выбраны пол и возраст. Окно нельзя
# закрыть мимо кнопки «Сохранить», крестика в нём нет.
screen = Image.alpha_composite(canvas.convert("RGBA"),
                              Image.new("RGBA", (W, H), (5, 8, 18, int(255 * 0.94))))
du = ImageDraw.Draw(screen)
cw, ch = int(W * 0.94), d(320)
cx0, cy0 = (W - cw) // 2, (H - ch) // 2
panel([cx0, cy0, cx0 + cw, cy0 + ch], PANEL, radius=16, shadow=2)
pad_x, pad_y = d(16), d(14)
inner = [cx0 + pad_x, cy0 + pad_y, cx0 + cw - pad_x, cy0 + ch - pad_y]
text((inner[0], inner[1] + d(4)), "КТО ВЫ?", font(16), GOLD)
y = inner[1] + d(30) + d(9)
for line in ("Профиль нужен, чтобы игра знала, кто вы.",
             "Пол выбирает фото героя, возраст — подпись.",
             "Поменять их можно потом в настройках."):
    text((inner[0], y), line, font(11.5), SOFT)
    y += d(16)
y += d(8)
gap = d(9)
half = (inner[2] - inner[0] - gap) // 2
for i, (word, chosen) in enumerate((("♂ МУЖЧИНА", True), ("♀ ЖЕНЩИНА", False))):
    bx0 = inner[0] + i * (half + gap)
    panel([bx0, y, bx0 + half, y + d(62)], GOLD if chosen else TILE, radius=14,
          shadow=2, frame=GOLD if chosen else LINE)
    text((bx0 + half // 2, y + d(31)), word, font(12), DEEP if chosen else INK, "mm")
y += d(62) + d(8)
# Строка возраста: подпись | «−» | «25 лет» | «+» — как в age_row игры.
side, cap = d(62), d(96)
text((inner[0], y + d(28)), "Возраст", font(12), INK, "lm")
minus_x = inner[0] + cap + gap
plus_x = inner[2] - side
for bx0, word in ((minus_x, "−"), (plus_x, "+")):
    panel([bx0, y, bx0 + side, y + d(56)], TILE, radius=14, shadow=2)
    text((bx0 + side // 2, y + d(28)), word, font(20), INK, "mm")
text(((minus_x + side + plus_x) // 2, y + d(28)), "25 лет", font(15), INK, "mm")
y += d(56) + d(8)
panel([inner[0], y, inner[2], y + d(48)], GOLD, radius=14, shadow=2, frame=GOLD)
text(((inner[0] + inner[2]) // 2, y + d(24)), "СОХРАНИТЬ", font(12), DEEP, "mm")

screen.convert("RGB").save("docs/profile-preview.png")
print("saved docs/profile-preview.png")
