"""Issue 591, in stand-in runs of the loaded package: a `proceed` answer to an environmental result by names stands at a
later gate only for the failing names inside the set it was given for (FTC-B6, ts-code-signature, ts-code-answered).

Each test drives a real run through `start`, answers the code gate's pause with `proceed` and lets the review session
change the names the runner prints before the outcome gate. Each test fails at the base commit of this change: the
record there holds a signature of the output's last lines and no set of names, so the outcome gate's pass or pause
follows that signature and not the names."""

from __future__ import annotations

import importlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

import pytest
import test_base_failures_run as bfr
import test_code_base as tcb
import test_failing_test_comparison_run as ftc
import test_failing_test_second_run as sr
import test_outcome_pause_run as opr
from tempergraph.constants import ExitCode
from tempergraph.run.checks import run_check
from tempergraph.run.runner import RunSettings, resume, start

checks = importlib.import_module("tgwf_temperspec.checks")
repo = opr.repo  # the scratch repository fixture of the outcome pause runs


@pytest.fixture(autouse=True)
def _env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("PATH", f"{Path(sys.executable).parent}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join(p for p in sys.path if p))
    monkeypatch.setenv(ftc.EXEC_RECORD, str(tmp_path / "gate-results.jsonl"))
    monkeypatch.setenv(sr.LOG, str(tmp_path / "starts.jsonl"))


def answered_run(root: Path, tmp_path: Path, base: list[str], gate: list[str], later: list[str]) -> Any:
    """Run to the code gate's pause on `gate`, answer `proceed`, and let the review session print `later`."""
    ftc.base_commit(root, ftc.files(base, 1), ftc.NAMES)
    stand = ftc.Stand(root, ftc.COMMAND, ftc.files(gate, 1), later=ftc.files(later, 1))
    registry = opr._registry(stand)
    first = start(ftc._spec(), opr.TASK, {"request": "x"}, root, registry, opr._settings())
    assert first.exit_code is ExitCode.PAUSED and (first.payload or {}).get("unit") == "code", first.message
    settings = RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single"})
    return resume(ftc._spec(), opr.TASK, root, registry, decision="proceed", settings=settings)


def code_facts(tmp_path: Path) -> dict[str, str]:
    rows = [json.loads(ln) for ln in (tmp_path / "gate-results.jsonl").read_text(encoding="utf-8").splitlines()]
    return dict(rows[0]["facts"])


def test_ftc_ac6_a_later_gate_with_names_inside_the_answered_set_passes(repo: Path, tmp_path: Path) -> None:
    # FTC-AC6: the answer was given for a and b; only a fails later
    out = answered_run(repo, tmp_path, ["a", "b", "c"], ["a", "b"], ["a"])
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert [p["unit"] for p in bfr._pauses(repo)] == ["code"]
    outcome = opr._rows(repo, "check")
    assert outcome and "`base-failure-1`" in str(outcome[-1]["evidence"]), outcome


def test_ftc_ac6_a_later_name_outside_the_answered_set_pauses_again(repo: Path, tmp_path: Path) -> None:
    # FTC-AC6, AC 3 of the task, must-fail: b also fails at the base but was not in the set; the last line of the output equals the one
    # of the gate's run, so a signature of the last lines would let it through
    out = answered_run(repo, tmp_path, ["a", "b"], ["a"], ["b", "a"])
    assert out.exit_code is ExitCode.PAUSED and (out.payload or {}).get("unit") == "outcome", out.message
    assert [p["unit"] for p in bfr._pauses(repo)] == ["code", "outcome"]


def test_ftc_ac6_a_set_too_large_for_the_record_gets_no_companion_and_the_later_gate_pauses(
        repo: Path, tmp_path: Path) -> None:
    # FTC-AC6: 26 names do not fit the record, which then holds the counts and no digest of a name
    many = [f"t{i}" for i in range(26)]
    out = answered_run(repo, tmp_path, many, many, many[::-1])
    assert out.exit_code is ExitCode.PAUSED and (out.payload or {}).get("unit") == "outcome", out.message
    assert code_facts(tmp_path)["base-names-1"] == "counts=26/0/26"


def test_ftc_ac6_the_record_holds_at_most_25_names_of_six_hex_digits(repo: Path, tmp_path: Path) -> None:
    # FTC-AC6
    names = [f"t{i}" for i in range(25)]
    answered_run(repo, tmp_path, names, names, names)
    facts = code_facts(tmp_path)
    *held, counts = facts["base-names-1"].split()
    assert len(held) == 25 and all(re.fullmatch(r"[0-9a-f]{6}", d) for d in held), held
    assert counts == "counts=25/0/25"
    assert all(len(v) <= 200 for v in facts.values())


def test_ftc_ac6_the_record_holds_only_the_tests_that_stayed_failing(tmp_path: Path) -> None:
    # FTC-AC6: `alpha` passes the second run at the code gate, so the answer was not given for it
    root, base = sr.repository(tmp_path, ["alpha", "bravo"], flaky=["alpha"], base=["alpha", "bravo"])
    res, _ = run_check(tcb.GATE, tcb._ctx(root, base))
    assert res.environmental, res.evidence
    (root / "flaky.txt").write_text("", encoding="utf-8")  # at the later gate `alpha` stays failing too
    tcb._git(root, "commit", "-q", "-am", "later")
    ctx = tcb._ctx(root, base)
    ctx.unit, ctx.facts = "outcome", {"code": res.facts}
    later = checks.outcome_check(ctx)
    assert later.environmental and "fail" in {f.status for f in later.findings if f.criterion == "ts-verify"}, (
        later.evidence)


def test_ftc_ac6_the_facts_hold_at_most_ten_commands(repo: Path) -> None:
    # FTC-AC6: twelve environmental commands, the engine keeps 20 facts
    found = [checks._Environmental(status="fail", criterion="ts-code-verify", place=f"c{i}", message="m",
                                   record=f"d{i} 1 s{i} cmd{i}", answered="aaaaaa bbbbbb") for i in range(12)]
    res = type("Res", (), {"environmental": True})()
    ctx = type("Ctx", (), {"preview": False})()
    facts = checks._base_facts(ctx, res, found)
    assert len(facts) <= 20 and {k for k in facts if k.startswith("base-failure-")} == {
        f"base-failure-{n}" for n in range(1, 11)}
    assert facts["base-names-10"] == "aaaaaa bbbbbb" and "base-names-11" not in facts
