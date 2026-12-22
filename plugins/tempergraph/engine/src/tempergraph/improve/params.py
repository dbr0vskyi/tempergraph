"""Loop thresholds as parameter records with provenance (IMD-B23); the loop never changes its own."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True, kw_only=True)
class Param:
    name: str
    value: float
    provenance: Literal["default_no_data", "fitted", "owner_decision"] = "default_no_data"
    source: str = ""
    words: tuple[str, ...] = ()  # a word list parameter: `value` is its length

    def to_json(self) -> dict[str, object]:
        return {"name": self.name, "value": self.value, "provenance": self.provenance, "source": self.source,
                **({"words": list(self.words)} if self.words else {})}


# SRV-B49: words that read as a claim of completion; English only, matched while a review's view is built
CLAIM_WORDS = ("done", "complete", "completed", "finished", "fixed", "implemented", "resolved", "succeeded",
               "all tests pass", "tests pass", "ready")


PARAMS = {p.name: p for p in (
    Param(name="retry_burst.min_retries", value=3, source="SIL-B12 to SIL-B16"),
    Param(name="pattern_rule.min_runs", value=3, source="SIL-B3"),
    Param(name="pattern_rule.min_distinct_requests", value=3, source="SIL-B3"),
    Param(name="pattern_rule.window_days", value=30, source="SIL-B3"),
    Param(name="base_rate.min_threads", value=6, source="FFD-B10, FFD-B12"),
    Param(name="base_rate.max_share", value=0.5, source="FFD-B10, FFD-B12"),
    Param(name="environment.min_machines", value=2, source="ENC-B2, ENC-B3, ENC-B4"),
    Param(name="mute.days", value=30, source="ISS-B3"),
    Param(name="seen_again.max_per_issue_per_day", value=1, source="ISS-B13"),
    Param(name="outbox.max_age_days", value=30, source="ISS-B18"),
    Param(name="friction.file_confidence", value=0.75, source="release 1 default"),
    Param(name="outcome.audit_every", value=20, source="SIL-B10"),
    Param(name="outcome.low_confidence", value=0.5, source="SIL-B10"),
    Param(name="cost.every_n_exits", value=10, source="SIL-B10"),
    Param(name="cost.window_days", value=30, source="release 1 default"),
    Param(name="cost.min_runs", value=5, source="release 1 default"),
    Param(name="cost.repeat_share", value=0.3, source="release 1 default"),
    Param(name="cost.min_monthly_usd", value=10, source="release 1 default"),
    Param(name="cost.max_lever_share", value=0.5, source="release 1 default"),
    Param(name="cost.recent_runs", value=20, source="LCR-B2, LCR-B3, LCR-B4"),
    Param(name="cost.first_attempt_share", value=0.3, source="LCR-B2"),
    Param(name="cost.first_attempt_min_usd", value=1, source="LCR-B2"),
    Param(name="cost.min_verdicts", value=10, source="LCR-B3"),
    Param(name="cost.quiet_judge_pass_rate", value=0.9, source="LCR-B3"),
    Param(name="cost.quiet_judge_share", value=0.25, source="LCR-B3"),
    Param(name="cost.min_visits", value=10, source="LCR-B4"),
    Param(name="cost.first_try_fail_share", value=0.5, source="LCR-B4"),
    Param(name="route.recent_runs", value=50, source="RAS-B4"),
    Param(name="route.min_runs", value=20, source="RAS-B4"),
    Param(name="route.rare_share", value=0.1, source="RAS-B4"),
    Param(name="stable.new_version_runs", value=5, source="SIL-B10"),
    Param(name="stable.cost_percentile", value=0.9, source="SIL-B10"),
    Param(name="stable.daily_cap_usd", value=50, source="SIL-B19, SIL-B20"),
    Param(name="autonomy.min_room_usd", value=5, source="PRP-B11, release 1 default"),
    Param(name="measure.quality_drop", value=0.05, source="release 1 default"),
    Param(name="digest.repeat_min", value=3, source="SRV-B11"),
    Param(name="digest.idle_minutes", value=10, source="SRV-B11"),
    Param(name="digest.retry_overlap", value=0.8, source="SRV-B12"),
    Param(name="digest.unused_runs", value=5, source="SRV-B12"),
    Param(name="digest.judge_read_share", value=0.25, source="SRV-B31"),
    Param(name="digest.end_calls", value=5, source="SRV-B46"),
    Param(name="review.claim_words", value=len(CLAIM_WORDS), source="SRV-B49", words=CLAIM_WORDS),
    Param(name="review.max_input_tokens", value=60_000, source="SRV-B17"),
    Param(name="review.declaration_chars", value=8_000, source="SRV-B53"),
    Param(name="review.max_sessions.signals", value=3, source="SRV-B21"),
    Param(name="review.run_share.dev", value=0.25, source="SRV-B21"),
    Param(name="review.run_share.stable", value=0.10, source="SRV-B21"),
    Param(name="review.run_cap_usd.dev", value=5, source="SRV-B21"),
    Param(name="review.run_cap_usd.stable", value=2, source="SRV-B21"),
    Param(name="review.probation_runs", value=5, source="SRV-B13, SRV-B14, SRV-B15"),
    Param(name="review.repeat_sessions", value=3, source="SRV-B26"),
    Param(name="review.repeat_runs", value=3, source="SRV-B32"),
    Param(name="review.retry_wait_hours", value=6, source="SIL-B25"),
    Param(name="lost_runner.window_days", value=7, source="SIL-B29"),
    # FBK-B9, FBK-B14 (T12.3)
    Param(name="labels.rerun_days", value=14, source="FBK-B9"),
    Param(name="reliability.window_days", value=90, source="FBK-B11, FBK-B12"),
    Param(name="reliability.recent_days", value=30, source="FBK-B11, FBK-B12"),
    Param(name="reliability.min_labels", value=20, source="FBK-B11, FBK-B12"),
    Param(name="reliability.min_known_bad", value=5, source="FBK-B11, FBK-B12"),
    Param(name="reliability.max_false_pass", value=0.15, source="FBK-B11, FBK-B12"),
    Param(name="reliability.min_audit_agreement", value=0.8, source="FBK-B11, FBK-B12"),
    Param(name="reliability.min_audited", value=30, source="FBK-B11, FBK-B12"),
    Param(name="reliability.queue_confidence", value=0.5, source="FBK-B13"),
    Param(name="reliability.queue_sample", value=0.05, source="FBK-B13"),
    Param(name="shift.first_n", value=10, source="FBK-B14"),
    Param(name="shift.last_n", value=30, source="FBK-B14"),
    Param(name="shift.pass_points", value=20, source="FBK-B14"),
    Param(name="shift.unverifiable_points", value=15, source="FBK-B14"),
    # PRP-B12, PRP-B18, PRP-B19, PRP-B20 (T12.5, T12.6)
    Param(name="proposals.label_value", value=5, source="PRP-B12"),
    Param(name="trial.alpha", value=0.05, source="PRP-B18, PRP-B19, PRP-B20, research `self-improvement-gap-analysis` F3"),
    Param(name="trial.min_pairs", value=8, source="PRP-B18, PRP-B19, PRP-B20"),
    Param(name="trial.noisy_floor", value=0.5, source="PRP-B18, PRP-B19, PRP-B20"),
    Param(name="trial.guard_cost", value=0.15, source="PRP-B18, PRP-B19, PRP-B20"),
    Param(name="trial.guard_outcome_cases", value=1, source="PRP-B18, PRP-B19, PRP-B20"),
    Param(name="trial.guard_check_cases", value=1, source="PRP-B18, PRP-B19, PRP-B20"),
    Param(name="trial.guard_escapes", value=1, source="PRP-B18, PRP-B19, PRP-B20"),
    Param(name="trial.cap_usd", value=200, source="PRP-B7"),
    # CAN-B26: the size of `review.run_cap_usd.dev`, which bounds a reader's sessions in one run
    Param(name="analysis.cap_usd", value=5, source="CAN-B26"),
    Param(name="trial.monthly_cap_usd", value=500, source="PRP-B11, release 1 default"),
    Param(name="trial.after_release_runs", value=10, source="PRP-B9"),
    Param(name="rate.min_runs", value=10, source="CRV-B7"),
    Param(name="effect.window_runs", value=10, source="IMD-B25"),
    Param(name="defects.agent_may_file", value=0,
          source="PPD-B21: the owner decides whether an agent's review of a passed run may file an issue; 0 records it "
                 "as agent_record, 1 lets it file by the rules of any fault finding"),
)}


def value(name: str) -> float:
    return PARAMS[name].value


def max_sessions(depth: str) -> int:
    """SRV-B21: `review.max_sessions.<depth>`, the sessions a review of that depth may read in one run."""
    return int(PARAMS[f"review.max_sessions.{depth}"].value)


def words(name: str) -> tuple[str, ...]:
    """A word list parameter's words (SRV-B49)."""
    return PARAMS[name].words
