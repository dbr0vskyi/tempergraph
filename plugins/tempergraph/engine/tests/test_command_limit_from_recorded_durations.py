"""A gate's command is given seconds that follow its recorded durations (CLRD-B1 to CLRD-B10; ADR
`a-gate-limit-follows-the-recorded-durations-of-its-commands`). Engine fixtures with limits of seconds only."""

from __future__ import annotations

from pathlib import Path

from tempergraph.contracts import CallableRef, Criterion, GateSpec
from tempergraph.run import check_worker
from tempergraph.run import checks as checkmod

from .conftest import hash_tree
from .test_cli import cli, happy


def test_clrd_ac3_run_check_refuses_a_ceiling_outside_one_to_four_before_spend(repo: Path) -> None:  # CLRD-AC3 (CLRD-B3)
    before = hash_tree(repo)
    for value in ("0.5", "5"):
        code, doc, err = cli(repo, happy(), "run", "demo", "notes", "--check",
                             "--set", f"run.check_timeout_ceiling={value}")
        assert code == 2 and doc["status"] == "error", (value, err)
        assert any(r["code"] == "setting_value" for r in doc["refusals"]), (value, doc)
    assert hash_tree(repo) == before  # no thread folder, no session started


def test_clrd_ac3_run_refuses_a_ceiling_outside_one_to_four_before_spend(repo: Path) -> None:  # CLRD-AC3 (CLRD-B3)
    before = hash_tree(repo)
    for value in ("0.5", "5"):
        code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", "C-1",
                           "--set", f"run.check_timeout_ceiling={value}")
        assert code == 2 and "from 1 to 4" in err, (value, err)  # the range message of `setting_value`
    assert hash_tree(repo) == before  # no thread folder, no session started


def test_clrd_ac3_resume_refuses_a_ceiling_outside_one_to_four_before_spend(repo: Path) -> None:  # CLRD-AC3 (CLRD-B3)
    from tempergraph.executors.standins import standin

    from .test_run import DRAFT, REVIEW, judge, verdict_block

    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    code, _, _ = cli(repo, ex, "run", "demo", "notes", "--task-id", "C-2")
    assert code == 3
    ex.steps, ex.judges = [REVIEW], [judge()]
    before = hash_tree(repo)
    for value in ("0.5", "5"):
        code, _, err = cli(repo, ex, "resume", "demo", "C-2", "--decision", "proceed",
                           "--set", f"run.check_timeout_ceiling={value}")
        assert code == 2 and "from 1 to 4" in err, (value, err)  # the range message of `setting_value`
    assert hash_tree(repo) == before  # the paused thread is untouched


def test_clrd_ac3_run_check_accepts_the_bounds_one_and_four(repo: Path) -> None:  # CLRD-AC3 (CLRD-B3)
    for value in ("1", "4"):
        code, doc, err = cli(repo, happy(), "run", "demo", "notes", "--check",
                             "--set", f"run.check_timeout_ceiling={value}")
        assert code == 0 and not doc.get("refusals"), (value, err, doc)


def _gate(limit: int) -> GateSpec:
    return GateSpec(criteria=(Criterion(text="-"),), check=CallableRef(module="fixture", qualname="check"),
                    check_timeout_s=limit)


def test_clrd_ac3_the_context_document_carries_the_ceiling() -> None:  # CLRD-AC3 (CLRD-B3)
    ctx = checkmod.CheckContext(unit="gate", workdir=Path("/tmp"), request={}, ceiling=3.0)
    doc = check_worker.context_doc(_gate(60), ctx)
    assert doc["context"]["ceiling"] == 3.0
    back = check_worker._context_from(doc)
    assert back.ceiling == 3.0


def test_clrd_ac3_a_document_without_a_ceiling_reads_two() -> None:  # CLRD-AC3 (CLRD-B3)
    ctx = checkmod.CheckContext(unit="gate", workdir=Path("/tmp"), request={})
    doc = check_worker.context_doc(_gate(60), ctx)
    assert doc["context"]["ceiling"] == 2.0
    del doc["context"]["ceiling"]  # a document of an older engine
    assert check_worker._context_from(doc).ceiling == 2.0


# ---- Phase 2: the recorded duration of a command (CLRD-B2; the reader of run.recorded) ----

import json  # noqa: E402
import shutil  # noqa: E402
from collections.abc import Callable  # noqa: E402
from typing import Any  # noqa: E402

import pytest  # noqa: E402

from tempergraph.run import recorded  # noqa: E402

ARGV = ["make", "check"]


def _seed(runs_root: Path, thread: str, duration: float | None, *, argv: list[str] = ARGV, cwd: str | None = None,
          finished: bool = True, outcome: str = "finished", waited: float | None = None,
          overlapped: bool | None = None, at_base: bool = False) -> None:
    """One row of `<runs_root>/<thread>/command_runs.jsonl`, shaped as `checks._store` writes it."""
    run: dict[str, Any] = {"argv": argv, "cwd": cwd, "finished": finished, "outcome": outcome,
                           "duration_s": duration, "at_base": at_base}
    if waited is not None:
        run["waited_s"] = waited
    if overlapped is not None:
        run["overlapped"] = overlapped
    folder = runs_root / thread
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "command_runs.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"key": "k", "at_base": at_base, "run": run}) + "\n")


def test_clrd_ac2_the_longest_finished_run_of_every_thread_counts(tmp_path: Path) -> None:  # CLRD-AC2 (CLRD-B2)
    root = tmp_path / "state" / "runs" / "demo"
    _seed(root, "T-1", 40)
    _seed(root, "T-2", 90)
    _seed(root, "T-2", 300, finished=False, outcome="killed")  # a killed run counts for nothing
    _seed(tmp_path / "state" / "runs" / "other", "O-1", 400)  # another workflow's thread is not read
    assert recorded.recorded_duration(root, ARGV, None) == 90


