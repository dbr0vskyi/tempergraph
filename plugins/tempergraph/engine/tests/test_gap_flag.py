"""The judge's gap flag decides no verdict (JDG-B26; JDG-AC17, JDG-AC8; task m7 AC 1, AC 2, AC 3)."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin

from .fixtures.workflows import crit, two_step
from .test_judge_reread import CLEAN, block, drive, request_kinds, two_blockers
from .test_run import CLAIM, DRAFT, REVIEW, go, judge, records, verdict_block


def pauses(repo: Path) -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == "pause"]


def with_note_criterion() -> Any:
    spec = two_blockers()
    units = dict(spec.units)
    gate = units["draft"].gate
    units["draft"] = dataclasses.replace(units["draft"], gate=dataclasses.replace(
        gate, criteria=(gate.criteria[0], crit("c-two", severity="warning"))))
    return dataclasses.replace(spec, units=units)


def test_jdg_ac17_all_met_with_the_gap_flag_goes_on_with_no_pause(repo: Path) -> None:  # AC 1
    flagged = block([("MET", False, ""), ("MET", False, "")], gap=True, summary="could not reach the registry")
    out, ex = drive(repo, [flagged], steps=2)
    assert out.exit_code is not ExitCode.PAUSED, out.message
    assert not pauses(repo)
    assert request_kinds(ex)[:3] == ["step", "judge", "step"]  # the next unit starts: no retry, no re-read


def test_jdg_ac17_an_unmet_note_with_the_gap_flag_passes_as_a_note(repo: Path) -> None:  # AC 1
    flagged = block([("MET", False, ""), ("UNMET", False, "tone")], gap=True, summary="out of reach")
    ex = standin("claude", steps=[DRAFT] * 2 + [REVIEW] * 2, judges=[judge(flagged)] + [judge(CLEAN)] * 4)
    out = go(repo, ex, with_note_criterion())
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert not pauses(repo) and request_kinds(ex)[:3] == ["step", "judge", "step"]


@pytest.mark.parametrize("gap", [True, False])
def test_jdg_ac17_a_partial_blocker_is_retried_with_or_without_the_flag(repo: Path, gap: bool) -> None:  # AC 2
    out, ex = drive(repo, [block([("MET", False, ""), ("PARTIAL", False, "write it")], gap=gap)], steps=2)
    assert out.exit_code is not ExitCode.PAUSED, out.message
    assert request_kinds(ex)[:3] == ["step", "judge", "retry"] and not pauses(repo)


@pytest.mark.parametrize("gap", [True, False])
def test_jdg_ac17_an_unverifiable_blocker_pauses_with_or_without_the_flag(repo: Path, gap: bool) -> None:  # AC 3
    out, ex = drive(repo, [block([("MET", False, ""), ("UNVERIFIABLE", False, "")], gap=gap)], steps=1)
    assert out.exit_code is ExitCode.PAUSED
    assert [p["reason"] for p in pauses(repo)] == ["unresolved_gap"]
    assert "retry" not in request_kinds(ex)


@pytest.mark.parametrize("gap", [True, False])
@pytest.mark.parametrize("failure", ["unparsed", "timeout", "guard"])
def test_jdg_ac17_a_judging_failure_still_pauses_with_or_without_the_flag(  # AC 3; JDG-AC1, JDG-AC4, JDG-AC14
        repo: Path, failure: str, gap: bool) -> None:
    text = block([("MET", False, ""), ("MET", False, "")], gap=gap)
    answers = {
        "unparsed": [judge("no block"), judge("still none")],
        "timeout": [dataclasses.replace(judge(text), timed_out=True, ok=False)],
        "guard": [judge(text, tools=("Read", "Write"))],
    }[failure]
    out, ex = drive(repo, answers, steps=1)
    assert out.exit_code is ExitCode.PAUSED
    assert pauses(repo) and "retry" not in request_kinds(ex)


CANARY = "sk-ant-CANARY0123456789abcdef"


def judgements(repo: Path) -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == "judgement"]


def test_jdg_ac18_a_flagged_judgement_keeps_one_scrubbed_line_of_the_summary(repo: Path) -> None:  # AC 1
    summary = f"registry out of reach\nkey {CANARY} seen " + "x" * 400
    drive(repo, [block([("MET", False, ""), ("MET", False, "")], gap=True, summary=summary)], steps=2)
    first = judgements(repo)[0]
    statement = first["gap_statement"]
    assert first["gap"] is True and "\n" not in statement and 0 < len(statement) <= 300
    assert statement.startswith("registry out of reach") and "CANARY" not in statement


def test_jdg_ac18_a_reread_judgement_keeps_the_statement_of_the_reread(repo: Path) -> None:  # JDG-AC18, AC 1
    first = block([("MET", False, ""), ("MET", False, "")], gap=True, gap_unread=True, summary="first statement")
    again = block([("MET", False, ""), ("MET", False, "")], gap=True, summary="second statement")
    _, ex = drive(repo, [first, again], steps=2)
    assert "judge_reread" in request_kinds(ex)
    assert judgements(repo)[0]["gap_statement"] == "second statement"


@pytest.mark.parametrize("gap,summary", [(False, "not needed"), (True, ""), (True, "  \n ")])
def test_jdg_ac18_no_flag_or_no_summary_leaves_no_statement(repo: Path, gap: bool, summary: str) -> None:  # JDG-AC18, AC 1
    drive(repo, [block([("MET", False, ""), ("MET", False, "")], gap=gap, summary=summary)], steps=2)
    assert "gap_statement" not in judgements(repo)[0]


def test_jdg_ac18_a_judgement_the_engine_could_not_read_leaves_no_statement(repo: Path) -> None:  # JDG-AC18, AC 1
    drive(repo, [judge("no block"), judge("still none")], steps=1)
    first = judgements(repo)[0]
    assert first["confidence_source"] == "engine_placeholder" and "gap_statement" not in first


def test_jdg_ac8_an_upstream_claim_judged_met_beside_the_flag_sends_the_run_back(repo: Path) -> None:  # AC 1
    flagged = verdict_block("MET").replace('"gap": false', '"gap": true')
    assert '"gap": true' in flagged
    ex = standin("claude", steps=[DRAFT, CLAIM, DRAFT, REVIEW], judges=[judge(), judge(flagged), judge(), judge()])
    out = go(repo, ex, two_step())
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert [c.kind for c in ex.calls] == ["step", "judge"] * 4
    assert [r for r in records(repo) if r["kind"] == "judgement"][1]["claim"] == "draft"
    assert not pauses(repo)
