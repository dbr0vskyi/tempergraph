"""The facts a report leaves in the state root: kind, repository, cause, time, number and link (LFS-B16, LFS-AC16)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tempergraph.improve import filing, reports
from tempergraph.improve.codehost import MemoryCodeHost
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


def test_a_ledger_line_that_cannot_be_read_is_skipped(tmp_path: Path) -> None:  # LFS-AC16
    d = decision()
    reports.record_filing(tmp_path, [d], [{"op": "filed", "url": f"https://example.test/{REPO}/issues/4",
                                           "fingerprint": d.candidate.finding["fingerprint"], "repo": REPO}],
                          [], NOW, held=False, dry_run=False)
    with open(tmp_path / "reports.jsonl", "a", encoding="utf-8") as fh:
        fh.write("{not json\n[1, 2]\n")
    rows = reports.ledger_rows(tmp_path)
    assert len(rows) == 1 and rows[0]["number"] == 4
