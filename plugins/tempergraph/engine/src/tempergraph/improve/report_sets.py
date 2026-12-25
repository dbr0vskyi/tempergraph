"""The closed lists a loop report's `enum`, `model name` and `tool name` values come from (spec loop-report-fields,
LRF-B4, LRF-B5, LRF-B22).

The engine owns these lists: a value is written only when it is a word of its field's list, or (a model name) a name an
executor reported in a `session_opened` record of the run, or (a tool name) a tool the view catalog of an executor maps
or the run's workflow grants. This module imports none of `report_fields`, `issue_context` and `filing`.
"""

from __future__ import annotations

import platform
from collections.abc import Iterable
from functools import cache
from typing import get_args, get_type_hints

from tempergraph.constants import EXECUTOR_NAMES
from tempergraph.contracts import EFFORTS, Decision, ErrorKind, InfraCause, Verdict

NONE_WORD = "-"  # the word for "no pause" and "no unit"
DEFECT_KINDS = ("built_defect", "trust_boundary", "test_not_proving", "assertion_weakened", "document_gap",
                "check_not_run", "stray_file", "task_text_fault")  # the kind words of a defect record (PPD-B2)


def _both(words: Iterable[str]) -> frozenset[str]:
    return frozenset(w for x in words for w in (x, x.lower(), x.upper()))


ERROR_KINDS = frozenset(get_args(ErrorKind))
INFRA_CAUSES = frozenset(c.value for c in InfraCause)
EXECUTORS = frozenset(EXECUTOR_NAMES)
EFFORT_WORDS = frozenset(EFFORTS)
VERDICTS = frozenset(v.value for v in Verdict)
CLASSES = frozenset({"fault", "infra", "designed"})
SIDES = frozenset({"engine", "workflow", "executor", "host", *(f"executor:{n}" for n in EXECUTOR_NAMES)})
LENSES = frozenset({"friction", "outcome", "reliability", "pattern", "review", "artifact", "cost", "defect"})
WRITERS = frozenset({"person", "agent"})  # who wrote a defect record (PPD-B4)
REVIEW_CATEGORIES = frozenset({  # the categories of `review.CATALOG` (a test holds the two together)
    "prompt_misread", "instruction_ignored", "skill_not_used", "subagent_misused", "tool_thrash", "wasted_turns",
    "dead_end_repeated", "context_bloat", "environment_fault", "judge_unread", "judge_trusts_report", "judge_shallow",
    "judge_out_of_reach", "request_ambiguous", "false_completion"})
ARTIFACT_CATEGORIES = frozenset({  # the categories of `artifact.CATEGORIES` (a test holds the two together)
    "output_below_standard", "prompt_gap", "standard_ungraded", "criterion_met_goal_unmet"})
FIGURE_BASES = frozenset({  # the figure names of a cost rule (`lenses.FIGURE_KEYS` and the arm figures; a test holds them)
    "share", "usd_per_run", "runs", "arm_runs", "verdicts", "pass_rate", "judge_usd", "judge_share", "monthly_usd",
    "visits", "monthly_saving_usd", "sessions", "cost_per_run_usd"})
CORROBORATED_BY = frozenset({"repeat", "review_repeat"})  # `finding:<cause code>` is added by `closed`
REPEAT_CLASSES = frozenset({"avoidable", "undecided", "polish"})
DECISIONS = frozenset({*get_args(get_type_hints(Decision)["word"]),  # the words of a decision the engine acts on
                       "deadline", "usage_limit",  # the words the runner writes for a pause that no person answered
                       "escalate", "rerun", "approve", "reject", "resume", "rearm", "continue", "skip", "abort",
                       "decline", "ask", "none"})
OPERATOR_REASONS = frozenset({"engine_defect", "judge_error", "environment", "plan", "request", "other", "not_given",
                              "not given"})
CALLERS = frozenset({"person", "agent", "hook", "schedule", "cli", "host", "scheduler", "loop", "engine", "human",
                     "operator", "script", "mcp", "skill"})
