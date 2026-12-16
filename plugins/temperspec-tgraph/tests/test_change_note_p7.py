"""The 0.9.1 change note names the criteria of the p7 change (PTB-AC4)."""

import json
from pathlib import Path

NOTE = Path(__file__).resolve().parents[1] / "changes" / "0.9.1.json"
IDS = {"PTB-AC4", "JRD-AC20", "JRD-AC21", "RCM-AC18", "VFL-AC8", "VFL-AC9"}


def test_ptb_ac4_change_note_names_the_new_criteria() -> None:
    entries = json.loads(NOTE.read_text(encoding="utf-8"))["entries"]
    found = [e for e in entries if set(e.get("proof", [])) >= IDS]
    assert len(found) == 1
    entry = found[0]
    assert entry["kind"] == "behaviour"
    assert len(entry["line"].split()) <= 25
    assert all(e["kind"] != "added" for e in entries)
