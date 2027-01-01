"""The pointer of RDR-B11 to RDR-B20, the budget of both edited specs and the changelog note of the count (model-free, no workflow named)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from tempergraph.contracts import CheckResult, Criterion, GateSpec
from tempergraph.render.prompt import AttemptContext, _retry_block
from tempergraph.run.checks import normalise
from tempergraph.run.judging import JudgeInputs, ReaderOutcome, render_judge

GATE = GateSpec(criteria=(Criterion(text="file written", id="c-file"),))
MARKER = re.compile(r"⟨… (\d+) chars omitted …⟩")
ROOT = Path(__file__).resolve().parents[1]  # the engine folder
SPECS = ROOT.parents[0] / "docs" / "specs"
CHANGELOG = ROOT / "src" / "tempergraph" / "data" / "changelog" / "0.14.0.json"
WANTED = ["CEV-AC4", "CEV-AC5", "CEV-AC6", "CEV-AC7", "CEV-AC8"]


def _entries() -> list[dict[str, Any]]:
    return json.loads(CHANGELOG.read_text())["entries"]


def test_rdr_b11_names_the_exception_of_rdr_b20_AC_5() -> None:  # AC 5
    text = (SPECS / "gate-readers.spec.md").read_text()
    (block,) = re.findall(r"### RDR-B11 .*?(?=\n### )", text, flags=re.S)
    sentences = [line for line in block.splitlines() if line.startswith("WHEN ")]
    assert len(sentences) == 1
    assert "RDR-B20" in sentences[0]


def test_the_judge_prompt_cuts_evidence_and_reader_results_at_4000_RDR_AC12() -> None:  # RDR-AC12
    check = CheckResult(result="PASS", evidence="e" * 5000)
    readers = tuple(ReaderOutcome(item=k, standing="read", text=k * n) for k, n in (("a", 2000), ("b", 4000), ("c", 6000)))
    text = render_judge(JudgeInputs(gate=GATE, stance="", brief="", request="r", check=check, readers=readers))
    assert MARKER.findall(text) == ["1040", "2040"]  # the evidence's, then the third result's
    assert "a" * 2000 in text and "b" * 4000 in text  # the first two results whole
    assert "c" * 4001 not in text


def test_the_retry_prompt_after_2000_5000_and_15000_characters_of_evidence_CEV_AC8() -> None:  # CEV-AC8
    def marker_numbers(evidence: str) -> list[str]:
        res, _ = normalise(CheckResult(result="FAIL", evidence=evidence))
        block = _retry_block(AttemptContext(template="t", fields={}, retry=True, check_evidence=res.evidence,
                                            check_evidence_omitted=res.evidence_omitted))
        assert evidence in block or MARKER.search(block)  # whole, or cut with a marker
        return MARKER.findall(block)

    assert marker_numbers("a" * 2000) == []
    assert marker_numbers("b" * 5000) == ["3040"]
    assert marker_numbers("c" * 15_000) == ["13040"]


def test_both_edited_specs_stay_within_their_budget_AC_7() -> None:  # AC 7
    for name in ("check-evidence", "gate-readers"):
        raw = (SPECS / f"{name}.spec.md").read_bytes()
        assert len(raw) <= 30_720, f"{name}: {len(raw)} bytes"
        assert len(raw.decode().splitlines()) <= 400, f"{name}: {len(raw.decode().splitlines())} lines"


def test_one_unreleased_changelog_note_names_the_count_criteria_AC_7() -> None:  # AC 7
    entries = _entries()
    named = [e for e in entries if "CEV-AC4" in e.get("proof", [])]
    assert len(named) == 1
    entry = named[0]
    assert entry["id"] == "E0.14.0-18"
    assert sorted(entry["proof"]) == WANTED
    assert "CEV-AC1" not in entry["proof"]
    assert len(entry["note"].split()) <= 25
    assert len({e["id"] for e in entries}) == len(entries)
    (earlier,) = [e for e in entries if e["id"] == "E0.14.0-17"]
    assert sorted(earlier["proof"]) == ["CEV-AC1", "CEV-AC2", "CEV-AC3", "RDR-AC13"]
