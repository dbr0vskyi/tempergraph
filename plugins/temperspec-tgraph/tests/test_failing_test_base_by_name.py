"""A test that failed twice is run alone at the base commit (FTC-B1, FTC-B2, FTC-B11, FTC-B12), on the stand-in
runner of `test_failing_test_second_run.py`."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import test_code_base as tcb
import test_failing_test_second_run as sr
from tempergraph.run.checks import run_check

_env = sr._env


def base_names(tmp_path: Path) -> list[list[str]]:
    return [names for side, names in sr.starts(tmp_path) if side == "base"]


def test_ftc_ac10_each_test_that_failed_twice_is_run_alone_at_the_base(tmp_path: Path) -> None:
    # FTC-AC10, FTC-AC1, FTC-AC5, AC 4, AC 9: a command and test ids as long as a repository's own, so a clip shows
    names = [f"plugins/temperspec-tgraph/tests/test_failing_test_base_by_name.py::test_that_fails_twice_{n}"
             for n in ("alpha", "bravo")]
    res = sr.gate(tmp_path, names, base=names, command=sr.LONG_CMD)
    assert sorted(base_names(tmp_path)) == [[n] for n in names], sr.starts(tmp_path)
    assert res.environmental, res.evidence
    assert (f"`{sr.LONG_CMD[:60]}`: failing at the gate: {names[0]}, {names[1]}; each fails at the base commit"
            in res.evidence.splitlines()), res.evidence


@pytest.mark.parametrize("at_base, named", [
    ([], [0, 1, 2, 3, 4]),  # no test fails alone at the base
    ([0, 1], [2, 3, 4, 5, 6]),  # 2 of the 7 do
], ids=["none", "two"])
def test_ftc_ac3_seven_failures_run_alone_name_five_and_count_two(
        tmp_path: Path, at_base: list[int], named: list[int]) -> None:
    # FTC-AC3, AC 1: the names that do not fail at the base, the count of the others and no other line of the output
    seven = [f"zq{i}" for i in range(7)]
    res = sr.gate(tmp_path, seven, base=[seven[i] for i in at_base], base_tests=seven,
                  extra={"extra.txt": "AssertionError: SECRETTEXT"})
    assert sorted(base_names(tmp_path)) == [[n] for n in seven], sr.starts(tmp_path)
    assert not res.environmental and "fail" in sr.verdicts(res), res.evidence
    line = next(ln for ln in res.evidence.splitlines() if "failing at the gate:" in ln)
    assert [n for n in seven if n in line] == [seven[i] for i in named] and "and 2 others" in line, res.evidence
    assert "SECRETTEXT" not in res.evidence, res.evidence


def test_ftc_ac10_a_test_the_base_does_not_hold_fails_the_check(tmp_path: Path) -> None:
    # FTC-AC10, AC 4
    res = sr.gate(tmp_path, ["added"], base_tests=[])
    assert not res.environmental and "fail" in sr.verdicts(res), res.evidence
    assert "added" in res.evidence


def test_ftc_ac1_ftc_ac2_one_test_the_base_does_not_fail_retries(tmp_path: Path) -> None:
    # FTC-AC1, FTC-AC2, AC 4
    res = sr.gate(tmp_path, ["alpha", "bravo", "charlie"], base=["alpha", "bravo"])
    assert not res.environmental and "fail" in sr.verdicts(res), res.evidence
    line = next(ln for ln in res.evidence.splitlines() if "failing at the gate:" in ln)
    assert line == (f"`{sr.CMD}`: failing at the gate: alpha (fails at the base commit), "
                    "bravo (fails at the base commit), charlie"), res.evidence


@pytest.mark.parametrize("entry", [
    sr.DECLARED,  # judged by runs alone at the base
    {k: v for k, v in sr.DECLARED.items() if k != "run_named"},  # by a whole base run
], ids=["alone", "whole"])
def test_ftc_ac20_a_named_test_that_fails_at_the_base_is_said_to(tmp_path: Path, entry: dict[str, Any]) -> None:
    # FTC-AC20, AC 1
    res = sr.gate(tmp_path, ["alpha", "bravo", "charlie"], base=["bravo"],
                  base_tests=["alpha", "bravo", "charlie"], entry=entry)
    assert "fail" in sr.verdicts(res), res.evidence
    assert (f"`{sr.CMD}`: failing at the gate: alpha, bravo (fails at the base commit), charlie"
            in res.evidence.splitlines()), res.evidence


def test_ftc_ac2_a_test_not_failing_retries_though_another_run_alone_was_not_made(tmp_path: Path) -> None:
    # FTC-AC2, AC 4: `bravo` cannot be run alone there (the run is refused), `alpha` passes there
    root, base = sr.repository(tmp_path, ["alpha", "bravo"])
    ctx = tcb._ctx(root, base, script={
        (f"{sr.CMD} bravo", True): tcb._run(f"{sr.CMD} bravo", None, at_base=True, not_started=True)})
    res, _ = run_check(tcb.GATE, ctx)
    assert not res.environmental and "a failing test does not fail at the base commit" in res.evidence, res.evidence


@pytest.mark.parametrize("failing, entry, extra", [
    (["alpha"], {k: v for k, v in sr.DECLARED.items() if k != "run_named"}, None),  # no run of named tests
    ([f"t{i}" for i in range(11)], sr.DECLARED, None),  # more than 10 names
    (["alpha"], sr.DECLARED, {"named.txt": "no tests ran", "named_code.txt": "4"}),  # it runs none of them
    (["alpha"], sr.DECLARED, {"named.txt": "1 failed", "named_code.txt": "1"}),  # non-zero, names none
], ids=["no-run-named", "eleven", "ran-none", "names-none"])
def test_ftc_ac11_the_whole_command_runs_once_at_the_base(
        tmp_path: Path, failing: list[str], entry: dict[str, Any], extra: dict[str, str] | None) -> None:
    # FTC-AC11, AC 4, AC 9
    sr.gate(tmp_path, failing, base=failing, entry=entry, extra=extra)
    assert base_names(tmp_path) == [[]], sr.starts(tmp_path)


def test_ftc_ac11_a_repository_with_no_declaration_is_judged_as_before(tmp_path: Path) -> None:
    # FTC-AC11, AC 9
    res = sr.gate(tmp_path, ["alpha"], base=["alpha"], entry=None)
    assert res.environmental and base_names(tmp_path) == [[]], res.evidence
    assert "only exit codes were compared" in res.evidence, res.evidence


def test_ts_code_spend_a_run_alone_is_started_once_in_a_visit_and_reused_by_a_retry(tmp_path: Path) -> None:
    # ts-code-spend, AC 4
    root, base = sr.repository(tmp_path, ["alpha"], base=["alpha"])
    store = tmp_path / "store" / "command_runs.jsonl"
    for attempt in (1, 2):
        ctx = tcb._ctx(root, base, store=store)
        ctx.attempt = attempt
        res, _ = run_check(tcb.GATE, ctx)
        assert res.environmental, res.evidence
    assert base_names(tmp_path) == [["alpha"]], sr.starts(tmp_path)


def test_ts_code_spend_no_base_run_where_all_failing_tests_pass_the_second_run(tmp_path: Path) -> None:
    # ts-code-spend, AC 4
    sr.gate(tmp_path, ["alpha"], flaky=["alpha"], base=["alpha"])
    assert base_names(tmp_path) == [], sr.starts(tmp_path)
