"""The plan criteria of `outcome.json`, the plan spec's section 6 and 7 rows and the plan judge's brief stay as they are."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def _find(node: Any, key: str, value: str) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(node, dict):
        if node.get(key) == value:
            found.append(node)
        for child in node.values():
            found += _find(child, key, value)
    elif isinstance(node, list):
        for child in node:
            found += _find(child, key, value)
    return found


def _section(text: str, start: str, end: str | None) -> str:
    tail = text.split(start, 1)[1]
    return tail.split(end, 1)[0] if end else tail


def test_the_ts_plan_criteria_read_as_the_specs_section_6_rows() -> None:  # AC 6
    spec = (ROOT / "docs" / "specs" / "plan.spec.md").read_text(encoding="utf-8")
    rows = re.findall(r"^- \[ \] (ts-plan-[a-z]+) (.*)$", _section(spec, "## 6. Acceptance criteria", "## 7. Package facts"),
                      re.MULTILINE)
    assert len(rows) == 11, rows
    outcome = json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))
    for cid, text in rows:
        found = _find(outcome, "id", cid)
        assert len(found) == 1, cid
        assert found[0]["text"] == text, cid
    facts = _section(spec, "## 7. Package facts", None)
    assert "ts-plan-reading" in facts


def test_the_plan_judge_brief_keeps_its_lines() -> None:  # AC 6
    brief = " ".join((ROOT / "judges" / "plan.md").read_text(encoding="utf-8").split())
    assert ("The verification list's tests (`ts-plan-pins`) and the spec budget (`ts-plan-budget`) are checked before "
            "you; take them as given.") in brief
    assert "name the discovery output as the place of the defect, so the run goes back there" in brief
    assert "the complexity and the commit are checked before you and are given as check findings" in brief
