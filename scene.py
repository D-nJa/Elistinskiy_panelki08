"""Погода на сцене: числа и правила, без Kivy.

Сцена (`winter.py`) — это холст, а сколько на нём снега, дождя, облаков, тумана
и марева, решают таблицы отсюда. Так их видно тестам: Kivy на компьютере
разработчика нет, а правила погоды проверить надо.
"""

# Какой кадр сцены соответствует времени суток движка.
SCENES = {"morning": "scene_day.jpg", "day": "scene_day.jpg",
          "evening": "scene_evening.jpg", "night": "scene_night.jpg"}

# Сколько снежинок рисовать. «Облачно» — это облака, а не снег: 0.
SNOW = {"snow": 66, "storm": 96, "rain": 0, "fog": 14, "clouds": 0,
        "wind": 26, "clear": 24, "heat": 0}
# Сколько штрихов дождя: у грозы плотнее и быстрее.
RAIN = {"rain": 96, "storm": 140}
# Сила ветра: от неё зависит наклон снега и скорость дождя.
WIND = {"storm": 190, "wind": 80, "snow": 46, "fog": 10, "clouds": 20,
        "clear": 8, "rain": 60, "heat": 6}
# Тёмная пелена облаков: гуще в непогоду, в ясный день её нет.
CLOUD = {"clouds": 0.55, "storm": 0.62, "rain": 0.45, "snow": 0.35,
         "fog": 0.28, "wind": 0.18, "clear": 0.0, "heat": 0.0}
# Облако — не один овал, а пять мягких пятен: широкое основание, пара клубов
# сверху и по бокам. Так у него рваный силуэт и тающие края, как у настоящего.
# (сдвиг по x, сдвиг по y, ширина, высота, доля прозрачности) — в долях облака.
CLOUD_SHAPE = ((0.00, 0.00, 1.00, 0.62, 0.90),
               (-0.26, 0.10, 0.58, 0.44, 0.72),
               (0.24, 0.08, 0.62, 0.46, 0.68),
               (0.02, 0.20, 0.48, 0.38, 0.55),
               (-0.07, -0.10, 0.80, 0.50, 0.42))
# Цвет облачности: днём она светлее неба и мягкая, ночью — почти чёрная.
CLOUD_TINT = {"day": (0.26, 0.30, 0.38), "morning": (0.22, 0.26, 0.35),
              "evening": (0.11, 0.13, 0.21), "night": (0.05, 0.07, 0.13)}
# Три облака: где им быть (доля высоты от низа) и сколько они занимают.
CLOUD_ROWS = ((0.70, 0.70, 0.15), (0.785, 0.90, 0.18), (0.87, 1.10, 0.21))

# Белая мгла: в туман сцена почти теряется, в снегопад и дождь — чуть-чуть.
FOG = {"fog": 0.42, "snow": 0.09, "storm": 0.13, "rain": 0.11,
       "clouds": 0.04, "clear": 0.0, "wind": 0.03, "heat": 0.0}
# Марево над асфальтом: только в жару.
HEAT = {"heat": 0.30}
# Сколько живых окон зажигать: ночью больше всего, днём почти нет.
WINDOWS = {"night": 12, "evening": 9, "morning": 4, "day": 3}


def effect(sky):
    """Что за погода: '🌧 Дождь · +12°C' → 'rain'."""
    sky = sky or ""
    if "Метель" in sky or "Снег" in sky or "Мороз" in sky:
        return "snow"
    if "Гроза" in sky:
        return "storm"
    if "Дождь" in sky or "Морось" in sky:
        return "rain"
    if "Ветер" in sky:
        return "wind"
    if "Жара" in sky:
        return "heat"
    if "Туман" in sky:
        return "fog"
    if "Облачно" in sky:
        return "clouds"
    return "clear"


def flakes(weather):
    """Сколько снежинок положено этой погоде."""
    return SNOW.get(weather, 24)


def drops(weather):
    """Сколько штрихов дождя положено этой погоде."""
    return RAIN.get(weather, 0)


def wind(weather):
    return WIND.get(weather, 10)


def clouds(weather):
    return CLOUD.get(weather, 0.0)


def cloud_tint(period):
    """Цвет облаков для времени суток: днём светлее, ночью почти чёрный."""
    return CLOUD_TINT.get(period, CLOUD_TINT["night"])


def fog(weather):
    return FOG.get(weather, 0.0)


def heat(weather):
    return HEAT.get(weather, 0.0)


def windows_for(period):
    """Сколько окон мигает в это время суток."""
    return WINDOWS.get(period, 6)
