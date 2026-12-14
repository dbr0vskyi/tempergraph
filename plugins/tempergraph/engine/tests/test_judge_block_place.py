"""Place and owner of a judge's block (JBP-B1 to JBP-B5; JBP-AC1 to JBP-AC5; task x-q2 AC 4)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.contracts import Criterion, GateSpec, Verdict
from tempergraph.executors.standins import ScriptedExecutor, standin
from tempergraph.run.judging import (
    JudgeInputs,
    derive,
    parse_judgement,
    reask_prompt,
    render_judge,
    reread_prompt,
)

from .test_judge_reread import CLEAN, request_kinds, two_blockers
from .test_run import DRAFT, REVIEW, go, judge, records

GATE = GateSpec(criteria=(Criterion(text="file written", id="c-file"), Criterion(text="second", id="c-two")))


def block(rows: list[dict[str, Any]], **top: Any) -> str:
    return "Review.\n```json\n" + json.dumps({"criteria": rows, **top}) + "\n```"


def row(n: int, status: str, evidence: str = "notes.md:1", **kw: Any) -> dict[str, Any]:
    return {"n": n, "status": status, "evidence": evidence, **kw}


def outcome(rows: list[dict[str, Any]], back: dict[str, str] | None = None, **top: Any) -> Any:
    return derive(parse_judgement(block(rows, **top), GATE), GATE, None, back)


def test_jbp_ac1_every_judge_prompt_asks_for_place_and_owner() -> None:
    first = render_judge(JudgeInputs(gate=GATE, stance="", brief="", request="r"))
    j = parse_judgement(block([row(1, "PARTIAL", unread=True), row(2, "MET")], summary="s"), GATE)
    for text in (first, reask_prompt("end", GATE), reread_prompt(first, j, [1], GATE)):
        assert '"owner_unknown": false' in text
        assert "`place`" in text and "PARTIAL or UNMET" in text
        assert "`defect_in`" in text and "`owner_unknown`" in text


@pytest.mark.parametrize("value", [["charter"], {"k": "charter"}, 3, True, "  "])
def test_jbp_ac2_a_defect_in_that_is_no_text_names_no_output(value: Any) -> None:  # JBP-AC2
    o = outcome([row(1, "UNMET", defect_in=value), row(2, "MET")], back={"charter": "make"})
    assert o.verdict is Verdict.RETRY and all("defect_in" not in b for b in o.blockers)


def test_jbp_ac2_a_padded_defect_in_goes_back_and_an_unknown_one_retries() -> None:
    o = outcome([row(1, "UNMET", defect_in=" charter "), row(2, "MET")], back={"charter": "make"})
    assert o.verdict is Verdict.BACK and o.back_to == "make"
    o = outcome([row(1, "UNMET", defect_in="other"), row(2, "MET")], back={"charter": "make"})
    assert o.verdict is Verdict.RETRY


def test_jbp_ac3_owner_unknown_marks_a_partial_and_an_unmet_blocker() -> None:  # JBP-AC3
    o = outcome([row(1, "PARTIAL", owner_unknown=True), row(2, "UNMET", owner_unknown=True)])
    assert [b.get("owner_unknown") for b in o.blockers] == [True, True]


def test_jbp_ac3_no_mark_on_met_on_defect_in_or_when_absent() -> None:
    o = outcome([row(1, "MET", owner_unknown=True), row(2, "UNMET", defect_in="charter", owner_unknown=True)],
                back={"charter": "make"})
    assert all("owner_unknown" not in b for b in o.blockers)
    o = outcome([row(1, "UNMET"), row(2, "PARTIAL")])
    assert all("owner_unknown" not in b for b in o.blockers)


def test_jbp_ac3_the_judgement_record_holds_the_mark(repo: Path) -> None:
    ans = block([row(1, "PARTIAL", owner_unknown=True), row(2, "UNMET", owner_unknown=True)], confidence=0.8)
    ex = standin("claude", steps=[DRAFT] * 2 + [REVIEW] * 2, judges=[judge(ans)] + [judge(CLEAN)] * 4)
    go(repo, ex, two_blockers())
    rec = [r for r in records(repo) if r["kind"] == "judgement"][0]
    assert rec["marks"] == {"c-file": {"owner_unknown": True}, "c-two": {"owner_unknown": True}}


def test_jbp_ac3_the_kept_judgement_evidence_holds_the_mark(repo: Path) -> None:  # JBP-AC3, GJF-B1, JDG-B25
    from tempergraph.store.layout import run_dir, state_root_path

    ans = block([row(1, "PARTIAL", owner_unknown=True), row(2, "UNMET")], confidence=0.8)
    ex = standin("claude", steps=[DRAFT] * 2 + [REVIEW] * 2, judges=[judge(ans)] + [judge(CLEAN)] * 4)
    go(repo, ex, two_blockers())
    kept = json.loads((run_dir(state_root_path(repo), "demo", "T-1") / "evidence" / "judgements" / "draft"
                       / "1.1.json").read_text())
    assert {r["criterion"]: r["marks"] for r in kept["blockers"]} == {"c-file": {"owner_unknown": True}, "c-two": {}}


def test_jbp_ac4_an_empty_or_foreign_place_with_no_mark_is_retried() -> None:  # JBP-AC4
    assert outcome([row(1, "UNMET", place=""), row(2, "MET")]).verdict is Verdict.RETRY
    assert outcome([row(1, "UNMET", place="earlier/charter.md"), row(2, "MET")]).verdict is Verdict.RETRY


def test_jbp_ac4_an_owner_unknown_blocker_names_no_place_whatever_its_place_says() -> None:
    o = outcome([row(1, "PARTIAL", place="notes.md", owner_unknown=True), row(2, "MET")])
    assert o.verdict is Verdict.ESCALATE and o.reason == "no_place"


def test_jbp_ac4_an_unread_blocker_keeps_its_verdict_of_jdg_b13() -> None:  # JUO-AC5: JUO-B5 replaces the retry
    o = outcome([row(1, "PARTIAL", place="notes.md", unread=True), row(2, "MET")])
    assert o.verdict is Verdict.ESCALATE and o.reason == "unread_place"
    beside = outcome([row(1, "PARTIAL", place="notes.md", unread=True), row(2, "UNMET")])
    assert beside.verdict is Verdict.RETRY


def drive(repo: Path, judges: list[str], steps: int = 2) -> tuple[Any, ScriptedExecutor]:
    ex = standin("claude", steps=[DRAFT] * steps + [REVIEW] * 2,
                 judges=[judge(t) for t in judges] + [judge(CLEAN)] * 4)
    return go(repo, ex, two_blockers()), ex


def no_place_pause(out: Any, ex: ScriptedExecutor, repo: Path) -> None:
    assert out.exit_code is ExitCode.PAUSED, out.message
    kinds = request_kinds(ex)
    assert "retry" not in kinds and kinds.count("step") == 1
    esc = [r for r in records(repo) if r["kind"] in ("pause", "escalate")]
    assert esc and any("no_place" in json.dumps(r) for r in esc)


def test_jbp_ac5_an_owner_unknown_blocker_pauses_with_no_place(repo: Path) -> None:  # AC 4
    out, ex = drive(repo, [block([row(1, "UNMET", owner_unknown=True), row(2, "MET")], confidence=0.8)])
    no_place_pause(out, ex, repo)
    assert "judge_reread" not in request_kinds(ex)


def test_jbp_ac5_an_unread_blocker_alone_is_reread_once_and_pauses_with_unread_place(repo: Path) -> None:  # JUO-AC5
    first = block([row(1, "PARTIAL", unread=True, fix="open notes.md"), row(2, "MET")], confidence=0.8)
    out, ex = drive(repo, [first, first])
    assert request_kinds(ex)[:3] == ["step", "judge", "judge_reread"]
    assert request_kinds(ex).count("judge_reread") == 1 and "retry" not in request_kinds(ex)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "unread_place"
    assert out.payload["reason"] != "no_place"


def test_jbp_ac5_an_unmarked_blocker_beside_an_owner_unknown_one_is_retried(repo: Path) -> None:
    first = block([row(1, "PARTIAL", owner_unknown=True), row(2, "UNMET")], confidence=0.8)
    _, ex = drive(repo, [first])
    assert "retry" in request_kinds(ex)


def test_jbp_ac5_an_unverifiable_unread_blocker_pauses_with_unresolved_gap() -> None:
    o = outcome([row(1, "UNVERIFIABLE", unread=True), row(2, "MET")])
    assert o.verdict is Verdict.ESCALATE and o.reason == "unresolved_gap"
