"""The runner says, without writing anything, which exit 2 refusal a call would be given (DTR-AC3, DTR-B4)."""

from __future__ import annotations

import dataclasses
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.contracts import WorktreeDecl
from tempergraph.durability import alias as aliases
from tempergraph.durability import carry
from tempergraph.durability.lock import RunLock, is_held
from tempergraph.executors.standins import standin
from tempergraph.run.log import RunLog
from tempergraph.run.runner import RunOutcome, RunSettings, probe_resume, probe_start, resume, start
from tempergraph.store.layout import lock_path, run_dir, state_root_path
from tempergraph.workspace import run_branch

from .conftest import hash_tree
from .fixtures.workflows import two_step
from .test_ask_wait import _expire, asking_wf, begin, defaults_wf, waiting_wf
from .test_carry import World
from .test_cli import cli
from .test_fallback_breakpoint import PASS, WORK
from .test_fallback_breakpoint import go as breakpoint_go
from .test_fallback_breakpoint import wf as breakpoint_wf
from .test_migration import paused, renamed
from .test_run import registry
from .test_stop_at_pause import paused_on_retries

NO_SLEEP = RunSettings(sleep=lambda s: None)
INPUTS = {"request": "Release notes"}
AGENT = {"kind": "agent", "confidence": "attested", "call_id": "c-1"}


def same(probed: RunOutcome | None, real: RunOutcome) -> None:
    assert probed is not None and real.exit_code is ExitCode.USAGE
    assert (probed.exit_code, probed.reason, probed.message) == (real.exit_code, real.reason, real.message)


@pytest.fixture
def world(tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    return World(tmp_path, repo, monkeypatch)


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


# -- the three refusals `_resume` gives from a check that writes (DTR-B4, DTR-AC3) ---------------------------------------


def _probed_like_resume(repo: Path, spec: Any, task: str, reason: str, settings: RunSettings = NO_SLEEP,
                        decision: str | None = "proceed") -> None:
    """The probe gives the refusal `resume` gives, with the state folder byte-identical after it."""
    state = state_root_path(repo)
    before = hash_tree(state)
    probed = probe_resume(spec, task, repo, reg(), decision=decision, settings=settings)
    assert hash_tree(state) == before
    assert probed is not None and probed.reason == reason
    same(probed, resume(spec, task, repo, reg(), decision=decision, settings=settings))


def test_probe_resume_refuses_a_carry_with_no_remote_and_writes_no_marker_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    paused_on_retries(repo, "T-1")
    _probed_like_resume(repo, two_step(), "T-1", "carry_no_remote", dataclasses.replace(NO_SLEEP, carry=True))
    assert not (state_root_path(repo) / "runs" / "demo" / "T-1" / "carry.local.json").exists()


def test_probe_resume_refuses_a_carry_behind_the_remote_state_DTR_AC3(world: World) -> None:  # DTR-AC3
    world.paused_on_a()
    b = world.on("b")
    assert cli(b, None, "carry", "pull", "demo", "t1")[0] == 0
    world.on("a")
    root_a = state_root_path(world.a)
    RunLog(run_dir(root_a, "demo", "t1") / "run.jsonl").write("engine_error", scope="test", error="later record")
    carry.push(root_a, world.a, "demo", "t1", lease=None, machine=world.machine("a"))
    world.on("b")
    _probed_like_resume(b, two_step(), "t1", "carry_behind")


def test_probe_resume_refuses_another_machines_lease_and_writes_no_lease_DTR_AC3(world: World) -> None:  # DTR-AC3
    world.paused_on_a()
    b = world.on("b")
    assert cli(b, None, "carry", "pull", "demo", "t1")[0] == 0
    machine_a = world.machine("a")
    carry.push(state_root_path(world.a), world.a, "demo", "t1", lease=carry.lease_of(machine_a), machine=machine_a)
    world.on("b")
    _probed_like_resume(b, two_step(), "t1", "carry_leased")
    assert world.manifest()["lease"]["machine"] == machine_a  # the probe changed nothing on the remote either


def test_probe_resume_of_a_carry_that_is_accepted_writes_no_marker_DTR_AC3(world: World) -> None:  # DTR-AC3
    world.paused_on_a()
    b = world.on("b")
    assert cli(b, None, "carry", "pull", "demo", "t1")[0] == 0
    state = state_root_path(b)
    before = hash_tree(state)
    assert probe_resume(two_step(), "t1", b, reg(), decision="proceed", settings=NO_SLEEP) is None
    assert hash_tree(state) == before
    assert world.manifest()["lease"] is None


# -- the two refusals `_start` gives after the lock: the alias claim and the workspace preparation (DTR-B4, DTR-AC3) -----


def _probed_like_start(repo: Path, task: str, reason: str, settings: RunSettings = NO_SLEEP) -> None:
    """The probe gives the refusal `start` gives, with the state folder byte-identical after it."""
    state = state_root_path(repo)
    before = hash_tree(state)
    probed = probe_start(two_step(), task, INPUTS, repo, reg(), settings)
    assert hash_tree(state) == before
    assert probed is not None and probed.reason == reason
    same(probed, start(two_step(), task, INPUTS, repo, reg(), settings))


def test_probe_start_refuses_an_alias_held_by_a_live_thread_and_claims_nothing_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    paused_on_retries(repo, "T-1")
    state = state_root_path(repo)
    aliases.claim(state, "nick", "demo/T-1", lambda t: False)  # held by a paused thread, which is live
    _probed_like_start(repo, "T-2", "alias", dataclasses.replace(NO_SLEEP, alias="nick"))
    assert not run_dir(state, "demo", "T-2").exists()


def test_probe_start_refuses_an_invalid_alias_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    paused_on_retries(repo, "T-1")
    _probed_like_start(repo, "T-2", "alias", dataclasses.replace(NO_SLEEP, alias="not valid!"))


def test_probe_start_of_a_free_alias_is_none_and_claims_nothing_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    paused_on_retries(repo, "T-1")
    state = state_root_path(repo)
    before = hash_tree(state)
    assert probe_start(two_step(), "T-2", INPUTS, repo, reg(), dataclasses.replace(NO_SLEEP, alias="free")) is None
    assert hash_tree(state) == before
    assert aliases.alias_of(state, "demo/T-2") is None


def test_probe_start_refuses_a_run_branch_that_exists_and_creates_nothing_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    paused_on_retries(repo, "T-1")
    branch = run_branch("demo", "T-2")
    subprocess.run(["git", "branch", branch], cwd=repo, check=True, capture_output=True)
    _probed_like_start(repo, "T-2", "branch_exists")
    assert not run_dir(state_root_path(repo), "demo", "T-2").exists()
    assert subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=repo, check=True, capture_output=True,
                          text=True).stdout.count("T-2") == 0