def test_clrd_ac2_a_run_that_waited_or_overlapped_counts_for_nothing(tmp_path: Path) -> None:  # CLRD-AC2 (CLRD-B2)
    root = tmp_path / "runs" / "demo"
    _seed(root, "T-1", 200, waited=5.0, overlapped=False)
    _seed(root, "T-1", 150, waited=0.0, overlapped=True)
    _seed(root, "T-2", 60, waited=0.0, overlapped=False)
    assert recorded.recorded_duration(root, ARGV, None) == 60


def test_clrd_ac2_a_row_with_neither_fact_counts_and_another_folder_does_not(tmp_path: Path) -> None:  # CLRD-AC2
    root = tmp_path / "runs" / "demo"
    _seed(root, "T-1", 50)  # neither waited_s nor overlapped: counts
    _seed(root, "T-1", 500, cwd="sub")  # the same argument list in another folder: does not
    assert recorded.recorded_duration(root, ARGV, None) == 50


def test_clrd_ac2_a_run_at_the_base_counts_like_one_in_the_workspace(tmp_path: Path) -> None:  # CLRD-AC2 (CLRD-B2)
    root = tmp_path / "runs" / "demo"
    _seed(root, "T-1", 70, at_base=True)
    assert recorded.recorded_duration(root, ARGV, None) == 70


def test_clrd_ac2_no_qualifying_run_gives_none(tmp_path: Path) -> None:  # CLRD-AC2 (CLRD-B2)
    root = tmp_path / "runs" / "demo"
    assert recorded.recorded_duration(root, ARGV, None) is None  # no thread at all
    _seed(root, "T-1", 300, finished=False, outcome="killed")
    _seed(root, "T-1", 80, waited=3.0)
    assert recorded.recorded_duration(root, ARGV, None) is None


