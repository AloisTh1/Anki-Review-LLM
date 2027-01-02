"""Drives a real, throwaway Anki. Started by tests/e2e.sh, never installed."""

import hashlib
import importlib
import json
import os
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from aqt import gui_hooks, mw
from aqt.qt import QDialog, QMenu, QMessageBox, QPushButton, QSize, QTextBrowser, QTimer
from aqt.sound import av_player

OUT = os.environ["ARL_OUT"]
start_check = importlib.import_module("anki_review_llm").update.check
importlib.import_module("anki_review_llm").update.check = lambda *_: None  # no question at startup
TEXT_JS = "document.getElementById('qa').innerText"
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


class OtherServer(BaseHTTPRequestHandler):
    """An OpenAI-compatible server that wants a key. Its wordings are numbered."""

    delay = 0
    received = []
    payload = {}

    def do_GET(self):
        self.reply({"data": [{"id": "other-model"}]} if self.path == "/v1/models" else None)

    def do_POST(self):
        OtherServer.payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        question = self.payload["messages"][1]["content"]
        self.received.append(question)
        number = len(self.received)
        time.sleep(self.delay)
        self.reply({"choices": [{"message": {"content": f"Wording {number}: {question}"}}]})

    def reply(self, body):
        code = 401 if self.headers["Authorization"] != "Bearer secret" else 200 if body else 404
        self.send_response(code)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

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


def show(kind, text):
    """Add a card and bring it on screen, with an answer that no question contains."""
    while mw.state == "review" and mw.reviewer.card:
        mw.reviewer._showAnswer()
        yield from pause(0.4)
        mw.reviewer._answerCard(4)
        yield from pause(0.4)
    n = mw.col.new_note(mw.col.models.by_name(kind))
    n.fields[0], n.fields[1] = text, "the answer"
    mw.col.add_note(n, 1)
    mw.moveToState("review")
    yield from wait(lambda: mw.state == "review" and mw.reviewer.card and mw.reviewer.card.nid == n.id, text)
    yield from pause(0.6)
    return n


def updates(arl):
    """GitHub has a newer version: one click installs it, unless the file was changed."""
    update = arl.update
    package = Path(os.environ["ARL_PACKAGE"]).read_bytes()
    release = {"tag_name": "v99.0.0", "assets": [{"name": "a.ankiaddon", "browser_download_url": "file", "digest": "sha256:0"}]}
    update.get = lambda url: package if url == "file" else json.dumps(release).encode()
    warnings = []
    update.showWarning = warnings.append
    marker = Path(mw.addonManager.addonsFolder(arl.ADDON)) / "old.txt"
    marker.write_text("")
    box = lambda: next((w for w in mw.app.topLevelWidgets() if isinstance(w, QMessageBox) and w.isVisible()), None)
    for digest in ("0", hashlib.sha256(package).hexdigest()):
        release["assets"][0]["digest"] = "sha256:" + digest
        start_check("AnkiReword", arl.ADDON, "AnkiReword")
        yield from wait(box, "the update")
        assert "99.0.0 is available" in box().text(), box().text()
        yield from shot(box(), "update")
        box().buttons()[0].click()
        yield from wait(lambda: warnings if digest == "0" else not marker.exists(), "the installation")
        assert len(warnings) == 1 and marker.exists() == (digest == "0"), warnings
    release["tag_name"] = "v1.0.0"
    start_check("AnkiReword", arl.ADDON, "AnkiReword")
    yield from pause(1)
    assert not box(), "an older version was offered"


