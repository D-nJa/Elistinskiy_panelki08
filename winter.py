"""Живая сцена игры: зимняя Элиста, погода и свет в окнах.

Фон — нарисованная Элиста: панельки в снегу, хурул на холме, фонари. Сцена
меняется по времени суток (день, вечер, ночь) плавным переходом, а поверх идёт
погода из движка: снег, метель, дождь, облака, туман и марево в жару. В окнах
панелек живёт свет: они зажигаются и гаснут по одному, а не все сразу — где
именно горят окна, знает `windows.json` (его находит `windows.py`). Сверху и
снизу кадр затемнён, чтобы панели интерфейса читались на любом фоне.

Всё это один холст и один такт на сорок кадров: десятки инструкций вместо
текстур на кадр и виджетов, чтобы сцена не съедала батарею.
"""
import math
import random
from pathlib import Path

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Ellipse, InstructionGroup, Line, Rectangle, RoundedRectangle
from kivy.graphics.texture import Texture
from kivy.logger import Logger
from kivy.metrics import dp
from kivy.uix.widget import Widget

import scene as scenery
import windows

FOLDER = Path(__file__).with_name("pictures")
FALLBACK = FOLDER / "elista_winter.jpg"
WARM = (1.0, 0.78, 0.42)     # свет фонарей и окон

def soft_blob(size=64):
    """Мягкое пятно с прозрачными краями — из таких и собирается облачность.

    Раньше каждое облако было одним огромным эллипсом: на экране это читалось
    как серая клякса с чёткой дугой. Пятно с плавной альфой даёт мягкий край,
    а несколько пятен вместе — облако. Текстура 64×64, рисуется один раз.
    """
    try:
        texture = Texture.create(size=(size, size), colorfmt="rgba")
    except Exception:
        Logger.warning("Scene: мягкую текстуру для облаков сделать не вышло")
        return None
    pixels = bytearray()
    middle = (size - 1) / 2.0
    for y in range(size):
        for x in range(size):
            reach = math.hypot((x - middle) / middle, (y - middle) / middle)
            if reach >= 1.0:
                pixels += b"\x00\x00\x00\x00"
            else:
                pixels += bytes((255, 255, 255, int(255 * (1.0 - reach) ** 2)))
    texture.blit_buffer(bytes(pixels), colorfmt="rgba", bufferfmt="ubyte")
    return texture


