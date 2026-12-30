"""Drives a real, throwaway Anki. Started by tests/e2e.sh, never installed."""

import importlib
import json
import os
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from aqt import gui_hooks, mw
from aqt.qt import QTimer

OUT = os.environ["ARL_OUT"]
CARDS = [
    ("What is the difference between a <b>push</b> and a pull subscription in Pub/Sub?",
     "Push: Pub/Sub sends messages to your endpoint. Pull: your subscriber asks for them."),
    ("Why does the sky look blue <i>during the day</i>?", "Air scatters short (blue) wavelengths more than long ones."),
    ("What does a LEFT JOIN return when there is no match on the right?", "NULL in the columns of the right table."),
]


class NewOllama(BaseHTTPRequestHandler):
    """An Ollama without models, until one is downloaded."""

    models = []

    def do_GET(self):
        self.reply(json.dumps({"models": self.models}).encode())

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self.models.append({"name": "qwen3:8b", "size": 5_200_000_000})
        self.reply(b'{"status":"pulling","total":10,"completed":4}\n{"status":"success"}\n')

    def reply(self, body):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def js(code):
    box = []
    mw.reviewer.web.evalWithCallback(code, box.append)
    yield lambda: box
    return box[0]


def pause(s):
    end = time.time() + s
    yield lambda: time.time() > end


def wait(condition, what):
    end = time.time() + 60
    while not condition():
        assert time.time() < end, "timeout: " + what
        yield from pause(0.2)


def shot(widget, name):
    yield from pause(0.4)
    widget.grab().save(f"{OUT}/{name}.png")


