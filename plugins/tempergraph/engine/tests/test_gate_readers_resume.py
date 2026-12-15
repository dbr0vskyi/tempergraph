"""A gate's readers: their cost, their record and a resume that starts only the readers that have not ended
(RDR-B14 to RDR-B18, OBS-B22)."""

from __future__ import annotations

import dataclasses
import json
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.contracts import SessionResult, ToolCall, Usage
from tempergraph.executors.standins import answer
from tempergraph.run.runner import resume
from tempergraph.store.layout import run_dir, state_root_path

from .test_gate_readers import CHECK_STEP, MET, TIMED_OUT, final_prompt, gated, saw
from .test_map import THREE, planner, run
from .test_run import NO_SLEEP, judge, registry

PLAN_AND_CHECK_COST = 0.03  # the plan step, the plan's judge and the check's step, 0.01 each


def capped(cap: float | None) -> Any:
    return dataclasses.replace(gated(), run_cost_cap_usd=cap)


def log(repo: Path, task: str = "T-1") -> list[dict[str, Any]]:
    path = run_dir(state_root_path(repo), "demo", task) / "run.jsonl"
    return [json.loads(row) for row in path.read_text().splitlines()]


def reader_calls(ex: Any, since: int = 0) -> list[Any]:
    return [c for c in ex.calls[since:] if c.request.kind == "reader"]


def judge_calls(ex: Any, since: int = 0) -> list[Any]:
    return [c for c in ex.calls[since:] if c.request.kind == "judge"]


def test_a_spent_cost_cap_starts_no_reader(repo: Path) -> None:  # RDR-AC8, AC 3
    out, ex = run(repo, capped(0.025), [planner(THREE), CHECK_STEP], [judge(), saw(1), saw(2), saw(3), judge(MET)],
                  task="T-1")
    assert out.exit_code is ExitCode.BUDGET_OR_INFRA and out.reason == "cost_cap", out.message
    assert not reader_calls(ex)
    assert len(judge_calls(ex)) == 1  # the plan's judge only: the gate's judge never started