def test_probe_start_refuses_a_workspace_whose_setup_has_no_runner_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    paused_on_retries(repo, "T-1")
    spec = dataclasses.replace(two_step(), worktree=WorktreeDecl(setup=(("make", "setup"),)))
    state = state_root_path(repo)
    before = hash_tree(state)
    probed = probe_start(spec, "T-2", INPUTS, repo, reg(), NO_SLEEP)
    assert hash_tree(state) == before
    assert probed is not None and probed.reason == "bootstrap_failed"
    same(probed, start(spec, "T-2", INPUTS, repo, reg(), NO_SLEEP))


def test_probe_resume_refuses_a_worktree_to_attach_whose_setup_has_no_runner_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    paused_on_retries(repo, "T-1")
    listed = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=repo, check=True, capture_output=True,
                            text=True).stdout.splitlines()
    path = next(Path(ln.split(" ", 1)[1]) for ln in listed if ln.startswith("worktree ") and Path(ln[9:]) != repo)
    subprocess.run(["git", "worktree", "remove", "--force", "--force", str(path)], cwd=repo, check=True, capture_output=True)
    spec = dataclasses.replace(two_step(), worktree=WorktreeDecl(setup=(("make", "setup"),)))
    probed = probe_resume(spec, "T-1", repo, reg(), decision="retry", settings=NO_SLEEP)
    assert not path.exists()  # the probe attached nothing
    assert probed is not None and probed.reason == "bootstrap_failed"
    _probed_like_resume(repo, spec, "T-1", "bootstrap_failed")


# -- the paths of `_resume` that used to end the probe early: an input gate, a breakpoint, an applied deadline ------------
# Each gives, in a probe, every refusal the foreground gives after its own step (DTR-B4, DTR-AC3).

CARRY = dataclasses.replace(NO_SLEEP, carry=True)  # a repository with no remote: `carry_no_remote`
ANSWERS = {"env": "prod", "ticket": "PRJ-1"}


def _quiet(repo: Path, probed: RunOutcome | None, before: dict[str, str]) -> None:
    assert probed is None
    assert hash_tree(state_root_path(repo)) == before
    assert not is_held(lock_path(state_root_path(repo), "demo", "A-1"))


def _breakpoint(repo: Path, **changes: Any) -> Any:
    spec = dataclasses.replace(breakpoint_wf(), **changes)
    out = breakpoint_go(repo, spec, standin("claude", steps=[WORK] * 3, judges=[PASS] * 3), task="A-1",
                        pause_before=("build",))
    assert out.exit_code is ExitCode.PAUSED and out.reason == "breakpoint", out.message
    return spec


def _without_worktree(repo: Path) -> Path:
    listed = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=repo, check=True, capture_output=True,
                            text=True).stdout.splitlines()
    path = next(Path(ln[9:]) for ln in listed if ln.startswith("worktree ") and Path(ln[9:]) != repo)
    subprocess.run(["git", "worktree", "remove", "--force", "--force", str(path)], cwd=repo, check=True, capture_output=True)
    return path


