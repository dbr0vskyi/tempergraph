"""What the code gate says when a run it needs finds no time (ts-code-notime, ts-code-late, ts-code-basetime,
ts-code-nobase, ts-code-previewed, FTC-B17), with scripted check-context runs: no process is started and no test waits
on real time."""

from __future__ import annotations

import importlib
import json
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import test_code_base as tcb
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check
from tempergraph.run.commands import CommandRun

SPEC = load_package(Path(__file__).resolve().parents[1]).spec
checks = importlib.import_module("tgwf_temperspec.checks")
CMD = "python runner.py"
DECLARED = {"exit_codes": [1], "pattern": r"failed", "names": r"^FAILED (\S+)", "run_named": "{command} {names}"}
OUTPUT_TEXT = "AssertionError: SECRETTEXT"


class _Ctx(CheckContext):
    """Answers each `(command, at_base)` with a scripted run and records what was asked and with which minimum."""

    script: dict[tuple[str, bool], CommandRun]
    asked: list[tuple[str, bool, float]]

    def run(self, cmd: Any, **kw: Any) -> Any:  # type: ignore[override]
        at_base = bool(kw.get("at_base"))
        self.asked.append((cmd, at_base, kw.get("min_start_s", 0)))
        got = self.script.get((cmd, at_base))
        if got is None:
            return super().run(cmd, **kw)
        self.runs.append(got)
        return got


class _Stand:
    """A scratch workspace with a declaration and the output files of the scripted runs."""

    def __init__(self, root: Path, entry: dict[str, Any] | None) -> None:
        self.root = root
        doc: dict[str, Any] = {"schema_version": 1, "commands": ["python"]}
        if entry is not None:
            doc.update(test_file_commands=[CMD], test_file_failures={CMD: entry})
        (root / "tempergraph.commands.json").write_text(json.dumps(doc), encoding="utf-8")
        self.number = 0

    def run(self, names: list[str], exit_code: int | None = 1, *, at_base: bool = False, duration_s: float = 1.0,
            **kw: Any) -> CommandRun:
        self.number += 1
        out = self.root / f"out{self.number}.txt"
        tail = "".join(f"FAILED {n}\n" for n in names) + f"{OUTPUT_TEXT}\n{len(names)} failed"
        out.write_text(tail, encoding="utf-8")
        if kw.get("not_started"):
            return CommandRun(argv=("python",), not_started=True, at_base=at_base, **{
                k: v for k, v in kw.items() if k != "not_started"})
        finished = not kw.get("timed_out")
        return CommandRun(argv=("python",), exit_code=exit_code, finished=finished, at_base=at_base, tail=tail,
                          output_path=str(out), duration_s=duration_s, **kw)


def judge(stand: _Stand, script: dict[tuple[str, bool], CommandRun], *, preview: bool = False,
          left_s: float = 120) -> tuple[list[Any], str, _Ctx]:
    """The findings and evidence of the verification criterion for the plan's one command."""
    ctx = _Ctx(unit="code", workdir=stand.root, request={}, artifacts={}, git=GitFacts(base="0" * 40),
               allow=SPEC.allow_commands, values={}, out_dir=stand.root / "out", deadline_at=time.monotonic() + left_s,
               preview=preview)
    ctx.script, ctx.asked = script, []
    plan = SimpleNamespace(commands=[CMD], specs=[], rows=[])
    found, _ = checks._run_commands(ctx, plan, "ts-code-verify", compare=True)
    evidence = "\n".join([f.message for f in found] + [getattr(f, "detail", "") for f in found]
                         + [getattr(f, "again", "") for f in found])
    return found, evidence, ctx


def fails(found: list[Any]) -> list[Any]:
    return [f for f in found if f.status == "fail"]


def _spent(stand: _Stand, at_base: bool = False) -> CommandRun:
    return stand.run([], at_base=at_base, not_started=True, turn_spent=True)


