"""Smoke test for the source game running with no VK token or network."""
import random
import tempfile
import unittest
from pathlib import Path

import updater
from offline_engine import OfflineGame


def click(game, screen, fragment):
    for row in screen["buttons"]:
        for item in row:
            if fragment.lower() in item["label"].lower():
                return game.send(item["label"].lower(), item.get("payload"))
    raise AssertionError(f"Button not found: {fragment}")


class OfflineGameSmokeTest(unittest.TestCase):
    def test_gameplay_and_save(self):
        with tempfile.TemporaryDirectory() as save_dir:
            game = OfflineGame(save_dir)
            screen = game.start()
            self.assertTrue(screen["buttons"])
            screen = click(game, screen, "Работа")
            self.assertIn("Можно выйти на смену", screen["text"])
            before = 5000
            screen = click(game, screen, "На смену")
            self.assertIn("Баланс:", screen["text"])
            game.close()

            game = OfflineGame(save_dir)
            screen = click(game, game.start(), "Профиль")
            self.assertIn("Наличные:", screen["text"])
            self.assertNotIn(f"Наличные: {before} ₽", screen["text"])
            game.close()

    def test_answers_are_styled_for_the_player(self):
        with tempfile.TemporaryDirectory() as save_dir:
            game = OfflineGame(save_dir)
            menu = game.start()
            self.assertIn("❤️ 100%", menu["text"])
            self.assertNotIn("За 5 минут", menu["text"])
            self.assertIn("👤 Житель\n", click(game, menu, "Профиль")["text"])
            game.close()

    def test_story_log_shows_the_chosen_option(self):
        for option in (0, 1):
            with self.subTest(option=option), tempfile.TemporaryDirectory() as save_dir:
                game = OfflineGame(save_dir)
                screen = click(game, click(game, game.start(), "Улицы"), "Тени Элисты")
                chosen = screen["buttons"][option][0]["label"]
                screen = click(game, screen, chosen)
                # key411 ставит значок ✅/❌ на кнопку, а в журнал пишет те же слова без значка.
                words = chosen.split(" ", 1)[-1] if chosen[:1] in "✅❌" else chosen
                self.assertIn(words, click(game, screen, "Мой путь")["text"])
                game.close()

    def test_weather_and_pictures(self):
        """The screen tells the app which sky to draw and which picture to show."""
        with tempfile.TemporaryDirectory() as save_dir, tempfile.TemporaryDirectory() as pictures:
            Path(pictures, "city.jpg").write_bytes(b"\xff\xd8\xff\xd9")  # only the name matters here
            game = OfflineGame(save_dir, pictures=pictures)
            screen = game.start()
            self.assertIn(screen["weather"]["period"], ("morning", "day", "evening", "night"))
            self.assertIn("\u00b0C", screen["weather"]["sky"])
            self.assertTrue(screen["picture"].endswith("city.jpg"))
            self.assertIsNone(game.send("помощь")["picture"])  # a screen without a file shows none
            game.close()

    def test_random_play(self):
        """No screen fails, and none of them talks about VK."""
        with tempfile.TemporaryDirectory() as save_dir:
            game = OfflineGame(save_dir)
            screen = game.start()
            choice = random.Random(1).choice
            for _ in range(2000):
                item = choice([item for row in screen["buttons"] for item in row])
                screen = game.send(item["label"].lower(), item.get("payload"))
                self.assertNotRegex(screen["text"], r"\b(ВК|VK)\b")
            game.close()


if __name__ == "__main__":
    unittest.main()


