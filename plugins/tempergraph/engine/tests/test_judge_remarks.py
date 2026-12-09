"""A judge's remarks never block (RMK-B1 to RMK-B5; RMK-AC1 to RMK-AC5; task x-q2 AC 3)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.contracts import Judgement
from tempergraph.executors.standins import ScriptedExecutor, standin
from tempergraph.run.judging import derive, parse_judgement

from .fixtures.workflows import crit, two_step
from .test_run import DRAFT, REVIEW, go, judge, records

KEY = "sk-ant-api03-" + "A1b2C3d4E5f6G7h8I9j0" * 3


def reply(status: str = "MET", remarks: Any = None, unread: bool = False) -> str:
    """One judgement block for a one-criterion gate; `remarks` is written as given (absent when None)."""
    row = {"n": 1, "status": status, "evidence": "notes.md:1 shows it" if status == "MET" else "notes.md:1 lacks it",
           "place": "notes.md", "fix": "open notes.md", "unread": unread}
    doc: dict[str, Any] = {"criteria": [row], "gap": False, "gap_unread": False, "confidence": 0.8, "summary": "one line"}
    if remarks is not None:
        doc["remarks"] = remarks
    return "Reviewed.\n```json\n" + json.dumps(doc) + "\n```"


CLEAN = reply()


def drive(repo: Path, judges: list[Any], steps: int = 4, task: str = "T-1") -> tuple[Any, ScriptedExecutor]:
    ex = standin("claude", steps=[DRAFT] * steps + [REVIEW] * 2,
                 judges=[judge(t) if isinstance(t, str) else t for t in judges] + [judge(CLEAN)] * 6)
    return go(repo, ex, two_step(), task=task), ex


def kinds(ex: ScriptedExecutor) -> list[str]:
    return [c.request.kind for c in ex.calls]


def judgements(repo: Path, task: str = "T-1") -> list[dict[str, Any]]:
    return [r for r in records(repo, task) if r["kind"] == "judgement"]


def test_rmk_ac1_twelve_remarks_leave_ten(repo: Path) -> None:
    drive(repo, [reply(remarks=[f"remark {i}" for i in range(12)])], steps=2)
    assert judgements(repo)[0]["remarks"] == [f"remark {i}" for i in range(10)]


def test_rmk_ac1_a_long_remark_with_a_key_is_one_scrubbed_line_of_at_most_300(repo: Path) -> None:
    long = f"first line\n{KEY} " + "x" * 400
    drive(repo, [reply(remarks=[long])], steps=2)
    (kept,) = judgements(repo)[0]["remarks"]
    assert len(kept) <= 300 and "\n" not in kept and "A1b2C3d4E5f6G7h8I9j0" not in kept


def test_rmk_ac1_a_string_or_blank_and_number_items_leave_none(repo: Path) -> None:
    drive(repo, [reply(remarks="one string")], steps=2, task="T-1")
    assert "remarks" not in judgements(repo)[0]
    drive(repo, [reply(remarks=["   ", 7, None])], steps=2, task="T-2")
    assert "remarks" not in judgements(repo, "T-2")[0]


def signature(repo: Path, task: str, grade: str, remarks: Any) -> tuple[Any, ...]:
    out, ex = drive(repo, [reply(grade, remarks=remarks), CLEAN], steps=3, task=task)
    return (out.exit_code, tuple(kinds(ex)), out.reason,
            tuple((repr(r["statuses"]), tuple(r["blockers"])) for r in judgements(repo, task)),
            tuple(r["kind"] for r in records(repo, task) if r["kind"] in ("pause", "escalate")))


# RMK-AC2
def test_rmk_ac2_remarks_change_no_verdict_retry_pause_or_count_for_proceed(repo: Path) -> None:
    base = signature(repo, "T-1", "MET", None)
    assert signature(repo, "T-2", "MET", ["a", "b", "c"]) == base
    assert signature(repo, "T-3", "MET", "not a list") == base


def test_rmk_ac2_remarks_change_no_verdict_retry_pause_or_count_for_retry(repo: Path) -> None:
    base = signature(repo, "T-1", "UNMET", None)
    assert "retry" in base[1]
    assert signature(repo, "T-2", "UNMET", ["a", "b", "c"]) == base
    assert signature(repo, "T-3", "UNMET", "not a list") == base


# RMK-AC3
def test_rmk_ac3_the_record_holds_the_attempts_remarks(repo: Path) -> None:
    drive(repo, [reply(remarks=["the table repeats row 2"])], steps=2)
    assert judgements(repo)[0]["remarks"] == ["the table repeats row 2"]


def test_rmk_ac3_a_reread_record_holds_the_rereads_remarks_only(repo: Path) -> None:
    first = reply("PARTIAL", remarks=["from the first"], unread=True)
    drive(repo, [first, reply(remarks=["from the reread"])], steps=2)
    assert "judge_reread" in [r["session_kind"] for r in records(repo) if r["kind"] == "agent_run"]
    assert judgements(repo)[0]["remarks"] == ["from the reread"]


def test_rmk_ac3_no_remark_unparsed_or_discarded_leaves_no_remarks_key(repo: Path) -> None:
    drive(repo, [CLEAN], steps=2, task="T-1")
    assert judgements(repo) and all("remarks" not in r for r in judgements(repo))
    drive(repo, [judge("no block"), judge("still none")], steps=1, task="T-2")
    assert judgements(repo, "T-2") and all("remarks" not in r for r in judgements(repo, "T-2"))
    drive(repo, [judge(reply(remarks=["x"]), tools=("Read", "Write"))], steps=1, task="T-3")
    assert judgements(repo, "T-3")[0]["guard"] == "discarded" and "remarks" not in judgements(repo, "T-3")[0]


# RMK-AC4; AC 3
def test_rmk_ac4_remarks_reach_the_next_attempt_or_unit_and_no_other(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW, REVIEW],
                 judges=[judge(reply("UNMET", remarks=["remark-A"])), judge(reply(remarks=["remark-B"])),
                         judge(reply("UNMET", remarks=["remark-C"])), judge(CLEAN)] + [judge(CLEAN)] * 3)
    go(repo, ex, two_step())
    step_calls = [c.request for c in ex.calls if c.request.kind in ("step", "retry")]
    assert [r.kind for r in step_calls][:4] == ["step", "retry", "step", "retry"]
    first, draft_retry, review_first, review_retry = (r.prompt for r in step_calls[:4])
    assert "remark-" not in first
    assert "remark-A" in draft_retry and "remark-B" not in draft_retry and "remark-C" not in draft_retry
    assert "remark-B" in review_first and "remark-A" not in review_first
    assert "remark-C" in review_retry and "remark-A" not in review_retry and "remark-B" not in review_retry


def test_rmk_ac4_unmet_warning_notes_stay_apart_from_remarks() -> None:
    gate = two_step().units["draft"].gate
    gate = dataclasses.replace(gate, criteria=(crit("c-file"), crit("c-warn", severity="warning")))
    rows = [{"n": 1, "status": "MET", "evidence": "e"}, {"n": 2, "status": "UNMET", "evidence": "e"}]
    judgement = parse_judgement("```json\n" + json.dumps({"criteria": rows, "remarks": ["r1"]}) + "\n```", gate)
    assert isinstance(judgement, Judgement)
    out = derive(judgement, gate, None)
    assert len(out.notes) == 1 and "c-warn" in out.notes[0]
    assert out.remarks == ["r1"] and "r1" not in " ".join(out.notes)


def test_rmk_ac5_every_judge_prompt_asks_for_remarks(repo: Path) -> None:
    _, ex = drive(repo, [reply("PARTIAL", unread=True), CLEAN], steps=2, task="T-1")
    _, ex2 = drive(repo, [judge("no block"), CLEAN], steps=2, task="T-2")
    by_kind = {c.request.kind: c.request.prompt for c in [*ex.calls, *ex2.calls]}
    for kind in ("judge", "judge_reask", "judge_reread"):
        prompt = by_kind[kind]
        assert "remarks" in prompt and "decides nothing" in prompt, kind
        assert '"remarks": []' in prompt, kind
