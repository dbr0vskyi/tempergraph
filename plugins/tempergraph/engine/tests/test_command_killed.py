"""Killed commands (KIL-B1 to KIL-B17): the row a kill leaves, its fields, and that it is never reused."""

from __future__ import annotations

import dataclasses
import json
import subprocess
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Gate, Judge, Routing, Step, Workflow, callable_ref
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding, Criterion, GateSpec
from tempergraph.executors.standins import standin
from tempergraph.run import check_worker
from tempergraph.run.check_worker import run_in_worker
from tempergraph.run.checks import _store, reuse_key
from tempergraph.run.commands import CommandRun
from tempergraph.run.runner import resume, start
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import crit, named
from .test_check_at_base import commit, make
from .test_gate_back import A_DONE, PASS, _load, _state, _state_file, fail, finding, plan  # noqa: F401
from .test_run import NO_SLEEP, go, judge, records, registry
from .test_script_cache import run_flow, script_only, seeded

SLOW = "python -m timeit -n 1000000000 pass"  # runs far past any limit of these tests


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


def kills_then_outlives(ctx: Any) -> CheckResult:
    ctx.run(SLOW, timeout_s=2, reuse=True)
    time.sleep(60)
    return CheckResult(result="PASS")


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
    # KIL-AC1, KIL-B1: the check kills a command, then outlives the worker's limit
    repo, base = base_repo
    monkeypatch.setattr(check_worker, "WORKER_GRACE_S", 1)
    store = tmp_path / "runs.jsonl"
    ctx = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "bases")
    res, notes = run_in_worker(gate(kills_then_outlives, timeout=8), ctx)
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


def killing_check(ctx: Any) -> CheckResult:
    """The planned check of test_gate_back, which first runs the commands the plan lists under `kill`."""
    state = _load()
    state["checked"] += 1
    _state().write_text(json.dumps(state))
    got = state["plan"][min(state["checked"], len(state["plan"])) - 1]
    if ctx.git is not None and not ctx.git.base:  # a run with no worktree has no base commit: take the head
        ctx.git = dataclasses.replace(ctx.git, base=ctx.git.head)
    for k in got.get("kill", []):
        if k.get("first"):  # a finished run of the same command, stored, for `last_finished_s`
            ctx.run(k["cmd"], timeout_s=20, reuse=True, at_base=k.get("at_base", False))
        ctx.run(k["cmd"], timeout_s=1, at_base=k.get("at_base", False))
    return CheckResult(result=got["result"], evidence="evidence", environmental=got.get("environmental", False),
                       findings=[CheckFinding(**f) for f in got["findings"]])


def hanging_check(ctx: Any) -> CheckResult:
    ctx.run("sleep 30", timeout_s=1)
    time.sleep(60)
    return CheckResult(result="PASS")


def killing(result: dict[str, Any], *kills: dict[str, Any]) -> dict[str, Any]:
    return {**result, "kill": list(kills)}


def gate_flow(repo: Path, check: Any = killing_check, **gate: Any) -> Any:
    sub = repo / "sub"
    if not sub.exists():  # the folder is in the base commit, for a command at the base
        sub.mkdir()
        (sub / "inner.txt").write_text("inner\n")
        subprocess.run(["git", "add", "sub"], cwd=repo, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-q", "-m", "sub"], cwd=repo, check=True, capture_output=True)
    units = {"a": Step(prompt="Do {request}", tools=["read"], gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")])),
             "b": Step(prompt="Then {request}", tools=["read"],
                       gate=Gate(check=check, judge=Judge(stance="V."), criteria=[crit("c-b")],
                                 back_targets=["a"], **gate))}
    return named(Workflow(order=["a", "b"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A step whose check kills commands"),
                          allow_commands=["sleep"]))


SLEEP = {"cmd": "sleep 30"}


def paused_on_kill(repo: Path, *results: dict[str, Any]) -> tuple[Any, Any]:
    plan(*results)
    ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    return go(repo, ex, gate_flow(repo)), ex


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
    # KIL-AC5, KIL-B6, KIL-B7
    two = killing(fail(finding("c-b", "p")), {"cmd": "cd sub && sleep 30"},
                  {"cmd": "sleep 2", "first": True, "at_base": True})
    out, _ = paused_on_kill(repo, two)
    assert out.payload["reason"] == "command_killed"
    entries = out.payload["command_killed"]
    assert [e["prefix"] for e in entries] == ["sleep", "sleep"], entries
    assert [e["cwd"] for e in entries] == ["sub", None]
    assert [e["at_base"] for e in entries] == [False, True]
    assert all(e["limit_s"] == 1 and e["elapsed_s"] >= 1 for e in entries)
    assert entries[0]["last_finished_s"] is None
    assert entries[1]["last_finished_s"] is not None and entries[1]["last_finished_s"] >= 1.5
    assert "30" not in json.dumps(entries)  # no argument text
    assert set(entries[0]) == {"prefix", "cwd", "at_base", "limit_s", "elapsed_s", "last_finished_s"}
    (rec,) = [r for r in records(repo) if r["kind"] == "pause"]
    assert rec["command_killed"] == entries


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

