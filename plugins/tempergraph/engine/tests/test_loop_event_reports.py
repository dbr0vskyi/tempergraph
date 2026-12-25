"""One report for one event (OEV-AC2 to OEV-AC7, OEV-AC9, OEV-AC10), filed to a memory code host."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import filing
from tempergraph.improve.codehost import LOOP_LABEL, MemoryCodeHost
from tempergraph.improve.filing import Candidate, Decision, Outbox

from .test_filing import finding

REPO = "team/notes"
ENGINE_REPO = filing.ENGINE_REPOSITORY
CANARY = "CANARY-7f3a-free-text"


def fp(n: int) -> str:
    return f"{n:016x}"


def d(cause: str, n: int, events: list[int] | None, *, side: str = "workflow", thread: str = "demo/T-1",
      unit: str = "u", action: str = "file", repo: str | None = None, count: int = 2) -> Decision:
    f = finding(cause=cause, fingerprint=fp(n), thread=thread, unit=unit, side=side, count=count,
                failed=[cause.partition(":")[2] or "c-fixture"], note=CANARY,
                **({"events": events} if events is not None else {}))
    where = repo or (ENGINE_REPO if side == "engine" else REPO)
    declared = {"workflow": "demo", "units": [unit], "criteria": ["c1", "c2", "a", "x", "c-fixture"]}
    return Decision(action=action, reason="fault", candidate=Candidate(finding=f, declared=declared),
                    repo=where if action == "file" else None)


def seed_closed(host: MemoryCodeHost, decision: Decision, reason: str = "not_planned", days: int = 5) -> None:
    f = decision.candidate.finding
    body = f"<!-- {filing.marker(f['fingerprint'])} -->\n<!-- tempergraph:cause={filing.cause_key(f)} -->\n"
    n = len(host.issues) + 1
    host.issues.append({"repo": REPO, "number": n, "title": "old", "body": body, "labels": [LOOP_LABEL],
                        "state": "open", "url": f"https://example.test/{REPO}/issues/{n}",
                        "created_at": datetime.now(UTC).isoformat()})
    host.close(REPO, n, reason, (datetime.now(UTC) - timedelta(days=days)).isoformat())


def seed_open(host: MemoryCodeHost, decision: Decision) -> None:
    seed_closed(host, decision)
    host.reopen(REPO, len(host.issues))


def file_all(host: MemoryCodeHost, tmp: Path, *ds: Decision, earlier: list[dict[str, Any]] | None = None,
             dry_run: bool = False) -> list[dict[str, Any]]:
    return filing.file(list(ds), host, Outbox.at(tmp), dry_run=dry_run, earlier=earlier)


def summary(body: str) -> str:
    return body.split("## Summary\n", 1)[1].split("\n## ", 1)[0]


def ops(results: list[dict[str, Any]]) -> dict[str, str]:
    return {str(r["fingerprint"]): str(r["op"]) for r in results if r.get("fingerprint")}


def four(**kw: Any) -> list[Decision]:
    """One pause: a failing criterion, a trip back, a spent budget and one more finding, all of event 9."""
    return [d("retries_spent", 3, [9], **kw), d("judge_blocked:c1", 1, [4, 9], **kw), d("trip_back:a", 2, [4], **kw),
            d("no_change", 4, [9], **kw)]


def test_oev_ac2_one_pause_with_four_findings_is_one_issue_under_the_leading_cause(tmp_path: Path) -> None:
    """AC 1, OEV-AC2, OEV-AC6: one issue under the criterion; the others `grouped` with its URL and named under
    `## Summary` in ids and numbers only; no hidden line of a following finding; no free text."""
    host = MemoryCodeHost()
    results = file_all(host, tmp_path, *four())
    assert len(host.issues) == 1 and not host.comments
    issue = host.issues[0]
    url = issue["url"]
    assert "judge_blocked:c1" in issue["title"]
    assert ops(results) == {fp(1): "filed", fp(2): "grouped", fp(3): "grouped", fp(4): "grouped"}
    assert all(r["url"] == url for r in results)
    named = summary(issue["body"])
    for cause in ("trip_back:a", "retries_spent", "no_change"):
        assert cause in named
    for other in (fp(2), fp(3), fp(4)):
        assert other not in issue["body"]
    assert filing.cause_key(four()[2].candidate.finding) not in issue["body"]
    assert CANARY not in issue["body"]


def test_oev_ac3_two_sides_of_one_pause_make_two_reports_and_a_held_finding_is_named_in_neither(tmp_path: Path) -> None:
    """OEV-AC3: an engine and a workflow finding of one pause file one issue each; a finding made from no event is
    filed alone."""
    host = MemoryCodeHost()
    held = d("retry_burst", 5, [9], action="record")
    results = file_all(host, tmp_path, d("judge_blocked:c1", 1, [9]), d("resume_no_progress", 2, [9], side="engine"),
                       d("outcome_unmet:x", 3, None), held)
    assert sorted(i["repo"] for i in host.issues) == sorted([REPO, ENGINE_REPO, REPO])
    assert len(host.issues) == 3
    assert ops(results)[fp(5)] == "recorded"
    assert not any("retry_burst" in i["body"] for i in host.issues)


def test_oev_ac4_a_later_finding_of_a_reported_event_follows_its_open_report(tmp_path: Path) -> None:
    """OEV-AC4, OEV-AC9: the later exit's finding is counted on the report's issue and opens none, though its cause
    has no issue; an engine-side finding of the event does not follow a workflow report; one whose report's issue is
    closed is routed on its own."""
    host = MemoryCodeHost()
    first = file_all(host, tmp_path, d("judge_blocked:c1", 1, [9]), d("retries_spent", 2, [9]))
    assert len(host.issues) == 1
    earlier = [{**r, "thread": "demo/T-1", "side": "workflow", "workflow": "demo", "repository": REPO,
                "events": [9], "cause_key": "k"} for r in first if r["op"] == "filed"]
    again = file_all(host, tmp_path, d("no_change", 3, [9], thread="demo/T-1"), earlier=earlier)
    assert len(host.issues) == 1 and len(host.comments) == 1 and host.comments[0]["number"] == 1
    assert ops(again)[fp(3)] in ("commented", "comment_edited", "grouped")
    engine = file_all(host, tmp_path, d("resume_no_progress", 4, [9], side="engine"), earlier=earlier)
    assert len(host.issues) == 2 and ops(engine)[fp(4)] == "filed"
    host.close(REPO, 1, "completed", datetime.now(UTC).isoformat())
    own = file_all(host, tmp_path, d("tool_access:x", 5, [9]), earlier=earlier)
    assert ops(own)[fp(5)] == "filed" and len(host.issues) == 3


def test_oev_ac4_a_follower_of_a_waiting_create_is_named_when_it_opens(tmp_path: Path) -> None:
    """OEV-AC4: the report's create waits; a later finding of the event is recorded `grouped` with no URL and named
    in the queued body; once the host accepts, one issue names both."""
    host = MemoryCodeHost()
    host.down = True
    file_all(host, tmp_path, d("judge_blocked:c1", 1, [9]))
    assert not host.issues and len(Outbox.at(tmp_path).entries()) == 1
    later = file_all(host, tmp_path, d("no_change", 2, [9]))
    row = next(r for r in later if r.get("fingerprint") == fp(2))
    assert row["op"] == "grouped" and not row.get("url")
    host.down = False
    file_all(host, tmp_path)
    assert len(host.issues) == 1
    assert "no_change" in summary(host.issues[0]["body"])


def test_oev_ac5_equal_failures_are_led_by_the_tracked_one_then_text_order(tmp_path: Path) -> None:
    """OEV-AC5: of two failing criteria of one pause the one with an open issue leads and takes the sighting; with
    none the first in text order leads."""
    host = MemoryCodeHost()
    seed_open(host, d("judge_blocked:c2", 2, None))
    file_all(host, tmp_path, d("judge_blocked:c1", 1, [9]), d("judge_blocked:c2", 2, [9]))
    assert len(host.issues) == 1 and [c["number"] for c in host.comments] == [1]
    fresh = MemoryCodeHost()
    file_all(fresh, tmp_path / "b", d("judge_blocked:c2", 2, [9]), d("judge_blocked:c1", 1, [9]))
    assert len(fresh.issues) == 1 and "judge_blocked:c1" in fresh.issues[0]["title"]


def test_oev_ac5_a_group_opens_a_new_issue_for_a_leader_closed_as_completed(tmp_path: Path) -> None:
    """OEV-AC5: the leading cause's issue closed as completed makes a new issue that names it as a possible
    regression, whatever issue a following cause has."""
    host = MemoryCodeHost()
    seed_closed(host, d("judge_blocked:c1", 1, None), reason="completed")
    seed_open(host, d("trip_back:a", 2, None))
    file_all(host, tmp_path, d("judge_blocked:c1", 1, [9]), d("trip_back:a", 2, [9]))
    assert len(host.issues) == 3 and "Possible regression of #1" in host.issues[2]["body"]
    assert not host.comments


def test_oev_ac7_a_muted_leader_gives_way_and_a_muted_group_publishes_nothing(tmp_path: Path) -> None:
    """OEV-AC7: a muted criterion gives way to a second one that is recorded `muted`; with no second one the whole
    group is `muted` and nothing is published; a muted following cause is `muted` and not named."""
    host = MemoryCodeHost()
    seed_closed(host, d("judge_blocked:c1", 1, None))
    got = file_all(host, tmp_path, d("judge_blocked:c1", 1, [9]), d("judge_blocked:c2", 2, [9]))
    assert ops(got) == {fp(1): "muted", fp(2): "filed"} and "judge_blocked:c2" in host.issues[-1]["title"]
    assert "judge_blocked:c1" not in summary(host.issues[-1]["body"])
    quiet = MemoryCodeHost()
    seed_closed(quiet, d("judge_blocked:c1", 1, None))
    before = len(quiet.issues)
    got = file_all(quiet, tmp_path / "q", d("judge_blocked:c1", 1, [9]), d("trip_back:a", 2, [9]), d("no_change", 3, [9]))
    assert ops(got) == {fp(1): "muted", fp(2): "muted", fp(3): "muted"}
    assert len(quiet.issues) == before and not quiet.comments
    trailing = MemoryCodeHost()
    seed_closed(trailing, d("trip_back:a", 2, None))
    got = file_all(trailing, tmp_path / "t", d("judge_blocked:c1", 1, [9]), d("trip_back:a", 2, [9]))
    assert ops(got) == {fp(1): "filed", fp(2): "muted"} and "trip_back" not in summary(trailing.issues[-1]["body"])


def test_oev_ac9_a_following_finding_is_routed_by_no_question_of_its_own(tmp_path: Path) -> None:
    """OEV-AC9, OEV-AC10: a following finding whose cause was closed as completed opens no issue and one with an
    open issue gets no comment; a finding of no shared event is routed by the questions on its own."""
    host = MemoryCodeHost()
    seed_closed(host, d("trip_back:a", 2, None), reason="completed")
    seed_open(host, d("no_change", 3, None))
    got = file_all(host, tmp_path, d("judge_blocked:c1", 1, [9]), d("trip_back:a", 2, [9]), d("no_change", 3, [9]),
                   d("tool_access:x", 4, [8]))
    assert ops(got)[fp(2)] == ops(got)[fp(3)] == "grouped"
    assert [i["number"] for i in host.issues] == [1, 2, 3, 4] and not host.comments
    assert ops(got)[fp(4)] == "filed"


def test_oev_ac10_an_open_issue_takes_the_sighting_over_an_earlier_close(tmp_path: Path) -> None:
    """OEV-AC10: the open issue of the cause takes the sighting; nothing is muted."""
    host = MemoryCodeHost()
    seed_closed(host, d("judge_blocked:c1", 1, None))
    seed_open(host, d("judge_blocked:c1", 1, None))
    got = file_all(host, tmp_path, d("judge_blocked:c1", 1, [9]))
    assert ops(got)[fp(1)] in ("commented", "comment_edited") and len(host.issues) == 2


def test_oev_ac11_a_dry_run_groups_each_follower_as_a_filing_does(tmp_path: Path) -> None:
    """OEV-AC11: a dry run writes nothing, records the leader `would_file` with one draft and each follower `grouped`."""
    host = MemoryCodeHost()
    drafts = filing.Drafts(tmp_path / "drafts", "t")
    got = filing.file(four(), host, Outbox.at(tmp_path), dry_run=True, drafts=drafts)
    assert not host.issues and not host.comments
    assert sorted(r["op"] for r in got) == ["grouped"] * 3 + ["would_file"] and len(got) == 4
    assert len({r["draft"] for r in got if "draft" in r}) == 1 and not [r for r in got if r["op"] == "grouped" and "draft" in r]
    real = filing.file(four(), MemoryCodeHost(), Outbox.at(tmp_path / "real"))
    assert sorted(r["op"] for r in real) == ["filed", "grouped", "grouped", "grouped"]


def test_oev_ac12_a_leader_that_stops_leaves_its_followers_a_report_of_their_own(tmp_path: Path) -> None:
    host = MemoryCodeHost()
    ds = four()
    seed_closed(host, ds[1], "duplicate")  # the leading criterion's issue, closed as a duplicate
    host.add_comment(REPO, 1, "no number here", "person", "2026-12-01T00:00:00+00:00")
    host.fail_comments = 50  # its comments cannot be read twice: the binding is unreadable and the leader stops
    got = file_all(host, tmp_path, *ds)
    assert {r["fingerprint"] for r in got if r.get("fingerprint")} == {fp(1), fp(2), fp(3), fp(4)}
    assert [r["op"] for r in got if r.get("fingerprint") == fp(1)] == ["binding_unreadable"]
    assert ops(got)[fp(2)] == "filed" and {ops(got)[fp(3)], ops(got)[fp(4)]} == {"grouped"}
    assert len(host.issues) == 2


def test_oev_ac12_a_value_only_a_follower_brings_does_not_take_the_leader_down(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    real = filing._follower_rows

    def rows(followers: Any, section: str, collector: Any = None) -> Any:
        out = real(followers, section, collector)
        if collector is not None and any(x.candidate.finding.get("fingerprint") == fp(2) for x in followers):
            collector.emit("summary", "unit", "not an id @ all")
        return out

    monkeypatch.setattr(filing, "_follower_rows", rows)
    host = MemoryCodeHost()
    got = file_all(host, tmp_path, *four())
    by = {r["fingerprint"]: r["op"] for r in got if r.get("fingerprint")}
    assert by[fp(1)] == "filed" and by[fp(3)] == "grouped" and by[fp(2)] in ("refused_value", "undeclared_field")
    assert len(host.issues) == 1 and "trip_back" not in host.issues[0]["body"]


def test_oev_ac13_a_second_failure_stands_under_failed_at_the_same_time(tmp_path: Path) -> None:
    host = MemoryCodeHost()
    ds = [d("judge_blocked:c1", 1, [9]), d("judge_blocked:c2", 2, [9]), d("trip_back:a", 3, [9])]
    file_all(host, tmp_path, *ds)
    (issue,) = host.issues
    rows = summary(issue["body"])
    assert "Failed at the same time: `judge_blocked:c2`" in rows and "Followed from this: `trip_back:a`" in rows
    assert "Followed from this: `judge_blocked:c2`" not in rows
    # a later sighting counts the failure at the same time on the running comment
    file_all(host, tmp_path, d("judge_blocked:c1", 1, [10], thread="demo/T-2"), d("judge_blocked:c2", 2, [10], thread="demo/T-2"))
    comment = host.thread[-1]["text"] if host.thread else ""
    assert "Failed at the same time: `judge_blocked:c2`" in comment and "(sightings: 1)" in comment
    # seen alone, the second failure opens an issue of its own
    alone = MemoryCodeHost()
    file_all(alone, tmp_path / "alone", d("judge_blocked:c2", 2, [11]))
    assert len(alone.issues) == 1 and "judge_blocked:c2" in alone.issues[0]["title"]
