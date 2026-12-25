"""Машины для каталога: рисуем сами, по одной на модель.

Зачем: прежний набор собирали из чужих картинок и перекрасок — «Запорожец»
показывал «Москвича», ВАЗ 2102 был седаном, машины повторялись, а вырезание
из фона оставляло магентовые каёмки и куски заднего плана. Здесь у каждой
модели свой силуэт, свои окна, фары и решётка, и своя краска. Фон прозрачный
с самого начала, поэтому вырезать ничего не нужно.

Запуск из корня репозитория:

    python3 carart.py            # все 50 машин в pictures/carN.png
    python3 carart.py 7 20 45    # только эти номера
    python3 carart.py --sheet    # ещё и лист-просмотр (в /tmp)
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from carspecs import CARS, GLASS_TOP, PILLARS, TOP

W, H = 480, 256
S = 3                      # рисуем крупнее и уменьшаем: края гладкие
GROUND = 200               # линия земли в кадре
SILL = 30                  # порог: низ кузова над землёй
OUT = Path("pictures")

TYRE = (26, 28, 32)
RIM = (178, 186, 196)
CHROME = (208, 216, 224)
DARK = (16, 21, 27)
GLASS = (34, 56, 68)
GLASS_LIGHT = (120, 172, 190)
RED = (186, 46, 44)
WHITE_LAMP = (250, 246, 226)




def px(value):
    return value * S


def mix(first, second, k):
    return tuple(round(a + (b - a) * k) for a, b in zip(first, second))


def shade(rgb, k):
    return tuple(max(0, min(255, round(c * k))) for c in rgb)


def outline(kind, length, nose):
    """Силуэт кузова в пикселях холста (умножение на S — внутри)."""
    return [(px(nose + fx * length), px(GROUND - fy)) for fx, fy in TOP[kind]]


def polygon(points, sill=SILL):
    return points + [(points[-1][0], px(GROUND - sill)), (points[0][0], px(GROUND - sill))]


def body_mask(size, poly):
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).polygon(poly, fill=255)
    return mask


def lift(colour):
    """Тёмную краску чуть поднимаем: иначе чёрная машина читается как силуэт."""
    brightness = sum(colour) / 3
    return mix(colour, (150, 158, 170), 0.38) if brightness < 74 else colour


def paint_body(size, poly, colour):
    """Кузов: вертикальный градиент, обрезанный по силуэту, плюс тонкая обводка."""
    colour = lift(colour)
    mask = body_mask(size, poly)
    gradient = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(gradient)
    top = min(y for _, y in poly)
    bottom = px(GROUND - 2)
    steps = 40
    for k in range(steps):
        y0 = top + (bottom - top) * k / steps
        y1 = top + (bottom - top) * (k + 1) / steps + 1
        tone = mix(mix(shade(colour, 1.22), (198, 206, 216), 0.22),
                   mix(shade(colour, 0.74), (10, 14, 20), 0.28), k / (steps - 1))
        draw.rectangle([0, y0, size[0], y1], fill=tone + (255,))
    body = Image.new("RGBA", size, (0, 0, 0, 0))
    body.paste(gradient, (0, 0), mask)
    edge = ImageDraw.Draw(body)
    edge.line(poly + [poly[0]], fill=shade(colour, 0.52) + (255,), width=int(px(1.1)))
    return body, mask


def draw_glass(layer, kind, length, nose, body_colour):
    draw = ImageDraw.Draw(layer)
    glass = [(px(nose + fx * length), px(GROUND - fy)) for fx, fy in GLASS_TOP[kind]]
    draw.polygon(glass, fill=GLASS)
    # блик по стеклу: узкая полоса от нижнего левого к верхнему правому
    x0 = min(p[0] for p in glass)
    x1 = max(p[0] for p in glass)
    y0 = min(p[1] for p in glass)
    y1 = max(p[1] for p in glass)
    shine = [(x0 + (x1 - x0) * 0.08, y1), (x0 + (x1 - x0) * 0.42, y0),
             (x0 + (x1 - x0) * 0.56, y0), (x0 + (x1 - x0) * 0.22, y1)]
    gloss = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    ImageDraw.Draw(gloss).polygon(shine, fill=GLASS_LIGHT + (58,))
    mask = Image.new("L", layer.size, 0)
    ImageDraw.Draw(mask).polygon(glass, fill=255)
    gloss.putalpha(Image.composite(gloss.split()[-1], Image.new("L", layer.size, 0), mask))
    layer.alpha_composite(gloss)
    # стойки
    draw = ImageDraw.Draw(layer)
    belt = max(p[1] for p in glass)
    for share in PILLARS[kind]:
        x = px(nose + share * length)
        draw.line([(x, belt), (x, min(p[1] for p in glass))],
                  fill=shade(body_colour, 0.58) + (255,), width=int(px(1.6)))
    draw.line(glass + [glass[0]], fill=shade(body_colour, 0.62) + (255,), width=int(px(1.0)))
    return belt


def draw_wheel(layer, cx, cy, radius, spokes=5):
    draw = ImageDraw.Draw(layer)
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=TYRE)
    rim = radius * 0.62
    draw.ellipse([cx - rim, cy - rim, cx + rim, cy + rim], fill=shade(RIM, 0.70))
    draw.ellipse([cx - rim * 0.90, cy - rim * 0.90, cx + rim * 0.90, cy + rim * 0.90],
                 fill=shade(RIM, 0.94))
    for k in range(spokes):
        angle = 2 * math.pi * k / spokes - 0.4
        pts = [(cx + math.cos(angle - 0.18) * rim * 0.86, cy + math.sin(angle - 0.18) * rim * 0.86),
               (cx + math.cos(angle + 0.18) * rim * 0.86, cy + math.sin(angle + 0.18) * rim * 0.86),
               (cx, cy)]
        draw.polygon(pts, fill=shade(RIM, 0.58))
    hub = rim * 0.30
    draw.ellipse([cx - hub, cy - hub, cx + hub, cy + hub], fill=shade(RIM, 0.50))
    draw.ellipse([cx - hub * 0.45, cy - hub * 0.45, cx + hub * 0.45, cy + hub * 0.45],
                 fill=shade(RIM, 1.05))


def draw_lights(draw, spec, nose, length, lamp_y):
    style = spec.get("lights", "round")
    x = px(nose)
    y = px(GROUND - lamp_y)
    if style == "round":
        r = px(7)
        draw.ellipse([x + px(3), y - r, x + px(3) + 2 * r, y + r],
                     fill=shade(CHROME, 1.05), outline=DARK, width=int(px(1)))
        draw.ellipse([x + px(5), y - r + px(2), x + px(3) + 2 * r - px(2), y + r - px(2)],
                     fill=WHITE_LAMP)
    elif style == "round4":
        for k, r in enumerate((px(6.4), px(5.2))):
            cx = x + px(7) + k * px(13)
            draw.ellipse([cx - r, y - r, cx + r, y + r],
                         fill=shade(CHROME, 1.05), outline=DARK, width=int(px(1)))
            draw.ellipse([cx - r + px(1.6), y - r + px(1.6), cx + r - px(1.6), y + r - px(1.6)],
                         fill=WHITE_LAMP)
    elif style == "rect":
        draw.rounded_rectangle([x + px(3), y - px(6), x + px(26), y + px(5)],
                               radius=px(2), fill=WHITE_LAMP)
        draw.rounded_rectangle([x + px(3), y - px(6), x + px(26), y - px(2)],
                               radius=px(2), fill=(255, 255, 255))
    elif style == "four":
        for k in range(2):
            box = [x + px(3) + k * px(18), y - px(5), x + px(17) + k * px(18), y + px(4)]
            draw.rounded_rectangle(box, radius=px(1.6), fill=WHITE_LAMP)
    else:  # slim
        draw.rounded_rectangle([x + px(3), y - px(5), x + px(30), y + px(3)],
                               radius=px(2.4), fill=WHITE_LAMP)
        draw.rounded_rectangle([x + px(3), y - px(5), x + px(30), y - px(1)],
                               radius=px(2), fill=(255, 255, 255))


def draw_grille(draw, spec, nose, lamp_y):
    """В профиль решётки не видно: остаётся только тёмная кромка на носу."""
    if not spec.get("grille"):
        return
    draw.line([(px(nose + 1), px(GROUND - lamp_y + 9)), (px(nose + 1), px(GROUND - lamp_y - 9))],
              fill=(26, 30, 36, 255), width=int(px(2.2)))


def draw_car(spec):
    size = (W * S, H * S)
    kind = spec["kind"]
    length = spec["length"]
    nose = (W - length) / 2
    colour = spec["body"]
    radius = spec.get("wheel", 27) * 1.0
    sill = spec.get("sill", 26)
    front = nose + length * spec.get("front", 0.21)
    rear = nose + length * spec.get("rear", 0.79)
    lamp_y = spec.get("lamp", 40) + 24

    image = Image.new("RGBA", size, (0, 0, 0, 0))

    # тень под машиной
    shadow = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse(
        [px(nose - 6), px(GROUND + 2), px(nose + length + 6), px(GROUND + 18)],
        fill=(6, 10, 18, 110))
    image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(px(3))))

    points = outline(kind, length, nose)
    body, mask = paint_body(size, polygon(points, sill), colour)
    image.alpha_composite(body)
    draw = ImageDraw.Draw(image)

    # стёкла
    belt = draw_glass(image, kind, length, nose, colour)
    draw = ImageDraw.Draw(image)

    # линии по борту — отдельным слоем и только внутри силуэта кузова
    lines = Image.new("RGBA", size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lines)
    shoulder = belt + px(9)
    ld.line([(px(nose + 6), shoulder), (px(nose + length - 6), shoulder)],
            fill=mix(colour, (255, 255, 255), 0.34) + (255,), width=int(px(1.2)))
    ld.line([(px(nose + 6), px(GROUND - sill - 4)), (px(nose + length - 6), px(GROUND - sill - 4))],
            fill=shade(colour, 0.66) + (255,), width=int(px(2.0)))
    for share in spec.get("doors", (0.35, 0.62)):
        x = px(nose + share * length)
        ld.line([(x, belt + px(3)), (x, px(GROUND - sill))],
                fill=shade(colour, 0.72) + (255,), width=int(px(1.0)))
        ld.rounded_rectangle([x - px(7), belt + px(9), x - px(1), belt + px(13)],
                             radius=px(1.2), fill=shade(CHROME, 0.86) + (255,))
    lines.putalpha(Image.composite(lines.split()[-1], Image.new("L", size, 0), mask))
    image.alpha_composite(lines)
    draw = ImageDraw.Draw(image)

    # бамперы
    bumper_y = GROUND - sill - 14
    chrome = spec.get("chrome_bumper", True)
    for x0, x1 in ((nose - 1, nose + 13), (nose + length - 13, nose + length + 1)):
        box = [px(x0), px(bumper_y), px(x1), px(bumper_y + 7)]
        draw.rounded_rectangle(box, radius=px(2.4),
                               fill=(CHROME if chrome else shade(colour, 0.62)) + (255,))
        draw.line([box[0] + px(2), box[1] + px(1), box[2] - px(2), box[1] + px(1)],
                  fill=(255, 255, 255, 190), width=int(px(0.9)))

    draw_lights(draw, spec, nose, length, lamp_y)
    draw_grille(draw, spec, nose, lamp_y)

    # задние фонари
    tail = nose + length
    draw.rounded_rectangle([px(tail - 8), px(GROUND - lamp_y - 4), px(tail - 1), px(GROUND - lamp_y + 5)],
                           radius=px(1.4), fill=RED + (255,))

    # мелочи
    if spec.get("mirror", True):
        mx = nose + length * spec.get("mirror_at", 0.42)
        my = belt
        draw.polygon([(px(mx), px(my - 6)), (px(mx + 7), px(my - 4)),
                      (px(mx + 7), px(my + 1)), (px(mx), px(my))],
                     fill=shade(colour, 0.62) + (255,))
    if spec.get("rails"):
        draw.line([(px(nose + length * 0.45), px(GROUND - 105)),
                   (px(nose + length * 0.94), px(GROUND - 104))],
                  fill=shade(CHROME, 0.82) + (255,), width=int(px(1.8)))
    if spec.get("vents"):
        for k in range(4):
            y = GROUND - 36 - k * 5
            draw.line([(px(nose + length * 0.83), px(y)), (px(nose + length * 0.97), px(y))],
                      fill=shade(colour, 0.74) + (255,), width=int(px(1.2)))
    if spec.get("spare"):
        cx = nose + length * 0.99
        draw.ellipse([px(cx - 11), px(GROUND - 58), px(cx + 7), px(GROUND - 40)],
                     fill=TYRE, outline=shade(TYRE, 1.9), width=int(px(1.2)))

    # колёса: сначала вырезаем арки в кузове, потом ставим колесо в колодец
    for cx in (front, rear):
        cut = Image.new("L", size, 0)
        ImageDraw.Draw(cut).ellipse(
            [px(cx - radius - 5), px(GROUND - 2 * radius - 5),
             px(cx + radius + 5), px(GROUND + 5)], fill=255)
        image.paste((0, 0, 0, 0), (0, 0), cut)
        draw = ImageDraw.Draw(image)
        draw.ellipse([px(cx - radius - 3), px(GROUND - 2 * radius - 3),
                      px(cx + radius + 3), px(GROUND + 3)], fill=(22, 26, 32, 255))
        draw_wheel(image, px(cx), px(GROUND - radius), px(radius))

    return image.resize((W, H), Image.LANCZOS)


def build(number):
    """Одна машина каталога по её номеру."""
    return draw_car(CARS[number])


def sheet(numbers=None, path="/tmp/cars_preview.png", cols=4, scale=0.75, labels=None):
    numbers = numbers or sorted(CARS)
    from PIL import ImageFont
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
    cell_w = int(W * scale) + 8
    cell_h = int(H * scale) + 26
    rows = math.ceil(len(numbers) / cols)
    canvas = Image.new("RGB", (cell_w * cols, cell_h * rows), (28, 40, 62))
    draw = ImageDraw.Draw(canvas)
    for k, number in enumerate(numbers):
        x, y = (k % cols) * cell_w, (k // cols) * cell_h
        car = build(number).resize((int(W * scale), int(H * scale)), Image.LANCZOS)
        canvas.paste(car, (x + 4, y + 22), car)
        title = labels[number] if labels else str(number)
        draw.text((x + 6, y + 4), title, font=font, fill=(255, 225, 140))
    canvas.save(path)
    return path


def main(argv):
    numbers = [int(word) for word in argv[1:] if word.isdigit()]
    if not numbers:
        numbers = sorted(CARS)
    for number in numbers:
        build(number).save(OUT / f"car{number}.png", "PNG", optimize=True)
    if "--sheet" in argv:
        sheet(numbers)
    print(f"готово: {len(numbers)} машин")


if __name__ == "__main__":
    main(sys.argv)
