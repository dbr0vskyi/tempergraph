"""The reader of a thread's checkpoint history gives the payload of each pause as it stood while the pause waited
(RDD-AC18, task AC 2), from the state a real run of a fixture workflow wrote, and writes nothing."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.durability import engine_file
from tempergraph.durability.checkpoint import pause_history
from tempergraph.executors.standins import standin
from tempergraph.store.layout import state_root_path

from .conftest import hash_tree
from .fixtures.workflows import two_step
from .test_agent_reason import PERSON, decide
from .test_run import DRAFT, REVIEW, go, judge, verdict_block

UNV = judge(verdict_block("UNVERIFIABLE"))


def twice(repo: Path) -> Any:
    """A thread paused at `review`, answered with `retry`, paused there again and answered with `proceed`."""
    ex = standin("claude", steps=[DRAFT, REVIEW, REVIEW, REVIEW], judges=[judge(), UNV, UNV, judge()])
    assert go(repo, ex).exit_code is ExitCode.PAUSED
    assert decide(repo, ex, "retry", PERSON, operator_reason="judge_error").exit_code is ExitCode.PAUSED
    done = decide(repo, ex, "proceed", PERSON)
    assert done.exit_code is ExitCode.FINISHED, done.message
    return ex


def _store(repo: Path) -> Path:
    return engine_file.checkpoint_of(state_root_path(repo), "demo", "T-1")


def test_the_history_holds_the_payload_of_each_pause_in_the_order_asked(repo: Path) -> None:  # RDD-AC18, AC 2
    twice(repo)
    got = pause_history(_store(repo), two_step(), "demo/T-1")
    assert got is not None
    mine = [e for e in got if e["unit"] == "review"]
    assert len(mine) == 2
    for e in mine:
        p = e["payload"]
        assert p["kind"] == "escalation" and p["unit"] == "review" and "blockers" in p
        assert "proceed" in p["decisions"]


def test_a_pause_still_waiting_is_in_the_history(repo: Path) -> None:  # RDD-AC18, AC 2
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), UNV])
    assert go(repo, ex).exit_code is ExitCode.PAUSED
    got = pause_history(_store(repo), two_step(), "demo/T-1")
    assert got is not None and [e["unit"] for e in got] == ["review"]


def test_a_thread_with_no_store_gives_none(repo: Path) -> None:  # RDD-AC18, AC 2
    assert pause_history(_store(repo), two_step(), "demo/T-1") is None


def test_reading_the_history_writes_nothing(repo: Path) -> None:  # RDD-AC18, AC 2
    twice(repo)
    root = state_root_path(repo)
    before = hash_tree(root)
    pause_history(_store(repo), dataclasses.replace(two_step()), "demo/T-1")
    assert hash_tree(root) == before
