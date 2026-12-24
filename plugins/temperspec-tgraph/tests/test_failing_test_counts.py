"""The counts a check keeps for a failed command, and the tests the outcome check names as failed once and passed
once (FTC-B13, FTC-B14), on the stand-in runner of `test_failing_test_second_run.py`."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import test_code_base as tcb
import test_failing_test_second_run as sr
from tempergraph.run.checks import run_check

_env = sr._env
checks = tcb.checks


def counted(facts: dict[str, str]) -> list[str]:
    """The entries of the `failing-tests-<n>` facts."""
    return [e for k, v in facts.items() if k.startswith("failing-tests-") for e in v.split("; ")]


def outcome(root: Path, base: str) -> Any:
    ctx = tcb._ctx(root, base)
    ctx.unit = "outcome"
    return checks.outcome_check(ctx)


def change(root: Path, **files: str) -> None:
    for name, body in files.items():
        (root / f"{name}.txt").write_text(body, encoding="utf-8")
    tcb._git(root, "commit", "-q", "-am", "later")


def test_ftc_ac12_the_facts_give_the_counts_and_no_test_name(tmp_path: Path) -> None:
    # FTC-AC12, VCG-B5, AC 8: 3 failing, 1 passes the second run, 1 of the other 2 fails at the base
    res = sr.gate(tmp_path, ["alpha", "bravo", "charlie"], flaky=["alpha"], base=["bravo"])
    assert counted(res.facts) == [f"failed=3 passed_again=1 base=1 {sr.CMD}"], res.facts
    assert not any(n in v for v in res.facts.values() for n in ("alpha", "bravo", "charlie"))
    tally = (tmp_path / "repo" / ".tempergraph" / "verification" / "tally.json").read_text(encoding="utf-8")
    assert json.loads(tally)["rows"] and not any(n in tally for n in ("alpha", "bravo", "charlie"))


def test_ftc_ac12_a_recorded_command_holds_its_counts_in_the_record(tmp_path: Path) -> None:
    # FTC-AC12, AC 8
    res = sr.gate(tmp_path, ["alpha", "bravo"], flaky=["alpha"], base=["bravo"])
    assert res.environmental, res.evidence
    assert res.facts["base-names-1"].split()[-1] == "counts=2/1/1" and counted(res.facts) == [], res.facts


@pytest.mark.parametrize("kw, want", [
    ({"flaky": ["alpha"]}, ["failed=1 passed_again=1 base=none python runner.py"]),  # all pass: nothing compared
    ({"entry": None}, []),  # no declared reading
], ids=["passed-again", "no-reading"])
def test_ftc_ac12_counts_where_no_base_run_judged(tmp_path: Path, kw: dict[str, Any], want: list[str]) -> None:
    # FTC-AC12, AC 8
    res = sr.gate(tmp_path, ["alpha"], **kw)
    assert counted(res.facts) == want and not any("counts=" in v for v in res.facts.values()), res.facts


def test_ftc_ac12_a_preview_keeps_no_counts(tmp_path: Path) -> None:
    # FTC-AC12, AC 8
    root, base = sr.repository(tmp_path, ["alpha"])
    ctx = tcb._ctx(root, base)
    ctx.preview = True
    res, _ = run_check(tcb.GATE, ctx)
    assert counted(res.facts) == [] and not any("counts=" in v for v in res.facts.values()), res.facts


def test_ftc_ac12_ten_records_keep_their_counts_within_twenty_facts() -> None:
    # FTC-AC12, AC 8: twelve environmental commands; the two without a record are counted in entries
    found = [checks._Environmental(status="fail", criterion="ts-code-verify", place=f"cmd{i}", message="m",
                                   record=f"d{i} 1 s{i} cmd{i}", answered="aaaaaa", counts="2/0/2")
             for i in range(12)]
    res = type("Res", (), {"environmental": True})()
    ctx = type("Ctx", (), {"preview": False})()
    facts = {**checks._base_facts(ctx, res, found), **checks._count_facts(ctx, res, found)}
    assert list(facts)[:20] == [k for k in facts if k.startswith("base-")], facts  # the records come first
    assert facts["base-names-10"] == "aaaaaa counts=2/0/2"
    assert counted(facts) == ["failed=2 passed_again=0 base=2 cmd10", "failed=2 passed_again=0 base=2 cmd11"]
    assert all(len(v) <= 200 for v in facts.values())


@pytest.mark.parametrize("failing", [["alpha"], [f"zq{i}" for i in range(7)]], ids=["one", "seven"])
def test_ftc_ac13_the_outcome_check_names_the_code_gates_passed_again_tests(tmp_path: Path,
                                                                            failing: list[str]) -> None:
    # FTC-AC13, AC 3, AC 9: the outcome check's own runs pass
    root, base = sr.repository(tmp_path, failing, flaky=failing)
    run_check(tcb.GATE, tcb._ctx(root, base))
    change(root, failing="")
    res = outcome(root, base)
    line = next(ln for ln in res.evidence.splitlines() if "failed once and passed once" in ln)
    assert [n for n in failing if n in line] == failing[:5], res.evidence
    assert ("and 2 others" in line) == (len(failing) == 7), line


def test_ftc_ac13_a_run_where_every_command_passed_first_names_none(tmp_path: Path) -> None:
    # FTC-AC13
    root, base = sr.repository(tmp_path, [])
    run_check(tcb.GATE, tcb._ctx(root, base))
    res = outcome(root, base)
    assert "failed once and passed once" not in res.evidence, res.evidence
