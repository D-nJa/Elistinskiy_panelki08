import os
from kivy.app import App
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.utils import get_color_from_hex

from offline_engine import OfflineGame


class PanelkiApp(App):
    title = "Элистинские панельки"

    def build(self):
        Window.clearcolor = get_color_from_hex("#101820")
        self.game = OfflineGame(self.user_data_dir)
        root = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(9))
        header = Label(
            text="[b]ЭЛИСТИНСКИЕ ПАНЕЛЬКИ[/b]\n[size=12]ОФФЛАЙН • сохранение на устройстве[/size]",
            markup=True, size_hint_y=None, height=dp(58),
            color=get_color_from_hex("#F2F4F5"), halign="center", valign="middle"
        )
        root.add_widget(header)

        self.answer_scroll = ScrollView(size_hint=(1, 0.42), do_scroll_x=False,
                                        bar_width=dp(3), scroll_type=["bars", "content"])
        self.answer = Label(
            text="Загрузка города…", markup=False, size_hint_y=None,
            color=get_color_from_hex("#F2F4F5"), font_size="16sp",
            halign="left", valign="top", padding=(dp(12), dp(8))
        )
        self.answer.bind(width=lambda inst, val: setattr(inst, "text_size", (val-dp(24), None)))
        self.answer.bind(texture_size=lambda inst, val: setattr(inst, "height", val[1]+dp(18)))
        self.answer_scroll.add_widget(self.answer)
        root.add_widget(self.answer_scroll)

        self.buttons_scroll = ScrollView(size_hint=(1, 0.48), do_scroll_x=False,
                                         bar_width=dp(3), scroll_type=["bars", "content"])
        self.buttons_box = GridLayout(cols=1, spacing=dp(7), padding=(0, dp(4)), size_hint_y=None)
        self.buttons_box.bind(minimum_height=self.buttons_box.setter("height"))
        self.buttons_scroll.add_widget(self.buttons_box)
        root.add_widget(self.buttons_scroll)

        bottom = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(7))
        self.entry = TextInput(
            hint_text="Или введи команду…", multiline=False, font_size="16sp",
            padding=(dp(10), dp(12)), background_color=get_color_from_hex("#202D38"),
            foreground_color=get_color_from_hex("#FFFFFF"),
            hint_text_color=get_color_from_hex("#AAB5BE"), cursor_color=get_color_from_hex("#FFFFFF")
        )
        self.entry.bind(on_text_validate=lambda *_: self.send_typed())
        send_btn = Button(text="➤", size_hint_x=None, width=dp(58), font_size="22sp",
                          background_normal="", background_color=get_color_from_hex("#287A70"))
        send_btn.bind(on_release=lambda *_: self.send_typed())
        bottom.add_widget(self.entry)
        bottom.add_widget(send_btn)
        root.add_widget(bottom)

        self.render(self.game.start())
        return root

    def render(self, result):
        self.answer.text = result.get("text", "")
        self.buttons_box.clear_widgets()
        for row in result.get("buttons", []):
            row_box = GridLayout(cols=max(1, len(row)), spacing=dp(6), size_hint_y=None, height=dp(54))
            for item in row:
                btn = Button(
                    text=item["label"], font_size="14sp", bold=True,
                    background_normal="", background_down="",
                    background_color=get_color_from_hex("#263746"),
                    color=get_color_from_hex("#F5F7F8")
                )
                btn.bind(on_release=lambda instance, data=item: self.send_button(data))
                row_box.add_widget(btn)
            self.buttons_box.add_widget(row_box)
        self.answer_scroll.scroll_y = 1
        self.buttons_scroll.scroll_y = 1

    def send_button(self, item):
        self.entry.text = ""
        self.render(self.game.send(item["label"].lower(), item.get("payload")))

    def send_typed(self):
        text = self.entry.text.strip()
        if text:
            self.entry.text = ""
            self.render(self.game.send(text))

    def on_pause(self):
        if hasattr(self, "game"):
            self.game.db.commit()
        return True

    def on_stop(self):
        if hasattr(self, "game"):
            self.game.close()


if __name__ == "__main__":
    PanelkiApp().run()