def _no_time_left(stand: _Stand, at_base: bool = False) -> CommandRun:
    return stand.run([], at_base=at_base, not_started=True, reason="no time left")


def _killed(stand: _Stand, at_base: bool = False) -> CommandRun:
    return stand.run([], -9, at_base=at_base, timed_out=True)


NOT_MADE = {"spent": _spent, "no-time": _no_time_left, "killed": _killed}


def test_ftc_ac17_a_second_run_that_finds_no_time_fails_the_check_and_starts_nothing_at_the_base(
        tmp_path: Path) -> None:
    # FTC-AC17
    stand = _Stand(tmp_path, DECLARED)
    found, evidence, ctx = judge(stand, {(CMD, False): stand.run(["alpha", "bravo"]),
                                         (f"{CMD} alpha bravo", False): _no_time_left(stand)})
    assert fails(found) and "alpha" in evidence and "bravo" in evidence, evidence
    assert "no time was left" in evidence and not [a for a in ctx.asked if a[1]], evidence


def test_ftc_ac17_a_second_run_ended_at_its_limit_counts_no_test_as_passed(tmp_path: Path) -> None:
    # FTC-AC17, ts-code-nobase, AC 4
    stand = _Stand(tmp_path, DECLARED)
    found, evidence, ctx = judge(stand, {(CMD, False): stand.run(["alpha"]),
                                         (f"{CMD} alpha", False): _killed(stand)})
    assert fails(found) and not isinstance(fails(found)[0], checks._Environmental), evidence
    assert "not compared: the second run did not finish" in evidence, evidence
    assert "passed once" not in evidence and not [a for a in ctx.asked if a[1]], evidence


@pytest.mark.parametrize("how", list(NOT_MADE))
@pytest.mark.parametrize("where", ["whole", "alone"])
def test_ts_code_notime_a_comparison_not_made_for_lack_of_time_says_so(tmp_path: Path, how: str, where: str) -> None:
    # ts-code-notime, AC 5, AC 1: 7 names, 5 named and 2 counted
    entry = DECLARED if where == "alone" else {k: v for k, v in DECLARED.items() if k != "run_named"}
    stand = _Stand(tmp_path, entry)
    names = [f"zq{i}" for i in range(7)]
    script = {(CMD, False): stand.run(names)}
    if where == "alone":
        script[(f"{CMD} {' '.join(names)}", False)] = stand.run(names)
        for n in names:
            script[(f"{CMD} {n}", True)] = NOT_MADE[how](stand, at_base=True)
    else:
        script[(CMD, True)] = NOT_MADE[how](stand, at_base=True)
    found, evidence, _ = judge(stand, script)
    assert len(fails(found)) == 1 and "the cause is not known because no time was left" in evidence, evidence
    assert "do not change code" in fails(found)[0].fix, fails(found)[0].fix
    assert [n for n in names if n in evidence] == names[:5] and "and 2 others" in evidence, evidence
    assert "SECRETTEXT" not in evidence


def test_ts_code_notime_a_test_found_not_failing_at_the_base_keeps_the_fix_for_code(tmp_path: Path) -> None:
    # ts-code-notime, AC 5
    stand = _Stand(tmp_path, DECLARED)
    found, evidence, _ = judge(stand, {
        (CMD, False): stand.run(["alpha", "bravo"]),
        (f"{CMD} alpha bravo", False): stand.run(["alpha", "bravo"]),
        (f"{CMD} alpha", True): stand.run([], 0, at_base=True),
        (f"{CMD} bravo", True): _no_time_left(stand, at_base=True)})
    assert fails(found)[0].fix == checks.FIX_COMMAND, evidence


@pytest.mark.parametrize("entry", [DECLARED, None], ids=["declared", "none"])
def test_ts_code_late_a_command_not_started_for_lack_of_time_says_so(
        tmp_path: Path, entry: dict[str, Any] | None) -> None:
    # ts-code-late, AC 5
    for how in (_no_time_left, _spent):
        stand = _Stand(tmp_path, entry)
        found, evidence, _ = judge(stand, {(CMD, False): how(stand)})
        assert "not started because no time was left" in evidence, evidence
        assert "do not change code" in fails(found)[0].fix


