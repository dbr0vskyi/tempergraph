"""The table of report fields and its types (spec loop-report-fields, LRF)."""

from __future__ import annotations

import math

import pytest

from tempergraph.improve import report_fields

# Criteria carried by this file: LRF-AC1 (the tests named test_lrf_ac1_*), LRF-AC2 (test_lrf_ac2_*),
# LRF-AC4 (test_lrf_ac4_*).
SECTIONS = ("title", "labels", "summary", "environment", "run", "steps", "run log", "evidence",
            "what was answered", "fingerprint", "remedy", "comment")


def test_lrf_ac1_the_types_are_the_closed_list_of_twelve() -> None:  # LRF-AC1; LRF-B2 adds `path`
    assert report_fields.TYPES == ("id", "enum", "number", "flag", "time", "version", "digest", "path", "model name",
                                   "tool name", "engine text", "package text")


def test_lrf_ac1_every_field_has_a_section_and_one_type_of_the_list() -> None:
    assert report_fields.FIELDS
    for (section, name), kind in report_fields.FIELDS.items():
        assert section in SECTIONS, (section, name)
        assert isinstance(name, str) and name
        assert kind in report_fields.TYPES, (section, name, kind)
    assert {s for s, _ in report_fields.FIELDS} == set(SECTIONS)


def test_lrf_ac1_the_named_fields_have_the_types_of_lrf_b2() -> None:
    fields = report_fields.FIELDS
    assert fields[("summary", "unit")] == "id"
    assert fields[("environment", "engine_version")] == "version"
    assert fields[("run", "run_cost_usd")] == "number"
    assert fields[("summary", "first_line")] == "engine text"
    assert fields[("labels", "declared_label")] == "package text"
    assert fields[("labels", "engine_label")] == "engine text"


NEW_FIELDS = {  # the fields the conditions, sizes and rate blocks write (LRC-B1 to LRC-B10); one section, one type each
    ("environment", "setting_key"): "id", ("environment", "setting_number"): "number",
    ("environment", "setting_flag"): "flag", ("environment", "setting_word"): "enum",
    ("environment", "setting_left_out"): "number", ("environment", "workspace_mode"): "enum",
    ("environment", "command_prefix"): "tool name",
    ("run", "command_limit_s"): "number", ("run", "command_ran_s"): "number",
    ("run", "command_last_finished_s"): "number", ("run", "command_waited_s"): "number",
    ("run", "command_turn_held"): "flag",
    ("evidence", "input_key"): "id", ("evidence", "input_chars"): "number", ("evidence", "over_limit"): "number",
    ("evidence", "over_count"): "number", ("evidence", "refused_count"): "number",
    ("evidence", "kept_whole_count"): "number", ("evidence", "rate_workflow_version"): "version",
    ("evidence", "rate_occurrences"): "number", ("evidence", "rate_denominator"): "number",
    ("evidence", "rate_runs"): "number", ("evidence", "rate_engine_version"): "version",
    ("evidence", "rate_first"): "time", ("evidence", "rate_last"): "time", ("evidence", "rate_counted"): "enum",
    # the rule line, the facts it reads and the analysis comment (LRR-B1, LRR-B4, LAR-B4; AC 1, AC 4, AC 5)
    ("run", "loop_budget_used"): "number", ("run", "loop_budget_limit"): "number",
    ("run", "check_failed_id"): "id", ("run", "judge_blocked_id"): "id", ("run", "other_cause_key"): "digest",
    ("remedy", "rule_id"): "enum", ("remedy", "rule_field"): "enum",
    ("comment", "analysis_remedy_class"): "enum", ("comment", "analysis_place"): "enum",
    ("comment", "analysis_confidence"): "number", ("comment", "analysis_share"): "number",
    ("comment", "analysis_id"): "digest",
    ("steps", "fingerprint"): "digest",  # the command each report names for a finding's local report (LFR-B9, LRF-AC1)
}


def test_lrf_ac1_the_fields_of_the_conditions_sizes_and_rates_are_declared_with_one_type_each() -> None:
    # LRF-AC1, LRC-B1 to LRC-B10: the table admits the new fields; each has a section and one type of the list
    for key, kind in NEW_FIELDS.items():
        assert report_fields.FIELDS.get(key) == kind, key
        assert kind in report_fields.TYPES


