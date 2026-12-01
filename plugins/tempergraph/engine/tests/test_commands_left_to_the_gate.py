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
