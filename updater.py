"""Проверка обновлений: маленький файл версии и окно «вышло обновление».

Игра остаётся офлайновой: сеть спрашивается в отдельном потоке, с коротким
таймаутом, и любая ошибка значит «обновлений нет». Ничего не блокируется.
"""
import json
import re

# Версия этой сборки. Меняется вместе с version.json в корне репозитория.
VERSION = "1.10"
# Готовая ссылка на файл версии последнего релиза: её не надо обновлять вручную.
MANIFEST = "https://github.com/D-nJa/Elistinskiy_panelki08/releases/latest/download/version.json"
APK = "elistinskie-panelki.apk"
TIMEOUT = 4


def parts(version):
    """«1.2.3» → [1, 2, 3]: сравнивать надо числа, а не строки."""
    return [int(piece) for piece in re.findall(r"\d+", str(version or ""))] or [0]


def is_newer(remote, current):
    """Новее ли версия с сервера, чем та, что стоит у игрока."""
    left, right = parts(remote), parts(current)
    length = max(len(left), len(right))
    left += [0] * (length - len(left))
    right += [0] * (length - len(right))
    return left > right


def manifest(text):
    """Файл версии → словарь. Мусор и половина полей означают «обновлений нет»."""
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    version = str(data.get("version") or "").strip()
    if not re.search(r"\d", version):
        return None
    return {"version": version,
            "notes": str(data.get("notes") or "").strip(),
            "url": str(data.get("url") or "").strip()}


def load(url=MANIFEST, timeout=TIMEOUT):
    """Скачать файл версии. Любая беда — None, игре это не мешает."""
    try:
        import requests
        answer = requests.get(url, timeout=timeout)
        answer.raise_for_status()
        return manifest(answer.text)
    except Exception:
        return None


def check(current=VERSION, url=MANIFEST, timeout=TIMEOUT):
    """Есть ли обновление: словарь {version, notes, url} или None."""
    found = load(url, timeout)
    if not found or not is_newer(found["version"], current):
        return None
    return found


def poll(current=VERSION, url=MANIFEST, timeout=TIMEOUT):
    """(обновление или None, удалось ли вообще спросить сервер).

    Файл версии лежит в закрытом репозитории, и телефон без входа его не прочитает.
    Тогда честно говорим «проверить не удалось» и ведём на страницу релизов, а не
    врём «стоит последняя версия».
    """
    found = load(url, timeout)
    if found is None:
        return None, False
    return (found if is_newer(found["version"], current) else None), True


def releases_page(repository="D-nJa/Elistinskiy_panelki08"):
    """Страница последнего релиза: открывается в браузере телефона."""
    return f"https://github.com/{repository}/releases/latest"


def page(version, repository="D-nJa/Elistinskiy_panelki08"):
    """Страница релиза: куда вести игрока, если в файле версии нет ссылки."""
    return f"https://github.com/{repository}/releases/tag/v{version}"


def link(found, repository="D-nJa/Elistinskiy_panelki08"):
    """Ссылка на APK: из файла версии, а если её там нет — на страницу релиза."""
    return (found or {}).get("url") or page((found or {}).get("version") or VERSION, repository)
