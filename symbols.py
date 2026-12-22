"""Fonts for the symbols that Kivy's default font does not have.

Kivy draws a label with a single font, and Roboto has no emoji: every one of them came
out as an empty box. markup() puts font tags around such symbols.
"""
import re
from pathlib import Path

from kivy import kivy_data_dir
from kivy.core.text import LabelBase
from kivy.utils import escape_markup

LabelBase.register("Emoji", str(Path(__file__).with_name("fonts") / "Twemoji.ttf"))
LabelBase.register("Symbols", str(Path(kivy_data_dir) / "fonts" / "DejaVuSans.ttf"))

# The emoji font has no glyphs for these. A new symbol that shows up as a box belongs here.
PLAIN = "→↻▰▱●★☆✓➤"
SPECIAL = re.compile(
    f"(?P<Symbols>[{PLAIN}]+)"
    f"|(?P<Emoji>(?:(?![{PLAIN}])[\u2190-\u21ff\u2300-\u23ff\u25a0-\u27bf\u2b00-\u2bff\U0001f000-\U0001faff])+)"
)


def markup(text):
    """Text for a label with markup=True, looking the same as the plain one."""
    text = escape_markup(text.replace("\ufe0f", "").replace("＋", "+"))
    return SPECIAL.sub(lambda m: f"[font={m.lastgroup}]{m[0]}[/font]", text)


def decorate(text):
    """Fonts for the emoji of a text that already carries Kivy markup.

    markup() escapes everything, because it is given plain game text. The answer
    of the screen has its own tags (bold, size, colour), so only the symbols are
    wrapped here and the tags stay alive.
    """
    return SPECIAL.sub(lambda m: f"[font={m.lastgroup}]{m[0]}[/font]", text)
