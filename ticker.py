"""Живой отсчёт в ответах игры: «⏳ Осталось 4 сек.» тикает сам.

Раньше секунды в ответе были застывшим числом: чтобы узнать, сколько осталось,
приходилось снова и снова нажимать кнопку. Здесь только арифметика над текстом —
без Kivy, поэтому её видно тестам.
"""
import re

# «4 сек.», «через 8 секунд», «через 12 с» — движок пишет время по-разному.
COUNTDOWN = re.compile(r"(\d+)\s*(?:сек\w*|с)\b")


def marks(text):
    """Где в тексте стоят секунды: (начало, конец, значение)."""
    return [(found.start(1), found.end(1), int(found.group(1)))
            for found in COUNTDOWN.finditer(str(text or ""))]


def after(text, spots, passed):
    """Тот же текст, но секунды уменьшены на passed и не уходят ниже нуля."""
    text = str(text or "")
    pieces, last = [], 0
    for begin, end, value in spots:
        pieces.append(text[last:begin])
        pieces.append(str(max(0, value - int(passed))))
        last = end
    pieces.append(text[last:])
    return "".join(pieces)


def finished(spots, passed):
    """Все отсчёты в тексте дотикали до нуля?"""
    return bool(spots) and all(value - int(passed) <= 0 for _, _, value in spots)
