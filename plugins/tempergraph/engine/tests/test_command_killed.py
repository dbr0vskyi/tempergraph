"""Killed commands (KIL-B1 to KIL-B17): the row a kill leaves, its fields, and that it is never reused."""

from __future__ import annotations

import dataclasses
import json
import math
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Gate, Judge, Routing, Step, Workflow, callable_ref
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding, Criterion, GateSpec
from tempergraph.executors import launcher
from tempergraph.executors.standins import answer as reply
from tempergraph.executors.standins import standin
from tempergraph.run import check_worker
from tempergraph.run import checks as checkmod
from tempergraph.run.check_worker import run_in_worker
from tempergraph.run.checks import _store, reuse_key, run_alone
from tempergraph.run.commands import CommandRun
from tempergraph.run.runner import resume, start
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.killing_checks import (
    NAP,
    SLOW,
    hanging_check,
    item_nap,
    joined_nap,
    killing_check,
    kills_then_outlives,
    release,
    scenario_check,
)
from .fixtures.workflows import crit, named
from .test_check_at_base import commit, make
from .test_gate_back import A_DONE, PASS, _state_file, fail, finding, plan  # noqa: F401
from .test_run import NO_SLEEP, go, judge, records, registry
from .test_script_cache import run_flow, script_only, seeded

# No gate limit of this file is a bare number of seconds (the rule of the time tests in `conftest.py`): a limit is its
# floor plus room, and the room is K times a calibration timed in the same process just before the test, the start
# and end of one interpreter. A machine ten times slower gets ten times the room. Nothing else may rest on the clock: a
# command that must be killed holds until it is killed, one that must finish holds until the test releases it, and the
# checks a worker imports live in `fixtures/killing_checks.py`, whose import costs the check's deadline next to nothing.
K = 20.0
_room_s = 0


def calibration() -> None:
    subprocess.run([sys.executable, "-c", "pass"], check=True, capture_output=True)


def room_for(calibration_s: float, k: float = K) -> int:
    return math.ceil(k * calibration_s)


@pytest.fixture(autouse=True)
def _room() -> None:
    global _room_s
    t0 = time.perf_counter()
    calibration()
    _room_s = room_for(time.perf_counter() - t0)


def limit(floor_s: int) -> int:
    """A gate limit that something of the test waits out: `floor_s` on a quiet machine, more on a loaded one."""
    return floor_s + _room_s


def test_a_machine_ten_times_slower_gets_ten_times_the_room() -> None:
    assert room_for(0.05) == 1 and room_for(0.5) == 10 and room_for(5.0) == 100


def test_no_check_a_worker_imports_lives_in_this_file() -> None:
    # the import of a check's module is taken from the check's deadline: this module takes a second on a quiet machine
    from .fixtures import killing_checks

    for fn in (hanging_check, item_nap, joined_nap, killing_check, kills_then_outlives, scenario_check):
        assert callable_ref(fn).module == killing_checks.__name__
    heavy = [name for name in ("pytest", "tests.test_run", "tests.test_gate_back") if name in _imports_of(killing_checks)]
    assert not heavy


def _imports_of(module: Any) -> set[str]:
    import ast

    tree = ast.parse(Path(module.__file__).read_text())
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            found.add(("." * node.level) + (node.module or ""))
    return found


def rows_of(store: Path) -> list[dict[str, Any]]:
    if not store.exists():
        return []
    return [json.loads(ln) for ln in store.read_text().splitlines() if ln.strip()]


@pytest.fixture
def base_repo(repo: Path) -> tuple[Path, str]:
    base = commit(repo, "sub/inner.txt", "inner\n")
    commit(repo, "later.txt", "later\n")
    return repo, base


def gate(fn: Any, timeout: int = 60) -> GateSpec:
    return GateSpec(check=callable_ref(fn), check_timeout_s=timeout, criteria=(Criterion(text="x", id="c-file"),))


def killed_run(argv: tuple[str, ...] = ("x",)) -> CommandRun:
    return CommandRun(argv=argv, exit_code=-9, timed_out=True, outcome="killed", limit_s=2, duration_s=2.1)


def finished_run(argv: tuple[str, ...] = ("x",)) -> CommandRun:
    return CommandRun(argv=argv, exit_code=0, finished=True, outcome="finished", limit_s=100, duration_s=1.0)


def test_kil_ac1_a_killed_command_leaves_its_row_when_the_call_returns(base_repo: tuple[Path, str],
                                                                       tmp_path: Path) -> None:
    # KIL-AC1, KIL-B1: with reuse and without
    repo, base = base_repo
    for reuse in (True, False):
        store = tmp_path / f"runs-{reuse}.jsonl"
        ctx = make(repo, tmp_path, base, store=store, tag=str(reuse))
        r = ctx.run(SLOW, timeout_s=2, reuse=reuse)
        assert r.timed_out
        rows = rows_of(store)
        assert len(rows) == 1 and rows[0]["run"]["outcome"] == "killed" and rows[0]["at_base"] is False, reuse


def test_kil_ac1_a_command_killed_at_the_base_leaves_a_row_with_at_base(base_repo: tuple[Path, str],
                                                                        tmp_path: Path) -> None:
    # KIL-AC1, KIL-B1
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "bases")
    r = ctx.run(SLOW, timeout_s=2, reuse=False, at_base=True)
    ctx.cleanup()
    assert r.timed_out and r.at_base
    rows = rows_of(store)
    assert len(rows) == 1 and rows[0]["at_base"] is True and rows[0]["run"]["outcome"] == "killed"


