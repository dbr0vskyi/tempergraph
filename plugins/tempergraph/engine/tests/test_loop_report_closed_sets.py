"""Closed sets for the `enum`, `model name` and `tool name` fields of a loop report (LRF-B4, LRF-B5, LRF-B22, LRF-AC9)."""

from __future__ import annotations

import dataclasses
import platform
import re
from typing import Any, get_args

import pytest

from tempergraph.constants import EXECUTOR_NAMES
from tempergraph.contracts import EFFORTS, ErrorKind, InfraCause, Verdict
from tempergraph.improve import (
    causes,
    child,
    filing,
    issue_context,
    pause_facts,
    prebinding,
    report_fields,
    report_sets,
)
from tempergraph.improve.filing import Decision

from .fixtures.workflows import two_step
from .test_loop_report_fields import FACTS, _candidate, _records, friction_finding

C = "zq9canary"  # one word of the safe alphabet that no closed list holds and no declaration names
TYPED = ("enum", "model name", "tool name")
Case = dict[str, Any]


TICKET_SETTINGS = {k: v for k, v in child.declared_names(two_step()).items()
                   if k in ("settings", "setting_defaults", "setting_choices", "prefixes")}  # as the loop child's ticket


def _fields(kind: str) -> list[tuple[str, str]]:
    return [k for k, v in report_fields.FIELDS.items() if v == kind]


def _at(**kw: Any) -> dict[str, Any]:
    return {"unit": "draft", **kw}


