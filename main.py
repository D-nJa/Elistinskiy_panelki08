import math
import random
import re
import time
from pathlib import Path

from kivy.config import Config

# Nothing here needs more: fewer frames mean less battery and a cooler phone.
Config.set("graphics", "maxfps", "45")

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.window import Window
from kivy.logger import Logger
from kivy.metrics import dp, sp
from kivy.properties import NumericProperty
from kivy.graphics import (Color, Ellipse, Line, Rectangle, RoundedRectangle,
                           StencilPop, StencilPush, StencilUnUse, StencilUse)
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex, platform

from offline_engine import OfflineGame
import profile_store
import ticker as ticker_text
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
    """Ответ игры: тёмная панель с тонкой обводкой — или фотография раздела под текстом.

    Фотография раздела (банк, улицы, АЗС и остальные) растягивается на всю карточку
    и притемняется, а текст ложится сверху: так картинка видна и текст читается,
    без отдельного окна над ответом.
    """

    radius = 18
    veil = 0.46          # насколько притемнить фотографию под текстом

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_panel(colour("paper"), colour("line"))
        # Фон-картинка рисуется после панели и до текста, в тех же скруглённых краях.
        # Имена с _colour и photo/shade: veil — это число, его нельзя занимать холстом.
        with self.canvas.before:
            StencilPush()
            self.mask_colour = Color(1, 1, 1, 1)
            self.mask = RoundedRectangle(radius=[self.radius], size=(0, 0))
            StencilUse()
            self.photo_colour = Color(1, 1, 1, 0)
            self.photo = Rectangle(size=(0, 0))
            self.shade_colour = Color(0.02, 0.04, 0.09, 0)
            self.shade = Rectangle(size=(0, 0))
            StencilUnUse()
            self.mask_again_colour = Color(1, 1, 1, 1)
            self.mask_again = RoundedRectangle(radius=[self.radius], size=(0, 0))
            StencilPop()
        self.bind(pos=self.paint_picture, size=self.paint_picture)

    def set_backdrop(self, path):
        """Фотография раздела как фон ответа. Пусто — обычная панель."""
        texture = None
        if path:
            try:
                texture = CoreImage(path, nocache=True).texture
            except Exception:
                Logger.exception("Panelki: no backdrop %s", path)
        if texture is None or not texture.size[0]:
            self.photo.texture = None
            self.photo_colour.a = 0
            self.shade_colour.a = 0
            self.photo.size = (0, 0)
            return False
        self.photo.texture = texture
        self.photo_colour.a = 1
        self.shade_colour.a = self.veil
        self.paint_picture()
        return True

    def paint_picture(self, *_):
        radius = dp(18)
        for shape in (self.mask, self.mask_again):
            shape.pos, shape.size = self.pos, self.size
            shape.radius = [radius]
        self.shade.pos, self.shade.size = self.pos, self.size
        texture = self.photo.texture
        if not texture or not (self.width and self.height):
            return
        image_width, image_height = texture.size
        if not (image_width and image_height):
            return
        # Картинка закрывает карточку целиком (как обложка), лишнее обрезается краями.
        scale = max(self.width / image_width, self.height / image_height)
        size = (image_width * scale, image_height * scale)
        self.photo.size = size
        self.photo.pos = (self.x + (self.width - size[0]) / 2,
                          self.y + (self.height - size[1]) / 2)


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


EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2190-\u21ff\u2300-\u23ff\u25a0-\u27bf"
                  "\u2b00-\u2bff\ufe0f\u2600-\u26ff]+")


def strip_emoji(label):
    """Подпись кнопки без значка: настройка «Кнопки» выключает эмодзи."""
    return re.sub(r"\s+", " ", EMOJI.sub(" ", label or "")).strip()


def tile(label):
    """Плитка меню: значок сверху, подпись снизу — как в современном интерфейсе."""
    found = ICON_AND_WORD.match(label)
    if found and not found.group(1)[0].isalnum():
        words = found.group(2)
        size = "10.5sp" if len(words) <= 9 else "9.5sp"
        return (f"[size=18sp]{markup(found.group(1))}[/size]\n"
                f"[size={size}][b]{markup(words)}[/b][/size]")
    return f"[size=11sp][b]{markup(label)}[/b][/size]"


# Экранный ярлык движка, который заменён шестерёнкой в верхней панели.
ENGINE_SETTINGS = re.compile(r"настройк", re.I)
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
        # Подпись и полоска берут одно и то же число: иначе «100%» стояло над
        # полоской энергии, а здоровье выглядело полным при пустой шкале.
        found = self.pattern.search(text or "")
        value = found.group(0).replace(" ", "") if found else ""
        self.value.text = markup(value or "—")
        self.bar.show(value or text)


PIECES = Path(__file__).with_name("pictures")


def piece(name):
    """Путь к картинке из pictures/: на телефоне это распакованные файлы приложения."""
    return str(PIECES / name)


