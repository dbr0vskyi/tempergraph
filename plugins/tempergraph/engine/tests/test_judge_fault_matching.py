"""A named judge-fault finding matches the issue of its pause's catch-all finding (JFF-AC6).

Against a fake code host; no live session, no real code host."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.executors.standins import answer, standin
from tempergraph.improve import causes, child, filing, record
from tempergraph.improve.codehost import LOOP_LABEL, MemoryCodeHost
from tempergraph.improve.record import read_findings, write_findings
from tempergraph.store.layout import state_root_path

from .test_run import registry

WF = "demo"
REPO = "team/notes"
CATCH_ALL = {"judge_unread_place": "escalation:unread_place", "judge_unverifiable": "gap_escalation",
             "judge_repeated_block": "escalation:block_repeat"}


def finding(task: str, cause: str, request: int, unit: str = "draft") -> dict[str, Any]:
    return {"kind": "finding", "thread": f"{WF}/{task}", "workflow": WF, "workflow_version": "v1", "machine": "m1",
            "segment_exit": 3, "unit": unit, "cause": cause, "class": "fault", "side": "workflow", "count": 1,
            "remedy": causes.cause_of(cause).remedy, "failed": [cause.partition(":")[2]] if ":" in cause else [],
            "request_digest": f"r{request}", "fingerprint": record.fingerprint("workflow", WF, cause, unit),
            "at": datetime.now(UTC).isoformat(timespec="seconds")}


def seeded(base: str, *, closed_days_ago: int | None = None) -> MemoryCodeHost:
    """A host holding the loop issue of the catch-all finding of `base`'s pause, open or closed as not planned."""
    f = finding("X", CATCH_ALL[base], 0)
    body = (f"<!-- {filing.marker(f['fingerprint'])} -->\n<!-- tempergraph:cause={filing.cause_key(f)} -->\n")
    host = MemoryCodeHost()
    host.issues.append({"repo": REPO, "number": 1, "title": "catch-all", "body": body, "labels": [LOOP_LABEL],
                        "state": "open", "url": f"https://example.test/{REPO}/issues/1",
                        "created_at": datetime.now(UTC).isoformat()})
    if closed_days_ago is not None:
        host.close(REPO, 1, "not_planned", (datetime.now(UTC) - timedelta(days=closed_days_ago)).isoformat())
    return host


def seeded_named(base: str) -> MemoryCodeHost:
    """A host holding the loop issue that the named finding of `base`'s pause filed before its catch-all."""
    f = finding("X", f"{base}:c1", 0)
    host = seeded(base)
    host.issues[0]["body"] = f"<!-- {filing.marker(f['fingerprint'])} -->\n<!-- tempergraph:cause={filing.cause_key(f)} -->\n"
    return host


def run_loop(repo: Path, host: MemoryCodeHost, base: str, dry_run: bool = False, catch_all: bool = False,
             which: tuple[str, ...] | None = None, prefix: str = "R", keyless: bool = False) -> list[dict[str, Any]]:
    """Three threads under three requests, each with the findings of `which` ("named", "catch"), then the loop child
    over the last thread: one pass of the filing over all of them. A `keyless` catch-all has no key id."""
    which = which or (("catch",) if catch_all else ("named",))
    root = state_root_path(repo)
    for n in range(1, 4):
        lines = []
        if "named" in which:
            lines.append(finding(f"{prefix}-{n}", f"{base}:c1", n))
        if "catch" in which:  # a real catch-all finding of the pause names the criteria of the named ones
            lines.append({**finding(f"{prefix}-{n}", CATCH_ALL[base], n), "named": [] if keyless else ["c1"],
                          "failed": ["c1"]})
        write_findings(root, WF, f"{prefix}-{n}", f"{WF}/{prefix}-{n}", lines)
    task = f"{prefix}-3"
    lines = read_findings(root, WF, task)
    ticket: dict[str, Any] = {"ticket_id": f"w-{task}", "thread": f"{WF}/{task}", "workflow": WF, "task_id": task,
                              "state_root": str(root), "issue_repository": REPO, "dry_run": dry_run,
                              "executor": "claude", "fingerprints": sorted({x["fingerprint"] for x in lines}),
                              "declared": ["c1", "c2"],  # as a run's ticket holds its criterion ids, so a title shows them
                              "lenses": {"friction": True, "outcome": False}}

    def friction_judge(req: Any) -> Any:  # attributes each finding it is asked about (a catch-all; never a named one)
        asked = [ln.split("`")[1] for ln in req.prompt.splitlines() if ln.startswith("- `") and "cause" in ln]
        rows = [{"fingerprint": fp, "confidence": 0.9, "attributed": True} for fp in asked]
        return answer("```json\n" + json.dumps({"findings": rows}) + "\n```", session_id="loop")

    return child.process(ticket, registry(standin("claude", judges=[friction_judge])), host)["results"]


