"""The fields of the loop's reports (spec loop-report-fields, LRF-B1 to LRF-B8).

One closed list of types, what each type admits, and the table of every field by section. No type admits the free
text of a run (a request, a prompt, a step output, a judge's answer, a review remark), so no such field is declared.
This module imports nothing from `filing`.
"""

from __future__ import annotations

import math
import re
from collections.abc import Collection, Iterable, Mapping, Sequence
from typing import Any

TYPES = ("id", "enum", "number", "flag", "time", "version", "digest", "path", "model name", "tool name",
         "engine text", "package text")
PATH_MAX = 200  # LRF-B2: the most characters of a `path`

_WORD = re.compile(r"^[A-Za-z0-9_.:+\-]{1,64}$")
_VERSION = re.compile(r"^[0-9][A-Za-z0-9.+\-_]{0,63}$")
_DIGEST = re.compile(r"^[0-9A-Fa-f\-]{1,64}$")
_TIME = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(Z|\+00:00)?$")
_TEXT_TOKEN = re.compile(r"[A-Za-z0-9_.:+\-/]+")


def _id(value: Any, names: frozenset[str]) -> bool:
    """LRF-B3: a declared or recorded name in at most 64 characters; one `/` joins a thread or sub-workflow unit."""
    if not isinstance(value, str) or value not in names:
        return False
    parts = value.split("/")
    return len(parts) <= 2 and all(_WORD.match(p) for p in parts)


def _number(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, int | float):
        return math.isfinite(value)
    return False


def _fixed_words(value: Any, names: frozenset[str]) -> bool:
    """LRF-B7: fixed words with no value of the run inside; `names` holds the run's values."""
    if not isinstance(value, str) or not value.strip() or len(value) > 500 or "@" in value:
        return False
    if len(value.split()) > 12:  # a fixed phrase, not a sentence of a run
        return False
    return not any(tok in names for tok in _TEXT_TOKEN.findall(value))


_LAYOUT = re.compile(r"[\x00-\x1f\x7f`<>\[\]]")


def layout_safe(text: str) -> str:
    """LRRP-B1: a declared text as one line with no character that makes markup: every run of blanks and control
    characters one space, and a backtick, `<`, `>`, `[` or `]` written as `'`, `(`, `)`, `(` or `)`."""
    one = " ".join(re.sub(r"[\x00-\x1f\x7f]+", " ", text).split())
    return one.translate(str.maketrans("`<>[]", "'()()"))


_RUN = re.compile(r"[A-Za-z0-9]{20,}")
_PREFIXES = ("sk-", "ghp_", "xox", "AKIA", "eyJ")
_CREDENTIAL_TYPES = ("id", "enum", "model name", "tool name", "engine text", "package text", "path")


def credential_shaped(value: Any) -> bool:
    """LRG-B1: a run of 20 or more letters and digits with a letter and a digit in it, or a word that starts with
    `sk-`, `ghp_`, `xox`, `AKIA` or `eyJ`."""
    if not isinstance(value, str):
        return False
    if any(run.group().isalpha() is False and not run.group().isdigit() for run in _RUN.finditer(value)):
        return True
    return any(word.startswith(_PREFIXES) for word in value.split())


def admit(kind: str, value: Any, names: frozenset[str] = frozenset(),
          allowed: Collection[str] | None = None) -> Any | None:
    """The value as written when `kind` admits it, else None. `names` is what the run declares or records for an
    `id`, and the values of the run that fixed text must not hold. For `enum`, `model name` and `tool name` the value
    must also be a word of `allowed` when it is given (LRF-B4, LRF-B5, LRF-B22); None keeps the form alone. A `path`
    is admitted only as a value of `allowed` (the places a record holds) in at most 200 characters (LRF-B2), and a
    `package text` with `allowed` only as a declared text, with no 12-word or run-name rule (LRF-B7, LRF-B17). A value
    shaped like a credential is refused for the string types and for no other (LRG-B1, LRG-B3)."""
    if kind in _CREDENTIAL_TYPES and credential_shaped(value):
        return None
    if kind == "path":
        return value if isinstance(value, str) and 0 < len(value) <= PATH_MAX and allowed is not None \
            and value in allowed else None
    if kind == "package text" and allowed is not None:
        return value if isinstance(value, str) and value in allowed and len(value) <= 500 \
            and "@" not in value and _LAYOUT.search(value) is None else None
    if kind == "id":
        return value if _id(value, names) else None
    if kind == "tool name" and isinstance(value, str) and " " in value:  # LRC-B5: a declared command prefix
        if not all(_WORD.match(w) for w in value.split(" ")) or len(value) > 64 or allowed is None:
            return None
        return value if value in allowed else None
    if kind in ("enum", "model name", "tool name"):
        if not (isinstance(value, str) and _WORD.match(value)):
            return None
        return value if allowed is None or value in allowed else None
    if kind == "number":
        return value if _number(value) else None
    if kind == "flag":
        return value if isinstance(value, bool) or value in ("true", "false") else None
    if kind == "time":
        return value if isinstance(value, str) and _TIME.match(value) else None
    if kind == "version":
        return value if isinstance(value, str) and _VERSION.match(value) else None
    if kind == "digest":
        return value if isinstance(value, str) and _DIGEST.match(value) else None
    if kind in ("engine text", "package text"):
        return value if _fixed_words(value, names) else None
    return None


