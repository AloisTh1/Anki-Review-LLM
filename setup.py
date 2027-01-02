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
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFrame, QHBoxLayout, QLabel, QLayout, QPixmap,
    QProgressBar, QPushButton, Qt, QTimer, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget, qconnect,
)
from aqt.utils import openLink, tooltip

from . import rephrase
from .news import show_news
from .style import stylesheet

EXAMPLE = "Why does the sky look blue during the day?"
EXAMPLE_REWORDED = "What makes the sky appear blue in the daytime?"
# The tested models: size in GB, right questions out of 100 in 26 languages, seconds per question on an RTX 3080
# and on a Ryzen 5 8600G without a graphics card. See tests/benchmark/README.md.
MODELS = [
    ("gemma3:12b", 8.2, 86, 1.1, None),
    ("qwen3:8b", 5.2, 81, 0.2, None),
    ("gemma4:e4b", 6.6, 81, 0.2, None),
    ("qwen3.5:9b", 6.6, 79, 0.3, None),
    ("gemma3:4b", 3.4, 74, None, 3.0),
    ("qwen3.5:4b", 3.3, 68, 0.3, 3.6),
    ("qwen3.5:2b", 2.7, 44, None, 4.0),
]
FASTER = "https://aloisthibert.dev/en/anki/ankireword#make-it-faster"
WELCOME = """Each time you review a card, AnkiReword rewords its question. This way, you can't answer just by recognizing the sentence.

The rewording is done by an AI model, like the one behind ChatGPT, but it runs on your computer. It's free, and your cards aren't sent anywhere.

You need to install:
•  Ollama, a free app that runs AI models.
•  An AI model, a file of 3 to 8 GB that you download once.

Your cards aren't modified. The model sometimes changes the meaning of a question: to see your original, right-click the question."""
INSTALL = {
    "win32": "1. Click Download Ollama. Your browser opens: download the file for Windows (about 2 GB).\n"
             "2. Open that file, then click Install.",
    "darwin": "1. Click Download Ollama. Your browser opens: download the file for macOS.\n"
              "2. Open that file, drag Ollama into Applications, then open it there. Ollama may ask for your Mac's password.",
}
INSTALL_LINUX = "1. Click Download Ollama. Your browser opens a page with a command.\n2. Copy that command into a terminal and run it."
TEXT_WIDTH = 560
window: Setup | None = None


def save(addon: str, **changes: Any) -> None:
    """Store only what differs from the defaults, so an update can improve the default prompt."""
    defaults = mw.addonManager.addonConfigDefaults(addon)
    cfg = {**mw.addonManager.getConfig(addon), **changes}
    mw.addonManager.writeConfig(addon, {k: v for k, v in cfg.items() if k not in defaults or v != defaults[k]})


def in_background(task: Callable, done: Callable) -> None:
    mw.taskman.run_in_background(task, done, uses_collection=False)


def on_start(addon: str) -> None:
    """Open the window by itself until a model is chosen, or until the user says not to."""
    cfg = mw.addonManager.getConfig(addon)
    # Up to 1.3.0 the prompt had these examples, and models put "capital" in unrelated questions.
    prompt = cfg["prompt"].replace(" (e.g. capital, derivative)", "")
    if hashlib.sha1(prompt.encode()).hexdigest() == "e6beffa4a68f7be1cf71ae50ef6cbba8efe22039":  # the default up to 1.5.0
        prompt = mw.addonManager.addonConfigDefaults(addon)["prompt"]
    if prompt != cfg["prompt"]:
        save(addon, prompt=prompt)
    if cfg["enabled"] and not cfg["model"] and not cfg["setup_shown"]:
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


def graphics() -> tuple[str, float] | None:
    """The graphics card that Ollama will use and its memory in GB, or None if the processor does the work."""
    if sys.platform == "darwin":
        return ("Apple chip", 8.0) if platform.machine() == "arm64" else None
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout
        name, memory = out.splitlines()[0].rsplit(",", 1)
        card = name.strip(), float(memory) / 1024
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        card = max(other_cards(), key=lambda card: card[1], default=("", 0.0))
    return card if card[1] > 3.5 else None  # too small for any of the models


def other_cards() -> list[tuple[str, float]]:
    """AMD and Intel cards, from what their drivers tell the system."""
    found = []
    if sys.platform == "win32":
        import winreg

        adapters = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
        for i in range(20):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"{adapters}\{i:04}") as key:
                    name = winreg.QueryValueEx(key, "DriverDesc")[0]
                    found.append((name, int(winreg.QueryValueEx(key, "HardwareInformation.qwMemorySize")[0]) / 1024**3))
            except (OSError, TypeError, ValueError):  # no such adapter, or one without memory of its own
                continue
    else:
        for file in Path("/sys/class/drm").glob("card*/device/mem_info_vram_total"):  # only AMD's driver has it
            try:
                found.append(("AMD", int(file.read_text()) / 1024**3))
            except (OSError, ValueError):
                continue
    return found


