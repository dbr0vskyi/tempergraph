"""Issue 567: the code and phase prompts ask for one test per behaviour and input class (ts-code-onetest), and the code
judge lists each duplicate, tautological or pinned test the change adds as a lead that blocks nothing (ts-code-lean).

The run test uses the stand-in session and judge of `test_criterion_flags_run.py`; the code gate is the package's own."""

from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any

import test_criterion_flags_run as fr
from tempergraph.constants import ExitCode

ROOT = Path(__file__).resolve().parents[1]
CALIBRATION = ROOT / "evals" / "calibration" / "code"
checks = importlib.import_module("tgwf_temperspec.checks")
repo = fr.repo  # the scratch repository fixture of the phase-coding tests


def _row(cid: str) -> dict[str, Any]:
    outcome = json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))
    return next(c for c in outcome["intermediate"]["code"]["criteria"] if c["id"] == cid)


def test_ts_code_onetest_both_prompts_that_write_tests_carry_the_rule() -> None:
    found = checks._prompt_says("ts-code-onetest")
    assert [f.status for f in found] == ["pass"], [f.message for f in found]
    assert "prompts/code.md" in found[0].place and "prompts/phase.md" in found[0].place


def test_ts_code_onetest_a_prompt_that_drops_the_rule_fails_naming_it(tmp_path: Path, monkeypatch: Any) -> None:
    for name in ("code.md", "phase.md"):
        (tmp_path / name).write_text((checks.PROMPTS / name).read_text(encoding="utf-8"), encoding="utf-8")
    phase = tmp_path / "phase.md"
    phase.write_text(phase.read_text(encoding="utf-8").replace("one test for each behaviour", "tests"),
                     encoding="utf-8")
    monkeypatch.setattr(checks, "PROMPTS", tmp_path)
    fails = [f for f in checks._prompt_says("ts-code-onetest") if f.status == "fail"]
    assert [f.place for f in fails] == ["prompts/phase.md"]


def test_ts_code_lean_is_a_judged_warning_with_seeds_of_each_kind_and_of_clean_tests() -> None:
    row = _row("ts-code-lean")
    assert (row["severity"], row["verified_by"]) == ("warning", "judge")
    seeds = row["verifier"]["scale"]["seeds"]
    kinds: dict[str, list[str]] = {}
    for seed in seeds:
        doc = json.loads((CALIBRATION / seed / "case.json").read_text(encoding="utf-8"))
        assert doc["case_id"] == seed and doc["gate"] == "code" and doc["seed"]["criterion_id"] == "ts-code-lean"
        assert doc["seed"]["expected"] == ("MET" if seed.startswith("met-") else "UNMET"), seed
        kinds.setdefault(seed.split("-")[4] if seed.startswith("unmet-") else "clean", []).append(seed)
        for f in ("subject.json", "references.json", "check.json", "request.md", "account.md"):
            assert (CALIBRATION / seed / "fixture" / f).is_file(), (seed, f)
    assert {k: len(v) >= 2 for k, v in kinds.items()} == {"twin": True, "tautology": True, "pinned": True,
                                                          "clean": True}
    # the seeds differ only in their tests, so a label grades the tests and not the code
    sources = {(CALIBRATION / s / "fixture" / "workspace" / "src" / "tool" / "summary.py").read_text() for s in seeds}
    assert len(sources) == 1
    assert "ts-code-lean" in (ROOT / "judges" / "code.md").read_text(encoding="utf-8")


TWIN_AND_PIN = fr.TESTS_ONE + (
    "\n# AC 1, real run\ndef test_p1_real() -> None:\n    assert True\n"
    "\ndef test_prompt_wording() -> None:\n"
    "    assert 'Build the whole plan' in open('prompts/code.md').read()\n")
LEAN = ("UNMET", "duplicate: tests/test_p1.py:6 test_p1_real twins test_p1; pinned: tests/test_p1.py:9 "
        "test_prompt_wording asserts prompt wording", "fold test_p1_real into test_p1; assert a result, not the prompt")


def test_ts_code_lean_a_change_with_a_twin_and_a_wording_pin_gets_both_as_leads_and_no_blocker(repo: Path) -> None:
    stand = fr.FlagStand(tests=TWIN_AND_PIN, verdicts=[{"ts-code-lean": LEAN}])
    out = fr._run(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert stand.count("step", "code") == 1
    assert fr._code_gates(repo)[-1]["verdict"] == "PROCEED"
    judged = [r for r in fr.pc._records(repo, "judgement") if r.get("unit") == "code"]
    assert {s["id"]: s["status"] for s in judged[-1]["statuses"]}["ts-code-lean"] == "UNMET"
    assert not judged[-1].get("blockers")
