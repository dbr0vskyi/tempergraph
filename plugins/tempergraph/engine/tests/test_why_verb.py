"""The `why` verb: the stop document of a thread that is not running, read-only (STD-B1 to STD-B5, STD-AC1 to STD-AC3,
STD-AC10)."""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph import detach
from tempergraph.constants import SCHEMA, ExitCode
from tempergraph.executors.standins import standin
from tempergraph.observe import stop_document
from tempergraph.run import runner
from tempergraph.store.layout import checkpoint_path, home_path, lock_path, state_root_path

from .conftest import hash_tree
from .fixtures.workflows import two_step
from .test_cli import cli, happy
from .test_detail import CANARY
from .test_detail_pause_block import interrupt, payload
from .test_reports import paused_run
from .test_run import DRAFT, go, judge, registry
from .test_stop_at_pause import FAIL, NO_SLEEP, paused_on_retries, stop
from .test_stop_document import attempt_records, exited, gate, started, status_row
from .test_stop_resume import stopped_run


@contextmanager
def held(repo: Path, task: str) -> Iterator[None]:
    from tempergraph.durability.lock import RunLock

    lock = RunLock(lock_path(state_root_path(repo), "demo", task))
    lock.acquire()
    try:
        yield
    finally:
        lock.release()


def killed(repo: Path, task: str) -> None:
    """A runner that dies before its exit record: the judge call raises."""
    with pytest.raises(AssertionError):
        go(repo, standin("claude", steps=[DRAFT], judges=[]), task=task)


def test_std_ac1_why_prints_the_text_form_of_a_paused_stopped_unfinished_and_finished_thread(repo: Path) -> None:
    # STD-AC1
    stopped_run(repo, "drain")  # stopped_run names its thread T-1
    paused_run(repo, "T-2")
    paused_on_retries(repo, "T-3")
    assert stop(repo, "T-3", standin("claude", steps=[], judges=[])).exit_code is ExitCode.STOPPED
    assert cli(repo, happy(), "run", "demo", "notes", "--task-id", "T-4")[0] == 0
    for task, state in (("T-1", "unfinished"), ("T-2", "paused"), ("T-3", "stopped"), ("T-4", "finished")):
        code, text, err = cli(repo, None, "why", f"demo/{task}")
        assert code == 0, err
        assert isinstance(text, str) and f"demo/{task}" in text and state in text, text
        code, doc, _ = cli(repo, None, "why", f"demo/{task}", "--json")
        assert code == 0 and list(doc)[0] == "schema_version" and doc["schema_version"] == SCHEMA["stop"]
        assert doc["thread_id"] == f"demo/{task}" and doc["state"] == state


def test_std_ac1_why_of_a_running_thread_prints_one_line_and_in_json_four_keys(repo: Path) -> None:  # STD-AC1
    paused_run(repo, "T-1")
    with held(repo, "T-1"):
        code, text, _ = cli(repo, None, "why", "demo/T-1")
        assert code == 0 and isinstance(text, str) and "running" in text and len(text.strip().splitlines()) == 1
        code, doc, _ = cli(repo, None, "why", "demo/T-1", "--json")
    assert code == 0
    assert list(doc) == ["schema_version", "thread_id", "workflow", "state"] and doc["state"] == "running"


def test_std_ac1_a_bare_task_id_and_a_selector_naming_several_threads_exit_2(repo: Path) -> None:  # STD-AC1
    paused_run(repo, "T-1")
    paused_run(repo, "T-2")
    assert cli(repo, None, "why", "T-1")[0] == ExitCode.USAGE
    assert cli(repo, None, "why", "demo")[0] == ExitCode.USAGE
    assert cli(repo, None, "why", "demo/T-9")[0] == ExitCode.USAGE


