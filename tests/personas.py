"""People who study different things review the notes of tests/dataset. Started by tests/e2e.sh."""

import importlib
import json
import os
import re
import time

from anki.utils import strip_html
from aqt import gui_hooks, mw

from . import CARDS, TEXT_JS, js, pause, shot  # noqa: F401
from .dataset.build import add_notes

# What a rewording must leave as it is, read from the page that Anki shows, or from the original HTML.
PROBE = """((page, root = page.cloneNode(true)) => (root.querySelector('#arl-bar')?.remove(), JSON.stringify({
  code: [...root.querySelectorAll('pre, code')].map(e => e.textContent.replaceAll(/\\s+/g, ' ').trim()),
  images: [...root.querySelectorAll('img')].map(e => e.getAttribute('src')),
  blanks: root.querySelectorAll('.cloze').length,
  rows: root.querySelectorAll('li, tr').length,
  links: [...root.querySelectorAll('a[href^=http]')].map(e => e.href),
  typing: root.querySelectorAll('#typeans').length,
  masks: [...root.querySelectorAll('.cloze[data-shape]')].map(e => e.dataset.left + e.dataset.top),
})))(%s)"""
problems = []
final = {}  # card id -> question HTML after the add-on


def check(ok, what):
    if not ok:
        problems.append(what)
        print("  PROBLEM", what)


def tight(html):
    return re.sub(r"\s+", "", strip_html(html))


def wait(condition, what):
    end = time.time() + 150
    while not condition():
        assert time.time() < end, "timeout: " + what
        yield from pause(0.2)


def visible(html):
    """The question's own words: without sounds, typing box, formulas and blanks."""
    html = re.sub(r"<(style|script)\b.*?</\1>|\\\(.*?\\\)|\\\[.*?\\\]|\[anki:play[^\]]*\]", "\n", html, flags=re.S)
    html = re.sub(r'<span class="cloze"[^>]*>.*?</span>|<a class="?hint.*?</div>', "\n", html, flags=re.S)
    html = re.sub(r"<[^>]+>", "\n", html)
    html = html.replace("LaTeX image generation is disabled in the preferences.", "\n")
    return [part for part in map(tight, html.split("\n")) if part]


def review(arl, notes):
    """Read, flip and grade every card, as a person does."""
    before = mw.col.db.list("select flds from notes order by id")
    waits, new, doubts = [], 0, []
    count = mw.col.card_count()
    mw.moveToState("overview")
    yield from pause(0.3)
    for _ in range(count):
        if mw.state != "review":
            mw.moveToState("review")
            yield from pause(0.8)
        card = mw.reviewer.card
        assert card, "the review stopped early"
        entry = notes[card.nid]
        name = f"{entry['id']}#{card.ord + 1}"
        start = time.time()
        yield from wait(lambda: arl.waiting is None, name)
        waits.append(time.time() - start)
        yield from pause(0.5)
        original = mw.reviewer._mungeQA(card.question())
        shown = final[card.id].split("<style>#arl-bar")[0]  # without the add-on's own line
        reworded = shown != original
        new += reworded
        text = yield from js(TEXT_JS)
        page = json.loads((yield from js(PROBE % "document.getElementById('qa')")))
        source = "new DOMParser().parseFromString(%s, 'text/html').body" % json.dumps(original)
        expected = json.loads((yield from js(PROBE % source)))
        print(f"{name} {waits[-1]:.0f}s {'NEW' if reworded else 'same'}\n    {' '.join(strip_html(original).split())}")
        if reworded:
            print(f"  > {' '.join(strip_html(shown).split())}")
        check("is rewording" not in text, f"{name}: the waiting message stayed")
        check(text.strip() or expected["images"] or "[sound:" in entry["fields"].get("Front", ""), f"{name}: empty question")
        for key in expected:
            check(page[key] == expected[key], f"{name}: {key} {expected[key]} -> {page[key]}")
        math = original.count(r"\(") + original.count(r"\[")
        found = yield from js("document.querySelectorAll('#qa mjx-container:not(#arl-bar *)').length")
        check(found == math, f"{name}: {math} formulas -> {found}")
        masked = " ".join(arl.rephrase.mask(part)[0] for part in arl.questions(card, arl.config()))
        for hidden in re.findall(r'data-cloze="([^"]+)"', original):
            hidden = strip_html(hidden)
            if len(hidden) > 2 and hidden not in strip_html(original):
                check(hidden not in text, f"{name}: the answer {hidden!r} is on the question side")
                check(hidden not in masked, f"{name}: {hidden!r} is sent to the model")
        if "reworded" in entry and not entry["reworded"]:
            check(not reworded, f"{name}: must keep its wording")
        elif entry.get("reworded") and not reworded:
            doubts.append(f"{name}: kept its wording")
        if reworded:
            gone = [fact for fact in entry.get("facts", ()) if fact.lower() in strip_html(original).lower() and fact.lower() not in strip_html(shown).lower()]
            if gone:
                doubts.append(f"{name}: lost {gone}")
        mw.reviewer._showAnswer()
        yield from pause(0.6)
        both = tight((yield from js("document.getElementById('qa').innerHTML")))
        for part in visible(original):
            check(part in both, f"{name}: the answer side lacks {part!r}")
        mw.reviewer._answerCard(4)
        yield from pause(0.6)
    check(before == mw.col.db.list("select flds from notes order by id"), "a note was modified")
    waits.sort()
    print(f"{count} cards, {new} reworded, wait: median {waits[len(waits) // 2]:.1f}s, longest {waits[-1]:.1f}s")
    print(f"{len(doubts)} wordings to read:", *doubts, sep="\n  ")


