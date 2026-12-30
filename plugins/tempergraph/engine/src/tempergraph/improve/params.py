"""Loop parameters as records with a kind, a why and provenance (IMD-B23, LLIM-B5, LLIM-B8, LLIM-B9).

A parameter is a `threshold` (a value the loop reads evidence against; it has a value and a provenance) or a `cap` (a
bound on what the loop spends or reads; a person or a package gives it, so the table holds no value for it). The loop
never changes its own.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True, kw_only=True)
class Param:
    name: str
    value: float | None = None  # None for a cap: a cap has no value in this table
    provenance: Literal["default_no_data", "fitted", "owner_decision"] = "default_no_data"
    source: str = ""
    words: tuple[str, ...] = ()  # a word list parameter: `value` is its length
    kind: Literal["cap", "threshold"]  # required: a parameter written without its kind fails (LLIM-B9)
    why: str = ""

    def to_json(self) -> dict[str, object]:
        if self.kind == "cap":
            return {"name": self.name, "kind": self.kind, "why": self.why, "source": self.source}
        return {"name": self.name, "kind": self.kind, "why": self.why, "value": self.value,
                "provenance": self.provenance, "source": self.source,
                **({"words": list(self.words)} if self.words else {})}


# SRV-B49: words that read as a claim of completion; English only, matched while a review's view is built
CLAIM_WORDS = ("done", "complete", "completed", "finished", "fixed", "implemented", "resolved", "succeeded",
               "all tests pass", "tests pass", "ready")


def _t(name: str, value: float, source: str, why: str, **kw: object) -> Param:
    return Param(name=name, value=value, source=source, why=why, kind="threshold", **kw)  # type: ignore[arg-type]


def _cap(name: str, source: str, why: str) -> Param:
    return Param(name=name, value=None, source=source, why=f"{why}; none unless given", kind="cap")


PARAMS = {p.name: p for p in (
    _t("retry_burst.min_retries", 3, "SIL-B12 to SIL-B16", "retries of one unit that make a burst"),
    _t("pattern_rule.min_runs", 3, "SIL-B3", "runs that must show a pattern before it is a finding"),
    _t("pattern_rule.min_distinct_requests", 3, "SIL-B3", "distinct requests that must show a pattern"),
    _t("pattern_rule.window_days", 30, "SIL-B3", "days of runs the pattern rule reads"),
    _t("base_rate.min_threads", 6, "FFD-B10, FFD-B12", "threads needed before a base rate is judged"),
    _t("base_rate.max_share", 0.5, "FFD-B10, FFD-B12", "share of threads above which a finding is the base rate"),
    _t("environment.min_machines", 2, "ENC-B2, ENC-B3, ENC-B4", "machines that must differ before a cause is the environment"),
    _t("mute.days", 30, "ISS-B3", "days a muted cause stays quiet"),
    _t("outbox.max_age_days", 30, "ISS-B18", "days a filing waits in the outbox before it is dropped"),
    _t("friction.file_confidence", 0.75, "release 1 default", "confidence a friction finding needs to be filed"),
    _t("outcome.audit_every", 20, "SIL-B10", "runs between two audits of the outcome judge"),
    _t("outcome.low_confidence", 0.5, "SIL-B10", "confidence below which an outcome verdict is audited"),
    _t("cost.every_n_exits", 10, "SIL-B10", "exits between two reads of the cost rules"),
    _t("cost.window_days", 30, "release 1 default", "days of runs the cost rules look back over"),
    _t("cost.min_runs", 5, "release 1 default", "runs the cost rules need before they report"),
    _t("cost.repeat_share", 0.3, "release 1 default", "share of cost in repeats that makes a finding"),
    _t("cost.min_monthly_usd", 10, "release 1 default", "monthly cost below which a cost finding is not filed"),
    _t("cost.max_lever_share", 0.5, "release 1 default", "largest share of cost one lever may claim"),
    _t("cost.recent_runs", 20, "LCR-B2, LCR-B3, LCR-B4", "recent runs the cross-run cost rules read"),
    _t("cost.first_attempt_share", 0.3, "LCR-B2", "share of cost in first attempts that makes a finding"),
    _t("cost.first_attempt_min_usd", 1, "LCR-B2", "first-attempt cost below which no finding is made"),
    _t("cost.min_verdicts", 10, "LCR-B3", "verdicts a judge needs before it is called quiet"),
    _t("cost.quiet_judge_pass_rate", 0.9, "LCR-B3", "pass rate above which a judge is called quiet"),
    _t("cost.quiet_judge_share", 0.25, "LCR-B3", "share of cost a quiet judge must hold to be reported"),
    _t("cost.min_visits", 10, "LCR-B4", "visits a unit needs before its first-try failures are read"),
    _t("cost.first_try_fail_share", 0.5, "LCR-B4", "share of first tries failing that makes a finding"),
    _t("route.recent_runs", 50, "RAS-B4", "recent runs the route rules read"),
    _t("route.min_runs", 20, "RAS-B4", "runs a route needs before it is judged"),
    _t("route.rare_share", 0.1, "RAS-B4", "share of runs below which a route is rare"),
    _t("stable.new_version_runs", 5, "SIL-B10", "runs of a new version before stable mode reads it"),
    _t("stable.cost_percentile", 0.9, "SIL-B10", "percentile of cost that stable mode compares"),
    _cap("daily_cap_usd", "SIL-B19, SIL-B20", "a person's bound on the loop's spend in one day"),
    _cap("loop_min_room_usd", "PRP-B11", "a person's least room in the day for a proposal to start"),
    _t("measure.quality_drop", 0.05, "release 1 default", "drop in quality that counts as a regression"),
    _t("digest.repeat_min", 3, "SRV-B11", "repeats of one action that a session digest reports"),
    _t("digest.idle_minutes", 10, "SRV-B11", "minutes of silence that a session digest reports as idle"),
    _t("digest.retry_overlap", 0.8, "SRV-B12", "overlap of two attempts that reads as a retry"),
    _t("digest.unused_runs", 5, "SRV-B12", "runs without use after which something is reported unused"),
    _t("digest.judge_read_share", 0.25, "SRV-B31", "share of a judge's input that must have been read"),
    _t("digest.end_calls", 5, "SRV-B46", "calls at a session's end that a digest reads"),
    _t("review.claim_words", len(CLAIM_WORDS), "SRV-B49", "words that read as a claim of completion",
       words=CLAIM_WORDS),
    _t("review.max_input_tokens", 60_000, "SRV-B17", "size bound of one session's input to a review"),
    _t("review.declaration_chars", 8_000, "SRV-B53", "characters of a unit's declaration a review reads"),
    _cap("review_max_sessions", "SRV-B21", "a person's bound on the signal sessions one review reads"),
    _cap("review_run_share", "SRV-B21", "a person's bound on a review's share of the run's cost"),
    _cap("review_run_cap_usd", "SRV-B21", "a person's bound on what one run's reviews may cost"),
    _t("review.probation_runs", 5, "SRV-B13, SRV-B14, SRV-B15", "runs a new review rule stays on probation"),
    _t("review.repeat_sessions", 3, "SRV-B26", "sessions that must repeat a finding before it is a repeat"),
    _t("review.repeat_runs", 3, "SRV-B32", "runs that must repeat a finding before it is a repeat"),
    _t("review.retry_wait_hours", 6, "SIL-B25", "hours before a failed review is tried again"),
    _t("lost_runner.window_days", 7, "SIL-B29", "days a runner may be silent before it is lost"),
    # FBK-B9, FBK-B14 (T12.3)
    _t("labels.rerun_days", 14, "FBK-B9", "days after which a label asks for a rerun"),
    _t("reliability.window_days", 90, "FBK-B11, FBK-B12", "days of labels a reliability grade reads"),
    _t("reliability.recent_days", 30, "FBK-B11, FBK-B12", "days that count as recent for a reliability grade"),
    _t("reliability.min_labels", 20, "FBK-B11, FBK-B12", "labels a gate needs before its reliability is graded"),
    _t("reliability.min_known_bad", 5, "FBK-B11, FBK-B12", "known bad cases a gate needs before it is graded"),
    _t("reliability.max_false_pass", 0.15, "FBK-B11, FBK-B12", "false passes above which a gate is unreliable"),
    _t("reliability.min_audit_agreement", 0.8, "FBK-B11, FBK-B12", "audit agreement below which a gate is unreliable"),
    _t("reliability.min_audited", 30, "FBK-B11, FBK-B12", "audited verdicts a gate needs before agreement is read"),
    _t("reliability.queue_confidence", 0.5, "FBK-B13", "confidence below which a verdict joins the label queue"),
    _t("reliability.queue_sample", 0.05, "FBK-B13", "share of other verdicts sampled into the label queue"),
    _t("shift.first_n", 10, "FBK-B14", "first runs of a version a shift compares"),
    _t("shift.last_n", 30, "FBK-B14", "last runs before a version a shift compares"),
    _t("shift.pass_points", 20, "FBK-B14", "points of pass rate that make a shift"),
    _t("shift.unverifiable_points", 15, "FBK-B14", "points of unverifiable verdicts that make a shift"),
    # PRP-B12, PRP-B18, PRP-B19, PRP-B20 (T12.5, T12.6)
    _t("proposals.label_value", 5, "PRP-B12", "the weight a person's label gives a cause when proposals are ordered"),
    _t("trial.alpha", 0.05, "PRP-B18, PRP-B19, PRP-B20, research `self-improvement-gap-analysis` F3",
       "significance level of a trial's paired test"),
    _t("trial.min_pairs", 8, "PRP-B18, PRP-B19, PRP-B20", "paired cases a trial needs for a decision"),
    _t("trial.noisy_floor", 0.5, "PRP-B18, PRP-B19, PRP-B20", "agreement below which a trial's cases are noisy"),
    _t("trial.guard_cost", 0.15, "PRP-B18, PRP-B19, PRP-B20", "rise in cost that a trial's guard refuses"),
    _t("trial.guard_outcome_cases", 1, "PRP-B18, PRP-B19, PRP-B20", "outcome cases that may worsen under a guard"),
    _t("trial.guard_check_cases", 1, "PRP-B18, PRP-B19, PRP-B20", "check cases that may worsen under a guard"),
    _t("trial.guard_escapes", 1, "PRP-B18, PRP-B19, PRP-B20", "escapes a trial's guard allows"),
    _cap("trial_cap_usd", "PRP-B7", "a person's bound on what one trial may cost"),
    # CAN-B26: a bound on a reader's sessions in one `improve analyse`
    _cap("analysis_cap_usd", "CAN-B26", "a person's bound on what one analysis may cost"),
    _cap("monthly_trial_cap_usd", "PRP-B11", "a person's bound on what trials may cost in a month"),
    _cap("loop_related_max", "PBD-B7", "a person's bound on the related items a new issue lists"),
    _t("trial.after_release_runs", 10, "PRP-B9", "runs after a release that a trial's result is held against"),
    _t("rate.min_runs", 10, "CRV-B7", "runs a cluster needs before its rate is not marked too few"),
    _t("judge_counts.min_cases", 10, "JBC-B9, JBC-B11", "cases a judge criterion needs before its faults are shown"),
    _t("effect.window_runs", 10, "IMD-B25", "runs after a fix that decide whether a finding is seen again"),
    Param(name="defects.agent_may_file", value=1, provenance="owner_decision", source="PPD-B21", kind="threshold",
          why="1 lets an agent file a defect record, 0 only a person"),
)}


def value(name: str) -> float:
    """A threshold's value; a cap holds none (LLIM-B8), so asking for one raises `KeyError`."""
    p = PARAMS[name]
    if p.value is None:
        raise KeyError(name)
    return p.value


def words(name: str) -> tuple[str, ...]:
    """A word list parameter's words (SRV-B49)."""
    return PARAMS[name].words


def problems(table: Mapping[str, Param]) -> list[str]:
    """LLIM-B9, the suite's check: each parameter with no kind or no why, and each cap that holds a value."""
    found: list[str] = []
    for name, p in table.items():
        if p.kind not in ("cap", "threshold"):
            found.append(f"{name}: no kind")
        if not p.why.strip():
            found.append(f"{name}: no why")
        if p.kind == "cap" and p.value is not None:
            found.append(f"{name}: a cap holds a value")
        if p.kind == "threshold" and p.value is None:
            found.append(f"{name}: a threshold holds no value")
    return found
