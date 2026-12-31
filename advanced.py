"""Every setting in one window, with a test on the user's own cards."""

from __future__ import annotations

import random
from typing import Any

from anki.collection import SearchNode
from anki.utils import html_to_text_line
from aqt import mw
from aqt.qt import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QPlainTextEdit, QPushButton, QSpinBox, QTableWidget, QTableWidgetItem, QVBoxLayout, qconnect,
)
from aqt.utils import tooltip

from . import rephrase, setup

SAMPLE = 5
THINKING = [("Off (faster)", "none"), ("Decided by the server", ""), ("Low", "low"), ("Medium", "medium"), ("High", "high")]


def spin(low: int, high: int, value: int, suffix: str) -> QSpinBox:
    box = QSpinBox()
    box.setRange(low, high)
    box.setValue(value)
    box.setSuffix(suffix)
    return box


class Advanced(QDialog):
    def __init__(self, addon: str, parent: QDialog) -> None:
        super().__init__(parent)
        self.addon = addon
        self.closed = False
        self.sample: list = []
        self.sample_key: Any = None
        self.setWindowTitle("Advanced Settings")
        self.resize(820, 760)
        cfg = mw.addonManager.getConfig(addon)

        self.enabled = QCheckBox("Reword my questions")
        self.enabled.setChecked(cfg["enabled"])
        self.base_url = QLineEdit(cfg["base_url"])
        self.base_url.setPlaceholderText(rephrase.OLLAMA)
        self.api_key = QLineEdit(cfg["api_key"])
        self.api_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key.setPlaceholderText("Only if your server asks for one. Anki stores it unencrypted.")
        self.model = QComboBox()
        self.model.setEditable(True)
        self.model.setEditText(cfg["model"])
        self.temperature = QDoubleSpinBox()
        self.temperature.setRange(0, 2)
        self.temperature.setSingleStep(0.1)
        self.temperature.setValue(cfg["temperature"])
        self.temperature.setToolTip("Higher values vary the wording more, and make more mistakes.")
        self.thinking = QComboBox()
        for label, value in THINKING:
            self.thinking.addItem(label, value)
        self.thinking.setCurrentIndex(max(0, self.thinking.findData(cfg["reasoning_effort"])))
        self.wait = spin(1, 600, cfg["wait_s"], " s")
        self.timeout = spin(1, 3600, cfg["timeout_s"], " s")
        self.min_words = spin(1, 50, cfg["min_words"], " words")
        self.statements = QCheckBox("Also reword cards that aren't written as a question")
        self.statements.setToolTip("The model can't tell what these cards ask for, and may give the answer away.")
        self.statements.setChecked(cfg["statements"])
        self.hover_original = QCheckBox("Show the original question when I point at \"See the original\"")
        self.hover_original.setChecked(cfg["hover_original"])
        self.show_stats = QCheckBox("Show the card's stats under the question")
        self.show_stats.setChecked(cfg["show_stats"])
        form = QFormLayout()
        form.addRow(self.enabled)
        for label, widget in (
            ("Server address", self.base_url), ("API key", self.api_key), ("Model", self.model),
            ("Temperature", self.temperature), ("Thinking", self.thinking),
            ("Show the original after", self.wait), ("Drop a request after", self.timeout),
            ("Skip questions under", self.min_words),
        ):
            form.addRow(label, widget)
        for box in (self.statements, self.hover_original, self.show_stats):
            form.addRow(box)

        self.prompt = QPlainTextEdit(cfg["prompt"])
        self.prompt.setMinimumHeight(110)
        label = QLabel("&Prompt (the add-on adds its own rules for blanks and formatting)")
        label.setBuddy(self.prompt)
        reset = QPushButton("Reset Prompt")
        qconnect(reset.clicked, lambda: self.prompt.setPlainText(mw.addonManager.addonConfigDefaults(addon)["prompt"]))
        prompt_row = QHBoxLayout()
        prompt_row.addWidget(label)
        prompt_row.addStretch()
        prompt_row.addWidget(reset)

        self.deck = QComboBox()
        self.deck.setAccessibleName("Deck to test")
        for deck in mw.col.decks.all_names_and_ids(skip_empty_default=True):
            self.deck.addItem(deck.name, deck.id)
        self.deck.setCurrentIndex(max(0, self.deck.findData(mw.col.decks.get_current_id())))
        self.test = QPushButton(f"Test on {SAMPLE} Cards")
        self.others = QPushButton("Pick Other Cards")
        qconnect(self.test.clicked, lambda: self.run_test(False))
        qconnect(self.others.clicked, lambda: self.run_test(True))
        test_row = QHBoxLayout()
        test_row.addWidget(self.deck, 1)
        test_row.addWidget(self.test)
        test_row.addWidget(self.others)
        self.status = QLabel("The test uses the settings above, even before you save them.")
        self.status.setWordWrap(True)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Your question", "Reworded", "Answer"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setMinimumHeight(180)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        qconnect(buttons.accepted, self.accept)
        qconnect(buttons.rejected, self.reject)
        for button in (reset, self.test, self.others):
            button.setAutoDefault(False)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addLayout(prompt_row)
        layout.addWidget(self.prompt)
        layout.addLayout(test_row)
        layout.addWidget(self.status)
        layout.addWidget(self.table, 1)
        layout.addWidget(buttons)
        qconnect(self.base_url.editingFinished, self.list_models)
        qconnect(self.api_key.editingFinished, self.list_models)
        self.list_models()

    def done(self, result: int) -> None:
        self.closed = True
        super().done(result)

    def run(self, task: Any, done: Any) -> None:
        setup.in_background(task, lambda future: None if self.closed else done(future))

    def settings(self) -> dict:
        return {
            "enabled": self.enabled.isChecked(),
            "base_url": self.base_url.text().strip().rstrip("/") or rephrase.OLLAMA,
            "api_key": self.api_key.text().strip(),
            "model": self.model.currentText().strip(),
            "temperature": round(self.temperature.value(), 2),
            "reasoning_effort": self.thinking.currentData(),
            "wait_s": self.wait.value(),
            "timeout_s": self.timeout.value(),
            "min_words": self.min_words.value(),
            "statements": self.statements.isChecked(),
            "hover_original": self.hover_original.isChecked(),
            "show_stats": self.show_stats.isChecked(),
            "prompt": self.prompt.toPlainText().strip() or mw.addonManager.addonConfigDefaults(self.addon)["prompt"],
        }

    def list_models(self) -> None:
        cfg = self.settings()

        def done(future: Any) -> None:
            typed = self.model.currentText()
            self.model.clear()
            if not future.exception():  # an unknown server: the name can still be typed
                self.model.addItems(list(future.result()))
            self.model.setEditText(typed)

        self.run(lambda: rephrase.list_models(cfg["base_url"], cfg["api_key"]), done)

    def pick_cards(self, cfg: dict, fresh: bool) -> None:
        """Keep the same cards from one test to the next, so two prompts can be compared."""
        from . import questions

        key = (self.deck.currentData(), cfg["min_words"], cfg["statements"])
        if key == self.sample_key and not fresh:
            return
        self.sample_key, self.sample = key, []
        search = mw.col.build_search_string(SearchNode(deck=self.deck.currentText()), "-is:suspended")
        ids = list(mw.col.find_cards(search))
        for card_id in random.sample(ids, min(len(ids), 300)):
            card = mw.col.get_card(card_id)
            parts = questions(card, cfg)
            if parts:
                answer = card.answer().split("<hr id=answer>")[-1]
                self.sample.append((parts, html_to_text_line(answer)))
            if len(self.sample) == SAMPLE:
                return

    def run_test(self, fresh: bool) -> None:
        cfg = {**mw.addonManager.getConfig(self.addon), **self.settings()}
        if not cfg["model"]:
            self.status.setText("Pick a model first.")
            return
        self.pick_cards(cfg, fresh)
        self.table.setRowCount(0)
        if not self.sample:
            self.status.setText("None of the cards tried in this deck can be reworded with these settings. Pick another deck.")
            return
        for parts, answer in self.sample:
            row = self.table.rowCount()
            self.table.insertRow(row)
            for column, text in enumerate((self.plain(parts), "…", answer[:300])):
                self.table.setItem(row, column, QTableWidgetItem(text))
        self.busy(True)
        self.status.setText("Rewording. The first card can take a minute…")
        self.next_card(cfg, 0)

    def next_card(self, cfg: dict, row: int) -> None:
        if row == len(self.sample):
            self.busy(False)
            self.status.setText("Done. Change the prompt and test again: the cards stay the same.")
            return
        parts = self.sample[row][0]

        def done(future: Any) -> None:
            if future.exception():
                self.busy(False)
                self.status.setText(rephrase.explain(future.exception(), cfg["model"]))
                return
            replies = future.result()
            text = self.plain([new or old for new, old in zip(replies, parts)]) if any(replies) else "Unusable reply: your question stays as it is."
            self.table.item(row, 1).setText(text)
            self.next_card(cfg, row + 1)

        self.run(lambda: [rephrase.ask_llm(cfg, part) for part in parts], done)

    def busy(self, busy: bool) -> None:
        self.test.setEnabled(not busy)
        self.others.setEnabled(not busy)

    @staticmethod
    def plain(parts: list[str]) -> str:
        return " / ".join(html_to_text_line(part) for part in parts)

    def accept(self) -> None:
        setup.save(self.addon, **self.settings())
        tooltip("Saved. Your next reviews will use these settings.")
        super().accept()
