import os
import re
from pathlib import Path

from kivy.config import Config

# Nothing here needs more: fewer frames mean less battery and a cooler phone.
Config.set("graphics", "maxfps", "45")

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.logger import Logger
from kivy.metrics import dp, sp
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.stencilview import StencilView
from kivy.uix.textinput import TextInput
from kivy.utils import get_color_from_hex, platform

from offline_engine import OfflineGame
from pretty import chips, format_answer, rows_for
from sky import Sky

BACKGROUND = Path(__file__).with_name("pictures") / "elista_bg.jpg"
from symbols import decorate, markup

# Плакат девяностых: бумага, тушь, ржавчина и тёмное золото. Тень жёсткая, рамки толстые.
COLOURS = {
    "paper": "#F4EAD4",
    "paper_dark": "#DFCBA2",     # кнопки: тёплая бумага, на тон темнее карточек
    "paper_press": "#CDB890",
    "stamp": "#9C6A16",          # сургучная печать: кнопка отправки
    "ink": "#2A1E12",
    "ink_soft": "#6E5C43",
    "rust": "#A6402A",
    "gold": "#9C6A16",
    "teal": "#3E6B63",
    "deep": "#0B141B",
}
SHADOW = 3  # px of the hard shadow under the panels


def colour(name, alpha=1.0):
    red, green, blue, _ = get_color_from_hex(COLOURS[name])
    return [red, green, blue, alpha]


class Rounded:
    """A paper panel with a thick edge and a hard shadow, drawn behind a widget."""

    radius = 6

    def build_panel(self, fill, edge, width=2):
        self.radius = dp(self.radius)
        with self.canvas.before:
            self.shadow_colour = Color(0.06, 0.04, 0.02, 0.5)
            self.shadow = RoundedRectangle(radius=[self.radius])
            self.fill_colour = Color(*fill)
            self.fill = RoundedRectangle(radius=[self.radius])
            self.edge_colour = Color(*edge)
            self.edge = Line(rounded_rectangle=(0, 0, 0, 0, self.radius), width=width)
        self.bind(pos=self.paint_panel, size=self.paint_panel)

    def paint_panel(self, *_):
        offset = dp(SHADOW)
        self.shadow.pos = (self.x + offset, self.y - offset)
        self.shadow.size = self.size
        self.fill.pos, self.fill.size = self.pos, self.size
        self.edge.rounded_rectangle = (self.x, self.y, self.width, self.height, self.radius)


class CardLabel(Rounded, Label):
    """Ответ игры: бумажный лист с толстой рамкой."""

    radius = 8

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_panel(colour("paper"), colour("ink"))


class PanelButton(Rounded, Button):
    """A button of the game: rounded, thin edge, a warm press."""

    radius = 8

    def __init__(self, primary=False, **kwargs):
        kwargs.setdefault("background_normal", "")
        kwargs.setdefault("background_down", "")
        kwargs.setdefault("background_color", (0, 0, 0, 0))
        kwargs.setdefault("markup", True)
        kwargs.setdefault("shorten", True)
        kwargs.setdefault("bold", True)
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        kwargs.setdefault("font_size", sp(14))
        kwargs.setdefault("color", colour("paper") if primary else colour("ink"))
        super().__init__(**kwargs)
        self.primary = primary
        self.build_panel(colour("stamp") if primary else colour("paper_dark"), colour("ink"))
        self.bind(state=self.paint_state)
        self.bind(width=lambda instance, value: setattr(instance, "text_size", (value - dp(14), None)))
        self.bind(text=self.fit_label)
        self.fit_label(self, self.text)

    def fit_label(self, instance, text):
        """Long captions like ХАРАКТЕРИСТИКИ get a smaller face, not an ellipsis."""
        plain = re.sub(r"\[[^\]]*\]", "", text or "")
        instance.font_size = sp(12) if len(plain) > 15 else sp(14)

    def paint_state(self, *_):
        pressed = self.state == "down"
        if self.primary:
            self.fill_colour.rgba = colour("ink") if pressed else colour("stamp")
        else:
            self.fill_colour.rgba = colour("paper_press") if pressed else colour("paper_dark")
        # Нажали — тень пропала, кнопка легла на бумагу.
        self.shadow_colour.a = 0.0 if pressed else 0.5


