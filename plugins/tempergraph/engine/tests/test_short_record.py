"""A thread's last process writes its short record, the last file of its run folder (LOS-B23, LOS-AC9, LOS-AC1)."""

from __future__ import annotations

import json
import os
import stat
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin

from .test_cli import cli, happy
from .test_run import DRAFT, REVIEW, judge, verdict_block

# What LOS-B8 lets a run folder hold, plus the files other specs give it; `short-record.json` is the one new name.
FOLDER = {"run.jsonl", "evidence", "findings.json", "loop.jsonl", "engine.json", "exit.json", "short-record.json",
          "process.log", "lineage.json", "content", "sessions", "checks", "hooks", "answers", "control",
          "manifest.json", "breakpoint.json", "pause-mark.json"}


def folder(repo: Path, task: str) -> Path:
    return repo / ".tempergraph" / "runs" / "demo" / task


def short(repo: Path, task: str) -> dict[str, Any]:
    doc = json.loads((folder(repo, task) / "short-record.json").read_text(encoding="utf-8"))
    assert isinstance(doc, dict)
    return doc


def log(repo: Path, task: str) -> list[dict[str, Any]]:
    lines = (folder(repo, task) / "run.jsonl").read_text(encoding="utf-8").splitlines()
    return [r for r in map(json.loads, lines) if isinstance(r.get("seq"), int)]


def row(repo: Path, task: str) -> dict[str, Any]:
    code, doc, err = cli(repo, None, "status", f"demo/{task}")
    assert code == 0, err
    return dict(doc["threads"][0])


def newest_with_unit(repo: Path, task: str) -> dict[str, Any]:
    return [r for r in log(repo, task) if r.get("unit")][-1]


def agrees(repo: Path, task: str) -> dict[str, Any]:
    """The record equals the status row and the run log on every fact LOS-B23 names (LOS-AC9)."""
    rec, st, recs = short(repo, task), row(repo, task), log(repo, task)
    assert rec["thread_id"] == f"demo/{task}"
    assert rec["state"] == st["state"]
    assert rec["exit_code"] == st.get("exit_code")
    assert rec["exit_reason"] == st.get("exit_reason")
    cost = st.get("cost") or {}
    assert rec["cost"] == {"reported": cost.get("reported"), "estimated": cost.get("estimated")}
    assert (rec["last"], rec["last_ts"]) == (recs[-1]["kind"], recs[-1]["ts"])
    newest = newest_with_unit(repo, task)
    assert (rec["unit"], rec["item"], rec["attempt"]) == (newest["unit"], newest.get("item"), newest.get("attempt"))
    entered = [r for r in recs if r["kind"] == "unit_entered" and r["unit"] == rec["unit"]]
    assert rec["visit"] == (entered[-1]["visit"] if entered else None)
    return rec


def is_the_last_file(repo: Path, task: str) -> None:
    here = folder(repo, task)
    mine = (here / "short-record.json").stat().st_mtime_ns
    others = [p.stat().st_mtime_ns for p in here.rglob("*") if p.is_file() and p.name != "short-record.json"]
    assert mine >= max(others)
    assert not [p for p in here.iterdir() if p.name.startswith(".")]  # replaced whole: no temporary file is left
    assert stat.S_IMODE((here / "short-record.json").stat().st_mode) & 0o077 == 0 or os.name != "posix"


def test_a_finished_thread_leaves_its_record_last(repo: Path) -> None:  # LOS-AC9 (LOS-B23), LOS-AC1
    code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", "T-1")
    assert code == 0, err
    rec = agrees(repo, "T-1")
    assert rec["state"] == "finished" and rec["exit_code"] == 0
    is_the_last_file(repo, "T-1")
    assert {p.name for p in folder(repo, "T-1").iterdir()} <= FOLDER  # the one new file is the record
    assert isinstance(rec["schema_version"], int)


def test_a_paused_thread_names_the_unit_it_waits_at(repo: Path) -> None:  # LOS-AC9 (LOS-B23)
    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    code, _, _ = cli(repo, ex, "run", "demo", "notes", "--task-id", "T-2")
    assert code == ExitCode.PAUSED
    rec = agrees(repo, "T-2")
    assert rec["state"] == "paused" and rec["exit_code"] == int(ExitCode.PAUSED)
    assert rec["unit"] == row(repo, "T-2")["pending_gates"][0]["unit"]
    is_the_last_file(repo, "T-2")


def test_a_thread_answered_and_finished_holds_its_finish(repo: Path) -> None:  # LOS-AC9 (LOS-B23)
    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    cli(repo, ex, "run", "demo", "notes", "--task-id", "T-3")
    assert short(repo, "T-3")["state"] == "paused"
    ex.steps, ex.judges = [REVIEW], [judge()]
    code, _, err = cli(repo, ex, "resume", "demo", "T-3", "--decision", "proceed")
    assert code == 0, err
    rec = agrees(repo, "T-3")
    assert rec["state"] == "finished" and rec["exit_code"] == 0
    is_the_last_file(repo, "T-3")


def test_a_thread_a_person_stops_holds_the_stop(repo: Path) -> None:  # LOS-AC9 (LOS-B23)
    code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", "T-4", "--pause-before", "draft")
    assert code == ExitCode.PAUSED, err
    code, _, err = cli(repo, happy(), "resume", "demo", "T-4", "--decision", "stop")
    assert code == ExitCode.STOPPED, err
    rec = agrees(repo, "T-4")
    assert rec["exit_code"] == int(ExitCode.STOPPED) and rec["exit_reason"] == "person"
    is_the_last_file(repo, "T-4")


def test_a_record_built_from_another_log_is_not_current(repo: Path) -> None:  # LOS-AC11 (LOS-B27)
    from tempergraph.store import short_record

    root = repo / ".tempergraph"
    code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", "T-7")
    assert code == 0, err
    assert short_record.read_current(root, "demo", "T-7") is not None
    here = folder(repo, "T-7")
    later = (here / "run.jsonl").stat().st_mtime + 3600
    os.utime(here / "short-record.json", (later, later))  # the clock went back: the record looks newer than any write
    with open(here / "run.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"seq": 10_000, "kind": "resume", "ts": "2030-01-01T00:00:00Z"}) + "\n")
    os.utime(here / "run.jsonl", (later - 60, later - 60))
    assert short_record.read_current(root, "demo", "T-7") is None


def test_a_record_is_left_to_the_process_that_wrote_the_log_last(repo: Path) -> None:  # LOS-AC11 (LOS-B27)
    from tempergraph.store import short_record

    root = repo / ".tempergraph"
    cli(repo, happy(), "run", "demo", "notes", "--task-id", "T-8")
    (folder(repo, "T-8") / "short-record.json").unlink()
    row = {"thread_id": "demo/T-8", "state": "finished", "exit_code": 0}
    assert short_record.write(root, "demo", "T-8", row, log_bytes=1) is True  # the log is not 1 byte long
    assert not (folder(repo, "T-8") / "short-record.json").exists()


def test_no_record_is_written_while_another_process_holds_the_thread(repo: Path) -> None:  # LOS-AC11 (LOS-B27)
    from tempergraph.durability.lock import RunLock
    from tempergraph.run import runner
    from tempergraph.store.layout import lock_path

    from .fixtures.workflows import two_step

    root = repo / ".tempergraph"
    cli(repo, happy(), "run", "demo", "notes", "--task-id", "T-9")
    record = folder(repo, "T-9") / "short-record.json"
    record.unlink()
    with RunLock(lock_path(root, "demo", "T-9")):
        runner._short_record(root, two_step(), "T-9")
    assert not record.exists()
