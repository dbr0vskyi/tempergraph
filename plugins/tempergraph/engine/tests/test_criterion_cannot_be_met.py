"""A judge can say a criterion cannot be met as written (CNM-B1 to CNM-B5; CNM-AC1 to CNM-AC5; task h2e AC 2)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.run.judging import ANSWER_FORMAT

from .test_judge_reread import CLEAN, block, drive, request_kinds
from .test_run import records

CANARY = "sk-ant-CANARY0123456789abcdef"
QUESTION = ("the judge says a criterion cannot be met as written: check the fact, and if it holds, "
            "adjust the task outside this run")


def said(text: str, **rows: Any) -> str:
    """The judgement block `text` with `cannot_be_met` set on rows by number (`n1`, `n2`); a key of `None` is left out."""
    head, _, rest = text.partition("```json\n")
    body, _, tail = rest.rpartition("\n```")
    data = json.loads(body)
    for key, value in rows.items():
        row = data["criteria"][int(key[1:]) - 1]
        if value is None:
            row.pop("cannot_be_met", None)
        else:
            row["cannot_be_met"] = value
    return head + "```json\n" + json.dumps(data) + "\n```" + tail


def judgements(repo: Path) -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == "judgement"]


def pauses(repo: Path) -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == "pause"]


MET2 = block([("MET", False, ""), ("MET", False, "")])


def test_cnm_ac1_the_prompt_and_the_reread_prompt_offer_the_statement(repo: Path) -> None:
    # CNM-AC1
    first = block([("MET", False, ""), ("PARTIAL", True, "open notes.md lines 1-9")])
    _, ex = drive(repo, [first, CLEAN], steps=2)
    judged, reread = ex.calls[1].request, ex.calls[2].request
    assert judged.kind == "judge" and reread.kind == "judge_reread"
    for prompt in (judged.prompt, reread.prompt):
        assert "cannot_be_met" in prompt and ANSWER_FORMAT in prompt
        assert "graded as it would be without it" in prompt
        assert "pauses the run and changes no criterion" in prompt
        assert "prevents the criterion from being met as written" in prompt
    template = judged.prompt.split("```json\n", 1)[1].split("\n```", 1)[0]
    assert template.count('"cannot_be_met": ""') == 1  # the one row of the template holds it empty


def test_cnm_ac2_statements_are_kept_one_scrubbed_line_each(repo: Path) -> None:
    # CNM-AC2
    long_two_lines = f"first line\nkey {CANARY} " + "y" * 400
    answer = said(MET2, n1="the file the criterion names is not in the repository", n2=long_two_lines)
    drive(repo, [answer], steps=1)
    held = judgements(repo)[0]["cannot_be_met"]
    assert held["c-file"] == "the file the criterion names is not in the repository"
    other = held["c-two"]
    assert "\n" not in other and 0 < len(other) <= 300 and other.startswith("first line")
    assert "CANARY" not in other and CANARY not in json.dumps(held)


def test_cnm_ac2_an_empty_text_a_number_and_no_field_leave_no_entry(repo: Path) -> None:
    drive(repo, [said(MET2, n1="", n2=5)], steps=2)
    assert "cannot_be_met" not in judgements(repo)[0]


def test_cnm_ac2_a_judge_that_gives_none_leaves_no_key(repo: Path) -> None:
    drive(repo, [MET2], steps=2)
    assert "cannot_be_met" not in judgements(repo)[0]


def test_cnm_ac2_a_reread_leaves_the_statements_of_the_reread(repo: Path) -> None:
    first = said(block([("MET", False, ""), ("PARTIAL", True, "open notes.md")]), n1="from the first review")
    again = said(MET2, n2="from the re-read")
    _, ex = drive(repo, [first, again], steps=1)
    assert "judge_reread" in request_kinds(ex)
    assert judgements(repo)[0]["cannot_be_met"] == {"c-two": "from the re-read"}


def test_cnm_ac3_a_blocker_unmet_with_a_statement_pauses_with_no_retry(repo: Path) -> None:
    # CNM-AC3
    answer = said(block([("MET", False, ""), ("UNMET", False, "write it")]), n2="no output could meet it")
    out, ex = drive(repo, [answer], steps=2)
    assert out.exit_code is ExitCode.PAUSED and out.payload["kind"] == "escalation"
    assert out.payload["reason"] == "cannot_be_met"
    assert request_kinds(ex) == ["step", "judge"] and [p["reason"] for p in pauses(repo)] == ["cannot_be_met"]
    held = judgements(repo)[0]  # AC4: the grades are those of the answer without the statement
    assert held["statuses"] == [{"n": 1, "id": "c-file", "status": "MET"}, {"n": 2, "id": "c-two", "status": "UNMET"}]
    assert held["blockers"] == ["c-two"]


def test_cnm_ac3_every_criterion_met_with_a_statement_pauses(repo: Path) -> None:
    out, ex = drive(repo, [said(MET2, n2="the criterion names a file that does not exist")], steps=2)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "cannot_be_met"
    assert request_kinds(ex) == ["step", "judge"]
    held = judgements(repo)[0]
    assert [s["status"] for s in held["statuses"]] == ["MET", "MET"] and held["blockers"] == []


def test_cnm_ac3_a_blocker_unverifiable_with_a_statement_pauses_as_cannot_be_met(repo: Path) -> None:
    answer = said(block([("MET", False, ""), ("UNVERIFIABLE", False, "")]), n2="the registry no longer exists")
    out, ex = drive(repo, [answer], steps=2)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "cannot_be_met"
    assert "retry" not in request_kinds(ex)
    held = judgements(repo)[0]
    assert held["statuses"][1]["status"] == "UNVERIFIABLE" and held["blockers"] == ["c-two"]


def test_cnm_ac3_the_verdict_comes_from_the_reread_alone(repo: Path) -> None:
    first = said(block([("MET", False, ""), ("PARTIAL", True, "open notes.md")]), n2="from the first review")
    out, ex = drive(repo, [first, CLEAN], steps=2)
    assert "judge_reread" in request_kinds(ex)
    assert not pauses(repo) and "cannot_be_met" not in judgements(repo)[0]
    assert out.exit_code is not ExitCode.PAUSED


def test_cnm_ac4_a_gap_beside_a_statement_keeps_both(repo: Path) -> None:
    # CNM-AC4
    answer = said(block([("MET", False, ""), ("MET", False, "")], gap=True, summary="registry out of reach"),
                  n1="the registry is gone")
    out, _ = drive(repo, [answer], steps=2)
    held = judgements(repo)[0]
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "cannot_be_met"
    assert held["gap"] is True and held["gap_statement"] == "registry out of reach"
    assert held["cannot_be_met"] == {"c-file": "the registry is gone"}


def test_cnm_ac5_the_payload_gives_each_statement_in_the_order_of_the_criteria(repo: Path) -> None:
    # CNM-AC5
    answer = said(block([("UNMET", False, "write it"), ("MET", False, "")]),
                  n2=f"second fact {CANARY}", n1="first fact")
    out, _ = drive(repo, [answer], steps=2)
    payload = out.payload
    assert payload["reason"] == "cannot_be_met" and payload["question"] == QUESTION
    assert [e["criterion"] for e in payload["cannot_be_met"]] == ["c-file", "c-two"]
    assert payload["cannot_be_met"][0]["fact"] == "first fact"
    assert "CANARY" not in payload["cannot_be_met"][1]["fact"]
    assert [b["criterion"] for b in payload["blockers"]] == ["c-file"]
    assert "retry" in payload["decisions"] and "stop" in payload["decisions"]


def test_cnm_ac5_an_unresolved_gap_pause_holds_neither_key(repo: Path) -> None:
    out, _ = drive(repo, [block([("MET", False, ""), ("UNVERIFIABLE", False, "")])], steps=1)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "unresolved_gap"
    assert "cannot_be_met" not in out.payload and "question" not in out.payload