class PanelInput(Rounded, TextInput):
    """The command field: the same panel, with a lamp-coloured cursor."""

    radius = 8

    def __init__(self, **kwargs):
        kwargs.setdefault("background_normal", "")
        kwargs.setdefault("background_active", "")
        kwargs.setdefault("background_color", (0, 0, 0, 0))
        kwargs.setdefault("foreground_color", colour("ink"))
        kwargs.setdefault("cursor_color", colour("rust"))
        kwargs.setdefault("hint_text_color", colour("ink_soft"))
        kwargs.setdefault("font_size", sp(15))
        kwargs.setdefault("padding", [dp(14), dp(13), dp(14), dp(13)])
        super().__init__(**kwargs)
        self.build_panel(colour("paper"), colour("ink"))


CHIP_COLOURS = {"money": "#9C6A16", "health": "#A6402A", "energy": "#3E6B63", "weather": "#6E5C43"}


class Chip(Rounded, Label):
    """Одна плашка состояния: деньги, здоровье, энергия, погода."""

    radius = 6

    def __init__(self, text, kind="weather", **kwargs):
        super().__init__(text=markup(text), markup=True, font_size=sp(13), bold=True,
                         size_hint=(None, None), height=dp(32), halign="center", valign="middle",
                         padding=(dp(11), 0),
                         color=get_color_from_hex(CHIP_COLOURS.get(kind, "#6E5C43")), **kwargs)
        self.build_panel(colour("paper"), colour("ink"))
        self.bind(texture_size=self.fit_text)

    def fit_text(self, *_):
        """Плашка по длине надписи, а не во всю ширину: их видно как показатели."""
        width = max(dp(46), self.texture_size[0])
        if abs(width - self.width) > 0.5:
            self.width = width


class ChipRow(BoxLayout):
    """Панель состояния над ответом: плашки по длине надписи, пустая — не занимает места."""

    def __init__(self, **kwargs):
        super().__init__(orientation="horizontal", spacing=dp(7), size_hint_y=None, height=0,
                         padding=(0, 0), **kwargs)

    def show(self, values):
        self.clear_widgets()
        for text, kind in values[:3]:
            self.add_widget(Chip(text, kind))
        self.height = dp(32) if values else 0


class PictureFrame(StencilView):
    """The picture of the screen, cut out by a rounded window."""

    def __init__(self, **kwargs):
        super().__init__(size_hint_y=None, height=0, **kwargs)
        self.image = Image(source="", allow_stretch=True, keep_ratio=True)
        self.add_widget(self.image)
        with self.canvas.before:
            Color(1, 1, 1, 1)
            self.mask = RoundedRectangle(radius=[dp(18)])
        with self.canvas.after:
            self.frame_colour = Color(*colour("ink"))
            self.frame = Line(rounded_rectangle=(0, 0, 0, 0, dp(18)), width=dp(2))
        self.bind(pos=self.cut, size=self.cut)

    def cut(self, *_):
        self.mask.pos, self.mask.size = self.pos, self.size
        self.frame.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(18))


class CarCard(Rounded, BoxLayout):
    """The player's car as a card, for when there is no photo of it in pictures/."""

    radius = 8

    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None, height=0,
                         padding=(dp(16), dp(9)), **kwargs)
        self.build_panel(colour("paper"), colour("rust"))
        self.name = Label(text="", markup=True, font_size=sp(17), bold=True, halign="left",
                          valign="middle", color=colour("ink"))
        self.note = Label(text="", markup=True, font_size=sp(13), halign="left", valign="middle",
                          color=colour("ink_soft"))
        for label in (self.name, self.note):
            label.bind(size=lambda instance, val: setattr(instance, "text_size", val))
            self.add_widget(label)

    def show(self, car):
        self.name.text = markup(car["title"]) if car else ""
        self.note.text = markup(car["note"]) if car else ""
        self.height = dp(76) if car else 0
        self.opacity = 1 if car else 0


