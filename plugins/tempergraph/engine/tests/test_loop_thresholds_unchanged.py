"""The thresholds and the size bounds keep their values (LLIM-B5, LLIM-B8; task nl1 AC 4)."""

from __future__ import annotations

import pytest

from tempergraph.improve import params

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


def test_llim_ac4_the_rules_read_the_same_thresholds() -> None:  # AC 4; LLIM-AC4
    """The readers of the retry burst, the pattern rule and the cost rules take their bounds from `params.value`,
    so a bound that is unchanged leaves the findings at and below it unchanged."""
    assert (params.value("retry_burst.min_retries"), params.value("pattern_rule.min_runs"),
            params.value("cost.min_runs")) == (3, 3, 5)
    assert {n for n, p in params.PARAMS.items() if p.kind == "threshold"} == set(BASE)
