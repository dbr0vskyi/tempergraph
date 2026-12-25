"""The facts a report leaves in the state root: kind, repository, cause, time, number and link (LFS-B16, LFS-AC16)."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from typing import Any

from tempergraph.improve import filing, reports
from tempergraph.improve.codehost import CodeHostError, MemoryCodeHost
from tempergraph.improve.filing import Outbox, decide

from .test_filing import NOW, friction

REPO = "team/notes"


def decision(**kw: Any) -> filing.Decision:
    return decide(friction(**kw), [], REPO)


def by_cause(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {str(r["cause"]): r for r in rows}


def test_a_filing_leaves_a_row_for_each_report_and_a_waiting_create_sent_later_is_one_row(tmp_path: Path) -> None:
    # LFS-AC16
    root = tmp_path / "state"
    home = tmp_path / "home"
    host = MemoryCodeHost(clock=lambda: NOW)
    opened = decision()
    comment_on = decision(cause="other_cause", fingerprint="1111222233334444")
    capped = decision(cause="third_cause", fingerprint="5555666677778888")
    host.issues.append({"repo": REPO, "number": 1, "title": "t", "body": filing.body(comment_on),
                        "labels": ["tempergraph-loop"], "state": "open", "url": f"https://example.test/{REPO}/issues/1"})
    box = Outbox.at(root)
    before = box.entries()
    results = filing.file([opened, comment_on, capped], host, box, now=NOW, issue_cap=1, home=home)
    reports.record_filing(root, [opened, comment_on, capped], results, before, NOW, held=False, dry_run=False)

    got = by_cause(reports.ledger_rows(root))
    assert set(got) == {"retry_burst", "other_cause", "third_cause"}
    new = got["retry_burst"]
    assert (new["state"], new["kind"], new["repo"], new["at"]) == ("sent", "new issue", REPO, NOW.isoformat())
    assert new["number"] == 2 and new["url"] == f"https://example.test/{REPO}/issues/2"
    com = got["other_cause"]
    assert (com["state"], com["kind"], com["repo"], com["number"]) == ("sent", "comment", REPO, 1)
    assert str(com["url"]).startswith(f"https://example.test/{REPO}/issues/1")
    wait = got["third_cause"]
    assert (wait["state"], wait["kind"], wait["repo"]) == ("waiting", "new issue", REPO)
    assert "number" not in wait and "url" not in wait

    before = box.entries()
    assert len(before) == 1
    later = filing.file([], host, box, now=NOW, issue_cap=3, home=home)
    reports.record_filing(root, [], later, before, NOW, held=False, dry_run=False)
    rows = reports.ledger_rows(root)
    mine = [r for r in rows if r["cause"] == "third_cause"]
    assert len(mine) == 1 and mine[0]["state"] == "sent"
    assert mine[0]["number"] == host.issues[-1]["number"] and mine[0]["url"] == host.issues[-1]["url"]
    assert len(rows) == 3


def test_waiting_reports_read_the_outbox_with_the_cause_of_its_hidden_line(tmp_path: Path) -> None:  # LFS-AC16
    d = decision()
    box = Outbox.at(tmp_path)
    box.add({"op": "create", "repo": REPO, "title": "t", "body": filing.body(d), "labels": [], "fingerprint": "fp1",
             "queued_at": "2026-11-23T09:00:00+00:00"})
    box.add({"op": "comment", "repo": REPO, "number": 7, "body": "b", "fingerprint": "fp2",
             "queued_at": "2026-11-23T10:00:00+00:00"})
    box.add({"op": "reopen", "repo": REPO, "number": 7})
    rows = reports.waiting_reports(tmp_path)
    assert [r["kind"] for r in rows] == ["new issue", "comment"]  # a reopen is no report
    assert all(r["state"] == "waiting" for r in rows)
    assert rows[0]["cause"] == filing.cause_key(d.candidate.finding) and rows[0]["at"] == "2026-11-23T09:00:00+00:00"
    assert rows[1]["number"] == 7 and rows[1]["repo"] == REPO


class RefusingComments(MemoryCodeHost):
    """A code host that reads as usual and refuses every comment write."""

    def comment(self, repo: str, number: int, body: str) -> str:
        raise CodeHostError("refused")


def test_a_refused_comment_is_listed_as_a_waiting_comment_with_its_issue_number(tmp_path: Path) -> None:
    # LFS-AC16 (AC 2): the kind of a refused write is the kind of the entry the outbox now holds
    root = tmp_path / "state"
    host = RefusingComments(clock=lambda: NOW)
    d = decision()
    host.issues.append({"repo": REPO, "number": 7, "title": "t", "body": filing.body(d), "labels": ["tempergraph-loop"],
                        "state": "open", "url": f"https://example.test/{REPO}/issues/7"})
    box = Outbox.at(root)
    before = box.entries()
    results = filing.file([d], host, box, now=NOW, issue_cap=3, home=tmp_path / "home")
    assert [r["op"] for r in results] == ["queued"]
    reports.record_filing(root, [d], results, before, NOW, held=False, dry_run=False)

    (row,) = reports.ledger_rows(root)
    assert (row["state"], row["kind"], row["number"]) == ("waiting", "comment", 7)
    (listed,) = reports.listing([root])
    assert (listed["state"], listed["kind"], listed["repo"], listed["number"]) == ("waiting", "comment", REPO, 7)
    assert "new issue" not in reports.report_line(listed)
    assert len(reports.waiting_reports(root)) == 1


def test_a_refused_create_is_listed_as_a_waiting_new_issue(tmp_path: Path) -> None:  # LFS-AC16 (AC 2)
    root = tmp_path / "state"
    host = MemoryCodeHost(down=True)
    d = decision()
    box = Outbox.at(root)
    results = filing.file([d], host, box, now=NOW, issue_cap=3, home=tmp_path / "home")
    reports.record_filing(root, [d], results, [], NOW, held=False, dry_run=False)
    kinds = [(r["state"], r["kind"]) for r in reports.listing([root])]
    assert kinds == [("waiting", "new issue")] and len(reports.waiting_reports(root)) == 1


def test_a_report_that_waits_again_after_one_of_its_fingerprint_was_sent_is_listed(tmp_path: Path) -> None:
    # LFS-AC16, SIL-AC70 (AC 2): the listing and the summary's `waiting` (the outbox's reports) agree
    root = tmp_path / "state"
    home = tmp_path / "home"
    host = MemoryCodeHost(clock=lambda: NOW)
    d = decision()
    box = Outbox.at(root)
    first = filing.file([d], host, box, now=NOW, issue_cap=3, home=home)
    assert [r["op"] for r in first] == ["filed"]
    reports.record_filing(root, [d], first, [], NOW, held=False, dry_run=False)

    host.issues.clear()  # the finding recurs and its new create is held by the cap
    later = NOW + timedelta(hours=2)
    before = box.entries()
    second = filing.file([d], host, box, now=later, issue_cap=0, home=home)
    assert [r["op"] for r in second] == ["capped"]
    reports.record_filing(root, [d], second, before, later, held=False, dry_run=False)

    rows = reports.listing([root])
    assert sorted((r["state"], r["kind"]) for r in rows) == [("sent", "new issue"), ("waiting", "new issue")]
    waiting = [r for r in rows if r["state"] == "waiting"]
    assert len(waiting) == len(reports.waiting_reports(root)) == len(box.entries()) == 1
    assert [r["state"] for r in reports.ledger_rows(root)] == ["sent", "waiting"]


def test_a_waiting_row_is_not_collapsed_into_a_report_of_another_kind_of_the_same_fingerprint(
        tmp_path: Path) -> None:  # LFS-AC16 (AC 2)
    root = tmp_path / "state"
    d = decision()
    fp = d.candidate.finding["fingerprint"]
    reports.record_filing(root, [d], [{"op": "capped", "repo": REPO, "fingerprint": fp}], [], NOW,
                          held=False, dry_run=False)
    expired = {"op": "comment", "repo": REPO, "number": 3, "fingerprint": fp, "body": "b"}
    reports.record_filing(root, [d], [{"op": "outbox_dropped", "entry_kind": "comment", "reason": "expired",
                                       "repo": REPO, "number": 3, "fingerprint": fp}], [expired], NOW,
                          held=False, dry_run=False)
    assert [(r["state"], r["kind"]) for r in reports.ledger_rows(root)] == [
        ("waiting", "new issue"), ("withheld", "comment")]


def test_edited_running_comments_leave_comment_rows_on_bound_and_prebound_issues(tmp_path: Path) -> None:
    # LFS-AC16
    host = MemoryCodeHost(clock=lambda: NOW)
    host.create(REPO, "bug", "tempergraph:bind=demo/retry_burst", ["bug"])
    d = decision()
    for n, root in enumerate((tmp_path / "a", tmp_path / "a")):
        results = filing.file([d], host, Outbox.at(root), now=NOW + timedelta(hours=n), home=tmp_path / "home")
        reports.record_filing(root, [d], results, [], NOW + timedelta(hours=n), held=False, dry_run=False)
    rows = reports.ledger_rows(tmp_path / "a")
    assert [(r["state"], r["kind"], r["number"]) for r in rows] == [("sent", "comment", 1)] * 2
    host.fail_edit = 1  # a refused edit is a waiting comment
    results = filing.file([d], host, Outbox.at(tmp_path / "a"), now=NOW, home=tmp_path / "home")
    reports.record_filing(tmp_path / "a", [d], results, [], NOW, held=False, dry_run=False)
    assert [(r["kind"], r["number"]) for r in reports.waiting_reports(tmp_path / "a")] == [("comment", 1)]
    assert reports.ledger_rows(tmp_path / "a")[-1]["state"] == "waiting"


def test_a_ledger_line_that_cannot_be_read_is_skipped(tmp_path: Path) -> None:  # LFS-AC16
    d = decision()
    reports.record_filing(tmp_path, [d], [{"op": "filed", "url": f"https://example.test/{REPO}/issues/4",
                                           "fingerprint": d.candidate.finding["fingerprint"], "repo": REPO}],
                          [], NOW, held=False, dry_run=False)
    with open(tmp_path / "reports.jsonl", "a", encoding="utf-8") as fh:
        fh.write("{not json\n[1, 2]\n")
    rows = reports.ledger_rows(tmp_path)
    assert len(rows) == 1 and rows[0]["number"] == 4