def other_server(arl):
    """What the README promises, with a model whose replies are known."""
    text = TEXT_JS
    server = ThreadingHTTPServer(("127.0.0.1", 0), OtherServer)
    Thread(target=server.serve_forever, daemon=True).start()
    arl.setup.save(arl.ADDON, base_url=f"http://127.0.0.1:{server.server_port}/v1", model="", api_key="secret")

    # A server and a key from an older version still work.
    arl.setup.open_window(arl.ADDON)
    w = arl.setup.window
    w.main.click()
    yield from wait(lambda: w.choice.currentText() == "other-model" and w.advanced.isVisible(), "the other server's model")
    w.advanced.click()
    adv = w.findChild(importlib.import_module("anki_review_llm.advanced").Advanced)
    yield from wait(lambda: adv.model.findText("other-model") >= 0, "models of the other server")
    adv.model.setCurrentText("other-model")
    adv.temperature.setValue(1.2)
    adv.thinking.setCurrentIndex(adv.thinking.findData("high"))
    prompt = adv.prompt.toPlainText()
    adv.prompt.setPlainText("Something else")
    next(b for b in adv.findChildren(QPushButton) if b.text() == "Reset Prompt").click()
    assert adv.prompt.toPlainText() == prompt, "Reset Prompt"

    # "Pick Other Cards" changes the sample, "Test" keeps it.
    importlib.import_module("anki_review_llm.advanced").SAMPLE = 2
    for button, changes in ((adv.others, True), (adv.test, False)):
        samples = set()
        for _ in range(15):
            button.click()
            yield from wait(lambda: adv.test.isEnabled(), "test on cards")
            samples.add(tuple(adv.table.item(i, 0).text() for i in range(adv.table.rowCount())))
        assert (len(samples) > 1) == changes and all(len(sample) == 2 for sample in samples), (button.text(), samples)
    adv.accept()
    assert (arl.config()["model"], arl.config()["api_key"]) == ("other-model", "secret"), arl.config()

    n = yield from show("Basic", "Where is the <b>mitral valve</b> located?")
    yield from wait(lambda: arl.waiting is None, "wording")
    yield from pause(0.4)
    assert (OtherServer.payload["temperature"], OtherServer.payload["reasoning_effort"]) == (1.2, "high"), OtherServer.payload
    shown = yield from js(text)
    assert shown.startswith("Wording ") and "Where is the mitral valve located?" in shown, shown

    # The next review of the same card has another wording.
    yield from wait(lambda: not arl.pending, "next wording")
    mw.reviewer._redraw_current_card()
    yield from pause(0.6)
    assert (yield from js(text)) == shown, "the wording must not change under your eyes"
    mw.reviewer.card = mw.col.get_card(mw.reviewer.card.id)  # what Anki does at each review
    mw.reviewer.card.start_timer()
    mw.reviewer._redraw_current_card()
    yield from pause(0.6)
    again = yield from js(text)
    assert again.startswith("Wording ") and again != shown, (shown, again)

    # Right-click: the original question, without adding anything to the card.
    def entries(web):
        menu = QMenu()
        gui_hooks.webview_will_show_context_menu(web, menu)
        return menu, menu.actions()

    assert (yield from js("document.getElementById('arl-bar') === null"))
    assert not entries(mw.toolbar.web)[1], "only in the review"
    menu, found = entries(mw.reviewer.web)
    assert found[0].isEnabled() and found[0].text() == "Show Original Question"
    found[0].trigger()
    yield from pause(0.6)
    shown = yield from js(text)
    assert "Where is the mitral valve located?" in shown and "Wording" not in shown, shown
    menu, found = entries(mw.reviewer.web)
    yield from shot(mw, "original")
    yield from wait(lambda: not arl.pending, "wording for the next review")
    assert found[0].isEnabled() and found[0].text() == "Show Reworded Question"
    found[0].trigger()
    yield from pause(0.6)
    assert (yield from js(text)) == again, "the same wording must come back"
    menu, found = entries(mw.reviewer.web)
    assert found[0].text() == "Show Original Question"

    # A bad wording: another one, whether it's prepared or not.
    for ready in (True, False):
        before = yield from js(text)
        menu, found = entries(mw.reviewer.web)
        assert found[1].text() == "Reword Again" and found[1].isEnabled()
        if not ready:
            arl.cache().put(mw.reviewer.card.id, arl.last[1], json.dumps(arl.last[2]))
        found[1].trigger()
        yield from wait(lambda: arl.waiting is None, "another wording")
        yield from pause(0.6)
        shown = yield from js(text)
        assert shown.startswith("Wording ") and shown != before, (before, shown)
        yield from wait(lambda: not arl.pending, "wording after Reword Again")

    # An edited card never shows a wording of its old text.
    yield from wait(lambda: not arl.pending, "wording prepared before the edit")
    n["Front"] = "Where is the <b>aortic valve</b> located?"
    mw.col.update_note(n)
    mw.reviewer.card.load()
    mw.reviewer._redraw_current_card()
    yield from wait(lambda: arl.waiting is None, "wording of the edited card")
    yield from pause(0.6)
    shown = yield from js(text)
    assert shown.startswith("Wording ") and "aortic" in shown and "mitral" not in shown, shown
    mw.reviewer._showAnswer()
    yield from pause(0.6)
    shown = yield from js(text)
    assert "aortic" in shown and "Wording" not in shown, "the answer side must show the original: " + shown

    # Short questions and statements keep their text, and aren't sent.
    for kept in ("Capital of Peru?", "Hannibal is defeated by Rome at Zama"):
        OtherServer.received.clear()
        yield from show("Basic", kept)
        assert (yield from js(text)).strip() == kept
        menu, found = entries(mw.reviewer.web)
        assert not found[0].isEnabled(), "nothing to show for " + kept
        assert not found[1].isEnabled(), "nothing to throw away for " + kept
        assert not any(kept in question for question in OtherServer.received), OtherServer.received

    # Unless statements are allowed.
    arl.setup.save(arl.ADDON, statements=True)
    mw.reviewer._redraw_current_card()
    yield from wait(lambda: arl.waiting is None, "wording of a statement")
    yield from pause(0.6)
    assert (yield from js(text)).startswith("Wording ")
    yield from wait(lambda: not arl.pending, "next wording of a statement")
    arl.setup.save(arl.ADDON, statements=False)

    # The hidden words of a cloze never leave the computer.
    OtherServer.received.clear()
    yield from show("Cloze", "The {{c1::sinoatrial node}} sets the rhythm of the heart.")
    yield from wait(lambda: arl.waiting is None, "cloze wording")
    assert OtherServer.received and not any("sinoatrial" in question for question in OtherServer.received)
    yield from wait(lambda: not arl.pending, "next cloze wording")

    # A model that is too slow: the original comes back, and doesn't change under your eyes.
    question = "Which vein drains the lower half of the body?"
    arl.setup.save(arl.ADDON, wait_s=3)
    OtherServer.delay = 7
    yield from show("Basic", question)
    assert "is rewording" in (yield from js(text))
    yield from pause(3)
    assert (yield from js(text)).strip() == question
    yield from wait(lambda: not arl.pending, "late wording")
    yield from pause(0.5)
    assert (yield from js(text)).strip() == question
    OtherServer.delay = 0
    mw.reviewer._redraw_current_card()
    yield from pause(0.6)
    assert (yield from js(text)).startswith("Wording "), "the late wording serves the next review"
    yield from wait(lambda: not arl.pending, "last wording")

    # Turned off: the original questions, at once.
    arl.setup.save(arl.ADDON, enabled=False)
    mw.reviewer._redraw_current_card()
    yield from pause(0.6)
    assert (yield from js(text)).strip() == question

    # Updating the add-on keeps the settings and the wordings.
    before = arl.config()
    yield from updates(arl)
    assert arl.config() == before and before["wait_s"] == 3 and not before["enabled"]
    kept = arl.cache().run("select count(*) from rephrased")[0]
    assert kept, "the update lost the wordings"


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
    assert "The rewording is done by an AI model" in w.text.text() and not w.advanced.isVisible()
    yield from shot(w, "welcome")

    # Not Now: it comes back at the next start, unless the box is checked.
    w.second.click()
    setup.on_start(arl.ADDON)
    assert setup.window is not w and setup.window.isVisible(), "the welcome page must come back"
    w = setup.window
    w.skip.click()
    w.second.click()
    setup.on_start(arl.ADDON)
    assert setup.window is w and not w.isVisible(), "the box was checked"
    setup.open_window(arl.ADDON)
    w = setup.window
    assert not w.skip.isVisible(), "the menu goes straight to the setup"
    setup.save(arl.ADDON, setup_shown=False)
    yield from wait(lambda: w.main.text() == "Use This Model" and w.choice.count(), "models listed")
    next(b for b in w.findChildren(QPushButton) if b.text() == "What's New").click()
    yield from pause(0.3)
    news = next(d for d in w.findChildren(QDialog) if d.isVisible())
    assert "Rename the add-on to AnkiReword" in news.findChild(QTextBrowser).toPlainText()
    yield from shot(news, "news")
    news.close()
    w.choice.setCurrentText(os.environ["ARL_MODEL"])
    assert w.choice.currentText() == os.environ["ARL_MODEL"]
    handle = w.windowHandle()  # Wayland can apply the last page's height late
    handle.setMinimumSize(QSize(0, 0))
    handle.resize(w.width(), 197)
    yield from wait(lambda: w.height() == w.sizeHint().height(), "the height of this page")
    yield from shot(w, "ready")
    w.second.click()
    yield from wait(lambda: w.example.isVisible() or "unusable" in w.text.text(), "example")
    print(w.example.before.text(), "->", w.example.after.text())
    assert w.example.isVisible(), w.text.text()
    yield from shot(w, "try")
    w.main.click()
    assert arl.config()["model"] == os.environ["ARL_MODEL"] and not w.isVisible()

    # The deck page prepares the first cards, so the very first question is already reworded.
    mw.moveToState("overview")
    yield from wait(lambda: arl.cache().run("select count(*) from rephrased")[0] == 3, "3 wordings")
    mw.moveToState("review")
    yield from pause(2)
    text = TEXT_JS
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

    # The default prompt of 1.5.0 and its older examples give way to the new one. A customized prompt stays.
    old = "Reword the flashcard question you receive: change the sentence structure and the everyday words, so it asks for exactly the same thing and has exactly the same correct answer. Keep the same language. Keep names, technical terms and key words unchanged. Do not answer it and do not add hints or information. Reply with the reworded question only."
    for saved, kept in ((old, default), (old.replace("key words", "key words (e.g. capital, derivative)"), default), (old + " Be brief.", old + " Be brief.")):
        setup.save(arl.ADDON, prompt=saved)
        setup.on_start(arl.ADDON)
        assert arl.config()["prompt"] == kept, arl.config()["prompt"]
    setup.save(arl.ADDON, prompt=default)

    # The usual ports may be busy on this computer, so point them elsewhere.
    arl.rephrase.OLLAMA = "http://127.0.0.1:9/v1"

    # A fresh Ollama: one click downloads a model.
    server = ThreadingHTTPServer(("127.0.0.1", 0), NewOllama)
    Thread(target=server.serve_forever, daemon=True).start()
    setup.save(arl.ADDON, base_url=f"http://127.0.0.1:{server.server_port}/v1", model="")
    for card, best, where, name in (
        (None, "gemma3:4b", "on your processor", "download-cpu"),
        (("NVIDIA GeForce RTX 3080", 10.0), "qwen3:8b", "on your graphics card (NVIDIA", "download"),
    ):
        setup.graphics = lambda card=card: card
        setup.open_window(arl.ADDON)
        w = setup.window
        w.main.click()
        yield from wait(lambda: w.main.text() == "Download" and w.main.isVisible(), "download page")
        assert w.table.currentItem().text(0) == best + " (recommended)" and where in w.text.text(), w.text.text()
        assert w.slow.isVisible()
        yield from shot(w, name)
    w.main.click()
    yield from wait(lambda: w.main.text() == "Use This Model" and w.main.isVisible(), "ready after the download")
    yield from wait(lambda: w.example.isVisible() or "qwen3:8b" in w.text.text(), "an example without asking")

    # Nothing installed.
    setup.save(arl.ADDON, base_url="")
    command = setup.ollama_command
    setup.ollama_command = lambda: None
    setup.open_window(arl.ADDON)
    w = setup.window
    w.main.click()
    yield from wait(lambda: w.main.text() == "Download Ollama", "install page")
    yield from shot(w, "install")
    assert w.height() < 380, "the window must shrink after the welcome page"
    setup.save(arl.ADDON, base_url=real)
    yield from wait(lambda: w.main.text() == "Use This Model", "the window notices Ollama by itself")
    w.close()

    # Installed but closed: one click opens it.
    setup.save(arl.ADDON, base_url="")
    opened = Path(os.environ["ARL_OUT"]) / "opened"
    setup.ollama_command = lambda: ["touch", str(opened)]
    setup.open_window(arl.ADDON)
    w = setup.window
    w.main.click()
    yield from wait(lambda: w.main.text() == "Open Ollama", "open page")
    yield from shot(w, "open")
    w.main.click()
    yield from wait(opened.exists, "Ollama opened")
    setup.save(arl.ADDON, base_url=real)
    yield from wait(lambda: w.main.text() == "Use This Model", "ready after opening Ollama")
    w.close()
    setup.ollama_command = command

    # Ollama stopped: the review goes on with the original question.
    arl.cache().run("delete from rephrased")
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
    yield from other_server(arl)
    print("E2E OK")


def leave(code):
    av_player.shutdown()  # or its mpv process stays behind
    os._exit(code)


def run():
    persona = os.environ.get("ARL_PERSONA")
    gen, ready = importlib.import_module(".personas", __name__).scenario() if persona else scenario(), [None]

    def step():
        try:
            if ready[0] is None or ready[0]():
                ready[0] = next(gen)
        except StopIteration:
            leave(0)
        except BaseException:
            traceback.print_exc()
            mw.grab().save(f"{OUT}/failure.png")
            leave(1)

    mw._arl_timer = t = QTimer(mw)
    t.timeout.connect(step)
    t.start(50)


gui_hooks.profile_did_open.append(lambda: QTimer.singleShot(2000, run))
