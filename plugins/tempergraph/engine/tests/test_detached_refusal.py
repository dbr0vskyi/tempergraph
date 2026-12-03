"""The runner says, without writing anything, which exit 2 refusal a call would be given (DTR-AC3, DTR-B4)."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.durability.lock import RunLock, is_held
from tempergraph.executors.standins import standin
from tempergraph.run.runner import RunOutcome, RunSettings, probe_resume, probe_start, resume, start
from tempergraph.store.layout import lock_path, state_root_path

from .conftest import hash_tree
from .fixtures.workflows import two_step
from .test_migration import paused, renamed
from .test_run import registry
from .test_stop_at_pause import paused_on_retries

NO_SLEEP = RunSettings(sleep=lambda s: None)
INPUTS = {"request": "Release notes"}
AGENT = {"kind": "agent", "confidence": "attested", "call_id": "c-1"}


def same(probed: RunOutcome | None, real: RunOutcome) -> None:
    assert probed is not None and real.exit_code is ExitCode.USAGE
    assert (probed.exit_code, probed.reason, probed.message) == (real.exit_code, real.reason, real.message)


def reg() -> Any:
    return registry(standin("claude", steps=[], judges=[]))


def test_probe_start_gives_the_refusal_start_gives_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    paused_on_retries(repo, "T-1")
    state = state_root_path(repo)
    before = hash_tree(state)
    probed = probe_start(two_step(), "T-1", INPUTS, repo, reg(), NO_SLEEP)
    assert hash_tree(state) == before
    same(probed, start(two_step(), "T-1", INPUTS, repo, reg(), NO_SLEEP))
    assert probed is not None and probed.reason == "thread_exists"


def test_probe_start_refuses_a_breakpoint_naming_no_unit_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    settings = dataclasses.replace(NO_SLEEP, pause_before=("nope",))
    probed = probe_start(two_step(), "T-9", INPUTS, repo, reg(), settings)
    same(probed, start(two_step(), "T-9", INPUTS, repo, reg(), settings))
    assert probed is not None and probed.reason == "breakpoint_unknown"


def test_probe_start_refuses_a_held_run_lock_and_writes_nothing_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    state = state_root_path(repo)
    holder = RunLock(lock_path(state, "demo", "T-2")).acquire()
    try:
        before = hash_tree(state)
        probed = probe_start(two_step(), "T-2", INPUTS, repo, reg(), NO_SLEEP)
        assert hash_tree(state) == before
        same(probed, start(two_step(), "T-2", INPUTS, repo, reg(), NO_SLEEP))
        assert probed is not None
    finally:
        holder.release()


def test_probe_start_of_an_accepted_call_is_none_and_writes_nothing_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    state = state_root_path(repo)
    before = hash_tree(state) if state.exists() else {}
    assert probe_start(two_step(), "T-3", INPUTS, repo, reg(), NO_SLEEP) is None
    assert (hash_tree(state) if state.exists() else {}) == before
    assert not is_held(lock_path(state, "demo", "T-3"))


def test_probe_resume_gives_the_refusals_resume_gives_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    paused_on_retries(repo, "T-1")
    state = state_root_path(repo)
    cases: list[tuple[str, dict[str, Any]]] = [
        ("T-none", {"decision": "proceed"}),  # no such thread
        ("T-1", {"decision": "frobnicate"}),  # an invalid decision
    ]
    for task, kw in cases:
        before = hash_tree(state)
        probed = probe_resume(two_step(), task, repo, reg(), settings=NO_SLEEP, **kw)
        assert hash_tree(state) == before
        same(probed, resume(two_step(), task, repo, reg(), settings=NO_SLEEP, **kw))


def test_probe_resume_refuses_a_running_thread_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    paused_on_retries(repo, "T-1")
    state = state_root_path(repo)
    holder = RunLock(lock_path(state, "demo", "T-1")).acquire()
    try:
        before = hash_tree(state)
        probed = probe_resume(two_step(), "T-1", repo, reg(), decision="retry", settings=NO_SLEEP)
        assert hash_tree(state) == before
        same(probed, resume(two_step(), "T-1", repo, reg(), decision="retry", settings=NO_SLEEP))
    finally:
        holder.release()


def test_probe_resume_of_an_agent_decision_without_reason_DTR_AC3(repo: Path) -> None:  # DTR-AC3, CLI-B30
    paused_on_retries(repo, "T-1")
    state = state_root_path(repo)
    settings = dataclasses.replace(NO_SLEEP, caller=dict(AGENT))
    before = hash_tree(state)
    probed = probe_resume(two_step(), "T-1", repo, reg(), decision="retry", settings=settings)
    assert hash_tree(state) == before
    assert probed is not None and probed.reason == "reason_missing" and probed.exit_code is ExitCode.USAGE
    same(probed, resume(two_step(), "T-1", repo, reg(), decision="retry", settings=settings))


def test_probe_resume_of_an_accepted_call_is_none_and_writes_nothing_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    paused_on_retries(repo, "T-1")
    state = state_root_path(repo)
    before = hash_tree(state)
    assert probe_resume(two_step(), "T-1", repo, reg(), decision="retry", settings=NO_SLEEP) is None
    assert hash_tree(state) == before
    assert not is_held(lock_path(state, "demo", "T-1"))


def test_probe_resume_of_a_changed_workflow_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    state = paused(repo)  # at `review`; the changed workflow no longer has that unit
    before = hash_tree(state)
    probed = probe_resume(renamed(), "T-1", repo, reg(), decision="proceed", settings=NO_SLEEP)
    assert hash_tree(state) == before
    assert probed is not None and probed.reason == "workflow_changed"
    same(probed, resume(renamed(), "T-1", repo, reg(), decision="proceed", settings=NO_SLEEP))