_ANSWERS = {
    "what_happened_label": "engine text", "cause_code": "enum", "cause_detail": "id", "class": "enum",
    "verdict": "enum", "where_label": "engine text", "unit": "id", "item": "id", "attempt": "number",
    "visit": "number", "requirement_label": "engine text", "criterion": "id", "conditions_label": "engine text",
    "engine_version": "version", "workflow_version": "version", "executor": "enum", "executor_cli": "version",
    "model": "model name", "cost_label": "engine text", "run_cost_usd": "number", "unit_cost_usd": "number",
    "answered_label": "engine text", "decision": "enum", "operator_reason": "enum", "feedback_given": "flag",
    "not_recorded": "engine text",
    # the requirement's declared text and the where's place (LRRP-B1 to B5)
    "criterion_text": "package text", "place_path": "path", "place_line": "number", "path_digest": "digest",
    "chars": "number", "text_word": "enum", "path_word": "enum", "digest_word": "enum",
}


def _table() -> dict[tuple[str, str], str]:
    t: dict[tuple[str, str], str] = {}

    def add(section: str, fields: Mapping[str, str]) -> None:
        for name, kind in fields.items():
            t[(section, name)] = kind

    add("title", {"workflow": "id", "cause_code": "enum", "cause_detail": "id", "prefix": "engine text",
                  "key_id": "id", "key_digest": "digest", "key_more": "number"})  # CID-B8
    add("labels", {"engine_label": "engine text", "declared_label": "package text", "side": "enum"})
    add("summary", {"first_line": "engine text", "hidden_fingerprint": "digest", "hidden_cause_key": "digest",
                    "cause_code": "enum", "cause_detail": "id", "class": "enum", "side": "enum", "lens": "enum",
                    "writer": "enum", "workflow": "id", "unit": "id", "review_category": "enum", "parent": "id", "child": "id",
                    "regression_of": "number", "related_issue": "number", "text": "engine text",
                    "related_proposal": "digest", "related_source": "enum", "related_field": "enum",
                    "related_unread": "enum",  # PBD-B7, PBD-B14: a candidate's source kind, its shared fields, an unread source
                    "follower_count": "number", "key_id": "id", "key_digest": "digest", **_ANSWERS})  # OEV-B8: a following finding's cause, unit and count
    add("environment", {"engine_version": "version", "loop_engine_version": "version", "workflow_version": "version",
                        "parent_version": "version", "executors": "enum", "executor_cli": "version",
                        "models": "model name", "aliases": "id", "efforts": "enum", "judge_executor": "enum",
                        "improvement_mode": "enum", "python": "version", "os": "enum", "os_release": "version",
                        "arch": "enum",
                        # the conditions of a finding (LRC-B1 to LRC-B5)
                        "setting_key": "id", "setting_number": "number", "setting_flag": "flag",
                        "setting_word": "enum", "setting_left_out": "number", "workspace_mode": "enum",
                        "command_prefix": "tool name"})
    add("run", {"thread": "id", "started": "time", "exit_code": "number", "exit_reason": "enum",
                "fact_pause": "enum", "fact_unit": "id", "fact_decision": "enum", "fact_operator_reason": "enum",
                "fact_caller": "enum", "fact_ruling": "enum", "fact_feedback": "enum", "fact_touch": "enum",
                "fact_workspace": "enum", "fact_next_gate": "enum",
                "run_cost_usd": "number", "run_cost_word": "enum", "unit_cost_usd": "number", "attempt_unit": "id", "attempt_count": "number",
                "request_digest": "digest", "rerun_of": "id", "machine": "id", "no_run_record": "engine text",
                # the facts of a command ended at its limit (LRC-B4, LRC-B5)
                "command_limit_s": "number", "command_ran_s": "number", "command_last_finished_s": "number",
                "command_waited_s": "number", "command_turn_held": "flag",
                # the loop budget, the ids a check failed apart from the ids a judgement blocked, and the other
                # causes of the same pause (LRR-B4, LRC-B14)
                "loop_budget_used": "number", "loop_budget_limit": "number", "check_failed_id": "id",
                "judge_blocked_id": "id", "other_cause_key": "digest"})
    add("steps", {"thread": "id", "workflow": "id", "unit": "id", "session": "id", "text": "engine text",
                 "fingerprint": "digest"})  # the finding the named local-report command reads (LFR-B9)
    add("run log", {"left_out": "number", "record_kind": "enum", "unit": "id", "item": "id", "attempt": "number",
                    "visit": "number", "criterion": "id", "status": "enum", "verdict": "enum", "session": "id",
                    "tool": "tool name", "model": "model name", "cost_usd": "number", "text": "engine text"})
    add("evidence", {"unit": "id", "count": "number", "fingerprint": "digest", "repeat_class": "enum",
                     "signal": "enum", "signal_count": "number", "failed": "id", "error_class": "enum",
                     "session": "id", "changed_read": "number", "changed_total": "number", "prior_overlap": "number",
                     "pattern": "enum", "pattern_count": "number",
                     # one line for each pair of consecutive judgements (LFF-B14 to LFF-B21)
                     "from_attempt": "number", "from_visit": "number", "to_attempt": "number", "to_visit": "number",
                     "finding_comparison": "enum", "artifact_comparison": "enum", "marks_word": "enum",
                     "files_word": "enum", "changed_word": "enum", "confidence_word": "enum", "digest_word": "enum",
                     "finding_digest": "digest", "path_digest": "digest", "criterion": "id", "status_from": "enum",
                     "status_to": "enum", "files": "number", "mark": "enum", "defect_in": "id", "confidence": "number",
                     # the sizes of the inputs and the rate rows by workflow version (LRC-B6 to LRC-B10)
                     "input_key": "id", "input_chars": "number", "over_limit": "number", "over_count": "number",
                     "refused_count": "number", "kept_whole_count": "number", "rate_workflow_version": "version",
                     "rate_occurrences": "number", "rate_denominator": "number", "rate_runs": "number",
                     "rate_engine_version": "version", "rate_first": "time", "rate_last": "time",
                     "rate_counted": "enum",
                     # a cost rule's figures, the runs that kept a category, what corroborated it (LCR-B5, ALN-B34)
                     "figure": "enum", "figure_arm": "id", "figure_value": "number", "run": "id",
                     "corroborated_by": "enum"})
    add("what was answered", {"unit": "id", "decision": "enum", "reason": "enum", "criterion": "id",
                              "count": "number", "items": "number", "wait_s_median": "number", "from_unit": "id",
                              "runs": "number", "text": "engine text"})
    add("fingerprint", {"fingerprint": "digest", "cause_key": "digest"})
    add("remedy", {"remedy": "engine text", "closing": "engine text", "rule_id": "enum", "rule_field": "enum"})
    add("comment", {"first_line": "engine text", "marker": "digest", "cause_code": "enum", "cause_detail": "id",
                    "unit": "id", "analysis_remedy_class": "enum", "analysis_place": "enum",
                    "analysis_confidence": "number", "analysis_share": "number", "analysis_id": "digest",
                    "follower_count": "number", "key_id": "id", "key_digest": "digest", **_ANSWERS})
    return t


FIELDS: dict[tuple[str, str], str] = _table()


def first_undeclared(report: Mapping[str, Iterable[str]] | Sequence[tuple[str, Iterable[str]]]) \
        -> tuple[str, str] | None:
    """LRF-B8: the first `(field, section)` of a report, in report order, that FIELDS does not declare in that
    section; None when every field is declared."""
    items = report.items() if isinstance(report, Mapping) else report
    for section, names in items:
        for name in names:
            if (section, name) not in FIELDS:
                return name, section
    return None
