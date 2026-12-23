"""Живой фон игры: зимняя Элиста под снегом.

Степь медленно плывёт (эффект Кена Бёрнса), на горизонте стоит далёкий город —
панельки, хурул с золотым ободом, фонари, — по погоде из движка идёт снег или
метель, а низкое солнце греет тёплым ореолом. Всё это один холст и один такт
на сорок кадров: десятки инструкций вместо текстур и виджетов, чтобы фон не
съедал батарею.
"""
import math
import random
from pathlib import Path

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Ellipse, InstructionGroup, Line, Rectangle
from kivy.metrics import dp
from kivy.uix.widget import Widget

from sky import effect

PICTURE = Path(__file__).with_name("pictures") / "elista_winter.jpg"
# Тушь поверх фотографии: к ночи гуще, чтобы карточки читались на любом фоне.
VEIL = {"morning": 0.26, "day": 0.22, "evening": 0.32, "night": 0.46}
GOLD = (0.99, 0.80, 0.42)
LAMP = (1.0, 0.86, 0.56)
INK = (0.06, 0.06, 0.07)
# Сколько снега и какой ветер: погода та же, что называет движок.
SNOW = {"snow": 66, "storm": 104, "rain": 0, "fog": 22, "clouds": 32,
        "wind": 44, "clear": 30, "heat": 0}
WIND = {"storm": 150, "wind": 70, "snow": 44, "fog": 10, "clouds": 20,
        "clear": 8, "rain": 0, "heat": 0}


