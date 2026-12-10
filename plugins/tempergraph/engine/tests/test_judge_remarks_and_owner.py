"""A judge's remarks never block, and a judge's block names the place and the owner of its defect (JDG-B29 to
JDG-B32; JDG-AC20 to JDG-AC23; task q2 AC 3, AC 4, AC 5). The fixture workflow names no workflow package
(ADR `the-engine-names-no-workflow`); every judge is scripted and every record comes from a run."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.run.runner import resume

from .test_judge_reread import CLEAN, drive, request_kinds, two_blockers
from .test_run import NO_SLEEP, records, registry

CANARY = "sk-ant-CANARY0123456789abcdef"


def answer_block(rows: list[dict[str, Any]], remarks: Any = None) -> str:
    """A judgement block of two criteria; each row is completed with evidence and a place in the step's file."""
    crits = [{"n": i, "evidence": "notes.md:1 shows it", "place": "notes.md", **row} for i, row in enumerate(rows, 1)]
    doc: dict[str, Any] = {"criteria": crits, "gap": False, "confidence": 0.8, "summary": "one line"}
    if remarks is not None:
        doc["remarks"] = remarks
    return "Reviewed.\n```json\n" + json.dumps(doc) + "\n```"


MET = {"status": "MET"}


def judgements(repo: Path) -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == "judgement"]


def budgets(repo: Path) -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == "budget"]


def prompts(ex: Any, kind: str) -> list[str]:
    return [c.request.prompt for c in ex.calls if c.request.kind == kind]


# -- remarks (JDG-B29, JDG-B30) ------------------------------------------------------------------------------


def test_jdg_ac20_remarks_beside_a_pass_go_on_and_are_kept(repo: Path) -> None:  # AC 3
    remarks = ["name the release date in the title", f"optionally shorten line 3\nkey {CANARY} " + "y" * 400]
    out, ex = drive(repo, [answer_block([MET, MET], remarks)], steps=2)
    assert out.exit_code is not ExitCode.PAUSED, out.message
    assert request_kinds(ex)[:3] == ["step", "judge", "step"]  # no retry, no re-read: the next unit starts
    kept = judgements(repo)[0]["remarks"]
    assert kept[0] == "name the release date in the title"
    assert len(kept) == 2 and "\n" not in kept[1] and len(kept[1]) <= 300 and "CANARY" not in kept[1]


def test_jdg_ac20_a_remark_beside_an_unmet_blocker_spends_one_retry_as_without_it(repo: Path) -> None:  # AC 3
    failing = [MET, {"status": "UNMET", "fix": "write the second part"}]
    out, ex = drive(repo, [answer_block(failing, ["consider a table"]), CLEAN], steps=2)
    assert request_kinds(ex)[:4] == ["step", "judge", "retry", "judge"]
    assert [b["used"] for b in budgets(repo)] == [1]
    assert out.exit_code is not ExitCode.PAUSED, out.message


def test_jdg_ac21_a_remark_reaches_the_next_unit_and_the_retry_as_a_note(repo: Path) -> None:  # AC 3
    _, ex = drive(repo, [answer_block([MET, MET], ["name the release date in the title"])], steps=2)
    later = prompts(ex, "step")[1]  # the next unit's first attempt
    assert "## Notes from the previous review" in later and "name the release date in the title" in later


def test_jdg_ac21_a_remark_reaches_the_retry_of_the_same_unit(repo: Path) -> None:  # AC 3
    failing = [MET, {"status": "UNMET", "fix": "write the second part"}]
    _, ex = drive(repo, [answer_block(failing, ["consider a table"]), CLEAN], steps=2)
    (retry,) = prompts(ex, "retry")
    assert "consider a table" in retry


def test_jdg_b29_remarks_that_are_no_list_of_lines_are_read_or_dropped(repo: Path) -> None:
    out, _ = drive(repo, [answer_block([MET, MET], "one remark as text")], steps=2)
    assert out.exit_code is not ExitCode.PAUSED
    assert judgements(repo)[0]["remarks"] == ["one remark as text"]


# -- the owner of a defect (JDG-B31, JDG-B32) ----------------------------------------------------------------


def test_jdg_ac22_a_block_whose_place_the_judge_cannot_tell_asks_a_person(repo: Path) -> None:  # AC 4
    unknown = [MET, {"status": "PARTIAL", "place": "", "owner": "unknown", "fix": "find where the date is wrong"}]
    out, ex = drive(repo, [answer_block(unknown)], steps=2)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "no_place"
    assert request_kinds(ex) == ["step", "judge"]  # no retry of the step
    assert not budgets(repo)  # no retry spent
    assert judgements(repo)[0]["marks"] == {"c-two": {"owner": "unknown"}}
    done = resume(two_blockers(), "T-1", repo, registry(ex), decision="proceed", settings=NO_SLEEP)
    assert done.exit_code is not ExitCode.PAUSED, done.message  # a person answered; the run goes on


def test_jdg_ac22_a_block_owned_by_the_criterion_asks_a_person(repo: Path) -> None:  # AC 4
    owned = [MET, {"status": "UNMET", "owner": "criterion", "fix": "the criterion asks for a file no step writes"}]
    out, ex = drive(repo, [answer_block(owned)], steps=2)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "criterion"
    assert request_kinds(ex) == ["step", "judge"] and not budgets(repo)


def test_jdg_ac22_a_block_of_the_step_beside_one_of_unknown_place_is_retried(repo: Path) -> None:  # AC 4
    mixed = [{"status": "UNMET", "fix": "write the first part"}, {"status": "PARTIAL", "owner": "unknown"}]
    out, ex = drive(repo, [answer_block(mixed), CLEAN], steps=3)
    assert request_kinds(ex)[:3] == ["step", "judge", "retry"]
    assert out.exit_code is not ExitCode.PAUSED, out.message


def test_jdg_ac22_an_owner_left_out_is_the_steps_and_retries_as_before(repo: Path) -> None:  # AC 5
    out, ex = drive(repo, [answer_block([MET, {"status": "PARTIAL", "fix": "add the date"}]), CLEAN], steps=3)
    assert request_kinds(ex)[:3] == ["step", "judge", "retry"]
    assert judgements(repo)[0]["marks"] == {}


def test_jdg_ac23_the_answer_format_asks_for_place_owner_and_remarks(repo: Path) -> None:  # AC 3, AC 4
    _, ex = drive(repo, [CLEAN], steps=2)
    prompt = prompts(ex, "judge")[0]
    assert '"owner": "step"' in prompt and '"remarks": []' in prompt
    assert "Only a defect at a place in this step's artifact retries the step." in prompt
    assert "never changes the verdict" in prompt and "`unknown` (you cannot tell where the defect is)" in prompt


# -- what stays as it was (AC 5) -----------------------------------------------------------------------------


def test_an_unverifiable_blocker_with_an_unknown_owner_is_still_an_unresolved_gap(repo: Path) -> None:  # AC 5
    out, _ = drive(repo, [answer_block([MET, {"status": "UNVERIFIABLE", "owner": "unknown"}])], steps=2)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "unresolved_gap"


def test_an_unreadable_judgement_with_remarks_elsewhere_is_still_unparsed(repo: Path) -> None:  # AC 5
    out, ex = drive(repo, ["no block here", "still no block"], steps=2)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "unparsed"
    assert request_kinds(ex) == ["step", "judge", "judge_reask"]
