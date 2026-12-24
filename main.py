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
from kivy.uix.floatlayout import FloatLayout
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
from winter import WinterScene

from symbols import decorate, markup

# Ночной город: тёмно-синие панели, золото акцента, холодные подписи.
COLOURS = {
    "paper": "#18243C",          # карточки и окна
    "paper_dark": "#22304D",     # кнопки: на тон светлее карточек
    "paper_press": "#2C3D60",
    "chip": "#1B2740",           # плашки состояния: не цвет кнопок, иначе их путают
    "stamp": "#F5C45A",          # золото: кнопка отправки и акценты
    "ink": "#EAF0FA",            # основной текст — светлый
    "ink_soft": "#93A3BF",       # подписи и пояснения
    "rust": "#F2717A",           # здоровье
    "gold": "#F5C45A",
    "teal": "#7FD1C1",           # энергия и проценты
    "line": "#31456B",           # обводки панелей
    "shadow": "#060A14",
    "deep": "#0B1220",
}
SHADOW = 2  # px of the soft drop shadow under the panels


def colour(name, alpha=1.0):
    red, green, blue, _ = get_color_from_hex(COLOURS[name])
    return [red, green, blue, alpha]


class Rounded:
    """A glass panel with a thin edge and a soft shadow, drawn behind a widget."""

    radius = 16

    def build_panel(self, fill, edge, width=1):
        self.radius = dp(self.radius)
        with self.canvas.before:
            self.shadow_colour = Color(*colour("shadow", 0.45))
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
    """Ответ игры: тёмная панель с тонкой обводкой."""

    radius = 18

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_panel(colour("paper"), colour("line"))


class PanelButton(Rounded, Button):
    """Плитка меню: значок сверху, подпись снизу, тёплое свечение при нажатии."""

    radius = 14

    def __init__(self, primary=False, **kwargs):
        kwargs.setdefault("background_normal", "")
        kwargs.setdefault("background_down", "")
        kwargs.setdefault("background_color", (0, 0, 0, 0))
        kwargs.setdefault("markup", True)
        kwargs.setdefault("shorten", True)
        kwargs.setdefault("bold", True)
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        kwargs.setdefault("font_size", sp(12))
        kwargs.setdefault("line_height", 1.25)
        kwargs.setdefault("color", colour("deep") if primary else colour("ink"))
        super().__init__(**kwargs)
        self.primary = primary
        self.build_panel(colour("stamp") if primary else colour("paper_dark"), colour("line"))
        self.bind(state=self.paint_state)
        self.bind(width=lambda instance, value: setattr(instance, "text_size", (value - dp(14), None)))
        self.bind(text=self.fit_label)
        self.fit_label(self, self.text)

    def fit_label(self, instance, text):
        """Long captions like ХАРАКТЕРИСТИКИ get a smaller face, not an ellipsis."""
        plain = re.sub(r"\[[^\]]*\]", "", text or "")
        if "\n" in plain:
            return
        instance.font_size = sp(11) if len(plain) > 15 else sp(13)

    def paint_state(self, *_):
        pressed = self.state == "down"
        if self.primary:
            self.fill_colour.rgba = colour("paper_press") if pressed else colour("stamp")
        else:
            self.fill_colour.rgba = colour("paper_press") if pressed else colour("paper_dark")
        # Нажали — панель загорелась золотом обводки.
        self.edge_colour.rgba = colour("gold") if pressed else colour("line")


class PanelInput(Rounded, TextInput):
    """The command field: the same panel, with a gold cursor."""

    radius = 16

    def __init__(self, **kwargs):
        kwargs.setdefault("background_normal", "")
        kwargs.setdefault("background_active", "")
        kwargs.setdefault("background_color", (0, 0, 0, 0))
        kwargs.setdefault("foreground_color", colour("ink"))
        kwargs.setdefault("cursor_color", colour("gold"))
        kwargs.setdefault("hint_text_color", colour("ink_soft"))
        kwargs.setdefault("font_size", sp(15))
        kwargs.setdefault("padding", [dp(14), dp(13), dp(14), dp(13)])
        super().__init__(**kwargs)
        self.build_panel(colour("paper"), colour("line"))


