"""The facts of a command killed at its limit: its wait, its overlap and its reported failure (KIL-B6, KIL-B18 to KIL-B21;
KIL-AC12 to KIL-AC14)."""

from __future__ import annotations

import dataclasses
import shutil
import threading
from pathlib import Path
from typing import Any

from tempergraph.api import CheckResult, Gate, Judge, Routing, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.durability.lock import RunLock
from tempergraph.executors.standins import standin
from tempergraph.observe.detail import _pause
from tempergraph.run import command_turn
from tempergraph.run.checks import CheckContext, killed_commands, run_alone

from .fixtures.workflows import crit, named, two_step
from .test_check_at_base import make
from .test_command_turn_checks import Fake, _ctx
from .test_commands_left_to_the_gate import _record, base_repo  # noqa: F401
from .test_detail_pause_block import NOW, RESUME, WORDS, interrupt, payload, row
from .test_run import NO_SLEEP, go, judge, registry

NEW_KEYS = {"waited_s", "overlapped", "reported_failure", "output_path"}


def _entry(ctx: CheckContext, store: Path) -> dict[str, Any]:
    entries, _ = killed_commands([r.to_json() for r in ctx.runs], store)
    assert len(entries) == 1, entries
    return entries[0]


def test_kil_ac12_a_command_alone_with_a_finished_run_close_to_its_limit(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # KIL-AC12, KIL-B6, KIL-B18: too slow now
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    _record(store, ("sleep", "30"), 0.9, limit=1)
    ctx, _, _ = _ctx(repo, tmp_path, base, store=store)
    r = ctx.run("sleep 30", timeout_s=1)
    assert r.timed_out
    e = _entry(ctx, store)
    assert set(e) >= NEW_KEYS
    assert e["overlapped"] is False and e["waited_s"] == 0 and e["last_finished_s"] == 0.9
    assert e["limit_s"] == 1 and e["elapsed_s"] >= 1
    ctx.cleanup()


def test_kil_ac12_a_command_that_ran_while_another_runs_command_held_the_turn(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # KIL-AC12, KIL-B19: overlapped; the command is recorded short (TRN-B25), so it takes no turn and starts at once
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    _record(store, ("sleep", "30"), 0.05, limit=1)
    ctx, _, held = _ctx(repo, tmp_path, base, store=store, holder=True)
    assert held is not None
    r = ctx.run("sleep 30", timeout_s=1)
    assert r.timed_out
    e = _entry(ctx, store)
    assert e["overlapped"] is True and e["waited_s"] == 0 and e["last_finished_s"] == 0.05
    held[0].release()
    ctx.cleanup()


def test_kil_ac12_overlapped_also_when_the_hold_began_after_the_start(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # KIL-AC12, KIL-B19
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx, _, _ = _ctx(repo, tmp_path, base, store=store)
    other = RunLock(tmp_path / "other.lock").acquire()
    timer = threading.Timer(0.3, lambda: command_turn.try_acquire(tmp_path / "home", "wf/other", other.path, "make"))
    timer.start()
    r = ctx.run("sleep 30", timeout_s=2)
    timer.join()
    assert r.timed_out
    assert _entry(ctx, store)["overlapped"] is True
    other.release()
    ctx.cleanup()


def test_kil_ac12_a_command_alone_far_past_its_last_run_or_with_none(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # KIL-AC12, KIL-B6: hung; the three cases read differently from the entries alone
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx, _, _ = _ctx(repo, tmp_path, base, store=store)
    ctx.run("sleep 30", timeout_s=1)
    e = _entry(ctx, store)
    assert e["overlapped"] is False and e["waited_s"] == 0 and e["last_finished_s"] is None
    ctx.cleanup()
    far = tmp_path / "far.jsonl"
    _record(far, ("sleep", "30"), 0.05, limit=1)
    ctx2, _, _ = _ctx(repo, tmp_path, base, store=far, tag="b")
    ctx2.run("sleep 30", timeout_s=1)
    f = _entry(ctx2, far)
    assert f["overlapped"] is False and f["last_finished_s"] == 0.05 and f["elapsed_s"] > 10 * f["last_finished_s"]
    ctx2.cleanup()


def test_kil_ac12_a_long_command_that_waited_holds_its_wait(base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # KIL-AC12, KIL-B18: waited_s of at least 4, and 0 for a command with no wait
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    _record(store, ("sleep", "30"), 90.0, limit=100)
    fake = Fake(release_at=4)
    ctx, _, held = _ctx(repo, tmp_path, base, store=store, holder=True, fake=fake)
    assert held is not None
    fake.ctx = ctx
    fake.on_release = lambda: command_turn.release(tmp_path / "home", held[1])
    r = ctx.run("sleep 30", timeout_s=1)
    assert r.timed_out
    assert _entry(ctx, store)["waited_s"] >= 4
    held[0].release()
    ctx.cleanup()


# ---- KIL-AC13: the reported failure, through the declaration, the context and the worker ----

PRINTER = ("import os, sys, time\nprint('FAILED test_x', flush=True)\n"
           "if os.path.exists('go'):\n    sys.exit(1)\ntime.sleep(60)\n")
QUIET = "import time\nprint('all fine', flush=True)\ntime.sleep(60)\n"


def printing_check(ctx: Any) -> CheckResult:
    ctx.run("python printer.py", timeout_s=4)
    ctx.run("python quiet.py", timeout_s=4)
    return CheckResult(result="PASS")


def _flow(repo: Path, patterns: dict[str, str] | None, preview: bool = False) -> Any:
    (repo / "printer.py").write_text(PRINTER)
    (repo / "quiet.py").write_text(QUIET)
    extra = {} if patterns is None else {"command_summary_patterns": patterns}
    units = {"a": Step(prompt="Do {request}", tools=["read"], self_check=preview,
                       gate=Gate(check=printing_check, judge=Judge(stance="V."), criteria=[crit("c-a")],
                                 check_timeout_s=120))}
    return named(Workflow(order=["a"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A step whose check kills commands"),
                          allow_commands=["python"], **extra))


def _paused(repo: Path, patterns: dict[str, str] | None) -> Any:
    from .test_gate_back import A_DONE

    ex = standin("claude", steps=[A_DONE] * 3, judges=[judge()] * 3)
    return go(repo, ex, _flow(repo, patterns)), ex


def test_kil_ac13_a_line_the_prefix_pattern_matches_is_a_reported_failure(repo: Path) -> None:
    # KIL-AC13, KIL-B20, KIL-B21, CHK-B12
    out, _ = _paused(repo, {"python": "^FAILED"})
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "command_killed", out.message
    printer, quiet = out.payload["command_killed"]
    assert printer["reported_failure"] is True and quiet["reported_failure"] is False
    assert "FAILED test_x" in Path(printer["output_path"]).read_text()
    assert "printer.py" not in repr(out.payload["command_killed"])  # no argument text
    assert set(printer) >= NEW_KEYS


def test_kil_ac13_no_declared_pattern_for_the_prefix_is_no_reported_failure(repo: Path) -> None:
    # KIL-AC13, KIL-B20: a pattern for another prefix, and none at all
    for patterns in ({"sleep": "FAILED"}, None, {}):
        out, _ = _paused(repo, patterns)
        assert out.exit_code is ExitCode.PAUSED
        assert [e["reported_failure"] for e in out.payload["command_killed"]] == [False, False], patterns
        assert all(e["output_path"] for e in out.payload["command_killed"])
        shutil.rmtree(repo / ".tempergraph", ignore_errors=True)


def test_kil_ac13_the_preview_records_the_reported_failure(repo: Path) -> None:
    # KIL-AC13, KIL-B20: the check preview of a self-checking step
    import json

    from tempergraph.run.runner import start
    from tempergraph.store.layout import run_dir, state_root_path

    from .test_self_check import Previewing

    (repo / ".gitignore").write_text("plan.md\n")
    start(_flow(repo, {"python": "^FAILED"}, preview=True), "S-1", {"request": "x"}, repo,
          registry(Previewing(repo, 1)), NO_SLEEP)
    path = run_dir(state_root_path(repo), "demo", "S-1") / "command_runs.jsonl"
    rows = [json.loads(ln) for ln in path.read_text().splitlines() if ln.strip()]
    previews = [r["run"] for r in rows if r.get("preview") and r["run"].get("outcome") == "killed"]
    assert [p["reported_failure"] for p in previews] == [True, False], previews


def test_kil_ac13_a_command_finished_in_its_run_alone_goes_to_the_checks_verdict(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # KIL-AC13, KIL-B11: the finished run alone is a finished run, with its exit code
    repo, base = base_repo
    (repo / "printer.py").write_text(PRINTER)
    (repo / "go").write_text("")
    ctx = make(repo, tmp_path, base, store=tmp_path / "runs.jsonl")
    ctx.allow = ("python",)
    ctx.summary_patterns = {"python": "FAILED"}
    r = run_alone(ctx, {"argv": ["python", "printer.py"], "cwd": None}, tmp_path / "alone.out", 20)
    assert r is not None and r.finished and r.exit_code == 1 and not r.timed_out
    assert r.outcome == "finished"  # its exit code, not a kill, is what the check's verdict reads


# ---- KIL-AC14: the detail line and the entries of an earlier thread ----

FULL = {"prefix": "make test", "cwd": None, "at_base": False, "limit_s": 600, "elapsed_s": 600.2,
        "last_finished_s": 412.5, "output_path": "/tmp/state/out/3.out", "waited_s": 12.5, "overlapped": True,
        "reported_failure": True}
QUIET_ENTRY = {**FULL, "prefix": "make lint", "output_path": "/tmp/state/out/4.out", "waited_s": 0,
               "overlapped": False, "reported_failure": False}
OLD = {"prefix": "make old", "cwd": None, "at_base": False, "limit_s": 600, "elapsed_s": 600.2,
       "last_finished_s": None}


def _lines(*entries: dict[str, Any]) -> list[str]:
    got = _pause(two_step(), row(), interrupt(payload(reason="command_killed", command_killed=list(entries))), None, NOW)
    assert got is not None
    assert got["command_killed"] == list(entries)
    return list(got["lines"])


def test_kil_ac14_the_detail_line_holds_the_wait_the_path_the_overlap_and_the_failure() -> None:
    # KIL-AC14, KIL-B21
    full, quiet = _lines(FULL, QUIET_ENTRY)
    assert "waited 12.5 s" in full and "/tmp/state/out/3.out" in full
    assert "overlapped" in full and "reported a failure" in full
    assert "overlapped" not in quiet and "reported a failure" not in quiet


def test_kil_ac14_an_entry_with_only_the_six_earlier_keys_still_reads() -> None:
    # KIL-AC14, KIL-B21
    (line,) = _lines(OLD)
    assert "make old" in line and "600.2" in line and "none recorded" in line
    assert "waited" not in line and "overlapped" not in line and "reported a failure" not in line
    assert WORDS and RESUME  # the payload helpers of the detail tests


def test_kil_ac14_retry_runs_the_killed_commands_of_a_thread_paused_before_the_facts(repo: Path) -> None:
    # KIL-AC14, KIL-B21: the killed runs are read back with the new facts at their defaults
    from tempergraph.run.checks import command_run_from

    back = command_run_from({"argv": ["sleep", "30"], "timed_out": True, "outcome": "killed", "limit_s": 2})
    assert back.waited_s == 0 and back.overlapped is False and back.reported_failure is False
    doc = dataclasses.replace(back, waited_s=3.0, overlapped=True, reported_failure=True).to_json()
    again = command_run_from(doc)
    assert (again.waited_s, again.overlapped, again.reported_failure) == (3.0, True, True)
