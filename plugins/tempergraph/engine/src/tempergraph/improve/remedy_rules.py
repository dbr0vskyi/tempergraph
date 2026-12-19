"""The remedy line of a loop issue: a closed table of twelve rules over the report's typed facts (LRR-B1 to LRR-B7).

A rule is an id, fixed words and the names of the report fields its condition reads. No text of a run is in a line:
the cause code only gates a rule (LRR-B2), the facts decide it, and a fact that is not recorded keeps a rule from
holding (LRR-B3). This module imports no `filing`.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

NOT_DETERMINED = "not determined from the recorded facts"
MAX_COMMANDS = 20  # LRC-B4: a report shows at most this many commands; a pause that names more leaves no fact to rest on


@dataclass(frozen=True)
class Rule:
    id: str
    words: str  # fixed words, at most 12
    fields: tuple[str, ...]  # the report fields the condition reads
    holds: Callable[[str, Mapping[str, Any], Sequence[Mapping[str, Any]]], bool]


def _is_number(v: Any) -> bool:
    return isinstance(v, int | float) and not isinstance(v, bool)


def _flat(lists: Any) -> list[str]:
    return list(dict.fromkeys(x for part in (lists or []) for x in part))


def _budget_blockers_differ(cause: str, facts: Mapping[str, Any], killed: Sequence[Mapping[str, Any]]) -> bool:
    """LRR-B5."""
    return (cause == "loop_budget_spent" and _is_number(facts.get("loop_budget_used"))
            and _is_number(facts.get("loop_budget_limit")) and len(_flat(facts.get("judge_blocked"))) >= 2)


def _retry_ids_differ(cause: str, facts: Mapping[str, Any], killed: Sequence[Mapping[str, Any]]) -> bool:
    """LRR-B6."""
    failed = set(_flat(facts.get("check_failed")))
    judged = facts.get("judge_blocked") or []
    last = set(judged[-1]) if judged else set()
    return cause == "retries_spent" and bool(failed) and bool(last) and not failed & last


def _limit_environment(cause: str, facts: Mapping[str, Any], killed: Sequence[Mapping[str, Any]]) -> bool:
    """LRR-B7. A list as long as the most a report shows may hold a cut one, so it names no fact to rest on."""
    if not killed or len(killed) >= MAX_COMMANDS:
        return False
    return all(_is_number(e.get("limit_s")) and _is_number(e.get("last_finished_s"))
               and e["last_finished_s"] < e["limit_s"] for e in killed)


COST_WORDS = "May be right: measure first; do not remove on this count alone."  # the three cautions, 12 words


def _cost_rule(cause: str, rule_id: str, *figures: str) -> Rule:
    """A rule of the cost lens: it holds for its cause code when every figure it reads is a number the finding holds."""
    def holds(code: str, facts: Mapping[str, Any], killed: Sequence[Mapping[str, Any]]) -> bool:
        recorded = facts.get("figures")
        return code == cause and isinstance(recorded, Mapping) and all(_is_number(recorded.get(f)) for f in figures)

    return Rule(rule_id, COST_WORDS, figures, holds)


RULES = (
    Rule("loop_budget_blockers_differ", "Loop budget spent over different blockers: review the budget, not a criterion.",
         ("loop_budget_used", "loop_budget_limit", "judge_blocked_id"), _budget_blockers_differ),
    Rule("retry_accounting_ids_differ", "Checks failed one criterion, the judge blocked another: review retry accounting.",
         ("check_failed_id", "judge_blocked_id"), _retry_ids_differ),
    Rule("command_limit_environment", "Killed at its limit after a faster run finished: suspect the environment.",
         ("command_limit_s", "command_last_finished_s"), _limit_environment),
    _cost_rule("cost_repeat_share", "cost_repeat_share_figure", "share", "monthly_saving_usd"),
    _cost_rule("cost_retry_after_check", "cost_retry_after_check_figure", "monthly_saving_usd"),
    _cost_rule("cost_judge_over_step", "cost_judge_over_step_figure", "monthly_saving_usd"),
    _cost_rule("cost_expensive_unblocked", "cost_expensive_unblocked_figure", "monthly_saving_usd"),
    _cost_rule("cost_recurring_blocker", "cost_recurring_blocker_figure", "runs", "monthly_saving_usd"),
    _cost_rule("cost_first_attempt_share", "cost_first_attempt_share_figure", "share", "usd_per_run"),
    _cost_rule("cost_quiet_judge", "cost_quiet_judge_figure", "verdicts", "pass_rate", "judge_usd", "judge_share",
               "monthly_usd"),
    _cost_rule("cost_first_try_check_fail", "cost_first_try_check_fail_figure", "visits", "share"),
    _cost_rule("route_rare_arm", "route_rare_arm_share", "share", "runs", "arm_runs"),
)


def choose(cause: Any, rule_facts: Mapping[str, Any] | None, killed: Sequence[Mapping[str, Any]] | None) -> Rule | None:
    """The first rule whose condition holds for the finding's cause code and the facts, or None."""
    code = str(cause or "").split(":", 1)[0]
    for rule in RULES:
        if rule.holds(code, rule_facts or {}, killed or ()):
            return rule
    return None


def line(rule: Rule | None) -> str:
    """The one line: the rule's id, its fixed words and the field names it reads; or the not-determined words."""
    if rule is None:
        return NOT_DETERMINED
    return f"`{rule.id}`: {rule.words} (reads {', '.join(f'`{f}`' for f in rule.fields)})"
