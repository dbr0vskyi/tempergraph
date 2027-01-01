"""The change notes of the unreleased version hold one note for the value-handling change."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_rlf_ac9_ac10_change_note_of_the_value_change() -> None:  # RLF-AC9, AC 10
    changes = json.loads((ROOT / "changes" / "0.11.0.json").read_text(encoding="utf-8"))
    notes = [e for e in changes["entries"] if e["id"] == "E0.11.0-22"]
    assert len(notes) == 1
    note = notes[0]
    assert note["audience"] == "operator"
    assert 0 < len(note["line"].split()) <= 25
    assert len(note["line"]) <= 200
    assert {"DVH-AC1", "RLF-AC1", "EXT-AC1"} <= set(note["proof"])
