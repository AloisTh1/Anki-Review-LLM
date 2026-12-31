"""Notes of the most common kinds, to test any Anki add-on.

In a running Anki: `add_notes(col)`, or `add_notes(col, "medical")` for one persona.
As a file to import: `python3 tests/dataset/build.py notes.apkg`, with a Python that has the `anki` package.
"""

import json
import struct
import sys
import tempfile
import wave
import zlib
from pathlib import Path


def png() -> bytes:
    """A 160 x 100 picture with two squares, so image occlusion has something to hide."""
    dark = lambda x, y: 20 <= y < 60 and (20 <= x < 60 or 100 <= x < 140)
    rows = b"".join(b"\0" + bytes(60 if dark(x, y) else 220 for x in range(160)) for y in range(100))
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    head = struct.pack(">IIBBBBB", 160, 100, 8, 0, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


def add_media(col) -> None:
    col.media.write_data("test-picture.png", png())
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder, "test-sound.wav")
        with wave.open(str(path), "wb") as sound:
            sound.setparams((1, 2, 8000, 0, "NONE", ""))
            sound.writeframes(b"\0\0" * 800)
        col.media.add_file(str(path))


def add_notes(col, persona: str = "", deck: int = 1) -> dict:
    """Add the notes and return {note id: its entry in notes.json}."""
    data = json.loads(Path(__file__).with_name("notes.json").read_text(encoding="utf-8"))
    add_media(col)
    col.add_image_occlusion_notetype()
    for spec in data["note_types"]:
        if col.models.by_name(spec["name"]):
            continue
        kind = col.models.new(spec["name"])
        kind["type"] = 1 if spec.get("cloze") else 0
        kind["css"] = spec.get("css", "")
        for name in spec["fields"]:
            col.models.add_field(kind, col.models.new_field(name))
        for name, question, answer in spec["templates"]:
            template = col.models.new_template(name)
            template["qfmt"], template["afmt"] = question, answer
            col.models.add_template(kind, template)
        col.models.add_dict(kind)
    added = {}
    for entry in data["notes"]:
        if persona and entry["persona"] != persona:
            continue
        note = col.new_note(col.models.by_name(entry["type"]))
        for name, value in entry["fields"].items():
            note[name] = value
        note.tags = [f"test::{entry['persona']}", *entry.get("tags", [])]
        col.add_note(note, deck)
        assert note.cards(), f"{entry['id']} makes no card"
        added[note.id] = entry
    return added


if __name__ == "__main__":
    from anki.collection import Collection, DeckIdLimit, ExportAnkiPackageOptions

    with tempfile.TemporaryDirectory() as folder:
        col = Collection(str(Path(folder, "collection.anki2")))
        deck = col.decks.id("Add-on test notes")
        count = len(add_notes(col, deck=deck))
        options = ExportAnkiPackageOptions(with_scheduling=False, with_deck_configs=False, with_media=True, legacy=True)
        col.export_anki_package(out_path=str(Path(sys.argv[1]).resolve()), options=options, limit=DeckIdLimit(deck))
        col.close()
    print(f"{count} notes in {sys.argv[1]}")