def test_kil_ac1_the_row_is_there_after_a_worker_is_ended_at_its_limit(base_repo: tuple[Path, str], tmp_path: Path,
                                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    # KIL-AC1, KIL-B1: the check kills a command, then outlives the worker's limit. The launcher reads a scripted
    # clock: the worker's limit passes when the killed command's row is in the file, however long the worker took to
    # start, so the real launcher ends a real worker at its limit and no number of seconds decides the order
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    real = launcher.launch

    def clock() -> float:
        written = store.exists() and store.read_text().endswith("\n")
        return time.monotonic() + (100_000.0 if written else 0.0)

    def launch(spec: Any, parse_line: Any, sink: Any, *, extra_s: Any = None, stop: Any = None) -> Any:
        return real(spec, parse_line, sink, clock=clock, extra_s=extra_s)

    monkeypatch.setattr(launcher, "launch", launch)
    ctx = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "bases")
    res, notes = run_in_worker(gate(kills_then_outlives), ctx)
    assert res.result == "FAIL" and res.environmental and notes == ["check_worker_limit"]
    rows = rows_of(store)
    assert len(rows) == 1 and rows[0]["run"]["outcome"] == "killed"


def test_kil_ac2_a_killed_row_holds_outcome_limit_duration_prefix_and_cwd(base_repo: tuple[Path, str],
                                                                          tmp_path: Path) -> None:
    # KIL-AC2, KIL-B2
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx = make(repo, tmp_path, base, store=store)
    ctx.allow = ("python -m timeit",)
    ctx.run("python -m timeit -n 1000000000 pass", timeout_s=2, reuse=True)
    run = rows_of(store)[0]["run"]
    assert run["outcome"] == "killed" and run["limit_s"] == 2 and run["duration_s"] >= 2
    assert run["prefix"] == "python -m timeit" and run["cwd"] is None


def test_kil_ac2_a_finished_row_holds_outcome_limit_prefix_and_cwd(base_repo: tuple[Path, str],
                                                                   tmp_path: Path) -> None:
    # KIL-AC2, KIL-B2: `cd sub && pwd` under the declared prefix `pwd`
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx = make(repo, tmp_path, base, store=store)
    r = ctx.run("cd sub && pwd", timeout_s=100, reuse=True)
    assert r.finished
    run = rows_of(store)[0]["run"]
    assert run["outcome"] == "finished" and run["limit_s"] == 100
    assert run["prefix"] == "pwd" and run["cwd"] == "sub"


def test_kil_ac3_a_killed_command_asked_for_again_starts_in_the_workspace(base_repo: tuple[Path, str],
                                                                          tmp_path: Path) -> None:
    # KIL-AC3, KIL-B3
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    for n in (1, 2):
        ctx = make(repo, tmp_path, base, store=store, tag=str(n))
        r = ctx.run(SLOW, timeout_s=1, reuse=True)
        assert r.timed_out and not r.reused
    assert len(rows_of(store)) == 2


def test_kil_ac3_a_killed_command_asked_for_again_starts_at_the_base(base_repo: tuple[Path, str],
                                                                     tmp_path: Path) -> None:
    # KIL-AC3, KIL-B3
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    for n in (1, 2):
        ctx = make(repo, tmp_path, base, store=store, base_dir=tmp_path / f"b{n}", tag=str(n))
        r = ctx.run(SLOW, timeout_s=1, reuse=True, at_base=True)
        ctx.cleanup()
        assert r.at_base and r.timed_out and not r.reused
    assert [x["at_base"] for x in rows_of(store)] == [True, True]


def test_kil_ac3_a_later_finished_row_of_the_key_is_reused(base_repo: tuple[Path, str], tmp_path: Path) -> None:
    # KIL-AC3, KIL-B3
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx = make(repo, tmp_path, base, store=store)
    cmd = ctx.resolve("pwd")
    key = reuse_key(cmd, repo, [])  # type: ignore[arg-type]
    _store(store, key, killed_run())
    first = ctx.run("pwd", reuse=True)
    assert first.finished and first.reused is False  # only a killed row is there: it starts
    again = make(repo, tmp_path, base, store=store, tag="again").run("pwd", reuse=True)
    assert again.reused  # the finished row the first call left


def test_kil_ac3_a_row_with_no_outcome_is_returned_as_reused(base_repo: tuple[Path, str], tmp_path: Path) -> None:
    # KIL-AC3, KIL-B3: a row written before `outcome` existed is a finished one
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx = make(repo, tmp_path, base, store=store)
    key = reuse_key(ctx.resolve("pwd"), repo, [])  # type: ignore[arg-type]
    old = {"argv": ["pwd"], "program_path": "", "exit_code": 0, "finished": True, "timed_out": False,
           "not_started": False, "reused": False, "at_base": False, "duration_s": 0.1, "output_path": "",
           "tail": "x", "python_path": []}
    store.write_text(json.dumps({"key": key, "at_base": False, "run": old}) + "\n")
    got = ctx.run("pwd", reuse=True)
    assert got.reused and got.exit_code == 0


def test_kil_ac1_a_script_command_killed_at_its_timeout_leaves_its_row(repo: Path) -> None:
    # KIL-AC1, KIL-B1: a script unit's command
    from .test_script_cache import checked_gate

    seeded(repo)
    spec = script_only(call=None, run=["sleep", "5"], produces={}, timeout_s=1, gate=checked_gate(retry_budget=1))
    run_flow(repo, spec, standin("claude"))
    store = run_dir(state_root_path(repo), "demo", "T-1") / "command_runs.jsonl"
    rows = rows_of(store)
    assert rows and all(r["run"]["outcome"] == "killed" and r["run"]["limit_s"] == 1 for r in rows)
    assert rows[0]["run"]["argv"] == ["sleep", "5"]


