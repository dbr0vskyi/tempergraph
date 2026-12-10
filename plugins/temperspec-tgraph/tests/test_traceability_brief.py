"""The code judge's brief, the declared criterion texts and the 0.9.0 change note (TRM, CRT)."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _declared_texts() -> dict[str, str]:
    found: dict[str, str] = {}

    def walk(node: object) -> None:
        if isinstance(node, dict):
            if "id" in node and "text" in node and isinstance(node["id"], str):
                found.setdefault(node["id"], node["text"])
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(json.loads((ROOT / "outcome.json").read_text(encoding="utf-8")))
    return found


def _spec_text(spec: str, criterion: str) -> str:
    text = (ROOT / "docs" / "specs" / spec).read_text(encoding="utf-8")
    match = re.search(rf"^- \[ \] {re.escape(criterion)} (.+)$", text, re.MULTILINE)
    assert match, f"{criterion} not in {spec}"
    return match.group(1).strip()


def test_crt_ac17_brief_asks_the_judge_to_answer_each_lead():  # CRT-AC17, AC 2
    brief = (ROOT / "judges" / "code.md").read_text(encoding="utf-8")
    leads = next(line for line in brief.splitlines() if line.startswith("- Leads and named tests"))
    assert "around the entry" in leads
    assert "flag or no flag" in leads
    assert "no lead found" in leads
    assert "asked nothing" in leads


def test_trm_ac6_declared_texts_equal_the_specs():  # TRM-AC6
    declared = _declared_texts()
    for criterion, spec in (
        ("ts-phs-proof", "phase.spec.md"),
        ("ts-code-proof", "code.spec.md"),
        ("ts-traced", "overview.spec.md"),
    ):
        assert declared[criterion] == _spec_text(spec, criterion)


def test_trm_ac6_change_note_holds_an_entry_that_proves_it():
    note = json.loads((ROOT / "changes" / "0.9.0.json").read_text(encoding="utf-8"))
    entries = [e for e in note["entries"] if "TRM-AC6" in e["proof"]]
    assert entries
    assert any(e["line"] in note["release"]["highlights"] for e in entries)
