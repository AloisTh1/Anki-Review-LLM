"""Finds a model on this computer, and guides people who have none yet."""

from __future__ import annotations

import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

from aqt import mw
from aqt.qt import (
    QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLayout, QProgressBar, QPushButton, Qt, QTimer, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout, qconnect,
)
from aqt.utils import openLink, tooltip

from . import rephrase
from .news import show_news

EXAMPLE = "Why does the sky look blue during the day?"
DOWNLOADS = [
    ("Recommended: 5.2 GB, for a computer with 16 GB of memory", "qwen3:8b"),
    ("Smaller: 3.3 GB, for a computer with 8 GB of memory", "qwen3.5:4b"),
]
WELCOME = """When you review a card, AnkiReword asks the same question in other words. You learn the answer, not the look of the sentence.

Your card:  Why does the sky look blue during the day?
You see:  What makes the sky appear blue in the daytime?

An AI writes the new question. It's like ChatGPT, but it runs on your computer: it's free, and your cards stay with you.

This needs two things, and the next steps help you get them:
•  Ollama, a free app that runs AI on your computer.
•  An AI model, the file that does the writing: 3 to 5 GB, downloaded once.

Your cards are never changed. The AI can get a question wrong: right-click it to see your original."""
INSTALL = {
    "win32": "1. Click Download Ollama. Your browser opens: download the file for Windows (about 2 GB).\n"
             "2. Open that file, then click Install.",
    "darwin": "1. Click Download Ollama. Your browser opens: download the file for macOS.\n"
              "2. Open that file, drag Ollama into Applications, then open it there.",
}
INSTALL_LINUX = "1. Click Download Ollama. Your browser opens a page with a command.\n2. Copy that command into a terminal and run it."
TEXT_WIDTH = 460
window: Setup | None = None


def save(addon: str, **changes: Any) -> None:
    """Store only what differs from the defaults, so an update can improve the default prompt."""
    defaults = mw.addonManager.addonConfigDefaults(addon)
    cfg = {**mw.addonManager.getConfig(addon), **changes}
    mw.addonManager.writeConfig(addon, {k: v for k, v in cfg.items() if k not in defaults or v != defaults[k]})


def in_background(task: Callable, done: Callable) -> None:
    mw.taskman.run_in_background(task, done, uses_collection=False)


def on_start(addon: str) -> None:
    """Open the window by itself once, after the installation."""
    cfg = mw.addonManager.getConfig(addon)
    # Up to 1.3.0 the prompt had these examples, and models put "capital" in unrelated questions.
    prompt = cfg["prompt"].replace(" (e.g. capital, derivative)", "")
    if hashlib.sha1(prompt.encode()).hexdigest() == "e6beffa4a68f7be1cf71ae50ef6cbba8efe22039":  # the default up to 1.5.0
        prompt = mw.addonManager.addonConfigDefaults(addon)["prompt"]
    if prompt != cfg["prompt"]:
        save(addon, prompt=prompt)
    if cfg["enabled"] and not cfg["model"] and not cfg["setup_shown"]:
        save(addon, setup_shown=True)
        open_window(addon)


def open_window(addon: str) -> None:
    global window
    if window:
        window.close()
    window = Setup(addon)
    window.show()


def question_fields(notetype: dict) -> list[str]:
    """Fields shown on the question side of at least one card."""
    used = set()
    for template in notetype["tmpls"]:
        for tag in re.findall(r"{{([^{}]+)}}", template["qfmt"]):
            used.add(tag.split(":")[-1].strip())
    return [f["name"] for f in notetype["flds"] if f["name"] in used]


def fast_graphics() -> bool:
    """An NVIDIA card or an Apple chip. Without one, the processor does the work, and only small models are quick."""
    return bool(shutil.which("nvidia-smi")) or (sys.platform == "darwin" and platform.machine() == "arm64")


def ollama_command() -> list[str] | None:
    """What opens Ollama when it's installed but closed."""
    if sys.platform == "win32":
        app = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama app.exe"
        return [str(app)] if app.exists() else None
    if sys.platform == "darwin":
        return ["open", "-a", "Ollama"] if Path("/Applications/Ollama.app").exists() else None
    found = shutil.which("ollama")
    return [found, "serve"] if found else None


