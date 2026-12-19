"""What the gate does with a session result built from the outcome of an `agy` session (AGO-AC5, AGO-AC12, AGO-AC14).

The step runs on a stand-in that carries the declared capabilities of `antigravity` (not `claude`'s); the judge is a
`claude` stand-in. Each result is built from the outcome the function names, the way a later executor would build it.
No process starts.
"""

from __future__ import annotations

import dataclasses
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
from tempergraph.run.runner import RunSettings, start

from .fixtures.workflows import two_step
from .test_antigravity_classify import load_fixture, result_line, results_line, soft_denial_variants

RETRY_BUDGET = 2  # the gate's default


def result_of(lines: list[bytes], exit_code: int | None, error_line: str | None = None) -> SessionResult:
    """The session result a later executor would build from the outcome of these lines."""
    reading = agy.read_stream(lines)
    o = agy.classify_outcome(reading, exit_code, error_line)
    raw = RawOutcome(exit_code=exit_code, lines=len(lines))
    return build_result(raw, summarize(reading.events, 0.0), cli_version="1.6.0", argv=[], applied=(),
                        infra=o.infra_cause, error_kind=o.error_kind, ok=o.ok, usage_limit=o.usage_limit,
                        usage_limit_resets_at=o.usage_limit_resets_at)


def of_fixture(rel: str, exit_code: Any = None, error_line: Any = None) -> SessionResult:
    lines, code, err = load_fixture(rel)
    return result_of(lines, code if exit_code is None else exit_code, err if error_line is None else error_line)


def run_gate(repo: Path, res: SessionResult, spec: Any = None) -> tuple[Any, ScriptedExecutor, list[float]]:
    """Start the two-step workflow on `antigravity` with enough scripted failures for every retry."""
    step = standin("antigravity", steps=[res] * (RETRY_BUDGET + 3))
    registry = Registry()
    registry.register(step)
    registry.register(standin("claude"))
    sleeps: list[float] = []
    out = start(spec or two_step(default_executor="antigravity"), "T-1", {"request": "Release 1.2 notes"}, repo,
                registry, RunSettings(sleep=sleeps.append))
    return out, step, sleeps


def steps_started(ex: ScriptedExecutor) -> int:
    return len([c for c in ex.calls if c.kind in ("step", "retry")])


@pytest.mark.parametrize("variant", ["observed", "tool step ended DONE"])
def test_a_soft_denial_pauses_for_tool_access_and_spends_nothing_AGO_AC5(repo: Path, variant: str):
    # AGO-AC5, EAG-B6, AGO-AC16, BUD-B1, BUD-B11; AC 3
    lines, code, notice = soft_denial_variants()[variant]
    res = result_of(lines, code, notice)
    assert (res.ok, res.error_kind, res.denied, res.infra_cause) == (False, "denied", ("Bash",), None)
    out, ex, sleeps = run_gate(repo, res)
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "tool_access"
    assert steps_started(ex) == 1  # no retry was spent
    assert sleeps == []  # no backoff, so no rerun after one
    (entry,) = [t for t in out.payload["tool_access"] if t["name"] == "Bash"]
    assert isinstance(entry["fix"], str) and entry["fix"], entry  # what the pause tells a person to do about `Bash`
    assert all(c.kind != "judge" for c in ex.calls)


@pytest.mark.parametrize("variant", ["observed", "tool step ended DONE"])
def test_the_pause_of_a_soft_denial_offers_the_feedback_fix_and_no_grant_RST_AC8_AC3(repo: Path, variant: str):
    # RST-AC8, RST-B29, AGO-AC5; AC 3
    lines, code, notice = soft_denial_variants()[variant]
    out, ex, sleeps = run_gate(repo, result_of(lines, code, notice))
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["reason"] == "tool_access"
    assert "retry" in out.payload["decisions"] and "stop" in out.payload["decisions"]
    entries = out.payload["tool_access"]
    (bash,) = [t for t in entries if t["name"] == "Bash"]
    assert bash["capability"] is None and bash["class"] == "unclassified"
    assert "--feedback" in bash["fix"] and "stop" in bash["fix"]
    assert all(t["class"] != "undeclared_tool" for t in entries)
    assert not any("--grant" in t["fix"] or "--allow-command" in t["fix"] for t in entries)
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


def test_a_spent_allowance_pauses_and_is_not_rerun_AGO_AC14(repo: Path):
    # AGO-AC14, AGO-B18, BUD-B17, SSN-B11; AC 9
    res = result_of([results_line(7)], 1)
    assert (res.ok, res.usage_limit, res.infra_cause) == (False, True, None)
    out, ex, sleeps = run_gate(repo, res)
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "usage_limit"
    assert steps_started(ex) == 1 and sleeps == []
