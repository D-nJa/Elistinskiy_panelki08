import re
from pathlib import Path

from kivy.config import Config

# Nothing here needs more: fewer frames mean less battery and a cooler phone.
Config.set("graphics", "maxfps", "45")

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.logger import Logger
from kivy.metrics import dp, sp
from kivy.properties import NumericProperty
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
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex, platform

from offline_engine import OfflineGame
import updater
from pretty import chips, format_answer, moment, rows_for
from winter import WinterScene

from symbols import decorate, markup

# Ночной город: тёмно-синие панели, золото акцента, холодные подписи.
COLOURS = {
    "paper": "#18243C",          # карточки и окна
    "paper_dark": "#22304D",     # кнопки: на тон светлее карточек
    "paper_press": "#2C3D60",
    "chip": "#1B2740",           # плашки состояния: не цвет кнопок, иначе их путают
    "amber": "#E0A63C",          # плашка дня: золотая, но не цвет кнопки отправки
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

    def __init__(self, primary=False, fill=None, **kwargs):
        self.fill_name = fill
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
        self.build_panel(self.base_fill(), colour("line"))
        self.bind(state=self.paint_state)
        self.bind(width=lambda instance, value: setattr(instance, "text_size", (value - dp(14), None)))
        self.bind(text=self.fit_label)
        self.fit_label(self, self.text)

    def fit_label(self, instance, text):
        """Long captions like ХАРАКТЕРИСТИКИ get a smaller face, not an ellipsis."""
        plain = re.sub(r"\[[^\]]*\]", "", text or "")
        if "\n" in plain:
            return
        instance.font_size = sp(9.5) if len(plain) > 11 else sp(11)

    def base_fill(self):
        if self.fill_name:
            return colour(self.fill_name)
        return colour("stamp") if self.primary else colour("paper_dark")

    def paint_state(self, *_):
        pressed = self.state == "down"
        self.fill_colour.rgba = colour("paper_press") if pressed else self.base_fill()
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
        words = found.group(2)
        size = "10.5sp" if len(words) <= 9 else "9.5sp"
        return (f"[size=18sp]{markup(found.group(1))}[/size]\n"
                f"[size={size}][b]{markup(words)}[/b][/size]")
    return f"[size=11sp][b]{markup(label)}[/b][/size]"


PERCENT_VALUE = re.compile(r"(\d{1,3})\s?%")
FRACTION = re.compile(r"(\d+)\s*/\s*(\d+)")


def share(text):
    """«100%» или «80/100» → доля от нуля до единицы."""
    found = FRACTION.search(text or "")
    if found:
        whole, total = int(found.group(1)), int(found.group(2)) or 1
        return max(0.0, min(1.0, whole / total))
    found = PERCENT_VALUE.search(text or "")
    return max(0.0, min(1.0, int(found.group(1)) / 100)) if found else 0.0


class Bar(Widget):
    """Полоска состояния: заполнение едет плавно, как в живой игре."""

    value = NumericProperty(0.0)

    def __init__(self, tint="gold", **kwargs):
        super().__init__(size_hint_y=None, height=dp(5), **kwargs)
        with self.canvas:
            self.track_colour = Color(*colour("paper_press"))
            self.track = RoundedRectangle(radius=[dp(4)])
            self.fill_colour = Color(*colour(tint))
            self.fill = RoundedRectangle(radius=[dp(4)])
        self.bind(pos=self.paint, size=self.paint, value=self.paint)
        self.paint()

    def paint(self, *_):
        self.track.pos, self.track.size = self.pos, self.size
        self.fill.pos = self.pos
        self.fill.size = (max(dp(6), self.width * self.value), self.height)

    def show(self, text):
        Animation(value=share(text), d=0.6, t="out_quad").start(self)


class StatLine(BoxLayout):
    """Подпись, значение и полоска: «Здоровье · 80%»."""

    def __init__(self, title, tint, pattern, **kwargs):
        self.pattern = re.compile(pattern)
        super().__init__(orientation="vertical", spacing=dp(2), **kwargs)
        head = BoxLayout(size_hint_y=None, height=dp(13), spacing=dp(6))
        self.caption = Label(text=title, markup=True, font_size=sp(10.5), halign="left",
                             valign="middle", color=colour("ink_soft"))
        self.value = Label(text="", markup=True, font_size=sp(11), bold=True, halign="right",
                           valign="middle", color=colour(tint))
        for label in (self.caption, self.value):
            label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        head.add_widget(self.caption)
        head.add_widget(self.value)
        self.add_widget(head)
        self.bar = Bar(tint)
        self.add_widget(self.bar)

    def show(self, text):
        found = self.pattern.search(text or "")
        self.value.text = markup(found.group(0).replace(" ", "") if found else "—")
        self.bar.show(text)


class Avatar(Rounded, Label):
    """Круглая аватарка с золотым ободком."""

    radius = 22

    def __init__(self, **kwargs):
        super().__init__(text=markup("👤"), markup=True, font_size=sp(17), color=colour("gold"),
                         halign="center", valign="middle", **kwargs)
        self.build_panel(colour("paper_press"), colour("gold"))


class PlayerCard(Rounded, BoxLayout):
    """Карточка игрока: аватарка, здоровье и энергия."""

    radius = 18

    def __init__(self, **kwargs):
        super().__init__(orientation="horizontal", size_hint_y=None, height=dp(60),
                         padding=(dp(10), dp(6)), spacing=dp(12), **kwargs)
        self.build_panel(colour("paper"), colour("line"))
        self.avatar = Avatar(size_hint=(None, None), size=(dp(44), dp(44)))
        self.avatar.bind(size=lambda inst, val: setattr(inst, "radius", val[0] / 2))
        right = BoxLayout(orientation="vertical", spacing=dp(4))
        self.health = StatLine("Здоровье", "rust", r"\d{1,3}\s?%")
        self.energy = StatLine("Энергия", "gold", r"\d+\s*/\s*\d+")
        right.add_widget(self.health)
        right.add_widget(self.energy)
        self.add_widget(self.avatar)
        self.add_widget(right)

    def show(self, values):
        for text, kind in values:
            if kind == "health":
                self.health.show(text)
            elif kind == "energy":
                self.energy.show(text)


class TopBar(BoxLayout):
    """Верхняя панель: день, время и деньги — как в живой игре."""

    def __init__(self, **kwargs):
        super().__init__(orientation="horizontal", size_hint_y=None, height=dp(44),
                         spacing=dp(10), **kwargs)
        self.day = PanelLabel(text="—", fill="amber", ink="deep", size=(dp(44), dp(44)),
                              font_size=sp(19))
        self.info = BoxLayout(orientation="vertical", spacing=0)
        self.period = Label(text="", markup=True, font_size=sp(10), bold=True, halign="left",
                            valign="bottom", color=colour("gold"))
        self.clock = Label(text="", markup=True, font_size=sp(13), bold=True, halign="left",
                           valign="top", color=colour("ink"))
        for label in (self.period, self.clock):
            label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        self.info.add_widget(self.period)
        self.info.add_widget(self.clock)
        self.money = Label(text="", markup=True, font_size=sp(15), bold=True, halign="right",
                           valign="middle", color=colour("gold"))
        self.money.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        self.gear = PanelButton(text=markup("⚙"), fill="paper", size_hint=(None, 1),
                                width=dp(44), font_size=sp(17), color=colour("gold"))
        self.add_widget(self.day)
        self.add_widget(self.info)
        self.add_widget(self.money)
        self.add_widget(self.gear)

    def show(self, values, weather, clock):
        for text, kind in values:
            if kind == "money":
                self.money.text = markup(text)
        self.period.text = markup((weather.get("name") or "").upper())
        self.clock.text = markup(weather.get("time") or clock.get("time") or "")
        date = weather.get("date") or ""
        self.day.text = markup(date.split(".")[0] if date else (clock.get("day") or "—"))


class PanelLabel(Rounded, Label):
    """Квадратная золотая плашка с числом дня."""

    radius = 12

    def __init__(self, fill="stamp", ink="deep", **kwargs):
        kwargs.setdefault("size_hint", (None, None))
        super().__init__(markup=True, bold=True, halign="center", valign="middle",
                         color=colour(ink), **kwargs)
        self.build_panel(colour(fill), colour(fill), width=1)


class Hero(BoxLayout):
    """Заголовок сцены поверх зимней Элисты."""

    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", spacing=dp(1), size_hint_y=None, height=dp(68), **kwargs)
        self.weather = Label(text="", markup=True, font_size=sp(10), bold=True, halign="left",
                             valign="middle", color=colour("gold"), size_hint_y=None, height=dp(15))
        self.title = Label(text="ЭЛИСТА", markup=True, font_size=sp(26), bold=True, halign="left",
                           valign="bottom", color=colour("ink"), size_hint_y=None, height=dp(34))
        self.place = Label(text="", markup=True, font_size=sp(11), halign="left", valign="top",
                           color=colour("ink_soft"), size_hint_y=None, height=dp(14))
        for label in (self.weather, self.title, self.place):
            label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        self.add_widget(self.weather)
        self.add_widget(self.title)
        self.add_widget(self.place)

    def show(self, weather, clock=None):
        name = (weather.get("name") or "").upper()
        sky = (weather.get("sky") or "").upper()
        self.weather.text = markup(f"{name} · {sky}".strip(" ·")) if (name or sky) else ""
        place = (clock or {}).get("place") or ""
        self.place.text = markup(place)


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


def open_link(url):
    """Открыть ссылку в браузере телефона: сначала системным Intent, потом запасным путём."""
    try:
        from jnius import autoclass
        intent = autoclass("android.content.Intent")
        uri = autoclass("android.net.Uri")
        activity = autoclass("org.kivy.android.PythonActivity").mActivity
        start = intent(intent.ACTION_VIEW, uri.parse(url))
        activity.startActivity(start)
        return True
    except Exception:
        pass
    try:
        import webbrowser
        return webbrowser.open(url)
    except Exception:
        return False


class UpdateOverlay(FloatLayout):
    """Затемнение и карточка «вышло обновление» поверх всего экрана."""

    def __init__(self, found, on_download, on_later, **kwargs):
        super().__init__(size_hint=(1, 1), **kwargs)
        with self.canvas.before:
            self.dim_colour = Color(0.02, 0.03, 0.07, 0.78)
            self.dim = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self.paint_dim, size=self.paint_dim)

        card = Rounded(BoxLayout(orientation="vertical", size_hint=(0.9, None), height=dp(268),
                                 spacing=dp(10), padding=(dp(18), dp(16))))
        card.radius = 20
        card.pos_hint = {"center_x": 0.5, "center_y": 0.52}
        card.build_panel(colour("paper"), colour("gold"))
        title = Label(text=markup(f"ВЫШЛО ОБНОВЛЕНИЕ {found['version']}"), markup=True,
                      font_size=sp(17), bold=True, halign="left", valign="middle",
                      color=colour("gold"), size_hint_y=None, height=dp(28))
        notes = Label(text=markup(found.get("notes") or "Новая версия игры готова к установке."),
                      markup=True, font_size=sp(13), halign="left", valign="top",
                      color=colour("ink"), size_hint_y=None, height=dp(96))
        for label in (title, notes):
            label.bind(width=lambda inst, val: setattr(inst, "text_size", (val, None)))
        row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(9))
        later = PanelButton(text=markup("ПОЗЖЕ"), fill="paper_dark")
        later.bind(on_release=lambda *_: on_later())
        download = PanelButton(text=markup("СКАЧАТЬ"), primary=True)
        download.bind(on_release=lambda *_: on_download(found))
        row.add_widget(later)
        row.add_widget(download)
        for widget in (title, notes, row):
            card.add_widget(widget)
        self.add_widget(card)

    def paint_dim(self, *_):
        self.dim.pos, self.dim.size = self.pos, self.size

    def on_touch_down(self, touch):
        # Тап мимо карточки закрывает окно, как обычное всплывающее сообщение.
        if not self.collide_point(*touch.pos):
            return False
        if not any(child.collide_point(*touch.pos) for child in self.children):
            self.dismiss()
            return True
        return super().on_touch_down(touch)

    def dismiss(self):
        if self.parent:
            self.parent.remove_widget(self)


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
        self.layout = root = BoxLayout(orientation="vertical", spacing=dp(8))
        self.stage.add_widget(root)
        # Верхняя панель: день, время, деньги и шестерёнка настроек.
        self.top = TopBar()
        root.add_widget(self.top)
        # Заголовок сцены висит прямо над зимней Элистой.
        self.hero = Hero()
        root.add_widget(self.hero)
        # Карточка игрока: аватарка, здоровье, энергия.
        self.stats = PlayerCard()
        root.add_widget(self.stats)
        self.top.gear.bind(on_release=self.open_settings)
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
        self.picture = PictureFrame()
        self.card = CarCard()
        self.answer_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10))
        self.answer_box.bind(minimum_height=self.answer_box.setter("height"))
        for widget in (self.picture, self.card, self.answer):
            self.answer_box.add_widget(widget)
        self.answer_scroll.add_widget(self.answer_box)
        root.add_widget(self.answer_scroll)

        self.buttons_scroll = ScrollView(size_hint=(1, None), height=dp(200), do_scroll_x=False,
                                         bar_width=dp(3), scroll_type=["bars", "content"])
        self.buttons_box = GridLayout(cols=1, spacing=dp(7), padding=(0, dp(6)), size_hint_y=None)
        self.buttons_box.bind(minimum_height=self.buttons_box.setter("height"))
        self.buttons_scroll.add_widget(self.buttons_box)
        root.add_widget(self.buttons_scroll)

        bottom = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(9))
        self.entry = PanelInput(hint_text="КОМАНДА", multiline=False)
        self.entry.bind(on_text_validate=lambda *_: self.send_typed())
        send_btn = PanelButton(text=markup("→"), primary=True, size_hint_x=None, width=dp(56), font_size=sp(20))
        bottom.add_widget(self.entry)
        bottom.add_widget(send_btn)
        root.add_widget(bottom)

        self.render(self.game.start())
        # Обновления проверяются в фоне: играть это не мешает, сети нет — молчим.
        Clock.schedule_once(self.check_updates, 3)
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
        # Сцена уходит под строку состояния, панели начинаются ниже неё.
        self.layout.padding = (dp(10), top + dp(6), dp(10), dp(8) + bottom)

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
        text = result.get("text", "")
        weather = result.get("weather") or {}
        values, rest = chips(text)
        self.top.show(values, weather, moment(text))
        self.hero.show(weather, moment(text))
        self.stats.show(values)
        self.scene.set_weather(weather)
        self.answer.text = decorate(format_answer(rest))
        self.show_picture(result.get("picture"))
        self.card.show(result.get("car"))
        self.items = [item for row in result.get("buttons", []) for item in row]
        self.buttons_box.clear_widgets()
        for row in rows_for(self.items, 3):
            row_box = GridLayout(cols=max(1, len(row)), spacing=dp(7), size_hint_y=None, height=dp(52))
            for item in row:
                btn = PanelButton(text=tile(item["label"].upper()), font_size=sp(11))
                btn.bind(on_release=lambda instance, data=item: self.send_button(data))
                row_box.add_widget(btn)
            self.buttons_box.add_widget(row_box)
        self.answer_scroll.scroll_y = 1
        self.buttons_scroll.scroll_y = 1
        # Экран оживает: карточка ответа проявляется, а не появляется рывком.
        self.answer_scroll.opacity = 0
        Animation(opacity=1, d=0.22).start(self.answer_scroll)
        Clock.schedule_once(self.fit_scrolls, 0)

    def check_updates(self, *_):
        """Спросить сервер о новой версии в отдельном потоке."""
        if getattr(self, "update_asked", False):
            return
        self.update_asked = True
        import threading
        threading.Thread(target=self.ask_for_update, daemon=True).start()

    def ask_for_update(self):
        found = updater.check(updater.VERSION)
        if found:
            Clock.schedule_once(lambda dt: self.show_update(found), 0)

    def show_update(self, found):
        """Показать окно обновления поверх сцены."""
        if getattr(self, "update_window", None) or not found:
            return
        self.update_window = UpdateOverlay(found, on_download=self.download_update,
                                           on_later=self.close_update)
        self.stage.add_widget(self.update_window)

    def close_update(self):
        if getattr(self, "update_window", None):
            self.update_window.dismiss()
            self.update_window = None

    def download_update(self, found):
        """Кнопка «Скачать»: открываем ссылку на APK в браузере телефона."""
        open_link(updater.link(found))
        self.close_update()

    def open_settings(self, *_):
        """Шестерёнка в верхней панели открывает настройки, если они есть на экране."""
        for item in getattr(self, "items", []):
            if "настройк" in item["label"].lower():
                self.send_button(item)
                return

    def fit_scrolls(self, *_):
        """The buttons take the height they need, the answer takes the rest of the screen."""
        needed = self.buttons_box.minimum_height + dp(6)
        limit = max(dp(110), Window.height * 0.38)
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
