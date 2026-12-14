"""Judgement parsing and the verdict rule (JDG-B13, JDG-B2)."""

from __future__ import annotations

import json
from typing import Any

import pytest

from tempergraph.contracts import CheckFinding, CheckResult, Criterion, GateSpec, Verdict
from tempergraph.run.judging import JudgeInputs, Unparsed, derive, parse_judgement, render_judge

GATE = GateSpec(criteria=(Criterion(text="file written", id="c-file"),
                          Criterion(text="tone", id="c-tone", severity="note")))


def block(rows: list[dict[str, Any]], **top: Any) -> str:
    return "Review.\n```json\n" + json.dumps({"criteria": rows, **top}) + "\n```"


def row(n: int, status: str, evidence: str = "notes.md:1", **kw: Any) -> dict[str, Any]:
    return {"n": n, "status": status, "evidence": evidence, **kw}


@pytest.mark.parametrize("text, why", [
    ("no block here", "no judgement block"),
    ("```json\n{not json}\n```", "not JSON"),
    ("```json\n{\"gap\": false}\n```", "no criteria list"),
    (block([{"status": "MET"}]), "without a number"),
    (block([row(1, "GREAT")]), "has status"),
    (block([row(1, "MET", id="c-other")]), "does not match"),
])
def test_unparsed(text: str, why: str) -> None:
    with pytest.raises(Unparsed, match=why):
        parse_judgement(text, GATE)


def test_last_block_wins() -> None:
    text = block([row(1, "UNMET")]) + "\nOn reflection:\n" + block([row(1, "MET"), row(2, "MET")], confidence=0.9)
    j = parse_judgement(text, GATE)
    assert [f.status for f in j.criteria] == ["MET", "MET"] and j.confidence == 0.9


def outcome(rows: list[dict[str, Any]], check: CheckResult | None = None, back: dict[str, str] | None = None,
            gate: GateSpec = GATE, **top: Any) -> Any:
    return derive(parse_judgement(block(rows, **top), gate), gate, check, back)


def test_all_met_proceeds() -> None:
    assert outcome([row(1, "MET"), row(2, "MET")]).verdict is Verdict.PROCEED


def test_met_without_evidence_is_partial() -> None:
    o = outcome([row(1, "MET", evidence=" "), row(2, "MET")])
    assert o.verdict is Verdict.RETRY and o.statuses[0]["status"] == "PARTIAL"


def test_missing_criterion_is_unmet() -> None:
    assert outcome([row(2, "MET")]).verdict is Verdict.RETRY


def test_note_criterion_never_blocks() -> None:
    o = outcome([row(1, "MET"), row(2, "UNMET")])
    assert o.verdict is Verdict.PROCEED and o.notes and not o.blockers


def test_unreasoned_na_is_unmet_unless_the_check_said_so() -> None:
    assert outcome([row(1, "N/A", evidence=""), row(2, "MET")]).verdict is Verdict.RETRY
    check = CheckResult(result="PASS", findings=[CheckFinding(status="n_a", criterion="c-file", message="no plan")])
    assert outcome([row(1, "N/A", evidence=""), row(2, "MET")], check).verdict is Verdict.PROCEED


def _marking(rows: list[dict[str, Any]], **top: Any) -> Any:
    from tempergraph.run.judging import marked_reading

    return marked_reading(parse_judgement(block(rows, **top), GATE), GATE, None)


def test_jdg_ac10_a_block_without_the_fields_is_not_marked() -> None:  # JDG-AC10, AC 1
    j = parse_judgement(block([row(1, "PARTIAL"), row(2, "MET")]), GATE)
    assert not any(f.unread for f in j.criteria) and j.gap_unread is False
    m = _marking([row(1, "PARTIAL"), row(2, "MET")])
    assert not m.marked and m.unmarked == [1] and not m.gap_marked
    assert outcome([row(1, "PARTIAL")]).verdict is Verdict.RETRY
    assert outcome([row(1, "MET"), row(2, "MET")]).verdict is Verdict.PROCEED