def test_std_ac2_why_changes_no_file_adds_no_record_and_starts_no_process(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # STD-AC2
    started_: list[Any] = []
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "detached")
    monkeypatch.setattr(detach, "start", lambda *a, **k: started_.append((a, k)) or True)
    assert cli(repo, happy(), "run", "demo", "notes", "--task-id", "T-1")[0] == 0
    paused_run(repo, "T-2")
    paused_on_retries(repo, "T-3")
    assert stop(repo, "T-3", standin("claude", steps=[], judges=[])).exit_code is ExitCode.STOPPED
    killed(repo, "T-4")
    again = paused_on_retries(repo, "T-5")  # paused, answered with `retry`, paused again at its spent budget
    again.steps, again.judges = [DRAFT] * 3, [judge(FAIL)] * 3
    back = runner.resume(two_step(), "T-5", repo, registry(again), decision="retry", settings=NO_SLEEP)
    assert back.exit_code is ExitCode.PAUSED, back.message
    started_.clear()
    root = state_root_path(repo)
    before = (hash_tree(root), hash_tree(home_path()))
    ex = standin("claude", steps=[], judges=[])
    for task in ("T-1", "T-2", "T-3", "T-4", "T-5"):
        for extra in ((), ("--json",)):
            assert cli(repo, ex, "why", f"demo/{task}", *extra)[0] == 0
    with held(repo, "T-2"):
        assert cli(repo, ex, "why", "demo/T-2")[0] == 0
    code, doc, _ = cli(repo, ex, "why", "demo/T-3", "--json")  # a thread whose document holds the new facts
    assert code == 0 and doc["state"] == "stopped" and doc["budgets"] and doc["events"] and doc["events_command"]
    assert doc["run"]["last_seq"] and "events demo/T-3 --since" in doc["events_command"]
    code, text, _ = cli(repo, ex, "why", "demo/T-3")
    assert code == 0 and "budgets:" in text and "last records:" in text and "read on with:" in text
    code, doc, _ = cli(repo, ex, "why", "demo/T-5", "--json")  # paused after an answer, with the new facts
    assert code == 0 and doc["state"] == "paused" and doc["budgets"] and doc["events"] and doc["events_command"]
    code, text, _ = cli(repo, ex, "why", "demo/T-5")
    assert code == 0 and "budgets:" in text and "last records:" in text and "read on with:" in text
    assert (hash_tree(root), hash_tree(home_path())) == before
    assert ex.calls == [] and started_ == []


def test_std_ac18_an_unreadable_checkpoint_prints_one_unreadable_line_and_exits_0(repo: Path) -> None:
    # STD-AC18, AC 4: a really corrupt checkpoint file, read as `status` reads it
    paused_run(repo, "T-1")
    assert cli(repo, None, "why", "demo/T-9")[0] == ExitCode.USAGE
    root = state_root_path(repo)
    db = checkpoint_path(root, "demo")
    assert db.is_file()
    for side in db.parent.glob(db.name + "-*"):
        side.unlink()
    db.write_bytes(b"this is not a database file" * 40)
    before = hash_tree(root)
    [row] = cli(repo, None, "status", "demo/T-1")[1]["threads"]
    assert row["state"] == "unreadable" and row["error"]
    code, text, err = cli(repo, None, "why", "demo/T-1")
    assert code == 0, err
    assert isinstance(text, str) and len(text.strip().splitlines()) == 1
    assert "unreadable" in text and row["error"] in text and "Traceback" not in text + str(err)
    code, doc, _ = cli(repo, None, "why", "demo/T-1", "--json")
    assert code == 0
    assert list(doc) == ["schema_version", "thread_id", "workflow", "state", "error"]
    assert doc["state"] == "unreadable" and doc["error"] == row["error"] and doc["thread_id"] == "demo/T-1"
    assert hash_tree(root) == before


class Clock(datetime):
    at: datetime

    @classmethod
    def now(cls, tz: Any = None) -> Clock:  # type: ignore[override]
        return cls.fromtimestamp(cls.at.timestamp(), tz or UTC)


def newest_ts(repo: Path, task: str) -> datetime:
    log = state_root_path(repo) / "demo" / task / "run.jsonl"
    if not log.exists():
        from tempergraph.store.layout import run_dir

        log = run_dir(state_root_path(repo), "demo", task) / "run.jsonl"
    last = json.loads(log.read_text().strip().splitlines()[-1])
    return datetime.fromisoformat(str(last["ts"]).replace("Z", "+00:00"))