# ---- Phase 2: the class and the facts of the pause (KIL-B4 to KIL-B8, KIL-B16, KIL-B17) ----


def killing(result: dict[str, Any], *kills: dict[str, Any]) -> dict[str, Any]:
    return {**result, "kill": list(kills)}


def gate_flow(repo: Path, check: Any = killing_check, **gate: Any) -> Any:
    sub = repo / "sub"
    if not sub.exists():  # the folder is in the base commit, for a command at the base
        sub.mkdir()
        (sub / "inner.txt").write_text("inner\n")
        subprocess.run(["git", "add", "sub"], cwd=repo, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-q", "-m", "sub"], cwd=repo, check=True, capture_output=True)
    gate = {"check_timeout_s": limit(5), **gate}  # a `retry` runs `sleep 30` alone under this limit: killed again
    units = {"a": Step(prompt="Do {request}", tools=["read"], gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")])),
             "b": Step(prompt="Then {request}", tools=["read"],
                       gate=Gate(check=check, judge=Judge(stance="V."), criteria=[crit("c-b")],
                                 back_targets=["a"], **gate))}
    return named(Workflow(order=["a", "b"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A step whose check kills commands"),
                          allow_commands=["sleep"]))


SLEEP = {"cmd": "sleep 30"}


def paused_on_kill(repo: Path, *results: dict[str, Any], **gate: Any) -> tuple[Any, Any]:
    plan(*results)
    ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    return go(repo, ex, gate_flow(repo, **gate)), ex


@pytest.mark.parametrize("result,problems", [
    (fail(finding("c-b", "first problem", "p.md", "fix it")), ["first problem"]),
    (PASS, ["check FAIL"]),
    (fail(finding("c-b", "no git"), environmental=True), ["no git"]),
], ids=["fail", "pass", "environmental"])
def test_kil_ac4_a_killed_command_pauses_whatever_the_result_says(repo: Path, result: dict[str, Any],
                                                                  problems: list[str]) -> None:
    # KIL-AC4, KIL-B4, KIL-B5
    out, ex = paused_on_kill(repo, killing(result, SLEEP))
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "command_killed"
    assert [c.kind for c in ex.calls] == ["step", "judge", "step"]  # no judge session for the killed check
    recs = records(repo)
    assert not [r for r in recs if r["kind"] == "budget"]  # no retry, no infra try
    chk = [r for r in recs if r["kind"] == "check" and r["unit"] == "b"]
    assert len(chk) == 1 and chk[0]["result"] == "FAIL" and chk[0]["environmental"] is True
    assert chk[0]["reason"] == "command_killed"
    assert [b["problem"] for b in out.payload["blockers"]] == problems


def test_kil_ac4_a_repeated_finding_after_a_retry_is_still_a_kill(repo: Path) -> None:
    # KIL-AC4, KIL-B4: the class comes before `check_repeat`, and spends no second retry
    same = fail(finding("c-b", "same problem"))
    out, _ = paused_on_kill(repo, same, killing(same, SLEEP))
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "command_killed"
    assert len([r for r in records(repo) if r["kind"] == "budget"]) == 1  # the plain failure's retry only


def test_kil_ac4_a_check_with_no_kill_leaves_no_reason(repo: Path) -> None:
    # KIL-AC4, KIL-B5
    out, _ = paused_on_kill(repo, fail(finding("c-b", "no git"), environmental=True))
    assert out.payload["reason"] == "environmental"
    (chk,) = [r for r in records(repo) if r["kind"] == "check" and r["unit"] == "b"]
    assert chk.get("reason") is None


def test_kil_ac4_a_worker_ended_at_its_limit_stays_environmental(repo: Path,
                                                                 monkeypatch: pytest.MonkeyPatch) -> None:
    # KIL-AC4, KIL-B5: what such a worker returns names no command
    monkeypatch.setattr(check_worker, "WORKER_GRACE_S", 1)
    spec = gate_flow(repo, check=hanging_check, check_timeout_s=3)
    ex = standin("claude", steps=[A_DONE] * 2, judges=[judge()] * 2)
    out = go(repo, ex, spec)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "environmental"


def test_kil_ac5_the_pause_names_each_killed_command_in_check_order(repo: Path) -> None:
    # KIL-AC5, KIL-B6, KIL-B7, CLRD-AC10, AC 4
    two = killing(fail(finding("c-b", "p")), {"cmd": "cd sub && sleep 30"},
                  {"cmd": "sleep 2", "first": True, "at_base": True})
    out, _ = paused_on_kill(repo, two, check_timeout_s=60)  # room, so the deadline never trims a 1 s limit under load
    assert out.payload["reason"] == "command_killed"
    entries = out.payload["command_killed"]
    assert [e["prefix"] for e in entries] == ["sleep", "sleep"], entries
    assert [e["cwd"] for e in entries] == ["sub", None]
    assert [e["at_base"] for e in entries] == [False, True]
    assert all(e["limit_s"] == 1 and e["elapsed_s"] >= 1 for e in entries), entries
    assert entries[0]["last_finished_s"] is None
    assert entries[1]["last_finished_s"] is not None and entries[1]["last_finished_s"] >= 1.5
    assert "sleep 30" not in json.dumps(entries)  # no argument text (a bare "30" can match digits of a float)
    assert set(entries[0]) == {"prefix", "cwd", "at_base", "limit_s", "elapsed_s", "last_finished_s", "output_path",
                               "waited_s", "overlapped", "reported_failure", "gate_limit_s", "limit_read_from"}
    # KIL-B6, CLRD-B11: the gate's limit as a number and where the seconds came from as a word, no argument text
    assert all(e["gate_limit_s"] == 60 and e["limit_read_from"] == "configured" for e in entries), entries
    assert all(isinstance(e["gate_limit_s"], (int, float)) and isinstance(e["limit_read_from"], str) for e in entries)
    # LTG-B5: the entries of `unfinished_commands` keep the keys they had
    from tempergraph.run.checks import unfinished_commands
    runs = [{"prefix": "sleep", "timed_out": True, "gate_limit_s": 60.0, "limit_read_from_s": 70.0}]
    (unfinished,) = unfinished_commands(runs, None)
    assert "gate_limit_s" not in unfinished and "limit_read_from" not in unfinished
    (rec,) = [r for r in records(repo) if r["kind"] == "pause"]
    assert rec["command_killed"] == entries


def test_kil_ac5_a_finished_run_at_the_base_gives_the_duration_of_a_kill_in_the_workspace(repo: Path) -> None:
    # KIL-AC5, KIL-B7: "in the workspace or at the base" - the finished run and the kill need not share a place
    out, _ = paused_on_kill(repo, killing(fail(finding("c-b", "p")),
                                          {"cmd": "sleep 2", "first": True, "first_at_base": True}),
                           check_timeout_s=60)
    (entry,) = out.payload["command_killed"]
    assert entry["at_base"] is False
    assert entry["last_finished_s"] is not None and entry["last_finished_s"] >= 1.5


def test_kil_ac5_a_finished_run_in_the_workspace_gives_the_duration_of_a_kill_at_the_base(repo: Path) -> None:
    # KIL-AC5, KIL-B7: the other direction
    out, _ = paused_on_kill(repo, killing(fail(finding("c-b", "p")),
                                          {"cmd": "sleep 2", "first": True, "first_at_base": False, "at_base": True}),
                           check_timeout_s=60)
    (entry,) = out.payload["command_killed"]
    assert entry["at_base"] is True
    assert entry["last_finished_s"] is not None and entry["last_finished_s"] >= 1.5


def test_kil_ac10_the_pause_offers_the_four_answers(repo: Path) -> None:
    # KIL-AC10, KIL-B16
    out, _ = paused_on_kill(repo, killing(PASS, SLEEP))
    assert out.payload["decisions"] == ["proceed", "retry", "back:a", "stop"]


def test_kil_ac10_proceed_goes_on(repo: Path) -> None:
    # KIL-AC10, KIL-B16 (HUM-B12)
    _, ex = paused_on_kill(repo, killing(PASS, SLEEP))
    done = resume(gate_flow(repo), "T-1", repo, registry(ex), decision="proceed", settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message


def test_kil_ac10_back_runs_the_target_again_and_stop_ends_the_run(repo: Path) -> None:
    # KIL-AC10, KIL-B16 (HUM-B12)
    _, ex = paused_on_kill(repo, killing(PASS, SLEEP))
    spec = gate_flow(repo)
    again = resume(spec, "T-1", repo, registry(ex), decision="back:a", settings=NO_SLEEP)
    assert again.exit_code is ExitCode.PAUSED  # unit `a` ran again, then the check killed again
    assert [c.kind for c in ex.calls].count("step") == 4
    stopped = resume(spec, "T-1", repo, registry(ex), decision="stop", settings=NO_SLEEP)
    assert stopped.exit_code is not ExitCode.PAUSED


def test_kil_ac11_a_script_unit_killed_at_its_timeout_fails_as_a_timeout(repo: Path) -> None:
    # KIL-AC11, KIL-B17 (SCR-B8): its row is pinned by the KIL-AC1 test above
    from .test_script_cache import checked_gate

    seeded(repo)
    spec = script_only(call=None, run=["sleep", "5"], produces={}, timeout_s=1, gate=checked_gate(retry_budget=1))
    out = run_flow(repo, spec, standin("claude"))
    assert (out.payload or {}).get("reason") != "command_killed"
    assert not [r for r in records(repo) if r["kind"] == "budget" and r.get("counter") == "command_killed"]


def preview_check(ctx: Any) -> CheckResult:
    if ctx.preview:
        ctx.run("sleep 30", timeout_s=1)
    return CheckResult(result="PASS", evidence="ok", findings=[CheckFinding(status="pass", criterion="c1")])


def test_kil_ac11_a_preview_that_kills_a_command_leaves_its_row_and_changes_nothing_else(repo: Path) -> None:
    # KIL-AC11, KIL-B17 (CHK-B17)
    from .test_self_check import Previewing, wf

    spec = dataclasses.replace(wf(check=preview_check), allow_commands=("sleep",))
    ex = Previewing(repo, 1)
    (repo / ".gitignore").write_text("plan.md\n")
    out = start(spec, "S-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert ex.seen and "PASS" in ex.seen[0][1]
    folder = run_dir(state_root_path(repo), "demo", "S-1")
    rows = rows_of(folder / "command_runs.jsonl")
    assert rows and rows[0]["run"]["outcome"] == "killed"
    assert rows[0]["preview"] is True and rows[0]["unit"] == "expand" and rows[0]["visit"] == 1  # LTG-AC2
    assert "item" in rows[0]
    recs = [json.loads(ln) for ln in (folder / "run.jsonl").read_text().splitlines()]
    assert not [r for r in recs if r["kind"] in ("pause", "budget")]


# ---- Phase 3: the setting, the counter and the refusal (KIL-B13 to KIL-B15) ----


def counters_of(repo: Path, spec: Any, unit: str = "b") -> dict[str, Any]:
    from tempergraph.durability.checkpoint import observer_graph, open_readonly, snapshot
    from tempergraph.run.outcome import with_outcome

    with open_readonly(state_root_path(repo) / "checkpoints" / f"{spec.name}.sqlite") as saver:
        assert saver is not None
        vals = dict(snapshot(observer_graph(with_outcome(spec), saver), f"{spec.name}/T-1").values)
    return dict((vals.get("counters") or {}).get(unit) or {})


def killed_budgets(repo: Path) -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == "budget" and r.get("counter") == "command_killed"]


def paused_roomy(repo: Path, *results: dict[str, Any]) -> tuple[Any, Any]:
    plan(*results)
    ex = standin("claude", steps=[A_DONE] * 12, judges=[judge()] * 12)
    return go(repo, ex, gate_flow(repo)), ex


def answer(repo: Path, spec: Any, ex: Any, word: str) -> Any:
    return resume(spec, "T-1", repo, registry(ex), decision=word, settings=NO_SLEEP)


def test_kil_ac9_retry_charges_the_counter_and_spends_no_retry_or_infra_try(repo: Path) -> None:
    # KIL-AC9, KIL-B14
    plain = fail(finding("c-b", "first problem", "p.md", "fix it"))
    out, ex = paused_roomy(repo, plain, killing(plain, SLEEP))
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "command_killed", out.message
    spec = gate_flow(repo)
    before = counters_of(repo, spec)
    assert before["retries"] == 1 and before.get("command_killed", 0) == 0
    again = answer(repo, spec, ex, "retry")
    assert again.exit_code is ExitCode.PAUSED  # the check kills again
    (rec,) = killed_budgets(repo)
    assert rec["used"] == 1 and rec["limit"] == 2 and rec["unit"] == "b"
    assert [r for r in records(repo) if r["kind"] == "budget" and r.get("counter") == "retries"][-1]["used"] == 1
    after = counters_of(repo, spec)
    assert after["command_killed"] == 1 and after["retries"] == 1 and after.get("infra", 0) == 0 # survives the process end
    assert after["human"] == 1


def test_kil_ac9_a_spent_counter_refuses_retry_and_leaves_the_other_answers(repo: Path) -> None:
    # KIL-AC9, KIL-B15
    out, ex = paused_roomy(repo, killing(PASS, SLEEP))
    spec = gate_flow(repo)
    assert answer(repo, spec, ex, "retry").exit_code is ExitCode.PAUSED
    assert answer(repo, spec, ex, "retry").exit_code is ExitCode.PAUSED
    assert [b["used"] for b in killed_budgets(repo)] == [1, 2]
    written = len(records(repo))
    refused = answer(repo, spec, ex, "retry")
    assert refused.exit_code is ExitCode.USAGE, refused.message
    assert "command_killed_retries" in refused.message and "2" in refused.message
    assert len(records(repo)) == written and len(killed_budgets(repo)) == 2
    assert counters_of(repo, spec)["command_killed"] == 2


@pytest.mark.parametrize("word", ["proceed", "back:a", "stop"])
def test_kil_ac9_the_other_answers_are_accepted_with_the_counter_spent(repo: Path, word: str) -> None:
    # KIL-AC9, KIL-B15
    _, ex = paused_roomy(repo, killing(PASS, SLEEP))
    spec = gate_flow(repo)
    for _ in range(2):
        assert answer(repo, spec, ex, "retry").exit_code is ExitCode.PAUSED
    assert answer(repo, spec, ex, word).exit_code is not ExitCode.USAGE


def test_kil_ac9_a_cap_of_zero_refuses_the_first_retry(repo: Path) -> None:
    # KIL-AC9, KIL-B13, KIL-B15
    plan(killing(PASS, SLEEP))
    ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    out = go(repo, ex, gate_flow(repo), flags={"run.command_killed_retries": 0})
    assert out.exit_code is ExitCode.PAUSED
    refused = answer(repo, gate_flow(repo), ex, "retry")
    assert refused.exit_code is ExitCode.USAGE and "command_killed_retries" in refused.message
    assert "0" in refused.message and killed_budgets(repo) == []


def test_kil_ac9_a_later_visit_starts_the_counter_at_zero(repo: Path) -> None:
    # KIL-AC9, KIL-B14
    _, ex = paused_roomy(repo, killing(PASS, SLEEP))
    spec = gate_flow(repo)
    for _ in range(2):
        assert answer(repo, spec, ex, "retry").exit_code is ExitCode.PAUSED
    assert answer(repo, spec, ex, "back:a").exit_code is ExitCode.PAUSED  # the next visit's check kills again
    assert counters_of(repo, spec).get("command_killed", 0) == 0
    assert answer(repo, spec, ex, "retry").exit_code is ExitCode.PAUSED
    assert [b["used"] for b in killed_budgets(repo)] == [1, 2, 1]


# ---- Phase 4: runs alone and the check that follows (KIL-B9 to KIL-B12) ----

def alone_flow(repo: Path, **gate: Any) -> Any:
    units = {"a": Step(prompt="Do {request}", tools=["read"], gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")])),
             "b": Step(prompt="Then {request}", tools=["read"],
                       gate=Gate(check=scenario_check, judge=Judge(stance="V."), criteria=[crit("c-b")],
                                 back_targets=["a"], **gate))}
    return named(Workflow(order=["a", "b"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A step whose check runs napping commands"),
                          allow_commands=["python"]))


def nap_setup(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, naps: dict[str, str],
              calls: list[dict[str, Any]]) -> Path:
    """Commits `nap.py` and the sleep files `naps` (so the base commit holds them) and points the check at its plan."""
    (repo / "nap.py").write_text(NAP)
    for name, text in naps.items():
        (repo / f"nap-{name}.txt").write_text(text)
    subprocess.run(["git", "add", "nap.py", *[f"nap-{n}.txt" for n in naps]], cwd=repo, check=True,
                   capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "naps"], cwd=repo, check=True, capture_output=True)
    log = tmp_path / "naplog.txt"
    plan_file = tmp_path / "napplan.json"
    plan_file.write_text(json.dumps({"calls": calls}))
    monkeypatch.setenv("NAPLOG", str(log))
    monkeypatch.setenv("NAPPLAN", str(plan_file))
    orig = checkmod.git_facts

    def with_base(workdir: Path, base: str = "", base_branch: str = "") -> Any:  # a run with no worktree has no base
        got = orig(workdir, base, base_branch)
        return dataclasses.replace(got, base=got.head) if got is not None and not got.base else got

    monkeypatch.setattr(checkmod, "git_facts", with_base)
    return log


def napped(log: Path) -> list[str]:
    return log.read_text().splitlines() if log.exists() else []


def nap_pause(repo: Path, spec: Any) -> tuple[Any, Any]:
    ex = standin("claude", steps=[A_DONE] * 12, judges=[judge()] * 12)
    return go(repo, ex, spec), ex


def test_kil_ac7_retry_runs_each_killed_command_alone_then_the_check_answers_from_them(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # KIL-AC7, KIL-B9, KIL-B10
    log = nap_setup(repo, tmp_path, monkeypatch, {"a": "hold", "c": "hold", "e": "0"},
                    [{"cmd": "python nap.py a"}, {"cmd": "python nap.py c", "at_base": True},
                     {"cmd": "python nap.py e", "limit": 20}])
    spec = alone_flow(repo, check_timeout_s=60)
    out, ex = nap_pause(repo, spec)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "command_killed", out.message
    assert [e["at_base"] for e in out.payload["command_killed"]] == [False, True]
    before = [c.kind for c in ex.calls]
    log.unlink()
    release(log, "a", "c")
    done = answer(repo, spec, ex, "retry")
    assert done.exit_code is ExitCode.FINISHED, done.message
    assert [c.kind for c in ex.calls] == [*before, "judge"]  # no step session for the retry
    # the second command started after the first had ended; the check started only the command no run alone covered
    assert napped(log) == ["a start", "a end", "c start", "c end", "e start", "e end"]
    rows = [r for r in rows_of(run_dir(state_root_path(repo), "demo", "T-1") / "command_runs.jsonl")
            if r["run"]["limit_s"] == 60]
    assert [(r["run"]["outcome"], r["at_base"]) for r in rows] == [("finished", False), ("finished", True)]
    chk = [r for r in records(repo) if r["kind"] == "check" and r["unit"] == "b"]
    assert chk[-1]["result"] == "PASS" and "0r,0r,0" in chk[-1]["evidence"]


def test_kil_ac7_a_run_alone_is_kept_whatever_its_exit_code_and_reuse(repo: Path, tmp_path: Path) -> None:
    # KIL-AC7, KIL-B10: the exit code is one its prefix lists as never reused
    (repo / "exit3.py").write_text("import sys\nopen('marker.txt', 'a').write('x')\nsys.exit(3)\n")
    ctx = make(repo, tmp_path, None, store=tmp_path / "runs.jsonl", tag="alone")
    ctx.allow = ("python",)
    killed = CommandRun(argv=("python", "exit3.py"), timed_out=True, outcome="killed", prefix="python",
                        output_path="").to_json()
    got = run_alone(ctx, killed, tmp_path / "alone" / "1.out", 20)
    assert got is not None and got.exit_code == 3 and got.finished and got.limit_s == 20
    assert [r["run"]["exit_code"] for r in rows_of(tmp_path / "runs.jsonl")] == [3]  # the row, whatever the exit code
    later = make(repo, tmp_path, None, store=tmp_path / "runs.jsonl", tag="later")
    later.allow, later.alone = ("python",), [got]
    later.no_reuse_exit_codes = {"python": (3,)}
    for reuse in (True, False):
        r = later.run("python exit3.py", reuse=reuse)
        assert r.reused and r.exit_code == 3
    assert (repo / "marker.txt").read_text() == "x"  # no second process
    other = later.run("python exit3.py", python_path=["."], reuse=True)  # another Python path is another command
    assert not other.reused


def test_kil_ac7_a_command_that_no_longer_resolves_is_left_out(repo: Path, tmp_path: Path) -> None:
    # KIL-AC7, KIL-B9
    ctx = make(repo, tmp_path, None, store=tmp_path / "runs.jsonl", tag="gone")
    ctx.allow = ("python",)
    killed = CommandRun(argv=("rm", "x"), timed_out=True, outcome="killed", prefix="rm").to_json()
    assert run_alone(ctx, killed, tmp_path / "alone" / "1.out", 20) is None


@pytest.mark.parametrize("listed,returned", [(True, False), (False, True)], ids=["listed", "not-listed"])
def test_kil_ac7_a_run_alone_with_a_no_reuse_exit_code_is_kept_and_never_returned_as_reused(
        repo: Path, tmp_path: Path, listed: bool, returned: bool) -> None:
    # KIL-AC7, KIL-B9 (the row of each run whatever its exit code) and CHK-B13 (never reused): the row is flagged, and a
    # later `reuse=True` call over the same key does not get it
    (repo / "exit3.py").write_text("import sys\nsys.exit(3)\n")
    store = tmp_path / "runs.jsonl"
    ctx = make(repo, tmp_path, None, store=store, tag="alone")
    ctx.allow = ("python",)
    ctx.no_reuse_exit_codes = {"python": (3,)} if listed else {}
    killed = CommandRun(argv=("python", "exit3.py"), timed_out=True, outcome="killed", prefix="python").to_json()
    got = run_alone(ctx, killed, tmp_path / "alone" / "1.out", 20)
    assert got is not None and got.exit_code == 3
    assert len(rows_of(store)) == 1  # the row is there either way
    cmd = ctx.resolve("python exit3.py")
    assert not isinstance(cmd, checkmod.CommandRefusal)
    hit = checkmod._stored(store, reuse_key(cmd, ctx.workdir))
    assert (hit is not None) is returned


def test_kil_ac7_a_command_with_redacted_recorded_arguments_is_not_run_alone(repo: Path, tmp_path: Path) -> None:
    # KIL-AC7, KIL-B9: the recorded argument list went through the scrubber; it is not the command that was killed
    (repo / "mark.py").write_text("open('marker.txt', 'w').write('x')\n")
    ctx = make(repo, tmp_path, None, store=tmp_path / "runs.jsonl", tag="redacted")
    ctx.allow = ("python",)
    killed = CommandRun(argv=("python", "mark.py", "token=[redacted]"), timed_out=True, outcome="killed",
                        prefix="python").to_json()
    assert run_alone(ctx, killed, tmp_path / "alone" / "1.out", 20) is None
    assert not (repo / "marker.txt").exists() and rows_of(tmp_path / "runs.jsonl") == []  # nothing ran, nothing stored


def test_kil_ac7_a_command_that_could_not_be_run_alone_is_named_in_the_check_record(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # KIL-AC7, KIL-B9: a command left out of the runs alone is reported, not dropped without a word; the check meets it
    secret = "token=abcdefgh1"  # the scrubber redacts it in the recorded argument list
    log = nap_setup(repo, tmp_path, monkeypatch, {secret: "hold"}, [{"cmd": f"python nap.py {secret}"}])
    spec = alone_flow(repo, check_timeout_s=60)
    out, ex = nap_pause(repo, spec)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "command_killed", out.message
    assert "[redacted]" not in json.dumps(out.payload)
    log.unlink()
    again = answer(repo, spec, ex, "retry")
    assert again.exit_code is ExitCode.PAUSED and again.payload["reason"] == "command_killed", again.message
    last = [r for r in records(repo) if r["kind"] == "check" and r["unit"] == "b"][-1]
    assert any("could not be run alone" in n for n in last["notes"])
    assert napped(log) == [f"{secret} start"]  # the check started it once under its own limit; no run alone ran


def test_kil_ac7_a_failing_exit_in_a_run_alone_goes_to_the_checks_verdict(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # KIL-AC7, KIL-B11 (AC 6): the base comparison reads the runs alone, and its failure retries the step
    log = nap_setup(repo, tmp_path, monkeypatch, {"f": "hold 1", "g": "hold 0"},
                    [{"cmd": "python nap.py f"}, {"cmd": "python nap.py g", "at_base": True}])
    spec = alone_flow(repo, check_timeout_s=60)
    out, ex = nap_pause(repo, spec)
    assert out.payload["reason"] == "command_killed", out.message
    steps = [c.kind for c in ex.calls].count("step")
    release(log, "f", "g")
    after = answer(repo, spec, ex, "retry")
    assert (after.payload or {}).get("reason") != "command_killed", after.message
    chk = [r for r in records(repo) if r["kind"] == "check" and r["unit"] == "b"]
    assert chk[0]["reason"] == "command_killed"
    assert chk[1]["result"] == "FAIL" and chk[1]["environmental"] is False and chk[1].get("reason") is None
    assert "1r,0r" in chk[1]["evidence"]
    retries = [r for r in records(repo) if r["kind"] == "budget" and r.get("counter") == "retries"]
    assert retries and retries[0]["used"] == 1  # the step's retry, spent by the check's verdict
    assert [c.kind for c in ex.calls].count("step") > steps  # the step runs again after the check's verdict


def test_kil_ac8_a_kill_in_a_run_alone_pauses_again_with_no_check(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # KIL-AC8, KIL-B12: the first command finishes alone, the second is killed again
    log = nap_setup(repo, tmp_path, monkeypatch, {"a": "hold", "b": "hold"},
                    [{"cmd": "python nap.py a"}, {"cmd": "python nap.py b"}])
    waited = limit(4)  # the second run alone is killed at the gate's limit: the test waits it out once
    spec = alone_flow(repo, check_timeout_s=waited)
    out, ex = nap_pause(repo, spec)
    assert out.payload["reason"] == "command_killed" and len(out.payload["command_killed"]) == 2
    checks = len([r for r in records(repo) if r["kind"] == "check"])
    calls = len(ex.calls)
    release(log, "a")
    again = answer(repo, spec, ex, "retry")
    assert again.exit_code is ExitCode.PAUSED and again.payload["reason"] == "command_killed", again.message
    (entry,) = again.payload["command_killed"]
    assert entry["limit_s"] == waited and entry["prefix"] == "python" and entry["at_base"] is False
    assert len([r for r in records(repo) if r["kind"] == "check"]) == checks  # no check record for that retry
    assert len(ex.calls) == calls
    (repo / "nap-b.txt").write_text("0")
    log.unlink()
    done = answer(repo, spec, ex, "retry")
    assert done.exit_code is ExitCode.FINISHED, done.message
    assert napped(log) == ["b start", "b end"]  # the first command's run alone was kept, not run again
    last = [r for r in records(repo) if r["kind"] == "check" and r["unit"] == "b"][-1]
    assert last["result"] == "PASS" and "0r,0r" in last["evidence"]


def joined_flow() -> Any:
    from .test_map_concurrent import concurrent

    spec = concurrent(tools=("read", "write"), check=joined_nap, item_gate={"check_timeout_s": 60})
    return dataclasses.replace(spec, allow_commands=("python",))


def test_kil_ac7_a_killed_joined_map_check_runs_again_after_retry_and_decides(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # KIL-AC7, KIL-B9, KIL-B10, KIL-B11: a concurrent map's joined check is killed; `retry` runs the command alone and
    # then the check, which answers from it and decides; the map is not passed with no check verdict
    from .test_map_concurrent import go as go_map
    from .test_map_concurrent_writers import TWO, Writes, recs_of
    from .test_writer_branches import worktrees_root

    (repo / "nap.py").write_text(NAP)
    (repo / "nap-j.txt").write_text("hold")
    subprocess.run(["git", "add", "nap.py", "nap-j.txt"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "naps"], cwd=repo, check=True, capture_output=True)
    log = tmp_path / "naplog.txt"
    monkeypatch.setenv("NAPLOG", str(log))
    spec = joined_flow()
    ex = Writes(TWO, {"p1": {"one.txt": "1\n"}, "p2": {"two.txt": "2\n"}})
    out = go_map(repo, spec, ex)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "command_killed", out.message
    assert out.payload["unit"] == "phase" and out.payload["item"] is None
    (entry,) = out.payload["command_killed"]
    assert entry["prefix"] == "python" and entry["limit_s"] == 1
    log.unlink(missing_ok=True)
    (worktrees_root(repo) / "demo--M-1" / "nap-j.txt").write_text("0")  # the next run finishes
    rest = standin("claude", steps=[reply("Joined.", session_id="join")], judges=[judge()])
    done = resume(spec, "M-1", repo, registry(rest), decision="retry", settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, (done.message, done.payload)
    assert [c.kind for c in rest.calls][0] == "step"  # no step of the map ran again; the next unit's session is first
    assert napped(log) == ["j start", "j end"]  # the command ran alone once; the check started no second process
    joined = [r for r in recs_of(repo, "check") if r["unit"] == "phase" and r["item"] is None]
    assert [r["result"] for r in joined] == ["FAIL", "PASS"]  # the second check ran and decided
    assert joined[0]["reason"] == "command_killed" and joined[1]["evidence"].split("\n")[0] == "joined 0r"



def test_kil_ac7_a_killed_check_of_a_concurrent_map_item_starts_no_step_session_on_retry(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # KIL-AC7, KIL-B9: the check of one item of a concurrent map is killed; `retry` named for the item runs the command
    # alone and then the item's check, and the item's step does not run again
    from .test_map_concurrent import concurrent
    from .test_map_concurrent import go as go_map
    from .test_map_concurrent_writers import TWO, Writes, recs_of

    (repo / "nap.py").write_text(NAP)
    (repo / "nap-p1.txt").write_text("hold")
    (repo / "nap-p2.txt").write_text("0")
    subprocess.run(["git", "add", "nap.py", "nap-p1.txt", "nap-p2.txt"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "naps"], cwd=repo, check=True, capture_output=True)
    log = tmp_path / "naplog.txt"
    monkeypatch.setenv("NAPLOG", str(log))
    spec = dataclasses.replace(concurrent(tools=("read", "write"), check=item_nap, item_gate={"check_timeout_s": 60}),
                               allow_commands=("python",))
    ex = Writes(TWO, {"p1": {"one.txt": "1\n"}, "p2": {"two.txt": "2\n"}})
    out = go_map(repo, spec, ex)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "command_killed", out.message
    assert out.payload["item"] == "p1" and out.payload["slot"] == "phase.p1"
    before = len(ex.calls)
    log.unlink(missing_ok=True)
    release(log, "p1")
    done = resume(spec, "M-1", repo, registry(ex), decision="retry",
                  settings=dataclasses.replace(NO_SLEEP, unit="phase.p1"))
    assert done.exit_code is ExitCode.FINISHED, (done.message, done.payload)
    assert ("step", "phase", "p1") not in ex.calls[before:], ex.calls[before:]  # no step session for the retry
    assert napped(log) == ["p1 start", "p1 end"]  # the command ran alone once; the check started no second process
    checks = [(r["result"], r.get("reason"), r["evidence"].split("\n")[0])
              for r in recs_of(repo, "check") if r["unit"] == "phase" and r["item"] == "p1"]
    assert checks == [("FAIL", "command_killed", "item -9"), ("PASS", None, "item 0r")]