def test_jdg_ac10_false_fields_are_not_marked() -> None:  # JDG-AC10, AC 1
    j = parse_judgement(block([row(1, "PARTIAL", unread=False)], gap=True, gap_unread=False), GATE)
    assert j.criteria[0].unread is False and j.gap_unread is False


@pytest.mark.parametrize("status", ["PARTIAL", "UNVERIFIABLE"])
def test_jdg_ac10_a_marked_partial_or_unverifiable_blocker_counts(status: str) -> None:  # JDG-AC10, AC 1
    m = _marking([row(1, status, unread=True, fix="notes.md lines 1-40"), row(2, "MET")])
    assert m.marked == [1] and m.unmarked == [] and m.gap_marked is False


def test_jdg_ac10_a_mark_on_unmet_met_or_a_note_counts_for_nothing() -> None:  # JDG-AC10, AC 1
    assert _marking([row(1, "UNMET", unread=True)]).marked == []
    assert _marking([row(1, "UNMET", unread=True)]).unmarked == [1]
    assert _marking([row(1, "MET", unread=True), row(2, "MET")]).marked == []
    assert _marking([row(1, "MET"), row(2, "PARTIAL", unread=True)]).marked == []


def test_jdg_ac10_a_met_without_evidence_is_read_as_partial() -> None:  # JDG-AC10, AC 1
    m = _marking([row(1, "MET", evidence=" ", unread=True)])
    assert m.marked == [1] and m.unmarked == []


def test_jdg_ac10_gap_unread_is_read() -> None:  # JDG-AC10, AC 1
    j = parse_judgement(block([row(1, "MET")], gap=True, gap_unread=True), GATE)
    assert j.gap and j.gap_unread
    assert _marking([row(1, "MET")], gap=True, gap_unread=True).gap_marked is True
    assert _marking([row(1, "MET")], gap=True).gap_marked is False
    assert _marking([row(1, "MET")], gap_unread=True).gap_marked is False  # no gap, nothing to mark


def test_jdg_ac10_the_answer_format_asks_for_the_marks() -> None:  # JDG-AC10, AC 1
    text = render_judge(JudgeInputs(gate=GATE, stance="", brief="", request="r"))
    assert '"unread": false' in text and '"gap_unread": false' in text
    assert "`unread`" in text and "`gap_unread`" in text
    assert "`fix`" in text and "`summary`" in text
    assert "out of reach" in text


def test_ssn_ac6_the_last_fenced_block_is_the_judgement_and_the_verdict_is_the_engines() -> None:  # SSN-AC6, AC 1
    text = (block([row(1, "MET"), row(2, "MET")]) + "\nOn reflection:\n"
            + block([row(1, "PARTIAL", unread=True, fix="notes.md lines 1-9"), row(2, "MET")],
                    gap=True, gap_unread=True))
    j = parse_judgement(text, GATE)
    assert j.criteria[0].status == "PARTIAL" and j.criteria[0].unread and j.gap_unread
    o = outcome([row(1, "UNMET"), row(2, "MET")], verdict="PROCEED")
    assert o.verdict is Verdict.RETRY


def test_jdg_ac17_the_gap_flag_decides_no_verdict_and_unverifiable_escalates() -> None:  # JDG-AC17, AC 1, AC 2, AC 3
    o = outcome([row(1, "MET"), row(2, "MET")], gap=True)
    assert o.verdict is Verdict.PROCEED and o.gap is True
    o = outcome([row(1, "PARTIAL", fix="write it"), row(2, "MET")], gap=True)
    assert o.verdict is Verdict.RETRY and o.reason == "blockers"
    assert outcome([row(1, "UNVERIFIABLE")]).reason == "unresolved_gap"
    o = outcome([row(1, "UNVERIFIABLE")], gap=True)
    assert o.verdict is Verdict.ESCALATE and o.reason == "unresolved_gap" and o.gap is True


def test_jdg_ac17_a_partial_blocker_with_a_fix_and_an_unmarked_unread_is_retried() -> None:  # AC 5
    o = outcome([row(1, "PARTIAL", fix="write it", unread=False), row(2, "MET")])
    assert o.verdict is Verdict.RETRY and o.reason == "blockers"


