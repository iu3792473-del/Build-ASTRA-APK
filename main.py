"""
main.py
========
Minimal Kivy GUI wrapper around AstraSession, so this can be packaged as an
actual Android app (buildozer needs a GUI entry point, not a terminal REPL).
"""

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.button import Button

from llm_backend import MockBackend
from astra_chat import AstraSession


class AstraRoot(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", **kwargs)
        self.session = AstraSession(MockBackend())

        self.log = Label(text="ASTRA ready. Type /help for commands.\n", size_hint_y=None,
                          halign="left", valign="top")
        self.log.bind(width=lambda *_: self.log.setter("text_size")(self.log, (self.log.width, None)))
        self.log.bind(texture_size=lambda *_: setattr(self.log, "height", self.log.texture_size[1]))

        self.scroll = ScrollView()
        self.scroll.add_widget(self.log)
        self.add_widget(self.scroll)

        input_row = BoxLayout(size_hint_y=None, height=50)
        self.input = TextInput(multiline=False)
        self.input.bind(on_text_validate=self.on_submit)
        send_btn = Button(text="Send", size_hint_x=None, width=100)
        send_btn.bind(on_press=self.on_submit)
        input_row.add_widget(self.input)
        input_row.add_widget(send_btn)
        self.add_widget(input_row)

    def append(self, text: str):
        self.log.text += text + "\n"

    def on_submit(self, *_):
        msg = self.input.text.strip()
        self.input.text = ""
        if not msg:
            return
        self.append(f"You: {msg}")

        if msg == "/help":
            from astra_chat import HELP_TEXT
            self.append(HELP_TEXT)
        elif msg.startswith("/scope"):
            name = msg[len("/scope"):].strip()
            self.session.declare_scope(name or "unnamed")
            self.append(f"[ASTRA] Scope set: {name}")
        elif msg.startswith("/traffic"):
            path = msg[len("/traffic"):].strip()
            self.session.analyze_traffic(path)
            self.append("[ASTRA] Traffic analyzed — see hypotheses below.")
            for h in self.session.hypotheses:
                self.append(f"  [{h.category.value}] {h.hypothesis}")
        elif msg == "/report":
            from report_generator import generate_report
            if self.session.hypotheses:
                self.append(generate_report(self.session.scope_name or "unnamed", self.session.hypotheses))
            else:
                self.append("[ASTRA] No hypotheses yet.")
        else:
            reply = self.session.chat(msg)
            self.append(f"ASTRA: {reply}")


class AstraApp(App):
    def build(self):
        return AstraRoot()


if __name__ == "__main__":
    AstraApp().run()
