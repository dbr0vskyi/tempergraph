"""Task i134, AC 5: the package's version is a minor step over the released 0.6.0 and its change notes carry one
entry that names the discovery preview (the merge folded the run's own version into the unreleased 0.7.0)."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _key(version: str) -> tuple[int, ...]:
    return tuple(int(p) for p in version.split("."))


def test_the_version_is_a_minor_rise_with_one_change_note_entry_for_the_preview() -> None:
    # AC 5
    version = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    newest = max((p for p in (ROOT / "changes").glob("*.json")), key=lambda p: _key(p.stem))
    note = json.loads(newest.read_text(encoding="utf-8"))
    assert note["version"] == version == newest.stem
    preview = json.loads((ROOT / "changes" / "0.7.0.json").read_text(encoding="utf-8"))  # the version that added it
    assert sum("ts-dis-preview" in e["note"] for e in preview["entries"]) == 1
    assert _key(version)[0] == 0 and _key(version)[1] > 6