class Cards(QDialog):
    """Which note types and fields may be reworded. Everything is, until it's unchecked."""

    def __init__(self, addon: str, parent: QDialog) -> None:
        super().__init__(parent)
        self.addon = addon
        self.setWindowTitle("Choose Cards")
        self.resize(TEXT_WIDTH, 480)
        text = QLabel("Uncheck the note types or fields that should keep their wording.")
        text.setWordWrap(True)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setAccessibleName("Note types and fields")
        skip = mw.addonManager.getConfig(addon)["skip_fields"]
        for use in mw.col.models.all_use_counts():
            fields = question_fields(mw.col.models.get(use.id))
            if not (use.use_count and fields):
                continue
            top = QTreeWidgetItem(self.tree, [use.name])
            top.setFlags(top.flags() | Qt.ItemFlag.ItemIsAutoTristate | Qt.ItemFlag.ItemIsUserCheckable)
            for name in fields:
                off = name in skip.get(use.name, [])
                QTreeWidgetItem(top, [name]).setCheckState(0, Qt.CheckState.Unchecked if off else Qt.CheckState.Checked)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        qconnect(buttons.accepted, self.accept)
        qconnect(buttons.rejected, self.reject)
        layout = QVBoxLayout(self)
        for w in (text, self.tree, buttons):
            layout.addWidget(w)

    def accept(self) -> None:
        skip = dict(mw.addonManager.getConfig(self.addon)["skip_fields"])
        for i in range(self.tree.topLevelItemCount()):
            top = self.tree.topLevelItem(i)
            fields = [top.child(j) for j in range(top.childCount())]
            skip[top.text(0)] = [f.text(0) for f in fields if f.checkState(0) == Qt.CheckState.Unchecked]
        save(self.addon, skip_fields={name: fields for name, fields in skip.items() if fields})
        super().accept()