class NinetiesTest(unittest.TestCase):
    """The catalogue of the nineties and the pictures that go with it."""

    def test_fifty_cars_of_the_nineties(self):
        import cars90
        import garage
        self.assertEqual(len(garage.models), 51)          # «Пешком» and fifty cars
        self.assertEqual(garage.models[0], "Пешком")
        self.assertEqual(len(set(garage.models)), 51)
        self.assertEqual(len(cars90.CARS), 50)
        # Prices grow with the car and none of them is a modern supercar.
        self.assertTrue(all(5000 <= price <= 250000 for _, price in cars90.CARS))
        prices = [price for _, price in cars90.CARS]
        self.assertEqual(min(prices), 7000)          # «Запорожец»
        self.assertGreaterEqual(max(prices), 150000)   # W124
        brands = {cars90.brand(name) for name in garage.models[1:]}
        self.assertIn("ВАЗ", brands)
        self.assertIn("Москвич", brands)
        self.assertIn("Mercedes", brands)
        self.assertEqual(garage.label(0), "Пешком")
        self.assertEqual(garage.label(4), "ВАЗ 2106 «шестёрка»")

    def test_no_modern_things_left(self):
        import pathlib
        words = ("iPhone", "Redmi", "Realme", "Galaxy Ultra", "Pixel Pro", "AirPods", "смартфон")
        sources = [p for p in pathlib.Path(__file__).parent.glob("*.py") if p.name != pathlib.Path(__file__).name]
        for path in sources:
            text = path.read_text(encoding="utf-8")
            for word in words:
                self.assertNotIn(word, text, f"{word} in {path.name}")

    def test_tuning_is_soviet(self):
        import tuning
        names = {name for part in tuning.parts for name in part[1:4]}
        self.assertIn("Колпаки", names)
        self.assertIn("Кенгурятник", names)
        self.assertIn("Прямоток", names)
        for modern in ("Алькантара", "Пневма", "RGB", "Атермальная", "Карбон", "Pride"):
            self.assertNotIn(modern, names)

    def test_elista_pictures_exist(self):
        import pathlib
        folder = pathlib.Path(__file__).with_name("pictures")
        # No Pillow here: the CI installs it later, so the pictures are checked by their heads.
        for name, magic in (("elista_bg.jpg", b"\xff\xd8"), ("elista_sky.png", b"\x89PNG"),
                            ("scene_day.jpg", b"\xff\xd8"), ("scene_evening.jpg", b"\xff\xd8"),
                            ("scene_night.jpg", b"\xff\xd8")):
            path = folder / name
            self.assertTrue(path.exists(), name)
            self.assertTrue(path.read_bytes()[:2] == magic or path.read_bytes()[:4] == magic, name)
        # Every model of the catalogue has a picture of its own, and it is small.
        import garage
        for number in range(1, len(garage.models)):
            path = folder / f"car{number}.png"
            self.assertTrue(path.exists(), f"нет картинки car{number}.png ({garage.label(number)})")
            self.assertLess(path.stat().st_size, 90_000, path.name)
        self.assertLess((folder / "elista_bg.jpg").stat().st_size, 120_000)

    def test_cars_are_cut_out_and_not_copies_of_each_other(self):
        """У каждой из 50 машин своя картинка без студийного фона.

        Раньше пять моделей подряд показывали один и тот же кадр вместе с фоном —
        это и было «машины повторяются».
        """
        import pathlib
        import hashlib
        folder = pathlib.Path(__file__).with_name("pictures")
        seen = {}
        for number in range(1, 51):
            path = folder / f"car{number}.png"
            data = path.read_bytes()
            self.assertEqual(data[:4], b"\x89PNG", path.name)
            # IHDR: ширина, высота, глубина, тип цвета. 6 — RGBA, 3 — палитра,
            # у обеих прозрачность приходит в картинку (у палитры — куском tRNS).
            self.assertIn(data[25], (3, 6), path.name)
            self.assertTrue(data[25] == 6 or b"tRNS" in data, f"{path.name}: нет прозрачного фона")
            digest = hashlib.md5(data).hexdigest()
            self.assertNotIn(digest, seen, f"{path.name} — копия {seen.get(digest)}")
            seen[digest] = path.name
        self.assertEqual(len(seen), 50)

    def test_a_car_picture_shows_the_right_kind_of_car(self):
        """Тип кузова на рисунке совпадает с моделью.

        Жалоба была именно такой: «Запорожец» показывал «Москвича», ВАЗ 2102 был
        седаном, а пять машин подряд — одна и та же картинка. Теперь рисунок
        строится из описания модели, и описание проверяется здесь.
        """
        import carspecs
        import cars90
        self.assertEqual(sorted(carspecs.CARS), list(range(1, 51)))
        # Любой тип кузова из описания умеет рисоваться: есть профиль, окна и стойки.
        for number, car in carspecs.CARS.items():
            self.assertIn(car["kind"], carspecs.TOP, number)
            self.assertIn(car["kind"], carspecs.GLASS_TOP, number)
            self.assertIn(car["kind"], carspecs.PILLARS, number)
        expected = {
            2: "wagon",        # ВАЗ 2102 — универсал, а не седан
            7: "hatch3",       # 2108 — трёхдверный хэтчбек
            8: "hatch5", 9: "hatch5",
            12: "niva", 13: "niva",
            14: "mini",        # Ока — маленькая
            16: "hatch5", 17: "hatch5",
            19: "wagon",       # Иж 2125 «Комби» — универсал
            20: "zaz",         # ЗАЗ 968 — свой маленький кузов
            21: "luaz",
            26: "van",         # Газель
            27: "jeep", 28: "jeep",
            29: "cabover",     # УАЗ 3741 «буханка»
        }
        for number, kind in expected.items():
            self.assertEqual(carspecs.CARS[number]["kind"], kind, cars90.CARS[number - 1][0])
        # Ни одна пара «кузов + краска» не повторяется: машин пятьдесят, все разные.
        looks = {(car["kind"], tuple(car["body"])) for car in carspecs.CARS.values()}
        self.assertEqual(len(looks), 50)

    def test_weather_turns_into_the_right_scene(self):
        """Погода движка превращается в снег, дождь, облака, туман и марево."""
        import scene

        self.assertEqual(scene.effect("🌧 Дождь · +12°C"), "rain")
        self.assertEqual(scene.effect("🌨 Снег · −5°C"), "snow")
        self.assertEqual(scene.effect("🌪 Метель · −12°C"), "snow")
        self.assertEqual(scene.effect("⛈ Гроза · +18°C"), "storm")
        self.assertEqual(scene.effect("☁ Облачно · +9°C"), "clouds")
        self.assertEqual(scene.effect("🌫 Туман · +3°C"), "fog")
        self.assertEqual(scene.effect("☀️ Жара · +32°C"), "heat")
        self.assertEqual(scene.effect("🌬 Ветер · +10°C"), "wind")
        self.assertEqual(scene.effect(""), "clear")
        # Облачно — это облака, а не снегопад: раньше в облачную погоду шёл снег.
        self.assertEqual(scene.flakes("clouds"), 0)
        self.assertEqual(scene.drops("clouds"), 0)
        self.assertGreater(scene.clouds("clouds"), 0.3)
        self.assertGreater(scene.flakes("snow"), 0)
        self.assertGreater(scene.drops("rain"), 0)
        # Туман закрывает кадр сильнее, чем ясная погода, а марево бывает только в жару.
        self.assertGreater(scene.fog("fog"), scene.fog("clear"))
        self.assertGreater(scene.heat("heat"), 0)
        self.assertEqual(scene.heat("clear"), 0)
        for weather in ("snow", "storm", "rain", "fog", "clouds", "wind", "clear", "heat"):
            for value in (scene.flakes(weather), scene.drops(weather), scene.wind(weather)):
                self.assertGreaterEqual(value, 0, weather)
        for period in ("morning", "day", "evening", "night"):
            self.assertIn(period, scene.SCENES)
            self.assertGreater(scene.windows_for(period), 0, period)
        # Ночью город светится сильнее, чем днём.
        self.assertGreater(scene.windows_for("night"), scene.windows_for("day"))

    def test_living_windows_are_marked_on_the_scenes(self):
        """Окна для живой сцены найдены на всех кадрах и лежат внутри кадра."""
        import windows

        spots = windows.load()
        self.assertEqual(sorted(spots), ["scene_day.jpg", "scene_evening.jpg", "scene_night.jpg"])
        for name, values in spots.items():
            self.assertGreater(len(values), 20, name)
            for x, y, size in values:
                self.assertTrue(0.0 <= x <= 1.0 and 0.0 <= y <= 1.0, name)
                self.assertTrue(0.004 <= size <= 0.05, name)
        picked = windows.pick(spots, "scene_night.jpg", 8)
        self.assertEqual(len(picked), 8)
        self.assertTrue(set(picked) <= set(spots["scene_night.jpg"]))
        self.assertEqual(windows.pick(spots, "нет-такого-кадра.jpg", 8), [])
        self.assertEqual(windows.pick({}, "scene_night.jpg", 8), [])

    def test_the_seconds_tick_by_themselves(self):
        """«⏳ Осталось 4 сек.» уменьшается само, а на нуле не уходит в минус."""
        import ticker

        text = "⏳ Осталось 4 сек."
        spots = ticker.marks(text)
        self.assertEqual([value for _, _, value in spots], [4])
        self.assertEqual(ticker.after(text, spots, 0), "⏳ Осталось 4 сек.")
        self.assertEqual(ticker.after(text, spots, 3), "⏳ Осталось 1 сек.")
        self.assertEqual(ticker.after(text, spots, 9), "⏳ Осталось 0 сек.")
        self.assertFalse(ticker.finished(spots, 3))
        self.assertTrue(ticker.finished(spots, 4))
        # Несколько отсчётов в одном ответе и текст без них.
        many = "Смена через 12 сек. • автобус через 40 сек."
        spots = ticker.marks(many)
        self.assertEqual(len(spots), 2)
        self.assertEqual(ticker.after(many, spots, 5), "Смена через 7 сек. • автобус через 35 сек.")
        # Движок пишет время по-разному: «сек.», «с», «секунд».
        for text in ("⏳ Осталось 8 сек.", "Следующая смена через 8 с",
                     "Смена через 8 секунд."):
            self.assertEqual([value for _, _, value in ticker.marks(text)], [8], text)
        shift = "Следующая смена через 8 с"
        self.assertEqual(ticker.after(shift, ticker.marks(shift), 3),
                         "Следующая смена через 5 с")
        self.assertEqual(ticker.marks("Просто ответ без времени."), [])
        self.assertFalse(ticker.finished([], 5))

    def test_the_app_ticks_and_shows_a_loading_screen(self):
        """Отсчёт и экран загрузки подключены к приложению, а не лежат мёртвым кодом."""
        source = (Path(__file__).with_name("main.py")).read_text(encoding="utf-8")
        self.assertIn("self.start_countdown(rest)", source)
        self.assertIn("class LoadingVeil(FloatLayout)", source)
        self.assertIn("self.loading = LoadingVeil()", source)
        # Долгие отсчёты тикают реже: телефон не просыпается впустую.
        self.assertIn("0.5 if longest <= 120 else 5.0", source)
        # Сцена тоже обновляется сама, а не только по нажатиям.
        self.assertIn("Clock.schedule_interval(self.refresh_scene, 60)", source)

    def test_clouds_are_soft_and_layered(self):
        """Облако — несколько мягких пятен, а не один серый овал на всё небо."""
        import scene as scenery

        # Пять пятен на облако, три облака: у каждого свой силуэт, а не одна клякса.
        self.assertEqual(len(scenery.CLOUD_SHAPE), 5)
        self.assertEqual(len(scenery.CLOUD_ROWS), 3)
        for spot in scenery.CLOUD_SHAPE:
            self.assertEqual(len(spot), 5)
            self.assertLessEqual(spot[4], 1.0)          # доля прозрачности
        # Днём облачность светлее, ночью почти чёрная.
        day, night = scenery.cloud_tint("day"), scenery.cloud_tint("night")
        self.assertGreater(sum(day), sum(night))
        self.assertEqual(scenery.cloud_tint("не время суток"), night)
        # В сцене это действительно пятна с мягкой текстурой, а не эллипсы.
        winter = (Path(__file__).with_name("winter.py")).read_text(encoding="utf-8")
        self.assertIn("def soft_blob(", winter)
        self.assertIn("Rectangle(texture=self.blob)", winter)
        self.assertIn("scenery.CLOUD_SHAPE", winter)
        self.assertNotIn("для index, cloud in enumerate(self.clouds):", winter)

    def test_the_loading_screen_is_alive(self):
        """Заставка живая: снег, подписи по шагам, и её видно до открытия базы."""
        source = (Path(__file__).with_name("main.py")).read_text(encoding="utf-8")
        self.assertIn("def say(self, text):", source)
        self.assertIn("self.snow = []", source)
        self.assertIn('self.say_loading("читаем сохранение…")', source)
        self.assertIn('self.say_loading("ставим город…")', source)
        # Заставка успевает нарисоваться до того, как поднимется база игры.
        self.assertIn("Clock.schedule_once(self.open_game, 0.25)", source)
        # Картинка запуска — тёмная заставка того же цвета, а не светлая картина.
        spec = (Path(__file__).with_name("buildozer.spec")).read_text(encoding="utf-8")
        self.assertIn("android.presplash_color = #0B1220", spec)
        self.assertIn('"deep": "#0B1220"', source)

    def test_the_update_window_knows_numbers_not_strings(self):
        """«1.10» новее «1.9»: версии сравниваются числами, а не как строки."""
        import updater

        self.assertTrue(updater.is_newer("1.10", "1.9"))
        self.assertFalse(updater.is_newer("1.9", "1.10"))

    def test_the_profile_is_asked_for_before_anything_else(self):
        """Без профиля игра сначала требует пол и возраст, а не показывает меню."""
        source = (Path(__file__).with_name("main.py")).read_text(encoding="utf-8")
        # Окно профиля умеет быть обязательным: без крестика и без тапа мимо.
        self.assertIn("def __init__(self, title, height, locked=False, **kwargs)", source)
        self.assertIn("if self.locked:", source)
        self.assertIn("return          # обязательное окно закрывается только своим «Сохранить»",
                      source)
        # Игра спрашивает профиль при старте и перед каждым действием.
        self.assertIn("def require_profile(self, screen=False, *_):", source)
        self.assertIn("self.require_profile()", source)
        self.assertIn("if self.require_profile() or self.game is None:", source)
        # После первого сохранения экран показывается заново, уже с профилем.
        self.assertIn("elif fresh and self.game is not None:", source)

    def test_the_scene_survives_an_empty_forecast(self):
        """The scene starts before the game says a word: an empty forecast must not crash."""
        here = Path(__file__).with_name("winter.py")
        source = here.read_text(encoding="utf-8")
        self.assertIn("weather = weather or {}", source)   # the scene starts with no forecast at all
        self.assertNotIn(".split()[-1]", source)          # the line that crashed the app once
        # Кадры сцены теперь выбираются в scene.py: без Kivy это видно тестам.
        frames = source + here.with_name("scene.py").read_text(encoding="utf-8")
        for name in ("scene_day.jpg", "scene_evening.jpg", "scene_night.jpg"):
            self.assertIn(name, frames)
        # And the same line, copied as it is, works for every shape of the answer.
        namespace = {}
        exec("def name(weather):\n"
             "    words = (weather.get('name') or '').split()\n"
             "    return words[-1] if words else ''\n", namespace)
        self.assertEqual(namespace["name"]({}), "")
        self.assertEqual(namespace["name"]({"name": "🌇 Вечер"}), "Вечер")

    def test_cars_have_pictures_on_their_screens(self):
        """The dealer card, the garage and the tuning shop show the car of the moment."""
        with tempfile.TemporaryDirectory() as save_dir:
            game = OfflineGame(save_dir)
            game.send("меню")
            game.db.execute("UPDATE players SET cash=200000 WHERE id=1")
            game.db.commit()
            self.assertTrue(game.send("автосалон")["picture"].endswith("car1.png"))
            game.send("купить авто 12")
            game.send("подтвердить")
            for command in ("гараж", "моя машина", "тюнинг"):
                self.assertTrue(game.send(command)["picture"].endswith("car12.png"), command)
            game.close()

    def test_the_profile_screen_is_text_only(self):
        """Фото игрока показывается аватаркой сверху, а не картинкой в профиле."""
        with tempfile.TemporaryDirectory() as save_dir:
            game = OfflineGame(save_dir)
            game.send("меню")
            for command in ("профиль", "общение", "сообщество"):
                screen = game.send(command)
                self.assertIsNone(screen["picture"], command)
                self.assertTrue(screen["text"].strip(), command)
            game.close()

    def test_the_admin_panel_has_no_system_section_and_no_engine_version(self):
        """Раздел «Система» убран, а «5.2.1» больше нигде не показывается."""
        with tempfile.TemporaryDirectory() as save_dir:
            game = OfflineGame(save_dir)
            game.send("меню")
            game.db.execute("INSERT OR REPLACE INTO member(id,role) VALUES(?,5)", (1,))
            game.db.commit()
            panel = game.send("админ")
            labels = [item["label"] for row in panel["buttons"] for item in row]
            joined = " ".join(labels).lower()
            self.assertNotIn("система", joined)
            self.assertNotIn("5.2.1", panel["text"])
            for row in panel["buttons"]:
                for item in row:
                    if "акции" in item["label"].lower():
                        inner = game.send(item["label"], item.get("payload"))
                        self.assertNotIn("5.2.1", inner["text"])
            more = game.send("ещё")
            self.assertNotIn("5.2.1", more["text"])
            self.assertNotIn("Версия игры", more["text"])
            game.close()

    def test_the_update_check_admits_it_could_not_ask(self):
        """Закрытый репозиторий: проверка честно говорит «не удалось», а не «последняя версия»."""
        import updater
        found, alive = updater.poll("1.4", url="https://example.invalid/version.json", timeout=1)
        self.assertIsNone(found)
        self.assertFalse(alive)
        self.assertTrue(updater.releases_page().endswith("/releases/latest"))
        self.assertTrue(updater.is_newer("1.5", "1.4"))
        self.assertFalse(updater.is_newer("1.4", "1.4"))
        data = updater.manifest('{"version": "1.5", "notes": "тест", "url": "https://x/y.apk"}')
        self.assertEqual(data["version"], "1.5")
        self.assertIsNone(updater.manifest("не json"))

    def test_the_app_icon_is_the_new_picture(self):
        """Значок, слои и заставка — из присланной картины, края заставки — цвет старта."""
        import pathlib
        folder = pathlib.Path(__file__).with_name("icons")
        for name in ("icon.png", "foreground.png", "background.png", "presplash.jpg", "source.jpg"):
            path = folder / name
            self.assertTrue(path.exists(), name)
            self.assertGreater(path.stat().st_size, 1_000, name)
        # У слоя значка и у значка углы прозрачные: лаунчер режет их по своей форме.
        self.assertEqual((folder / "foreground.png").read_bytes()[25], 6)
        self.assertEqual((folder / "icon.png").read_bytes()[25], 6)
        self.assertLess((folder / "presplash.jpg").stat().st_size, 900_000)

    def test_settings_screen_keeps_letters_mail_and_community(self):
        """«Графика» и «Кнопки» ушли в окно настроек: на экране остались письма, почта, общение."""
        with tempfile.TemporaryDirectory() as save_dir:
            game = OfflineGame(save_dir)
            game.send("меню")
            screen = game.send("настройки")
            labels = [item["label"] for row in screen["buttons"] for item in row]
            joined = " ".join(labels).lower()
            for kept in ("письма", "почта", "общение"):
                self.assertIn(kept, joined)
            self.assertNotIn("графика", joined)
            self.assertNotIn("кнопки", joined)
            game.close()

    def test_the_admin_opens_a_player_card_by_number(self):
        """Хозяин игры жмёт «Игроки → Игрок → #1» и видит карточку, а не «Нет прав»."""
        with tempfile.TemporaryDirectory() as save_dir:
            game = OfflineGame(save_dir)
            game.send("меню")
            game.db.execute("INSERT OR REPLACE INTO member(id,role) VALUES(?,5)", (1,))
            game.db.commit()

            def press(screen, word):
                for row in screen["buttons"]:
                    for item in row:
                        if word in item["label"].lower():
                            return game.send(item["label"], item.get("payload"))
                raise AssertionError(f"нет кнопки «{word}»: "
                                     f"{[i['label'] for row in screen['buttons'] for i in row]}")

            panel = game.send("админ")
            self.assertIn("Управление", panel["text"])
            tab = press(panel, "игроки")
            prompt = press(tab, "игрок")
            self.assertIn("номер", prompt["text"].lower())
            card = game.send("#1")
            self.assertIn("Наличные", card["text"])
            self.assertNotIn("Нет прав", card["text"])
            game.close()

    def test_the_screen_is_styled_not_dumped(self):
        """The answer gets a title, the money shines gold, the state goes to the chips."""
        import pretty
        text = "Элистинские панельки\nВечер · 17:03 · 22.12\n5 000 ₽\n100%  100/100\nСнег · -4°C"
        values, rest = pretty.chips(text)
        self.assertIn(("5 000 ₽", "money"), values)
        self.assertNotIn("5 000 ₽", rest)
        markup = pretty.format_answer(rest)
        self.assertIn("[size=19sp]", markup)         # заголовок вкладки крупнее основного текста
        self.assertIn("[color=F5C45A]", markup)     # заголовок золотом, как акцент интерфейса
        self.assertIn("[color=93A3BF]", markup)     # строка состояния — холодная подпись
        self.assertNotIn("5 000 ₽", markup)
        # Buttons go two in a row, and a screen with one button keeps it wide.
        self.assertEqual([len(row) for row in pretty.rows_for([1, 2, 3, 4, 5])], [3, 2])
        self.assertEqual(pretty.rows_for(["Меню"]), [["Меню"]])
        # Время и число для верхней панели берутся из строки состояния.
        self.assertEqual(pretty.moment("Вечер · 20:15 · 23.12"),
                         {"time": "20:15", "day": "23", "place": ""})
        self.assertEqual(pretty.moment(""), {"time": "", "day": "", "place": ""})
        self.assertEqual(pretty.moment("📍 1-й микрорайон")["place"], "1-й микрорайон")
        # Nothing of the engine text can break the markup.
        self.assertIn("&bl;", pretty.format_answer("Встреча [id1|Петя] в 18:00"))

    def test_graphics_instructions_have_no_xy(self):
        """An Ellipse or a Rectangle has .pos, not .x/.y: the emulator crashed on that once."""
        names = ("glow", "low", "high", "mask", "frame", "shadow", "fill", "track", "band")
        for path in ("winter.py", "main.py"):
            source = (Path(__file__).with_name(path)).read_text(encoding="utf-8")
            for name in names:
                self.assertNotIn(f"self.{name}.x", source, f"{path}: self.{name}.x")
                self.assertNotIn(f"self.{name}.y", source, f"{path}: self.{name}.y")

    def test_the_palette_keeps_buttons_apart_from_cards(self):
        """The emulator finds buttons by colour: they must not look like the cards."""
        import ast
        source = (Path(__file__).with_name("main.py")).read_text(encoding="utf-8")
        table = None
        for node in ast.parse(source).body:
            if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "COLOURS":
                table = ast.literal_eval(node.value)
        self.assertIsNotNone(table)
        self.assertNotEqual(table["paper_dark"], table["paper"])
        self.assertNotIn(table["stamp"], (table["paper"], table["paper_dark"], table["rust"]))
        # Плашки состояния не того же цвета, что кнопки: эмулятор ищет кнопки по цвету.
        self.assertNotEqual(table["chip"], table["paper_dark"])
        for name in ("paper", "paper_dark", "stamp", "ink", "rust", "gold", "teal"):
            self.assertRegex(table[name], r"^#[0-9A-F]{6}$")

    def test_the_screen_is_built_before_the_system_bars_are_measured(self):
        """Панели создаются до замера строки состояния, иначе верх уезжает под неё."""
        source = (Path(__file__).with_name("main.py")).read_text(encoding="utf-8")
        build = source.split("def build(self)", 1)[1]
        self.assertLess(build.index("self.top = TopBar()"), build.index("self.fit_system_bars()"))
        self.assertLess(build.index("self.stats = PlayerCard()"), build.index("self.fit_system_bars()"))

    def test_the_answer_is_never_faded_out_forever(self):
        """Экран гас в ноль и не возвращался: карточка ответа пропадала совсем."""
        source = (Path(__file__).with_name("main.py")).read_text(encoding="utf-8")
        self.assertNotIn("self.answer.opacity = 0", source)
        self.assertIn("Animation(opacity=1", source)

    def test_every_used_widget_is_imported(self):
        """Имя из Kivy, которое забыли импортировать, валит приложение на старте."""
        import re
        source = (Path(__file__).with_name("main.py")).read_text(encoding="utf-8")
        imports = "\n".join(line for line in source.splitlines()
                            if line.startswith(("from kivy", "import kivy")))
        for name in ("Widget", "Label", "Button", "TextInput", "ScrollView", "GridLayout",
                     "BoxLayout", "FloatLayout", "StencilView", "Image", "Animation", "Clock",
                     "NumericProperty", "Color", "Line", "Rectangle", "RoundedRectangle"):
            if re.search(rf"\b{name}\b", source):
                self.assertIn(name, imports, f"main.py использует {name}, но не импортирует")