def test_lrf_ac1_the_closed_lists_of_the_rule_line_and_the_analysis_comment() -> None:  # LRF-AC1, AC 1, AC 4
    from tempergraph.improve import analysis, remedy_rules, report_sets

    first_three = {"loop_budget_blockers_differ", "retry_accounting_ids_differ", "command_limit_environment"}
    assert report_sets.closed("rule_id") >= first_three
    assert report_sets.closed("rule_id") == frozenset(r.id for r in remedy_rules.RULES)  # LRR-B8: twelve rules
    assert report_sets.closed("rule_field") >= {
        "loop_budget_used", "loop_budget_limit", "check_failed_id", "judge_blocked_id", "command_limit_s",
        "command_last_finished_s"}
    assert report_sets.closed("rule_field") == frozenset(f for r in remedy_rules.RULES for f in r.fields)
    classes = report_sets.closed("analysis_remedy_class")
    assert classes == frozenset(analysis.CLASSES)  # the written-out list and the analysis's own stay together
    assert report_sets.closed("analysis_place") == frozenset({"engine", "environment", "request", "withheld"})


def test_lrf_ac1_no_field_holds_the_free_text_of_a_run() -> None:
    free = ("request", "prompt", "output", "answer", "judge_answer", "remark", "review_remark", "note", "feedback_text")
    for _section, name in report_fields.FIELDS:
        assert name not in free
    # no type fits free text: every type refuses a sentence of a run
    for kind in report_fields.TYPES:
        assert report_fields.admit(kind, "the model said hello to k4w7 and left", frozenset({"k4w7"})) is None


@pytest.mark.parametrize(("kind", "value", "names"), [
    ("enum", "RETRY", ()),
    ("enum", "x86_64", ()),
    ("model name", "claude-opus-4-5", ()),
    ("tool name", "Read", ()),
    ("version", "0.11.0", ()),
    ("number", 1.25, ()),
    ("flag", "true", ()),
    ("time", "2026-11-25T04:00:00", ()),
    ("digest", "ab12cd34", ()),
    ("id", "a" * 64, ("a" * 64,)),
    ("id", "cites-sources", ("cites-sources",)),
    ("id", "wf/unit-1", ("wf/unit-1",)),
    ("engine text", "Suggested remedy", ("draft",)),
    ("package text", "triage", ("draft",)),
])
def test_lrf_ac2_a_value_its_type_admits_is_written(kind: str, value: object, names: tuple[str, ...]) -> None:
    assert report_fields.admit(kind, value, frozenset(names)) == value


@pytest.mark.parametrize(("kind", "value", "names"), [
    ("id", "k4w7", ()),
    ("id", "k4w7", ("other",)),
    ("id", "a" * 65, ("a" * 65,)),
    ("id", "a/b/c", ("a/b/c",)),
    ("enum", "two words", ()),
    ("enum", "a" * 65, ()),
    ("model name", "claude@opus", ()),
    ("model name", "m" * 65, ()),
    ("tool name", "t" * 65, ()),
    ("version", "1.0 beta", ()),
    ("version", "v1.0", ()),
    ("number", math.inf, ()),
    ("number", math.nan, ()),
    ("number", True, ()),
    ("flag", "yes", ()),
    ("time", "yesterday at noon", ()),
    ("digest", "ab12cdg", ()),
    ("engine text", "Cause draft failed", ("draft",)),
    ("package text", "label k4w7", ("k4w7",)),
])
def test_lrf_ac2_a_value_its_type_does_not_admit_is_refused(kind: str, value: object, names: tuple[str, ...]) -> None:
    assert report_fields.admit(kind, value, frozenset(names)) is None


def test_lrf_ac2_an_unknown_type_admits_nothing() -> None:  # LRF-AC2
    assert report_fields.admit("free text", "hello") is None


def test_lrf_ac4_a_report_of_declared_fields_has_no_undeclared_field() -> None:  # LRF-AC4
    report = {"summary": ["first_line", "cause_code", "unit"], "environment": ["engine_version"],
              "run": ["thread", "run_cost_usd"], "remedy": ["remedy"]}
    assert report_fields.first_undeclared(report) is None


def test_lrf_ac4_the_first_undeclared_field_is_named_with_its_section() -> None:
    report = {"summary": ["first_line", "judge_answer", "other"], "environment": ["engine_version"]}
    assert report_fields.first_undeclared(report) == ("judge_answer", "summary")


