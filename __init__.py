"""Reword review questions with an LLM, and check answers typed in your own words."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Any

from aqt import gui_hooks, mw
from aqt.reviewer import Reviewer
from aqt.theme import theme_manager

from . import rephrase

ADDON = mw.addonManager.addonFromModule(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), "user_files", "cache.db")
# These cards have their own input, or an image for an answer.
NO_BOX = re.compile(r"id=[\"']?typeans|image-occlusion|io-wrapper")


@dataclass
class Session:
    """One showing of one card."""

    card: Any
    original: str
    style: str
    body: str
    src: str
    current: str | None  # wording picked for this review
    fresh: str | None = None  # wording prepared during this review
    reworded: bool = True  # which side of the original/reworded toggle is on screen
    waiting: bool = False  # the user asked for a new wording


session: Session | None = None
rendering = False
pending: set[tuple[int, str]] = set()
_db: rephrase.Cache | None = None


def config() -> dict:
    return mw.addonManager.getConfig(ADDON)


def cache() -> rephrase.Cache:
    global _db
    if _db is None:
        _db = rephrase.Cache(DB_PATH)
    return _db


def js(name: str, *args: Any) -> None:
    mw.reviewer.web.eval(f"ARL.{name}({', '.join(json.dumps(a) for a in args)})")


def on_card_will_show(text: str, card: Any, kind: str) -> str:
    global session
    if kind != "reviewQuestion":
        return text
    if not rendering:
        session = None
        if not config()["enabled"]:
            return text
        style, body = rephrase.split_style(text)
        src = rephrase.digest(body)
        session = Session(card, text, style, body, src, cache().get(card.id, src))
        prepare(session)
    if session and session.reworded and session.current:
        return session.style + session.current
    return text


def prepare(s: Session) -> None:
    """Fetch a wording in the background, so the next review never waits on the model."""
    key = (s.card.id, s.src)
    if key in pending or not rephrase.has_words(s.body):
        return
    pending.add(key)
    cfg = config()
    mw.taskman.run_in_background(
        lambda: rephrase.ask_llm(cfg, s.body), lambda fut: on_prepared(key, fut), uses_collection=False
    )


def on_prepared(key: tuple[int, str], future: Any) -> None:
    pending.discard(key)
    if not mw.col:
        return
    s = session if session and (session.card.id, session.src) == key else None
    try:
        text = future.result()
        error = "The model's reply was unusable. Try again."
    except Exception as e:  # server down, timeout, bad JSON: keep reviewing with the original
        text, error = None, f"No reply from the model: {e}"
    if text and cache().is_rejected(key[0], text):
        text, error = None, "The model repeated a wording you rejected. Try again."
    if text:
        cache().put(*key, text)
        if s:
            s.fresh = text
            if s.waiting:
                reword()
    elif s:
        s.waiting = False
        update_bar(error)


def on_question(card: Any) -> None:
    s = session
    if not s:
        js("hide")
        return
    box = config()["answer_box"] and not NO_BOX.search(s.original) and bool(rephrase.plain(s.body))
    js("question", rephrase.has_words(s.body), box, config()["shortcuts"])
    update_bar()


def update_bar(status: str = "") -> None:
    if session and mw.reviewer.state == "question":
        js("update", bool(session.current), bool(session.current and session.reworded), session.waiting, status)


def render() -> None:
    """Redraw the question through Anki's own path, so scripts, MathJax and other add-ons keep working."""
    global rendering
    r = mw.reviewer
    card = session.card
    rendering = True
    try:
        q = gui_hooks.card_will_show(r._mungeQA(card.question()), card, "reviewQuestion")
    finally:
        rendering = False
    a = mw.col.media.escape_media_filenames(card.answer())
    r.web.eval(f"_showQuestion({json.dumps(q)}, {json.dumps(a)}, '{theme_manager.body_classes_for_card_ord(card.ord)}');")
    update_bar()


def on_screen() -> bool:
    return bool(session) and mw.state == "review" and mw.reviewer.state == "question"


def toggle() -> None:
    if on_screen() and session.current:
        session.reworded = not session.reworded
        render()


def reword() -> None:
    s = session
    if not on_screen() or not rephrase.has_words(s.body):
        return
    if s.fresh:
        s.current, s.fresh, s.reworded, s.waiting = s.fresh, None, True, False
        render()
    else:
        s.waiting = True
        update_bar()
    prepare(s)


def reject() -> None:
    if on_screen() and session.current:
        cache().reject(session.card.id, session.current)
        session.current = None
        render()
        update_bar("Rejected. You won't see that wording again.")


def on_answer(card: Any) -> None:
    s = session
    if s:
        mw.reviewer.web.evalWithCallback("ARL.answer()", lambda typed: check(s, typed))


def check(s: Session, typed: str | None) -> None:
    if not typed or s is not session:
        return
    cfg = config()
    answer = s.card.answer()

    def done(future: Any) -> None:
        if s is not session or mw.state != "review":
            return
        try:
            js("feedback", *future.result())
        except Exception as e:
            js("feedback", "", f"No reply from the model: {e}")

    mw.taskman.run_in_background(
        lambda: rephrase.check_answer(cfg, s.original, answer, typed), done, uses_collection=False
    )


ACTIONS = {"toggle": toggle, "reword": reword, "reject": reject}


def on_js_message(handled: tuple[bool, Any], message: str, context: Any) -> tuple[bool, Any]:
    if isinstance(context, Reviewer) and message.startswith("arl:"):
        ACTIONS[message[4:]]()
        return (True, None)
    return handled


def on_shortcuts(state: str, shortcuts: list) -> None:
    if state == "review" and config()["enabled"]:
        keys = config()["shortcuts"]
        actions = {"toggle": toggle, "reword": reword, "answer": lambda: js("focus") if on_screen() else None}
        shortcuts.extend((keys[name], fn) for name, fn in actions.items() if keys.get(name))


def on_web_content(content: Any, context: Any) -> None:
    if isinstance(context, Reviewer):
        content.js.append(f"/_addons/{ADDON}/web/bar.js")
        content.css.append(f"/_addons/{ADDON}/web/bar.css")


mw.addonManager.setWebExports(__name__, r"web/.*\.(js|css)")
gui_hooks.card_will_show.append(on_card_will_show)
gui_hooks.reviewer_did_show_question.append(on_question)
gui_hooks.reviewer_did_show_answer.append(on_answer)
gui_hooks.webview_did_receive_js_message.append(on_js_message)
gui_hooks.state_shortcuts_will_change.append(on_shortcuts)
gui_hooks.webview_will_set_content.append(on_web_content)