def test_ts_code_basetime_a_whole_base_run_needs_the_gate_runs_seconds(tmp_path: Path) -> None:
    # ts-code-basetime, AC 5: 500 seconds at the gate, 120 left, so the engine starts nothing at the base
    stand = _Stand(tmp_path, {k: v for k, v in DECLARED.items() if k != "run_named"})
    found, evidence, ctx = judge(stand, {(CMD, False): stand.run(["alpha"], duration_s=500.0)})
    assert [a for a in ctx.asked if a[1]] == [(CMD, True, 500.0)]
    assert "not compared" in evidence and "no time was left" in evidence, evidence


def test_ts_code_basetime_a_run_alone_at_the_base_asks_no_minimum(tmp_path: Path) -> None:
    # ts-code-basetime, AC 5
    stand = _Stand(tmp_path, DECLARED)
    _, _, ctx = judge(stand, {
        (CMD, False): stand.run(["alpha"], duration_s=500.0),
        (f"{CMD} alpha", False): stand.run(["alpha"]),
        (f"{CMD} alpha", True): stand.run(["alpha"], at_base=True)})
    assert [a for a in ctx.asked if a[1]] == [(f"{CMD} alpha", True, 0)]


@pytest.mark.parametrize("run", [
    {"not_started": True, "reason": "checkout failed"}, {"timed_out": True}], ids=["not-started", "not-finished"])
def test_ts_code_nobase_a_run_alone_that_is_not_made_retries_as_not_compared(
        tmp_path: Path, run: dict[str, Any]) -> None:
    # ts-code-nobase, AC 4
    stand = _Stand(tmp_path, DECLARED)
    found, evidence, _ = judge(stand, {
        (CMD, False): stand.run(["alpha"]),
        (f"{CMD} alpha", False): stand.run(["alpha"]),
        (f"{CMD} alpha", True): stand.run([], -9, at_base=True, **run)})
    assert fails(found) and not isinstance(fails(found)[0], checks._Environmental)
    assert "not compared" in evidence and "alone" in evidence, evidence


def test_ts_code_nobase_a_second_run_that_does_not_start_is_not_compared(tmp_path: Path) -> None:
    # ts-code-nobase, AC 4
    stand = _Stand(tmp_path, DECLARED)
    found, evidence, ctx = judge(stand, {
        (CMD, False): stand.run(["alpha"]),
        (f"{CMD} alpha", False): stand.run([], not_started=True, reason="command refused")})
    assert fails(found) and "not compared" in evidence and "second run" in evidence, evidence
    assert not [a for a in ctx.asked if a[1]]


@pytest.mark.parametrize("how", ["left", "killed"])
@pytest.mark.parametrize("where", ["second", "alone", "whole"])
def test_ts_code_previewed_a_run_left_to_the_gate_is_no_failure(tmp_path: Path, how: str, where: str) -> None:
    # ts-code-previewed, AC 5
    entry = DECLARED if where != "whole" else {k: v for k, v in DECLARED.items() if k != "run_named"}
    stand = _Stand(tmp_path, entry)
    at_base = where != "second"
    gone = (stand.run([], at_base=at_base, not_started=True, left_to_gate=True) if how == "left"
            else _killed(stand, at_base=at_base))
    script = {(CMD, False): stand.run(["alpha"]), (f"{CMD} alpha", False): stand.run(["alpha"])}
    script[{"second": (f"{CMD} alpha", False), "alone": (f"{CMD} alpha", True), "whole": (CMD, True)}[where]] = gone
    found, evidence, _ = judge(stand, script, preview=True)
    assert [f.status for f in found] == ["maybe"], evidence