def test_jdg_ac17_a_partial_unread_blocker_beside_an_unmarked_unmet_one_retries() -> None:  # AC 4
    gate = GateSpec(criteria=(Criterion(text="a", id="c-a"), Criterion(text="b", id="c-b")))
    o = outcome([row(1, "PARTIAL", unread=True), row(2, "UNMET")], gate=gate)
    assert o.verdict is Verdict.RETRY


def test_jdg_ac17_a_partial_unread_blocker_alone_is_retried() -> None:  # AC 5, JUO-AC5 (the verdict JUO-B5 replaces)
    o = outcome([row(1, "PARTIAL", unread=True, fix="open notes.md"), row(2, "MET")])
    assert o.verdict is Verdict.ESCALATE and o.reason == "unread_place"


def _tree(tmp_path: Any) -> Any:
    for rel in ("src/a.py", "src/b.py", "other.py"):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x\n", encoding="utf-8")
    return tmp_path


def _counted(rows: list[dict[str, Any]], tmp_path: Any, opened: frozenset[str] | None,
             changed: tuple[str, ...] = ("other.py",), **top: Any) -> Any:
    from tempergraph.run.judging import marked_reading

    ws = _tree(tmp_path)
    j = parse_judgement(block(rows, **top), GATE)
    return marked_reading(j, GATE, None, opened=opened, changed=changed, workspace=ws)


def test_juo_ac4_a_partial_blocker_citing_an_unopened_file_is_marked_by_count(tmp_path: Any) -> None:  # JUO-AC4
    from tempergraph.run.judging import reread_needed

    rows = [row(1, "PARTIAL", place="src/a.py:3", fix="open it"), row(2, "MET")]
    m = _counted(rows, tmp_path, frozenset())
    assert m.marked == [1] and m.by_count == [1] and m.unmarked == []
    assert m.counted == {1: (1, 0)}
    j = parse_judgement(block(rows), GATE)
    assert reread_needed(j, GATE, None, opened=frozenset(), changed=("other.py",), workspace=tmp_path)
    assert not reread_needed(j, GATE, None)  # no count: as the base


@pytest.mark.parametrize("status", ["PARTIAL", "UNMET"])
def test_juo_ac4_every_failing_grade_but_not_a_met_one_is_marked(tmp_path: Any, status: str) -> None:  # JUO-AC4
    m = _counted([row(1, status, place="src/a.py")], tmp_path, frozenset())
    assert m.by_count == [1]


def test_juo_ac4_a_cited_file_that_was_opened_is_not_marked(tmp_path: Any) -> None:  # JUO-AC4
    m = _counted([row(1, "PARTIAL", place="src/a.py src/b.py")], tmp_path, frozenset({"src/b.py"}))
    assert m.marked == [] and m.unmarked == [1] and m.counted == {1: (2, 1)}


def test_juo_ac4_an_opened_changed_path_clears_every_blocker(tmp_path: Any) -> None:  # JUO-AC4
    m = _counted([row(1, "PARTIAL", place="src/a.py")], tmp_path, frozenset({"other.py"}))
    assert m.marked == [] and m.unmarked == [1]


def test_juo_ac4_owner_unknown_and_no_cited_file_are_never_marked_by_count(tmp_path: Any) -> None:  # JUO-AC4
    assert _counted([row(1, "PARTIAL", place="src/a.py", owner_unknown=True)], tmp_path, frozenset()).by_count == []
    m = _counted([row(1, "PARTIAL", place="notes", fix="rewrite")], tmp_path, frozenset())
    assert m.by_count == [] and m.unmarked == [1] and m.counted == {1: (0, 0)}


def test_juo_ac3_no_count_marks_nothing_and_leaves_counted_empty(tmp_path: Any) -> None:  # JUO-AC3
    m = _counted([row(1, "PARTIAL", place="src/a.py")], tmp_path, None)
    assert m.by_count == [] and m.counted == {} and m.unmarked == [1]


