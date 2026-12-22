import os
import json
import re
import time
from pathlib import Path

# Pictures of the screens: the same pictures the VK bot sent as attachments in
# visual.py, plus photos of the cars named car<модель>.jpg. Empty or missing
# folder means the game is text only.
PICTURES = Path(__file__).with_name("pictures")
# Screens where the player's own car is worth showing.
CAR_SCREENS = {"гараж", "транспорт", "автосалон", "сервис", "сто", "@ask сто",
               "@motor home", "@motor service", "паспорт", "тюнинг", "@tune home"}

# The game has one local player. No VK account, token, server or network is needed.
os.environ["CITY_OWNER"] = "0"

import bot
import controls
import release450
import visual


def no_network(*_args, **_kwargs):
    raise RuntimeError("В офлайн-игре нет связи с VK")


# The engine asks VK only for player names and falls back to the local ones on this error.
bot.api = no_network


class OfflineGame:
    def __init__(self, save_dir, pictures=PICTURES):
        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)
        self.pictures = {}
        folder = Path(pictures)
        if folder.is_dir():
            for file in sorted(folder.iterdir()):
                if file.suffix.lower() in (".jpg", ".jpeg", ".png"):
                    self.pictures.setdefault(file.stem, file)
        bot.DB = self.save_dir / "city.db"
        self.uid = 1
        self.db = bot.connect()
        self.closed = False

    def start(self):
        return self.send("меню")

    def weather(self):
        """The sky of the game right now: the same forecast winter510 gives the players."""
        import city500
        import winter510
        now = int(time.time())
        _, (period, name) = city500.clock(now)
        sky, _ = winter510.weather(now)
        return {"period": period, "name": name, "sky": sky}

    def car_card(self):
        """The player's car: what to show when there is no photo of it."""
        try:
            row = self.db.execute("SELECT car FROM life WHERE id=?", (self.uid,)).fetchone()
            number = (row[0] if row else 100) - 100
            if not 1 <= number <= 150:
                return None
            import garage
            import plates08
            car = self.db.execute("SELECT plate FROM cars WHERE owner=? AND m=?", (self.uid, number)).fetchone()
            plate = self.db.execute("SELECT code FROM reg08 WHERE vin=?", (car[0],)).fetchone() if car else None
            return {"file": f"car{number}", "title": garage.label(number),
                    "note": plates08.fmt(plate[0]) + " · ваша машина" if plate else "ваша машина"}
        except Exception:
            return None

    def screen_picture(self, command):
        """The picture above the answer and, when the screen is about the car, the car itself."""
        import view442
        scene = "privategarage" if command == "гараж" else "garage" if command in ("сто", "@ask сто") else view442.scene.get(command)
        car = self.car_card() if command in CAR_SCREENS else None
        if car and car["file"] in self.pictures:
            return {"picture": str(self.pictures[car["file"]]), "car": None}
        if scene in self.pictures:
            return {"picture": str(self.pictures[scene]), "car": None}
        return {"picture": None, "car": car}

    def finish(self, command, text, keyboard):
        """Style an answer the way bot.handle and visual.send do before posting it to VK."""
        text = bot.clean375(self.db, self.uid, command, bot.clean373(command, text))
        text = visual.format_text(self.uid, command, text)
        text = visual.compact(command, visual.chat412(command, text))
        if command == "профиль" and "Подробнее" in keyboard:
            text = visual.card415(text)
        text = release450.pretty(self.db, self.uid, command, text)
        # VK turns "[id1|Name]" into a link; the counter of players online makes no sense here.
        text = re.sub(r"\[(?:id|club|public)\d+\|([^\]]*)\]", r"\1", text)
        return re.sub(r"\n🟢 За 5 минут: \d+", "", text)

    def send(self, text, payload=None):
        if self.closed:
            raise RuntimeError("Игра уже закрыта")
        raw = str(text or "").strip()
        command = raw.lower()
        now = int(time.time())
        with self.db:
            command, answer, keyboard = controls.dispatch(
                self.db,
                self.uid,
                command,
                payload,
                now,
                lambda cmd: bot.game(self.db, self.uid, cmd, now),
                raw=raw,
            )
            answer = self.finish(command, answer or "", keyboard or "")
        try:
            board = json.loads(keyboard) if keyboard else {"buttons": []}
        except (TypeError, ValueError):
            board = {"buttons": []}
        buttons = []
        for row in board.get("buttons", []):
            line = []
            for item in row:
                action = item.get("action", {})
                label = action.get("label", "")
                payload_value = action.get("payload")
                try:
                    parsed_payload = json.loads(payload_value) if isinstance(payload_value, str) else payload_value
                except (TypeError, ValueError):
                    parsed_payload = None
                if label:
                    line.append({"label": label, "payload": parsed_payload})
            if line:
                buttons.append(line)
        return {"text": answer, "buttons": buttons, "weather": self.weather(),
                **self.screen_picture(command)}

    def close(self):
        if not self.closed:
            self.db.commit()
            self.db.close()
            self.closed = True