def test_a_usage_limit_in_a_reader_pauses_the_gate_and_names_no_item(repo: Path) -> None:  # RDR-AC8, AC 3
    refused = SessionResult(ok=False, usage_limit=True, usage_limit_resets_at=time.time() + 3600, usage=Usage())
    out, ex = run(repo, gated(), [planner(THREE), CHECK_STEP], [judge(), saw(1), refused, saw(3), judge(MET)],
                  task="T-1")
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["reason"] == "usage_limit"
    assert len(reader_calls(ex)) == 2  # no third reader
    assert len(judge_calls(ex)) == 1  # and no judge session for the gate
    ex.judges = [saw(2), saw(3), judge(MET)]
    done = resume(gated(), "T-1", repo, registry(ex), settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message
    assert "Not read" not in final_prompt(ex)


def test_each_reader_is_a_session_counted_in_every_total(repo: Path) -> None:  # OBS-AC9, AC 3
    out, ex = run(repo, gated(), [planner(THREE), CHECK_STEP], [judge(), saw(1), saw(2), saw(3), judge(MET)],
                  task="T-1")
    assert out.exit_code is ExitCode.FINISHED, out.message
    runs = [r for r in log(repo) if r["kind"] == "agent_run" and r["session_kind"] == "reader"]
    assert len(runs) == 3
    for r in runs:
        assert r["ok"] is True and r["usage"]["reported_cost_usd"] == pytest.approx(0.01)
        assert (r["usage"]["input_tokens"], r["usage"]["output_tokens"]) == (100, 50)
        assert r["unit"] == "check"
    exit_cost = [r for r in log(repo) if r["kind"] == "run_exit"][-1]["cost"]
    assert exit_cost["counters"]["sessions"] == 7  # plan, its judge, the step, three readers, the gate's judge
    assert exit_cost["reported"] == pytest.approx(0.07)


def test_the_cost_of_the_readers_counts_against_the_cap(repo: Path) -> None:  # OBS-AC9, AC 3
    # 0.03 before the readers; the cap of 0.045 is reached by the second reader's cost, so none starts after it
    out, ex = run(repo, capped(0.045), [planner(THREE), CHECK_STEP], [judge(), saw(1), saw(2), saw(3), judge(MET)],
                  task="T-1")
    assert out.exit_code is ExitCode.BUDGET_OR_INFRA and out.reason == "cost_cap", out.message
    assert len(reader_calls(ex)) == 2
    spent = [r for r in log(repo) if r["kind"] == "run_exit"][-1]["cost"]
    assert spent["reported"] == pytest.approx(PLAN_AND_CHECK_COST + 0.02)


def test_the_run_log_names_each_reader_item_and_standing(repo: Path) -> None:  # RDR-AC10, AC 3
    outside = answer("LEAK", tools=("Read", "Write"), session_id="r-3")
    out, ex = run(repo, gated(), [planner(THREE), CHECK_STEP], [judge(), saw(1), TIMED_OUT, outside, judge(MET)],
                  task="T-1")
    assert out.exit_code is ExitCode.FINISHED, out.message
    rows = [r for r in log(repo) if r["kind"] == "reader"]
    assert [(r["unit"], r["attempt"], r["reader"], r["standing"]) for r in rows] == [
        ("check", 1, "p1", "read"), ("check", 1, "p2", "timed_out"), ("check", 1, "p3", "outside_call")]
    assert "LEAK" not in json.dumps(rows)


def test_a_resume_starts_only_the_readers_that_have_not_ended(repo: Path) -> None:  # RDR-AC9, AC 3
    out, ex = run(repo, capped(0.045), [planner(THREE), CHECK_STEP], [judge(), saw(1), saw(2), saw(3), judge(MET)],
                  task="T-1")
    assert out.exit_code is ExitCode.BUDGET_OR_INFRA, out.message
    first = [c.request.session_key for c in reader_calls(ex)]
    assert len(first) == 2
    seen = len(ex.calls)
    ex.judges = [saw(3), judge(MET, sid="j-check")]
    done = resume(capped(None), "T-1", repo, registry(ex), settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message
    again = reader_calls(ex, seen)
    assert len(again) == 1 and "p3" in again[0].request.prompt  # one reader, under the same attempt
    assert again[0].request.session_key not in first
    assert again[0].request.session_key.rsplit("p", 1)[0] == first[0].rsplit("p", 1)[0]
    prompt = str(judge_calls(ex, seen)[-1].request.prompt)
    assert all(f"RESULT-p{n}" in prompt for n in (1, 2, 3)) and "Not read" not in prompt


def test_a_judge_cut_off_after_the_readers_ended_starts_no_reader_on_resume(repo: Path) -> None:  # RDR-AC9, AC 3
    refused = SessionResult(ok=False, usage_limit=True, usage_limit_resets_at=time.time() + 3600, usage=Usage())
    out, ex = run(repo, gated(), [planner(THREE), CHECK_STEP], [judge(), saw(1), saw(2), saw(3), refused], task="T-1")
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert len(reader_calls(ex)) == 3
    seen = len(ex.calls)
    ex.judges = [judge(MET, sid="j-check")]
    done = resume(gated(), "T-1", repo, registry(ex), settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message
    assert not reader_calls(ex, seen)
    prompt = str(judge_calls(ex, seen)[-1].request.prompt)
    assert all(f"RESULT-p{n}" in prompt for n in (1, 2, 3))


def test_a_retry_attempt_reads_every_item_and_shows_its_judge_only_its_own_results(repo: Path) -> None:
    # RDR-AC9, AC 3
    from .test_run import verdict_block

    first = [answer(f"FIRST-p{n}", tools=("Read",), session_id=f"a-{n}") for n in (1, 2, 3)]
    second = [answer(f"SECOND-p{n}", tools=("Read",), session_id=f"b-{n}") for n in (1, 2, 3)]
    out, ex = run(repo, gated(), [planner(THREE), CHECK_STEP, CHECK_STEP],
                  [judge(), *first, judge(verdict_block("PARTIAL"), sid="j-1"), *second, judge(MET, sid="j-2")],
                  task="T-1")
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert len(reader_calls(ex)) == 6
    prompt = str(judge_calls(ex)[-1].request.prompt)
    assert all(f"SECOND-p{n}" in prompt for n in (1, 2, 3)) and "FIRST" not in prompt
    attempts = {r["attempt"] for r in log(repo) if r["kind"] == "reader"}
    assert attempts == {1, 2}


def _paused_at_the_judge(repo: Path, readers: list[SessionResult]) -> tuple[Any, Any]:
    """Three readers end, the gate's judge hits a usage limit and the run pauses."""
    refused = SessionResult(ok=False, usage_limit=True, usage_limit_resets_at=time.time() + 3600, usage=Usage())
    out, ex = run(repo, gated(), [planner(THREE), CHECK_STEP], [judge(), *readers, refused], task="T-1")
    assert out.exit_code is ExitCode.PAUSED, out.message
    return out, ex


def test_a_timed_out_reader_is_not_started_again_on_resume(repo: Path) -> None:  # RDR-AC9, RDR-B16
    _, ex = _paused_at_the_judge(repo, [saw(1), TIMED_OUT, saw(3)])
    seen = len(ex.calls)
    ex.judges = [judge(MET, sid="j-check")]  # a reader started again would find no scripted reply
    done = resume(gated(), "T-1", repo, registry(ex), settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message
    assert not reader_calls(ex, seen)
    assert "### p2\nNot read: timed_out" in str(judge_calls(ex, seen)[-1].request.prompt)


def test_a_discarded_reader_stays_discarded_on_resume(repo: Path) -> None:  # RDR-AC5, RDR-B9, RDR-B16
    inside_a_subagent = answer("LEAK-p2", tools=("Read",), session_id="r-2", calls=[ToolCall(name="Read", subagent=True)])
    _, ex = _paused_at_the_judge(repo, [saw(1), inside_a_subagent, saw(3)])
    seen = len(ex.calls)
    ex.judges = [judge(MET, sid="j-check")]
    done = resume(gated(), "T-1", repo, registry(ex), settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message
    prompt = str(judge_calls(ex, seen)[-1].request.prompt)
    assert "### p2\nNot read: outside_call" in prompt and "LEAK" not in prompt


def test_a_reader_report_is_scrubbed_before_the_judge_reads_it(repo: Path) -> None:  # RDR-AC6, RDR-B10
    leaking = answer("The config sets api_key=SECRETVALUE12345 and more", tools=("Read",), session_id="r-2")
    out, ex = run(repo, gated(), [planner(THREE), CHECK_STEP], [judge(), saw(1), leaking, saw(3), judge(MET)],
                  task="T-1")
    assert out.exit_code is ExitCode.FINISHED, out.message
    prompt = final_prompt(ex)
    assert "SECRETVALUE12345" not in prompt and "api_key=[redacted]" in prompt
