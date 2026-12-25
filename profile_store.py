"""Профиль игрока и настройки приложения: пол, возраст, графика, погода и кнопки.

Всё это живёт рядом с сохранением игры, в settings.json: файл маленький, читается
один раз на старте и переживает перезапуск. Битый файл — это просто настройки по
умолчанию, а не упавшая игра.

Kivy здесь не нужен: правила проверяются тестами без телефона.
"""
import json
from pathlib import Path

# Секретный код админ-панели. Ровно эти цифры открывают панель игры.
SECRET_CODE = "37473"
MALE, FEMALE = "м", "ж"
MIN_AGE, MAX_AGE = 18, 70
DEFAULTS = {"gender": "", "age": 25, "graphics": True, "weather": True, "icons": True}


class Settings:
    """Настройки игрока: пол, возраст, графика, погода и значки на кнопках."""

    def __init__(self, folder):
        self.path = Path(folder) / "settings.json"
        self.data = dict(DEFAULTS)
        self.load()

    # --- файл -------------------------------------------------------------
    def load(self):
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return self.data
        if isinstance(raw, dict):
            for key, default in DEFAULTS.items():
                value = raw.get(key)
                if isinstance(value, type(default)):
                    self.data[key] = value
        if self.data["gender"] not in (MALE, FEMALE):
            self.data["gender"] = ""
        self.data["age"] = clamp_age(self.data["age"])
        return self.data

    def save(self):
        try:
            self.path.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")
        except Exception:
            # Телефон может не дать записать файл: играть это не мешает.
            pass

    # --- значения ---------------------------------------------------------
    def set(self, key, value):
        self.data[key] = value
        self.save()
        return value

    def toggle(self, key):
        return self.set(key, not self.data.get(key))

    @property
    def graphics(self):
        return bool(self.data.get("graphics", True))

    @property
    def weather(self):
        return bool(self.data.get("weather", True))

    @property
    def icons(self):
        """Значки на кнопках: выключили — кнопки становятся текстовыми."""
        return bool(self.data.get("icons", True))

    @property
    def gender(self):
        return self.data.get("gender") or ""

    @property
    def age(self):
        return clamp_age(self.data.get("age"))

    @property
    def ready(self):
        """Профиль создан: пол выбран, значит можно показать своё фото."""
        return self.gender in (MALE, FEMALE)

    def choose(self, gender, age):
        """Пол и возраст выбраны в окне создания профиля."""
        self.data["gender"] = gender if gender in (MALE, FEMALE) else MALE
        self.data["age"] = clamp_age(age)
        self.save()

    # --- что показать -----------------------------------------------------
    def who(self):
        """«МУЖЧИНА · 24 ГОДА» для карточки игрока. Пусто, пока профиль не создан."""
        if not self.ready:
            return ""
        return f"{'МУЖЧИНА' if self.gender == MALE else 'ЖЕНЩИНА'} · {self.age} {years(self.age)}"

    def avatar(self):
        """Файл аватарки по полу: у каждого свой герой."""
        return "male.jpg" if self.gender != FEMALE else "female.jpg"

    def face(self):
        """Крупный план героя для аватарки: в кадре он стоит слева, спиной к городу."""
        return "male_face.jpg" if self.gender != FEMALE else "female_face.jpg"


def clamp_age(age):
    try:
        age = int(age)
    except (TypeError, ValueError):
        age = DEFAULTS["age"]
    return max(MIN_AGE, min(MAX_AGE, age))


def years(age):
    """24 года, 25 лет, 31 год — по-русски, а не «24 год»."""
    age = abs(int(age))
    if age % 100 in range(11, 15):
        return "лет"
    return {1: "год", 2: "года", 3: "года", 4: "года"}.get(age % 10, "лет")


def code_ok(text):
    """Секретный код админ-панели: 37473."""
    return (text or "").strip() == SECRET_CODE
