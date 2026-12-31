"""A judge executor that cannot hold a judge out of the state root is refused for a run in place (SSN-B18, GRD-B17).

Fixture runs of the engine's stand-in executors; no model call is made."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

import pytest

from tempergraph import executor_compat
from tempergraph.constants import ExitCode
from tempergraph.contracts import Capabilities, ProbeReport
from tempergraph.executors.binding import BindingTable
from tempergraph.executors.capabilities import CLAUDE, DECLARED
from tempergraph.executors.claude import ClaudeExecutor
from tempergraph.executors.preflight import audit_executor_of, judge_reach_findings, preflight
from tempergraph.executors.standins import ScriptedExecutor, standin
from tempergraph.run.runner import resume

from .conftest import hash_tree
from .fixtures.workflows import two_step
from .test_cli import cli
from .test_run import DRAFT, MET, NO_SLEEP, REVIEW, go, judge, registry, verdict_block

CODE = "judge-executor-reaches-state-root"
UNVERIFIABLE = verdict_block("UNVERIFIABLE")


def blind(**kw: Any) -> ScriptedExecutor:
    """A `claude` stand-in whose judge launch cannot deny paths."""
    return ScriptedExecutor(caps=dataclasses.replace(CLAUDE, denies_judge_paths=False), **kw)


def _recorded(monkeypatch: pytest.MonkeyPatch, versions: list[str]) -> None:
    table = {"claude": {**executor_compat.table()["claude"], "judge_reach_recorded": versions}}
    monkeypatch.setattr(executor_compat, "table", lambda: table)


def test_ssn_ac15_each_executor_declares_whether_it_denies_judge_paths(
        monkeypatch: pytest.MonkeyPatch) -> None:  # SSN-AC15, EXI-AC15
    assert DECLARED["claude"].denies_judge_paths is True  # its launch carries the rule
    for name in ("agent-sdk", "messages-api", "antigravity"):
        assert DECLARED[name].denies_judge_paths is False, name  # no adapter
        assert standin(name).capabilities().denies_judge_paths is False, name
    assert Capabilities(name="x", binds_aliases=frozenset()).denies_judge_paths is False
    assert standin("claude").capabilities().denies_judge_paths is True
    # the real executor declares it whatever versions the table records: they decide only the warning
    assert ClaudeExecutor(bindings=BindingTable()).capabilities().denies_judge_paths is True
    _recorded(monkeypatch, [])
    assert ClaudeExecutor(bindings=BindingTable()).capabilities().denies_judge_paths is True


def test_grd_ac18_the_shipped_table_records_the_probed_version() -> None:  # GRD-AC18
    assert "2.1.358" in executor_compat.judge_reach_recorded("claude")
    assert executor_compat.reach_finding("claude", "2.1.358") is None


def test_ssn_ac15_the_executors_verb_prints_the_field(repo: Path) -> None:  # SSN-AC15
    code, doc, err = cli(repo, standin("claude"), "executors")
    assert code == 0, err
    assert doc["executors"][0]["capabilities"]["denies_judge_paths"] is True
    code, doc, err = cli(repo, blind(), "executors")
    assert code == 0, err
    assert doc["executors"][0]["capabilities"]["denies_judge_paths"] is False
    code, doc, err = cli(repo, ClaudeExecutor(bindings=BindingTable()), "executors")
    assert code == 0, err
    assert doc["executors"][0]["capabilities"]["denies_judge_paths"] is True


def test_grd_ac17_a_run_in_place_with_a_judge_that_cannot_deny_is_refused_before_any_call(repo: Path) -> None:  # GRD-AC17, task AC 5
    ex = blind(steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    out = go(repo, ex, two_step(workspace="in_place"))
    assert out.exit_code is ExitCode.USAGE and out.reason == CODE, out.message
    assert "claude" in out.message and "draft" in out.message  # the executor and the unit are named
    assert ex.calls == []


def test_grd_ac17_the_declared_claude_set_is_accepted_in_place(repo: Path) -> None:  # GRD-AC17
    ex = ScriptedExecutor(caps=CLAUDE, steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    out = go(repo, ex, two_step(workspace="in_place"))
    assert out.exit_code is ExitCode.FINISHED and out.reason != CODE, out.message


def test_grd_ac17_the_real_claude_executor_on_a_version_not_recorded_is_warned_not_refused(
        repo: Path) -> None:  # GRD-AC17, GRD-AC18: the recorded versions decide a warning only
    ex = _SignedIn(bindings=BindingTable())  # version 1.0.0, which no table lists
    rep = preflight(two_step(), registry(ex))
    judge_reach_findings(rep, registry(ex), in_place=True)
    assert [r for r in rep.refusals if r.code == CODE] == []
    assert len(_untested(rep)) == 1 and "1.0.0" in _untested(rep)[0].message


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


def _reach_report(version: str, *, ok: bool = True, in_place: bool = True) -> tuple[Any, ScriptedExecutor]:
    ex = standin("claude", probe_report=ProbeReport(ok=ok, version=version, reason="ok" if ok else "not_found"))
    rep = preflight(two_step(), registry(ex))
    judge_reach_findings(rep, registry(ex), in_place=in_place)
    return rep, ex


def _untested(rep: Any) -> list[Any]:
    return [w for w in rep.warnings if w.code == "executor-version-untested" and "judge reach" in w.message]


def test_grd_ac18_a_version_the_reach_was_not_recorded_on_is_flagged_in_place(
        monkeypatch: pytest.MonkeyPatch) -> None:  # GRD-AC18, task AC 4
    rep, ex = _reach_report("9.9.9")
    found = _untested(rep)
    assert len(found) == 1 and "9.9.9" in found[0].message
    assert ex.calls == []
    # a version the table lists as recorded gives no such warning
    table = {"claude": {**executor_compat.table()["claude"], "judge_reach_recorded": ["9.9.9"]}}
    monkeypatch.setattr(executor_compat, "table", lambda: table)
    assert _untested(_reach_report("9.9.9")[0]) == []


def _outcome_untested(out: Any) -> list[str]:
    return [w for w in out.warnings if w.startswith("executor-version-untested") and "judge reach" in w]


def test_grd_ac18_the_warning_reaches_the_outcome_of_a_start_in_place(repo: Path) -> None:  # GRD-AC18, task AC 4
    probe = ProbeReport(ok=True, version="9.9.9", reason="ok")
    ex = standin("claude", probe_report=probe, steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    out = go(repo, ex, two_step(workspace="in_place"))
    assert out.exit_code is ExitCode.FINISHED, out.message  # a warning never refuses
    found = _outcome_untested(out)
    assert len(found) == 1 and "9.9.9" in found[0], out.warnings
    # the same version in a worktree gives the outcome no such warning
    other = standin("claude", probe_report=probe, steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    done = go(repo, other, two_step(workspace="worktree"), task="T-2")
    assert done.exit_code is ExitCode.FINISHED, done.message
    assert _outcome_untested(done) == []


def test_grd_ac18_no_flag_in_a_worktree_or_for_a_failed_probe() -> None:  # GRD-AC18
    assert _untested(_reach_report("9.9.9", in_place=False)[0]) == []
    assert _untested(_reach_report("9.9.9", ok=False)[0]) == []


class _SignedIn(ClaudeExecutor):
    def probe(self) -> ProbeReport:  # no binary on a test machine; the capabilities stay the real ones
        return ProbeReport(ok=True, version="1.0.0", reason="ok")


def _refusals(doc: Any) -> list[dict[str, Any]]:
    return [r for r in doc["refusals"] if r["code"] == CODE]


def test_grd_ac17_run_check_in_place_refuses_as_a_start_does(repo: Path) -> None:  # GRD-AC17, task AC 5
    before = hash_tree(repo)
    ex = blind()
    code, doc, err = cli(repo, ex, "run", "demo", "x", "--check", "--in-place")
    assert code == ExitCode.USAGE and doc["status"] == "error", err
    found = _refusals(doc)
    assert found and all(f["unit"] and "claude" in f["message"] for f in found)
    assert ex.calls == []
    assert hash_tree(repo) == before  # CLI-B1: the check creates nothing
    code, doc, err = cli(repo, _SignedIn(bindings=BindingTable()), "run", "demo", "x", "--check", "--in-place")
    assert _refusals(doc) == [], err  # the real `claude` denies judge paths: no refusal, a warning at most
    code, _, err = cli(repo, blind(), "run", "demo", "x", "--in-place")  # `run` without --check refuses alike
    assert code == ExitCode.USAGE and "judge executor" in err

    code, doc, err = cli(repo, standin("claude"), "run", "demo", "x", "--check", "--in-place")
    assert code == 0 and doc["status"] == "ok" and _refusals(doc) == [], err
    code, doc, err = cli(repo, blind(), "run", "demo", "x", "--check", "--worktree")
    assert code == 0 and _refusals(doc) == [], err  # a worktree run is not refused


def test_grd_ac18_run_check_in_place_carries_the_untested_version_warning(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # GRD-AC18
    probe = ProbeReport(ok=True, version="9.9.9", reason="ok")
    code, doc, err = cli(repo, standin("claude", probe_report=probe), "run", "demo", "x", "--check", "--in-place")
    assert code == 0 and _refusals(doc) == [], err
    assert [w for w in doc["warnings"] if w["code"] == "executor-version-untested" and "9.9.9" in w["message"]]
    _recorded(monkeypatch, ["9.9.9"])
    code, doc, err = cli(repo, standin("claude", probe_report=probe), "run", "demo", "x", "--check", "--in-place")
    assert code == 0, err
    assert not [w for w in doc["warnings"] if "judge reach" in w["message"]]


@pytest.mark.parametrize("mode", ["worktree"])
def test_grd_ac17_a_resume_of_a_worktree_run_is_not_refused(repo: Path, mode: str) -> None:  # GRD-AC17
    spec = two_step(workspace=mode)
    first = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge(UNVERIFIABLE)])
    assert go(repo, first, spec).exit_code is ExitCode.PAUSED
    ex = blind(steps=[REVIEW], judges=[judge(MET)])
    out = resume(spec, "T-1", repo, registry(ex), decision="retry", settings=NO_SLEEP)
    assert out.reason != CODE, out.message


def test_grd_ac17_an_audit_judge_that_cannot_deny_is_refused_in_place_when_the_run_audits() -> None:  # GRD-AC17, task AC 5
    reg = registry(standin("claude"))
    reg.register(standin("antigravity"))  # declares denies_judge_paths false
    audits = {"audit_rate": 0.5, "audit_executor": "antigravity"}
    rep = preflight(two_step(), reg)
    judge_reach_findings(rep, reg, in_place=True, audit=audit_executor_of(audits))
    found = [r for r in rep.refusals if r.code == CODE]
    assert len(found) == 1 and found[0].unit == "audit" and "antigravity" in found[0].message
    for values, in_place in (({"audit_rate": 0.0, "audit_executor": "antigravity"}, True), ({}, True), (audits, False),
                             ({"audit_rate": 0.5, "audit_executor": "claude"}, True)):
        other = preflight(two_step(), reg)
        judge_reach_findings(other, reg, in_place=in_place, audit=audit_executor_of(values))
        assert [r for r in other.refusals if r.code == CODE] == [], values