# One case for each place a canary can sit; `fields` names the (section, field) pairs that it puts to the test.
CASES: dict[str, Case] = {
    "executor": {"rec": [_at(kind="agent_run", executor=C, ok=True)], "fields": ["environment.executors", "run log.record_kind"]},
    "effort": {"rec": [_at(kind="agent_run", effort=C, ok=True)], "fields": ["environment.efforts"]},
    "judge_executor": {"cand": {"judge_executor": C}, "fields": ["environment.judge_executor"]},
    "mode": {"cand": {"mode": C}, "fields": ["environment.improvement_mode"]},
    "os": {"system": C, "fields": ["environment.os"]},
    "arch": {"machine": C, "fields": ["environment.arch"]},
    "exit_reason": {"rec": [{"kind": "run_exit", "exit_code": 0, "reason": C}], "fields": ["run.exit_reason"]},
    "pause_reason": {"rec": [_at(kind="pause", pause_kind="escalation", reason=C),
                             {"kind": "run_exit", "exit_code": 3, "reason": "escalation"}],
                     "fields": ["run.exit_reason"]},
    "fact_pause": {"facts": {"reason": C}, "fields": ["run.facts", "run.fact_pause"]},
    "fact_decision": {"facts": {"decision": C}, "fields": ["run.facts", "run.fact_decision", "summary.decision"]},
    "fact_operator": {"facts": {"operator_reason": C},
                      "fields": ["run.facts", "run.fact_operator_reason", "summary.operator_reason"]},
    "fact_caller": {"facts": {"caller": C}, "fields": ["run.facts", "run.fact_caller"]},
    "fact_ruling": {"facts": {"ruling": C}, "fields": ["run.facts", "run.fact_ruling"]},
    "fact_feedback": {"facts": {"feedback": C}, "fields": ["run.facts", "run.fact_feedback"]},
    "fact_touch": {"facts": {"touch": C}, "fields": ["run.facts", "run.fact_touch"]},
    "fact_workspace": {"facts": {"workspace": C}, "fields": ["run.facts", "run.fact_workspace"]},
    "fact_next_gate": {"facts": {"next_gate": C}, "fields": ["run.facts", "run.fact_next_gate"]},
    "record_kind": {"rec": [_at(kind=C)], "fields": ["run log.record_kind"]},
    "error_kind": {"rec": [_at(kind="agent_run", error_kind=C)], "fields": ["run log.record_kind"]},
    "infra_cause": {"rec": [_at(kind="agent_run", infra_cause=C)], "fields": ["run log.record_kind"]},
    "result": {"rec": [_at(kind="check", result=C)], "fields": ["run log.record_kind"]},
    "verdict": {"rec": [_at(kind="gate", verdict=C)], "fields": ["summary.verdict", "run log.verdict"]},
    "route_target": {"rec": [_at(kind="gate", verdict="BACK", route_target=C)], "fields": ["run log.record_kind"]},
    "confidence_source": {"rec": [_at(kind="judgement", confidence_source=C)], "fields": ["run log.record_kind"]},
    "cause": {"rec": [_at(kind="budget", cause=C)], "fields": ["run log.record_kind"]},
    "counter": {"rec": [_at(kind="budget", counter=C)], "fields": ["run log.record_kind"]},
    "reason": {"rec": [_at(kind="pause", reason=C)], "fields": ["run log.record_kind"]},
    "error": {"rec": [_at(kind="engine_error", error=C)], "fields": ["evidence.error_class"]},
    "entered_from": {"rec": [_at(kind="unit_entered", entered_from=f"{C}:draft")], "fields": ["run log.record_kind"]},
    "class": {"finding": {"class": C}, "fields": ["summary.class", "summary.class"]},
    "side": {"finding": {"side": C}, "fields": ["labels.side", "summary.side"]},
    "lens": {"cand": {"lens": C}, "fields": ["summary.lens"]},
    "review_category": {"finding": {"review": f"review:{C}"}, "cand": {"review_categories": frozenset({C})},
                        "fields": ["summary.review_category"]},
    "writer": {"finding": {"writer": C}, "cand": {"lens": "defect"}, "fields": ["summary.writer"]},  # PPD-B26
    "figure": {"finding": {"figures": {C: 1, "share": 0.5}}, "fields": ["evidence.figure"]},  # LCR-B5
    "corroborated_by": {"finding": {"corroborated_by": C}, "fields": ["evidence.corroborated_by"]},  # ALN-B34
    "repeat_class": {"finding": {"repeat_class": C, "signals": {"repeated": 1}}, "fields": ["evidence.repeat_class"]},
    "signal": {"finding": {"repeat_class": "polish", "signals": {C: 2}}, "fields": ["evidence.signal"]},
    "error_class": {"code": "engine_error", "finding": {"errors": [C]}, "fields": ["evidence.error_class"]},
    "decision_count": {"code": "answer_overrode:check", "finding": {"decisions": {C: 1}, "reasons": {C: 1}},
                       "fields": ["what was answered.decision", "what was answered.reason"]},
    "cause_detail_enum": {"code": f"infra:{C}", "fields": ["title.cause_detail", "summary.cause_detail"]},
    "cause_detail_tool": {"code": f"unknown_tool_name:{C}", "fields": ["title.cause_detail"]},
    "tool_of_a_line": {"rec": [_at(kind="agent_run", unknown_tools=[C])], "fields": ["run log.tool"]},
    "pattern": {"counts": {C: 2, "runs": 3}, "fields": ["evidence.pattern"]},
    "status": {"rec": [_at(kind="judgement", blockers=["c1"], statuses=[{"id": "c1", "status": C}])],
               "fields": ["run log.status"]},
    "model_of_an_agent_run": {"rec": [_at(kind="agent_run", model=C)], "fields": ["run log.model", "summary.model"]},
    "model_of_an_attempt": {"rec": [_at(kind="attempt_start", model=C)], "fields": ["environment.models"]},
    # the conditions of LRC-B1 to LRC-B5: a canary in the position of a closed word of a setting, the mode, a prefix
    # a real key of the ticket (`run.workspace`, a word of its closed list) whose value is the canary
    "setting_word": {"rec": [{"kind": "settings_resolved", "rows": [{"key": "run.workspace", "value": C, "layer": "flag"}]}],
                     "declared": TICKET_SETTINGS, "fields": ["environment.setting_word"]},
    "workspace_mode": {"rec": [{"kind": "workspace", "mode": C}], "fields": ["environment.workspace_mode"]},
    "command_prefix": {"rec": [_at(kind="pause", pause_kind="escalation", reason="command_killed",
                                   command_killed=[{"prefix": C, "limit_s": 5, "elapsed_s": 5.0}])],
                       "fields": ["environment.command_prefix"]},
}