def typed_answer():
    """The answer typed under a reworded question is still compared."""
    note = mw.col.new_note(mw.col.models.by_name("Basic (type in the answer)"))
    note["Front"], note["Back"] = "What is the simple past of the verb 'to begin'?", "began"
    mw.col.add_note(note, 1)
    mw.moveToState("review")
    yield from pause(8)
    check((yield from js("document.activeElement.id")) == "typeans", "the typing box lost the focus")
    yield from js("document.getElementById('typeans').value = 'begun'; 1")
    mw.reviewer._getTypedAnswer()
    yield from pause(1)
    html = yield from js("document.getElementById('qa').innerHTML")
    check("typeBad" in html and "typeGood" in html, "the typed answer isn't compared")


def habits(arl):
    """Flag, mark, edit, preview, cram, undo: none may break the question on screen."""
    wording = lambda: arl.waiting is None
    mw.moveToState("overview")
    mw.moveToState("review")
    yield from pause(1)
    yield from wait(wording, "first question")
    yield from pause(0.5)
    first = yield from js(TEXT_JS)
    mw.reviewer.set_flag_on_current_card(1)
    yield from pause(1)
    check((yield from js(TEXT_JS)) == first, "a flag changed the question")
    mw.reviewer.toggle_mark_on_current_note()
    yield from pause(1)
    check((yield from js(TEXT_JS)) == first, "a mark changed the question")
    import aqt

    browser = aqt.dialogs.open("Browser", mw)
    yield from pause(1)
    browser.form.tableView.selectRow(0)
    browser.onTogglePreview()
    yield from pause(1.5)
    box = []
    browser._previewer._web.evalWithCallback(TEXT_JS, box.append)
    yield from wait(lambda: box, "preview")
    fronts = [tight(str(n)) for n in mw.col.db.list("select sfld from notes")]
    check(tight(box[0]) in fronts, f"the preview isn't the original: {box[0]!r}")
    browser.close()
    yield from pause(0.5)
    mw.reviewer._showAnswer()
    yield from pause(0.5)
    mw.reviewer._answerCard(3)
    yield from pause(1)
    mw.undo()
    yield from pause(1.5)
    yield from wait(wording, "question after an undo")
    yield from pause(0.5)
    check((yield from js(TEXT_JS)).strip(), "no question after an undo")
    did = mw.col.decks.new_filtered("Cram")
    deck = mw.col.decks.get(did)
    deck["terms"] = [["deck:Default", 100, 0]]
    mw.col.decks.save(deck)
    mw.col.sched.rebuild_filtered_deck(did)
    mw.col.decks.select(did)


def scenario():
    persona = os.environ["ARL_PERSONA"]
    arl = importlib.import_module("anki_review_llm")
    gui_hooks.card_will_show.append(lambda html, card, kind: (kind == "reviewQuestion" and final.update({card.id: html}), html)[1])
    arl.setup.save(arl.ADDON, model=os.environ["ARL_MODEL"], setup_shown=True)
    if arl.setup.window:
        arl.setup.window.close()
    mw.col.set_config("newSpread", 0)
    conf = mw.col.decks.config_dict_for_deck_id(1)
    conf["new"]["perDay"] = 999
    conf["new"]["bury"] = False
    mw.col.decks.update_config(conf)
    notes = add_notes(mw.col, "shared" if persona == "habits" else persona)
    assert notes, f"no notes for {persona}"
    if persona == "habits":
        yield from habits(arl)
    yield from review(arl, notes)
    if persona == "language":
        yield from typed_answer()
    print(f"PERSONA {persona}:", "OK" if not problems else f"{len(problems)} problems")
    assert not problems, "\n".join(problems)
