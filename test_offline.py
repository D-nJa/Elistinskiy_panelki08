"""Smoke test for the source game running with no VK token or network."""
import tempfile
import unittest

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


if __name__ == "__main__":
    unittest.main()
