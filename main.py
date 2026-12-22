import os
from pathlib import Path

from kivy.config import Config

# Nothing here needs more: fewer frames mean less battery and a cooler phone.
Config.set("graphics", "maxfps", "45")

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.logger import Logger
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.utils import get_color_from_hex, platform

from offline_engine import OfflineGame
from sky import Sky

BACKGROUND = Path(__file__).with_name("pictures") / "elista_bg.jpg"
from symbols import markup


class CarCard(BoxLayout):
    """The player's car as a card, for when there is no photo of it in pictures/."""

    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None, height=0,
                         padding=(dp(14), dp(7)), **kwargs)
        with self.canvas.before:
            Color(*get_color_from_hex("#263746"))
            self.rectangle = RoundedRectangle(radius=[dp(12)])
        self.bind(pos=self.draw, size=self.draw)
        self.name = Label(text="", markup=True, font_size="17sp", bold=True, halign="left",
                          valign="middle", color=get_color_from_hex("#F5F7F8"))
        self.note = Label(text="", markup=True, font_size="13sp", halign="left", valign="middle",
                          color=get_color_from_hex("#AAB5BE"))
        for label in (self.name, self.note):
            label.bind(size=lambda instance, val: setattr(instance, "text_size", val))
            self.add_widget(label)

    def draw(self, *_):
        self.rectangle.pos = self.pos
        self.rectangle.size = self.size

    def show(self, car):
        self.name.text = markup(car["title"]) if car else ""
        self.note.text = markup(car["note"]) if car else ""
        self.height = dp(76) if car else 0
        self.opacity = 1 if car else 0


class PanelkiApp(App):
    title = "Элистинские панельки"

    def build(self):
        Window.clearcolor = get_color_from_hex("#101820")
        # The command field is at the very bottom: lift it above the on-screen keyboard.
        Window.softinput_mode = "below_target"
        self.game = OfflineGame(self.user_data_dir)
        self.layout = root = BoxLayout(orientation="vertical", spacing=dp(9))
        # Behind every screen: evening over Elista, drawn by elista_art.py.
        self.background = None
        if BACKGROUND.exists():
            with root.canvas.before:
                Color(1, 1, 1, 0.38)
                self.background = Rectangle(source=str(BACKGROUND))
            root.bind(pos=self.fit_background, size=self.fit_background)
        self.fit_system_bars()
        Window.bind(size=self.fit_system_bars, on_keyboard=self.on_key)
        # The sky of the game itself: colour by the time of day, snow or rain by the forecast.
        self.sky = Sky()
        root.add_widget(self.sky)

        self.answer_scroll = ScrollView(size_hint=(1, 0.42), do_scroll_x=False,
                                        bar_width=dp(3), scroll_type=["bars", "content"])
        self.answer = Label(
            text="Загрузка города…", markup=True, size_hint_y=None,
            color=get_color_from_hex("#F2F4F5"), font_size="16sp",
            halign="left", valign="top", padding=(dp(12), dp(8))
        )
        self.answer.bind(width=lambda inst, val: setattr(inst, "text_size", (val-dp(24), None)))
        self.answer.bind(texture_size=lambda inst, val: setattr(inst, "height", val[1]+dp(18)))
        # A picture of the screen (if pictures/ has one) and the card of the player's car
        # are shown above the text and scroll away with it.
        self.picture = Image(source="", size_hint_y=None, height=0, opacity=0,
                             allow_stretch=True, keep_ratio=True)
        self.card = CarCard()
        self.answer_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
        self.answer_box.bind(minimum_height=self.answer_box.setter("height"))
        for widget in (self.picture, self.card, self.answer):
            self.answer_box.add_widget(widget)
        self.answer_scroll.add_widget(self.answer_box)
        root.add_widget(self.answer_scroll)

        self.buttons_scroll = ScrollView(size_hint=(1, 0.48), do_scroll_x=False,
                                         bar_width=dp(3), scroll_type=["bars", "content"])
        self.buttons_box = GridLayout(cols=1, spacing=dp(7), padding=(0, dp(4)), size_hint_y=None)
        self.buttons_box.bind(minimum_height=self.buttons_box.setter("height"))
        self.buttons_scroll.add_widget(self.buttons_box)
        root.add_widget(self.buttons_scroll)

        bottom = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(7))
        self.entry = TextInput(
            hint_text="Или введи команду…", multiline=False, font_size="16sp",
            padding=(dp(10), dp(12)), background_color=get_color_from_hex("#202D38"),
            foreground_color=get_color_from_hex("#FFFFFF"),
            hint_text_color=get_color_from_hex("#AAB5BE"), cursor_color=get_color_from_hex("#FFFFFF")
        )
        self.entry.bind(on_text_validate=lambda *_: self.send_typed())
        send_btn = Button(text=markup("➤"), markup=True, size_hint_x=None, width=dp(58), font_size="22sp",
                          background_normal="", background_color=get_color_from_hex("#287A70"))
        send_btn.bind(on_release=lambda *_: self.send_typed())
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
        self.layout.padding = (dp(12), dp(12) + top, dp(12), dp(12) + bottom)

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
        self.answer.text = markup(result.get("text", ""))
        self.sky.set_weather(result.get("weather") or {})
        self.show_picture(result.get("picture"))
        self.card.show(result.get("car"))
        self.items = [item for row in result.get("buttons", []) for item in row]
        self.buttons_box.clear_widgets()
        for row in result.get("buttons", []):
            row_box = GridLayout(cols=max(1, len(row)), spacing=dp(6), size_hint_y=None, height=dp(54))
            for item in row:
                btn = Button(
                    text=markup(item["label"]), markup=True, halign="center", font_size="14sp", bold=True,
                    background_normal="", background_down="",
                    background_color=get_color_from_hex("#263746"),
                    color=get_color_from_hex("#F5F7F8")
                )
                btn.bind(width=lambda instance, val: setattr(instance, "text_size", (val-dp(8), None)))
                btn.bind(on_release=lambda instance, data=item: self.send_button(data))
                row_box.add_widget(btn)
            self.buttons_box.add_widget(row_box)
        self.answer_scroll.scroll_y = 1
        self.buttons_scroll.scroll_y = 1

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
        if path:
            if self.picture.source != path:
                self.picture.source = path
            else:
                self.picture.reload()
            self.picture.height = dp(165)
            self.picture.opacity = 1
        else:
            self.picture.height = 0
            self.picture.opacity = 0
            self.picture.texture = None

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
