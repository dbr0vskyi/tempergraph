"""A check preview leaves a command that cannot finish to the gate (LTG-B1 to LTG-B7); phase 1: the marker fields and
the share reaching the check worker."""
from __future__ import annotations

import dataclasses
import json
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import callable_ref
from tempergraph.contracts import GateSpec
from tempergraph.run.check_worker import _context_from, context_doc
from tempergraph.run.checks import CheckContext, _store, command_run_from, reuse_key
from tempergraph.run.commands import CommandRun

from .test_check_at_base import commit, make


def _gate() -> GateSpec:
    return GateSpec(check=callable_ref(command_run_from))


def test_ltg_ac1_a_left_run_goes_through_its_json_form_and_back(tmp_path: Path) -> None:  # LTG-AC1 (LTG-B1, LTG-B5), AC 1
    run = CommandRun(argv=("sleep", "9"), not_started=True, left_to_gate=True, recorded_s=40.0, prefix="sleep",
                     cwd="sub", limit_s=12.5)
    doc = run.to_json()
    assert doc["left_to_gate"] is True and doc["recorded_s"] == 40.0
    back = command_run_from(doc)
    assert back.left_to_gate is True and back.recorded_s == 40.0 and back.not_started
    assert back.prefix == "sleep" and back.cwd == "sub" and back.limit_s == 12.5


def test_ltg_ac1_a_run_of_an_older_document_is_not_left(tmp_path: Path) -> None:  # LTG-AC1 (LTG-B1), AC 1
    back = command_run_from({"argv": ["sleep", "1"], "finished": True, "exit_code": 0})
    assert back.left_to_gate is False and back.recorded_s is None


def _preview(repo: Path, tmp_path: Path, base: str | None, store: Path | None, *, visit: int = 1, item: str = "i1",
             tag: str = "a", left_s: float = 120, share: float = 0.8) -> CheckContext:
    ctx = make(repo, tmp_path, base, store=store, visit=visit, tag=tag, base_dir=tmp_path / f"bases-{tag}")
    ctx.allow = (*ctx.allow, "sleep", "python count.py")
    ctx.preview, ctx.item, ctx.defer_share = True, item, share
    ctx.deadline_at = time.monotonic() + left_s
    return ctx


def _record(store: Path, argv: tuple[str, ...], seconds: float, *, killed: bool = False, at_base: bool = False,
            limit: float = 100, meta: dict[str, Any] | None = None) -> None:
    r = CommandRun(argv=argv, exit_code=-9 if killed else 0, finished=not killed, timed_out=killed,
                   outcome="killed" if killed else "finished", limit_s=limit, duration_s=seconds, prefix=argv[0])
    _store(store, "k", r, at_base=at_base, meta=meta)


def _rows(store: Path) -> list[dict[str, Any]]:
    if not store.exists():
        return []
    return [json.loads(ln) for ln in store.read_text().splitlines() if ln.strip()]


@pytest.fixture
def counting(repo: Path) -> Path:
    commit(repo, "count.py", "import pathlib\nwith open(pathlib.Path(__file__).parent / '.count', 'a') as f:\n"
                             "    f.write('x\\n')\n")
    return repo / ".count"


def _starts(counter: Path) -> int:
    return len(counter.read_text().splitlines()) if counter.exists() else 0


@pytest.fixture
def base_repo(repo: Path) -> tuple[Path, str]:
    base = commit(repo, "sub/inner.txt", "inner\n")
    commit(repo, "later.txt", "later\n")
    return repo, base


