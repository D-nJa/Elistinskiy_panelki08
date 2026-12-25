"""Как ответ игры выглядит на экране телефона.

Движок отдаёт текст строками, как в переписке: заголовок и список «Ключ: значение».
Здесь эти строки превращаются в разметку Kivy: заголовок крупнее, подписи
приглушены, значения жирные, деньги золотом, проценты холодным светом.
Модуль чистый, без Kivy, поэтому его легко проверить тестами.
"""
import re

# Ночной город: светлый текст, холодные подписи, золото акцента.
MUTED = "93A3BF"
GOLD = "F5C45A"
TEAL = "7FD1C1"
RUST = "F2717A"
INK = "EAF0FA"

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
    out.append(f"[b][size=19sp][color={GOLD}]{shine(shout(head))}[/color][/size][/b]")
    out.append(f"[color={MUTED}]————————[/color]")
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


TIME = re.compile(r"\b(\d{1,2}:\d{2})\b")
DATE = re.compile(r"\b(\d{1,2})\.(\d{2})\b")
PLACE = re.compile(r"📍\s*([^\n]+)")


def moment(text):
    """Время и число из строки состояния: «Вечер · 20:15 · 23.12» → 20:15 и 23."""
    found_time = TIME.search(text or "")
    found_date = DATE.search(text or "")
    found_place = PLACE.search(text or "")
    return {"time": found_time.group(1) if found_time else "",
            "day": found_date.group(1) if found_date else "",
            "place": found_place.group(1).strip() if found_place else ""}


def rows_for(items, per_row=3):
    """Кнопки по три в ряд: так помещается больше, и по ним легко попадать пальцем."""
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
# В одну строку движок ставит несколько показателей: «❤️ 100%   ⚡ 90/100».
# Разделитель — два пробела и больше, внутри числа «5 000 ₽» пробел один.
SEVERAL = re.compile(r"\s{2,}")


def chips(text):
    """Строки-показатели выносим в плашки, из текста их убираем.

    «5 000 ₽», «100%», «100/100», «-5°C» — это не строки текста, а состояние игрока.
    Одна строка может нести сразу два показателя: здоровья и энергии,— тогда у
    каждого своя плашка, иначе здоровье показывало проценты энергии.
    Возвращает ([(подпись, вид)], текст без этих строк).
    """
    kept, found = [], []
    for line in (text or "").split("\n"):
        pieces = []
        if not LETTERS.search(line) and len(found) < 3:
            for piece in SEVERAL.split(line.strip()):
                piece = piece.strip()
                if not piece or not NOT_LETTERS.sub(" ", piece).strip():
                    continue
                for pattern, kind in CHIP_RULES:
                    if pattern.search(piece):
                        pieces.append((piece, kind))
                        break
        if pieces:
            found.extend(pieces[:3 - len(found)])
            continue
        kept.append(line)
    return found, "\n".join(kept)
