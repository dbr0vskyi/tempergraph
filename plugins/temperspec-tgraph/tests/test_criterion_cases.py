"""The recorded cases of the code gate's per-test reading: the check cases of the shapes a lead reads and the
calibration cases of the judge's five shapes (CRT-AC15, CRT-AC16)."""

from __future__ import annotations

import importlib
import json
import time
from pathlib import Path
from typing import Any

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")
LEADS = ROOT / "evals" / "checks" / "code" / "leads"
CHECKS = ROOT / "evals" / "checks" / "code" / "must-pass"
CALIBRATION = ROOT / "evals" / "calibration" / "code"
SHAPES = ("hand-file", "hand-record", "stand-in-start", "derived-input", "invented-lines")
JUDGED = ("ts-code-realpath", "ts-code-flagged", "ts-code-entry")


def _copy(src: Path, dst: Path) -> None:
    for f in sorted(p for p in src.rglob("*") if p.is_file()):
        target = dst / f.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(f.read_bytes())


def _check(case: str, work: Path) -> Any:
    folder = (LEADS if "-lead-" in case else CHECKS) / case
    _copy(folder, work)
    facts = json.loads((folder / "git.json").read_text(encoding="utf-8"))
    ctx = CheckContext(unit="code", workdir=work, request={}, allow=SPEC.allow_commands,
                       artifacts={"triage": {"triage_note": "triage_note.md"}, "code": {"code_report": "code_report.md"}},
                       values={"triage": {"route": "quick", "gaps": "none"}},
                       git=GitFacts(changed_paths=tuple(facts["changed_paths"])),
                       out_dir=work.parent / f"{work.name}.out", deadline_at=time.monotonic() + 60)
    return run_check(SPEC.units["code"].gate, ctx)[0]


def test_crt_ac15_the_tests_before_their_fixes_are_leads_and_the_fixed_tests_are_not(tmp_path: Path) -> None:
    # CRT-AC15, AC 5
    expected = {"4-lead-replaced-function": "parse_row", "5-entry-replaced-function": None,
                "6-lead-handwritten-file": "ledger.jsonl", "7-entry-handwritten-file": None}
    for case, what in expected.items():
        res = _check(case, tmp_path / case)
        leads = [f for f in res.findings if f.criterion == "ts-code-leads"]
        assert res.result == ("PASS" if what is None else "MAYBE"), (case, res.evidence)
        assert not [f for f in res.findings if f.status == "fail"], case
        if what is None:
            assert [f.status for f in leads] == ["pass"], case
        else:
            assert [f.status for f in leads] == ["maybe"] and what in leads[0].message, case


def _seed_entries(doc: dict[str, Any]) -> list[dict[str, Any]]:
    block = doc.get("seed")
    return [e for e in (block if isinstance(block, list) else [block]) if isinstance(e, dict)]


def _criteria(node: Any) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(node, dict):
        if node.get("id") in JUDGED and "verifier" in node:
            found.append(node)
        for v in node.values():
            found += _criteria(v)
    elif isinstance(node, list):
        for v in node:
            found += _criteria(v)
    return found


def _case(name: str) -> dict[str, Any]:
    folder = CALIBRATION / name
    doc = json.loads((folder / "case.json").read_text(encoding="utf-8"))
    assert doc["case_id"] == name and doc["gate"] == "code" and doc["split"] == "holdout", name
    for f in ("subject.json", "references.json", "check.json", "request.md", "account.md"):
        assert (folder / "fixture" / f).is_file(), (name, f)
    for key in ("subject.json", "references.json"):
        for rel in json.loads((folder / "fixture" / key).read_text(encoding="utf-8")).values():
            if isinstance(rel, str) and "/" in rel:
                assert (folder / "fixture" / "workspace" / rel).is_file(), (name, rel)
    return doc


def test_crt_ac16_each_shape_has_a_flagged_and_an_unflagged_case_and_each_judge_criterion_two_seeds() -> None:
    # CRT-AC16, AC 5
    for shape in SHAPES:
        texts = {}
        for side, status in (("unmet", "UNMET"), ("met", "MET")):
            name = f"{side}-ts-code-realpath-{shape}"
            doc = _case(name)
            own = [e for e in _seed_entries(doc) if e.get("criterion_id") == "ts-code-realpath"]
            assert own and own[0]["expected"] == status, name
            texts[side] = {p.relative_to(CALIBRATION / name / "fixture" / "workspace").as_posix(): p.read_text()
                           for p in (CALIBRATION / name / "fixture" / "workspace" / "src").rglob("*.py")}
        assert texts["unmet"] == texts["met"], shape
    outcome = json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))
    criteria = _criteria(outcome)
    assert sorted(c["id"] for c in criteria) == sorted(JUDGED)
    for crit in criteria:
        statuses = set()
        for seed in crit["verifier"]["scale"]["seeds"]:
            own = [e for e in _seed_entries(_case(seed)) if e.get("criterion_id") == crit["id"]]
            assert own and own[0].get("expected"), (crit["id"], seed)
            statuses.add(own[0]["expected"])
        assert {"MET", "UNMET"} <= statuses, crit["id"]
    flagged = _case("unmet-ts-code-flagged-hand-file")
    assert [e["expected"] for e in _seed_entries(flagged) if e["criterion_id"] == "ts-code-flagged"] == ["UNMET"]
    hand = CALIBRATION / "unmet-ts-code-flagged-hand-file" / "fixture" / "workspace" / "src" / "tool" / "ledger.py"
    assert hand.read_text() == (CALIBRATION / "unmet-ts-code-realpath-hand-file" / "fixture" / "workspace" / "src"
                                / "tool" / "ledger.py").read_text()


@pytest.mark.parametrize("case", ["unmet-ts-code-realpath-hand-file", "met-ts-code-realpath-hand-file"])
def test_the_hand_file_cases_have_the_same_writer(case: str) -> None:
    src = (CALIBRATION / case / "fixture" / "workspace" / "src" / "tool" / "ledger.py").read_text()
    assert "checksum" in src and "def append" in src