def scenario():
    arl = importlib.import_module("anki_review_llm")
    setup = arl.setup
    real = arl.config()["base_url"]
    col = mw.col
    col.set_config("newSpread", 0)
    for q, a in CARDS:
        n = col.new_note(col.models.by_name("Basic"))
        n["Front"], n["Back"] = q, a
        col.add_note(n, 1)
    before = col.db.list("select flds from notes order by id")

    # The window opens by itself after the installation, and lists the models it found.
    w = setup.window
    assert w and w.isVisible(), "no window at first start"
    yield from wait(lambda: w.main.text() == "Use This Model" and w.choice.count(), "models listed")
    w.choice.setCurrentText(os.environ["ARL_MODEL"])
    assert w.choice.currentText() == os.environ["ARL_MODEL"]
    yield from shot(w, "ready")
    w.second.click()
    yield from wait(lambda: "Reworded:" in w.text.text(), "example")
    print(w.text.text().replace("\n", " "))
    assert "unusable" not in w.text.text()
    yield from shot(w, "try")
    w.main.click()
    assert arl.config()["model"] == os.environ["ARL_MODEL"] and not w.isVisible()

    # The deck page prepares the first cards, so the very first question is already reworded.
    mw.moveToState("overview")
    yield from wait(lambda: arl.cache().db.execute("select count(*) from rephrased").fetchone()[0] == 3, "3 wordings")
    mw.moveToState("review")
    yield from pause(2)
    text = "document.getElementById('qa').innerText"
    for q, a in CARDS:
        plain = q.replace("<b>", "").replace("</b>", "").replace("<i>", "").replace("</i>", "")
        shown = yield from js(text)
        print(plain, "->", shown)
        assert shown.strip() and shown.strip() != plain
        if "<b>" in q:
            yield from shot(mw, "question")
        mw.reviewer._showAnswer()
        yield from pause(0.6)
        both = yield from js(text)
        assert plain in both and a[:20] in both, "the answer side must show the original"
        mw.reviewer._answerCard(4)
        yield from pause(1.2)
    assert before == col.db.list("select flds from notes order by id"), "a note was modified"

    # No wording yet: the original stays hidden, then the wording replaces the message.
    cloze = "The {{c1::kubectl config view}} command prints the kubeconfig that is currently loaded."
    n = col.new_note(col.models.by_name("Cloze"))
    n["Text"] = cloze
    col.add_note(n, 1)
    fast = arl.rephrase.chat
    arl.rephrase.chat = lambda *a: (time.sleep(2), fast(*a))[1]
    mw.moveToState("review")
    yield from pause(1.2)
    shown = yield from js(text)
    assert "is rewording" in shown and "kubeconfig" not in shown, shown
    yield from shot(mw, "waiting")
    yield from wait(lambda: arl.waiting is None, "cloze wording")
    yield from pause(0.5)
    shown = yield from js(text)
    print("cloze ->", shown)
    assert "[...]" in shown and "kubectl" not in shown and shown.strip() != "The [...] command prints the kubeconfig that is currently loaded."
    arl.rephrase.chat = fast

    # An unchecked field keeps its wording.
    setup.open_window(arl.ADDON)
    w = setup.window
    yield from wait(lambda: w.cards.isVisible(), "Choose Cards")
    w.cards.click()
    cards = w.findChild(setup.Cards)
    tops = [cards.tree.topLevelItem(i) for i in range(cards.tree.topLevelItemCount())]
    assert [t.text(0) for t in tops] == ["Basic", "Cloze"], [t.text(0) for t in tops]
    cards.tree.expandAll()
    yield from shot(cards, "cards")
    tops[1].setCheckState(0, setup.Qt.CheckState.Unchecked)
    cards.accept()
    assert arl.config()["skip_fields"] == {"Cloze": ["Text"]}, arl.config()
    w.close()
    mw.reviewer._redraw_current_card()
    yield from pause(1)
    assert (yield from js(text)).strip() == "The [...] command prints the kubeconfig that is currently loaded."
    mw.reviewer._showAnswer()
    yield from pause(0.6)
    mw.reviewer._answerCard(4)
    yield from pause(1)
    setup.save(arl.ADDON, skip_fields={})

    # Advanced: test an unsaved prompt on real cards, then save it.
    setup.open_window(arl.ADDON)
    w = setup.window
    yield from wait(lambda: w.advanced.isVisible(), "Advanced")
    w.advanced.click()
    adv = w.findChild(importlib.import_module("anki_review_llm.advanced").Advanced)
    yield from wait(lambda: adv.model.count(), "model list")
    assert adv.model.currentText() == os.environ["ARL_MODEL"]
    adv.test.click()
    yield from wait(lambda: adv.test.isEnabled(), "test on cards")
    cells = lambda column: [adv.table.item(i, column).text() for i in range(adv.table.rowCount())]
    first = cells(0)
    print(list(zip(first, cells(1))), adv.status.text())
    assert len(first) == 4 and "…" not in cells(1) and "NULL in the columns of the right table." in cells(2)
    yield from shot(adv, "advanced")
    default = adv.prompt.toPlainText()
    adv.prompt.setPlainText(default + " Start with the word Tell.")
    adv.test.click()
    yield from wait(lambda: adv.test.isEnabled(), "second test")
    assert cells(0) == first, "the cards must stay the same between two tests"
    assert arl.config()["prompt"] == default, "a test must not save"
    adv.accept()
    assert arl.config()["prompt"].endswith("Tell.") and not w.isVisible()
    stored = mw.addonManager.addonMeta(arl.ADDON)["config"]
    assert "prompt" in stored and "temperature" not in stored, stored
    setup.save(arl.ADDON, prompt=default)
    assert "prompt" not in mw.addonManager.addonMeta(arl.ADDON)["config"]

    # A fresh Ollama: one click downloads a model.
    server = ThreadingHTTPServer(("127.0.0.1", 0), NewOllama)
    Thread(target=server.serve_forever, daemon=True).start()
    setup.save(arl.ADDON, base_url=f"http://127.0.0.1:{server.server_port}/v1", model="")
    setup.open_window(arl.ADDON)
    w = setup.window
    yield from wait(lambda: w.main.text() == "Download" and w.main.isVisible(), "download page")
    yield from shot(w, "download")
    w.main.click()
    yield from wait(lambda: w.main.text() == "Use This Model" and w.main.isVisible(), "ready after the download")

    # Nothing installed. The usual ports may be busy on this computer, so point them elsewhere.
    arl.rephrase.OLLAMA = arl.rephrase.LM_STUDIO = "http://127.0.0.1:9/v1"
    setup.save(arl.ADDON, base_url="")
    setup.open_window(arl.ADDON)
    w = setup.window
    yield from wait(lambda: w.main.text() == "Download Ollama", "install page")
    yield from shot(w, "install")
    setup.save(arl.ADDON, base_url=real)
    w.second.click()
    yield from wait(lambda: w.main.text() == "Use This Model", "Check Again")
    w.close()

    # Ollama stopped: the review goes on with the original question.
    arl.cache().db.execute("delete from rephrased")
    setup.save(arl.ADDON, base_url="http://127.0.0.1:9/v1", model="x")
    n = col.new_note(col.models.by_name("Basic"))
    n["Front"], n["Back"] = "What does idempotent mean here?", "Same result every time"
    col.add_note(n, 1)
    mw.moveToState("overview")
    yield from pause(0.5)
    mw.moveToState("review")
    yield from pause(2)
    assert (yield from js(text)).strip() == "What does idempotent mean here?"
    assert arl.warned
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
