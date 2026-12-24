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

GLASS = (0.086, 0.129, 0.227, 0.92)  # тёмное стекло шапки: #16213A
LINE = (0.192, 0.271, 0.420, 1)      # обводка: #31456B
PAPER = (0.918, 0.941, 0.980, 1)     # текст: #EAF0FA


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
        super().__init__(orientation="vertical", size_hint_y=None, height=dp(52), **kwargs)
        self.period = "night"
        with self.canvas:
            self.band_colour = Color(*GLASS)
            self.band = Rectangle()
            self.high_colour = Color(*LINE)
            self.high = Line(width=dp(1))
            self.low_colour = Color(*LINE)
            self.low = Line(width=dp(1))
        self.bind(pos=self.draw, size=self.draw)
        self.title = Label(text="[b]ЭЛИСТИНСКИЕ ПАНЕЛЬКИ[/b]", markup=True, font_size=dp(17),
                           size_hint_y=None, height=dp(38), color=PAPER,
                           halign="left", valign="middle", padding=(dp(16), 0))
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
        self.band.pos = (x, y)
        self.band.size = (width, height)
        self.high.points = [x, y + height, x + width, y + height]
        self.low.points = [x, y, x + width, y]
