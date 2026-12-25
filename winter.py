"""Живая сцена игры: зимняя Элиста, снег, дождь и свет в окнах.

Фон — нарисованная Элиста: панельки в снегу, хурул на холме, фонари. Сцена
меняется по времени суток (день, вечер, ночь) плавным переходом, а поверх идёт
погода из движка: снег, метель, дождь, туман. Сверху и снизу кадр затемнён,
чтобы панели интерфейса читались на любом фоне.

Всё это один холст и один такт на сорок кадров: десятки инструкций вместо
текстур на кадр и виджетов, чтобы сцена не съедала батарею.
"""
import math
import random
from pathlib import Path

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Ellipse, InstructionGroup, Line, Rectangle
from kivy.metrics import dp
from kivy.uix.widget import Widget

SCENES = {"morning": "scene_day.jpg", "day": "scene_day.jpg",
          "evening": "scene_evening.jpg", "night": "scene_night.jpg"}
FOLDER = Path(__file__).with_name("pictures")
FALLBACK = FOLDER / "elista_winter.jpg"
WARM = (1.0, 0.78, 0.42)     # свет фонарей и окон
SNOW = {"snow": 66, "storm": 96, "rain": 0, "fog": 20, "clouds": 30,
        "wind": 44, "clear": 28, "heat": 0}
RAIN = {"rain": 96, "storm": 140}
WIND = {"storm": 190, "wind": 80, "snow": 46, "fog": 10, "clouds": 20,
        "clear": 8, "rain": 60, "heat": 0}


def effect(sky):
    """What the weather of the game looks like: '🌧 Дождь · +12°C' → 'rain'."""
    if "Метель" in sky or "Снег" in sky or "Мороз" in sky:
        return "snow"
    if "Гроза" in sky:
        return "storm"
    if "Дождь" in sky or "Морось" in sky:
        return "rain"
    if "Ветер" in sky:
        return "wind"
    if "Жара" in sky:
        return "heat"
    if "Туман" in sky:
        return "fog"
    if "Облачно" in sky:
        return "clouds"
    return "clear"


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
        with self.canvas:
            self.low_colour = Color(1, 1, 1, 1)
            self.low = Rectangle()
            self.high_colour = Color(1, 1, 1, 0)
            self.high = Rectangle()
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
        self.bind(pos=self.place, size=self.layout)
        self.set_weather({})
        Clock.schedule_interval(self.tick, 1 / 40)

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
        name = SCENES[self.period]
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
        fade = Animation(a=1, d=0.9, t="in_out_quad")
        fade.bind(on_complete=self.swap)
        fade.start(self.high_colour)

    def swap(self, *_):
        self.low.texture = self.high.texture
        self.high_colour.a = 0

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
        self.place()
        return self.effects

    def set_weather(self, weather):
        weather = weather or {}
        period = weather.get("period") or "night"
        self.period = period if period in SCENES else "night"
        self.weather = effect(weather.get("sky") or "")
        self.select_scene()
        self.build_precipitation()
        self.place()

    def build_precipitation(self):
        self.precip.clear()
        self.movers = []
        if not self.effects:
            return
        width, height = max(self.width, dp(320)), max(self.height, dp(480))
        if self.weather in RAIN:
            # Дождь: косые штрихи, летят быстро и вбок.
            for _ in range(RAIN[self.weather]):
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
        for _ in range(SNOW.get(self.weather, 28)):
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
        base_wind = WIND.get(self.weather, 10) if self.effects else 0.0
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