class Avatar(Widget):
    """Круглая аватарка: фото героя по полу игрока, пока профиль не создан — значок.

    Фото рисуется прямо на холсте и обрезается кругом: дочерний виджет-картинка
    внутри такой рамки не получает размера сам и выходил квадратиком в углу.
    """

    def __init__(self, **kwargs):
        kwargs.setdefault("size_hint", (None, None))
        kwargs.setdefault("size", (dp(46), dp(46)))
        super().__init__(**kwargs)
        with self.canvas.before:
            StencilPush()
            self.mask_colour = Color(1, 1, 1, 1)
            self.mask = Ellipse(size=(0, 0))
            StencilUse()
        with self.canvas:
            self.fill_colour = Color(*colour("paper_press"))
            self.backdrop = Ellipse(size=(0, 0))
            self.disc_colour = Color(1, 1, 1, 1)
            self.disc = Rectangle(size=(0, 0))
        with self.canvas.after:
            StencilUnUse()
            self.mask_again = Ellipse(size=(0, 0))
            StencilPop()
            self.ring_colour = Color(*colour("gold"))
            self.ring = Line(width=dp(1.4))
        self.icon = Label(text=markup("👤"), markup=True, font_size=sp(17), color=colour("gold"),
                          halign="center", valign="middle")
        self.icon.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        self.add_widget(self.icon)
        self.bind(pos=self.paint_avatar, size=self.paint_avatar)
        self.paint_avatar()

    def paint_avatar(self, *_):
        self.mask.pos, self.mask.size = self.pos, self.size
        self.mask_again.pos, self.mask_again.size = self.pos, self.size
        self.backdrop.pos, self.backdrop.size = self.pos, self.size
        self.disc.pos, self.disc.size = self.pos, self.size
        self.icon.pos, self.icon.size = self.pos, self.size
        self.ring.circle = (self.center_x, self.center_y, min(self.width, self.height) / 2)

    def show(self, name):
        """Фото героя: имя файла из pictures/ или None — тогда остаётся значок."""
        texture = None
        if name:
            try:
                texture = CoreImage(piece(name), nocache=True).texture
            except Exception:
                texture = None
        self.disc.texture = texture
        self.disc_colour.a = 1 if texture else 0
        self.icon.opacity = 0 if texture else 1


class PlayerCard(Rounded, BoxLayout):
    """Карточка игрока: аватарка, здоровье и энергия."""

    radius = 18

    def __init__(self, **kwargs):
        super().__init__(orientation="horizontal", size_hint_y=None, height=dp(78),
                         padding=(dp(10), dp(8)), spacing=dp(12), **kwargs)
        self.build_panel(colour("paper"), colour("line"))
        self.avatar = Avatar(size=(dp(54), dp(54)))
        right = BoxLayout(orientation="vertical", spacing=dp(3))
        self.who = Label(text="", markup=True, font_size=sp(9), bold=True, halign="left",
                         valign="middle", color=colour("ink_soft"), size_hint_y=None, height=dp(12))
        self.who.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        self.health = StatLine("Здоровье", "rust", r"\d{1,3}\s?%")
        self.energy = StatLine("Энергия", "gold", r"\d+\s*/\s*\d+")
        for widget in (self.who, self.health, self.energy):
            right.add_widget(widget)
        self.add_widget(self.avatar)
        self.add_widget(right)

    def show(self, values):
        for text, kind in values:
            if kind == "health":
                self.health.show(text)
            elif kind == "energy":
                self.energy.show(text)

    def show_profile(self, profile):
        """Пол и возраст из настроек: аватарка героя и подпись над шкалами."""
        self.who.text = markup(profile.who() or "ПРОФИЛЬ НЕ СОЗДАН")
        self.avatar.show(profile.face() if profile.ready else None)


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
        # Плашка шестерёнки своего цвета: по нему её находит тест на эмуляторе.
        self.gear = PanelButton(text=markup("⚙"), fill="chip", size_hint=(None, 1),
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


class HintPlate(Label):
    """Подпись на месте картинки: графика выключена или файл не открылся."""

    def __init__(self, **kwargs):
        super().__init__(markup=True, halign="center", valign="middle", font_size=sp(14),
                         color=colour("ink"), **kwargs)
        self.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0] - dp(30), val[1] - dp(18))))


class PictureFrame(FloatLayout):
    """Картинка экрана в скруглённом окне — или плитка с подписью вместо неё.

    Рисуется на холсте, а не виджетом-картинкой: дочерний виджет внутри такой
    рамки не получает размера, и на экране оставался белый прямоугольник —
    та самая «белая панель» автосалона.

    Текстура грузится заново на каждый показ: после возврата из фона Android
    теряет её (kivy/kivy#3671), и картинка пропадала.
    """

    def __init__(self, **kwargs):
        super().__init__(size_hint_y=None, height=0, **kwargs)
        with self.canvas.before:
            StencilPush()
            self.mask_colour = Color(1, 1, 1, 1)
            self.mask = RoundedRectangle(radius=[dp(18)], size=(0, 0))
            StencilUse()
        with self.canvas:
            self.backdrop_colour = Color(*colour("paper"))
            self.backdrop = RoundedRectangle(radius=[dp(18)], size=(0, 0))
            self.picture_colour = Color(1, 1, 1, 1)
            self.picture = Rectangle(size=(0, 0))
        with self.canvas.after:
            StencilUnUse()
            self.mask_again = RoundedRectangle(radius=[dp(18)], size=(0, 0))
            StencilPop()
            self.frame_colour = Color(*colour("line"))
            self.frame = Line(rounded_rectangle=(0, 0, 0, 0, dp(18)), width=dp(2))
        self.plate = HintPlate()
        self.add_widget(self.plate)
        self.hint = True
        self.reference = (1, 1)
        self.bind(pos=self.cut, size=self.cut)

    def cut(self, *_):
        radius = dp(18)
        for shape in (self.mask, self.mask_again, self.backdrop):
            shape.pos, shape.size = self.pos, self.size
            shape.radius = [radius]
        self.frame.rounded_rectangle = (self.x, self.y, self.width, self.height, radius)
        self.plate.pos, self.plate.size = self.pos, self.size
        self.fit_picture()

    def fit_picture(self):
        """Картинка вписывается в окно целиком, поля по краям — цвет панели."""
        width, height = self.width, self.height
        image_width, image_height = self.reference
        if not (width and height and image_width and image_height and not self.hint):
            self.picture.size = (0, 0)
            return
        scale = min(width / image_width, height / image_height)
        size = (image_width * scale, image_height * scale)
        self.picture.size = size
        self.picture.pos = (self.x + (width - size[0]) / 2, self.y + (height - size[1]) / 2)

    def open_frame(self):
        # Картинка компактная: текст ответа стоит выше неё и всегда виден.
        self.height = dp(156)
        self.opacity = 1

    def show_image(self, path, title=""):
        try:
            texture = CoreImage(path, nocache=True).texture
        except Exception:
            Logger.exception("Panelki: no picture %s", path)
            texture = None
        if texture is None or not texture.size[0]:
            return self.show_hint(title, "картинка не открылась")
        self.picture.texture = texture
        self.picture_colour.a = 1
        self.backdrop_colour.a = 0
        self.hint = False
        self.reference = texture.size
        self.plate.opacity = 0
        self.fit_picture()
        self.open_frame()

    def show_hint(self, title="", note=""):
        head = markup(title or "ЭКРАН")
        tail = f"\n[size=11sp][color=93A3BF]{markup(note)}[/color][/size]" if note else ""
        self.plate.text = f"[size=26sp]🖼[/size]\n{head}{tail}"
        self.plate.opacity = 1
        self.picture_colour.a = 0
        self.picture.texture = None
        self.picture.size = (0, 0)
        self.backdrop_colour.a = 1
        self.hint = True
        self.open_frame()

    def hide(self):
        self.height = 0
        self.opacity = 0
        self.picture.texture = None
        self.picture.size = (0, 0)
        self.plate.opacity = 0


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


