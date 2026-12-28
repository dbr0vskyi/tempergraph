"""A judge executor that cannot hold a judge out of the state root is refused for a run in place (SSN-B18, GRD-B17).

Fixture runs of the engine's stand-in executors; no model call is made."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.contracts import Capabilities
from tempergraph.executors.capabilities import CLAUDE, DECLARED
from tempergraph.executors.standins import ScriptedExecutor, standin
from tempergraph.run.runner import resume

from .fixtures.workflows import two_step
from .test_cli import cli
from .test_run import DRAFT, MET, NO_SLEEP, REVIEW, go, judge, registry, verdict_block

CODE = "judge-executor-reaches-state-root"
UNVERIFIABLE = verdict_block("UNVERIFIABLE")


def blind(**kw: Any) -> ScriptedExecutor:
    """A `claude` stand-in whose judge launch cannot deny paths."""
    return ScriptedExecutor(caps=dataclasses.replace(CLAUDE, denies_judge_paths=False), **kw)


def test_ssn_ac15_each_executor_declares_whether_it_denies_judge_paths() -> None:  # SSN-AC15
    assert DECLARED["claude"].denies_judge_paths is True
    for name in ("agent-sdk", "messages-api", "antigravity"):
        assert DECLARED[name].denies_judge_paths is False, name
    assert Capabilities(name="x", binds_aliases=frozenset()).denies_judge_paths is False


def test_ssn_ac15_the_executors_verb_prints_the_field(repo: Path) -> None:  # SSN-AC15
    code, doc, err = cli(repo, standin("claude"), "executors")
    assert code == 0, err
    assert doc["executors"][0]["capabilities"]["denies_judge_paths"] is True
    code, doc, err = cli(repo, blind(), "executors")
    assert code == 0, err
    assert doc["executors"][0]["capabilities"]["denies_judge_paths"] is False


def test_grd_ac17_a_run_in_place_with_a_judge_that_cannot_deny_is_refused_before_any_call(repo: Path) -> None:  # GRD-AC17
    ex = blind(steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    out = go(repo, ex, two_step(workspace="in_place"))
    assert out.exit_code is ExitCode.USAGE and out.reason == CODE, out.message
    assert "claude" in out.message
    assert ex.calls == []


def test_grd_ac17_a_judge_that_denies_is_accepted_in_place(repo: Path) -> None:  # GRD-AC17
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    assert go(repo, ex, two_step(workspace="in_place")).exit_code is ExitCode.FINISHED


def test_grd_ac17_a_run_in_a_worktree_is_not_refused(repo: Path) -> None:  # GRD-AC17
    ex = blind(steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    out = go(repo, ex, two_step(workspace="worktree"))
    assert out.reason != CODE and out.exit_code is ExitCode.FINISHED, out.message


def test_grd_ac17_a_resume_of_a_run_in_place_is_refused_the_same_way(repo: Path) -> None:  # GRD-AC17
    place = two_step(workspace="in_place")
    first = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge(UNVERIFIABLE)])
    assert go(repo, first, place).exit_code is ExitCode.PAUSED
    ex = blind(steps=[REVIEW], judges=[judge(MET)])
    out = resume(place, "T-1", repo, registry(ex), decision="retry", settings=NO_SLEEP)
    assert out.exit_code is ExitCode.USAGE and out.reason == CODE, out.message
    assert ex.calls == []


@pytest.mark.parametrize("mode", ["worktree"])
def test_grd_ac17_a_resume_of_a_worktree_run_is_not_refused(repo: Path, mode: str) -> None:  # GRD-AC17
    spec = two_step(workspace=mode)
    first = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge(UNVERIFIABLE)])
    assert go(repo, first, spec).exit_code is ExitCode.PAUSED
    ex = blind(steps=[REVIEW], judges=[judge(MET)])
    out = resume(spec, "T-1", repo, registry(ex), decision="retry", settings=NO_SLEEP)
    assert out.reason != CODE, out.message
