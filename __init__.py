"""Show an LLM-reworded question at review time; the answer side keeps the original."""

import os

from aqt import gui_hooks, mw
from aqt.utils import tooltip

from . import rephrase

ADDON = __name__
DB_PATH = os.path.join(os.path.dirname(__file__), "user_files", "cache.db")
pending = set()
state = {"cache": None, "warned": False}


def _cache():
    if state["cache"] is None:
        state["cache"] = rephrase.Cache(DB_PATH)
    return state["cache"]


def _store(card_id, src, future):
    pending.discard(card_id)
    try:
        text = future.result()
    except Exception as e:  # server down, timeout, bad JSON: keep reviewing with the original
        if not state["warned"]:
            state["warned"] = True
            tooltip(f"Anki-Review-LLM: {e}", period=6000)
        return
    if text:
        _cache().put(card_id, src, text)


def on_card_will_show(text, card, kind):
    cfg = mw.addonManager.getConfig(ADDON)
    if kind != "reviewQuestion" or not cfg.get("enabled"):
        return text
    style, body = rephrase.split_style(text)
    if not rephrase.has_words(body):
        return text
    src = rephrase.digest(body)
    shown = _cache().get(card.id, src)
    # Prepare a fresh wording for the next review of this card, so the reviewer never waits on the model.
    if card.id not in pending:
        pending.add(card.id)
        mw.taskman.run_in_background(
            lambda: rephrase.ask_llm(cfg, body),
            lambda fut, cid=card.id: _store(cid, src, fut),
            uses_collection=False,
        )
    return style + shown if shown else text


gui_hooks.card_will_show.append(on_card_will_show)