GIVEN = frozenset({"given", "not given", "not_given", "not recorded", "not_recorded"})
TOUCHES = frozenset({"designed", "rescue", "steer", "engine"})
WORKSPACES = frozenset({"changed", "unchanged"})
WORKSPACE_MODES = frozenset({"in_place", "worktree"})  # the mode a `workspace` record names (LRC-B3)
# the words of each catalog setting that takes one of a list (`settings.CATALOG`; a test holds the two together)
SETTING_CHOICES: dict[str, tuple[str, ...]] = {
    "effort": ("low", "medium", "high", "xhigh", "max"), "loop_effort": ("low", "medium", "high", "xhigh", "max"),
    "on_budget_spent": ("stop", "ask", "fallback"), "loop_autonomy": ("record", "file", "propose", "trial"),
    "workspace": ("auto", "in_place", "worktree"), "session_review": ("auto", "full", "signals", "off"),
    "worktree.cleanup": ("never", "on_finish"), "worktree.root": ("sibling", "in_repo"),
    "worktree.base": ("head", "default_branch")}
SETTING_WORDS = frozenset(w for words in SETTING_CHOICES.values() for w in words)  # the catalog's choice words
CHECK_RESULTS = _both({"PASS", "MAYBE", "FAIL"})
STATUSES = frozenset({"MET", "PARTIAL", "UNMET", "N/A", "UNVERIFIABLE"})
CONFIDENCE_SOURCES = frozenset({"judge", "engine_placeholder", "calibrated", "engine", "council"})
ROUTE_TARGETS = frozenset({"start", "end", "-", "stop", "none"})
ENTERED_FROM = frozenset({"start", "proceed", "resume", "revisit", "back", "rearm", "retry", "rerun", "rewind",
                          "answer", "approve", "escalate", "continue", "stop", "map", "child",
                          "join"})  # `<word>:<unit>`; `join` is a fan-in unit's entry (`run/nodes.py`)
COUNTERS = frozenset({"retries", "loops", "command_killed", "attempts", "trips_back", "cost"})  # `loops:<unit>`
RECORD_KINDS = frozenset({
    "run_started", "run_exit", "task", "unit_entered", "attempt_start", "session_opened", "agent_run", "check",
    "judgement", "gate", "pause", "budget", "finalize", "engine_error", "workspace", "reservation", "self_check",
    "value_overflow", "contest", "map_items", "script", "turn_wait", "outside_wait", "judge_risk", "audit_judge", "ladder_decision",
    "route", "human", "council_round", "council_tally", "stop_requested", "settings_resolved", "workflow_changed",
    "ruling", "grant", "outcome", "supervision", "answers", "note", "finding_recorded", "intervention",
    "reader"})
PAUSE_REASONS = frozenset({
    "budget", "loop_budget", "ask", "map", "infra", "no_decision", "failed", "route", "deadline", "person", "unparsed",
    "unresolved_gap", "gap", "blocked", "no_change", "check_repeat", "refused", "auth", "environmental", "upstream",
    "usage_limit", "tool_access", "answers_undelivered", "escalate", "escalation", "stopped", "input", "approval",
    "breakpoint", "event_wait", "finished", "contest_no_slot", "merge_conflict", "command_killed", "machine_busy",
    "not_decided", "no_place", "unread_place", "block_repeat", "cannot_be_met", "outcome_serves", "outcome_no_serving_unit", "map_fault", "map_empty", "map_items_passed", "step_failed",
    "output_contract", "council_dissent", "quorum", "rule", "tie", "timed_out", "launch_failed", "state", "timeout",
    "verdict", "empty", "judge_mcp", "view_unlisted", "same_session", "workspace_changed", "no_action_report",
    "attempt_cap", "cost_cap", "-", "guard:judge_mcp", "guard:view_unlisted", "guard:same_session",
    "guard:workspace_changed", "guard:no_action_report", "guard:discarded", "member_changed_the_workspace",
    "pause", "stop", "error", "local", "host", "dry_run", "trial", "not_given",
    "readers"})
# the reasons of a `run_exit` record that no pause carries: a `Drain` the engine raises (`run/runner.py` `drain`,
# `run/nodes.py`) and the outcome of a run that has no finalizer or whose finalizer failed (`run/finalize.py`)
EXIT_REASONS = PAUSE_REASONS | frozenset({"stopped_by_request", "workspace_refused", "none", "invalid"})
ERROR_CLASSES = frozenset({"workspace_refused", "item_model", "child_unknown", "write_failed", "OSError", "ValueError",
                           "RuntimeError", "KeyError", "TypeError", "AttributeError", "IndexError",
                           "JSONDecodeError", "PermissionError", "FileNotFoundError", "TimeoutError",
                           "UnicodeDecodeError", "unknown", "model", "refused", "denied", "auth"})