class InterfaceTest(unittest.TestCase):
    """Экраны 1.2: настройки сверху, отправка команды, профиль и картинки разделов."""

    def read(self, name):
        return (Path(__file__).with_name(name)).read_text(encoding="utf-8")

    def test_the_send_button_is_connected(self):
        """Стрелка отправки была нарисована, но ни к чему не привязана."""
        source = self.read("main.py")
        self.assertIn("self.send_btn.bind(on_press", source)
        self.assertIn("self.send_btn.bind(on_release=lambda *_: self.send_typed())", source)
        self.assertIn("def send_typed(self)", source)

    def test_the_gear_opens_the_settings(self):
        """Шестерёнка сверху — единственная кнопка настроек, и она работает."""
        source = self.read("main.py")
        self.assertIn("self.top.gear.bind(on_release=self.open_settings)", source)
        self.assertIn("class SettingsOverlay(Sheet)", source)
        self.assertIn("SettingsOverlay(self.settings, on_change=self.apply_setting", source)
        # Экранный ярлык движка убирается из списка кнопок, чтобы не было двух настроек.
        self.assertIn("ENGINE_SETTINGS.search(item[\"label\"])", source)
        self.assertNotIn("def open_settings(self, *_):\n        \"\"\"Шестерёнка в верхней панели открывает настройки, если они есть",
                         source)

    def test_settings_hold_graphics_weather_and_profile(self):
        source = self.read("main.py")
        for piece in ("def apply_setting", "set_effects(value)", "show_hint(title,",
                      "on_profile=self.open_profile", "on_code=self.open_admin",
                      "class ProfileOverlay(Sheet)", "def apply_profile"):
            self.assertIn(piece, source, piece)
        # Фото игрока живёт в аватарке и зависит от пола; сам профиль — только текст.
        self.assertIn("self.avatar.show(profile.face() if profile.ready else None)", source)
        self.assertNotIn('self.game.pictures["profile"]', source)

    def test_the_weather_effects_can_be_switched_off(self):
        source = self.read("winter.py")
        self.assertIn("def set_effects(self, on)", source)
        self.assertIn("if not self.effects:", source)
        # Эффекты живые: порывы ветра, мерцание звёзд и вспышка молнии.
        for piece in ("self.gust", "self.star_colours", "self.flash_alpha"):
            self.assertIn(piece, source, piece)

    def test_the_profile_is_created_by_gender_and_age(self):
        import profile_store
        with tempfile.TemporaryDirectory() as folder:
            settings = profile_store.Settings(folder)
            self.assertFalse(settings.ready)                 # пол ещё не выбран
            self.assertEqual(settings.who(), "")
            self.assertTrue(settings.graphics and settings.weather)
            settings.choose(profile_store.FEMALE, 31)
            self.assertTrue(settings.ready)
            self.assertEqual(settings.gender, profile_store.FEMALE)
            self.assertEqual(settings.face(), "female_face.jpg")   # своё фото по полу
            self.assertIn("ЖЕНЩИНА", settings.who())
            self.assertIn("31", settings.who())
            settings.choose(profile_store.FEMALE, 99)        # возраст не уезжает за границы
            self.assertEqual(settings.age, profile_store.MAX_AGE)
            # Настройки переживают перезапуск игры.
            again = profile_store.Settings(folder)
            self.assertEqual(again.gender, profile_store.FEMALE)
            self.assertEqual(again.age, profile_store.MAX_AGE)
            self.assertFalse(again.toggle("graphics"))
            self.assertFalse(profile_store.Settings(folder).graphics)
            self.assertTrue(again.toggle("weather") is False)
            # Битый файл — это настройки по умолчанию, а не упавшая игра.
            Path(folder, "settings.json").write_text("{мусор", encoding="utf-8")
            self.assertTrue(profile_store.Settings(folder).ready is False)

    def test_the_secret_code_is_exactly_37473(self):
        import profile_store
        self.assertEqual(profile_store.SECRET_CODE, "37473")
        self.assertTrue(profile_store.code_ok("37473"))
        self.assertTrue(profile_store.code_ok(" 37473 "))
        self.assertFalse(profile_store.code_ok("3747"))
        self.assertFalse(profile_store.code_ok("374730"))
        self.assertFalse(profile_store.code_ok(""))
        source = self.read("main.py")
        # Код открывает панель администратора игры, а не что-то ещё.
        self.assertIn("def open_admin", source)
        self.assertIn('UPDATE member SET role=5 WHERE id=?', source)
        self.assertIn('self.play("админ")', source)

    def test_years_in_words(self):
        import profile_store
        self.assertEqual(profile_store.years(24), "года")
        self.assertEqual(profile_store.years(31), "год")
        self.assertEqual(profile_store.years(45), "лет")
        self.assertEqual(profile_store.years(11), "лет")
        self.assertEqual(profile_store.years(22), "года")

    def test_health_and_energy_are_measured_separately(self):
        """В одной строке движка стоят оба показателя: «100%» и «90/100»."""
        import pretty
        values, rest = pretty.chips("❤️ 100%   ⚡ 90/100")
        self.assertEqual(values, [("❤️ 100%", "health"), ("⚡ 90/100", "energy")])
        self.assertEqual(rest, "")
        # Доля для полоски берётся из того же числа, что и подпись.
        source = self.read("main.py")
        self.assertIn("value = found.group(0).replace", source)
        self.assertIn("self.bar.show(value or text)", source)

    def test_every_section_has_its_picture(self):
        """Картинки разделов: банк, работа, больница, улицы и остальные."""
        import pathlib
        folder = pathlib.Path(__file__).with_name("pictures")
        for name in ("bank", "work", "hospital", "shop", "farm", "steppe", "hall", "business",
                     "crew", "market", "ratings", "money", "apartment", "streets", "fuel",
                     "dealer", "garage", "service", "phone", "settings",
                     "male", "female", "male_face", "female_face"):
            path = folder / f"{name}.jpg"
            self.assertTrue(path.exists(), f"нет картинки {name}.jpg")
            self.assertEqual(path.read_bytes()[:2], b"\xff\xd8", name)
            self.assertLess(path.stat().st_size, 400_000, name)

    def test_the_sections_show_their_pictures(self):
        """Улицы, АЗС и остальные экраны сообщают приложению свою картинку."""
        with tempfile.TemporaryDirectory() as save_dir:
            game = OfflineGame(save_dir)
            game.send("меню")
            for command, name in (("улицы", "streets.jpg"), ("банк", "bank.jpg"),
                                  ("работа", "work.jpg"), ("больница", "hospital.jpg"),
                                  ("магазин", "shop.jpg"), ("ферма", "farm.jpg"),
                                  ("деньги", "money.jpg"), ("топ", "ratings.jpg"),
                                  ("телефон", "phone.jpg"), ("азс", "fuel.jpg"),
                                  ("бренды", "dealer.jpg"), ("сервис", "garage.jpg")):
                picture = game.send(command)["picture"]
                self.assertTrue(picture and picture.endswith(name), command)
            game.close()