def test_ltg_ac1_a_command_with_no_time_left_is_left_with_no_process_and_no_row(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # LTG-AC1 (LTG-B1), AC 1
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    for at_base in (False, True):
        ctx = _preview(repo, tmp_path, base, store, left_s=3, tag=str(at_base))
        r = ctx.run("sleep 1", timeout_s=60, min_start_s=10, at_base=at_base)
        ctx.cleanup()
        assert r.left_to_gate and r.not_started and r.prefix == "sleep" and r.cwd is None and r.at_base is at_base
        assert r.limit_s is not None and 2 < r.limit_s <= 3 and not r.finished
        assert ctx.runs == [r]
    assert _rows(store) == []


def test_ltg_ac6_the_gate_does_not_leave_a_command_for_lack_of_time(base_repo: tuple[Path, str],
                                                                    tmp_path: Path) -> None:  # LTG-AC6 (LTG-B6), AC 4
    repo, base = base_repo
    ctx = _preview(repo, tmp_path, base, None, left_s=3)
    ctx.preview = False
    r = ctx.run("sleep 1", min_start_s=10)
    assert r.not_started and not r.left_to_gate


def test_ltg_ac3_a_command_whose_latest_record_will_not_finish_is_left(base_repo: tuple[Path, str],
                                                                       counting: Path, tmp_path: Path) -> None:
    # LTG-AC3, LTG-AC1 (LTG-B3, LTG-B1), AC 3
    repo, base = base_repo
    argv = ("python", "count.py")
    for at_base, killed, seconds in ((False, True, 100.0), (True, True, 100.0), (False, False, 60.0)):
        store = tmp_path / f"runs-{at_base}-{killed}-{seconds}.jsonl"
        _record(store, argv, seconds, killed=killed, at_base=at_base)
        ctx = _preview(repo, tmp_path, base, store, share=0.5, tag=f"{at_base}{killed}{seconds}")
        r = ctx.run("python count.py", timeout_s=100)
        assert r.left_to_gate and r.not_started and r.recorded_s == seconds and r.limit_s == 100, (at_base, killed)
        assert r.prefix == "python count.py" and len(_rows(store)) == 1
    assert _starts(counting) == 0


def test_ltg_ac3_a_finished_record_within_the_share_no_record_and_an_old_row_start_the_command(
        base_repo: tuple[Path, str], counting: Path, tmp_path: Path) -> None:  # LTG-AC3 (LTG-B3), AC 3
    repo, base = base_repo
    argv = ("python", "count.py")
    within = tmp_path / "within.jsonl"
    _record(within, argv, 50.0)
    cases = {"within": within, "none": tmp_path / "none.jsonl", "dir": tmp_path}  # a folder is an unreadable store
    for name, store in cases.items():
        ctx = _preview(repo, tmp_path, base, store, share=0.5, tag=name)
        r = ctx.run("python count.py", timeout_s=100)
        assert r.finished and not r.left_to_gate, name
    assert _starts(counting) == 3


def test_ltg_ac3_a_reusable_run_answers_before_any_deferral(base_repo: tuple[Path, str], counting: Path,
                                                            tmp_path: Path) -> None:  # LTG-AC3 (LTG-B3, CHK-B13), AC 3
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx = _preview(repo, tmp_path, base, store, share=0.5)
    cmd = ctx.resolve("python count.py")
    done = CommandRun(argv=("python", "count.py"), exit_code=0, finished=True, outcome="finished", limit_s=100,
                      duration_s=99.0, prefix="python count.py")
    _store(store, reuse_key(cmd, repo), done)  # type: ignore[arg-type]
    r = ctx.run("python count.py", timeout_s=100, reuse=True)
    assert r.reused and not r.left_to_gate and _starts(counting) == 0


SLOW = "python -m timeit -n 1000000000 pass"


def test_ltg_ac2_a_command_a_preview_killed_is_left_for_the_rest_of_the_visit(base_repo: tuple[Path, str],
                                                                              tmp_path: Path) -> None:
    # LTG-AC2, LTG-AC1 (LTG-B2), AC 2
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    first = _preview(repo, tmp_path, base, store, tag="1")
    killed = first.run(SLOW, timeout_s=2)
    assert killed.timed_out and not killed.left_to_gate
    (row,) = _rows(store)
    assert row["preview"] is True and (row["unit"], row["item"], row["visit"]) == ("draft", "i1", 1)
    second = _preview(repo, tmp_path, base, store, tag="2")  # another attempt: a worker, a context of its own
    r = second.run(SLOW, timeout_s=2)
    assert r.left_to_gate and r.not_started and r.recorded_s is not None and r.recorded_s >= 2
    _record(store, ("python", "-m", "timeit", "-n", "1000000000", "pass"), 1.0, limit=100)  # the gate finished it
    third = _preview(repo, tmp_path, base, store, tag="3")
    assert third.run(SLOW, timeout_s=2).left_to_gate
    assert len(_rows(store)) == 2
    later = tmp_path / "later.jsonl"  # a copy, since each start below is killed and leaves its own row
    later.write_text(store.read_text())
    other_item = _preview(repo, tmp_path, base, store, tag="4", item="i2")  # not this item's kill: the latest record
    assert not other_item.run(SLOW, timeout_s=2).left_to_gate
    next_visit = _preview(repo, tmp_path, base, later, tag="5", visit=2)  # latest record finished within the share
    assert not next_visit.run(SLOW, timeout_s=2).left_to_gate


def test_ltg_ac6_the_gate_starts_a_command_a_preview_killed_or_left(base_repo: tuple[Path, str], counting: Path,
                                                                    tmp_path: Path) -> None:  # LTG-AC6 (LTG-B6), AC 4
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    meta = {"preview": True, "unit": "draft", "item": "i1", "visit": 1}
    _record(store, ("python", "count.py"), 100.0, killed=True, meta=meta)
    gate = _preview(repo, tmp_path, base, store)
    gate.preview = False
    r = gate.run("python count.py", timeout_s=100, reuse=True)
    assert r.finished and not r.left_to_gate and _starts(counting) == 1


def check(ctx: Any) -> Any:
    from tempergraph.api import CheckResult
    from tempergraph.contracts import CheckFinding

    ctx.run(SLOW, timeout_s=2)
    return CheckResult(result="PASS", evidence="ok", findings=[CheckFinding(status="pass", criterion="c1")])


def test_ltg_ac6_a_gate_kill_of_a_command_a_preview_killed_pauses_as_command_killed(repo: Path) -> None:
    # LTG-AC6 (LTG-B6, KIL-B4), AC 4
    from tempergraph.api import Gate, Judge, Routing, Step, Workflow
    from tempergraph.constants import ExitCode
    from tempergraph.run.runner import start

    from .fixtures.workflows import crit, named
    from .test_run import NO_SLEEP, registry
    from .test_self_check import Previewing

    units = {"expand": Step(prompt="Expand {request}", tools=["read", "write"], self_check=True,
                            gate=Gate(check=check, judge=Judge(stance="V."), criteria=[crit("c1")]))}
    spec = named(Workflow(order=["expand"], units=units, issue_repository="acme/x",
                          routing=Routing(description="Expand a plan")))
    spec = dataclasses.replace(spec, allow_commands=("python -m timeit",))
    ex = Previewing(repo, 1)
    (repo / ".gitignore").write_text("plan.md\n")
    out = start(spec, "S-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.PAUSED and (out.payload or {}).get("reason") == "command_killed", out.message
    from tempergraph.store.layout import run_dir, state_root_path
    rows = _rows(run_dir(state_root_path(repo), "demo", "S-1") / "command_runs.jsonl")
    assert [bool(r.get("preview")) for r in rows] == [True, False]  # the gate's context started it and left no preview mark


def test_ltg_ac4_the_share_reaches_the_worker_context(tmp_path: Path) -> None:  # LTG-AC4 (LTG-B4), AC 3
    ctx = CheckContext(unit="draft", workdir=tmp_path, request={}, defer_share=0.5)
    doc = context_doc(_gate(), ctx)
    assert doc["context"]["defer_share"] == 0.5
    assert _context_from(doc).defer_share == 0.5
    del doc["context"]["defer_share"]
    assert _context_from(doc).defer_share == 0.8


# --- phase 3: what a preview prints and records (LTG-B5, LTG-B7) ---

FAST = "python -m timeit -n 1 pass"


def four(ctx: Any) -> Any:
    """Asks for a started command, one answered from an earlier run, one killed and one left for lack of time."""
    from tempergraph.api import CheckResult
    from tempergraph.contracts import CheckFinding

    ctx.run(FAST, timeout_s=30, reuse=True)
    ctx.run(FAST, timeout_s=30, reuse=True)
    ctx.run(SLOW, timeout_s=2)
    ctx.run("python -m timeit -n 2 pass", timeout_s=30, min_start_s=10**6)
    left = any(r.left_to_gate for r in ctx.runs)
    finding = CheckFinding(status="maybe" if left else "pass", criterion="c1", place="x", message="m")
    return CheckResult(result="MAYBE" if left else "PASS", evidence="e", findings=[finding])


def none(ctx: Any) -> Any:
    from tempergraph.api import CheckResult
    from tempergraph.contracts import CheckFinding

    return CheckResult(result="PASS", evidence="e", findings=[CheckFinding(status="pass", criterion="c1")])


def _preview_run(repo: Path, check_fn: Any, calls: int) -> Any:
    from tempergraph.api import Gate, Judge, Routing, Step, Workflow
    from tempergraph.run.runner import start

    from .fixtures.workflows import crit, named
    from .test_run import NO_SLEEP, registry
    from .test_self_check import Previewing

    units = {"expand": Step(prompt="Expand {request}", tools=["read", "write"], self_check=True,
                            gate=Gate(check=check_fn, judge=Judge(stance="V."), criteria=[crit("c1")]))}
    spec = named(Workflow(order=["expand"], units=units, issue_repository="acme/x",
                          routing=Routing(description="Expand a plan")))
    spec = dataclasses.replace(spec, allow_commands=("python -m timeit",))
    ex = Previewing(repo, calls)
    (repo / ".gitignore").write_text("plan.md\n")
    start(spec, "S-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    return ex


def _records(repo: Path) -> list[dict[str, Any]]:
    from tempergraph.store.layout import run_dir, state_root_path

    p = run_dir(state_root_path(repo), "demo", "S-1") / "run.jsonl"
    return [r for r in map(json.loads, p.read_text().splitlines()) if r["kind"] == "self_check"]


def test_ltg_ac5_ltg_ac7_a_preview_prints_what_it_did_not_finish_and_counts_its_commands(repo: Path) -> None:
    # LTG-AC5, LTG-AC7 (LTG-B5, LTG-B7), AC 1, AC 6
    ex = _preview_run(repo, four, 2)
    (_, first), (_, second) = ex.seen
    assert "MAYBE" in first and "not finished" in first and "the gate runs it" in first
    assert "python -m timeit" in first and "none recorded" in first and "2 s given" in first
    assert "1000000000" not in first and "-n 2" not in first  # no argument text
    assert "not finished" in second and "recorded run" in second and "1000000000" not in second
    # PRM-AC11, LTG-AC5: the prompt tells the session what to do with a command "the preview reports as left to the
    # gate", so each line the preview prints for such a command holds those words, for a kill and for a command not started
    assert ex.request is not None and "the preview reports as left to the gate" in ex.request.prompt
    lines = [ln for ln in (first + second).splitlines() if ln.startswith("not finished")]
    assert len(lines) == 4 and all("left to the gate" in ln for ln in lines), lines
    assert [("killed at its limit" in ln) for ln in lines] == [True, False, False, False], lines
    r1, r2 = _records(repo)
    assert r1["commands"] == {"run": 1, "reused": 1, "killed": 1, "left_to_gate": 1}
    # the session wrote plan.md between the calls, so the tree changed and the first command started again
    assert r2["commands"] == {"run": 1, "reused": 1, "killed": 0, "left_to_gate": 2}
    assert r1["findings"] == {"pass": 0, "fail": 0, "maybe": 1} and r1["duration_s"] >= 0
    from tempergraph.store.layout import run_dir, state_root_path

    rows = _rows(run_dir(state_root_path(repo), "demo", "S-1") / "command_runs.jsonl")
    assert sum(1 for r in rows if r["run"].get("outcome") == "killed" and r.get("preview")) == 1  # none for call 2


def test_ltg_ac5_a_command_left_on_a_finished_record_prints_the_recorded_seconds(tmp_path: Path) -> None:
    # LTG-AC5 (LTG-B5), AC 1
    from tempergraph.run.checks import unfinished_commands

    store = tmp_path / "runs.jsonl"
    argv = ("make", "test", "-j", "4")
    _store(store, "k", CommandRun(argv=argv, exit_code=0, finished=True, outcome="finished", limit_s=100,
                                  duration_s=40.0, prefix="make test", cwd="sub"))
    left = {"argv": list(argv), "prefix": "make test", "cwd": "sub", "limit_s": 50.0, "left_to_gate": True,
            "not_started": True, "recorded_s": 40.0}
    (e,) = unfinished_commands([left, {"argv": ["x"], "finished": True}], store)
    assert e["prefix"] == "make test" and e["cwd"] == "sub" and e["last_finished_s"] == 40.0 and e["left"] is True
    assert e["recorded_s"] == 40.0 and "argv" not in e and "-j" not in json.dumps(e)


def test_ltg_ac7_the_counts_come_from_the_runs_of_the_call() -> None:  # LTG-AC7 (LTG-B7), AC 6
    from tempergraph.run.checks import command_counts

    runs = [{"finished": True}, {"reused": True, "finished": True}, {"timed_out": True},
            {"left_to_gate": True, "not_started": True}]
    assert command_counts(runs) == {"run": 1, "reused": 1, "killed": 1, "left_to_gate": 1}
    assert command_counts([]) == {"run": 0, "reused": 0, "killed": 0, "left_to_gate": 0}


def test_ltg_ac7_a_call_that_asks_for_no_command_counts_zero(repo: Path) -> None:  # LTG-AC7 (LTG-B7), AC 6
    ex = _preview_run(repo, none, 1)
    assert "not finished" not in ex.seen[0][1]
    (r,) = _records(repo)
    assert r["commands"] == {"run": 0, "reused": 0, "killed": 0, "left_to_gate": 0}
    assert r["findings"] == {"pass": 1, "fail": 0, "maybe": 0}


def test_ltg_ac5_a_worker_ended_at_its_limit_prints_no_not_finished_line(repo: Path,
                                                                        monkeypatch: pytest.MonkeyPatch) -> None:
    # LTG-AC5, LTG-AC7 (LTG-B5, LTG-B7, CHK-B15), AC 1, AC 6
    from tempergraph.api import CheckResult
    from tempergraph.run import selfcheck

    def ended(doc: Any, workdir: Any, timeout_s: Any, key: Any) -> Any:
        return CheckResult(result="FAIL", evidence="check worker ended at its limit of 1 s",
                           environmental=True), ["check_worker_limit"]

    monkeypatch.setattr(selfcheck, "run_doc", ended)
    ex = _preview_run(repo, four, 1)
    assert "FAIL" in ex.seen[0][1] and "not finished" not in ex.seen[0][1]
    (r,) = _records(repo)
    assert r["commands"] == {"run": 0, "reused": 0, "killed": 0, "left_to_gate": 0}


# --- the whole path: the setting, the ticket, the worker, the print, the record and the gate (LTG-B3 to LTG-B7) ---

NAPS = "python naps.py"


def napping(ctx: Any) -> Any:
    """Asks for the declared script with reuse; a run left to the gate is a `maybe`, a failing exit a `fail`."""
    from tempergraph.api import CheckResult
    from tempergraph.contracts import CheckFinding

    r = ctx.run(NAPS, timeout_s=100, reuse=True)
    status = "maybe" if r.left_to_gate else "pass" if r.finished and r.exit_code == 0 else "fail"
    return CheckResult(result={"maybe": "MAYBE", "pass": "PASS", "fail": "FAIL"}[status],
                       evidence=f"preview={ctx.preview} left={r.left_to_gate} reused={r.reused}",
                       findings=[CheckFinding(status=status, criterion="c1", place="naps.py", message="the script")])


def test_ltg_ac3_ltg_ac6_a_script_recorded_over_the_share_is_left_by_the_next_preview_and_started_once_by_the_gate(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # LTG-AC3, LTG-AC5, LTG-AC6, LTG-AC7 (LTG-B3 to LTG-B7), AC 3, AC 4, AC 7: nothing is seeded by hand. The share
    # is the run's setting, the record is the row the first preview's own run left, and every call goes through the
    # ticket and a check worker. The script naps 1.5 s; the share 0.01 of its 100 s is 1 s.
    from tempergraph.api import Gate, Judge, Routing, Step, Workflow
    from tempergraph.constants import ExitCode
    from tempergraph.run.runner import RunSettings, start
    from tempergraph.store.layout import run_dir, state_root_path

    from .fixtures.workflows import crit, named
    from .test_run import registry
    from .test_self_check import Previewing

    counter = tmp_path / "starts.txt"
    monkeypatch.setenv("NAPS_COUNT", str(counter))
    commit(repo, "naps.py", "import os, time\nwith open(os.environ['NAPS_COUNT'], 'a') as f:\n    f.write('x\\n')\n"
                            "time.sleep(1.5)\n")
    units = {"expand": Step(prompt="Expand {request}", tools=["read", "write"], self_check=True,
                            gate=Gate(check=napping, judge=Judge(stance="V."), criteria=[crit("c1")]))}
    spec = dataclasses.replace(named(Workflow(order=["expand"], units=units, issue_repository="acme/x",
                                              routing=Routing(description="Expand a plan"))),
                               allow_commands=(NAPS,))
    ex = Previewing(repo, 2)  # the session changes the tree between its two previews
    (repo / ".gitignore").write_text("plan.md\n")
    out = start(spec, "S-1", {"request": "x"}, repo, registry(ex),
                RunSettings(sleep=lambda s: None, flags={"run.self_check_defer_share": 0.01}))
    assert out.exit_code is ExitCode.FINISHED, out.message
    (_, first), (_, second) = ex.seen
    assert "self-check 1 of 3: PASS" in first and "not finished" not in first  # no record: it starts
    assert "self-check 2 of 3: MAYBE" in second and "FAIL" not in second  # left on its own recorded run
    (line,) = [ln for ln in second.splitlines() if ln.startswith("not finished")]
    assert f"`{NAPS}` in `.`" in line and "100 s given, 0 s ran" in line and "recorded run 1." in line
    assert "the gate runs it after you end" in line
    r1, r2 = _records(repo)
    assert r1["commands"] == {"run": 1, "reused": 0, "killed": 0, "left_to_gate": 0}
    assert r2["commands"] == {"run": 0, "reused": 0, "killed": 0, "left_to_gate": 1}
    assert r2["result"] == "MAYBE" and r2["findings"] == {"pass": 0, "fail": 0, "maybe": 1}
    assert _starts(counter) == 2  # the first preview and the gate: the second preview started nothing
    folder = run_dir(state_root_path(repo), "demo", "S-1")
    (check,) = [r for r in map(json.loads, (folder / "run.jsonl").read_text().splitlines()) if r["kind"] == "check"]
    assert check["result"] == "PASS" and "preview=False left=False reused=False" in check["evidence"]