ROUTE_NODES = ROUTE_TARGETS
CAUSE_REASONS = PAUSE_REASONS
TOUCH_CLASSES = TOUCHES
FIX_WORDS = frozenset({"redacted", "not recorded"})
REREAD_TRIGGERS = frozenset({"mark", "count", "both"})  # what started a judge's one re-read (JUO-B9)
# the fixed words of the requirement, place and pair lines; the writer hands the gate the underscored word and the text
# shows it with spaces (an `engine text` is no fit: a unit named `none` would withhold the report, LRF-B7)
FIXED_WORDS = frozenset({"same", "different", "no_earlier_finding", "too_short", "withheld", "none", "not_recorded"})

# the rules of the remedy line and the fields they read (LRR-B1, LRR-B4), and the words of an analysis comment (LAR-B4)
RULE_IDS = frozenset({"loop_budget_blockers_differ", "retry_accounting_ids_differ", "command_limit_environment",
                      "cost_repeat_share_figure", "cost_retry_after_check_figure", "cost_judge_over_step_figure",
                      "cost_expensive_unblocked_figure", "cost_recurring_blocker_figure",
                      "cost_first_attempt_share_figure", "cost_quiet_judge_figure", "cost_first_try_check_fail_figure",
                      "route_rare_arm_share"})
RULE_FIELDS = frozenset({"loop_budget_used", "loop_budget_limit", "check_failed_id", "judge_blocked_id",
                         "command_limit_s", "command_last_finished_s",
                         "share", "usd_per_run", "runs", "arm_runs", "verdicts", "pass_rate", "judge_usd",
                         "judge_share", "monthly_usd", "visits", "monthly_saving_usd"})
ANALYSIS_CLASSES = frozenset({  # the classes of `analysis.CLASSES` (a test holds the two together)
    "prompt", "standard", "lessons", "limits", "model", "tools", "flow", "brief", "criterion", "check", "judge_model",
    "outcome", "weakening", "engine", "environment", "request"})
ANALYSIS_PLACES = frozenset({"engine", "environment", "request", "withheld"})


_BY_KEY: dict[str, frozenset[str]] = {
    "rule_id": RULE_IDS, "rule_field": RULE_FIELDS, "analysis_remedy_class": ANALYSIS_CLASSES,
    "analysis_place": ANALYSIS_PLACES,
    "kind": RECORD_KINDS, "record_kind": RECORD_KINDS, "executor": EXECUTORS, "executors": EXECUTORS,
    "judge_executor": EXECUTORS, "effort": EFFORT_WORDS, "efforts": EFFORT_WORDS, "error_kind": ERROR_KINDS,
    "infra_cause": INFRA_CAUSES, "result": CHECK_RESULTS, "verdict": VERDICTS, "route_target": ROUTE_TARGETS,
    "confidence_source": CONFIDENCE_SOURCES, "counter": COUNTERS, "reason": PAUSE_REASONS,
    "exit_reason": EXIT_REASONS, "error": ERROR_CLASSES | ERROR_KINDS, "class": CLASSES, "side": SIDES,
    "lens": LENSES, "writer": WRITERS, "review_category": REVIEW_CATEGORIES, "repeat_class": REPEAT_CLASSES,
    "pattern": frozenset({"runs", "requests", "machines", "threads_with", "threads_final", "share"}),
    "decision": DECISIONS, "decisions": DECISIONS, "operator_reason": OPERATOR_REASONS, "reason_word": OPERATOR_REASONS,
    "reasons": OPERATOR_REASONS, "status": STATUSES, "error_class": ERROR_CLASSES | ERROR_KINDS,
    "improvement_mode": frozenset({"dev", "stable"}),
    "workspace_mode": WORKSPACE_MODES, "setting_word": SETTING_WORDS,
    "caller": CALLERS, "ruling": GIVEN, "feedback": GIVEN, "touch": TOUCHES, "workspace": WORKSPACES,
    "next_gate": VERDICTS | {"none", "not recorded"}, "pause": PAUSE_REASONS, "reread_trigger": REREAD_TRIGGERS,
    "text_word": FIXED_WORDS, "path_word": FIXED_WORDS, "digest_word": FIXED_WORDS, "finding_comparison": FIXED_WORDS,
    "artifact_comparison": FIXED_WORDS, "marks_word": FIXED_WORDS, "files_word": FIXED_WORDS,
    "changed_word": FIXED_WORDS, "confidence_word": FIXED_WORDS,
    "status_from": STATUSES, "status_to": STATUSES, "mark": frozenset({"no_change", "unread"}),  # a pair line's parts
}