class PanelkiApp(App):
    title = "Элистинские панельки"

    def build(self):
        Window.clearcolor = get_color_from_hex(COLOURS["deep"])
        # The command field is at the very bottom: lift it above the on-screen keyboard.
        Window.softinput_mode = "below_target"
        self.game = OfflineGame(self.user_data_dir)
        self.layout = root = BoxLayout(orientation="vertical", spacing=dp(9))
        # Behind every screen: evening over Elista, drawn by elista_art.py.
        self.background = None
        if BACKGROUND.exists():
            with root.canvas.before:
                Color(1, 1, 1, 0.62)
                self.background = Rectangle(source=str(BACKGROUND))
            root.bind(pos=self.fit_background, size=self.fit_background)
        # The sky of the game itself: colour by the time of day, snow or rain by the forecast.
        self.sky = Sky()
        root.add_widget(self.sky)
        self.fit_system_bars()
        Window.bind(size=self.fit_system_bars, on_keyboard=self.on_key)
        Window.bind(on_resize=self.on_resize)

        self.answer_scroll = ScrollView(size_hint=(1, 1), do_scroll_x=False,
                                        bar_width=dp(3), scroll_type=["bars", "content"])
        self.answer = CardLabel(
            text="Загрузка города…", markup=True, size_hint_y=None,
            color=colour("ink"), font_size=sp(15.5), line_height=1.15,
            halign="left", valign="top", padding=(dp(16), dp(13))
        )
        self.answer.bind(width=lambda inst, val: setattr(inst, "text_size", (val - dp(32), None)))
        self.answer.bind(texture_size=lambda inst, val: setattr(inst, "height", val[1] + dp(26)))
        # A picture of the screen (if pictures/ has one) and the card of the player's car
        # are shown above the text and scroll away with it.
        self.status = ChipRow()
        self.picture = PictureFrame()
        self.card = CarCard()
        self.answer_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10))
        self.answer_box.bind(minimum_height=self.answer_box.setter("height"))
        for widget in (self.status, self.picture, self.card, self.answer):
            self.answer_box.add_widget(widget)
        self.answer_scroll.add_widget(self.answer_box)
        root.add_widget(self.answer_scroll)

        self.buttons_scroll = ScrollView(size_hint=(1, None), height=dp(200), do_scroll_x=False,
                                         bar_width=dp(3), scroll_type=["bars", "content"])
        self.buttons_box = GridLayout(cols=1, spacing=dp(7), padding=(0, dp(4)), size_hint_y=None)
        self.buttons_box.bind(minimum_height=self.buttons_box.setter("height"))
        self.buttons_scroll.add_widget(self.buttons_box)
        root.add_widget(self.buttons_scroll)

        bottom = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(9))
        self.entry = PanelInput(hint_text="КОМАНДА", multiline=False)
        self.entry.bind(on_text_validate=lambda *_: self.send_typed())
        send_btn = PanelButton(text=markup("→"), primary=True, size_hint_x=None, width=dp(56), font_size=sp(20))
        bottom.add_widget(self.entry)
        bottom.add_widget(send_btn)
        root.add_widget(bottom)

        self.render(self.game.start())
        return root

    def fit_system_bars(self, *_):
        """Keep clear of the status and navigation bars, which Android 15+ draws over the app."""
        top = bottom = 0
        if platform == "android":
            from android import mActivity
            decor = mActivity.getWindow().getDecorView()
            insets = decor.getRootWindowInsets()
            # On older versions the app is shorter than the window and never gets under the bars.
            if insets and Window.height >= decor.getHeight():
                top, bottom = insets.getSystemWindowInsetTop(), insets.getSystemWindowInsetBottom()
        # The sky is drawn behind the status bar, the rest of the screen keeps clear of it.
        sky = getattr(self, "sky", None)
        if sky is not None:
            sky.height = dp(84) + top
        self.layout.padding = (dp(10), 0, dp(10), dp(10) + bottom)

    def on_key(self, window, key, *_):
        """Android's Back button: the previous screen, and from the main menu out of the game."""
        if key == 27:
            for name in ("назад", "меню"):
                for item in self.items:
                    if item["label"].lower().endswith(name):
                        self.send_button(item)
                        return True
        return False

    def render(self, result):
        values, rest = chips(result.get("text", ""))
        self.status.show(values)
        self.answer.text = decorate(format_answer(rest))
        self.sky.set_weather(result.get("weather") or {})
        self.show_picture(result.get("picture"))
        self.card.show(result.get("car"))
        self.items = [item for row in result.get("buttons", []) for item in row]
        self.buttons_box.clear_widgets()
        for row in rows_for(self.items):
            row_box = GridLayout(cols=max(1, len(row)), spacing=dp(7), size_hint_y=None, height=dp(48))
            for item in row:
                btn = PanelButton(text=markup(item["label"].upper()))
                btn.bind(on_release=lambda instance, data=item: self.send_button(data))
                row_box.add_widget(btn)
            self.buttons_box.add_widget(row_box)
        self.answer_scroll.scroll_y = 1
        self.buttons_scroll.scroll_y = 1
        Clock.schedule_once(self.fit_scrolls, 0)

    def fit_scrolls(self, *_):
        """The buttons take the height they need, the answer takes the rest of the screen."""
        needed = self.buttons_box.minimum_height + dp(6)
        limit = max(dp(120), Window.height * 0.42)
        self.buttons_scroll.height = min(needed, limit)

    def on_resize(self, *_):
        self.fit_scrolls()

    def fit_background(self, *_):
        """Cover the window with the picture instead of stretching it."""
        rect = self.background
        if not rect:
            return
        texture = rect.texture
        width, height = self.layout.size
        if not (texture and width and height and texture.size[0] and texture.size[1]):
            return
        tw, th = texture.size
        rect.size, rect.pos = (width, height), self.layout.pos
        k = max(width / tw, height / th)
        u, v = width / (k * tw), height / (k * th)
        du, dv = (1 - u) / 2, (1 - v) / 2
        rect.tex_coords = (du, dv, du + u, dv, du + u, dv + v, du, dv + v)

    def show_picture(self, path):
        """One picture at a time: the previous texture is dropped instead of kept in memory."""
        frame = self.picture
        if path:
            if frame.image.source != path:
                frame.image.source = path
            else:
                frame.image.reload()
            frame.height = dp(190)
            frame.opacity = 1
        else:
            frame.height = 0
            frame.opacity = 0
            frame.image.texture = None

    def play(self, text, payload=None):
        try:
            result = self.game.send(text, payload)
        except Exception:
            # One broken screen must not close the game. The action itself is already rolled back.
            Logger.exception("Panelki: %r failed", text)
            result = self.game.start()
            result["text"] = "⚠️ Этот экран не открылся из-за ошибки. Прогресс сохранён."
        self.render(result)

    def send_button(self, item):
        self.entry.text = ""
        self.play(item["label"].lower(), item.get("payload"))

    def send_typed(self):
        text = self.entry.text.strip()
        if text:
            self.entry.text = ""
            self.play(text)

    def on_pause(self):
        if hasattr(self, "game"):
            self.game.db.commit()
        return True

    def on_resume(self):
        """Android can lose the first picture after the return from the background, and Kivy draws
        the next one only when something changes: the screen would stay black (kivy/kivy#3671)."""
        # Counted, not timed: Kivy's clock is late after the pause and runs delayed calls at once.
        self.redraws = 30
        Clock.schedule_interval(self.redraw, 0.1)

    def redraw(self, _):
        Window.canvas.ask_update()
        self.redraws -= 1
        return self.redraws > 0

    def on_stop(self):
        if hasattr(self, "game"):
            self.game.close()


if __name__ == "__main__":
    PanelkiApp().run()
