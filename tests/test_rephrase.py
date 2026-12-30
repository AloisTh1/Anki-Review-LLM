"""Run: python3 tests/test_rephrase.py"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import rephrase  # noqa: E402

CLOZE = 'La <b>mitochondrie</b> produit de l\'<span class="cloze" data-cloze="ATP">[...]</span> \\(x^2\\).'

masked, tokens = rephrase.mask(CLOZE)
assert "ATP" not in masked and "<" not in masked and masked.count("⟦") == 6, masked
ok = "Sous forme ⟦0⟧mitochondrie⟦1⟧ de ⟦2⟧⟦3⟧⟦4⟧ ⟦5⟧, quoi ?"
assert rephrase.unmask(masked, ok, tokens).startswith("Sous forme <b>mitochondrie</b>")
assert rephrase.unmask(masked, "```\n" + ok + "\n```", tokens) is not None
assert rephrase.unmask(masked, masked, tokens) is None  # unchanged
assert rephrase.unmask(masked, ok.replace("⟦5⟧", ""), tokens) is None  # dropped MathJax
assert rephrase.unmask(masked, ok.replace("⟦0⟧mitochondrie⟦1⟧", "⟦1⟧mitochondrie⟦0⟧"), tokens) is None
assert rephrase.unmask(masked, ok + "<script>x</script>", tokens) is None  # new HTML
assert rephrase.unmask(masked, "", tokens) is None

assert rephrase.split_style("<style>.c{}</style><b>Q</b>") == ("<style>.c{}</style>", "<b>Q</b>")
assert rephrase.split_style("Q") == ("", "Q")
assert not rephrase.has_words('<img src="a.png"> [sound:x.mp3]')
assert rephrase.has_words("Capitale de l'Australie ?")

with tempfile.TemporaryDirectory() as d:
    c = rephrase.Cache(os.path.join(d, "sub", "c.db"))
    assert c.get(1, "h") is None
    c.put(1, "h", "A")
    c.put(1, "h", "B")
    assert c.get(1, "h") == "B" and c.get(1, "other") is None  # edited note -> stale wording ignored
    c.reject(1, "B")
    assert c.get(1, "h") is None and c.is_rejected(1, "B") and not c.is_rejected(2, "B")

assert rephrase.plain("<style>.a{}</style><b>5 &lt; 6</b><br>x<script>y()</script>") == "5 < 6 x"
assert rephrase.parse_verdict("PARTIAL: Missing the date.") == ("partial", "Missing the date.")
assert rephrase.parse_verdict("**Correct** - yes") == ("correct", "yes")
assert rephrase.parse_verdict("Correctly put") == ("", "Correctly put")

# Image Occlusion: the template's script must stay one opaque token, not text the model can move.
IO = '<div>[Deck::Tags]</div><div id="h">Organes</div><script>aFade=50;var mask=1;</script>'
masked, tokens = rephrase.mask(IO)
assert "aFade" not in masked and tokens[-1].startswith("<script>"), masked
DATE = '<div>[Deck::Tags]</div><br><div class="answerdiv"><span class="qa">Q. </span>ca. 7th century</div>'
assert not rephrase.has_words(DATE)
assert '<span class="qa">Q. </span>' in rephrase.mask(DATE)[1]
print("TESTS OK")