def closed(key: str) -> frozenset[str] | None:
    """The closed list of a record key or field name, or None when the key has none (its type's form alone applies)."""
    from tempergraph.improve import causes  # `causes` imports this module for its detail sets

    if key == "cause_code":
        return frozenset(causes.CAUSES)
    if key == "corroborated_by":  # ALN-B34: a repeat, a review repeat or a model-free finding of a cause code
        return CORROBORATED_BY | frozenset(f"finding:{c}" for c in causes.CAUSES)
    if key == "signal":
        return frozenset(causes.SIGNALS)
    if key in ("reason", "exit_reason", "pause"):  # a pause's reason may be the base of the cause it makes
        return EXIT_REASONS | frozenset(causes.CAUSES)
    return _BY_KEY.get(key)


def based(key: str, value: object) -> str | None:
    """The word a value of a `<word>:<detail>` key is checked as (`entered_from`, `counter`), or None when the
    value has no such shape; the detail is a unit or a capability, checked by the caller as an id."""
    if not isinstance(value, str):
        return None
    base = value.partition(":")[0]
    allowed = ENTERED_FROM if key == "entered_from" else COUNTERS if key == "counter" else None
    return base if allowed is not None and base in allowed else None


_MACHINE = frozenset({platform.system(), platform.machine(), "Linux", "Darwin", "Windows", "x86_64", "AMD64", "arm64",
                      "aarch64", "i386", "i686", "armv7l", "armv6l"} - {""})  # read once, when the engine loads


def machine_words() -> frozenset[str]:
    """The names of the operating system and the architecture that `platform` reported on this machine when the
    engine loaded, and the words it reports on the machines the engine runs on."""
    return _MACHINE


@cache
def tool_catalog() -> frozenset[str]:
    """Every tool name and capability the view catalog of a registered executor maps (`Capabilities.tool_map`); a name
    with a placeholder (`mcp__{server}__{tool}`) is a pattern, not a tool."""
    from tempergraph.executors.registry import default_registry

    reg = default_registry()
    out: set[str] = set()
    for name in reg.available():
        for cap, tools in reg.get(name).capabilities().tool_map.items():
            out.update(t for t in tools if "{" not in t)
            if not cap.endswith("*"):
                out.add(cap)
    return frozenset(out)


def detail_words(base: str) -> frozenset[str]:
    """The words the engine writes after the `:` of a cause whose detail is an `enum` (LRF-B9)."""
    return {
        "infra": INFRA_CAUSES, "slow_host": frozenset({"slow_host"}),
        "escalation": PAUSE_REASONS | {"unknown"},
        "finalizer_undelivered": frozenset({"skipped", "error", "invalid", "manual", "failed", "timed_out", "delivered",
                                            "unknown"}),
        "agent_decided": frozenset({"escalation", "approval", "input", "budget", "stopped", "breakpoint", "event_wait"}),
        "answer_overrode": frozenset({"environment", "check", "gap", "budget"}),
        "retry_passed_unchanged": PAUSE_REASONS,
        "tool_access": frozenset({"unclassified", "command", "outside_workspace", "inside_workspace", "undeclared_tool",
                                  "missing_at_start"}),
        "guard": frozenset({"discarded", *(r.removeprefix("guard:") for r in PAUSE_REASONS if r.startswith("guard:"))}),
        "review_repeat": REVIEW_CATEGORIES, "artifact_observation": ARTIFACT_CATEGORIES, "executor_error": ERROR_KINDS,
        "timeout": frozenset({"slow_host"}), "usage_limit": frozenset({"usage_limit"}),
    }.get(base, frozenset())
