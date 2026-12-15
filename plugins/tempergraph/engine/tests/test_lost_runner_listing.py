"""The read verbs name `handover` for a lost runner that awaits it and never a text of the run (LRH-B5, LRH-B6,
LRH-AC5, LRH-AC6), on a thread a real stand-in run killed."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.executors.standins import standin
from tempergraph.improve import lost
from tempergraph.observe import attention as attention_mod
from tempergraph.observe import stop_document
from tempergraph.run.runner import ledger_rows, start
from tempergraph.store.layout import run_dir, state_root_path

from .test_lost_runner import NO_SLEEP, kill, loop_on, lost_rows, spec_of, verb
from .test_run import DRAFT, registry

COMMAND = "tempergraph handover demo/T-1"


class Clock(datetime):
    at: datetime

    @classmethod
    def now(cls, tz: Any = None) -> Clock:  # type: ignore[override]
        return cls.fromtimestamp(cls.at.timestamp(), tz or UTC)


def move_clock(monkeypatch: pytest.MonkeyPatch, repo: Path, days: float) -> None:
    log = run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl"
    last = json.loads(log.read_text().strip().splitlines()[-1])
    newest = datetime.fromisoformat(str(last["ts"]).replace("Z", "+00:00"))
    if newest.tzinfo is None:
        newest = newest.replace(tzinfo=UTC)
    for mod in (stop_document, lost, attention_mod):
        monkeypatch.setattr(mod, "datetime", Clock)
    Clock.at = newest + timedelta(days=days)


def listed(repo: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    code, status, err = verb(repo, "status", "demo/T-1", "--json")
    assert code == 0, err
    code, att, err = verb(repo, "attention", "--json")
    assert code == 0, err
    return status["threads"][0], [i for i in att["items"] if i["kind"] == "lost_runner"]


def test_lrh_ac5_status_and_attention_name_handover_inside_the_window_until_it_is_run(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # LRH-AC5, AC 1
    loop_on(monkeypatch)
    kill(repo)
    move_clock(monkeypatch, repo, 6)
    row, items = listed(repo)
    assert row["hand_over"] == COMMAND
    (item,) = items
    assert item["command"] == COMMAND and item["thread_id"] == "demo/T-1" and item["age_s"] is not None
    assert item["unit"] is None and item["item"] is None
    code, text, _ = verb(repo, "attention")
    assert code == 0 and "lost_runner" in text and COMMAND in text and "None" not in text
    assert verb(repo, "handover", "demo/T-1")[0] == 0 and len(lost_rows(repo)) == 1
    row, items = listed(repo)
    assert "hand_over" not in row and items == []
    code, text, _ = verb(repo, "attention")
    assert COMMAND not in text


def test_lrh_ac5_a_lost_runner_older_than_the_window_is_named_by_no_read_verb(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # LRH-AC5, AC 1
    kill(repo)
    move_clock(monkeypatch, repo, 8)
    row, items = listed(repo)
    assert "hand_over" not in row and items == []
    assert COMMAND not in verb(repo, "attention")[1]
    assert lost_rows(repo) == []


def test_lrh_ac5_a_thread_with_a_live_run_lock_or_a_finished_thread_is_not_named(repo: Path) -> None:
    # LRH-AC5, AC 1
    from tempergraph.durability.lock import RunLock
    from tempergraph.store.layout import lock_path

    kill(repo)
    lock = RunLock(lock_path(state_root_path(repo), "demo", "T-1"))
    lock.acquire()
    try:
        row, items = listed(repo)
    finally:
        lock.release()
    assert "hand_over" not in row and items == []


def test_lrh_ac6_no_text_of_the_run_is_in_any_output_or_record_of_the_listing_and_the_hand_over(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # LRH-AC6, AC 2
    canary = "zqxcanaryword-lrh"
    loop_on(monkeypatch)
    ex = standin("claude", steps=[DRAFT, DRAFT], judges=[])
    with pytest.raises(AssertionError):
        start(spec_of(), "T-1", {"request": f"write notes about {canary}"}, repo, registry(ex), NO_SLEEP)
    log = run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl"
    # the canary also sits in an output, the feedback and the check notes of the thread's own log
    with log.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"kind": "check", "unit": "draft", "result": "FAIL", "evidence": f"note {canary}",
                            "ts": datetime.now(UTC).isoformat().replace("+00:00", "Z")}) + "\n")
    seen = []
    for argv in (("status", "demo/T-1", "--json"), ("status", "--json"), ("attention", "--json"), ("attention",),
                 ("why", "demo/T-1", "--json"), ("why", "demo/T-1")):
        code, out, err = verb(repo, *argv)
        assert code == 0, err
        seen.append(json.dumps(out) if not isinstance(out, str) else out)
    code, out, err = verb(repo, "handover", "demo/T-1")
    assert code == 0, err
    seen.append(json.dumps(out))
    for shown in seen:
        assert canary not in shown
    (row,) = lost_rows(repo)
    assert canary not in json.dumps(row)
    written = [r for r in ledger_rows(state_root_path(repo)) if r.get("thread_id") == "demo/T-1"]
    assert canary not in json.dumps(written)
    after = [json.loads(ln) for ln in log.read_text().splitlines()]
    recorded = [r for r in after if r.get("kind") == "finding_recorded"]
    assert recorded and canary not in json.dumps(recorded)