class CardBox(Rounded, BoxLayout):
    """Карточка поверх сцены: тёмная панель с золотой обводкой."""

    radius = 20

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_panel(colour("paper"), colour("gold"))


class Sheet(FloatLayout):
    """Общая основа окон: затемнение, карточка, заголовок и кнопка закрытия."""

    dim_alpha = 0.82

    def __init__(self, title, height, locked=False, **kwargs):
        super().__init__(size_hint=(1, 1), **kwargs)
        # locked — окно, которое нельзя закрыть: пока профиля нет, игра не начинается.
        self.locked = locked
        if locked:
            self.dim_alpha = 0.94
        with self.canvas.before:
            self.dim_colour = Color(0.02, 0.03, 0.07, self.dim_alpha)
            self.dim = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self.paint_dim, size=self.paint_dim)

        self.card = CardBox(orientation="vertical", size_hint=(0.94, None), height=height,
                            spacing=dp(9), padding=(dp(16), dp(14)))
        self.card.pos_hint = {"center_x": 0.5, "center_y": 0.5}
        head = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(8))
        self.title = Label(text=markup(title), markup=True, font_size=sp(16), bold=True,
                           halign="left", valign="middle", color=colour("gold"))
        self.title.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        # ✕ (U+2715) в шрифтах игры отсутствует и рисовался пустым местом:
        # крестик закрытия был невидим. ✖ есть и в Twemoji, и в DejaVu.
        self.close = PanelButton(text=markup("✖"), size_hint=(None, 1), width=dp(36), font_size=sp(14))
        self.close.bind(on_release=lambda *_: self.dismiss())
        head.add_widget(self.title)
        if locked:
            # Крестик не нужен: окно закроется только кнопкой «Сохранить».
            self.close.opacity = 0
            self.close.disabled = True
        head.add_widget(self.close)
        self.body = BoxLayout(orientation="vertical", spacing=dp(8))
        self.card.add_widget(head)
        self.card.add_widget(self.body)
        self.add_widget(self.card)

    # --- мелкие детали ----------------------------------------------------
    def caption(self, text, tint="ink", size=12):
        label = Label(text=markup(text), markup=True, font_size=sp(size), bold=True,
                      halign="left", valign="middle", color=colour(tint))
        label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        return label

    def row(self, caption, widget, height=dp(44)):
        """Строка настроек: подпись слева, кнопка или поле справа."""
        box = BoxLayout(size_hint_y=None, height=height, spacing=dp(8))
        box.add_widget(self.caption(caption))
        box.add_widget(widget)
        self.body.add_widget(box)
        return box

    def switch(self, caption):
        """Кнопка-переключатель: ВКЛ золотом, ВЫКЛ тёмная."""
        button = PanelButton(text=markup("ВКЛ"), size_hint=(None, 1), width=dp(78))
        self.row(caption, button)
        return button

    def paint_dim(self, *_):
        self.dim.pos, self.dim.size = self.pos, self.size

    def on_touch_down(self, touch):
        # Тап мимо карточки закрывает окно, как обычное всплывающее сообщение.
        if not self.collide_point(*touch.pos):
            return False
        if not any(child.collide_point(*touch.pos) for child in self.children):
            if not self.locked:
                self.dismiss()
            return True
        return super().on_touch_down(touch)

    def dismiss(self):
        if self.locked:
            return          # обязательное окно закрывается только своим «Сохранить»
        if self.parent:
            self.parent.remove_widget(self)


def switched(button, on):
    """Переключатель показывает своё состояние и цветом, и словом."""
    button.text = markup("ВКЛ" if on else "ВЫКЛ")
    button.fill_name = "stamp" if on else None
    button.color = colour("deep") if on else colour("ink")
    button.fill_colour.rgba = button.base_fill()
    return on


class UpdateOverlay(Sheet):
    """Затемнение и карточка «вышло обновление» поверх всего экрана."""

    def __init__(self, found, on_download, on_later, **kwargs):
        super().__init__(f"ВЫШЛО ОБНОВЛЕНИЕ {found['version']}", dp(300), **kwargs)
        self.card.pos_hint = {"center_x": 0.5, "center_y": 0.52}
        notes = Label(text=markup(found.get("notes") or "Новая версия игры готова к установке."),
                      markup=True, font_size=sp(13), halign="left", valign="top",
                      color=colour("ink_soft"))
        notes.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(9))
        later = PanelButton(text=markup("ПОЗЖЕ"), fill="paper_dark")
        later.bind(on_release=lambda *_: on_later())
        download = PanelButton(text=markup("СКАЧАТЬ"), primary=True)
        download.bind(on_release=lambda *_: on_download(found))
        row.add_widget(later)
        row.add_widget(download)
        self.body.add_widget(notes)
        self.card.add_widget(row)


