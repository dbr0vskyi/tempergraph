"""The thresholds and the size bounds keep their values (LLIM-B5, LLIM-B8; task nl1 AC 4)."""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import causes, lenses, params
from tempergraph.improve.filing import decide
from tempergraph.store.layout import state_root_path

from .test_friction_base_rate import NOW, REPO, cand, hist
from .test_loop_cost_rules import cheap_judges, review_step, runs, step
from .test_loop_report_reads import _thread, run

# copied from `improve/params.py` at the base commit, before the kinds were added
BASE = {
    "retry_burst.min_retries": 3, "pattern_rule.min_runs": 3, "pattern_rule.min_distinct_requests": 3,
    "pattern_rule.window_days": 30, "base_rate.min_threads": 6, "base_rate.max_share": 0.5,
    "environment.min_machines": 2, "mute.days": 30, "outbox.max_age_days": 30, "friction.file_confidence": 0.75,
    "outcome.audit_every": 20, "outcome.low_confidence": 0.5, "cost.every_n_exits": 10, "cost.window_days": 30,
    "cost.min_runs": 5, "cost.repeat_share": 0.3, "cost.min_monthly_usd": 10, "cost.max_lever_share": 0.5,
    "cost.recent_runs": 20, "cost.first_attempt_share": 0.3, "cost.first_attempt_min_usd": 1, "cost.min_verdicts": 10,
    "cost.quiet_judge_pass_rate": 0.9, "cost.quiet_judge_share": 0.25, "cost.min_visits": 10,
    "cost.first_try_fail_share": 0.5, "route.recent_runs": 50, "route.min_runs": 20, "route.rare_share": 0.1,
    "stable.new_version_runs": 5, "stable.cost_percentile": 0.9, "measure.quality_drop": 0.05,
    "digest.repeat_min": 3, "digest.idle_minutes": 10, "digest.retry_overlap": 0.8, "digest.unused_runs": 5,
    "digest.judge_read_share": 0.25, "digest.end_calls": 5, "review.max_input_tokens": 60_000,
    "review.declaration_chars": 8_000, "review.probation_runs": 5, "review.repeat_sessions": 3,
    "review.repeat_runs": 3, "review.retry_wait_hours": 6, "lost_runner.window_days": 7, "labels.rerun_days": 14,
    "reliability.window_days": 90, "reliability.recent_days": 30, "reliability.min_labels": 20,
    "reliability.min_known_bad": 5, "reliability.max_false_pass": 0.15, "reliability.min_audit_agreement": 0.8,
    "reliability.min_audited": 30, "reliability.queue_confidence": 0.5, "reliability.queue_sample": 0.05,
    "shift.first_n": 10, "shift.last_n": 30, "shift.pass_points": 20, "shift.unverifiable_points": 15,
    "proposals.label_value": 5, "trial.alpha": 0.05, "trial.min_pairs": 8, "trial.noisy_floor": 0.5,
    "trial.guard_cost": 0.15, "trial.guard_outcome_cases": 1, "trial.guard_check_cases": 1, "trial.guard_escapes": 1,
    "trial.after_release_runs": 10, "rate.min_runs": 10, "judge_counts.min_cases": 10, "effect.window_runs": 10,
    "defects.agent_may_file": 1, "review.claim_words": 11,
}


@pytest.mark.parametrize("name", sorted(BASE))
def test_llim_ac4_a_threshold_keeps_its_value(name: str) -> None:  # AC 4; LLIM-AC4
    assert params.value(name) == BASE[name]
    assert params.PARAMS[name].kind == "threshold"


def test_llim_ac4_the_threshold_set_is_the_base_set() -> None:  # AC 4; LLIM-AC4
    assert {n for n, p in params.PARAMS.items() if p.kind == "threshold"} == set(BASE)


def test_llim_ac4_report_loop_prints_every_threshold_at_its_value(repo: Path) -> None:  # AC 4; LLIM-AC4
    root = state_root_path(repo)
    _thread(root, "demo", 0)
    code, out, err = run(repo, "report", "--loop", "all", "--json")
    assert code == 0, err
    shown = {e["name"]: e["value"] for e in json.loads(out)["params"] if e["kind"] == "threshold"}
    assert shown and set(shown) <= set(BASE)
    assert shown == {n: BASE[n] for n in shown}


def _retry_burst(retries: int) -> list[str]:
    recs: list[dict[str, Any]] = [{"kind": "unit_entered", "unit": "a"}] + [
        {"kind": "attempt_start", "session_key": f"a.{n}.retry", "session_kind": "retry"}
        for n in range(2, 2 + retries)]
    return [f["cause"] for f in causes.derive(recs) if f["cause"] == "retry_burst"]


def test_llim_ac4_the_retry_burst_rule_finds_nothing_below_three_retries_and_one_at_three() -> None:  # AC 4; LLIM-AC4
    assert _retry_burst(2) == []
    assert _retry_burst(3) == ["retry_burst"]
    assert _retry_burst(5) == ["retry_burst"]  # a burst is one finding, not one for each retry past the bound


def test_llim_ac4_the_pattern_rule_files_at_three_runs_of_three_requests_and_not_below() -> None:  # AC 4; LLIM-AC4
    def decided(history: list[dict[str, Any]]) -> tuple[str, str]:
        d = decide(cand(threads=8), history, REPO, now=NOW)
        return d.action, d.reason

    assert decided(hist("idle_burn", [2])) == ("record", "below_count")  # two runs, the exit's and one earlier
    assert decided(hist("idle_burn", [2, 3])) == ("file", "pattern_met")  # three runs, three requests
    same_request = [{**h, "request_digest": "r2"} for h in hist("idle_burn", [2, 3])]
    assert decided(same_request) == ("record", "below_count")  # three runs, two requests
    old = hist("idle_burn", [2, 3])
    old[0]["at"] = (NOW - timedelta(days=31)).isoformat()
    assert decided(old) == ("record", "below_count")  # one run is outside the 30-day window
    old[0]["at"] = (NOW - timedelta(days=29)).isoformat()
    assert decided(old) == ("file", "pattern_met")


def test_llim_ac4_the_cost_rules_report_nothing_below_five_runs_and_a_finding_at_five(repo: Path) -> None:
    # AC 4; LLIM-AC4
    def lens() -> dict[str, Any]:
        return lenses.cost_findings(state_root_path(repo), "demo", "0.1.0")

    runs(repo, 4, lambda: [step(0.1), review_step(0.1)], cheap_judges(1.0))
    below = lens()
    assert (below["runs"], below["status"], below["findings"]) == (4, "thin", [])
    runs(repo, 1, lambda: [step(0.1), review_step(0.1)], cheap_judges(1.0), prefix="D")
    at = lens()
    assert (at["runs"], at["status"]) == (5, "ok")
    assert [(f["rule"], f["unit"]) for f in at["findings"] if f["rule"] == "judge_over_step"] == [
        ("judge_over_step", "draft"), ("judge_over_step", "review")]
