"""The sky above the game: the colour of the time of day and the weather of the game.

winter510.weather() gives the players a forecast every three hours, so the snow, rain,
wind or fog here are the same weather the game talks about. Everything is drawn on a
few canvas instructions and moved by one clock tick, so the effects cost little.
"""
import math
import random
from pathlib import Path

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, InstructionGroup, Line, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex

from symbols import markup

# Zenith and horizon for every time of day: dark enough for the text to stay readable.
PALETTE = {
    "morning": ("#152434", "#2A4E58"),
    "day": ("#12262E", "#2A5A5E"),
    "evening": ("#261C2A", "#5C3A33"),
    "night": ("#070D15", "#12222F"),
}
RUST = (0.651, 0.251, 0.165, 1)   # вывеска: #A6402A
INK = (0.165, 0.118, 0.071, 1)    # тушь: #2A1E12
PAPER = (0.937, 0.890, 0.784, 1)  # бумага: #EFE3C8
BANDS = 40  # the sky is a gradient of flat bands: cheaper and safer than a mesh
# Elista on the horizon: panel houses, the golden hurul, camels on the steppe.
SKYLINE = Path(__file__).with_name("pictures") / "elista_sky.png"
TINT = {"morning": (0.92, 0.95, 1, 0.92), "day": (1, 1, 1, 0.92),
        "evening": (1, 0.88, 0.78, 0.95), "night": (0.5, 0.58, 0.7, 0.9)}


def effect(sky):
    """What to draw for a forecast like '🌧 Дождь · +12°C'."""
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


