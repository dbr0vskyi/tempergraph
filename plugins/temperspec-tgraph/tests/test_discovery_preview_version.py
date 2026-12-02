"""Task i134, AC 5: the package's version is raised by a minor step over 0.7.0 and its newest change note carries one
entry that names the discovery preview."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _key(version: str) -> tuple[int, ...]:
    return tuple(int(p) for p in version.split("."))


def test_the_version_is_a_minor_rise_with_one_change_note_for_the_preview() -> None:
    # AC 5
    version = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    newest = max((p for p in (ROOT / "changes").glob("*.json")), key=lambda p: _key(p.stem))
    note = json.loads(newest.read_text(encoding="utf-8"))
    assert note["version"] == version == newest.stem
    assert len(note["entries"]) == 1 and "ts-dis-preview" in note["entries"][0]["note"]
    assert _key(version)[:2] == (0, 8) or (_key(version)[0] == 0 and _key(version)[1] > 7)