class SettingsOverlay(Sheet):
    """Настройки игры одной карточкой: графика, погода, профиль и секретный код."""

    def __init__(self, settings, on_change, on_profile, on_code, on_update, **kwargs):
        super().__init__("НАСТРОЙКИ", dp(384), **kwargs)
        self.settings = settings
        self.on_change = on_change
        self.on_code = on_code

        # Первым делом — то, что чаще всего крутят: графика, кнопки и погода.
        self.graphics = self.switch("Графика")
        self.graphics.bind(on_release=lambda *_: self.flip("graphics", self.graphics))
        self.icons = self.switch("Кнопки")
        self.icons.bind(on_release=lambda *_: self.flip("icons", self.icons))
        self.weather = self.switch("Погода")
        self.weather.bind(on_release=lambda *_: self.flip("weather", self.weather))
        self.refresh()

        who = self.caption(settings.who() or "Профиль не создан", "ink_soft", 11)
        edit = PanelButton(text=markup("ИЗМЕНИТЬ"), size_hint=(None, 1), width=dp(96))
        edit.bind(on_release=lambda *_: on_profile())
        self.body.add_widget(self.byline("Профиль «пол и возраст»", who, edit))

        self.code = PanelInput(hint_text="секретный код", input_filter="int", multiline=False,
                               size_hint=(None, 1), width=dp(150), font_size=sp(15))
        self.code.bind(on_text_validate=lambda *_: self.submit())
        enter = PanelButton(text=markup("ВОЙТИ"), primary=True, size_hint=(None, 1), width=dp(78))
        enter.bind(on_release=lambda *_: self.submit())
        self.body.add_widget(self.byline("Секретный код", self.code, enter))

        self.status = self.caption(f"Версия {updater.VERSION}", "ink_soft", 10.5)
        check = PanelButton(text=markup("ОБНОВЛЕНИЕ"), size_hint=(None, 1), width=dp(104))
        check.bind(on_release=lambda *_: on_update())
        self.body.add_widget(self.byline("Проверить обновления", self.status, check))

    def byline(self, caption, widget, button=None):
        """Подпись слева, поле или состояние в центре, кнопка справа."""
        box = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        box.add_widget(self.caption(caption))
        box.add_widget(widget)
        if button is not None:
            box.add_widget(button)
        return box

    def refresh(self):
        switched(self.graphics, self.settings.graphics)
        switched(self.icons, self.settings.icons)
        switched(self.weather, self.settings.weather)

    def flip(self, key, button):
        value = self.settings.toggle(key)
        switched(button, value)
        self.on_change(key, value)

    def submit(self):
        text = self.code.text
        self.code.text = ""
        if profile_store.code_ok(text):
            self.status.text = markup("Код принят: панель открыта")
            self.dismiss()
            self.on_code()
        else:
            self.status.text = markup("Неверный код")


class ProfileOverlay(Sheet):
    """Создание профиля: пол и возраст. Фото героя в карточке зависит от пола."""

    def __init__(self, settings, on_save, locked=False, **kwargs):
        super().__init__("КТО ВЫ?", dp(320) if locked else dp(300), locked=locked, **kwargs)
        self.settings = settings
        self.on_save = on_save
        self.gender = settings.gender or profile_store.MALE
        self.age = settings.age
        self.picks = {}
        if locked:
            self.body.add_widget(self.caption(
                "Профиль нужен, чтобы игра знала, кто вы.\n"
                "Пол выбирает фото героя, возраст — подпись.\n"
                "Поменять их можно потом в настройках.", "ink_soft", 11.5))
        row = BoxLayout(size_hint_y=None, height=dp(62), spacing=dp(9))
        for key, text in ((profile_store.MALE, "♂ МУЖЧИНА"), (profile_store.FEMALE, "♀ ЖЕНЩИНА")):
            button = PanelButton(text=tile(text), font_size=sp(12))
            button.bind(on_release=lambda inst, choice=key: self.pick(choice))
            row.add_widget(button)
            self.picks[key] = button
        self.body.add_widget(row)

        age_row = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(9))
        minus = PanelButton(text=markup("−"), size_hint=(None, 1), width=dp(62), font_size=sp(20))
        minus.bind(on_release=lambda *_: self.bump(-1))
        plus = PanelButton(text=markup("+"), size_hint=(None, 1), width=dp(62), font_size=sp(20))
        plus.bind(on_release=lambda *_: self.bump(1))
        self.years = self.caption("", "ink", 15)
        self.years.halign = "center"
        age_row.add_widget(self.caption("Возраст"))
        age_row.add_widget(minus)
        age_row.add_widget(self.years)
        age_row.add_widget(plus)
        self.body.add_widget(age_row)

        save = PanelButton(text=markup("СОХРАНИТЬ"), primary=True, size_hint_y=None, height=dp(48))
        save.bind(on_release=lambda *_: self.commit())
        self.body.add_widget(save)
        self.pick(self.gender)
        self.bump(0)

    def pick(self, gender):
        self.gender = gender
        for key, button in self.picks.items():
            chosen = key == gender
            button.fill_name = "stamp" if chosen else None
            button.color = colour("deep") if chosen else colour("ink")
            button.fill_colour.rgba = button.base_fill()

    def bump(self, step):
        self.age = max(profile_store.MIN_AGE, min(profile_store.MAX_AGE, self.age + step))
        self.years.text = markup(f"{self.age} {profile_store.years(self.age)}")

    def commit(self):
        self.locked = False        # своё же окно закрываем, даже если оно обязательное
        self.dismiss()
        self.on_save(self.gender, self.age)


