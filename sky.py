"""Ржавая вывеска с названием игры на самом верху экрана.

Раньше здесь было нарисовано небо, но теперь небо — настоящая зимняя степь
(winter.py), и вывеска только висит над ней: ржавая полоса, тушь по краям и
буквы. Вывеска прозрачна выше полосы, поэтому фотография видна до самой
строки состояния телефона.
"""
from kivy.graphics import Color, Line, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget

RUST = (0.651, 0.251, 0.165, 1)   # вывеска: #A6402A
INK = (0.165, 0.118, 0.071, 1)    # тушь: #2A1E12
PAPER = (0.937, 0.890, 0.784, 1)  # бумага: #EFE3C8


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
    """A signboard with the name of the game, hung under the status bar."""

    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None, height=dp(60), **kwargs)
        self.period = "night"
        with self.canvas:
            self.band_colour = Color(*RUST)
            self.band = Rectangle()
            self.high_colour = Color(*INK)
            self.high = Line(width=dp(2))
            self.low_colour = Color(*INK)
            self.low = Line(width=dp(2))
        self.bind(pos=self.draw, size=self.draw)
        self.title = Label(text="[b]ЭЛИСТИНСКИЕ ПАНЕЛЬКИ[/b]", markup=True, font_size=dp(19),
                           size_hint_y=None, height=dp(34), color=PAPER,
                           halign="left", valign="middle", padding=(dp(15), 0))
        self.title.bind(width=lambda instance, value: setattr(instance, "text_size",
                                                              (value - dp(30), None)))
        # The signboard hangs at the bottom of the band; above it the winter sky shows through.
        self.add_widget(Widget())
        self.add_widget(self.title)
        self.draw()

    def set_weather(self, weather):
        """Weather is drawn by the scene now; the signboard only needs the time of day."""
        weather = weather or {}
        self.period = weather.get("period") or "night"

    def draw(self, *_):
        x, y = self.pos
        width, height = self.size
        band_height = self.title.height
        band_y = min(y + height - band_height, max(y, self.title.y))
        self.band.pos = (x, band_y)
        self.band.size = (width, band_height)
        self.high.points = [x, band_y + band_height, x + width, band_y + band_height]
        self.low.points = [x, band_y, x + width, band_y]