class Sky(BoxLayout):
    """A band of sky with the name of the game and the forecast in it."""

    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None, height=dp(84), **kwargs)
        self.period, self.effect, self.rng = "night", "clear", random.Random(7)
        self.band_colours, self.band_rects = [], []
        self.movers, self.particles = [], InstructionGroup()
        with self.canvas:
            for _ in range(BANDS):
                self.band_colours.append(Color(0, 0, 0, 1))
                self.band_rects.append(Rectangle())
            self.glow_colour = Color(1, 1, 1, 0.10)
            self.glow = Ellipse(size=(dp(90), dp(90)))
            self.orb_colour = Color(1, 1, 1, 0.85)
            self.orb = Ellipse(size=(dp(20), dp(20)))
            self.star_colour = Color(1, 1, 1, 0.7)
            self.stars = [Ellipse(size=(dp(1.6), dp(1.6))) for _ in range(6)]
            self.cloud_colour = Color(0.75, 0.8, 0.85, 0.12)
            self.clouds = [Ellipse() for _ in range(2)]
            self.skyline_colour = Color(1, 1, 1, 0.92)
            self.skyline = Rectangle(source=str(SKYLINE)) if SKYLINE.exists() else None
            if self.skyline:
                self.skyline.texture = None  # loaded once the widget has a size
            if self.skyline:
                self.canvas.add(self.skyline)
            self.band_colour = Color(*RUST)
            self.band = Rectangle()
            self.canvas.add(self.band)
            self.band_edge_colour = Color(*INK)
            self.band_edge = Line(width=dp(2))
            self.canvas.add(self.band_edge)
            self.edge_colour = Color(*INK)
            self.edge = Line(width=dp(2))
            self.canvas.add(self.edge)
            self.canvas.add(self.particles)
        self.bind(pos=self.draw, size=self.draw)
        Window.bind(on_resize=self.draw)
        self.title = Label(text="[b]ЭЛИСТИНСКИЕ ПАНЕЛЬКИ[/b]", markup=True, font_size=dp(17),
                           size_hint_y=None, height=dp(32), color=PAPER,
                           halign="left", valign="middle", padding=(dp(15), 0))
        self.title.bind(width=lambda instance, value: setattr(instance, "text_size", (value - dp(30), None)))
        # The signboard sits at the bottom of the sky, the town and the sun above it.
        self.add_widget(Widget())
        self.add_widget(self.title)
        self.draw()
        self.set_weather({})
        Clock.schedule_interval(self.tick, 1 / 30)

    # The palette and the weather come from the game, once per screen.
    def set_weather(self, weather):
        weather = weather or {}
        period = weather.get("period") or "night"
        forecast = weather.get("sky") or ""
        self.period = period if period in PALETTE else "night"
        new = effect(forecast)
        if new != self.effect:
            self.effect = new
            self.build_particles()
        self.draw()

    def draw(self, *_):
        x, y = self.pos
        width, height = self.size
        top, bottom = (get_color_from_hex(c) for c in PALETTE[self.period])
        band = height / BANDS
        for k, (colour, rect) in enumerate(zip(self.band_colours, self.band_rects)):
            part = k / (BANDS - 1)
            colour.rgba = [top[i] + (bottom[i] - top[i]) * part for i in range(3)] + [1]
            rect.pos = (x, y + k * band)
            rect.size = (width, band + 1)
        # The sun, or the moon and a few stars.
        day = self.period in ("morning", "day")
        self.orb_colour.rgba = get_color_from_hex("#FFD27A") + [0.9] if day else [0.92, 0.94, 0.86, 0.85]
        self.glow_colour.rgba = get_color_from_hex("#FFD27A") + [0.13] if day else [0.85, 0.9, 1, 0.08]
        orb_x, orb_y = x + width - dp(52), y + height - dp(42)
        self.orb.pos = (orb_x, orb_y)
        self.glow.pos = (orb_x - dp(35), orb_y - dp(35))
        # Вывеска: ржавая полоса под названием и тушь по краям.
        band_height = self.title.height
        band_y = min(y + height - band_height, max(y, self.title.y))
        self.band.pos = (x, band_y)
        self.band.size = (width, band_height)
        self.band_edge.points = [x, band_y, x + width, band_y]
        self.edge.points = [x, y, x + width, y]
        for index, star in enumerate(self.stars):
            star.size = (dp(2), dp(2))
            star.pos = (x + width * (0.55 + 0.05 * index), y + height * (0.62 + 0.04 * (index % 4)))
        self.star_colour.a = 0.0 if day else 0.55
        cloudy = self.effect in ("clouds", "rain", "storm", "snow", "fog")
        for index, cloud in enumerate(self.clouds):
            cloud.size = (width * 0.44, dp(13)) if cloudy else (0, 0)
            cloud.pos = (x + width * (0.06 + 0.44 * index), y + height * (0.50 + 0.14 * (index % 2)))
        self.cloud_colour.a = 0.10 if cloudy else 0.0
        for mover in self.movers:
            mover["x"] = min(max(mover["x"], 0), width)
        self.place_movers()
        self.place_skyline()

    def place_skyline(self):
        """The town sits on the horizon line: as wide as the widget."""
        rect = self.skyline
        if not rect or not self.width:
            return
        if not rect.texture:
            rect.texture = self._load_skyline()
        if not rect.texture:
            return
        x, y = self.pos
        rect.size = (self.width, max(dp(24), self.height * 0.66))
        rect.pos = (x, y)
        self.skyline_colour.rgba = TINT.get(self.period, (1, 1, 1, 0.9))

    def _load_skyline(self):
        from kivy.core.image import Image as CoreImage
        try:
            return CoreImage(str(SKYLINE)).texture
        except Exception:
            return None

    def place_movers(self):
        width, height = self.size
        for mover in self.movers:
            if mover["x"] < -dp(30) or mover["x"] > width + dp(30):
                mover["x"] = self.rng.uniform(0, max(width, 1))
            mover["y"] = min(max(mover["y"], 0), height)
            if mover["kind"] == "rain":
                mover["instr"].points = [mover["x"], mover["y"],
                                         mover["x"] - dp(2), mover["y"] + mover["length"]]
            elif mover["kind"] == "wind":
                mover["instr"].points = [mover["x"], mover["y"], mover["x"] + mover["length"], mover["y"]]
            else:
                mover["instr"].pos = (mover["x"], mover["y"])

    def build_particles(self):
        self.particles.clear()
        self.movers = []
        width, height = max(self.width, dp(200)), max(self.height, dp(104))
        kind = self.effect
        count = {"snow": 26, "storm": 30, "rain": 26, "wind": 14, "fog": 4, "heat": 8}.get(kind, 0)
        for index in range(count):
            x = self.rng.uniform(0, width)
            y = self.rng.uniform(0, height)
            if kind in ("storm", "rain"):
                length = dp(self.rng.uniform(8, 15))
                speed = -dp(self.rng.uniform(420, 620))
                self.particles.add(Color(0.72, 0.84, 0.95, 0.32))
                self.particles.add(mover := Line(width=dp(1.1)))
                self.movers.append({"kind": "rain", "instr": mover, "x": x, "y": y,
                                    "vx": -dp(60), "vy": speed, "length": length})
            elif kind == "snow":
                size = dp(self.rng.uniform(1.4, 2.8))
                self.particles.add(Color(1, 1, 1, self.rng.uniform(0.35, 0.75)))
                self.particles.add(mover := Ellipse(size=(size, size)))
                self.movers.append({"kind": "snow", "instr": mover, "x": x, "y": y,
                                    "vx": 0, "vy": -dp(self.rng.uniform(18, 45)),
                                    "drift": self.rng.uniform(8, 26), "phase": self.rng.uniform(0, 6)})
            elif kind == "wind":
                length = dp(self.rng.uniform(14, 40))
                self.particles.add(Color(0.85, 0.9, 0.95, self.rng.uniform(0.08, 0.2)))
                self.particles.add(mover := Line(width=dp(1)))
                self.movers.append({"kind": "wind", "instr": mover, "x": x, "y": y,
                                    "vx": -dp(self.rng.uniform(180, 340)), "vy": 0, "length": length})
            elif kind == "fog":
                size = dp(self.rng.uniform(90, 150))
                self.particles.add(Color(0.85, 0.9, 0.93, 0.035))
                self.particles.add(mover := Ellipse(size=(size, size * 0.35)))
                self.movers.append({"kind": "fog", "instr": mover, "x": x, "y": self.rng.uniform(0, height),
                                    "vx": -dp(self.rng.uniform(6, 16)), "vy": 0})
            elif kind == "heat":
                size = dp(self.rng.uniform(1.5, 3))
                self.particles.add(Color(1, 0.94, 0.7, 0.22))
                self.particles.add(mover := Ellipse(size=(size, size)))
                self.movers.append({"kind": "snow", "instr": mover, "x": x, "y": y,
                                    "vx": 0, "vy": dp(self.rng.uniform(10, 22)),
                                    "drift": self.rng.uniform(4, 10), "phase": self.rng.uniform(0, 6)})
        self.place_movers()

    def tick(self, _dt):
        if not self.movers:
            return
        step = 1 / 30
        width, height = max(self.width, 1), max(self.height, 1)
        for mover in self.movers:
            mover["x"] += mover["vx"] * step
            mover["y"] += mover["vy"] * step
            if mover["kind"] == "snow":
                mover["phase"] += step * 1.6
                mover["x"] += math.sin(mover["phase"]) * mover["drift"] * step
            if mover["y"] < 0:
                mover["y"] = height
                mover["x"] = self.rng.uniform(0, width)
            elif mover["y"] > height:
                mover["y"] = 0
            if mover["x"] < -dp(40):
                mover["x"] = width + dp(20)
            elif mover["x"] > width + dp(40):
                mover["x"] = -dp(20)
        self.place_movers()