def test_ts_code_previewed_a_test_found_not_failing_at_the_base_still_fails(tmp_path: Path) -> None:
    # ts-code-previewed, AC 5
    stand = _Stand(tmp_path, DECLARED)
    found, evidence, _ = judge(stand, {
        (CMD, False): stand.run(["alpha", "bravo"]),
        (f"{CMD} alpha bravo", False): stand.run(["alpha", "bravo"]),
        (f"{CMD} alpha", True): stand.run([], 0, at_base=True),
        (f"{CMD} bravo", True): stand.run([], at_base=True, not_started=True, left_to_gate=True)}, preview=True)
    assert fails(found), evidence


def test_ts_code_notime_the_code_gate_says_that_no_time_was_left(tmp_path: Path) -> None:
    # ts-code-notime, AC 5: through the gate's own check, with the engine's answer for a base run that found no turn
    root, base = tcb._repo(tmp_path / "repo", tcb.PYTEST)
    script = {(tcb.PYTEST, False): tcb._run(tcb.PYTEST, 1, at_base=False, tail="boom"),
              (tcb.PYTEST, True): tcb._run(tcb.PYTEST, None, at_base=True, not_started=True, turn_spent=True)}
    res, _ = run_check(tcb.GATE, tcb._ctx(root, base, script=script))
    found = tcb._verify_finding(res)
    assert res.result == "FAIL" and "the cause is not known because no time was left" in found.message, found
    assert found.fix and "do not change code" in found.fix, found.fix


def test_ts_code_evidence_a_gate_run_that_did_not_finish_names_the_tests_with_no_output(tmp_path: Path) -> None:
    # ts-code-evidence, AC 1
    stand = _Stand(tmp_path, DECLARED)
    found, evidence, _ = judge(stand, {(CMD, False): stand.run(["alpha"], -9, timed_out=True)})
    assert fails(found) and "did not finish at the gate" in evidence and "alpha" in evidence, evidence
    assert "SECRETTEXT" not in evidence


def test_ts_code_evidence_with_no_declared_reading_the_message_is_as_before(tmp_path: Path) -> None:
    # ts-code-evidence, AC 1
    stand = _Stand(tmp_path, None)
    found, evidence, _ = judge(stand, {(CMD, False): stand.run(["alpha"]),
                                       (CMD, True): stand.run([], 0, at_base=True)})
    assert "exit 1 at the gate, 0 at the base: caused by the change" in fails(found)[0].message
    assert "SECRETTEXT" in fails(found)[0].message


@pytest.mark.parametrize("entry", [DECLARED, None], ids=["declared", "none"])
def test_ts_code_hang_a_gate_run_killed_at_its_limit_is_not_told_that_no_code_change_is_wanted(
        tmp_path: Path, entry: dict[str, Any] | None) -> None:
    # ts-code-hang, AC 5: the gate's own run was killed, which a change that makes a test hang also does
    stand = _Stand(tmp_path, entry)
    found, evidence, ctx = judge(stand, {(CMD, False): stand.run(["alpha"], -9, timed_out=True)})
    fix = fails(found)[0].fix
    assert fix == checks.FIX_HANG and "whether the change makes it hang" in fix and "more time" in fix, fix
    assert "do not change code" not in fix and "no time was left" not in evidence, evidence
    assert "did not finish at the gate" in evidence and not [a for a in ctx.asked if a[1]], evidence


def test_ts_code_notime_a_second_run_not_made_for_lack_of_time_keeps_the_fix_that_asks_for_no_code(
        tmp_path: Path) -> None:
    # ts-code-notime, AC 5: the other case beside ts-code-hang
    stand = _Stand(tmp_path, DECLARED)
    found, evidence, _ = judge(stand, {(CMD, False): stand.run(["alpha"]),
                                       (f"{CMD} alpha", False): _no_time_left(stand)})
    assert fails(found)[0].fix == checks.FIX_NO_TIME and "do not change code" in fails(found)[0].fix, evidence
    assert "the cause is not known because no time was left" in evidence, evidence


