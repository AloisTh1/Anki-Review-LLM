"""Show an LLM-reworded question at review time; the answer side keeps the original."""

from __future__ import annotations

import json
import os
from typing import Any

from aqt import gui_hooks, mw
from aqt.qt import QAction, QTimer, qconnect
from aqt.theme import theme_manager
from aqt.utils import tooltip

from . import rephrase, setup, update

ADDON = mw.addonManager.addonFromModule(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), "user_files", "cache.db")
AHEAD = 4  # the current card, and the next ones to prepare
WAITING = '<span style="opacity: .6">The model is rewording this question…</span>'
pending: set[int] = set()
waiting: Any = None  # the card on screen whose question is hidden until its wording arrives
reworded: Any = None  # the card on screen that shows a wording
last: tuple[Any, str, list] | None = None  # the last card shown with a wording, its digest and that wording
show_original = False
_db: rephrase.Cache | None = None
warned = False


def config() -> dict:
    return mw.addonManager.getConfig(ADDON)


def cache() -> rephrase.Cache:
    global _db
    if _db is None:
        _db = rephrase.Cache(DB_PATH)
    return _db


def questions(card: Any, cfg: dict) -> list[str]:
    """The HTML of each field to reword, as it appears on the question side."""
    note = card.note()
    notetype = note.note_type()
    skip = cfg["skip_fields"].get(notetype["name"], [])
    marked = mw.col.new_note(notetype)
    marked.tags = note.tags
    marked.fields = [
        rephrase.mark(value) if value and name not in skip else value for name, value in note.items()
    ]
    html = mw.prepare_card_text_for_display(marked.ephemeral_card(card.ord).question())
    return rephrase.marked(html, cfg["min_words"], cfg["statements"])


def prepare(card_id: int, parts: list[str]) -> None:
    """Fetch a wording in the background, so a review rarely waits on the model."""
    if card_id in pending:
        return
    cfg = config()
    pending.add(card_id)

    def done(future: Any) -> None:
        global warned
        pending.discard(card_id)
        failed = False
        try:
            # An unusable reply is stored as null: the question then keeps its wording, without a wait.
            cache().put(card_id, rephrase.digest(parts, cfg), json.dumps(future.result()))
        except Exception as e:  # keep reviewing with the original
            failed = True
            if not warned:
                warned = True
                tooltip(rephrase.explain(e, cfg["model"]), period=8000)
        if waiting and waiting.id == card_id:
            reveal(waiting, failed)

    mw.taskman.run_in_background(
        lambda: [rephrase.ask_llm(cfg, part) for part in parts], done, uses_collection=False
    )


def reveal(card: Any, original: bool) -> None:
    """Replace the waiting message, without replaying sounds or restarting the timer."""
    global waiting
    if waiting is not card:
        return
    waiting = None
    redraw(card, original)


def redraw(card: Any, original: bool) -> None:
    global show_original, reworded
    r = mw.reviewer
    if mw.state != "review" or r.card is not card or r.state != "question":
        return
    show_original = original
    reworded = None
    try:
        q = gui_hooks.card_will_show(r._mungeQA(card.question()), card, "reviewQuestion")
    finally:
        show_original = False
    a = mw.col.media.escape_media_filenames(card.answer())
    body_class = theme_manager.body_classes_for_card_ord(card.ord)
    r.web.eval(f"_showQuestion({json.dumps(q)}, {json.dumps(a)}, '{body_class}');")


def reword_again(card: Any) -> None:
    """Throw this wording away, for the one prepared for next time or a new one."""
    global last
    digest, wordings = last[1:]
    if card.id in pending or cache().get(card.id, digest) == json.dumps(wordings):
        cache().drop(card.id)
    last = None
    redraw(card, False)


def active() -> bool:
    cfg = config()
    return bool(cfg["enabled"] and cfg["model"])


def prepare_ahead() -> None:
    cfg = config()
    for queued in mw.col.sched.get_queued_cards(fetch_limit=AHEAD).cards:
        card = mw.col.get_card(queued.card.id)
        if mw.reviewer.card and card.id == mw.reviewer.card.id:
            continue
        parts = questions(card, cfg)
        if parts and not cache().get(card.id, rephrase.digest(parts, cfg)):
            prepare(card.id, parts)


def on_card_will_show(text: str, card: Any, kind: str) -> str:
    global waiting, reworded, last
    if kind != "reviewQuestion" or show_original or not active():
        return text
    waiting = reworded = None
    cfg = config()
    parts = questions(card, cfg)
    if not any(part in text for part in parts):
        return text
    digest = rephrase.digest(parts, cfg)
    if last and last[0] is card and last[1] == digest:  # drawn again: the same wording, the stored one is for next time
        wordings = last[2]
    elif stored := cache().get(card.id, digest):
        wordings = json.loads(stored)
        last = (card, digest, wordings)
        prepare(card.id, parts)  # a different one for next time
    else:
        prepare(card.id, parts)
        waiting = card
        QTimer.singleShot(cfg["wait_s"] * 1000, lambda: reveal(card, True))
        wordings = [WAITING] + [" "] * (len(parts) - 1)
    for part, wording in zip(parts, wordings):
        text = text.replace(part, wording or part)
    if not waiting and any(wordings):
        reworded = card
    return text


def on_state(new: str, old: str) -> None:
    if new == "overview" and active():
        prepare_ahead()


def on_question(card: Any) -> None:
    if active():
        prepare_ahead()


def on_context_menu(web: Any, menu: Any) -> None:
    r = mw.reviewer
    card = r.card
    if web is r.web and mw.state == "review" and card and active():
        has_wording = r.state == "question" and last is not None and last[0] is card and any(last[2])
        back = has_wording and card is not reworded
        entry = menu.addAction("Show Reworded Question" if back else "Show Original Question")
        entry.setEnabled(has_wording)
        qconnect(entry.triggered, lambda: redraw(card, not back))
        again = menu.addAction("Reword Again")
        again.setEnabled(has_wording)
        qconnect(again.triggered, lambda: reword_again(card))


action = QAction("Reworded Questions…", mw)
qconnect(action.triggered, lambda: setup.open_window(ADDON))
mw.form.menuTools.addAction(action)
gui_hooks.card_will_show.append(on_card_will_show)
gui_hooks.reviewer_did_show_question.append(on_question)
gui_hooks.webview_will_show_context_menu.append(on_context_menu)
gui_hooks.state_did_change.append(on_state)
gui_hooks.profile_did_open.append(lambda: setup.on_start(ADDON))
gui_hooks.profile_did_open.append(lambda: update.check("AnkiReword", ADDON, "AnkiReword"))