def test_jff_ac6_the_catch_all_finding_of_each_pause_reason_sits_beside_the_named_one() -> None:
    """JFF-AC6: the three pause reasons keep their catch-all causes."""
    recs = [{"kind": "judgement", "unit": "u", "item": None, "attempt": 1, "blockers": ["c1"],
             "statuses": [{"n": 1, "id": "c1", "status": "UNVERIFIABLE"}]}]
    for reason, base in (("unresolved_gap", "judge_unverifiable"), ("unread_place", "judge_unread_place"),
                         ("block_repeat", "judge_repeated_block")):
        pause = {"kind": "pause", "unit": "u", "item": None, "pause_kind": "escalation", "reason": reason,
                 "block_repeat": [{"criterion": "c1", "visits": [{"visit": 1}, {"visit": 2}]}]}
        found = {f["cause"] for f in causes.derive([*recs, pause])}
        assert CATCH_ALL[base] in found and f"{base}:c1" in found


@pytest.mark.parametrize("base", sorted(CATCH_ALL))
def test_jff_ac6_a_named_finding_comments_on_the_open_issue_of_its_catch_all(repo: Path, base: str) -> None:
    """AC 7, JFF-AC6: no second issue opens."""
    host = seeded(base)
    run_loop(repo, host, base)
    assert len(host.issues) == 1
    assert [c["number"] for c in host.comments] == [1]


def test_jff_ac6_a_named_finding_is_muted_by_the_catch_all_issue_closed_as_not_planned(repo: Path) -> None:
    """JFF-AC6: closed 10 days before, the finding is recorded muted with that issue's URL."""
    host = seeded("judge_unread_place", closed_days_ago=10)
    results = run_loop(repo, host, "judge_unread_place")
    assert len(host.issues) == 1 and not host.comments
    assert [r["op"] for r in results] == ["muted"]
    assert results[0]["url"] == f"https://example.test/{REPO}/issues/1"


def test_jff_ac6_with_no_catch_all_issue_the_named_finding_opens_one_with_its_own_lines(repo: Path) -> None:
    """JFF-AC6: its own fingerprint and cause lines are in the new issue."""
    host = MemoryCodeHost()
    run_loop(repo, host, "judge_unread_place")
    (issue,) = host.issues
    f = finding("R-3", "judge_unread_place:c1", 3)
    assert filing.marker(f["fingerprint"]) in issue["body"] and filing.cause_key(f) in issue["body"]


def test_jff_ac6_a_dry_run_decides_the_same(repo: Path) -> None:
    """JFF-AC6: the dry run says it would comment, and writes nothing."""
    host = seeded("judge_unread_place")
    results = run_loop(repo, host, "judge_unread_place", dry_run=True)
    assert len(host.issues) == 1 and not host.comments
    assert not any(r.get("op") == "would_file" for r in results)
    assert any(r.get("op") == "would_comment" for r in results)


@pytest.mark.parametrize("base", sorted(CATCH_ALL))
def test_jff_ac6_the_catch_all_finding_comments_on_the_open_issue_of_its_named_finding(repo: Path, base: str) -> None:
    """JFF-B11 whichever filed first: no second issue opens, and the catch-all does file when no issue exists."""
    control = MemoryCodeHost()
    run_loop(repo, control, base, catch_all=True)
    assert len(control.issues) == 1  # the catch-all files by its own count, so the next assertion is not empty
    host = seeded_named(base)
    run_loop(repo, host, base, catch_all=True)
    assert len(host.issues) == 1
    assert [c["number"] for c in host.comments] == [1]


