"""Как ответ игры выглядит на экране телефона.

Движок отдаёт текст строками, как в переписке: заголовок и список «Ключ: значение».
Здесь эти строки превращаются в разметку Kivy: заголовок крупнее, подписи
приглушены, значения жирные, деньги золотом, проценты холодным светом.
Модуль чистый, без Kivy, поэтому его легко проверить тестами.
"""
import re

# Плакат девяностых: бумага, тушь и ржавчина. Текст тёмный, деньги — тёмное золото.
MUTED = "6E5C43"
GOLD = "9C6A16"
TEAL = "3E6B63"
RUST = "A6402A"
INK = "2A1E12"

# «5 000 ₽», «12 500 ₽» — деньги всегда с неразрывным пробелом или обычным.
MONEY = re.compile(r"(\d(?:[\d\u00a0 ]*\d)?)\s?₽")
PERCENT = re.compile(r"(?<![\d/])(\d{1,3})\s?%")
PAIR = re.compile(r"^([^:]{2,26}):\s*(.+)$")
# Строка состояния вроде «Вечер · 17:02 · 22.12».
META = re.compile(r"^[^:]{2,40}·[^:]{2,40}")


def escape(text):
    """Текст игры может содержать квадратные скобки: Kivy принял бы их за разметку."""
    return (text or "").replace("&", "&amp;").replace("[", "&bl;")


def shout(text):
    """Заглавные буквы, но не трогая служебные последовательности разметки."""
    return (text.replace("&bl;", "\x00").replace("&amp;", "\x01")
            .upper().replace("\x00", "&bl;").replace("\x01", "&amp;"))


def shine(line):
    """Деньги золотом, проценты холодным светом: числа видно с одного взгляда."""
    line = MONEY.sub(lambda found: f"[color={GOLD}]{found.group(1).strip()} ₽[/color]", line)
    line = PERCENT.sub(lambda found: f"[color={TEAL}]{found.group(0)}[/color]", line)
    return line


def format_answer(text):
    """Строки движка → разметка экрана: заголовок, состояние, карточки строк."""
    raw = [line.rstrip() for line in escape(text).split("\n")]
    lines = [line for line in raw if line.strip()]
    if not lines:
        return ""
    out = []
    head = lines[0]
    # Первая строка — название экрана: крупно, с золотой чертой под ним.
    out.append(f"[b][size=19sp][color={RUST}]{shine(shout(head))}[/color][/size][/b]")
    out.append(f"[color={RUST}]————————[/color]")
    body = lines[1:]
    for index, line in enumerate(body):
        if META.match(line) and ":" not in line.split("·")[0]:
            out.append(f"[color={MUTED}]{line}[/color]")
            continue
        pair = PAIR.match(line)
        if pair and len(pair.group(1).split()) <= 3:
            key, value = pair.group(1).strip(), pair.group(2).strip()
            out.append(f"[color={MUTED}]{key}[/color]   [b]{shine(value)}[/b]")
            continue
        out.append(shine(line))
    return "\n".join(out)


def rows_for(items, per_row=2):
    """Кнопки по две в ряд: так они читаются и по ним легко попадать пальцем."""
    if len(items) <= 2:
        return [[item] for item in items]
    return [items[index:index + per_row] for index in range(0, len(items), per_row)]


# --- панель состояния -------------------------------------------------------
CHIP_RULES = (
    (re.compile(r"₽"), "money"),
    (re.compile(r"\d\s?%"), "health"),
    (re.compile(r"\d+\s?/\s?\d+"), "energy"),
    (re.compile(r"°C|°"), "weather"),
)
NOT_LETTERS = re.compile(r"[^0-9A-Za-zА-Яа-яЁё₽%°/.,+\-\u00a0 ]")
LETTERS = re.compile(r"[A-Za-zА-Яа-яЁё]")


def chips(text):
    """Строки-показатели выносим в плашки, из текста их убираем.

    «5 000 ₽», «100%», «100/100», «-5°C» — это не строки текста, а состояние игрока.
    Возвращает ([(подпись, вид)], текст без этих строк).
    """
    kept, found = [], []
    for line in (text or "").split("\n"):
        bare = NOT_LETTERS.sub(" ", line).strip()
        meaningful = line.strip()
        if bare and not LETTERS.search(line) and len(found) < 3:
            for pattern, kind in CHIP_RULES:
                if pattern.search(line):
                    found.append((meaningful, kind))
                    break
            else:
                kept.append(line)
            continue
        kept.append(line)
    return found, "\n".join(kept)