class Toast(Rounded, Label):
    """Короткая подсказка внизу экрана: сама исчезает и ни на что не нажимается."""

    radius = 14

    def __init__(self, text, **kwargs):
        super().__init__(text=markup(text), markup=True, font_size=sp(12), bold=True,
                         halign="center", valign="middle", size_hint=(None, None),
                         color=colour("ink"), **kwargs)
        self.build_panel(colour("chip"), colour("gold"))
        self.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0] - dp(20), val[1])))


class LoadBar(Widget):
    """Полоска загрузки: дорожка и золотая заливка, которая ползёт сама."""

    def __init__(self, **kwargs):
        kwargs.setdefault("size_hint", (1, None))
        kwargs.setdefault("height", dp(6))
        super().__init__(**kwargs)
        with self.canvas.before:
            self.track_colour = Color(*colour("line", 0.65))
            self.track = RoundedRectangle(radius=[dp(3)])
        with self.canvas:
            self.fill_colour = Color(*colour("gold"))
            self.fill = RoundedRectangle(radius=[dp(3)])
        self.value = 0.0
        self.bind(pos=self.paint, size=self.paint)
        Clock.schedule_once(self.paint, 0)

    def paint(self, *_):
        self.track.pos, self.track.size = self.pos, self.size
        self.track.radius = [dp(3)]
        width = max(0.0, min(1.0, self.value)) * self.width
        self.fill.pos = self.pos
        self.fill.size = (width, self.height)
        self.fill.radius = [dp(3)]

    def go(self, value):
        self.value = value
        self.paint()