def test_juo_ac4_the_judges_own_mark_and_the_count_are_told_apart(tmp_path: Any) -> None:  # JUO-AC4
    gate = GateSpec(criteria=(Criterion(text="a", id="c-a"), Criterion(text="b", id="c-b")))
    from tempergraph.run.judging import marked_reading, reread_trigger

    ws = _tree(tmp_path)
    j = parse_judgement(block([row(1, "PARTIAL", unread=True, place="notes"),
                               row(2, "PARTIAL", place="src/a.py")]), gate)
    m = marked_reading(j, gate, None, opened=frozenset(), changed=("other.py",), workspace=ws)
    assert m.marked == [1, 2] and m.by_count == [2]
    assert reread_trigger(m, j) == "both"
    only_mark = marked_reading(j, gate, None)
    assert reread_trigger(only_mark, j) == "mark"
    j2 = parse_judgement(block([row(1, "PARTIAL", place="src/a.py"), row(2, "MET")]), gate)
    m2 = marked_reading(j2, gate, None, opened=frozenset(), changed=("other.py",), workspace=ws)
    assert reread_trigger(m2, j2) == "count"


def _verdict(rows: list[dict[str, Any]], tmp_path: Any, opened: frozenset[str] | None, **top: Any) -> Any:
    ws = _tree(tmp_path)
    return derive(parse_judgement(block(rows, **top), GATE), GATE, None, None,
                  opened=opened, changed=("other.py",), workspace=ws)


def test_juo_ac5_a_blocker_marked_by_count_alone_escalates_with_unread_place(tmp_path: Any) -> None:  # JUO-AC5
    o = _verdict([row(1, "PARTIAL", place="src/a.py"), row(2, "MET")], tmp_path, frozenset())
    assert o.verdict is Verdict.ESCALATE and o.reason == "unread_place"


def test_juo_ac5_with_no_count_the_same_grades_retry(tmp_path: Any) -> None:  # JUO-AC5
    o = _verdict([row(1, "PARTIAL", place="src/a.py"), row(2, "MET")], tmp_path, None)
    assert o.verdict is Verdict.RETRY and o.reason == "blockers"


def test_juo_ac5_an_opened_place_keeps_the_retry(tmp_path: Any) -> None:  # JUO-AC5
    o = _verdict([row(1, "PARTIAL", place="src/a.py")], tmp_path, frozenset({"src/a.py"}))
    assert o.verdict is Verdict.RETRY


def test_juo_ac5_one_unmarked_blocker_beside_a_marked_one_retries(tmp_path: Any) -> None:  # JUO-AC5
    gate = GateSpec(criteria=(Criterion(text="a", id="c-a"), Criterion(text="b", id="c-b")))
    ws = _tree(tmp_path)
    j = parse_judgement(block([row(1, "PARTIAL", place="src/a.py"), row(2, "UNMET", place="nothing")]), gate)
    o = derive(j, gate, None, None, opened=frozenset(), changed=("other.py",), workspace=ws)
    assert o.verdict is Verdict.RETRY


def test_juo_ac5_a_gap_the_judge_did_not_mark_does_not_stop_the_verdict(tmp_path: Any) -> None:  # JUO-AC5
    o = _verdict([row(1, "PARTIAL", unread=True, fix="open notes.md")], tmp_path, None, gap=True)
    assert o.verdict is Verdict.ESCALATE and o.reason == "unread_place"


def test_juo_ac5_owner_unknown_alone_is_still_no_place(tmp_path: Any) -> None:  # JUO-AC5
    o = _verdict([row(1, "PARTIAL", place="src/a.py", owner_unknown=True)], tmp_path, frozenset())
    assert o.verdict is Verdict.ESCALATE and o.reason == "no_place"


def test_jdg_ac17_an_owner_unknown_blocker_alone_escalates_with_no_place() -> None:  # AC 4
    o = outcome([row(1, "PARTIAL", owner_unknown=True, fix="open notes.md"), row(2, "MET")])
    assert o.verdict is Verdict.ESCALATE and o.reason == "no_place"
    assert [b["criterion"] for b in o.blockers] == ["c-file"]


