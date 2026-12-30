"""Show an LLM-reworded question at review time; the answer side keeps the original."""

from __future__ import annotations

import os
from typing import Any

from aqt import gui_hooks, mw
from aqt.qt import QAction, qconnect
from aqt.utils import tooltip

from . import rephrase, setup

ADDON = mw.addonManager.addonFromModule(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), "user_files", "cache.db")
AHEAD = 4  # the current card, and the next ones to prepare
pending: set[int] = set()
_db: rephrase.Cache | None = None
warned = False


def config() -> dict:
    return mw.addonManager.getConfig(ADDON)


def cache() -> rephrase.Cache:
    global _db
    if _db is None:
        _db = rephrase.Cache(DB_PATH)
    return _db


def prepare(card_id: int, body: str) -> None:
    """Fetch a wording in the background, so a review never waits on the model."""
    cfg = config()
    if card_id in pending or not (cfg["enabled"] and cfg["model"]) or not rephrase.has_words(body):
        return
    pending.add(card_id)
    src = rephrase.digest(body)

    def done(future: Any) -> None:
        global warned
        pending.discard(card_id)
        try:
            text = future.result()
        except Exception as e:  # keep reviewing with the original
            if not warned:
                warned = True
                tooltip(rephrase.explain(e, cfg["model"]), period=8000)
            return
        if text:
            cache().put(card_id, src, text)

    mw.taskman.run_in_background(lambda: rephrase.ask_llm(cfg, body), done, uses_collection=False)


def prepare_ahead() -> None:
    for queued in mw.col.sched.get_queued_cards(fetch_limit=AHEAD).cards:
        card = mw.col.get_card(queued.card.id)
        if mw.reviewer.card and card.id == mw.reviewer.card.id:
            continue
        text = card.question()
        if "[[type:" in text:  # Anki fills this field in only when it shows the card
            continue
        body = rephrase.split_style(mw.prepare_card_text_for_display(text))[1]
        if not cache().get(card.id, rephrase.digest(body)):
            prepare(card.id, body)


def on_card_will_show(text: str, card: Any, kind: str) -> str:
    if kind != "reviewQuestion" or not config()["enabled"]:
        return text
    style, body = rephrase.split_style(text)
    wording = cache().get(card.id, rephrase.digest(body))
    prepare(card.id, body)  # a different one for next time
    return style + wording if wording else text


def on_state(new: str, old: str) -> None:
    if new == "overview" and config()["enabled"]:
        prepare_ahead()


def on_question(card: Any) -> None:
    if config()["enabled"]:
        prepare_ahead()


action = QAction("Reworded Questions…", mw)
qconnect(action.triggered, lambda: setup.open_window(ADDON))
mw.form.menuTools.addAction(action)
gui_hooks.card_will_show.append(on_card_will_show)
gui_hooks.reviewer_did_show_question.append(on_question)
gui_hooks.state_did_change.append(on_state)
gui_hooks.profile_did_open.append(lambda: setup.on_start(ADDON))
