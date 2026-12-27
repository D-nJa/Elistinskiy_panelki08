"""Макет погоды на сцене: как выглядят облака, туман, марево и живые окна.

Kivy на этом компьютере не рисует (нет libGL), а параметры слоёв — прозрачность,
размер, скорость — надо видеть, иначе их не настроить. Скрипт повторяет те же
слои, что и `winter.py`, поверх настоящей картинки сцены:

    python docs/scene_mock.py

Слева сверху вниз: облачно, туман; справа: жара, ночь с живыми окнами.
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import scene as scenery          # noqa: E402
import windows                   # noqa: E402

W, H = 405, 900
SPOTS = windows.load()


def blob_mask(size=96):
    """Мягкое пятно с прозрачными краями — то же, что рисует winter.soft_blob()."""
    mask = Image.new("L", (size, size), 0)
    paint = ImageDraw.Draw(mask)
    steps = 40
    for step in range(steps):
        share = 1.0 - step / steps
        reach = (size / 2) * share
        paint.ellipse([size / 2 - reach, size / 2 - reach, size / 2 + reach, size / 2 + reach],
                      fill=int(255 * share ** 2))
    return mask.filter(ImageFilter.GaussianBlur(size / 64))


BLOB = blob_mask()


def layer_frame(image, weather, period, name, live=False):
    """Один кадр: облака из мягких пятен, белый туман, марево и живые окна."""
    frame = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(frame)
    rng = random.Random(4)

    # Так же, как в winter.py: три облака по пять мягких пятен. Один овал на всё
    # небо читался серой кляксой — теперь край тает, а силуэт рваный.
    cloud_alpha = scenery.clouds(weather)
    if cloud_alpha:
        tint = tuple(int(round(255 * value)) for value in scenery.cloud_tint(period))
        clouds = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        # Как в игре: у каждого облака своё зеркало и своя плотность.
        mirrors, densities = (1.0, -1.0, 1.0), (1.0, 0.86, 0.93)
        for index, (row, wide, tall) in enumerate(scenery.CLOUD_ROWS):
            span, band = W * wide, H * tall
            left = -span + ((index / 3.0) + 0.15) * (W + span * 2)
            middle = H * (1.0 - row)          # в Kivy y считается от низа, тут — сверху
            mirror, dense = mirrors[index], densities[index]
            for dx, dy, part_w, part_h, share in scenery.CLOUD_SHAPE:
                piece = BLOB.resize((max(1, int(span * part_w)), max(1, int(band * part_h))))
                alpha = int(255 * cloud_alpha * share * dense)
                piece = piece.point(lambda value, a=alpha: value * a // 255)
                layer = Image.new("RGBA", piece.size, tint + (255,))
                layer.putalpha(piece)
                clouds.paste(layer, (int(left + span * (0.5 + dx * mirror) - piece.width / 2),
                                     int(middle + band * dy - piece.height / 2)), layer)
        frame = clouds
        draw = ImageDraw.Draw(frame)

    fog_alpha = scenery.fog(weather)
    if fog_alpha:
        draw.rectangle([0, 0, W, H], fill=(220, 230, 247, int(255 * fog_alpha)))

    heat_alpha = scenery.heat(weather)
    # Слой с нулевой прозрачностью не рисуем: в Pillow заливка с альфой 0 стирает
    # то, что уже нарисовано (в Kivy такой беды нет — там просто невидимо).
    if heat_alpha:
        for index in range(3):
            step = (index + 0.4) / 3
            band = H * (1.0 - (0.08 + 0.30 * step)) - 9
            draw.ellipse([-W * 0.05, band, W * 1.05, band + 18],
                         fill=(255, 222, 163, int(255 * heat_alpha * math.sin(math.pi * step) * 0.55)))

    if live:
        # Так же, как в игре: прямоугольник окна, два ореола и тёмная плашка,
        # когда свет погас. Никаких кружков на домах.
        for index, (x, y, size) in enumerate(
                windows.pick(SPOTS, scenery.SCENES[period], scenery.windows_for(period), rng)):
            cx, cy = x * W, y * H
            wide = max(3.0, size * W)
            tall = wide * 1.35
            lit = index % 3 != 1          # треть окон на этом кадре погасла
            if lit:
                draw.rounded_rectangle([cx - wide * 1.05, cy - tall * 0.8,
                                        cx + wide * 1.05, cy + tall * 0.8],
                                       radius=3, fill=(255, 209, 133, int(255 * 0.05)))
                draw.rounded_rectangle([cx - wide / 2, cy - tall / 2, cx + wide / 2, cy + tall / 2],
                                       radius=2, fill=(255, 219, 148, int(255 * 0.16)))
            else:
                draw.rounded_rectangle([cx - wide / 2, cy - tall / 2, cx + wide / 2, cy + tall / 2],
                                       radius=1, fill=(2, 5, 13, int(255 * 0.5)))

    if scenery.flakes(weather) or scenery.drops(weather):
        for _ in range(scenery.flakes(weather) // 2):
            fx, fy = rng.uniform(0, W), rng.uniform(0, H)
            dot = rng.uniform(1.2, 3.4)
            draw.ellipse([fx, fy, fx + dot, fy + dot], fill=(255, 255, 255, rng.randint(70, 190)))
        for _ in range(scenery.drops(weather) // 2):
            fx, fy = rng.uniform(0, W), rng.uniform(0, H)
            length = rng.uniform(9, 18)
            draw.line([fx, fy, fx - 3, fy + length], fill=(196, 219, 248, 120), width=1)

    frame = frame.filter(ImageFilter.GaussianBlur(1.2))
    return Image.alpha_composite(image.convert("RGBA"), frame).convert("RGB")


def main():
    panels = [("scene_day.jpg", "clouds", "day", "ОБЛАЧНО"),
              ("scene_evening.jpg", "fog", "evening", "ТУМАН"),
              ("scene_day.jpg", "heat", "day", "ЖАРА"),
              ("scene_night.jpg", "snow", "night", "НОЧЬ · ЖИВЫЕ ОКНА · СНЕГ")]
    sheet = Image.new("RGB", (W * 2 + 18, H * 2 + 18), (11, 18, 32))
    for index, (source, weather, period, title) in enumerate(panels):
        base = Image.open(ROOT / "pictures" / source).convert("RGB").resize((W, H), Image.LANCZOS)
        panels_live = period == "night"
        frame = layer_frame(base, weather, period, title, live=panels_live)
        draw = ImageDraw.Draw(frame)
        draw.rectangle([0, 0, W, 26], fill=(11, 18, 32))
        draw.text((10, 7), title, fill=(245, 196, 90))
        sheet.paste(frame, (6 + (index % 2) * (W + 6), 6 + (index // 2) * (H + 6)))
    sheet.save(ROOT / "docs" / "scene-weather-preview.jpg", quality=88)
    print("saved docs/scene-weather-preview.jpg", sheet.size)


if __name__ == "__main__":
    main()