class LoadingVeil(FloatLayout):
    """Экран загрузки: пока город просыпается, видно название и бегущую полоску.

    Уезжает сам, когда первый экран готов: без него при запуске на секунду
    показывалась пустая панель «Загрузка города…».
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.started = time.monotonic()
        with self.canvas.before:
            self.veil_colour = Color(*colour("deep"))
            self.veil = Rectangle()
            self.halo_colour = Color(* colour("amber", 0.16))
            self.halo = Ellipse()
            # Снег: пока город просыпается, экран живой — хлопья падают и качаются.
            self.rng = random.Random(4)
            self.snow = []
            for _ in range(30):
                flake_colour = Color(1, 1, 1, self.rng.uniform(0.18, 0.52))
                flake = Ellipse(size=(0, 0))
                self.snow.append({"colour": flake_colour, "instr": flake,
                                  "x": self.rng.uniform(0, 1), "y": self.rng.uniform(0, 1),
                                  "size": dp(self.rng.uniform(1.4, 3.4)),
                                  "speed": dp(self.rng.uniform(16, 44)),
                                  "sway": dp(self.rng.uniform(5, 14)),
                                  "phase": self.rng.uniform(0, 6.3)})
        self.title = Label(text=markup("ЭЛИСТИНСКИЕ\nПАНЕЛЬКИ"), markup=True, bold=True,
                           font_size=sp(30), color=colour("gold"), halign="center",
                           valign="middle", size_hint=(None, None), height=dp(84))
        self.title.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        self.subtitle = Label(text=markup("Элиста · девяностые"), markup=True, font_size=sp(13),
                              color=colour("ink_soft"), halign="center", valign="middle",
                              size_hint=(None, None), height=dp(22))
        self.subtitle.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        self.bar = LoadBar(size_hint=(None, None), width=dp(180))
        self.note = Label(text=markup("город просыпается…"), markup=True, font_size=sp(11),
                          color=colour("ink_soft"), halign="center", valign="middle",
                          size_hint=(None, None), height=dp(20))
        self.note.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        for widget in (self.title, self.subtitle, self.bar, self.note):
            self.add_widget(widget)
        self.bind(pos=self.layout_widgets, size=self.layout_widgets)
        # Полоска ползёт к 0,92 за полторы секунды: видно, что игра живая, а не залипла.
        self.step = 0.0
        self.event = Clock.schedule_interval(self.tick, 1 / 40)

    def on_touch_down(self, touch):
        # Пока идёт загрузка, нажатия никуда не уходят: под заставкой уже стоит меню.
        return True

    def layout_widgets(self, *_):
        self.veil.pos, self.veil.size = self.pos, self.size
        self.halo.pos = (self.center_x - self.width * 0.7, self.center_y - dp(120))
        self.halo.size = (self.width * 1.4, dp(240))
        centre = self.center_x
        self.title.size = (self.width - dp(40), dp(84))
        self.title.pos = (self.pos[0] + dp(20), self.center_y + dp(18))
        self.subtitle.pos = (self.pos[0] + dp(20), self.center_y - dp(14))
        self.subtitle.size = (self.width - dp(40), dp(22))
        self.bar.pos = (centre - dp(90), self.center_y - dp(50))
        self.note.pos = (self.pos[0] + dp(20), self.center_y - dp(78))
        self.note.size = (self.width - dp(40), dp(20))
        for flake in self.snow:
            flake["x"] = min(max(flake["x"], 0.0), 1.0)

    def say(self, text):
        """Подпись под полоской: что игра делает прямо сейчас."""
        if text:
            self.note.text = markup(text)

    def tick(self, dt):
        self.step = min(0.92, self.step + dt * 0.62)
        self.bar.go(self.step)
        # Полоска светится неровно: видно, что игра живая, а не залипла.
        self.halo_colour.a = 0.12 + 0.05 * math.sin(self.step * 7.0 + time.monotonic() / 1.7)
        height = self.height or 1
        for flake in self.snow:
            flake["y"] -= flake["speed"] * dt / height
            flake["phase"] += dt
            if flake["y"] < -0.02:
                flake["y"] = 1.02
                flake["x"] = 0.5 + 0.5 * math.sin(flake["phase"] * 3.1)
            size = flake["size"]
            flake["instr"].size = (size, size)
            flake["instr"].pos = (self.x + flake["x"] * self.width
                                  + math.sin(flake["phase"] * 0.9) * flake["sway"],
                                  self.y + flake["y"] * height)

    def close(self):
        """Полоска добегает до конца, экран гаснет и убирается из дерева."""
        if self.event:
            self.event.cancel()
            self.event = None
        self.bar.go(1.0)
        # Гаснут и фон, и подписи: у каждого виджета своя прозрачность.
        for widget in [self, self.title, self.subtitle, self.bar, self.note]:
            Animation(opacity=0, d=0.32).start(widget)
        Clock.schedule_once(self.detach, 0.34)

    def detach(self, *_):
        if self.parent:
            self.parent.remove_widget(self)


class PanelkiApp(App):
    title = "Элистинские панельки"

    def build(self):
        Window.clearcolor = get_color_from_hex(COLOURS["deep"])
        # The command field is at the very bottom: lift it above the on-screen keyboard.
        Window.softinput_mode = "below_target"
        # База игры поднимается после первого кадра: иначе телефон открывал её
        # раньше, чем успевал нарисовать экран загрузки, и заставки не было видно.
        self.game = None
        # Пол, возраст, графика и погода: маленький файл рядом с сохранением игры.
        self.settings = profile_store.Settings(self.user_data_dir)
        self.last_picture = (None, "")
        self.ticker = None            # живой отсчёт «Осталось N сек.»
        self.loading = None           # экран загрузки поверх всего
        self.items = []               # кнопки текущего экрана
        self.last_result = {}
        self.last_clock = {}          # время и район с последнего экрана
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
        # Погоду можно выключить: сцена останется, эффекты — нет.
        self.scene.set_effects(self.settings.weather)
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
        # Порядок как просили: сначала карточка и текст, картинка — под текстом.
        # Раньше картинка стояла первой, съедала пол-экрана, и текст уходил вниз.
        for widget in (self.card, self.answer, self.picture):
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
        self.send_btn = PanelButton(text=markup("→"), primary=True, size_hint_x=None,
                                    width=dp(56), font_size=sp(20))
        # Кнопка отправки не была ни к чему привязана и не работала. Клавиатура
        # в этот момент открыта, поэтому сначала снимаем фокус с поля: иначе
        # палец уходит на перестроенную клавиатурой панель, и нажатие теряется.
        self.send_btn.bind(on_press=lambda *_: setattr(self.entry, "focus", False))
        self.send_btn.bind(on_release=lambda *_: self.send_typed())
        bottom.add_widget(self.entry)
        bottom.add_widget(self.send_btn)
        root.add_widget(bottom)

        self.loading = LoadingVeil()
        self.stage.add_widget(self.loading)
        # Первый кадр — уже с заставкой. Игру открываем чуть позже: иначе база
        # поднимается раньше, чем успевает нарисоваться хотя бы один кадр, и вместо
        # живой заставки видно статичную картинку запуска.
        Clock.schedule_once(self.open_game, 0.25)
        return self.stage

    def open_game(self, _dt=0):
        """Поднять игру, нарисовать первый экран и убрать заставку.

        Так порядок честный: сначала кадр с полоской загрузки, потом база,
        первый экран и профиль — и только затем заставка гаснет.
        """
        self.say_loading("читаем сохранение…")
        try:
            self.start_game()
        except Exception:
            # Что бы ни случилось, заставка не должна остаться навсегда:
            # иначе игра выглядит зависшей на полоске.
            Logger.exception("Panelki: игра не поднялась")
        # Обновления проверяются в фоне: играть это не мешает, сети нет — молчим.
        Clock.schedule_once(self.check_updates, 3)
        # Сцена сама следит за временем: вечер и ночь приходят без нажатий.
        Clock.schedule_interval(self.refresh_scene, 60)
        self.finish_loading()

    def start_game(self):
        """Сохранение, первый экран и обязательный профиль."""
        try:
            self.game = OfflineGame(self.user_data_dir)
        except Exception:
            # Сохранение может не открыться — играть всё равно надо.
            Logger.exception("Panelki: сохранение не открылось")
            self.game = None
        if self.game is not None:
            self.say_loading("ставим город…")
            self.render(self.game.start())
        else:
            self.answer.text = decorate(format_answer(
                "⚠️ Сохранение не открылось.\n\nЗакройте игру и откройте заново: "
                "если так же — освободите место на телефоне."))
        self.stats.show_profile(self.settings)

    def say_loading(self, text):
        """Что игра делает прямо сейчас: подпись под полоской заставки."""
        if self.loading:
            self.loading.say(text)

    def finish_loading(self, *_):
        """Заставка живёт хотя бы секунду после готовности экрана."""
        if not self.loading:
            return
        left = 1.2 - (time.monotonic() - self.loading.started)
        if left > 0.02:
            Clock.schedule_once(self.finish_loading, left)
            return
        self.say_loading("готово")
        self.loading.close()
        self.loading = None
        # Профиль спрашиваем, когда заставка уже ушла: иначе окно мигало поверх неё.
        self.require_profile()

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
        self.last_result = result
        text = result.get("text", "")
        weather = result.get("weather") or {}
        values, rest = chips(text)
        self.last_clock = moment(text)
        self.top.show(values, weather, moment(text))
        self.hero.show(weather, self.last_clock)
        self.stats.show(values)
        self.scene.set_weather(weather)
        title = next((line for line in rest.split("\n") if line.strip()), "")
        self.answer.text = decorate(format_answer(rest))
        self.start_countdown(rest)
        self.show_picture(result.get("picture"), title)
        self.card.show(result.get("car"))
        # Кнопка «Настройки» на экранах движка дублировала шестерёнку сверху: убираем её,
        # а сами настройки открываются шестерёнкой и окном настроек.
        self.items = [item for row in result.get("buttons", []) for item in row
                      if not ENGINE_SETTINGS.search(item["label"])]
        self.buttons_box.clear_widgets()
        for row in rows_for(self.items, 3):
            row_box = GridLayout(cols=max(1, len(row)), spacing=dp(7), size_hint_y=None, height=dp(52))
            for item in row:
                label = item["label"] if self.settings.icons else strip_emoji(item["label"])
                btn = PanelButton(text=tile(label.upper()), font_size=sp(11))
                btn.bind(on_release=lambda instance, data=item: self.send_button(data))
                row_box.add_widget(btn)
            self.buttons_box.add_widget(row_box)
        self.answer_scroll.scroll_y = 1
        self.buttons_scroll.scroll_y = 1
        # Экран оживает: карточка ответа проявляется, а не появляется рывком.
        self.answer_scroll.opacity = 0
        Animation(opacity=1, d=0.22).start(self.answer_scroll)
        Clock.schedule_once(self.fit_scrolls, 0)

    def start_countdown(self, text):
        """Секунды в ответе тикают сами, а на нуле игра подсказывает, что можно действовать."""
        if self.ticker:
            self.ticker.cancel()
            self.ticker = None
        spots = ticker_text.marks(text)
        if not spots:
            return
        started = time.monotonic()
        done = False

        def tick(_dt):
            nonlocal done
            passed = int(time.monotonic() - started)
            self.answer.text = decorate(format_answer(ticker_text.after(text, spots, passed)))
            if done:
                return
            if ticker_text.finished(spots, passed):
                done = True
                self.toast("⏰ Время вышло — можно действовать")
                # Кнопки мигают: видно, что ждать больше нечего, даже не читая строку.
                self.buttons_scroll.opacity = 0.35
                Animation(opacity=1, d=0.5).start(self.buttons_scroll)
                if self.ticker:
                    self.ticker.cancel()
                    self.ticker = None

        # Долгое ожидание («до выплаты 3600 сек.») не надо пересчитывать дважды в
        # секунду: на экране всё равно меняется только число секунд.
        longest = max(value for *_, value in spots)
        self.ticker = Clock.schedule_interval(tick, 0.5 if longest <= 120 else 5.0)

    def refresh_scene(self, _dt=0):
        """Раз в минуту спрашиваем у движка погоду и время: сцена меняется сама."""
        if self.game is None:
            return
        try:
            weather = self.game.weather()
        except Exception:
            Logger.warning("Scene: погоду узнать не вышло")
            return
        self.scene.set_weather(weather)
        # Строка под названием города тоже живая: время и небо идут сами.
        # Район берём с последнего экрана, иначе подпись «1-й микрорайон» пропадёт.
        try:
            self.hero.show(weather, self.last_clock)
        except Exception:
            Logger.debug("Scene: верхнюю строку обновить не вышло")

    def check_updates(self, *_):
        """Спросить сервер о новой версии в отдельном потоке."""
        if getattr(self, "update_asked", False):
            return
        self.update_asked = True
        import threading
        threading.Thread(target=self.ask_for_update, daemon=True).start()

    def ask_for_update(self, ask=False):
        """Спросить сервер. ask — игрок сам нажал «Обновление» в настройках.

        Файл версии лежит в закрытом репозитории: без входа телефон его не прочитает.
        Поэтому при неудаче честно открываем страницу релизов, а не пишем, что
        обновлений нет.
        """
        found, alive = updater.poll(updater.VERSION)
        if found:
            Clock.schedule_once(lambda dt: self.show_update(found), 0)
        elif not ask:
            return
        elif alive:
            Clock.schedule_once(lambda dt: self.toast("Обновлений нет: стоит последняя версия"), 0)
        else:
            def tell(_dt):
                self.toast("Проверить не удалось — открываю страницу обновлений")
                open_link(updater.releases_page())
            Clock.schedule_once(tell, 0)

    def check_now(self):
        """Кнопка «Обновление» в настройках: проверяем ещё раз, не мешая игре."""
        import threading
        threading.Thread(target=lambda: self.ask_for_update(True), daemon=True).start()

    def show_update(self, found):
        """Показать окно обновления поверх сцены."""
        window = getattr(self, "update_window", None)
        if (window and window.parent) or not found:
            return
        if not self.settings.ready:
            # Профиль ещё не создан: обязательное окно важнее, спросим про обновление позже.
            Clock.schedule_once(lambda dt: self.show_update(found), 20)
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
        """Шестерёнка в верхней панели: графика, погода, профиль и секретный код."""
        if getattr(self, "settings_window", None) and self.settings_window.parent:
            return
        self.settings_window = SettingsOverlay(self.settings, on_change=self.apply_setting,
                                               on_profile=self.open_profile,
                                               on_code=self.open_admin, on_update=self.check_now)
        self.stage.add_widget(self.settings_window)

    def apply_setting(self, key, value):
        """Настройку поменяли: сразу показываем, что она значит."""
        if key == "weather":
            self.scene.set_effects(value)
            self.toast("Погода включена" if value else "Погода выключена")
        elif key == "graphics":
            # Выключили графику — вместо картинки плитка с подписью экрана, не пустота.
            self.show_picture(*self.last_picture)
            self.toast("Графика включена" if value else "Графика выключена")
        elif key == "icons":
            # Значки на кнопках: экран перерисовывается сразу, без перезапуска.
            if getattr(self, "last_result", None):
                self.render(self.last_result)
            self.toast("Кнопки со значками" if value else "Кнопки без значков")

    def open_profile(self, screen=False, locked=False, *_):
        """Создание профиля: пол и возраст. Открывается из настроек и при первом «Профиле».

        screen=True — окно открыто кнопкой «Профиль», после сохранения показываем профиль.
        locked=True — профиля ещё нет, окно нельзя закрыть мимо кнопки.
        """
        if getattr(self, "profile_window", None) and self.profile_window.parent:
            return
        self.profile_screen = screen
        window = getattr(self, "settings_window", None)
        if window:
            window.dismiss()
            self.settings_window = None
        self.profile_window = ProfileOverlay(self.settings, on_save=self.save_profile, locked=locked)
        self.stage.add_widget(self.profile_window)

    def require_profile(self, screen=False, *_):
        """Без профиля игра не начинается: сначала пол и возраст."""
        if self.settings.ready:
            return False
        window = getattr(self, "profile_window", None)
        if window and window.parent:
            return True
        self.open_profile(screen=screen, locked=True)
        return True

    def save_profile(self, gender, age):
        fresh = not self.settings.ready
        self.settings.choose(gender, age)
        self.profile_window = None
        self.apply_profile()
        self.toast(f"Профиль: {self.settings.who()}")
        if getattr(self, "profile_screen", False):
            self.play("профиль")
        elif fresh and self.game is not None:
            # Первый запуск: за обязательным окном уже ждёт обычный экран игры.
            self.render(self.game.start())

    def apply_profile(self):
        """Фото игрока живёт в аватарке сверху: экран профиля — только текст."""
        self.stats.show_profile(self.settings)

    def open_admin(self, *_):
        """Секретный код 37473: открываем панель администратора игры."""
        try:
            self.game.db.execute("UPDATE member SET role=5 WHERE id=?", (self.game.uid,))
            self.game.db.commit()
        except Exception:
            Logger.exception("Panelki: admin role")
        self.play("админ")

    def toast(self, text):
        """Подсказка внизу экрана: появляется и через пару секунд тает сама."""
        label = Toast(text)
        width = min(max(Window.width - dp(28), dp(180)), dp(360))
        label.size = (width, dp(46))
        label.pos = (Window.width / 2 - width / 2, dp(64))
        label.opacity = 0
        self.stage.add_widget(label)
        Animation(opacity=1, d=0.2).start(label)
        Clock.schedule_once(lambda dt: Animation(opacity=0, d=0.5, t="in_quad").start(label), 2.6)
        Clock.schedule_once(lambda dt: self.stage.remove_widget(label) if label.parent else None, 3.3)

    def fit_scrolls(self, *_):
        """The buttons take the height they need, the answer takes the rest of the screen."""
        needed = self.buttons_box.minimum_height + dp(6)
        limit = max(dp(110), Window.height * 0.38)
        self.buttons_scroll.height = min(needed, limit)

    def on_resize(self, *_):
        self.fit_scrolls()

    def show_picture(self, path, title=""):
        """Одна картинка за раз: старая текстура отпускается, а не копится в памяти.

        Графику можно выключить: тогда на месте картинки стоит плитка с подписью
        экрана — игра остаётся понятной, а не пустой.
        """
        self.last_picture = (path, title)
        if not path:
            self.picture.hide()
            self.backdrop(None)
            return
        if Path(path).stem.startswith("car"):
            # Машина вырезана из фона: она показывается отдельным окном под текстом.
            self.backdrop(None)
            if self.settings.graphics:
                self.picture.show_image(path, title)
            else:
                self.picture.show_hint(title, "графика выключена: включить в настройках ⚙")
            return
        # Фотография раздела: она становится фоном ответа, текст ложится поверх.
        self.picture.hide()
        self.backdrop(path if self.settings.graphics else None)

    def backdrop(self, path):
        """Фотография раздела под текстом. Сломанная картинка не должна ронять игру."""
        try:
            return self.answer.set_backdrop(path)
        except Exception:
            Logger.exception("Panelki: the section picture %s is not drawn", path)
            return False

    def play(self, text, payload=None):
        # Пока профиля нет — никаких действий: сначала пол и возраст.
        if self.require_profile() or self.game is None:
            return
        try:
            result = self.game.send(text, payload)
        except Exception:
            # One broken screen must not close the game. The action itself is already rolled back.
            Logger.exception("Panelki: %r failed", text)
            result = self.game.start()
            result["text"] = "⚠️ Этот экран не открылся из-за ошибки. Прогресс сохранён."
        self.render(result)

    def send_button(self, item):
        label = item["label"].lower()
        # Профиль создаётся при первом открытии: пол и возраст выбирает игрок.
        if not self.settings.ready:
            # Профиль обязателен: окно не закрывается мимо кнопки «Сохранить».
            self.require_profile(screen="профиль" in label)
            return
        self.entry.text = ""
        self.play(label, item.get("payload"))

    def send_typed(self):
        text = self.entry.text.strip()
        if not text:
            return
        self.entry.text = ""
        if self.require_profile():
            self.toast("Сначала создайте профиль: пол и возраст")
            return
        self.play(text)

    def on_pause(self):
        if hasattr(self, "game") and self.game is not None:
            self.game.db.commit()
        # В фоне сцена не рисуется: снег и окна ждут возвращения.
        self.scene.pause()
        return True

    def on_resume(self):
        """Android can lose the first picture after the return from the background, and Kivy draws
        the next one only when something changes: the screen would stay black (kivy/kivy#3671)."""
        self.scene.resume()
        # Картинка экрана заново берётся из файла: Android теряет её текстуру в фоне.
        if getattr(self, "last_picture", None):
            self.show_picture(*self.last_picture)
        # Counted, not timed: Kivy's clock is late after the pause and runs delayed calls at once.
        self.redraws = 30
        Clock.schedule_interval(self.redraw, 0.1)

    def redraw(self, _):
        Window.canvas.ask_update()
        self.redraws -= 1
        return self.redraws > 0

    def on_stop(self):
        if getattr(self, "game", None) is not None:
            self.game.close()


if __name__ == "__main__":
    PanelkiApp().run()