def _fresh(stand: _Stand, names: list[str]) -> tuple[list[Any], str]:
    """A command whose failing tests all pass at the base: the change caused them (fix FIX_COMMAND)."""
    script = {(CMD, False): stand.run(names), (f"{CMD} {' '.join(names)}", False): stand.run(names)}
    for n in names:
        script[(f"{CMD} {n}", True)] = stand.run([], 0, at_base=True)
    found, evidence, _ = judge(stand, script)
    return found, evidence


def _gate_fix(root: Path, names: list[str], entry: dict[str, Any] | None = None, file_command: str = "pytest") -> str:
    """The fix the code gate (`run_check` of the code unit's gate) gives for a plan command `pytest` that fails
    with the tests `names` at the gate and passes alone at the base: the engine's own verification criterion.
    `entry` is the `test_file_failures` entry of `file_command`, the declared command that runs one test file."""
    repo, base = tcb._repo(root / "repo", "pytest")
    (repo / "tests").mkdir(exist_ok=True)
    for f in ("test_a.py", "test_b.py"):
        (repo / "tests" / f).write_text("", encoding="utf-8")
    declared = {"schema_version": 1, "commands": ["pytest"], "test_file_commands": [file_command],
                "test_file_failures": {file_command: entry or DECLARED}}
    (repo / "tempergraph.commands.json").write_text(json.dumps(declared), encoding="utf-8")
    tcb._git(repo, "add", "-A")
    tcb._git(repo, "commit", "-q", "-m", "tests and declaration")
    out = root / "out.txt"
    tail = "".join(f"FAILED {n}\n" for n in names) + f"{len(names)} failed"
    out.write_text(tail, encoding="utf-8")
    gate_run = CommandRun(argv=("pytest",), exit_code=1, finished=True, at_base=False, tail=tail,
                          output_path=str(out), duration_s=1.0)
    script = {("pytest", False): gate_run, (f"pytest {' '.join(names)}", False): gate_run}
    for n in names:
        script[(f"pytest {n}", True)] = tcb._run(f"pytest {n}", 0, at_base=True)
    script[("pytest", True)] = tcb._run("pytest", 0, at_base=True)  # no run by name: the whole command is compared
    res, _ = run_check(tcb.GATE, tcb._ctx(repo, base, script=script))
    found = tcb._verify_finding(res)
    assert found.status == "fail", found
    return str(found.fix)


def test_ts_code_fixfiles_the_fix_of_a_failing_command_lists_the_files_of_the_failing_tests(tmp_path: Path) -> None:
    # ts-code-fixfiles, AC 5: through the code gate's own check (`run_check`), which reads the names and builds the fix
    fix = _gate_fix(tmp_path / "one", ["tests/test_a.py::test_x", "tests/test_b.py::test_y", "tests/test_a.py::test_z"])
    assert fix.startswith(checks.FIX_COMMAND), fix
    assert "`tests/test_a.py`" in fix and "`tests/test_b.py`" in fix and fix.count("`tests/test_a.py`") == 1, fix
    assert "pytest tests/test_a.py" in fix and "pytest tests/test_b.py" in fix, fix
    assert "preview once more" in fix, fix
    # at most 5 tests are read: the sixth test's file is not listed
    fix = _gate_fix(tmp_path / "two", [f"tests/test_a.py::t{i}" for i in range(5)] + ["tests/test_b.py::t9"])
    assert "test_b.py" not in fix and "`tests/test_a.py`" in fix, fix


def test_ts_code_fixfiles_the_command_that_runs_the_file_alone_is_the_declared_test_file_command(
        tmp_path: Path) -> None:
    # ts-code-fixfiles, AC 5: RCM-B12's command, not the run by name: no `run_named` is declared, and where one is
    # declared as a name filter the fix still gives the command of the file
    names = ["tests/test_a.py::test_x", "tests/test_b.py::test_y"]
    plain = {k: v for k, v in DECLARED.items() if k != "run_named"}
    fix = _gate_fix(tmp_path / "plain", names, plain)
    assert "(`pytest tests/test_a.py`)" in fix and "(`pytest tests/test_b.py`)" in fix, fix
    fix = _gate_fix(tmp_path / "filter", names, {**DECLARED, "run_named": "{command} -k {names}"})
    assert "(`pytest tests/test_a.py`)" in fix and "-k" not in fix, fix


