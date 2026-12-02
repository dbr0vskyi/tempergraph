"""The four gate criteria sit in `outcome.json` with the spec text, the specs stay in budget and the second run's
files are untouched (task i307a, AC 12; AC 7 and AC 10 only as a boundary)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]

GATES = (
    ("ts-tri-architectural", "triage", "triage.spec.md", "triage_check"),
    ("ts-tri-conflict", "triage", "triage.spec.md", "triage_check"),
    ("ts-dis-architectural", "discovery", "discovery.spec.md", "discovery_check"),
    ("ts-dis-conflict", "discovery", "discovery.spec.md", "discovery_check"),
)
CHANGED_SPECS = ("architectural-behaviours", "package-neutrality", "capability-list", "owner-questions",
                 "conversation", "triage", "discovery", "overview")


def _spec_line_text(spec: str, cid: str) -> str:
    for line in (ROOT / "docs" / "specs" / spec).read_text(encoding="utf-8").splitlines():
        m = re.match(rf"^- \[[ x]\] {re.escape(cid)} (.*)$", line)
        if m:
            return m.group(1)
    raise AssertionError(f"{cid} has no line in {spec}")


def _criteria(node: Any, group: str = "") -> list[tuple[str, dict[str, Any]]]:
    found: list[tuple[str, dict[str, Any]]] = []
    if isinstance(node, dict):
        if "id" in node and "text" in node and "verified_by" in node:
            found.append((group, node))
        for key, v in node.items():
            found += _criteria(v, key if isinstance(v, dict) and "criteria" in v else group)
    elif isinstance(node, list):
        for v in node:
            found += _criteria(v, group)
    return found


def _outcome() -> dict[str, Any]:
    return json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))


def test_outcome_holds_each_gate_criterion_once_with_the_spec_text() -> None:  # AC 12, ts-tri-architectural and kin
    found = _criteria(_outcome())
    for cid, _group, spec, verifier in GATES:
        rows = [c for _, c in found if c["id"] == cid]
        assert len(rows) == 1, cid
        row = rows[0]
        assert row["verified_by"] == "check" and row["verifier"]["check"].endswith(f":{verifier}"), cid
        assert row["text"] == _spec_line_text(spec, cid), cid


def test_each_gate_criterion_sits_in_its_unit_group() -> None:  # AC 12
    text = (ROOT / "outcome.json").read_text(encoding="utf-8")
    data = _outcome()

    def groups(node: Any, path: tuple[str, ...] = ()) -> dict[str, tuple[str, ...]]:
        out: dict[str, tuple[str, ...]] = {}
        if isinstance(node, dict):
            if "id" in node and "verified_by" in node:
                out[node["id"]] = path
            for k, v in node.items():
                out.update(groups(v, path + (k,)))
        elif isinstance(node, list):
            for v in node:
                out.update(groups(v, path))
        return out

    where = groups(data)
    for cid, group, _spec, _verifier in GATES:
        assert group in where[cid], cid
    assert text.count('"id": "ts-tri-conflict"') == 1


def test_the_revision_is_not_raised_by_this_run() -> None:  # AC 12
    data = _outcome()
    assert data["revision"] == data["revisions"][-1]["revision"]


def test_every_spec_the_run_wrote_stays_in_budget() -> None:  # AC 12
    for name in CHANGED_SPECS:
        path = ROOT / "docs" / "specs" / f"{name}.spec.md"
        raw = path.read_bytes()
        assert len(raw.splitlines()) <= 400, name
        assert len(raw) <= 30720, name


def test_every_test_file_the_run_adds_names_a_criterion_id() -> None:  # AC 12
    ids = re.compile(r"\b(?:ABH|PNT|CAPL)-AC\d+\b|\bAC \d+\b")
    for name in ("test_architectural_mark.py", "test_architectural_triage.py", "test_architectural_discovery.py",
                 "test_architectural_outcome.py", "test_architectural_replay.py", "test_package_neutrality.py"):
        assert ids.search((ROOT / "tests" / name).read_text(encoding="utf-8")), name


def test_the_second_runs_files_hold_no_architectural_word() -> None:  # AC 7, AC 10 (the boundary only)
    for rel in ("prompts/independent_review.md", "docs/specs/independent-review.spec.md"):
        assert "architectural" not in (ROOT / rel).read_text(encoding="utf-8").lower(), rel
    contributing = (REPO / "CONTRIBUTING.md").read_text(encoding="utf-8")
    assert not re.search(r"^#+\s*Proposed design", contributing, re.M | re.I)