ICON_AND_WORD = re.compile(r"^(\S{1,2})\s+(.+)$")


def tile(label):
    """Плитка меню: значок сверху, подпись снизу — как в современном интерфейсе."""
    found = ICON_AND_WORD.match(label)
    if found and not found.group(1)[0].isalnum():
        return (f"[size=20sp]{markup(found.group(1))}[/size]\n"
                f"[size=12sp][b]{markup(found.group(2))}[/b][/size]")
    return f"[size=13sp][b]{markup(label)}[/b][/size]"


CHIP_COLOURS = {"money": "#F5C45A", "health": "#F2717A", "energy": "#7FD1C1", "weather": "#93A3BF"}


class Chip(Rounded, Label):
    """Одна плашка состояния: деньги, здоровье, энергия, погода."""

    radius = 17

    def __init__(self, text, kind="weather", **kwargs):
        super().__init__(text=markup(text), markup=True, font_size=sp(13), bold=True,
                         size_hint=(None, None), height=dp(32), halign="center", valign="middle",
                         padding=(dp(11), 0),
                         color=get_color_from_hex(CHIP_COLOURS.get(kind, "#93A3BF")), **kwargs)
        self.build_panel(colour("chip"), colour("line"))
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
            self.frame_colour = Color(*colour("line"))
            self.frame = Line(rounded_rectangle=(0, 0, 0, 0, dp(18)), width=dp(2))
        self.bind(pos=self.cut, size=self.cut)

    def cut(self, *_):
        self.mask.pos, self.mask.size = self.pos, self.size
        self.frame.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(18))


class CarCard(Rounded, BoxLayout):
    """The player's car as a card, for when there is no photo of it in pictures/."""

    radius = 16

    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None, height=0,
                         padding=(dp(16), dp(9)), **kwargs)
        self.build_panel(colour("paper"), colour("gold"))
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
        # Behind every screen: the winter steppe of Elista, alive — snow, light, windows.
        self.scene = WinterScene(size_hint=(1, 1))
        self.stage = FloatLayout()
        self.stage.add_widget(self.scene)
        self.layout = root = BoxLayout(orientation="vertical", spacing=dp(9))
        self.stage.add_widget(root)
        # The signboard of the game hangs at the very top, under the status bar.
        self.sky = Sky()
        root.add_widget(self.sky)
        self.fit_system_bars()
        Window.bind(size=self.fit_system_bars, on_keyboard=self.on_key)
        Window.bind(on_resize=self.on_resize)

        self.answer_scroll = ScrollView(size_hint=(1, 1), do_scroll_x=False,
                                        bar_width=dp(3), scroll_type=["bars", "content"])
        self.answer = CardLabel(
            text="Загрузка города…", markup=True, size_hint_y=None,
            color=colour("ink"), font_size=sp(15), line_height=1.12,
            halign="left", valign="top", padding=(dp(16), dp(12))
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
        self.buttons_box = GridLayout(cols=1, spacing=dp(7), padding=(0, dp(6)), size_hint_y=None)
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
        return self.stage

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
            sky.height = dp(60) + top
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
        self.scene.set_weather(result.get("weather") or {})
        self.show_picture(result.get("picture"))
        self.card.show(result.get("car"))
        self.items = [item for row in result.get("buttons", []) for item in row]
        self.buttons_box.clear_widgets()
        for row in rows_for(self.items):
            row_box = GridLayout(cols=max(1, len(row)), spacing=dp(7), size_hint_y=None, height=dp(54))
            for item in row:
                btn = PanelButton(text=tile(item["label"].upper()))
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