def ollama_command() -> list[str] | None:
    """What opens Ollama when it's installed but closed."""
    if sys.platform == "win32":
        app = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama app.exe"
        return [str(app)] if app.exists() else None
    if sys.platform == "darwin":
        # By path: macOS takes a while to know a new app by its name.
        return ["open", "/Applications/Ollama.app"] if Path("/Applications/Ollama.app").exists() else None
    found = shutil.which("ollama")
    return [found, "serve"] if found else None


def start_ollama() -> None:
    command, env = ollama_command(), dict(os.environ)
    if sys.platform == "win32":
        # The app looks for its server in PATH, where it's missing if Anki was open before the install.
        env["PATH"] = str(Path(command[0]).parent) + os.pathsep + env.get("PATH", "")
    subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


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


class Example(QWidget):
    """A question and its new wording, side by side."""

    def __init__(self) -> None:
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 4, 0, 4)
        row.setSpacing(12)
        self.before, self.after = QLabel(), QLabel()
        for name, title, text in (("card", "Your card", self.before), ("new", "What you see", self.after)):
            frame = QFrame()
            frame.setObjectName(name)
            label = QLabel(title)
            label.setObjectName("muted")
            text.setTextFormat(Qt.TextFormat.PlainText)
            text.setWordWrap(True)
            text.setFixedWidth((TEXT_WIDTH - 12) // 2 - 28)
            inside = QVBoxLayout(frame)
            inside.setContentsMargins(13, 10, 13, 12)
            inside.addWidget(label)
            inside.addWidget(text, 1, Qt.AlignmentFlag.AlignTop)
            row.addWidget(frame)

    def set(self, before: str, after: str) -> None:
        for label, text in ((self.before, before), (self.after, after)):
            label.setText(text)
            label.setMinimumHeight(0)
            label.setMinimumHeight(label.heightForWidth(label.width()))
        self.show()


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
        self.setWindowTitle("AnkiReword")
        self.setStyleSheet(stylesheet())
        logo = QLabel()
        picture = QPixmap(str(Path(__file__).with_name("logo.png")))
        picture.setDevicePixelRatio(2)
        logo.setPixmap(picture)
        self.heading = QLabel()
        self.heading.setObjectName("heading")
        self.example = Example()
        self.text = QLabel()
        self.text.setWordWrap(True)
        self.text.setFixedWidth(TEXT_WIDTH)
        self.text.setTextFormat(Qt.TextFormat.PlainText)
        self.skip = QCheckBox("Don't show this again")
        qconnect(self.skip.toggled, lambda on: save(addon, setup_shown=on))
        self.table = QTreeWidget()
        self.table.setAccessibleName("AI models to download")
        self.table.setRootIsDecorated(False)
        self.table.setHeaderLabels(["AI model", "Download", "Right questions", "Time per question"])
        self.choice = QComboBox()
        self.choice.setAccessibleName("Model")
        self.bar = QProgressBar()
        self.second, self.main = QPushButton(), QPushButton()
        self.main.setDefault(True)
        self.main.setObjectName("main")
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
        self.slow = QPushButton("Too slow? It may be running on your processor instead of your graphics card.")
        self.slow.setObjectName("link")
        self.slow.setAutoDefault(False)
        self.slow.setToolTip("Open the guide: how to check, and how to make it faster")
        qconnect(self.slow.clicked, lambda: openLink(FASTER))
        header = QHBoxLayout()
        header.addWidget(logo)
        header.addStretch()
        header.addWidget(self.whats_new, 0, Qt.AlignmentFlag.AlignTop)
        buttons = QHBoxLayout()
        buttons.addWidget(self.cards)
        buttons.addWidget(self.advanced)
        buttons.addStretch()
        buttons.addWidget(self.second)
        buttons.addWidget(self.main)
        layout = QVBoxLayout(self)
        layout.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)  # the window follows the length of each page
        layout.setContentsMargins(20, 16, 20, 18)
        layout.setSpacing(12)
        layout.addLayout(header)
        for w in (self.heading, self.example, self.text, self.skip, self.table, self.choice, self.bar):
            layout.addWidget(w)
        layout.addWidget(self.slow, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addLayout(buttons)
        cfg = mw.addonManager.getConfig(addon)
        if cfg["model"] or cfg["setup_shown"]:
            self.look()
        else:
            self.page("What AnkiReword does", WELCOME, ("Get Started", self.look), ("Not Now", self.reject))
            self.example.set(EXAMPLE, EXAMPLE_REWORDED)
            self.skip.show()
            self.adjustSize()

    def done(self, result: int) -> None:  # every way of closing a QDialog ends here
        self.closed = True
        self.timer.stop()
        super().done(result)

    def resizeEvent(self, event: Any) -> None:
        super().resizeEvent(event)
        if event.size().height() < self.minimumHeight():  # Wayland can apply the last page's height late
            QTimer.singleShot(0, self.adjustSize)

    def say(self, text: str) -> None:
        self.text.setText(text)
        self.text.setMinimumHeight(0)  # or the last page's height counts as a minimum
        self.text.setFixedHeight(self.text.heightForWidth(TEXT_WIDTH))  # or Qt cuts wrapped lines
        self.adjustSize()

    def page(self, heading: str, text: str, main: tuple | None = None, second: tuple | None = None, choices: list | None = None) -> None:
        self.bar.hide()
        self.skip.hide()
        self.table.hide()
        self.cards.hide()
        self.advanced.hide()
        self.slow.hide()
        self.example.hide()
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
        self.waiting = False
        if self.isVisible():
            self.main.setEnabled(False)  # the page stays until the next one is ready
            self.main.setText("Checking…")
        else:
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
                "These AI models are installed on your computer. Pick the one that will reword your questions. If you're not sure, keep the one selected.",
                ("Use This Model", self.use),
                ("Try It", self.try_it),
                [(name, name) for name in models],
            )
            current = mw.addonManager.getConfig(self.addon)["model"]
            self.choice.setCurrentText(next((m for m in (self.downloaded, current) if m in models), rephrase.pick(models)))
            self.cards.show()
            self.advanced.show()
            self.slow.show()
            if self.downloaded:  # show that it works, without asking
                self.downloaded = ""
                self.try_it()
        elif self.base:
            self.run(graphics, self.offer)
            return
        else:
            if ollama_command():
                self.page("Step 1 of 2: open Ollama", "Ollama, the app that runs AI models, is installed but closed.", ("Open Ollama", self.open_ollama))
            else:
                self.page(
                    "Step 1 of 2: install Ollama",
                    "Ollama is a free app that runs AI models on your computer.\n\n"
                    + INSTALL.get(sys.platform, INSTALL_LINUX) + "\n\nLeave this window open. The next step appears when Ollama is ready, which can take two minutes. If Ollama opens its own window, you can close it.",
                    ("Download Ollama", lambda: openLink("https://ollama.com/download")),
                )
            self.timer.start()

    def offer(self, future: Any) -> None:
        """The tested models, with their times on this kind of computer."""
        card = future.result()
        if card:
            runs = f"It should run on your graphics card ({card[0]}), which is fast."
        else:
            runs = "No suitable graphics card was found, so it will probably run on your processor, which is slower."
        self.page(
            "Step 2 of 2: download the AI model",
            "The model rewords your questions. You download it once, and it then works without internet.\n\n"
            + runs + " You don't need to set anything.\n\n"
            "These results come from our tests. Times depend on your computer.",
            ("Download", self.download),
        )
        best = "qwen3:8b" if card and card[1] > 7.5 else "gemma3:4b"
        self.table.clear()
        for name, size, right, fast, slow in MODELS:
            seconds = fast if card else slow
            row = QTreeWidgetItem(self.table, [
                name + (" (recommended)" if name == best else ""), f"{size} GB", "", f"{seconds} s" if seconds else "not tested",
            ])
            row.setData(0, Qt.ItemDataRole.UserRole, name)
            row.setData(2, Qt.ItemDataRole.AccessibleTextRole, f"{right} out of 100")
            score = QProgressBar()
            score.setValue(right)
            score.setFormat("%v of 100")
            self.table.setItemWidget(row, 2, score)
            if name == best:
                self.table.setCurrentItem(row)
        for column in range(4):
            self.table.resizeColumnToContents(column)
        self.table.show()
        height = self.table.header().sizeHint().height() + sum(self.table.visualItemRect(self.table.topLevelItem(i)).height() for i in range(len(MODELS)))
        self.table.setFixedHeight(height + 2 * self.table.frameWidth())
        self.slow.show()
        self.adjustSize()

    def open_ollama(self) -> None:
        self.main.setEnabled(False)
        self.say("Opening Ollama…")
        try:
            start_ollama()
        except OSError as e:
            self.main.setEnabled(True)
            self.say(f"Ollama didn't open: {e}\n\nOpen it yourself. The next step appears when Ollama is ready.")

    def try_it(self) -> None:
        cfg = {**mw.addonManager.getConfig(self.addon), "base_url": self.base, "model": self.choice.currentData()}
        self.example.hide()
        self.say("Rewording an example. The first time can take a minute…")
        self.second.setEnabled(False)

        def done(future: Any) -> None:
            self.second.setEnabled(True)
            try:
                reply = future.result()
                problem = "" if reply else "This model's reply was unusable. Try again, or pick another model."
            except Exception as e:
                problem = rephrase.explain(e, cfg["model"])
            if not problem:
                self.example.set(EXAMPLE, reply)
            self.say(problem or "The model works. Click Use This Model to keep it.")

        self.run(lambda: rephrase.ask_llm(cfg, EXAMPLE), done)

    def use(self) -> None:
        save(self.addon, base_url=self.base, model=self.choice.currentData(), enabled=True)
        tooltip("Saved. Your questions will be reworded in your next reviews.")
        self.accept()

    def download(self) -> None:
        model = self.table.currentItem().data(0, Qt.ItemDataRole.UserRole)
        self.page("Downloading the AI model", f"Downloading {model}. You can keep using Anki, but leave this window open.", None, ("Cancel", self.reject))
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