def _workspace_refused(repo: Path, spec: Any, settings: RunSettings, decision: str | None) -> None:
    """The worktree of the thread is gone and its setup has no runner: the probe attaches nothing and refuses as `resume`."""
    path = _without_worktree(repo)
    spec = dataclasses.replace(spec, worktree=WorktreeDecl(setup=(("make", "setup"),)))
    probed = probe_resume(spec, "A-1", repo, reg(), decision=decision, settings=settings)
    assert not path.exists()  # the probe attached nothing
    assert probed is not None and probed.reason == "bootstrap_failed"
    _probed_like_resume(repo, spec, "A-1", "bootstrap_failed", settings, decision)


def test_probe_resume_of_an_input_gate_gives_the_carry_refusal_after_the_answers_step_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    spec = asking_wf()
    begin(repo, spec)
    _probed_like_resume(repo, spec, "A-1", "carry_no_remote", dataclasses.replace(CARRY, answers=ANSWERS), decision=None)


def test_probe_resume_of_an_input_gate_gives_the_workspace_refusal_after_the_answers_step_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    spec = dataclasses.replace(asking_wf(), workspace="worktree")
    assert begin(repo, spec).exit_code is ExitCode.PAUSED
    _workspace_refused(repo, spec, dataclasses.replace(NO_SLEEP, answers=ANSWERS), None)


def test_probe_resume_of_an_input_gate_that_is_accepted_or_still_asking_is_none_and_writes_nothing_DTR_AC3(
        repo: Path) -> None:  # DTR-AC3
    spec = asking_wf()
    begin(repo, spec)
    state = state_root_path(repo)
    before = hash_tree(state)
    complete = dataclasses.replace(NO_SLEEP, answers=ANSWERS)
    _quiet(repo, probe_resume(spec, "A-1", repo, reg(), decision=None, settings=complete), before)
    _quiet(repo, probe_resume(spec, "A-1", repo, reg(), decision="stop", settings=NO_SLEEP), before)
    still = dataclasses.replace(NO_SLEEP, answers={"env": "prod"})  # the ask stays open: exit 3, not a refusal
    _quiet(repo, probe_resume(spec, "A-1", repo, reg(), decision=None, settings=still), before)


def test_probe_resume_of_an_input_gate_refuses_what_the_answers_step_refuses_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    spec = asking_wf()
    begin(repo, spec)
    _probed_like_resume(repo, spec, "A-1", "answer_refused", dataclasses.replace(NO_SLEEP, answers={"env": "nowhere"}),
                        decision=None)
    _probed_like_resume(repo, spec, "A-1", "decision_refused", NO_SLEEP, decision="retry")


def test_probe_resume_at_a_breakpoint_gives_the_carry_refusal_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    spec = _breakpoint(repo)
    _probed_like_resume(repo, spec, "A-1", "carry_no_remote", CARRY)


def test_probe_resume_at_a_breakpoint_gives_the_workspace_refusal_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    spec = _breakpoint(repo, workspace="worktree")
    _workspace_refused(repo, spec, NO_SLEEP, "proceed")


def test_probe_resume_at_a_breakpoint_that_is_accepted_is_none_and_keeps_the_breakpoint_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    spec = _breakpoint(repo)
    before = hash_tree(state_root_path(repo))
    _quiet(repo, probe_resume(spec, "A-1", repo, reg(), decision="proceed", settings=NO_SLEEP), before)
    _quiet(repo, probe_resume(spec, "A-1", repo, reg(), decision="stop", settings=NO_SLEEP), before)


def test_probe_resume_of_an_applied_deadline_gives_the_carry_refusal_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    spec = waiting_wf(deadline_s=60, on_deadline="stop")
    begin(repo, spec)
    _expire(repo)
    _probed_like_resume(repo, spec, "A-1", "carry_no_remote", dataclasses.replace(CARRY, apply_deadline=True),
                        decision=None)


def test_probe_resume_of_an_applied_deadline_gives_the_workspace_refusal_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    spec = dataclasses.replace(waiting_wf(deadline_s=60, on_deadline="stop"), workspace="worktree")
    begin(repo, spec)
    _expire(repo)
    _workspace_refused(repo, spec, dataclasses.replace(NO_SLEEP, apply_deadline=True), None)


def test_probe_resume_of_an_applied_deadline_that_is_accepted_is_none_and_writes_nothing_DTR_AC3(repo: Path) -> None:  # DTR-AC3
    for n, spec in enumerate((waiting_wf(deadline_s=60, on_deadline="stop"), defaults_wf())):
        task = f"D-{n}"  # a thread of its own for each workflow
        begin(repo, spec, task=task)
        _expire(repo, task)
        before = hash_tree(state_root_path(repo))
        probed = probe_resume(spec, task, repo, reg(), decision=None,
                              settings=dataclasses.replace(NO_SLEEP, apply_deadline=True))
        assert probed is None and hash_tree(state_root_path(repo)) == before
        assert not is_held(lock_path(state_root_path(repo), "demo", task))
