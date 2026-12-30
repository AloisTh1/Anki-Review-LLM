"""Finds a model on this computer, and guides people who have none yet."""

from __future__ import annotations

from typing import Any, Callable

from aqt import mw
from aqt.qt import QComboBox, QDialog, QHBoxLayout, QLabel, QProgressBar, QPushButton, Qt, QVBoxLayout, qconnect
from aqt.utils import openLink, tooltip

from . import rephrase

EXAMPLE = "Why does the sky look blue during the day?"
DOWNLOADS = [
    ("Recommended: 5.2 GB, for a computer with 16 GB of memory", "qwen3:8b"),
    ("Smaller: 3.3 GB, for a computer with 8 GB of memory", "qwen3.5:4b"),
]
TEXT_WIDTH = 460
window: Setup | None = None


def save(addon: str, **changes: Any) -> None:
    mw.addonManager.writeConfig(addon, {**mw.addonManager.getConfig(addon), **changes})


def in_background(task: Callable, done: Callable) -> None:
    mw.taskman.run_in_background(task, done, uses_collection=False)


def on_start(addon: str) -> None:
    """Open the window by itself once, after the installation."""
    cfg = mw.addonManager.getConfig(addon)
    if cfg["enabled"] and not cfg["model"] and not cfg["setup_shown"]:
        save(addon, setup_shown=True)
        open_window(addon)


def open_window(addon: str) -> None:
    global window
    if window:
        window.close()
    window = Setup(addon)
    window.show()


class Setup(QDialog):
    def __init__(self, addon: str) -> None:
        super().__init__(mw)
        self.addon = addon
        self.base = ""
        self.closed = False
        self.setWindowTitle("Reworded Questions")
        self.text = QLabel()
        self.text.setWordWrap(True)
        self.text.setFixedWidth(TEXT_WIDTH)
        self.text.setTextFormat(Qt.TextFormat.PlainText)
        self.choice = QComboBox()
        self.choice.setAccessibleName("Model")
        self.bar = QProgressBar()
        self.second, self.main = QPushButton(), QPushButton()
        self.main.setDefault(True)
        for b in (self.second, self.main):
            qconnect(b.clicked, lambda _=False, b=b: b.action())
        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(self.second)
        buttons.addWidget(self.main)
        layout = QVBoxLayout(self)
        for w in (self.text, self.choice, self.bar):
            layout.addWidget(w)
        layout.addLayout(buttons)
        self.look()

    def done(self, result: int) -> None:  # every way of closing a QDialog ends here
        self.closed = True
        super().done(result)

    def say(self, text: str) -> None:
        self.text.setText(text)
        self.text.setFixedHeight(self.text.heightForWidth(TEXT_WIDTH))  # or Qt cuts wrapped lines
        self.adjustSize()

    def page(self, text: str, main: tuple | None = None, second: tuple | None = None, choices: list | None = None) -> None:
        self.bar.hide()
        self.choice.setVisible(bool(choices))
        self.choice.setEnabled(True)
        if choices:
            self.choice.clear()
            for label, value in choices:
                self.choice.addItem(label, value)
        for button, spec in ((self.main, main), (self.second, second)):
            button.setVisible(bool(spec))
            if spec:
                button.setText(spec[0])
                button.action = spec[1]
        self.say(text)

    def run(self, task: Callable, done: Callable) -> None:
        in_background(task, lambda future: None if self.closed else done(future))

    def look(self) -> None:
        self.page("Looking for a model on this computer…")
        configured = mw.addonManager.getConfig(self.addon)["base_url"]
        self.run(lambda: rephrase.detect(configured), self.found)

    def found(self, future: Any) -> None:
        self.base, models = future.result()
        if models:
            self.page(
                "Pick the model that will reword your questions. If you're not sure, keep this one.",
                ("Use This Model", self.use),
                ("Try It", self.try_it),
                [(name, name) for name in models],
            )
            current = mw.addonManager.getConfig(self.addon)["model"]
            self.choice.setCurrentText(current if current in models else rephrase.pick(models))
        elif self.base:
            self.page(
                "Ollama is running. The last step is to download a model. You only do this once.",
                ("Download", self.download),
                None,
                DOWNLOADS,
            )
        else:
            self.page(
                "To reword your questions, this add-on needs Ollama. It's free, and it runs on your computer, "
                "so your cards stay private.\n\n1. Download Ollama and install it.\n2. Open it.\n3. Come back here and click Check Again.",
                ("Download Ollama", lambda: openLink("https://ollama.com/download")),
                ("Check Again", self.look),
            )

    def try_it(self) -> None:
        cfg = {**mw.addonManager.getConfig(self.addon), "base_url": self.base, "model": self.choice.currentData()}
        self.say("Rewording an example. The first time can take a minute…")
        self.second.setEnabled(False)

        def done(future: Any) -> None:
            self.second.setEnabled(True)
            try:
                reply = future.result() or "This model's reply was unusable. Try again, or pick another model."
            except Exception as e:
                reply = rephrase.explain(e, cfg["model"])
            self.say(f"Original: {EXAMPLE}\n\nReworded: {reply}")

        self.run(lambda: rephrase.ask_llm(cfg, EXAMPLE), done)

    def use(self) -> None:
        save(self.addon, base_url=self.base, model=self.choice.currentData(), enabled=True)
        tooltip("Saved. Your next reviews will use new wordings.")
        self.accept()

    def download(self) -> None:
        model = self.choice.currentData()
        self.page(f"Downloading {model}. You can keep using Anki, but leave this window open.", None, ("Cancel", self.reject))
        self.bar.setRange(0, 0)
        self.bar.show()
        self.adjustSize()

        def progress(percent: int) -> bool:
            if not self.closed:
                mw.taskman.run_on_main(lambda: None if self.closed else (self.bar.setRange(0, 100), self.bar.setValue(percent)))
            return not self.closed

        def done(future: Any) -> None:
            try:
                future.result()
            except Exception as e:
                self.page(f"The download stopped: {e}\n\nIt will resume where it left off.", ("Try Again", self.look))
                return
            self.look()

        self.run(lambda: rephrase.pull(self.base, model, progress), done)