def test_lrf_ac4_a_declared_field_under_another_heading_is_undeclared_there() -> None:
    assert ("run", "thread") in report_fields.FIELDS
    assert ("environment", "thread") not in report_fields.FIELDS
    report = {"summary": ["unit"], "environment": ["engine_version", "thread"]}
    assert report_fields.first_undeclared(report) == ("thread", "environment")


# ---- phase 3: an undeclared field builds no report (LRF-B8, LRF-AC4, LFS-B17) ----

from datetime import UTC, datetime  # noqa: E402
from pathlib import Path  # noqa: E402
from typing import Any  # noqa: E402

from tempergraph.improve import child, filing  # noqa: E402
from tempergraph.improve.codehost import MemoryCodeHost  # noqa: E402

from .test_filing import NOW, friction  # noqa: E402
from .test_loop_child import friction_ticket, judge_says, loop_rows  # noqa: E402

REPO = "team/notes"


def _undeclared(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [r for r in results if r.get("op") == "undeclared_field"]


def _run(tmp_path: Path, host: MemoryCodeHost, *, dry_run: bool) -> list[dict[str, Any]]:
    d = filing.decide(friction(), [], REPO)
    drafts = filing.Drafts(tmp_path / "run", "stem") if dry_run else None
    return filing.file([d], host, filing.Outbox.at(tmp_path / "s"), dry_run=dry_run, now=NOW, drafts=drafts,
                       home=tmp_path / "home")


@pytest.mark.parametrize("dry_run", [False, True])
def test_lrf_ac4_a_report_of_declared_fields_is_filed_and_writes_no_undeclared_record(
        tmp_path: Path, dry_run: bool) -> None:  # LRF-AC4
    host = MemoryCodeHost(clock=lambda: NOW)
    results = _run(tmp_path, host, dry_run=dry_run)
    assert not _undeclared(results)
    assert [r["op"] for r in results] == ["would_file" if dry_run else "filed"]


@pytest.mark.parametrize("dry_run", [False, True])
@pytest.mark.parametrize("how", ["removed", "moved"])
def test_lrf_ac4_an_undeclared_field_builds_no_report(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, dry_run: bool, how: str) -> None:  # LRF-AC4, LFS-AC17, AC 1
    monkeypatch.delitem(report_fields.FIELDS, ("summary", "lens"))
    if how == "moved":
        monkeypatch.setitem(report_fields.FIELDS, ("run", "lens"), "enum")  # declared, but under another heading
    host = MemoryCodeHost(clock=lambda: NOW)
    results = _run(tmp_path, host, dry_run=dry_run)
    (rec,) = _undeclared(results)
    assert [r["op"] for r in results] == ["undeclared_field"]
    assert rec["field"] == "lens" and rec["section"] == "summary" and rec["fingerprint"]
    assert set(rec) == {"op", "field", "section", "fingerprint"}  # no text of the report
    assert not host.issues and not host.comments
    assert not filing.Outbox.at(tmp_path / "s").entries()
    assert not list((tmp_path / "run").rglob("*.json"))  # no draft


def test_lrf_ac4_a_comment_with_an_undeclared_field_builds_no_comment(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # LRF-AC4
    host = MemoryCodeHost(clock=lambda: NOW)
    first = _run(tmp_path, host, dry_run=False)
    assert [r["op"] for r in first] == ["filed"]
    monkeypatch.delitem(report_fields.FIELDS, ("comment", "marker"))
    again = _run(tmp_path, host, dry_run=False)
    assert [r["op"] for r in again] == ["undeclared_field"] and again[0]["section"] == "comment"
    assert len(host.issues) == 1 and not host.comments


def test_lrf_ac4_two_undeclared_fields_name_the_first_in_report_order(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # LRF-AC4
    monkeypatch.delitem(report_fields.FIELDS, ("summary", "lens"))
    monkeypatch.delitem(report_fields.FIELDS, ("summary", "side"))
    (rec,) = _undeclared(_run(tmp_path, MemoryCodeHost(clock=lambda: NOW), dry_run=False))
    assert (rec["field"], rec["section"]) == ("side", "summary")


# ---- phase 5: six questions in every body and comment (LRF-B10 to LRF-B19, LRF-AC6, LRF-AC7) ----

from tempergraph import constants  # noqa: E402
from tempergraph.improve import causes  # noqa: E402
from tempergraph.improve.filing import Candidate, Decision, Outbox  # noqa: E402

from .test_filing import declared_names  # noqa: E402

QUESTIONS = ("What happened", "Where", "Against which requirement", "Under which conditions", "What it cost",
             "What answered it")
NR = "not recorded"


def _records(unit: str = "draft") -> list[dict[str, Any]]:
    """A segment of one unit: three gates, a check naming an item, sessions with executor, CLI, model and cost."""
    base = {"unit": unit}
    return [
        {"kind": "run_started", "ts": "2026-11-24T10:00:00+00:00", "engine_version": "1.4.0",
         "workflow_version": "2.0.1"},
        {"kind": "attempt_start", **base, "attempt": 3, "visit": 1, "alias": "fast"},
        {"kind": "session_opened", **base, "model": "model-one", "session_key": f"{unit}.1"},
        {"kind": "agent_run", **base, "executor": "claude", "cli_version": "3.2.0", "session_key": f"{unit}.1",
         "usage": {"reported_cost_usd": 0.4}},
        {"kind": "check", **base, "item": "item-4", "attempt": 3, "visit": 1, "result": "FAIL", "failed": ["c1"]},
        {"kind": "judgement", **base, "attempt": 3, "visit": 1, "blockers": ["c1"],
         "statuses": [{"id": "c1", "status": "UNMET"}]},
        {"kind": "gate", **base, "verdict": "RETRY"}, {"kind": "gate", **base, "verdict": "RETRY"},
        {"kind": "gate", **base, "verdict": "ESCALATE"},
        {"kind": "run_exit", "exit_code": 3, "cost_so_far": 1.25, "ts": "2026-11-24T10:30:00+00:00"},
    ]


FACTS = {"reason": "escalate", "decision": "retry", "operator_reason": "judge_error", "feedback": "given"}


def _finding_for(code: str, **kw: Any) -> dict[str, Any]:
    c = causes.cause_of(code)
    side = "executor:claude" if c.side == "executor" else c.side
    return friction_finding(code, c.klass, side, **{"workflow_version": "2.0.1", **kw})


def friction_finding(code: str, klass: str, side: str, **kw: Any) -> dict[str, Any]:
    from .test_filing import finding

    return finding(cause=code, **{"class": klass}, side=side, **kw)


def _candidate(f: dict[str, Any], *, lens: str = "friction", records: list[dict[str, Any]] | None = None,
               facts: dict[str, str] | None = None) -> Candidate:
    return Candidate(finding=f, lens=lens, confidence=0.9, attributed=True, calibrated=True, request_digest="r1",
                     records=_records() if records is None else records, facts=FACTS if facts is None else facts,
                     declared=declared_names(f), threads_final=10)


def _six(lines: list[str]) -> list[str]:
    assert len(lines) == 6, lines
    for q, line in zip(QUESTIONS, lines, strict=True):
        assert line.startswith(f"**{q}**: "), (q, line)
        answer = line.split(": ", 1)[1].strip()
        assert answer and answer not in ("0", "[]", "{}", "none"), line
    return lines


def _issue_six(body: str) -> list[str]:
    summary = body.split("## Summary\n", 1)[1].split("\n## ", 1)[0].rstrip("\n").splitlines()
    return _six(summary[-6:])


def _comment_six(body: str) -> list[str]:
    lines = body.splitlines()
    at = next(i for i, ln in enumerate(lines) if ln.startswith("**Seen again**"))
    assert lines[at + 1].startswith("Sightings: "), lines[at:at + 10]  # SAC-B1: the count follows the sentence
    assert lines[at + 8 : at + 10] == ["", "## Environment"], lines[at:at + 11]
    return _six(lines[at + 2 : at + 8])


def _history(code: str, f: dict[str, Any]) -> list[dict[str, Any]]:
    return [{**f, "thread": f"demo/T-{n}", "request_digest": f"r{n}", "machine": f"m{n}"} for n in (2, 3, 4)]


def _file_twice(tmp_path: Path, cand: Candidate, hist: list[dict[str, Any]]) -> tuple[str, str] | None:
    """The issue body and the "seen again" comment of a candidate that files, or None when it does not file."""
    d = filing.decide(cand, hist, REPO, now=NOW)
    if d.action != "file":
        return None
    host = MemoryCodeHost(clock=lambda: NOW)
    box = Outbox.at(tmp_path)
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["filed"]
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["commented"]
    return host.issues[0]["body"], host.comments[0]["body"]


def test_lrf_ac6_the_answers_come_from_the_fixtures_records(tmp_path: Path) -> None:  # LRF-AC6
    f = _finding_for("judge_blocked:c1", failed=[])
    got = _file_twice(tmp_path, _candidate(f), [])
    assert got is not None
    issue, comment = _issue_six(got[0]), _comment_six(got[1])
    assert issue == comment
    happened, where, req, cond, cost, answered = issue
    assert "judge_blocked:c1" in happened and "fault" in happened and "RETRY, RETRY, ESCALATE" in happened
    # LRF-B3: the item is a name only the run's records hold, so the item part reads `not recorded`
    assert "`draft`" in where and "item-4" not in where and f"item {NR}" in where
    assert "attempt 3" in where and "visit 1" in where
    assert "`c1`" in req
    for word in ("1.4.0", "2.0.1", "claude", "3.2.0", "model-one"):
        assert word in cond
    assert "1.25" in cost and "0.4" in cost
    assert "retry" in answered and "judge_error" in answered and "feedback given" in answered


def test_lrf_ac6_a_missing_fact_reads_not_recorded_never_zero(tmp_path: Path) -> None:  # LRF-AC6
    f = _finding_for("judge_blocked:c1", failed=[], workflow_version="")
    bare =[{"kind": "run_started", "ts": "2026-11-24T10:00:00+00:00"}]
    got = _file_twice(tmp_path, _candidate(f, records=bare, facts={}), [])
    assert got is not None
    happened, where, req, cond, cost, answered = _issue_six(got[0])
    assert "judge_blocked:c1" in happened and f"verdicts {NR}" in happened
    assert NR in where and "item-4" not in where
    assert "`c1`" in req
    assert cond.count(NR) == 5  # engine, workflow, executor with CLI, model
    assert cost.count(NR) == 2
    assert answered.count(NR) == 3  # the decision, the reason and the feedback
    assert _comment_six(got[1]) == _issue_six(got[0])


def test_lrf_ac6_a_decision_without_an_operator_reason_says_not_given(tmp_path: Path) -> None:  # LRF-AC6
    f = _finding_for("judge_blocked:c1", failed=[])
    facts = {**FACTS, "operator_reason": "not given", "feedback": "not given"}
    got = _file_twice(tmp_path, _candidate(f, facts=facts), [])
    assert got is not None
    answered = _issue_six(got[0])[5]
    assert "retry" in answered and "not given" in answered and "feedback not given" in answered


def test_lrf_ac6_a_segment_with_no_pause_reads_not_recorded_for_what_answered_it(tmp_path: Path) -> None:  # LRF-AC6
    f = _finding_for("judge_blocked:c1", failed=[])
    unanswered = {"decision": NR, "operator_reason": "not given", "feedback": NR, "reason": NR}
    got = _file_twice(tmp_path, _candidate(f, facts=unanswered), [])
    assert got is not None
    assert _issue_six(got[0])[5].count(NR) == 3


def test_lrf_ac6_every_cause_that_files_leaves_six_lines_in_issue_and_comment(tmp_path: Path) -> None:  # LRF-AC6, AC 3
    filed_codes: list[str] = []
    cases = [(code, "friction") for code in causes.CAUSES] + [("infra:session_died", "friction"),
                                                              ("outcome_unmet", "outcome"),
                                                              ("outcome_escape", "outcome")]
    for code, lens in cases:
        f = _finding_for(code, failed=["c1"])
        cand = _candidate(f, lens=lens)
        got = _file_twice(tmp_path / code.replace(":", "_"), cand, _history(code, f))
        if got is None:
            continue
        filed_codes.append(code)
        assert _issue_six(got[0])[0].startswith(f"**What happened**: cause `{filing._cause_shown(code, _names(f))}`"), code
        assert _comment_six(got[1]), code
        for text in got:
            assert "**Seen again**" in text or "## Summary" in text
    for need in ("judge_blocked", "check_fail", "retry_burst", "engine_error", "outcome_unmet", "outcome_escape",
                 "infra:session_died"):
        assert need in filed_codes, need
    assert len(filed_codes) >= 10


def _names(f: dict[str, Any]) -> frozenset[str]:
    from tempergraph.improve import issue_context

    return issue_context.names_of([], declared_names(f), findings=[f])


def test_lrf_ac6_a_cause_of_the_runs_exit_reads_not_recorded_for_verdicts_item_attempt_and_visit(
        tmp_path: Path) -> None:  # LRF-AC6
    f = _finding_for("retries_spent", unit="", failed=[])
    got = _file_twice(tmp_path, _candidate(f, lens="outcome"), _history("retries_spent", f))
    assert got is not None
    happened, where, *_ = _issue_six(got[0])
    assert "retries_spent" in happened and f"verdicts {NR}" in happened
    assert where.split(": ", 1)[1] == NR
    assert _comment_six(got[1])[:2] == [happened, where]


def test_lrf_ac6_more_than_20_verdicts_show_the_latest_20_in_log_order(tmp_path: Path) -> None:  # LRF-AC6
    verdicts = [("RETRY" if n % 2 else "BACK") for n in range(25)]
    records = [*_records()[:6], *({"kind": "gate", "unit": "draft", "verdict": v} for v in verdicts)]
    f = _finding_for("judge_blocked:c1", failed=[])
    got = _file_twice(tmp_path, _candidate(f, records=records), [])
    assert got is not None
    happened = _issue_six(got[0])[0]
    assert ", ".join(verdicts[-20:]) in happened and ", ".join(verdicts[-21:]) not in happened


def test_lrf_ac7_a_cause_code_with_no_entry_is_a_fault_of_the_engine_and_is_filed(tmp_path: Path) -> None:  # LRF-AC7, AC 4
    code = "never_seen_code:abc"
    assert code.split(":")[0] not in causes.CAUSES
    got_class = causes.cause_of(code)
    assert (got_class.klass, got_class.side) == ("fault", "engine")
    f = _finding_for(code, failed=["c1"])
    cand = _candidate(f, facts={})
    d = filing.decide(cand, [], REPO)
    assert d.action == "file" and d.repo == filing.ENGINE_REPOSITORY
    got = _file_twice(tmp_path, cand, [])
    assert got is not None
    happened, where, req, cond, cost, answered = _issue_six(got[0])
    assert "never_seen_code:redacted" in happened and "fault" in happened and "abc" not in got[0]
    assert "RETRY, RETRY, ESCALATE" in happened and "item-4" not in where and f"item {NR}" in where
    assert "model-one" in cond and "1.25" in cost
    assert answered.count(NR) == 3
    assert _comment_six(got[1]) == _issue_six(got[0])


def test_lrf_ac7_a_unit_no_record_names_still_builds_a_report_of_not_recorded() -> None:  # LRF-AC7
    f = friction_finding("never_seen_code", "fault", "engine", unit="ghost", failed=[], workflow_version="")
    cand = _candidate(f, records=[], facts={})
    d = Decision(action="file", reason="fault", candidate=cand, repo=filing.ENGINE_REPOSITORY)
    for text, six in ((filing.body(d), _issue_six), (filing.comment_body([d]), _comment_six)):
        happened, where, req, cond, cost, answered = six(text)
        assert happened.startswith("**What happened**: cause `never_seen_code`") and f"verdicts {NR}" in happened
        for line in (where, req, cost, answered):
            assert NR in line
        assert cost.count(NR) == 2 and answered.count(NR) == 3
        assert cond.count(NR) == 5


def test_lrf_ac6_the_engine_version_is_the_runs_never_the_loops(tmp_path: Path) -> None:  # LRF-AC6
    f = _finding_for("judge_blocked:c1", failed=[], workflow_version="")
    got = _file_twice(tmp_path, _candidate(f, records=[{"kind": "run_started", "ts": "2026-11-24T10:00:00"}]), [])
    assert got is not None
    cond = _issue_six(got[0])[3]
    assert constants.ENGINE_VERSION not in cond


def test_lrf_ac4_the_child_leaves_one_loop_result_record_and_files_nothing(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # LRF-AC4
    monkeypatch.delitem(report_fields.FIELDS, ("summary", "lens"))
    monkeypatch.setattr(child, "filing_clock", lambda: datetime(2026, 6, 15, 12, 0, tzinfo=UTC))
    from tempergraph.executors.standins import standin

    from .test_run import registry

    root = tmp_path / ".tempergraph"
    host = MemoryCodeHost()
    reg = registry(standin("claude", judges=[judge_says(0.9) for _ in range(4)]))
    out = child.process(friction_ticket(root, 1, second_run=True), reg, host)  # HLF-B1: a second run saw it
    assert [r["op"] for r in out["results"]] == ["undeclared_field"]
    rows = [r for r in loop_rows(root, "F-1") if r["kind"] == "loop_result"]
    assert [(r["op"], r["field"], r["section"]) for r in rows] == [("undeclared_field", "lens", "summary")]
    assert rows[0]["fingerprint"] and not host.issues and not host.comments
    assert not filing.Outbox.at(root).entries()


# ---- phase 6: the canary proof over every cause class (LRF-AC3) ----

CANARIES = ("zebra-canary-91", "k4w7", "zq9", "canary words of a request", "prompt-canary-17", "judge-canary-23",
            "review-canary-31", "output-canary-47")
ID_SHAPED = ("k4w7", "zq9")


def _canary_records() -> list[dict[str, Any]]:
    """The records of a model-free run of `two_step`, each carrying run text: prompts, step outputs, judge answers
    and review remarks."""
    from .fixtures.workflows import two_step

    spec = two_step()
    assert spec.name and "tgraph" not in spec.name  # the fixture names no workflow package
    out: list[dict[str, Any]] = []
    for r in _records("draft"):
        r = dict(r)
        if r["kind"] == "agent_run":
            r.update(prompt="prompt-canary-17 zebra-canary-91", output="output-canary-47 k4w7")
        if r["kind"] == "judgement":
            r.update(answer="judge-canary-23 zq9", reasons=["judge-canary-23"], remark="review-canary-31")
        if r["kind"] == "check":
            r.update(message="output-canary-47", item="item-4")
        out.append(r)
    return out


def _canary_cases() -> list[tuple[str, str, dict[str, Any]]]:
    cases: list[tuple[str, str, dict[str, Any]]] = []
    for code in causes.CAUSES:
        cases.append((code, "friction", {}))
        if causes.cause_of(code).detail == "id":  # an enum or tool-name detail is a word of the engine's own
            cases.append((f"{code}:k4w7", "friction", {}))  # a detail shaped like an id that nothing declares
            cases.append((f"{code}:canary words of a request", "friction", {}))
    cases += [("infra:session_died", "friction", {}),
              ("outcome_unmet", "outcome", {}), ("outcome_escape", "outcome", {}),
              ("never_seen_code:zq9", "friction", {})]
    return cases


def test_lrf_ac3_no_canary_of_a_run_reaches_a_title_label_body_or_comment(tmp_path: Path) -> None:  # LRF-AC3, AC 2
    filed = 0
    for n, (code, lens, extra) in enumerate(_canary_cases()):
        c = causes.cause_of(code)
        side = "executor:claude" if c.side == "executor" else c.side
        f = friction_finding(code, c.klass, side, workflow_version="2.0.1", failed=["c1"],
                             request=CANARIES[3], note=CANARIES[0], prompt=CANARIES[4], output=CANARIES[7],
                             answer=CANARIES[5], remark=CANARIES[6], **extra)
        cand = _candidate(f, lens=lens, records=_canary_records(),
                          facts={**FACTS, "operator_reason": "not given"})
        # what the run declares: its workflow, units and criteria, never the canary detail of a cause
        cand.declared = {"workflow": "demo", "units": ["draft", "review"], "criteria": ["c1", "c-file", "c-review"],
                         "checks": [], "aliases": []}
        d = filing.decide(cand, _history(code, f), REPO, now=NOW)
        if d.action != "file":
            continue
        host = MemoryCodeHost(clock=lambda: NOW)
        box = Outbox.at(tmp_path / str(n))
        assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["filed"], code
        assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["commented"], code
        filed += 1
        shown = [host.issues[0]["title"], *host.issues[0]["labels"], host.issues[0]["body"],
                 *(c["body"] for c in host.comments)]
        for text in shown:
            for canary in CANARIES:
                assert canary not in text, (code, canary)
    assert filed >= 10