def test_jdg_ac19_the_answer_format_says_what_the_gap_flag_is_for() -> None:  # JDG-AC19, AC 3
    from tempergraph.run.judging import reask_prompt, reread_prompt

    j = parse_judgement(block([row(1, "PARTIAL", unread=True), row(2, "MET")], summary="s"), GATE)
    prompts = [render_judge(JudgeInputs(gate=GATE, stance="", brief="", request="r")),
               reask_prompt("first answer", GATE),
               reread_prompt(render_judge(JudgeInputs(gate=GATE, stance="", brief="", request="r")), j, [1], GATE)]
    for text in prompts:
        assert "grade it UNVERIFIABLE" in text or "UNVERIFIABLE a criterion" in text
        assert "say in `summary` what was out of reach" in text
        assert "`gap` decides no verdict" in text
        assert '"gap": false' in text


def test_defect_in_goes_back_to_the_earliest() -> None:
    o = outcome([row(1, "UNMET", defect_in="plan")], back={"spec": "write_spec", "plan": "expand"})
    assert o.verdict is Verdict.BACK and o.back_to == "expand"
    assert outcome([row(1, "UNMET", defect_in="nowhere")], back={"plan": "expand"}).verdict is Verdict.RETRY


@pytest.mark.parametrize("value", [["plan"], {"key": "plan"}, 3, True, "  "])
def test_a_defect_in_that_is_not_an_artifact_key_is_read_as_none(value: Any) -> None:
    """`defect_in` is an earlier artifact key or null (the answer format). A judge that writes a list, an object or a
    number there names no key: the verdict is the gate's retry, with no error and no mark on the blocker."""
    o = outcome([row(1, "UNMET", defect_in=value)], back={"plan": "expand"})
    assert o.verdict is Verdict.RETRY and o.reason == "blockers"
    assert all("defect_in" not in b for b in o.blockers), o.blockers
    assert outcome([row(1, "UNMET", defect_in=" plan ")], back={"plan": "expand"}).back_to == "expand"


def test_no_change_escalates_only_by_policy() -> None:
    assert outcome([row(1, "UNMET", no_change=True)]).reason == "no_change"  # default policy: escalate
    retry = GateSpec(criteria=(Criterion(text="source", id="c-src", no_change_policy="retry"),))
    assert outcome([row(1, "UNMET", no_change=True)], gate=retry).verdict is Verdict.RETRY


def test_no_judgement_escalates_with_a_placeholder_confidence() -> None:
    o = derive(None, GATE, None)
    assert o.verdict is Verdict.ESCALATE and o.confidence_source == "engine_placeholder"


def test_prompt_marks_the_account_as_claims() -> None:
    text = render_judge(JudgeInputs(gate=GATE, stance="", brief="", request="Do X", step_account="I did it"))
    assert "claims to verify, not facts" in text and "Do X" in text and "1. [c-file] (blocker)" in text


def test_a_judge_never_grades_a_sign_off() -> None:  # OUT-B10, OUT-B12, live check L-25 (dr-approved UNVERIFIABLE)
    from tempergraph.run.judging import judged

    gate = GateSpec(criteria=(Criterion(text="review names each section", id="c-rev", verified_by="judge"),
                              Criterion(text="a person approves", id="c-ok", verified_by="person"),
                              Criterion(text="nobody yet", id="c-none", verified_by="none")))
    shown = judged(gate)
    assert [c.id for c in shown.criteria] == ["c-rev"]
    prompt = render_judge(JudgeInputs(gate=shown, stance="", brief="", request="r", references={}, subject={}))
    assert "c-rev" in prompt and "c-ok" not in prompt and "c-none" not in prompt
    only = GateSpec(criteria=(Criterion(text="a person approves", id="c-ok", verified_by="person"),))
    assert judged(only) is only


def test_check_evidence_is_given_not_a_claim() -> None:  # JDG-B11, JDG-B12, live check L-25 (outcome judge gap)
    from tempergraph.run.judging import CHECK_EVIDENCE

    prompt = render_judge(JudgeInputs(gate=GATE, stance="", brief="", request="r", references={}, subject={},
                                      check=CheckResult(result="PASS", evidence="Changes since v1.0: - abc fix")))
    assert CHECK_EVIDENCE in prompt and "not the step's claim" in prompt and "- abc fix" in prompt
