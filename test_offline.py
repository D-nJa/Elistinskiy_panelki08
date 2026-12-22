"""Smoke test for the source game running with no VK token or network."""
import random
import tempfile
import unittest
from pathlib import Path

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
                self.assertIn(chosen, click(game, screen, "Мой путь")["text"])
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