class WinterScene(Widget):
    """Фон: степь, далёкий город, снег и свет низкого солнца."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.period, self.weather = "evening", "clear"
        self.rng = random.Random(11)
        self.t = 0.0
        self.frame = 0
        self.base = (1.0, 1.0)
        self.flakes, self.windows, self.lamps = [], [], []
        self.texture = self._load()
        self.town = InstructionGroup()
        self.snow = InstructionGroup()
        with self.canvas:
            self.photo = Rectangle(texture=self.texture)
            self.veil_colour = Color(0.04, 0.03, 0.04, VEIL["evening"])
            self.veil = Rectangle()
            self.glow_colour = Color(*(GOLD + (0.0,)))
            self.glow = Ellipse(size=(0, 0))
            self.sun_colour = Color(1, 0.87, 0.64, 0.0)
            self.sun = Ellipse(size=(0, 0))
            self.canvas.add(self.town)
            # Позёмка идёт поверх города: он стоит в морозной дымке, а не на сцене.
            self.fog_colour = Color(0.88, 0.92, 0.97, 0.06)
            self.fog = [Ellipse(size=(0, 0)) for _ in range(3)]
            self.canvas.add(self.snow)
        self.bind(pos=self.place, size=self.layout)
        self.set_weather({})
        Clock.schedule_interval(self.tick, 1 / 40)

    def _load(self):
        try:
            return CoreImage(str(PICTURE)).texture
        except Exception:
            return None

    # --- погода -----------------------------------------------------------
    def set_weather(self, weather):
        weather = weather or {}
        period = weather.get("period") or "night"
        self.period = period if period in VEIL else "night"
        self.weather = effect(weather.get("sky") or "")
        self.veil_colour.rgba = (0.04, 0.03, 0.04, VEIL[self.period])
        self.build_flakes()
        self.place()

    # --- раскладка --------------------------------------------------------
    def layout(self, *_):
        width, height = self.width, self.height
        texture = self.texture
        if not (width and height and texture and texture.size[0] and texture.size[1]):
            return
        iw, ih = texture.size
        # Фотография накрывает экран с запасом: этот запас и уходит в дрейф.
        k = max(width / iw, height / ih) * 1.12
        self.base = (iw * k, ih * k)
        self.build_town()
        self.build_fog()
        self.place()

    def horizon(self):
        """Линия горизонта фотографии: по ней ставится город."""
        return self.y + self.height * 0.565

    def build_town(self):
        """Далёкая Элиста: панельки, хурул, фонари — мягкий силуэт, а не декорация."""
        self.town.clear()
        self.windows, self.lamps = [], []
        width, height = self.width, self.height
        if not (width and height):
            return
        rng = random.Random(9)
        horizon = self.horizon()
        # Хурул: тёмный силуэт с золотым ободом.
        dome_x, dome_w, dome_body = self.x + width * 0.27, width * 0.055, dp(24)
        self.town.add(Color(*(INK + (0.62,))))
        self.town.add(Ellipse(pos=(dome_x - dome_w / 2, horizon + dome_body - dome_w / 2),
                              size=(dome_w, dome_w)))
        self.town.add(Color(0.78, 0.61, 0.24, 0.55))
        self.town.add(Line(width=dp(1.2), ellipse=(dome_x - dome_w / 2,
                                                   horizon + dome_body - dome_w / 2,
                                                   dome_w, dome_w)))
        self.town.add(Color(*(INK + (0.62,))))
        self.town.add(Rectangle(pos=(dome_x - dome_w / 2, horizon), size=(dome_w, dome_body)))
        # Панельки: узкие высокие коробки с редкими тёплыми окнами.
        x = self.x - dp(20)
        while x < self.x + width + dp(20):
            block = rng.uniform(0.040, 0.085) * width
            tall = rng.uniform(0.022, 0.048) * height
            base = horizon + rng.uniform(0, dp(3))
            self.town.add(Color(*(INK + (0.58,))))
            self.town.add(Rectangle(pos=(x, base - tall), size=(block, tall)))
            self.town.add(Color(0.80, 0.84, 0.89, 0.20))   # снег на крыше
            self.town.add(Rectangle(pos=(x - dp(1), base - tall - dp(2)),
                                    size=(block + dp(2), dp(2))))
            cols = max(2, int(block / dp(20)))
            rows = max(1, int(tall / dp(24)))
            for col in range(cols):
                for row in range(rows):
                    if rng.random() < 0.55:
                        continue
                    wx = x + (col + 0.5) * block / cols - dp(1.3)
                    wy = base - tall + (row + 0.3) * tall / rows - dp(1.8)
                    colour = Color(*(LAMP + (0.0,)))
                    self.town.add(colour)
                    self.town.add(Rectangle(pos=(wx, wy), size=(dp(2.6), dp(3.6))))
                    self.windows.append({"colour": colour,
                                         "phase": rng.uniform(0, 6.3),
                                         "speed": rng.uniform(0.2, 1.1)})
            x += block + rng.uniform(0.006, 0.026) * width
        # Фонари вдоль дороги: три тёплые точки в морозной дымке.
        for step in range(3):
            lamp_x = self.x + width * (0.16 + 0.34 * step)
            self.town.add(Color(0.07, 0.07, 0.08, 0.75))
            self.town.add(Line(points=[lamp_x, horizon, lamp_x, horizon - dp(38)], width=dp(1.4)))
            colour = Color(*(LAMP + (0.0,)))
            self.town.add(colour)
            self.town.add(Ellipse(pos=(lamp_x - dp(3.5), horizon - dp(44)), size=(dp(7), dp(7))))
            self.lamps.append({"colour": colour, "phase": step * 1.7})

    def build_fog(self):
        """Полосы позёмки у горизонта: город должен тонуть в дымке."""
        width, height = self.width, self.height
        for index, ellipse in enumerate(self.fog):
            ellipse.size = (width * 1.15, dp(34) + dp(12) * index)
            ellipse.pos = (self.x - width * 0.25, self.horizon() - dp(24) + dp(6) * index)
        self.fog_colour.a = 0.075 if self.weather in ("fog", "snow", "storm", "clouds") else 0.045

    def build_flakes(self):
        self.snow.clear()
        self.flakes = []
        width, height = max(self.width, dp(320)), max(self.height, dp(480))
        # Дальний снег: мелкий и частый.
        for _ in range(SNOW.get(self.weather, 30)):
            self._flake(width, height, dp(self.rng.uniform(1.3, 3.2)),
                        self.rng.uniform(0.26, 0.75), self.rng.uniform(10, 46),
                        self.rng.uniform(5, 18))
        # Ближние хлопья: крупные и мягкие, они и дают глубину кадру.
        for _ in range(14):
            self._flake(width, height, dp(self.rng.uniform(5, 10)),
                        self.rng.uniform(0.10, 0.22), self.rng.uniform(40, 80),
                        self.rng.uniform(16, 34))

    def _flake(self, width, height, size, alpha, speed, sway):
        colour = Color(1, 1, 1, alpha)
        flake = Ellipse(size=(size, size))
        self.snow.add(colour)
        self.snow.add(flake)
        self.flakes.append({"instr": flake, "x": self.rng.uniform(0, width),
                            "y": self.rng.uniform(0, height), "size": size,
                            "vy": -dp(speed), "phase": self.rng.uniform(0, 6.3),
                            "sway": dp(sway)})

    def place(self, *_):
        """Поставить всё на место без ожидания кадра: при старте и повороте экрана."""
        self.tick(0)

    # --- кадр -------------------------------------------------------------
    def tick(self, dt):
        width, height = self.width, self.height
        if not (width and height):
            return
        self.t += dt
        self.frame += 1
        # Степь плывёт: медленно, на пару пальцев, но экран перестаёт быть картинкой.
        bw, bh = self.base
        drift_x = math.sin(self.t / 15.0) * dp(10)
        drift_y = math.cos(self.t / 19.0) * dp(7)
        px = self.x + (width - bw) / 2 + drift_x
        py = self.y + (height - bh) / 2 + drift_y
        self.photo.pos = (px, py)
        self.photo.size = (bw, bh)
        self.veil.pos = self.pos
        self.veil.size = self.size
        # Низкое солнце: ореол дышит, как в морозном воздухе.
        pulse = 0.5 + 0.5 * math.sin(self.t / 3.7)
        night = self.period == "night"
        sun_x = px + bw * 0.5
        sun_y = py + bh * 0.60
        reach = dp(190)
        self.glow.size = (reach, reach)
        self.glow.pos = (sun_x - reach / 2, sun_y - reach / 2)
        self.glow_colour.a = (0.03 + 0.04 * pulse) * (0.4 if night else 1.0)
        sun = dp(30) + dp(4) * pulse
        self.sun.size = (sun, sun)
        self.sun.pos = (sun_x - sun / 2, sun_y - sun / 2)
        self.sun_colour.a = (0.06 + 0.05 * pulse) * (0.4 if night else 1.0)
        # Позёмка ползёт вдоль горизонта.
        for index, ellipse in enumerate(self.fog):
            shift = math.sin(self.t / (11.0 + 3 * index) + index) * width * 0.10
            ellipse.pos = (self.x - width * 0.25 + shift,
                           self.horizon() - dp(24) + dp(6) * index)
        # Окна и фонари живут, но дёшево — раз в три кадра.
        if not self.frame % 3:
            for window in self.windows:
                window["colour"].a = 0.16 + 0.46 * (0.5 + 0.5 * math.sin(
                    self.t * window["speed"] + window["phase"]))
            for lamp in self.lamps:
                lamp["colour"].a = 0.55 + 0.30 * (0.5 + 0.5 * math.sin(
                    self.t * 0.7 + lamp["phase"]))
        # Снег по погоде.
        wind = WIND.get(self.weather, 10)
        for flake in self.flakes:
            flake["y"] += flake["vy"] * dt
            flake["x"] += (wind + math.sin(self.t * 1.3 + flake["phase"]) * flake["sway"]) * dt
            if flake["y"] < -dp(12):
                flake["y"] = height + dp(12)
                flake["x"] = self.rng.uniform(0, width)
            if flake["x"] < -dp(16):
                flake["x"] = width + dp(10)
            elif flake["x"] > width + dp(16):
                flake["x"] = -dp(10)
            flake["instr"].pos = (self.x + flake["x"], self.y + flake["y"])
