"""What the gate does with a session result built from the outcome of an `agy` session (AGO-AC5, AGO-AC12, AGO-AC14).

The step runs on a stand-in that carries the declared capabilities of `antigravity` (not `claude`'s); the judge is a
`claude` stand-in. Each result is built from the outcome the function names, the way a later executor would build it.
No process starts.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.contracts import SessionResult
from tempergraph.executors import antigravity as agy
from tempergraph.executors.launcher import RawOutcome
from tempergraph.executors.registry import Registry
from tempergraph.executors.session import build_result, summarize
from tempergraph.executors.standins import ScriptedExecutor, standin
from tempergraph.improve import causes
from tempergraph.run.runner import RunSettings, start

from .fixtures.workflows import two_step
from .test_antigravity_classify import (
    QUOTA,
    load_fixture,
    load_structured,
    result_line,
    results_line,
    soft_denial_variants,
)
from .test_run import judge

RETRY_BUDGET = 2  # the gate's default


def result_of(lines: list[bytes], exit_code: int | None, error_line: str | None = None,
              capabilities: Any = None, structured: str | None = None,
              ended_at: float | None = None) -> SessionResult:
    """The session result a later executor would build from the outcome of these lines.

    `denied` is the outcome's names, as `session.py` takes them from the denied events (a `rule_denied` session has none).
    """
    reading = agy.read_stream(lines)
    extra: dict[str, Any] = {"structured_error_line": structured, "ended_at": ended_at}
    if capabilities is None:
        o = agy.classify_outcome(reading, exit_code, error_line, **extra)
    else:
        o = agy.classify_outcome(reading, exit_code, error_line, None, capabilities, **extra)
    raw = RawOutcome(exit_code=exit_code, lines=len(lines))
    summary = dataclasses.replace(summarize(reading.events, 0.0), denied=o.denied)
    return build_result(raw, summary, cli_version="1.6.0", argv=[], applied=(),
                        infra=o.infra_cause, error_kind=o.error_kind, ok=o.ok, usage_limit=o.usage_limit,
                        usage_limit_resets_at=o.usage_limit_resets_at)


def of_fixture(rel: str, exit_code: Any = None, error_line: Any = None) -> SessionResult:
    lines, code, err = load_fixture(rel)
    return result_of(lines, code if exit_code is None else exit_code, err if error_line is None else error_line)


def run_gate(repo: Path, res: SessionResult, spec: Any = None, judges: int = 0) -> tuple[Any, ScriptedExecutor, list[float]]:
    """Start the two-step workflow on `antigravity` with enough scripted failures for every retry."""
    step = standin("antigravity", steps=[res] * (RETRY_BUDGET + 3))
    registry = Registry()
    registry.register(step)
    registry.register(standin("claude", judges=[judge()] * judges))
    sleeps: list[float] = []
    out = start(spec or two_step(default_executor="antigravity"), "T-1", {"request": "Release 1.2 notes"}, repo,
                registry, RunSettings(sleep=sleeps.append))
    return out, step, sleeps


def steps_started(ex: ScriptedExecutor) -> int:
    return len([c for c in ex.calls if c.kind in ("step", "retry")])


@pytest.mark.parametrize("variant", ["observed", "tool step ended DONE"])
def test_a_soft_denial_pauses_for_tool_access_and_spends_nothing_AGO_AC5(repo: Path, variant: str):
    # AGO-AC5, EAG-B6, AGO-AC16, BUD-B1, BUD-B11; AC 3; AC 9
    lines, code, notice = soft_denial_variants()[variant]
    res = result_of(lines, code, notice)
    assert (res.ok, res.error_kind, res.denied, res.infra_cause) == (False, "denied", ("run_command",), None)
    out, ex, sleeps = run_gate(repo, res)
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "tool_access"
    assert steps_started(ex) == 1  # no retry was spent
    assert sleeps == []  # no backoff, so no rerun after one
    (entry,) = [t for t in out.payload["tool_access"]
                if t["name"] == "run_command" and t["class"] != "missing_at_start"]  # EAG-AC18
    assert isinstance(entry["fix"], str) and entry["fix"], entry  # what the pause tells a person to do about it
    assert all(c.kind != "judge" for c in ex.calls)


@pytest.mark.parametrize("variant", ["observed", "tool step ended DONE"])
def test_the_pause_of_a_soft_denial_offers_the_feedback_fix_and_no_grant_RST_AC8_AC3(repo: Path, variant: str):
    # RST-AC8, RST-B29, AGO-AC5, EAG-AC18; AC 3; AC 9
    lines, code, notice = soft_denial_variants()[variant]
    out, ex, sleeps = run_gate(repo, result_of(lines, code, notice))
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["reason"] == "tool_access"
    assert "retry" in out.payload["decisions"] and "stop" in out.payload["decisions"]
    entries = out.payload["tool_access"]
    (bash,) = [t for t in entries if t["name"] == "run_command"
               and t["class"] != "missing_at_start"]  # EAG-AC18: a mapped name has a capability
    assert bash["capability"] == "shell" and bash["class"] == "unclassified"  # no call record: unclassified
    assert "--feedback" in bash["fix"] and "stop" in bash["fix"]
    assert all(t["class"] != "undeclared_tool" for t in entries)
    assert not any("--grant" in t["fix"] or "--allow-command" in t["fix"] for t in entries)
    assert steps_started(ex) == 1 and sleeps == []


def test_an_unmapped_denied_display_name_keeps_no_capability_EAG_AC18(repo: Path):
    # EAG-AC18, EAG-B32: no display name is invented; AC 9
    lines, code, notice = soft_denial_variants()["observed"]
    changed = [ln.replace(b'"display_name":"Bash"', b'"display_name":"Other"') for ln in lines]
    assert changed != lines
    res = result_of(changed, code, notice)
    assert res.denied == ("Other",)
    out, ex, _ = run_gate(repo, res)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "tool_access"
    (entry,) = [t for t in out.payload["tool_access"] if t["name"] == "Other"]
    assert entry["capability"] is None and entry["class"] == "unclassified"
    assert "--feedback" in entry["fix"]


NO_WRITE = frozenset({"read", "shell"})


def rule_denied_lines(text: str | None = None) -> list[bytes]:
    lines, _, _ = load_fixture("observed/s06-deny-rule.jsonl")
    if text is not None:
        lines = [ln.replace(b'"response":"<text>"', b'"response":' + json.dumps(text).encode()) for ln in lines]
    return lines


def test_an_ok_rule_denied_session_is_not_paused_AGO_AC18(repo: Path):
    # AGO-AC18, BUD-AC16, RST-B29; AC 10: the session is ok and nothing in its output blocks
    res = result_of(rule_denied_lines(), 0, None, NO_WRITE)
    assert (res.ok, res.error_kind, res.denied) == (True, None, ("write_to_file",))
    out, ex, sleeps = run_gate(repo, res, judges=6)
    assert not (out.exit_code is ExitCode.PAUSED and out.payload.get("reason") == "tool_access"), out.message
    assert steps_started(ex) >= 1 and sleeps == []


def test_a_blocked_rule_denied_session_pauses_for_tool_access_and_spends_nothing_AGO_AC18(repo: Path):
    # AGO-AC18, BUD-AC16, RST-B29, BUD-B1, BUD-B11: the output holds a BLOCKED line; AC 10
    res = result_of(rule_denied_lines("BLOCKED: could not write the file"), 0, None, NO_WRITE)
    assert res.ok is True and res.denied == ("write_to_file",)
    spec = two_step(default_executor="antigravity")
    units = dict(spec.units)
    units["draft"] = dataclasses.replace(
        units["draft"], step=dataclasses.replace(units["draft"].step, tools=("read", "shell")))  # no `write`
    spec = dataclasses.replace(spec, units=units)
    out, ex, sleeps = run_gate(repo, res, spec)
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "tool_access"
    entries = [t for t in out.payload["tool_access"] if t["name"] == "write_to_file"]
    assert len(entries) == 1 and entries[0]["capability"] == "write"
    assert entries[0]["class"] == "undeclared_tool" and "--grant" in entries[0]["fix"]  # the grant is offered
    assert steps_started(ex) == 1 and sleeps == []  # no retry and no infra try


def test_a_rule_denied_session_that_is_not_ok_pauses_for_tool_access_AGO_AC18(repo: Path):
    # AGO-AC18, BUD-AC16, RST-B29; AC 10: the same names on a result that is not ok
    ok = result_of(rule_denied_lines(), 0, None, NO_WRITE)
    res = dataclasses.replace(ok, ok=False, error_kind="unknown")
    out, ex, sleeps = run_gate(repo, res)
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "tool_access"
    assert steps_started(ex) == 1 and sleeps == []


@pytest.mark.parametrize("why,res", [
    ("invalid_invocation", lambda: of_fixture("observed/s12-invalid-flag.jsonl")),
    ("not_stream_output", lambda: of_fixture("observed/s13-bad-output-format.txt")),
    ("unrecognised", lambda: result_of([result_line()], 1)),  # SUCCESS with exit 1
])
def test_a_failure_of_no_known_kind_is_retried_within_the_budget_and_then_asks_a_person_AGO_AC12(
        repo: Path, why: str, res: Any):
    # AGO-AC12, AGO-B11, AGO-B12, AGO-B14, BUD-B8; AC 10
    result = res()
    assert (result.ok, result.error_kind, result.infra_cause) == (False, "unknown", None)
    out, ex, _ = run_gate(repo, result)
    assert out.exit_code is ExitCode.PAUSED, (why, out.message)  # a person is asked, the run is not left going
    assert out.payload["kind"] == "budget", (why, out.payload.get("reason"), steps_started(ex))
    assert 1 <= steps_started(ex) <= RETRY_BUDGET + 1  # never more often than the budget allows
    assert all(c.kind != "judge" for c in ex.calls)  # never accepted


def test_a_failure_of_no_known_kind_stops_at_the_first_failure_when_the_gate_says_stop_AGO_AC12(repo: Path):
    # AGO-AC12, BUD-B8; AC 10
    spec = two_step(default_executor="antigravity")
    units = dict(spec.units)
    units["draft"] = dataclasses.replace(units["draft"], gate=dataclasses.replace(units["draft"].gate, on_fail="stop"))
    spec = dataclasses.replace(spec, units=units)
    out, ex, _ = run_gate(repo, of_fixture("observed/s13-bad-output-format.txt"), spec)
    assert out.exit_code is not ExitCode.FINISHED and out.exit_code is not ExitCode.PAUSED
    assert out.reason == "failed"
    assert steps_started(ex) == 1


def test_an_expired_sign_in_pauses_at_once_and_spends_no_counter_AGO_AC14(repo: Path):
    # AGO-AC14, AGO-B17, BUD-B11; AC 9
    res = result_of([results_line(6)], 1)
    assert (res.ok, res.error_kind, res.infra_cause) == (False, "auth", None)
    out, ex, sleeps = run_gate(repo, res)
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "auth"
    assert steps_started(ex) == 1 and sleeps == []
    assert ex.name == "antigravity"  # the paused step ran on `antigravity`
    assert causes.cause_of(out.payload["reason"]).side == "host"  # the pause's own reason is the host's cause


def quota_result(exit_code: int, ended_at: float | None) -> SessionResult:
    """The session result of the observed quota session (scenario 15) with an exit code the test chooses."""
    lines, _, first = load_fixture(QUOTA)
    return result_of(lines, exit_code, first, structured=load_structured(QUOTA), ended_at=ended_at)


@pytest.mark.parametrize("exit_code", [3, 1])
def test_a_spent_allowance_pauses_and_is_not_rerun_AGO_AC14(repo: Path, exit_code: int):
    # AGO-AC14, AGO-B18, BUD-B17, SSN-B11; AC 9
    res = quota_result(exit_code, None)
    assert (res.ok, res.usage_limit, res.infra_cause) == (False, True, None)
    out, ex, sleeps = run_gate(repo, res)
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "usage_limit"
    assert steps_started(ex) == 1 and sleeps == []
    assert ex.name == "antigravity"
    assert causes.cause_of(out.payload["reason"]).side == "host"  # the pause's own reason is the host's cause


@pytest.mark.parametrize("ended_at,resets_at", [(1_800_000_000.0, 1_800_004_786.0), (None, None)])
def test_a_quota_session_pauses_with_its_reset_and_no_decision_AGU_AC5(
        repo: Path, ended_at: float | None, resets_at: float | None):
    # AGU-AC5, AGO-AC14; AC 3 and AC 6 of the task: no retry, no infra try, no judge, the reset in the payload
    res = quota_result(3, ended_at)
    assert (res.ok, res.usage_limit, res.usage_limit_resets_at) == (False, True, resets_at)
    out, ex, sleeps = run_gate(repo, res)
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "usage_limit"
    assert steps_started(ex) == 1 and sleeps == []
    assert all(c.kind != "judge" for c in ex.calls)
    assert out.payload["usage_limit_resets_at"] == resets_at
    assert "--decision" not in out.payload["resume"]
