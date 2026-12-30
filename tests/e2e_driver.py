"""Drives a real, throwaway Anki. Started by tests/e2e.sh, never installed."""

import os
import time
import traceback

from aqt import gui_hooks, mw
from aqt.qt import QTimer
from PyQt6.QtTest import QTest

OUT = os.environ["ARL_OUT"]
CARDS = [
    ("What is the difference between a <b>push</b> and a pull subscription in Pub/Sub?",
     "Push: Pub/Sub sends messages to your endpoint. Pull: your subscriber asks for them."),
    ("Why does the sky look blue <i>during the day</i>?", "Air scatters short (blue) wavelengths more than long ones."),
]


def js(code):
    box = []
    mw.reviewer.web.evalWithCallback(code, box.append)
    yield lambda: box
    return box[0]


def shot(name):
    yield from pause(0.6)
    mw.grab().save(f"{OUT}/{name}.png")


def pause(s):
    end = time.time() + s
    yield lambda: time.time() > end


def press(key):
    """Fire the review shortcut, as the keyboard would."""
    next(k for k in mw.stateShortcuts if k.key().toString() == key).activated.emit()


def click(name):
    return js(f"document.querySelector('.arl-{name}').click(); 1")


def until(code):
    end = time.time() + 30
    while not (yield from js(code)):
        assert time.time() < end, "timeout: " + code
        yield from pause(0.3)


def scenario():
    import importlib

    arl = importlib.import_module("anki_review_llm")
    col = mw.col
    col.set_config("newSpread", 0)
    for q, a in CARDS:
        n = col.new_note(col.models.by_name("Basic"))
        n["Front"], n["Back"] = q, a
        col.add_note(n, 1)
    before = [n for n in col.db.list("select flds from notes order by id")]
    mw.moveToState("overview")
    yield from pause(2)
    mw.moveToState("review")
    yield from pause(2)
    text = "document.getElementById('qa').innerText"
    original = yield from js(text)
    assert "What is the difference" in original, original
    assert (yield from js("document.querySelector('.arl-toggle').hidden"))

    # Typing survives a redraw.
    yield from js("document.querySelector('.arl-box').value='push sends, pull asks'; 1")
    yield from click("reword")
    yield from until(f"!document.querySelector('.arl-toggle').hidden && {text} !== {original!r}")
    first = yield from js(text)
    assert "<b>" in (yield from js("document.getElementById('qa').innerHTML")), "bold lost"
    assert (yield from js("document.querySelector('.arl-box').value")) == "push sends, pull asks"
    yield from shot("question")

    yield from click("toggle")
    yield from pause(0.6)
    assert (yield from js(text)) == original
    press("W")
    yield from pause(0.6)
    assert (yield from js(text)) == first
    press("T")
    yield from pause(0.3)
    assert (yield from js("document.activeElement.className")) == "arl-box"
    # Space and digits typed in the box must not show the answer or grade the card.
    target = mw.reviewer.web.focusProxy() or mw.reviewer.web
    QTest.keyClicks(target, " 1")
    yield from pause(0.5)
    assert mw.reviewer.state == "question", "typing triggered Anki shortcuts"

    yield from click("reject")
    yield from pause(0.6)
    assert (yield from js(text)) == original
    assert arl.cache().db.execute("select count(*) from rejected").fetchone()[0] == 1

    yield from js("document.querySelector('.arl-box').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true})); 1")
    yield from until("document.querySelector('.arl-status').dataset.verdict")
    assert mw.reviewer.state == "answer"
    verdict = yield from js("document.querySelector('.arl-status').dataset.verdict")
    print("verdict:", verdict, "|", (yield from js("document.querySelector('.arl-status').innerText")))
    assert verdict in ("correct", "partial")
    yield from shot("answer")

    # Next card: clean box, and a wrong answer is called wrong.
    mw.reviewer._answerCard(3)
    yield from pause(1.5)
    assert "sky" in (yield from js(text))
    assert (yield from js("document.querySelector('.arl-box').value")) == ""
    yield from js("document.querySelector('.arl-box').value='Because it reflects the sea'; pycmd('ans'); 1")
    yield from until("document.querySelector('.arl-status').dataset.verdict")
    assert (yield from js("document.querySelector('.arl-status').dataset.verdict")) == "wrong"

    # Server down: the review goes on and the bar says why.
    cfg = arl.config()
    mw.addonManager.writeConfig(arl.ADDON, {**cfg, "base_url": "http://127.0.0.1:9/v1"})
    mw.reviewer._answerCard(1)
    yield from pause(1.5)
    arl.pending.clear()
    if arl.session.fresh:
        arl.session.fresh = None
    yield from click("reword")
    yield from until("document.querySelector('.arl-status').innerText.startsWith('No reply')")
    assert not (yield from js("document.querySelector('.arl-reword').disabled"))

    assert before == col.db.list("select flds from notes order by id"), "a note was modified"
    print("E2E OK")


def run():
    gen, ready = scenario(), [None]

    def step():
        try:
            if ready[0] is None or ready[0]():
                ready[0] = next(gen)
        except StopIteration:
            os._exit(0)
        except BaseException:
            traceback.print_exc()
            mw.grab().save(f"{OUT}/failure.png")
            os._exit(1)

    mw._arl_timer = t = QTimer(mw)
    t.timeout.connect(step)
    t.start(50)


gui_hooks.profile_did_open.append(lambda: QTimer.singleShot(2000, run))