def _texts(case: Case, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The title, labels, issue body and comment that the case's records build."""
    if "system" in case:
        monkeypatch.setattr(platform, "system", lambda: case["system"])
    if "machine" in case:
        monkeypatch.setattr(platform, "machine", lambda: case["machine"])
    code = case.get("code", "judge_blocked:c1")
    c = causes.cause_of(code)
    side = "executor:claude" if c.side == "executor" else c.side
    f = {**friction_finding(code, c.klass, side, workflow_version="2.0.1", failed=["c1"]), **case.get("finding", {})}
    records = [*_records()[:-1], *case.get("rec", []), _records()[-1]]
    cand = dataclasses.replace(_candidate(f, records=records, facts={**FACTS, **case.get("facts", {})}),
                               **case.get("cand", {}))
    if "declared" in case:  # what the run's ticket declares besides the finding's own names
        cand = dataclasses.replace(cand, declared={**cand.declared, **case["declared"]})
    d = Decision(action="file", reason="fault", candidate=cand, repo=filing.ENGINE_REPOSITORY, counts=case.get("counts", {}))
    return [filing.title(f), *filing._labels(f, cand.declared), filing.body(d), filing.comment_body([d])]


@pytest.mark.parametrize("name", sorted(CASES))
def test_lrf_ac9_a_canary_in_the_position_of_a_closed_field_is_in_no_report_and_the_report_is_built(
        name: str, monkeypatch: pytest.MonkeyPatch) -> None:  # LRF-AC9, AC 2
    texts = _texts(CASES[name], monkeypatch)
    body, comment = texts[-2], texts[-1]
    assert "## Summary" in body and "**Seen again**" in comment  # the report is still built
    for text in texts:
        assert C not in text, name


def test_lrf_ac9_every_enum_model_name_and_tool_name_field_of_the_table_is_put_to_the_test() -> None:  # LRF-AC9
    named = {f for case in CASES.values() for f in case["fields"]}
    owned = {f"{s}.{n}" for s, n in report_fields.FIELDS if report_fields.FIELDS[(s, n)] in TYPED}
    # the fields no canary of a record can reach are the engine's own words (a cause code, a label) or are put to the
    # test through the field that names them above
    own_words = {"title.cause_code", "summary.cause_code", "comment.cause_code", "summary.hidden_cause_key",
                 "comment.cause_detail", "summary.executor", "comment.executor", "summary.model", "comment.model",
                 "comment.class", "comment.verdict", "comment.decision", "comment.operator_reason", "summary.decision",
                 "run.facts"}
    # the rule line's id and field names are words of a closed table of the engine (`remedy_rules`), and the analysis
    # comment's class and place are built by `analysis_result.comment`, not by `filing.body`: no record of a loop
    # report reaches them, and `test_report_canary.py` (LRR-AC1, LAR-AC3) puts each to the test with a canary
    own_words |= {"remedy.rule_id", "remedy.rule_field", "comment.analysis_remedy_class", "comment.analysis_place"}
    # the fixed words of the requirement, place and pair lines: the engine's own words, closed by FIXED_WORDS
    fixed = {"summary.text_word", "comment.text_word", "summary.path_word", "comment.path_word",
             "summary.digest_word", "comment.digest_word", "evidence.finding_comparison",
             "evidence.artifact_comparison", "evidence.marks_word", "evidence.files_word", "evidence.changed_word",
             "evidence.confidence_word"}
    fixed |= {"evidence.digest_word"}
    own_words |= fixed
    # the word of what a rate's denominator counts is written by `improve/rates.py`; no record reaches it
    own_words |= {"evidence.rate_counted"}
    # the source kinds and shared field names of a candidate (PBD-B7, PBD-B14) are the engine's `prebinding` tuples, and
    # the word of a run's cost is `reported` or `estimated` (LRF-B15): no record of a run reaches any of them
    own_words |= {"summary.related_source", "summary.related_field", "summary.related_unread", "run.run_cost_word"}
    assert all(re.fullmatch(r"[a-z_]+", w) for w in (*prebinding.SOURCES, *prebinding.TIERS))
    for field in fixed:
        assert report_sets.closed(field.split(".")[1]) is report_sets.FIXED_WORDS, field
    # the statuses and marks of a pair line: the engine's own status words and mark words
    own_words |= {"evidence.status_from", "evidence.status_to", "evidence.mark"}
    assert report_sets.closed("status_from") is report_sets.closed("status_to") is report_sets.STATUSES
    assert report_sets.closed("mark") == {"no_change", "unread"}
    left = {f for f in owned - named - own_words}
    assert not left, sorted(left)


def test_lrf_ac9_a_word_its_closed_list_holds_is_written() -> None:  # LRF-AC9
    words = _fields("enum")
    assert words  # the table has enum fields
    records = [*_records()[:-1], _at(kind="agent_run", executor="claude", effort="high", ok=True),
               _at(kind="session_opened", model="claude-opus-4-5"), _at(kind="agent_run", unknown_tools=["Bash"]),
               _records()[-1]]
    env = issue_context.environment(records, ["draft"], "dev", "claude")
    assert env["executors"] == ["claude"] and env["efforts"] == ["high"] and "claude-opus-4-5" in env["models"]
    assert env["judge_executor"] == "claude" and env["improvement_mode"] == "dev"
    lines, _ = issue_context.log_lines(records, ["draft"])
    assert any("unknown_tools=Bash" in ln for ln in lines)
    assert any("verdict=RETRY" in ln for ln in lines)
    got = issue_context.answers(records, [friction_finding("judge_blocked:c1", "fault", "workflow")], ["draft"],
                                facts=FACTS, declared={"workflow": "demo", "units": ["draft"], "criteria": ["c1"]})
    assert "RETRY, RETRY, ESCALATE" in got["what_happened"] and "`retry`" in got["answered"]


@pytest.mark.parametrize("word", ["stopped_by_request", "workspace_refused", "attempt_cap", "cost_cap", "person"])
def test_lrf_ac9_an_exit_reason_the_engine_writes_is_shown_in_the_run_rows_and_the_log_line(word: str) -> None:
    recs = [{"kind": "run_started", "ts": "2026-11-24T10:00:00+00:00"},
            {"kind": "run_exit", "exit_code": 4, "reason": word}]  # `Drain` words of run/runner.py and run/nodes.py
    f = friction_finding("judge_blocked:c1", "fault", "workflow")
    assert issue_context.run_facts(recs, f, ["draft"])["exit_reason"] == word  # LRF-AC9, AC 2
    lines, _ = issue_context.log_lines(recs, ["draft"])
    assert any("run_exit" in ln.split() and f"reason={word}" in ln.split() for ln in lines), lines


@pytest.mark.parametrize("kind", sorted(report_sets.RECORD_KINDS - issue_context.REASON_KINDS))
@pytest.mark.parametrize("word", [C, "budget", "retry"])
def test_lrf_ac9_a_reason_of_a_record_that_the_engine_writes_none_on_is_in_no_log_line(kind: str, word: str) -> None:
    recs = [{"kind": "run_started", "ts": "t"}, _at(kind=kind, reason=word)]  # LRF-AC9: one safe word, any record kind
    lines, _ = issue_context.log_lines(recs, ["draft"])
    assert not any(f"reason={word}" in ln.split() for ln in lines), lines


def test_ord_ac1_the_outside_wait_record_is_a_known_kind_and_its_reason_is_in_no_log_line() -> None:  # ORD-AC1
    assert "outside_wait" in report_sets.RECORD_KINDS
    recs = [{"kind": "run_started", "ts": "t"}, _at(kind="outside_wait", state="asked", reason=C)]
    lines, _ = issue_context.log_lines(recs, ["draft"])
    assert not any(f"reason={C}" in ln.split() for ln in lines), lines


def test_lrf_ac9_a_reason_of_a_record_that_carries_one_is_checked_against_its_list() -> None:
    recs = [{"kind": "run_started", "ts": "t"}, _at(kind="pause", pause_kind="budget", reason="budget"),
            _at(kind="gate", reason=C)]
    lines, _ = issue_context.log_lines(recs, ["draft"])
    text = " ".join(lines)
    assert "reason=budget" in text and C not in text  # LRF-AC9


def test_lrf_ac9_a_model_that_a_session_opened_is_written_up_to_64_characters_and_no_other_model_is() -> None:
    recs = [{"kind": "run_started", "ts": "t"}, {"kind": "session_opened", "unit": "draft", "model": "m" * 64},
            {"kind": "session_opened", "unit": "draft", "model": "n" * 65},
            {"kind": "agent_run", "unit": "draft", "model": "other-model"},
            {"kind": "attempt_start", "unit": "draft", "model": "third-model"}]  # LRF-AC9
    assert issue_context.environment(recs, ["draft"])["models"] == ["m" * 64]
    lines, _ = issue_context.log_lines(recs, ["draft"])
    assert "other-model" not in " ".join(lines) and "third-model" not in " ".join(lines)


def test_lrf_ac9_a_tool_the_catalog_maps_or_a_unit_grants_is_written_and_an_unmapped_one_shows_the_fixed_word() -> None:
    assert {"Read", "Bash", "Grep"} <= report_sets.tool_catalog()
    recs = [{"kind": "run_started", "ts": "t"}, {"kind": "agent_run", "unit": "draft", "unknown_tools": ["Grep", C, "Granted"]}]
    lines, _ = issue_context.log_lines(recs, ["draft"], declared={"tools": ["Granted"], "units": ["draft"]})
    text = " ".join(lines)
    assert "Grep" in text and "Granted" in text and C not in text  # LRF-AC9
    f = friction_finding(f"unknown_tool_name:{C}", "fault", "executor:claude")
    assert filing._cause_shown(f["cause"], frozenset({C})) == "unknown_tool_name:redacted"
    assert filing._cause_shown("unknown_tool_name:Bash", frozenset()) == "unknown_tool_name:Bash"


class _Recorder:
    """A stand-in for the gate's collector that keeps the closed list each writer hands over with its value."""

    def __init__(self) -> None:
        self.lists: dict[tuple[str, str], list[Any]] = {}

    def emit(self, section: str, field: str, value: Any = None, *rest: Any, **kw: Any) -> None:
        allowed = kw.get("allowed", rest[-1] if rest else None)
        self.lists.setdefault((section, field), []).append(allowed)

    def scan(self, section: str, field: str, text: str) -> None:
        return None


def test_lrf_ac9_each_enum_model_name_and_tool_name_field_of_a_report_is_written_against_a_closed_list(
        monkeypatch: pytest.MonkeyPatch) -> None:  # LRF-AC9, AC 2
    f = friction_finding("judge_blocked:c1", "fault", "workflow", workflow_version="2.0.1", failed=["c1"])
    records = [*_records()[:-1], _at(kind="agent_run", executor="claude", effort="high", ok=True), _records()[-1]]
    cand = _candidate(f, records=records)
    d = Decision(action="file", reason="fault", candidate=cand, repo=filing.ENGINE_REPOSITORY, counts={})
    rec = _Recorder()
    filing.body(d, collector=rec)  # type: ignore[arg-type]
    for name in ("models", "executors", "efforts", "judge_executor", "improvement_mode", "os", "arch"):
        got = rec.lists.get(("environment", name))
        if got is None:
            continue
        assert all(a is not None for a in got), name  # the writer hands over a list, not the form alone
    assert "model-one" in rec.lists[("environment", "models")][0]
    assert C not in rec.lists[("environment", "models")][0]


def test_lrf_ac9_the_models_a_run_reported_are_the_names_of_its_session_opened_records() -> None:  # LRF-AC9
    recs = [{"kind": "run_started", "ts": "t"}, {"kind": "session_opened", "unit": "draft", "model": "model-two"},
            {"kind": "agent_run", "unit": "draft", "model": C}, {"kind": "attempt_start", "unit": "draft", "model": C},
            {"kind": "session_opened", "unit": "draft", "model": "m" * 65}]
    got = issue_context.reported_models(recs)
    assert "model-two" in got and C not in got
    assert issue_context.environment(recs, ["draft"])["models"] == ["model-two"]
    texts = _texts({"rec": [_at(kind="session_opened", model="model-two"), _at(kind="agent_run", model=C)]},
                   pytest.MonkeyPatch())
    assert "model-two" in texts[-2] and C not in " ".join(texts)


def test_lrf_ac9_a_tool_the_catalog_maps_is_written_in_a_report_and_one_it_does_not_is_not() -> None:  # LRF-AC9
    texts = _texts({"rec": [_at(kind="agent_run", unknown_tools=["Bash", C])]}, pytest.MonkeyPatch())
    assert "unknown_tools=Bash" in texts[-2] and C not in " ".join(texts)


def test_lrf_ac9_a_64_character_word_is_written_where_the_list_holds_it_and_a_65_character_one_is_not() -> None:
    word = "w" * 64
    assert report_fields.admit("enum", word, allowed=frozenset({word})) == word  # LRF-AC9
    assert report_fields.admit("enum", word + "x", allowed=frozenset({word + "x"})) is None
    assert report_fields.admit("enum", C, allowed=frozenset({"other"})) is None
    assert report_fields.admit("enum", C) == C  # no list given: the form alone
    assert report_fields.admit("model name", "m" * 65, allowed=frozenset({"m" * 65})) is None
    assert report_fields.admit("tool name", "Bash", allowed=report_sets.tool_catalog()) == "Bash"


def test_lrf_ac9_every_word_the_engine_writes_is_in_its_closed_list() -> None:  # LRF-AC9
    assert report_sets.closed("error_kind") >= {*get_args(ErrorKind), "member_changed_the_workspace", "no_decision"}
    assert {*get_args(ErrorKind)} <= set(report_sets.closed("error_kind"))
    assert {c.value for c in InfraCause} <= report_sets.closed("infra_cause")
    assert {v.value for v in Verdict} <= report_sets.closed("verdict")
    assert set(EFFORTS) <= report_sets.closed("effort")
    assert set(EXECUTOR_NAMES) <= report_sets.closed("executor")
    assert set(causes.CAUSES) <= report_sets.closed("cause_code")
    assert set(causes.SIGNALS) <= report_sets.closed("signal")
    assert {"fault", "infra", "designed"} == set(report_sets.closed("class"))
    assert {"engine", "workflow", "host", "executor:claude"} <= report_sets.closed("side")
    assert {"proceed", "retry", "back", "stop"} <= report_sets.closed("decision")
    assert {"PASS", "MAYBE", "FAIL"} <= report_sets.closed("result")
    assert {"run_started", "agent_run", "gate", "pause", "run_exit", "session_opened"} <= report_sets.closed("kind")
    assert {"unresolved_gap", "usage_limit", "-"} <= report_sets.closed("reason")
    assert {"avoidable", "undecided", "polish"} == set(report_sets.closed("repeat_class"))
    from tempergraph.improve import review

    assert set(review.CATALOG) == set(report_sets.closed("review_category"))
    assert set(pause_facts.OPERATOR_REASONS) <= report_sets.closed("operator_reason")
    assert set(pause_facts.TOUCH_ORDER) <= report_sets.closed("touch")
    assert platform.system() in report_sets.machine_words() and platform.machine() in report_sets.machine_words()
    assert report_sets.closed("no_such_key") is None


@pytest.mark.parametrize("word", ["block_repeat", "cannot_be_met"])
def test_lrf_ac9_a_pause_reason_of_the_h2e_pauses_is_written_as_it_is(word: str) -> None:  # LRF-AC9
    assert word in report_sets.PAUSE_REASONS and word in report_sets.closed("reason")
    recs = [{"kind": "run_started", "ts": "t"}, _at(kind="pause", pause_kind="escalation", reason=word),
            {"kind": "run_exit", "exit_code": 3, "reason": "escalation"}]
    lines, _ = issue_context.log_lines(recs, ["draft"])
    assert any(f"reason={word}" in ln.split() for ln in lines), lines


def test_lrf_ac9_every_cause_detail_the_engine_writes_is_in_its_detail_set() -> None:  # LRF-AC9
    enum_bases = [b for b, t in causes.DETAIL_TYPES.items() if t == "enum"]
    assert set(causes.DETAIL_WORDS) == set(enum_bases)
    for base in enum_bases:
        assert causes.DETAIL_WORDS[base], base
    assert {c.value for c in InfraCause} <= causes.DETAIL_WORDS["infra"]  # `infra:<session cause>`
    assert "slow_host" in causes.DETAIL_WORDS["timeout"]  # `timeout:slow_host`
    assert {"environment", "check", "gap", "budget"} <= causes.DETAIL_WORDS["answer_overrode"]
    assert {"request_ambiguous", "environment_fault"} <= causes.DETAIL_WORDS["review_repeat"]
    assert {"unclassified"} <= causes.DETAIL_WORDS["tool_access"]
    assert {"unknown"} <= causes.DETAIL_WORDS["executor_error"]


def test_lrf_ac9_the_error_kinds_of_the_council_are_error_kinds_of_the_type() -> None:  # LRF-AC9
    assert {"member_changed_the_workspace", "no_decision"} <= set(get_args(ErrorKind))


def test_lrf_ac9_report_sets_imports_none_of_the_report_modules() -> None:
    import importlib
    import inspect

    src = inspect.getsource(importlib.import_module("tempergraph.improve.report_sets"))
    for name in ("report_fields", "issue_context", "filing"):
        assert f"import {name}" not in src