class WinterScene(Widget):
    """Сцена: нарисованная Элиста, погода поверх, свет и затемнение по краям."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.period, self.weather = "night", "clear"
        self.scene_name = None
        self.textures = {}
        self.movers, self.shade = [], []
        self.rng = random.Random(11)
        self.t = 0.0
        # Погода — отдельная настройка: выключили, эффекты уходят, сцена остаётся.
        self.effects = True
        self.wind = 0.0        # ветер на этом кадре: порывы, а не ровный поток
        self.gust = 0.0        # сила текущего порыва
        self.flash_alpha = 0.0 # вспышка молнии в грозу
        self.base = (1.0, 1.0)
        self.precip = InstructionGroup()
        self.window_spots = windows.load()
        self.window_rng = random.Random(7)
        self.live = []         # живые окна этой сцены
        self.clouds = []       # тёмные облака, ползут по небу
        self.bands = []        # марево над асфальтом
        self.fog_colour = None
        self.fog_rect = None
        self.windows_pending = False   # окна новой сцены ждут, пока догорит переход
        with self.canvas:
            self.low_colour = Color(1, 1, 1, 1)
            self.low = Rectangle()
            self.high_colour = Color(1, 1, 1, 0)
            self.high = Rectangle()
            # Слои поверх картинки: облака, живые окна, туман и марево.
            # Каждый — своя группа, чтобы погоду можно было погасить одной кнопкой.
            self.cloud_layer = InstructionGroup()
            self.canvas.add(self.cloud_layer)
            self.window_layer = InstructionGroup()
            self.canvas.add(self.window_layer)
            self.air_layer = InstructionGroup()
            self.canvas.add(self.air_layer)
            # Затемнение сверху и снизу: четыре полосы вместо градиента, это дёшево.
            for step in range(8):
                alpha = (0.36, 0.26, 0.16, 0.08)[step] if step < 4 else (0.34, 0.22, 0.12, 0.05)[step - 4]
                self.shade.append((Color(0.02, 0.04, 0.09, alpha), Rectangle()))
            # Тёплое свечение фонарей внизу кадра.
            self.glow_colour = Color(*(WARM + (0.0,)))
            self.glow = Ellipse(size=(0, 0))
            self.mist_colour = Color(0.86, 0.91, 0.98, 0.05)
            self.mist = [Ellipse(size=(0, 0)) for _ in range(2)]
            self.canvas.add(self.precip)
            # Звёзды ясной ночи: живые точки, а не ровная заливка.
            self.stars, self.star_colours = [], []
            for _ in range(26):
                self.star_colours.append(Color(1, 1, 1, 0))
                self.stars.append(Ellipse(size=(0, 0)))
            self.star_seed = [self.rng.uniform(0, 6.3) for _ in self.stars]
            # Вспышка молнии: один прямоугольник на весь кадр, виден только в грозу.
            self.flash_colour = Color(0.92, 0.96, 1.0, 0.0)
            self.flash = Rectangle(size=(0, 0))
            # Облака: три облака из мягких пятен ползут по небу и тают в ясный день.
            self.blob = soft_blob()
            if self.blob is not None:
                for index, (row, wide, tall) in enumerate(scenery.CLOUD_ROWS):
                    cloud = {"y": row,
                             "speed": 0.007 + 0.004 * index,
                             "phase": self.rng.uniform(0, 1),
                             "wide": wide,
                             "tall": tall,
                             # Зеркалим и притеняем по-разному: три одинаковых
                             # силуэта сразу выдают, что это одна картинка.
                             "mirror": self.rng.choice((-1.0, 1.0)),
                             "dense": self.rng.uniform(0.78, 1.0),
                             "parts": []}
                    for spot in scenery.CLOUD_SHAPE:
                        colour = Color(0.07, 0.11, 0.19, 0.0)
                        piece = Rectangle(texture=self.blob)
                        self.cloud_layer.add(colour)
                        self.cloud_layer.add(piece)
                        cloud["parts"].append({"colour": colour, "instr": piece, "spot": spot})
                    self.clouds.append(cloud)
            # Туман: одна белая пелена на весь кадр, поверх и окон, и облаков.
            self.fog_colour = Color(0.86, 0.90, 0.97, 0.0)
            self.fog_rect = Rectangle(size=(0, 0))
            self.air_layer.add(self.fog_colour)
            self.air_layer.add(self.fog_rect)
            # Марево над асфальтом: три светлые полосы, медленно поднимаются.
            for index in range(3):
                colour = Color(1.0, 0.87, 0.64, 0.0)
                band = Ellipse(size=(0, 0))
                self.air_layer.add(colour)
                self.air_layer.add(band)
                self.bands.append({"colour": colour, "instr": band,
                                   "phase": index / 3.0, "speed": 0.14 + 0.04 * index})
        self.bind(pos=self.place, size=self.layout)
        self.set_weather({})
        self.event = Clock.schedule_interval(self.tick, 1 / 40)

    # --- жизнь и сон ------------------------------------------------------
    def pause(self):
        """Приложение ушло в фон: сцена замирает, телефон не греется."""
        if self.event:
            self.event.cancel()
            self.event = None

    def resume(self):
        """Вернулись — сцена снова идёт, с того же кадра."""
        if not self.event:
            self.event = Clock.schedule_interval(self.tick, 1 / 40)

    # --- картинки ---------------------------------------------------------
    def texture(self, name):
        if name not in self.textures:
            path = FOLDER / name
            if not path.exists():
                path = FALLBACK
            try:
                self.textures[name] = CoreImage(str(path)).texture
            except Exception:
                self.textures[name] = None
        return self.textures[name]

    def select_scene(self):
        """Смена времени суток — с плавным переходом, а не рывком."""
        name = scenery.SCENES[self.period]
        if name == self.scene_name:
            return
        self.scene_name = name
        texture = self.texture(name)
        if texture is None:
            return
        if self.low.texture is None:
            self.low.texture = texture
            self.low_colour.a = 1
            self.high_colour.a = 0
            return
        self.high.texture = texture
        self.high_colour.a = 0
        # Окна новой сцены зажигаем, когда переход догорит: иначе свет висит на старом кадре.
        self.windows_pending = True
        fade = Animation(a=1, d=0.9, t="in_out_quad")
        fade.bind(on_complete=self.swap)
        fade.start(self.high_colour)

    def swap(self, *_):
        self.low.texture = self.high.texture
        self.high_colour.a = 0
        self.windows_pending = False
        self.build_windows()

    # --- живые окна -------------------------------------------------------
    def build_windows(self):
        """Зажечь окна текущего кадра.

        Окно — это прямоугольник, а не кружок: гаснет тёмной плашкой ровно по
        размеру окна, а горит тёплым прямоугольником с двумя мягкими ореолами.
        Кружки на домах выглядели наклейками, поэтому свет теперь повторяет
        форму окна, а ореол вокруг — еле заметный.
        """
        self.window_layer.clear()
        self.live = []
        if not self.effects or not self.window_spots:
            return
        picked = windows.pick(self.window_spots, self.scene_name,
                              scenery.windows_for(self.period), self.window_rng)
        for x, y, size in picked:
            if not windows.fits(x, y, size):
                continue
            dim_colour = Color(0.01, 0.02, 0.05, 0.0)
            dim = RoundedRectangle(size=(0, 0), radius=[dp(1.2)])
            glow_colour = Color(1.0, 0.86, 0.58, 0.0)
            glow = RoundedRectangle(size=(0, 0), radius=[dp(1.2)])
            halo_colour = Color(1.0, 0.82, 0.52, 0.0)
            halo = RoundedRectangle(size=(0, 0), radius=[dp(3)])
            for instruction in (dim_colour, dim, halo_colour, halo, glow_colour, glow):
                self.window_layer.add(instruction)
            self.live.append({"x": x, "y": y, "size": size,
                              "dim_colour": dim_colour, "dim": dim,
                              "halo_colour": halo_colour, "halo": halo,
                              "glow_colour": glow_colour, "glow": glow,
                              "phase": self.rng.uniform(0, 6.3),
                              "rate": self.rng.uniform(0.07, 0.20),
                              "cut": self.rng.uniform(0.35, 0.7),
                              "value": 1.0})

    # --- погода -----------------------------------------------------------
    def set_effects(self, on):
        """Настройка «погода»: выключено — ни снега, ни дождя, ни вспышек."""
        self.effects = bool(on)
        if not self.effects:
            self.precip.clear()
            self.movers = []
            self.flash_colour.a = 0.0
            for star in self.star_colours:
                star.a = 0.0
        elif not self.movers:
            self.build_precipitation()
        self.build_windows()
        self.place()
        return self.effects

    def set_weather(self, weather):
        """Погода с экрана.

        Слои пересобираются только когда погода правда поменялась: раньше каждый
        тап по кнопке заново строил сотню снежинок и окон — это была лишняя работа
        на ровном месте.
        """
        weather = weather or {}
        period = weather.get("period") or "night"
        period = period if period in scenery.SCENES else "night"
        sky = scenery.effect(weather.get("sky") or "")
        changed = period != self.period or sky != self.weather
        self.period, self.weather = period, sky
        self.select_scene()
        if changed or not self.movers:
            self.build_precipitation()
        if not self.windows_pending and (changed or not self.live):
            self.build_windows()
        self.place()

    def build_precipitation(self):
        self.precip.clear()
        self.movers = []
        if not self.effects:
            return
        width, height = max(self.width, dp(320)), max(self.height, dp(480))
        if scenery.drops(self.weather):
            # Дождь: косые штрихи, летят быстро и вбок.
            for _ in range(scenery.drops(self.weather)):
                colour = Color(0.76, 0.86, 0.97, self.rng.uniform(0.16, 0.40))
                streak = Line(width=dp(self.rng.uniform(0.8, 1.6)))
                self.precip.add(colour)
                self.precip.add(streak)
                self.movers.append({"kind": "rain", "instr": streak,
                                    "x": self.rng.uniform(0, width), "y": self.rng.uniform(0, height),
                                    "vy": -dp(self.rng.uniform(700, 1100)),
                                    "vx": -dp(self.rng.uniform(90, 220)),
                                    "length": dp(self.rng.uniform(9, 18))})
            return
        # Снег в два плана: мелкий дальний и крупные мягкие хлопья впереди.
        for _ in range(scenery.flakes(self.weather)):
            self._flake(width, height, dp(self.rng.uniform(1.3, 3.0)),
                        self.rng.uniform(0.24, 0.72), self.rng.uniform(12, 48), self.rng.uniform(5, 18))
        for _ in range(14):
            self._flake(width, height, dp(self.rng.uniform(5, 10)),
                        self.rng.uniform(0.09, 0.20), self.rng.uniform(42, 86), self.rng.uniform(16, 34))

    def _flake(self, width, height, size, alpha, speed, sway):
        colour = Color(1, 1, 1, alpha)
        flake = Ellipse(size=(size, size))
        self.precip.add(colour)
        self.precip.add(flake)
        self.movers.append({"kind": "snow", "instr": flake,
                            "x": self.rng.uniform(0, width), "y": self.rng.uniform(0, height),
                            "vy": -dp(speed), "phase": self.rng.uniform(0, 6.3),
                            "sway": dp(sway)})

    # --- раскладка --------------------------------------------------------
    def layout(self, *_):
        width, height = self.width, self.height
        texture = self.low.texture
        if not (width and height and texture and texture.size[0] and texture.size[1]):
            return
        iw, ih = texture.size
        # Картинка накрывает экран почти без запаса: масштаб 1:1, поэтому она резкая,
        # а маленький запас (4%) уходит на дыхание сцены.
        k = max(width / iw, height / ih) * 1.04
        self.base = (iw * k, ih * k)
        # Экран повернули или клавиатура съела высоту: осадки разложены в пикселях,
        # поэтому их надо разложить заново. Мелочь, но иначе снег висит полосой.
        size = (round(width), round(height))
        if size != getattr(self, "last_size", None):
            self.last_size = size
            self.build_precipitation()
        self.place()

    def place(self, *_):
        self.tick(0)

    # --- кадр -------------------------------------------------------------
    def tick(self, dt):
        width, height = self.width, self.height
        if not (width and height):
            return
        self.t += dt
        bw, bh = self.base
        # Сцена дышит: медленный дрейф на пару пальцев, как от руки оператора.
        drift_x = math.sin(self.t / 19.0) * dp(9)
        drift_y = math.cos(self.t / 23.0) * dp(6)
        px = self.x + (width - bw) / 2 + drift_x
        py = self.y + (height - bh) / 2 + drift_y
        for rect in (self.low, self.high):
            rect.pos = (px, py)
            rect.size = (bw, bh)
        # Затемнение краёв.
        band = height * 0.075
        for index, (_, rect) in enumerate(self.shade):
            if index < 4:
                rect.pos = (self.x, self.y + height - band * (4 - index))
            else:
                rect.pos = (self.x, self.y + band * (index - 4))
            rect.size = (width, band)
        # Свет фонарей: тёплое пятно внизу, дышит.
        pulse = 0.5 + 0.5 * math.sin(self.t / 4.3)
        reach = width * 0.9
        self.glow.size = (reach, reach * 0.55)
        self.glow.pos = (self.x + width * 0.12 - reach * 0.15, self.y + height * 0.10)
        self.glow_colour.a = (0.05 + 0.05 * pulse) * (1.4 if self.period == "night" else 0.7)
        # Позёмка у земли.
        for index, ellipse in enumerate(self.mist):
            shift = math.sin(self.t / (13.0 + 4 * index) + index) * width * 0.16
            ellipse.size = (width * 1.2, dp(30) + dp(14) * index)
            ellipse.pos = (self.x - width * 0.2 + shift,
                           self.y + height * (0.16 + 0.09 * index))
        self.mist_colour.a = 0.06 if self.weather in ("fog", "snow", "storm", "clouds", "rain") else 0.035
        # Ветер живой: ровный поток плюс порывы, которые приходят волной.
        base_wind = scenery.wind(self.weather) if self.effects else 0.0
        swell = 0.55 + 0.45 * math.sin(self.t / 6.7) + 0.22 * math.sin(self.t / 2.3 + 1.7)
        if self.rng.random() < 0.004 and self.weather in ("storm", "wind", "snow"):
            self.gust = self.rng.uniform(0.7, 1.8)      # налетел порыв
        self.gust = max(0.0, self.gust - dt * 0.35)
        wind = base_wind * max(0.15, swell) + base_wind * self.gust
        self.wind = wind

        # Звёзды: видны только в ясную ночь и дышат каждая в своём ритме.
        clear_night = self.effects and self.period == "night" and self.weather == "clear"
        for index, star in enumerate(self.stars):
            twinkle = 0.5 + 0.5 * math.sin(self.t * (0.9 + index % 5 * 0.13) + self.star_seed[index])
            size = dp(1.6 + index % 3)
            star.size = (size, size)
            star.pos = (self.x + width * ((index * 37 % 100) / 100),
                        self.y + height * (0.45 + ((index * 53 % 100) / 100) * 0.5))
            self.star_colours[index].a = (0.65 * twinkle if clear_night else 0.0)

        # Гроза: короткая вспышка на весь кадр, потом темнота снова.
        if self.effects and self.weather == "storm" and self.rng.random() < 0.006:
            self.flash_alpha = self.rng.uniform(0.20, 0.45)
        if self.flash_alpha > 0:
            self.flash_alpha = max(0.0, self.flash_alpha - dt * 1.8)
        self.flash_colour.a = self.flash_alpha
        self.flash.pos = (self.x, self.y)
        self.flash.size = (width, height)

        # Облака: пятна ползут по небу и дышат; в ясный день их нет вовсе.
        cloud_alpha = scenery.clouds(self.weather) if self.effects else 0.0
        tint = scenery.cloud_tint(self.period)
        for cloud in self.clouds:
            cloud["phase"] = (cloud["phase"] + dt * cloud["speed"]) % 1.0
            span = width * cloud["wide"]
            tall = height * cloud["tall"]
            left = self.x + cloud["phase"] * (width + span * 2) - span * 2
            middle = self.y + height * cloud["y"] + math.sin(self.t / 11.0 + cloud["y"] * 9) * dp(3)
            for part in cloud["parts"]:
                x, y, wide, high, share = part["spot"]
                piece = part["instr"]
                piece.size = (span * wide, tall * high)
                piece.pos = (left + span * (0.5 + x * cloud["mirror"]) - piece.size[0] / 2,
                             middle + tall * y - piece.size[1] / 2)
                colour = part["colour"]
                colour.rgba = tint + (cloud_alpha * share * cloud["dense"],)

        # Туман: белая пелена на весь кадр, дышит медленно.
        self.fog_rect.pos = (self.x, self.y)
        self.fog_rect.size = (width, height)
        self.fog_colour.a = (scenery.fog(self.weather) if self.effects else 0.0) * \
            (0.88 + 0.12 * math.sin(self.t / 11.0))

        # Марево: в жару над асфальтом поднимаются светлые полосы.
        heat_alpha = scenery.heat(self.weather) if self.effects else 0.0
        for index, band in enumerate(self.bands):
            band["phase"] = (band["phase"] + dt * band["speed"]) % 1.0
            step = band["phase"]
            band["instr"].size = (width * 1.1, dp(18))
            band["instr"].pos = (self.x - width * 0.05 + math.sin(self.t * 1.6 + index * 2.1) * dp(7),
                                 self.y + height * (0.08 + 0.30 * step))
            band["colour"].a = heat_alpha * math.sin(math.pi * step) * 0.55

        # Живые окна: светятся, гаснут и снова зажигаются — но не все сразу.
        for spot in self.live:
            spot["phase"] += dt * spot["rate"]
            wave = 0.5 + 0.5 * math.sin(spot["phase"])
            target = 1.0 if wave > spot["cut"] else 0.0
            spot["value"] += (target - spot["value"]) * min(1.0, dt * 1.7)
            value = spot["value"]
            width_of_window = max(dp(2.5), spot["size"] * bw)
            height_of_window = width_of_window * 1.35      # окно выше, чем шире
            centre_x = px + spot["x"] * bw
            centre_y = py + bh * (1.0 - spot["y"])
            # Горит: сам прямоугольник окна плюс два еле заметных ореола вокруг.
            spot["glow"].size = (width_of_window, height_of_window)
            spot["glow"].pos = (centre_x - width_of_window / 2, centre_y - height_of_window / 2)
            spot["glow_colour"].a = 0.16 * value
            spot["halo"].size = (width_of_window * 2.1, height_of_window * 1.6)
            spot["halo"].pos = (centre_x - width_of_window * 1.05,
                                centre_y - height_of_window * 0.8)
            spot["halo_colour"].a = 0.05 * value
            # Погасло: тёмная плашка точно по окну, без кругов вокруг дома.
            spot["dim"].size = (width_of_window, height_of_window)
            spot["dim"].pos = (centre_x - width_of_window / 2, centre_y - height_of_window / 2)
            spot["dim_colour"].a = 0.5 * (1.0 - value)

        # Осадки.
        for mover in self.movers:
            mover["y"] += mover["vy"] * dt
            if mover["kind"] == "snow":
                mover["phase"] = mover.get("phase", 0) + dt * 1.3
                mover["x"] += (wind + math.sin(mover["phase"]) * mover["sway"]) * dt
            else:
                mover["x"] += mover["vx"] * dt
            if mover["y"] < -dp(20):
                mover["y"] = height + dp(20)
                mover["x"] = self.rng.uniform(0, width)
            if mover["x"] < -dp(24):
                mover["x"] = width + dp(12)
            elif mover["x"] > width + dp(24):
                mover["x"] = -dp(12)
            if mover["kind"] == "rain":
                mover["instr"].points = [self.x + mover["x"], self.y + mover["y"],
                                         self.x + mover["x"] - dp(3), self.y + mover["y"] + mover["length"]]
            else:
                mover["instr"].pos = (self.x + mover["x"], self.y + mover["y"])