class UpdateTest(unittest.TestCase):
    """Обновления: версия сравнивается числами, а окно не ломает игру."""

    def test_versions_compare_by_numbers(self):
        self.assertTrue(updater.is_newer("1.2", "1.1"))
        self.assertTrue(updater.is_newer("1.10", "1.9"))
        self.assertTrue(updater.is_newer("2", "1.99"))
        self.assertFalse(updater.is_newer("1.1", "1.1"))
        self.assertFalse(updater.is_newer("1.0", "1.1.9"))
        self.assertFalse(updater.is_newer("", "1.0"))

    def test_a_broken_manifest_means_no_update(self):
        self.assertIsNone(updater.manifest("не json вовсе"))
        self.assertIsNone(updater.manifest("{}"))
        self.assertIsNone(updater.manifest("[1, 2, 3]"))
        self.assertIsNone(updater.manifest('{"version": "скоро"}'))
        found = updater.manifest('{"version": "1.4", "notes": "что нового"}')
        self.assertEqual(found["version"], "1.4")
        self.assertEqual(found["notes"], "что нового")

    def test_the_version_file_matches_the_code(self):
        """version.json и updater.VERSION правятся вместе, иначе игроки не увидят обновление."""
        import json
        data = json.loads((Path(__file__).with_name("version.json")).read_text(encoding="utf-8"))
        self.assertEqual(data["version"], updater.VERSION)
        self.assertTrue(data["notes"].strip())
        self.assertIn("releases/latest/download", data["url"])

    def test_the_game_asks_the_server_and_shows_the_window(self):
        source = (Path(__file__).with_name("main.py")).read_text(encoding="utf-8")
        self.assertIn("updater.poll(updater.VERSION)", source)   # спрашиваем сервер и знаем, ответил ли он
        self.assertIn("Clock.schedule_once(self.check_updates", source)
        self.assertIn("class UpdateOverlay", source)              # окно обновления
        self.assertIn("updater.link(found)", source)              # кнопка «Скачать»
        # Проверка идёт в фоне: интерфейс не ждёт сеть.
        self.assertIn("threading.Thread(target=self.ask_for_update", source)

    def test_the_app_may_reach_the_network(self):
        spec = (Path(__file__).with_name("buildozer.spec")).read_text(encoding="utf-8")
        self.assertIn("android.permissions = INTERNET", spec)