def test_clrd_ac2_a_file_that_did_not_change_is_not_parsed_again(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # CLRD-AC2 (CLRD-B2)
    root = tmp_path / "runs" / "demo"
    _seed(root, "T-1", 30)
    parses: list[Path] = []
    real: Callable[[Path], list[dict[str, Any]]] = recorded._read_rows

    def counting(path: Path) -> list[dict[str, Any]]:
        parses.append(path)
        return real(path)

    monkeypatch.setattr(recorded, "_read_rows", counting)
    assert recorded.recorded_duration(root, ARGV, None) == 30
    assert recorded.recorded_duration(root, ARGV, None) == 30
    assert len(parses) == 1  # the second read found the same size and modification time
    _seed(root, "T-1", 45)  # an appended row changes the file: it is read at the next read
    assert recorded.recorded_duration(root, ARGV, None) == 45
    assert len(parses) == 2


def test_clrd_ac2_a_cut_row_an_unreadable_file_and_a_removed_thread_count_for_nothing(tmp_path: Path) -> None:  # CLRD-AC2 (CLRD-B2)
    root = tmp_path / "runs" / "demo"
    _seed(root, "T-1", 25)
    with open(root / "T-1" / "command_runs.jsonl", "a", encoding="utf-8") as fh:
        fh.write('{"key": "k", "run": {"argv": ["make"')  # a half-written last line
    assert recorded.recorded_duration(root, ARGV, None) == 25
    _seed(root, "T-2", 10)
    (root / "T-2" / "command_runs.jsonl").unlink()
    (root / "T-2" / "command_runs.jsonl").mkdir()  # an unreadable file: a folder in its place
    assert recorded.recorded_duration(root, ARGV, None) == 25
    shutil.rmtree(root / "T-2")  # a thread folder removed between two reads
    assert recorded.recorded_duration(root, ARGV, None) == 25


def test_clrd_ac2_the_context_document_carries_the_runs_root(tmp_path: Path) -> None:  # CLRD-AC2 (CLRD-B2)
    runs_root = tmp_path / "runs" / "demo"
    ctx = checkmod.CheckContext(unit="gate", workdir=Path("/tmp"), request={}, runs_root=runs_root)
    doc = check_worker.context_doc(_gate(60), ctx)
    assert doc["context"]["runs_root"] == str(runs_root)
    assert check_worker._context_from(doc).runs_root == runs_root
    del doc["context"]["runs_root"]  # a document of an older engine
    assert check_worker._context_from(doc).runs_root is None


# ---- Phase 3: the seconds given to a command (CLRD-B1, CLRD-B3, CLRD-B4, CLRD-B5, CLRD-B9) ----

import subprocess  # noqa: E402
import time  # noqa: E402

from tempergraph.api import CheckResult, callable_ref  # noqa: E402
from tempergraph.run.check_worker import run_doc  # noqa: E402

from .fixtures.killing_checks import NAP  # noqa: E402

NAP_ARGV = ["python", "nap.py"]


def _workdir(tmp_path: Path, naps: dict[str, str]) -> Path:
    """A workspace with `nap.py` and one `nap-<name>.txt` (seconds and an exit code) for each name in `naps`."""
    work = tmp_path / "work"
    work.mkdir(exist_ok=True)
    (tmp_path / "out").mkdir(exist_ok=True)
    (work / "nap.py").write_text(NAP)
    for name, text in naps.items():
        (work / f"nap-{name}.txt").write_text(text)
    return work


def _ctx(work: Path, runs_root: Path | None, gate_limit: float | None, *, ceiling: float = 2.0,
         preview: bool = False, reuse_store: Path | None = None, defer_share: float = 0.8) -> checkmod.CheckContext:
    ctx = checkmod.CheckContext(unit="gate", workdir=work, request={}, allow=("python",),
                                out_dir=work.parent / "out", runs_root=runs_root, ceiling=ceiling, preview=preview,
                                reuse_store=reuse_store, defer_share=defer_share)
    ctx.gate_limit_s = gate_limit
    ctx.deadline_at = time.monotonic() + (gate_limit or 60)
    return ctx


def test_clrd_ac1_a_command_recorded_near_or_over_the_limit_is_given_one_and_a_quarter_of_it(tmp_path: Path) -> None:  # CLRD-AC1 (CLRD-B1)
    root = tmp_path / "state" / "runs" / "demo"
    work = _workdir(tmp_path, {"a": "4.32", "b": "5.28"})  # 1.2 times the record: more than the gate's limit of 4 s
    for name, rec in (("a", 3.6), ("b", 4.4)):  # recorded at 0.9 and at 1.1 of the limit
        _seed(root, f"T-{name}", rec, argv=[*NAP_ARGV, name])
        r = _ctx(work, root, 4).run(f"python nap.py {name}")
        assert r.finished and not r.timed_out and r.exit_code == 0, (name, r)
        assert r.limit_s == pytest.approx(1.25 * rec), name


def test_clrd_ac1_a_command_recorded_low_or_not_at_all_gets_the_seconds_that_remain(tmp_path: Path) -> None:  # CLRD-AC1 (CLRD-B1)
    root = tmp_path / "state" / "runs" / "demo"
    work = _workdir(tmp_path, {"c": "0", "d": "0"})
    _seed(root, "T-c", 2.8, argv=[*NAP_ARGV, "c"])  # recorded at 0.7 of the limit: no more than the limit
    for name in ("c", "d"):  # d has no record at all
        r = _ctx(work, root, 4).run(f"python nap.py {name}")
        assert r.finished and r.limit_s == pytest.approx(4, abs=0.05), name


def test_clrd_ac2_a_series_of_growing_runs_is_never_ended_at_a_limit_nobody_raised(tmp_path: Path) -> None:  # CLRD-AC2 (CLRD-B1)
    root = tmp_path / "state" / "runs" / "demo"
    thread = root / "T-1" / "command_runs.jsonl"
    work = _workdir(tmp_path, {})
    seconds, longest_given = 0.5, 0.0
    for _ in range(9):  # each run takes a tenth longer than the one before; the gate's limit is 1 s and never changes
        (work / "nap-g.txt").write_text(f"{seconds:.3f}")
        r = _ctx(work, root, 1, reuse_store=thread).run("python nap.py g")  # the engine writes the run's own row
        assert r.finished and not r.timed_out, (seconds, r)
        longest_given = max(longest_given, r.limit_s or 0.0)
        seconds *= 1.1
    assert longest_given > 1.0  # the later runs were given more than the gate's limit, from the rows the earlier left


def test_clrd_ac3_a_hanging_command_is_ended_at_the_ceiling_times_the_limit(tmp_path: Path) -> None:  # CLRD-AC3 (CLRD-B3)
    root = tmp_path / "state" / "runs" / "demo"
    work = _workdir(tmp_path, {"h": "3600"})
    _seed(root, "T-h", 3.2, argv=[*NAP_ARGV, "h"])  # four fifths of the ceiling's 4 s for a gate's limit of 2 s
    r = _ctx(work, root, 2).run("python nap.py h")
    assert r.timed_out and r.limit_s == pytest.approx(4.0)
    r = _ctx(work, root, 2, ceiling=1).run("python nap.py h")  # a ceiling of 1 gives the gate's limit
    assert r.timed_out and r.limit_s == pytest.approx(2, abs=0.05)
    r = _ctx(work, tmp_path / "state" / "runs" / "none", 2).run("python nap.py h")  # no recorded run
    assert r.timed_out and r.limit_s == pytest.approx(2, abs=0.05)


def test_clrd_ac4_the_limit_moves_by_the_seconds_beyond_what_remained_for_min_start(tmp_path: Path) -> None:  # CLRD-AC4 (CLRD-B4)
    root = tmp_path / "state" / "runs" / "demo"
    work = _workdir(tmp_path, {"s": "0"})
    _seed(root, "T-s", 3.6, argv=[*NAP_ARGV, "s"])
    ctx = _ctx(work, root, 4)
    ctx.deadline_at = time.monotonic() + 0.2  # 0.2 s left of the gate's 4 s; the command needs 3.6 s to start
    r = ctx.run("python nap.py s", min_start_s=3.6)
    assert r.finished and r.limit_s == pytest.approx(4.5, abs=0.05)
    assert ctx.moved_s == pytest.approx(4.3, abs=0.05)


def _commit_naps(repo: Path, naps: dict[str, str]) -> str:
    (repo / "nap.py").write_text(NAP)
    for name, text in naps.items():
        (repo / f"nap-{name}.txt").write_text(text)
    subprocess.run(["git", "add", "nap.py", *[f"nap-{n}.txt" for n in naps]], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "naps"], cwd=repo, check=True, capture_output=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def test_clrd_ac4_a_run_at_the_base_starts_with_a_quarter_of_the_record_left(repo: Path, tmp_path: Path) -> None:  # CLRD-AC4 (CLRD-B4)
    base = _commit_naps(repo, {"s": "3.6"})
    root = tmp_path / "state" / "runs" / "demo"
    _seed(root, "T-s", 3.6, argv=[*NAP_ARGV, "s"])
    (tmp_path / "out").mkdir(exist_ok=True)
    ctx = _ctx(repo, root, 4)
    ctx.git = checkmod.GitFacts(base=base)
    first = ctx.run("python nap.py s")  # 3.6 s of the record in the workspace, given 4.5 s
    assert ctx.deadline_s == pytest.approx(0.9, abs=0.3)  # about a quarter of the record is left (interpreter start counts)
    second = ctx.run("python nap.py s", at_base=True)  # the base's run is given what it needs; the check is not ended
    ctx.cleanup()
    assert first.finished and not first.timed_out and second.finished and not second.timed_out
    assert second.limit_s == pytest.approx(4.5, abs=0.05)


def test_clrd_ac4_the_worker_ends_after_the_limit_plus_the_seconds_its_limit_moved(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:  # CLRD-AC4 (CLRD-B4)
    from tempergraph.executors import launcher

    seen: dict[str, float] = {}

    def fake_launch(spec: Any, parse_line: Any, sink: Any, *, extra_s: Any = None, **_: Any) -> Any:
        parse_line(b'{"limit_move": {"extra_s": 4.3}}')  # the worker's line of a move, as its `say` writes it
        seen["extra"] = extra_s() if extra_s is not None else -1.0
        return launcher.RawOutcome()

    monkeypatch.setattr(launcher, "launch", fake_launch)
    work = _workdir(tmp_path, {})
    doc = check_worker.context_doc(_gate(4), _ctx(work, None, 4))
    run_doc(doc, work, 4, "check-gate-1")
    assert seen["extra"] == pytest.approx(4.3)


def test_clrd_ac5_a_preview_starts_a_command_only_when_it_is_not_heavy(tmp_path: Path) -> None:  # CLRD-AC5 (CLRD-B5)
    root = tmp_path / "state" / "runs" / "demo"
    work = _workdir(tmp_path, {"p": "0"})
    for thread in ("T-p1", "T-p2"):  # each preview reads its own thread's record, so each starts from the same one
        _seed(root, thread, 3.6, argv=[*NAP_ARGV, "p"])  # recorded at 0.9 of the gate's limit 4 s
    store_1, store_2 = root / "T-p1" / "command_runs.jsonl", root / "T-p2" / "command_runs.jsonl"
    free = _ctx(work, root, 4, preview=True, reuse_store=store_1, defer_share=1.0).run("python nap.py p")
    assert free.finished and not free.left_to_gate and free.limit_s <= 4.05  # a preview gives no seconds beyond 4 s
    held = _ctx(work, root, 4, preview=True, reuse_store=store_2).run("python nap.py p")  # defer share 0.8: heavy
    assert held.left_to_gate and not held.finished
    gate = _ctx(work, root, 4, reuse_store=root / "T-g" / "command_runs.jsonl").run("python nap.py p")
    assert gate.finished and gate.limit_s == pytest.approx(4.5)  # the gate's check: 1.125 times the limit


def test_clrd_ac8_heavy_and_long_are_read_against_the_gate_limit(tmp_path: Path) -> None:  # CLRD-AC8 (CLRD-B9)
    root = tmp_path / "state" / "runs" / "demo"
    work = _workdir(tmp_path, {})
    _seed(root, "T-h", 3.6, argv=[*NAP_ARGV, "h"])  # 0.9 of 4 s: heavy at 0.8 of the limit (given 4.5 s would not be)
    _seed(root, "T-l", 2.8, argv=[*NAP_ARGV, "l"])  # 0.7 of 4 s: long and not heavy
    ctx = _ctx(work, root, 4, reuse_store=root / "T-h" / "command_runs.jsonl")
    ctx.turn_home, ctx.turn_lock = tmp_path / "turn", tmp_path / "lock"  # a turn exists, so `_long` is asked
    cmd_h = ctx.resolve("python nap.py h")
    assert not isinstance(cmd_h, checkmod.CommandRefusal)
    assert ctx._recorded_heavy(cmd_h, 4.0) is not None
    assert ctx._long(cmd_h, 4.0)
    ctx_l = _ctx(work, root, 4, reuse_store=root / "T-l" / "command_runs.jsonl")
    ctx_l.turn_home, ctx_l.turn_lock = tmp_path / "turn", tmp_path / "lock"
    cmd_l = ctx_l.resolve("python nap.py l")
    assert not isinstance(cmd_l, checkmod.CommandRefusal)
    assert ctx_l._recorded_heavy(cmd_l, 4.0) is None and ctx_l._long(cmd_l, 4.0)


def test_clrd_ac8_under_a_share_of_0_9_a_command_at_0_95_is_heavy_and_left_to_the_gate(tmp_path: Path) -> None:  # CLRD-AC8 (CLRD-B9)
    root = tmp_path / "state" / "runs" / "demo"
    work = _workdir(tmp_path, {"m": "0"})
    _seed(root, "T-m", 3.8, argv=[*NAP_ARGV, "m"])  # 0.95 of 4 s; given 4.75 s it would not be heavy at 0.9
    r = _ctx(work, root, 4, preview=True, reuse_store=root / "T-m" / "command_runs.jsonl", defer_share=0.9).run(
        "python nap.py m")
    assert r.left_to_gate and not r.finished


def _exit_check(ctx: Any) -> CheckResult:
    r = ctx.run("python nap.py x")
    return CheckResult(result="FAIL" if r.finished and r.exit_code else "PASS", evidence="x")


def _hang_check(ctx: Any) -> CheckResult:
    ctx.run("python nap.py x")
    return CheckResult(result="PASS", evidence="x")


def test_clrd_ac7_a_longer_limit_fails_a_failing_exit_and_a_hang_still_pauses(tmp_path: Path) -> None:  # CLRD-AC7 (CLRD-B8), AC 4
    root = tmp_path / "state" / "runs" / "demo"
    _seed(root, "T-x", 3.6, argv=[*NAP_ARGV, "x"])  # given 4.5 s: 1.125 times the gate's limit of 4 s
    work = _workdir(tmp_path, {"x": "0 1"})  # exits 1 at once
    gate = GateSpec(criteria=(Criterion(text="x", id="c-x"),), check=callable_ref(_exit_check), check_timeout_s=4)
    res, _ = checkmod.run_check(gate, _ctx(work, root, None))
    assert res.result == "FAIL" and res.runs[0]["limit_s"] == pytest.approx(4.5)
    (work / "nap-x.txt").write_text("3600")  # hangs: killed at its 4.5 s whatever the check returns
    gate = GateSpec(criteria=(Criterion(text="x", id="c-x"),), check=callable_ref(_hang_check), check_timeout_s=4)
    res, _ = checkmod.run_check(gate, _ctx(work, root, None))
    assert res.runs[0]["timed_out"] and res.runs[0]["limit_s"] == pytest.approx(4.5)


def test_clrd_ac1_a_run_alone_is_given_what_the_gate_gives_it(tmp_path: Path) -> None:  # CLRD-AC1 (CLRD-B1)
    root = tmp_path / "state" / "runs" / "demo"
    work = _workdir(tmp_path, {"k": "4.0", "m": "60"})
    _seed(root, "T-k", 3.6, argv=[*NAP_ARGV, "k"])  # recorded at 0.9 of 4 s: a run alone gets 4.5 s
    ctx = _ctx(work, root, None)
    killed_k = {"argv": [*NAP_ARGV, "k"], "cwd": None, "at_base": False, "python_path": []}
    r = checkmod.run_alone(ctx, killed_k, tmp_path / "out" / "k.out", 4.0)
    assert r is not None and r.finished and r.limit_s == pytest.approx(4.5)
    killed_m = {"argv": [*NAP_ARGV, "m"], "cwd": None, "at_base": False, "python_path": []}
    r = checkmod.run_alone(ctx, killed_m, tmp_path / "out" / "m.out", 4.0)  # no record: the gate's limit
    assert r is not None and r.timed_out and r.limit_s == pytest.approx(4.0)


# ---- Phase 4: the numbers in the row and the `check` record (CLRD-B6, CLRD-B7) ----

import math  # noqa: E402
import sys  # noqa: E402

from tempergraph.constants import ExitCode  # noqa: E402
from tempergraph.contracts import CheckFinding  # noqa: E402
from tempergraph.executors.standins import standin  # noqa: E402
from tempergraph.store.layout import state_root_path  # noqa: E402

from .test_command_killed import gate_flow  # noqa: E402
from .test_command_turn_checks import Fake, _long_store, command_turn  # noqa: E402
from .test_command_turn_checks import _ctx as _turn_ctx  # noqa: E402
from .test_commands_left_to_the_gate import base_repo  # noqa: E402,F401
from .test_gate_back import A_DONE  # noqa: E402
from .test_run import go, judge, records  # noqa: E402


def _rows(store: Path) -> list[dict[str, Any]]:
    return [json.loads(ln) for ln in store.read_text().splitlines() if ln.strip()]


def _gate_limit(floor_s: int) -> int:
    """A gate limit a check's worker has room for: `floor_s` on a quiet machine, more on a loaded one (the room of the
    time tests of `test_command_killed.py`: 20 times the start of one interpreter, timed here)."""
    t0 = time.perf_counter()
    subprocess.run([sys.executable, "-c", "pass"], check=True, capture_output=True)
    return floor_s + math.ceil(20 * (time.perf_counter() - t0))


def test_clrd_ac6_the_row_of_a_command_holds_the_unit_and_both_numbers(tmp_path: Path) -> None:  # CLRD-AC6 (CLRD-B6)
    root = tmp_path / "state" / "runs" / "demo"
    work = _workdir(tmp_path, {"a": "0", "c": "0"})
    _seed(root, "T-a", 3.6, argv=[*NAP_ARGV, "a"])  # recorded at 0.9 of the gate's 4 s: given 4.5 s
    _seed(root, "T-c", 2.8, argv=[*NAP_ARGV, "c"])  # recorded at 0.7: given what remains, no more than the limit
    store = root / "T-g" / "command_runs.jsonl"
    _ctx(work, root, 4, reuse_store=store).run("python nap.py a")
    (row,) = _rows(store)
    assert row["unit"] == "gate"
    assert row["run"]["gate_limit_s"] == 4 and row["run"]["limit_s"] == pytest.approx(4.5)
    assert row["run"]["limit_read_from_s"] == pytest.approx(3.6)
    _ctx(work, root, 4, reuse_store=store).run("python nap.py c")
    row = _rows(store)[-1]
    assert row["unit"] == "gate" and row["run"]["gate_limit_s"] == 4
    assert row["run"]["limit_read_from_s"] is None
    _ctx(work, root, 4, preview=True, reuse_store=store).run("python nap.py c")  # a preview ran it: its gate
    assert _rows(store)[-1]["unit"] == "gate"
    _ctx(work, root, None, reuse_store=store).run("python nap.py c")  # a script's command: no gate
    row = _rows(store)[-1]
    assert row["unit"] is None and row["run"]["gate_limit_s"] is None and row["run"]["limit_read_from_s"] is None


def _two_naps(ctx: Any) -> CheckResult:
    a = ctx.run("sleep 0.1")
    b = ctx.run("sleep 0.2")
    return CheckResult(result="PASS" if a.finished and b.finished else "FAIL", evidence="naps")


def _joined_naps(ctx: Any) -> CheckResult:
    """The map's joined check (no item) runs one command that the recorded duration gives more than the gate's limit."""
    if ctx.item is not None:
        return CheckResult(result="PASS", evidence="item")
    r = ctx.run("sleep 0.1")
    return CheckResult(result="PASS" if r.finished else "FAIL", evidence="joined")


def test_clrd_ac6_a_check_gives_longer_limits_in_order_with_no_argument_text(repo: Path) -> None:  # CLRD-AC6 (CLRD-B7)
    # through `start`: two commands of a gate's check, each recorded at 0.9 of the gate's limit, so given 1.125 times it
    limit = _gate_limit(4)
    spec_root = state_root_path(repo) / "runs" / "demo"
    _seed(spec_root, "T-old", 0.9 * limit, argv=["sleep", "0.1"])
    _seed(spec_root, "T-old", 0.9 * limit, argv=["sleep", "0.2"])
    ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    out = go(repo, ex, gate_flow(repo, check=callable_ref(_two_naps), check_timeout_s=limit))
    assert out.exit_code is ExitCode.FINISHED, out.message
    (rec,) = [r for r in records(repo) if r["kind"] == "check" and r["unit"] == "b"]
    entries = rec["longer_limits"]
    assert [e["prefix"] for e in entries] == ["sleep", "sleep"], entries
    assert all(e["gate_limit_s"] == limit and e["limit_read_from_s"] == pytest.approx(0.9 * limit) for e in entries)
    assert all(e["limit_s"] == pytest.approx(1.125 * limit) for e in entries), entries
    assert set(entries[0]) == {"prefix", "cwd", "at_base", "limit_s", "gate_limit_s", "limit_read_from_s"}
    assert "0.1" not in json.dumps(entries) and "0.2" not in json.dumps(entries)  # no argument text


def _hang_naps(ctx: Any) -> CheckResult:
    ctx.run("sleep 30")  # given 4.5 s from its record of 3.6 s: killed at them
    return CheckResult(result="PASS", evidence="hang")


def test_clrd_ac6_a_command_killed_at_its_given_seconds_pauses_with_its_entry(repo: Path) -> None:  # CLRD-AC6 (CLRD-B7)
    limit = _gate_limit(4)
    _seed(state_root_path(repo) / "runs" / "demo", "T-old", 0.9 * limit, argv=["sleep", "30"])
    ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    out = go(repo, ex, gate_flow(repo, check=callable_ref(_hang_naps), check_timeout_s=limit))
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "command_killed", out.message
    (rec,) = [r for r in records(repo) if r["kind"] == "check" and r["unit"] == "b"]
    assert rec["reason"] == "command_killed"
    (entry,) = rec["longer_limits"]
    assert entry["prefix"] == "sleep" and entry["limit_read_from_s"] == pytest.approx(0.9 * limit)
    assert entry["limit_s"] == pytest.approx(1.125 * limit) and "30" not in json.dumps(entry)


def test_clrd_ac10_the_entry_names_the_gate_limit_and_a_learned_limit(repo: Path) -> None:  # CLRD-AC10 (CLRD-B11, CLRD-B1, CLRD-B4), AC 5
    # an explicit `check_timeout_s` and a command recorded at 0.9 of it: given 1.125 times it, `learned`
    limit = _gate_limit(4)
    _seed(state_root_path(repo) / "runs" / "demo", "T-old", 0.9 * limit, argv=["sleep", "30"])
    ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    out = go(repo, ex, gate_flow(repo, check=callable_ref(_hang_naps), check_timeout_s=limit))
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "command_killed", out.message
    (entry,) = out.payload["command_killed"]
    assert entry["gate_limit_s"] == limit and entry["limit_read_from"] == "learned"
    # no argument text (a bare "30" would match digits of a float such as 4.5301)
    assert entry["limit_s"] == pytest.approx(1.125 * limit) and "sleep 30" not in json.dumps(entry)


def _hang_one_second(ctx: Any) -> CheckResult:
    ctx.run("sleep 30", timeout_s=1)  # its own limit of 1 s, well inside the gate's
    return CheckResult(result="PASS", evidence="hang")


def test_clrd_ac10_a_command_recorded_at_seven_tenths_is_configured(repo: Path) -> None:  # CLRD-AC10 (CLRD-B11, CLRD-B1), AC 5
    limit = _gate_limit(4)
    _seed(state_root_path(repo) / "runs" / "demo", "T-old", 0.7 * limit, argv=["sleep", "30"])
    ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    out = go(repo, ex, gate_flow(repo, check=callable_ref(_hang_one_second), check_timeout_s=limit))
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "command_killed", out.message
    (entry,) = out.payload["command_killed"]
    assert entry["gate_limit_s"] == limit and entry["limit_read_from"] == "configured"
    assert entry["limit_s"] <= limit


def test_clrd_ac10_a_learned_limit_after_the_wait_for_the_turn(base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # CLRD-AC10 (CLRD-B11, CLRD-B4), TRN-B5, CLIM-B7, AC 5: the wait is left out of the seconds the command ran
    repo, base = base_repo
    fake = Fake(release_at=0.5)
    store = _long_store(tmp_path, argv=("sleep", "30"), seconds=3.2)
    root = tmp_path / "state" / "runs" / "demo"
    _seed(root, "T-old", 3.2, argv=["sleep", "30"])  # 1.6 of the gate's 2 s: given the ceiling, 4 s
    ctx, _, held = _turn_ctx(repo, tmp_path, base, store=store, holder=True, fake=fake)
    assert held is not None
    fake.on_release = lambda: command_turn.release(tmp_path / "home", held[1])
    ctx.runs_root, ctx.gate_limit_s = root, 2.0
    ctx.deadline_at = time.monotonic() + 2
    fake.ctx = ctx
    r = ctx.run("sleep 30")
    held[0].release()
    ctx.cleanup()
    assert r.timed_out and r.waited_s >= 0.5
    (entry,), _ = checkmod.killed_commands([r.to_json()], None)
    assert entry["limit_read_from"] == "learned" and entry["gate_limit_s"] == 2.0
    assert entry["limit_s"] > entry["gate_limit_s"] and entry["limit_s"] <= 4.05  # at most the ceiling's 4 s
    assert entry["elapsed_s"] == pytest.approx(entry["limit_s"], abs=0.5) and entry["waited_s"] >= 0.5


def _hang_nap(ctx: Any) -> CheckResult:
    ctx.run("python nap.py h")  # `nap-h.txt` holds 3600: the command hangs
    return CheckResult(result="PASS", evidence="hang")


def _grow_nap(ctx: Any) -> CheckResult:
    r = ctx.run("python nap.py g")
    return CheckResult(result="PASS" if r.finished and not r.timed_out else "FAIL", evidence="grow")


def _with_python(spec: Any) -> Any:
    import dataclasses

    return dataclasses.replace(spec, allow_commands=("sleep", "python"))


def test_clrd_ac3_through_start_a_hanging_command_is_ended_at_the_ceiling_times_the_limit(repo: Path) -> None:  # CLRD-AC3 (CLRD-B3), AC 3
    limit = _gate_limit(4)
    _commit_naps(repo, {"h": "3600"})
    # recorded at four fifths of the ceiling's seconds (2 x limit): 1.25 times the record is the ceiling itself
    _seed(state_root_path(repo) / "runs" / "demo", "T-old", 0.8 * 2 * limit, argv=[*NAP_ARGV, "h"])
    ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    out = go(repo, ex, _with_python(gate_flow(repo, check=callable_ref(_hang_nap), check_timeout_s=limit)))
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "command_killed", out.message
    (entry,) = out.payload["command_killed"]
    assert entry["limit_s"] == pytest.approx(2 * limit), entry  # the ceiling times the gate's limit, not 2.5 times it
    (rec,) = [r for r in records(repo) if r["kind"] == "check" and r["unit"] == "b"]
    assert rec["reason"] == "command_killed"
    (longer,) = rec["longer_limits"]
    assert longer["limit_s"] == pytest.approx(2 * limit) and longer["gate_limit_s"] == limit


def test_clrd_ac2_through_start_a_series_of_growing_runs_is_never_ended_at_a_limit_nobody_raised(repo: Path) -> None:  # CLRD-AC2 (CLRD-B1), AC 2
    limit = _gate_limit(4)
    seconds, given = 0.9 * limit, []
    _seed(state_root_path(repo) / "runs" / "demo", "T-old", 0.9 * limit, argv=[*NAP_ARGV, "g"])  # the run before them
    for n in (1, 2, 3):  # three runs of one gate, each taking a tenth longer than the one before; nothing else changes
        _commit_naps(repo, {"g": f"{seconds:.3f}"})
        ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
        out = go(repo, ex, _with_python(gate_flow(repo, check=callable_ref(_grow_nap), check_timeout_s=limit)),
                 task=f"T-{n}")
        assert out.exit_code is ExitCode.FINISHED, (n, out.message, out.payload)  # none is ended at a limit
        (rec,) = [r for r in records(repo, f"T-{n}") if r["kind"] == "check" and r["unit"] == "b"]
        given.append([e["limit_s"] for e in rec.get("longer_limits", [])])
        seconds *= 1.1
    assert all(g and g[0] > limit for g in given), given  # each was given more than the gate's limit, from the rows before
    assert given[2][0] > given[1][0]  # and the third run, 1.089 times the limit, was given more than the second


def _over_naps(ctx: Any) -> CheckResult:
    """Two commands, one recorded at 0.9 of the gate's limit and one over it, each running longer than that limit."""
    runs = [ctx.run("python nap.py g"), ctx.run("python nap.py o")]
    ok = all(r.finished and not r.timed_out and r.exit_code == 0 for r in runs)
    return CheckResult(result="PASS" if ok else "FAIL", evidence="over")


def _fail_nap(ctx: Any) -> CheckResult:
    r = ctx.run("python nap.py f")  # `nap-f.txt` holds `0 1`: it exits 1 at once
    if r.finished and r.exit_code:
        return CheckResult(result="FAIL", evidence=f"exit {r.exit_code}",
                           findings=[CheckFinding(status="fail", criterion="c-b", message=f"exit {r.exit_code}")])
    return CheckResult(result="PASS", evidence="exit 0")


def test_clrd_ac1_through_start_a_command_recorded_near_or_over_the_limit_finishes_and_the_gate_decides(repo: Path) -> None:  # CLRD-AC1 (CLRD-B1), AC 1
    limit = _gate_limit(4)
    _commit_naps(repo, {"g": f"{1.05 * limit:.3f}", "o": f"{1.15 * limit:.3f}"})  # both run longer than the gate's limit
    root = state_root_path(repo) / "runs" / "demo"
    _seed(root, "T-old", 0.9 * limit, argv=[*NAP_ARGV, "g"])  # recorded at 0.9 of the limit, and over it
    _seed(root, "T-old", 1.1 * limit, argv=[*NAP_ARGV, "o"])
    ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    out = go(repo, ex, _with_python(gate_flow(repo, check=callable_ref(_over_naps), check_timeout_s=limit)))
    assert out.exit_code is ExitCode.FINISHED, (out.message, out.payload)  # neither was ended; the gate passed on the real result
    (rec,) = [r for r in records(repo) if r["kind"] == "check" and r["unit"] == "b"]
    assert rec["result"] == "PASS" and rec.get("reason") is None
    given = [(e["limit_s"], e["limit_read_from_s"]) for e in rec["longer_limits"]]  # 1.25 times each record, in order
    assert given == [(pytest.approx(1.25 * 0.9 * limit), pytest.approx(0.9 * limit)),
                     (pytest.approx(1.25 * 1.1 * limit), pytest.approx(1.1 * limit))], given


def test_clrd_ac4_through_start_a_failing_command_still_fails_the_gate_and_both_numbers_are_held(repo: Path) -> None:  # CLRD-AC4 (CLRD-B8), AC 4
    limit = _gate_limit(4)
    _commit_naps(repo, {"f": "0 1"})
    root = state_root_path(repo) / "runs" / "demo"
    _seed(root, "T-old", 0.9 * limit, argv=[*NAP_ARGV, "f"])  # given 1.125 times the gate's limit
    ex = standin("claude", steps=[A_DONE] * 8, judges=[judge()] * 8)
    out = go(repo, ex, _with_python(gate_flow(repo, check=callable_ref(_fail_nap), check_timeout_s=limit, retry_budget=1)))
    assert (out.payload or {}).get("reason") != "command_killed", out.message
    first = [r for r in records(repo) if r["kind"] == "check" and r["unit"] == "b"][0]
    assert first["result"] == "FAIL" and first["environmental"] is False and first.get("reason") is None  # the longer limit loosens nothing
    (entry,) = first["longer_limits"]  # the check's record holds both numbers and what the longer was read from
    assert entry["gate_limit_s"] == limit and entry["limit_s"] == pytest.approx(1.125 * limit)
    assert entry["limit_read_from_s"] == pytest.approx(0.9 * limit)
    mine = [r for r in _rows(root / "T-1" / "command_runs.jsonl") if r["run"]["argv"] == [*NAP_ARGV, "f"]]
    assert mine and mine[0]["run"]["exit_code"] == 1  # the command's row: the real result, with both numbers
    assert mine[0]["run"]["gate_limit_s"] == limit and mine[0]["run"]["limit_s"] == pytest.approx(1.125 * limit)
    assert mine[0]["run"]["limit_read_from_s"] == pytest.approx(0.9 * limit)


def test_clrd_ac6_a_check_whose_commands_got_what_remained_has_no_longer_limits(repo: Path) -> None:  # CLRD-AC6 (CLRD-B7)
    ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    out = go(repo, ex, gate_flow(repo, check=callable_ref(_two_naps), check_timeout_s=_gate_limit(4)))
    assert out.exit_code is ExitCode.FINISHED, out.message
    (rec,) = [r for r in records(repo) if r["kind"] == "check" and r["unit"] == "b"]
    assert "longer_limits" not in rec


def test_clrd_ac6_a_map_joined_check_holds_longer_limits(repo: Path) -> None:  # CLRD-AC6 (CLRD-B7)
    import dataclasses

    from .test_map_concurrent import concurrent
    from .test_map_concurrent import go as go_map
    from .test_map_concurrent_writers import TWO, Writes, recs_of

    spec = concurrent(tools=("read", "write"), check=callable_ref(_joined_naps))
    spec = dataclasses.replace(spec, allow_commands=("sleep",))
    seed_root = state_root_path(repo) / "runs" / spec.name
    _seed(seed_root, "T-old", 2000, argv=["sleep", "0.1"])  # the joined check's gate limit is the default (1800 s)
    ex = Writes(TWO, {"p1": {"one.txt": "1\n"}, "p2": {"two.txt": "2\n"}})
    go_map(repo, spec, ex)
    (rec,) = [r for r in recs_of(repo, "check") if r["unit"] == "phase" and r["item"] is None]
    (entry,) = rec["longer_limits"]
    assert entry["prefix"] == "sleep" and entry["limit_read_from_s"] == pytest.approx(2000)
    assert entry["limit_s"] > entry["gate_limit_s"] and "0.1" not in json.dumps(entry)


# ---- Phase 5: the reading before a run (CLRD-B10; the longest recorded duration of each unit) ----

_NO_UNIT = object()  # a row written before the `unit` field


def _seed_unit(runs_root: Path, thread: str, duration: float | None, *, unit: Any = "gate", finished: bool = True,
               outcome: str = "finished", waited: float | None = None, overlapped: bool | None = None) -> None:
    """One row of `<runs_root>/<thread>/command_runs.jsonl` as `checks._store` writes it, with the gate's `unit`."""
    run: dict[str, Any] = {"argv": ARGV, "cwd": None, "finished": finished, "outcome": outcome,
                           "duration_s": duration, "at_base": False}
    if waited is not None:
        run["waited_s"] = waited
    if overlapped is not None:
        run["overlapped"] = overlapped
    row: dict[str, Any] = {"key": "k", "at_base": False, "run": run}
    if unit is not _NO_UNIT:
        row["unit"] = unit
    folder = runs_root / thread
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "command_runs.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")


def test_clrd_ac9_the_longest_qualifying_run_is_read_for_each_unit(tmp_path: Path) -> None:  # CLRD-AC9 (CLRD-B10)
    root = tmp_path / "runs" / "demo"
    _seed_unit(root, "T-1", 40)
    _seed_unit(root, "T-2", 90)
    _seed_unit(root, "T-2", 30, unit="other")
    assert recorded.recorded_by_unit(root) == {"gate": 90.0, "other": 30.0}


def test_clrd_ac9_killed_waited_overlapped_unitless_and_null_unit_rows_count_for_nothing(tmp_path: Path) -> None:  # CLRD-AC9 (CLRD-B10)
    root = tmp_path / "runs" / "demo"
    _seed_unit(root, "T-1", 500, finished=False, outcome="killed")
    _seed_unit(root, "T-1", 400, waited=5.0)
    _seed_unit(root, "T-1", 300, overlapped=True)
    _seed_unit(root, "T-1", 200, unit=_NO_UNIT)  # written before this change
    _seed_unit(root, "T-1", 150, unit=None)  # a script's command has no gate
    _seed_unit(root, "T-1", 35, unit="solo", waited=0.0, overlapped=False)  # neither fact is a no: it counts
    assert recorded.recorded_by_unit(root) == {"solo": 35.0}


def test_clrd_ac9_an_unchanged_file_is_not_parsed_again_by_the_unit_reader(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # CLRD-AC9 (CLRD-B10)
    root = tmp_path / "runs" / "demo"
    _seed_unit(root, "T-1", 30)
    parses: list[Path] = []
    real: Callable[[Path], list[tuple[str | None, dict[str, Any]]]] = recorded._read_unit_rows

    def counting(path: Path) -> list[tuple[str | None, dict[str, Any]]]:
        parses.append(path)
        return real(path)

    monkeypatch.setattr(recorded, "_read_unit_rows", counting)
    assert recorded.recorded_by_unit(root) == {"gate": 30.0}
    assert recorded.recorded_by_unit(root) == {"gate": 30.0}
    assert len(parses) == 1  # the second read found the same size and modification time
    _seed_unit(root, "T-1", 45)  # an appended row changes the file: it is read at the next read
    assert recorded.recorded_by_unit(root) == {"gate": 45.0}
    assert len(parses) == 2


def test_clrd_ac9_a_cut_row_an_unreadable_file_a_removed_thread_and_no_root_give_nothing(tmp_path: Path) -> None:  # CLRD-AC9 (CLRD-B10)
    root = tmp_path / "runs" / "demo"
    _seed_unit(root, "T-1", 25)
    with open(root / "T-1" / "command_runs.jsonl", "a", encoding="utf-8") as fh:
        fh.write('{"key": "k", "unit": "gate", "run": {"argv": ["make"')  # a half-written last line
    assert recorded.recorded_by_unit(root) == {"gate": 25.0}
    _seed_unit(root, "T-2", 10)
    (root / "T-2" / "command_runs.jsonl").unlink()
    (root / "T-2" / "command_runs.jsonl").mkdir()  # an unreadable file: a folder in its place
    assert recorded.recorded_by_unit(root) == {"gate": 25.0}
    shutil.rmtree(root / "T-2")  # a thread folder removed between two reads
    assert recorded.recorded_by_unit(root) == {"gate": 25.0}
    assert recorded.recorded_by_unit(None) == {}
    assert recorded.recorded_by_unit(tmp_path / "runs" / "missing") == {}