def names_both(host: MemoryCodeHost, base: str) -> bool:
    """The one issue and its comments hold the fingerprint of the named finding and that of its catch-all."""
    text = json.dumps([host.issues, host.comments])
    return all(filing.marker(finding("R-3", c, 3)["fingerprint"]) in text for c in (f"{base}:c1", CATCH_ALL[base]))


@pytest.mark.parametrize("base", sorted(CATCH_ALL))
def test_jff_b11_both_findings_of_one_pause_in_one_pass_open_one_issue(repo: Path, base: str) -> None:
    """The open list is read once per pass, so the issue the first create opened is found by the second finding."""
    host = MemoryCodeHost()
    run_loop(repo, host, base, which=("named", "catch"))
    assert len(host.issues) == 1
    assert names_both(host, base)


@pytest.mark.parametrize("base", sorted(CATCH_ALL))
def test_jff_b11_the_catch_all_in_a_later_pass_joins_the_issue_the_named_finding_opened(repo: Path, base: str) -> None:
    host = MemoryCodeHost()
    run_loop(repo, host, base, which=("named",), prefix="N")
    run_loop(repo, host, base, which=("catch",), prefix="C")
    assert len(host.issues) == 1 and host.comments


@pytest.mark.parametrize("base", sorted(CATCH_ALL))
def test_jff_b11_the_named_finding_in_a_later_pass_joins_the_issue_the_catch_all_opened(repo: Path, base: str) -> None:
    host = MemoryCodeHost()
    run_loop(repo, host, base, which=("catch",), prefix="C")
    run_loop(repo, host, base, which=("named",), prefix="N")
    assert len(host.issues) == 1 and host.comments


@pytest.mark.parametrize("base", sorted(CATCH_ALL))
def test_jff_ac8_a_catch_all_of_another_criterion_does_not_take_the_named_finding(repo: Path, base: str) -> None:
    """JFF-AC8 (JFF-B13): the catch-all's key id is `c2`, so the named finding of `c1` opens its own issue."""
    other = {**finding("X", CATCH_ALL[base], 0), "named": ["c2"], "failed": ["c2"]}
    host = seeded(base)
    host.issues[0]["body"] = (f"<!-- {filing.marker(other['fingerprint'])} -->\n"
                              f"<!-- tempergraph:cause={filing.cause_key(other)} -->\n")
    run_loop(repo, host, base)
    assert len(host.issues) == 2 and not host.comments


@pytest.mark.parametrize("base", sorted(CATCH_ALL))
def test_jff_ac8_a_named_issue_closed_as_not_planned_mutes_the_catch_all(repo: Path, base: str) -> None:
    """JFF-AC8 (JFF-B13): closed 5 days before with no named duplicate."""
    host = seeded_named(base)
    host.close(REPO, 1, "not_planned", (datetime.now(UTC) - timedelta(days=5)).isoformat())
    results = run_loop(repo, host, base, catch_all=True)
    assert len(host.issues) == 1 and [r["op"] for r in results] == ["muted"]


@pytest.mark.parametrize("base", sorted(CATCH_ALL))
@pytest.mark.parametrize("closed", [False, True])
def test_jff_ac8_a_catch_all_with_no_key_id_meets_the_issue_of_a_named_finding(repo: Path, base: str,
                                                                               closed: bool) -> None:
    """JFF-AC8 (JFF-B13): open, the named issue takes the sighting; closed as not planned 5 days before, it mutes."""
    host = MemoryCodeHost()
    run_loop(repo, host, base, which=("named",), prefix="N")
    if closed:
        host.close(REPO, host.issues[0]["number"], "not_planned",
                   (datetime.now(UTC) - timedelta(days=5)).isoformat())
    results = run_loop(repo, host, base, which=("catch",), prefix="C", keyless=True)
    assert len(host.issues) == 1
    if closed:
        assert [r["op"] for r in results] == ["muted"]
    else:
        assert host.comments


def test_jff_b11_a_defect_record_finding_and_a_judge_fault_finding_of_one_criterion_stay_two_causes() -> None:
    """The defect finding of a criterion and the judge fault finding of the same criterion at one unit are told apart
    by cause, fingerprint and cause key, so no issue of one is matched to the other."""
    defect, fault = finding("T", "defect:stray_file:c1", 1), finding("T", "judge_unread_place:c1", 1)
    assert defect["fingerprint"] != fault["fingerprint"] and filing.cause_key(defect) != filing.cause_key(fault)