def test_ts_code_fixfiles_the_fix_fits_the_engines_bound_and_never_cuts_a_command(tmp_path: Path) -> None:
    # ts-code-fixfiles, AC 5: the engine clips a fix to 200 characters, so each file is listed whole, with its command
    # only while that fits, and a file that does not fit is left out
    folder = "plugins/some-package-with-a-long-name"
    (tmp_path / folder / "tests").mkdir(parents=True)
    names = [f"tests/test_a_rather_long_file_name_{i}.py::test_x" for i in range(3)]
    for n in names:
        (tmp_path / folder / n.split("::")[0]).write_text("", encoding="utf-8")
    cmd = f"cd {folder} && pytest"
    declared = {"schema_version": 1, "commands": ["pytest"], "test_file_commands": [cmd]}
    (tmp_path / "tempergraph.commands.json").write_text(json.dumps(declared), encoding="utf-8")
    fix = checks._fix_files(SimpleNamespace(workdir=tmp_path), cmd, names)
    assert len(fix) <= 200 and "…" not in fix and fix.startswith(checks.FIX_COMMAND), fix
    assert "`tests/test_a_rather_long_file_name_0.py`" in fix and "preview once more" in fix, fix
    assert fix.count("pytest tests/") == fix.count("(`cd "), fix  # no command is cut: each one given is whole
    assert "test_a_rather_long_file_name_2.py" not in fix, fix


def test_ts_code_fixfiles_a_name_with_no_path_lists_no_file_and_other_fixes_stay(tmp_path: Path) -> None:
    # ts-code-fixfiles, AC 5
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text("", encoding="utf-8")
    found, _ = _fresh(_Stand(tmp_path, DECLARED), ["alpha", "tests/missing.py::t"])
    assert fails(found)[0].fix == checks.FIX_COMMAND, fails(found)[0].fix
    stand = _Stand(tmp_path / "x", DECLARED) if (tmp_path / "x").mkdir() is None else None
    assert stand is not None
    (tmp_path / "x" / "tests").mkdir()
    (tmp_path / "x" / "tests" / "test_a.py").write_text("", encoding="utf-8")
    found, _, _ = judge(stand, {(CMD, False): stand.run(["tests/test_a.py::t"], -9, timed_out=True)})
    assert fails(found)[0].fix == checks.FIX_HANG
    found, _, _ = judge(stand, {(CMD, False): stand.run(["tests/test_a.py::t"]),
                                (f"{CMD} tests/test_a.py::t", False): _no_time_left(stand)})
    assert fails(found)[0].fix == checks.FIX_NO_TIME


def test_ts_code_hang_the_two_cases_get_different_words_and_fixes(tmp_path: Path) -> None:
    # ts-code-hang, ts-code-notime, AC 5: a gate run killed at its limit and a second run not made are told apart
    stand = _Stand(tmp_path, DECLARED)
    killed, killed_evidence, _ = judge(stand, {(CMD, False): stand.run(["alpha"], -9, timed_out=True)})
    stand2 = _Stand(tmp_path / "two", DECLARED) if (tmp_path / "two").mkdir() is None else stand
    unmade, unmade_evidence, _ = judge(stand2, {(CMD, False): stand2.run(["alpha"]),
                                                (f"{CMD} alpha", False): _no_time_left(stand2)})
    assert fails(killed)[0].fix != fails(unmade)[0].fix
    assert checks.NO_TIME not in killed_evidence and checks.NO_TIME in unmade_evidence
    assert checks.HANG in killed_evidence and checks.HANG not in unmade_evidence