class Setup(QDialog):
    def __init__(self, addon: str) -> None:
        super().__init__(mw)
        self.addon = addon
        self.base = ""
        self.closed = False
        self.downloaded = ""
        self.waiting = False
        self.timer = QTimer(self)  # notices Ollama as soon as it runs, without a button to click
        self.timer.setInterval(3000)
        self.timer.setSingleShot(True)
        qconnect(self.timer.timeout, self.check)
        self.setWindowTitle("Reworded Questions")
        self.heading = QLabel()
        self.heading.setStyleSheet("font-size: 16px; font-weight: bold")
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
        self.cards = QPushButton("Choose Cards…")
        self.cards.setAutoDefault(False)
        qconnect(self.cards.clicked, lambda: Cards(addon, self).open())
        self.advanced = QPushButton("Advanced…")
        self.advanced.setAutoDefault(False)
        qconnect(self.advanced.clicked, self.open_advanced)
        self.whats_new = QPushButton("What's New")
        self.whats_new.setAutoDefault(False)
        changelog = Path(__file__).with_name("CHANGELOG.md")
        qconnect(self.whats_new.clicked, lambda: show_news(self, "AnkiReword", changelog.read_text(encoding="utf-8")))
        buttons = QHBoxLayout()
        buttons.addWidget(self.cards)
        buttons.addWidget(self.advanced)
        buttons.addWidget(self.whats_new)
        buttons.addStretch()
        buttons.addWidget(self.second)
        buttons.addWidget(self.main)
        layout = QVBoxLayout(self)
        layout.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)  # the window follows the length of each page
        for w in (self.heading, self.text, self.choice, self.bar):
            layout.addWidget(w)
        layout.addLayout(buttons)
        if mw.addonManager.getConfig(addon)["model"]:
            self.look()
        else:
            self.page("Your questions, in new words", WELCOME, ("Get Started", self.look), ("Not Now", self.reject))

    def done(self, result: int) -> None:  # every way of closing a QDialog ends here
        self.closed = True
        self.timer.stop()
        super().done(result)

    def say(self, text: str) -> None:
        self.text.setText(text)
        self.text.setMinimumHeight(0)  # or the last page's height counts as a minimum
        self.text.setFixedHeight(self.text.heightForWidth(TEXT_WIDTH))  # or Qt cuts wrapped lines
        self.adjustSize()

    def page(self, heading: str, text: str, main: tuple | None = None, second: tuple | None = None, choices: list | None = None) -> None:
        self.bar.hide()
        self.cards.hide()
        self.advanced.hide()
        self.whats_new.hide()
        self.heading.setText(heading)
        self.choice.setVisible(bool(choices))
        self.choice.setEnabled(True)
        if choices:
            self.choice.clear()
            for label, value in choices:
                self.choice.addItem(label, value)
        for button, spec in ((self.main, main), (self.second, second)):
            button.setVisible(bool(spec))
            button.setEnabled(True)
            if spec:
                button.setText(spec[0])
                button.action = spec[1]
        self.main.setFocus()
        self.say(text)

    def run(self, task: Callable, done: Callable) -> None:
        in_background(task, lambda future: None if self.closed else done(future))

    def look(self) -> None:
        self.page("One moment", "Looking for an AI model on this computer…")
        self.check()

    def check(self) -> None:
        cfg = mw.addonManager.getConfig(self.addon)
        self.run(lambda: rephrase.detect(cfg["base_url"], cfg["api_key"]), self.found)

    def open_advanced(self) -> None:
        from .advanced import Advanced

        dialog = Advanced(self.addon, self)
        qconnect(dialog.accepted, self.accept)
        dialog.open()

    def found(self, future: Any) -> None:
        self.base, models = future.result()
        if not self.base and self.waiting:  # still no Ollama: leave the page as it is
            self.timer.start()
            return
        self.waiting = not self.base
        if models:
            self.page(
                "Choose your AI model",
                "These are the AI models on your computer. The one you pick will reword your questions. If you're not sure, keep this one.",
                ("Use This Model", self.use),
                ("Try It", self.try_it),
                [(name, name) for name in models],
            )
            current = mw.addonManager.getConfig(self.addon)["model"]
            self.choice.setCurrentText(next((m for m in (self.downloaded, current) if m in models), rephrase.pick(models)))
            self.cards.show()
            if self.downloaded:  # show that it works, without asking
                self.downloaded = ""
                self.try_it()
        elif self.base:
            self.page(
                "Step 2 of 2: download the AI model",
                "This is the file that writes the new questions. It's big, but you only download it once, and then it works without internet. "
                "If you're not sure, keep this one.",
                ("Download", self.download),
                None,
                DOWNLOADS,
            )
        else:
            if ollama_command():
                self.page("Step 1 of 2: open Ollama", "Ollama is the app that runs AI on your computer. You already have it, but it's closed.", ("Open Ollama", self.open_ollama))
            else:
                self.page(
                    "Step 1 of 2: install Ollama",
                    "Ollama is the free app that runs AI on your computer.\n\n"
                    + INSTALL.get(sys.platform, INSTALL_LINUX) + "\n\nLeave this window open: it continues by itself when Ollama is ready.",
                    ("Download Ollama", lambda: openLink("https://ollama.com/download")),
                )
            self.timer.start()
        self.advanced.show()
        self.whats_new.show()

    def open_ollama(self) -> None:
        self.main.setEnabled(False)
        self.say("Opening Ollama. This window continues by itself…")
        try:
            subprocess.Popen(ollama_command(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError as e:
            self.main.setEnabled(True)
            self.say(f"Ollama didn't open: {e}\n\nOpen it yourself. This window continues by itself.")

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
        self.page("Downloading the AI model", f"{model} is on its way. You can keep using Anki, but leave this window open.", None, ("Cancel", self.reject))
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
                self.page("The download stopped", f"{e}\n\nIt will resume where it left off.", ("Try Again", self.look))
                return
            self.downloaded = model
            self.look()

        self.run(lambda: rephrase.pull(self.base, model, progress), done)