def test_std_ac3_a_lost_runner_inside_the_window_names_handover_and_outside_it_names_no_verb(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # STD-AC3
    from tempergraph.improve import lost

    killed(repo, "T-1")
    newest = newest_ts(repo, "T-1")
    if newest.tzinfo is None:
        newest = newest.replace(tzinfo=UTC)
    monkeypatch.setattr(stop_document, "datetime", Clock)
    monkeypatch.setattr(lost, "datetime", Clock)
    Clock.at = newest + timedelta(days=6)
    code, doc, _ = cli(repo, None, "why", "demo/T-1", "--json")
    assert code == 0 and doc["runner_lost"] is True and doc["hand_over"] == "tempergraph handover demo/T-1"
    code, text, _ = cli(repo, None, "why", "demo/T-1")
    assert "tempergraph handover demo/T-1" in text
    Clock.at = newest + timedelta(days=8)
    code, doc, _ = cli(repo, None, "why", "demo/T-1", "--json")
    assert doc["runner_lost"] is True and doc["hand_over"] is None
    code, text, _ = cli(repo, None, "why", "demo/T-1")
    assert "tempergraph handover" not in text and "tempergraph status" not in text


def test_std_ac3_why_and_status_leave_the_ledger_alone_and_handover_adds_one_row_after_which_why_names_no_verb(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # STD-AC3
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "detached")
    monkeypatch.setattr(detach, "start", lambda *a, **k: True)
    killed(repo, "T-1")
    root = state_root_path(repo)

    def handed() -> int:
        return len([r for r in runner.ledger_rows(root) if r.get("kind") == "run_segment"
                    and r.get("thread_id") == "demo/T-1" and r.get("reason") == "runner_lost"])

    base = handed()
    assert cli(repo, None, "why", "demo/T-1")[0] == 0 and handed() == base
    assert cli(repo, None, "status", "demo/T-1")[0] == 0 and handed() == base
    assert cli(repo, None, "why", "demo/T-1", "--json")[1]["hand_over"] == "tempergraph handover demo/T-1"
    assert cli(repo, None, "handover", "demo/T-1")[0] == 0
    assert handed() == base + 1
    code, doc, _ = cli(repo, None, "why", "demo/T-1", "--json")
    assert code == 0 and doc["runner_lost"] is True and doc["hand_over"] is None
    assert "tempergraph handover" not in cli(repo, None, "why", "demo/T-1")[1]
    assert cli(repo, None, "handover", "demo/T-1")[0] == 0 and handed() == base + 1


def test_std_ac10_a_canary_is_in_neither_form_and_a_300_character_command_is_whole_in_both(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # STD-AC10
    assert cli(repo, happy(), "run", "demo", "notes", "--task-id", "T-1")[0] == 0
    command = "tempergraph resume demo T-1 --decision proceed --reason other # " + "x" * 240
    finding = {"criterion": "c1", "problem": f"leaked {CANARY}", "fix": f"rotate {CANARY}"}
    ask = {"name": "q", "text": f"token {CANARY}?", "kind": "text", "choices": [CANARY], "required": True,
           "default": CANARY, "answered": False}
    p = payload(kind="input", blockers=[finding], questions=[ask], resume=command)
    recs = [started(), *attempt_records(), exited(3, "paused")]
    recs[2]["evidence"] = f"saw {CANARY}"
    row = status_row(gate(kind="input", resume=command), state="paused")
    monkeypatch.setattr(stop_document, "status_row", lambda *a, **k: row)
    monkeypatch.setattr(stop_document, "_snapshot", lambda *a, **k: interrupt(p))
    monkeypatch.setattr(stop_document, "records", lambda *a, **k: recs)
    code, text, _ = cli(repo, None, "why", "demo/T-1")
    assert code == 0 and isinstance(text, str)
    code, raw, _ = cli(repo, None, "why", "demo/T-1", "--json")
    assert code == 0
    dump = json.dumps(raw, ensure_ascii=False)
    for shown in (text, dump):
        assert CANARY not in shown and "CANARY0123456789" not in shown
    assert command in text and raw["resume"] == [command]
