import os
import json
import re
import time
from pathlib import Path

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
    def __init__(self, save_dir):
        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)
        bot.DB = self.save_dir / "city.db"
        self.uid = 1
        self.db = bot.connect()
        self.closed = False

    def start(self):
        return self.send("меню")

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
        return {"text": answer, "buttons": buttons}

    def close(self):
        if not self.closed:
            self.db.commit()
            self.db.close()
            self.closed = True
