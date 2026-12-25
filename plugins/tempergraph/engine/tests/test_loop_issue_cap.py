"""The daily per-repository cap on the loop's new issues, in a filing (ICAP-AC3 to ICAP-AC7; task AC 2 to AC 4, AC 7, AC 8)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.improve import filing
from tempergraph.improve.codehost import LOOP_LABEL, MemoryCodeHost
from tempergraph.improve.filing import Decision, Outbox, decide

from .test_filing import friction
from .test_loop_title_key_ids import bare

REPO = "team/notes"
NOW = datetime(2026, 11, 24, 12, 0, tzinfo=UTC)


def causes(n: int) -> list[Decision]:
    """`n` findings, each of a cause of its own, so each would open one issue."""
    return [decide(friction(cause=f"cause_{i}", fingerprint=f"{i:016x}"), [], REPO) for i in range(n)]


def host_at(when: datetime = NOW, **kw: Any) -> MemoryCodeHost:
    return MemoryCodeHost(clock=lambda: when, **kw)


def run(ds: list[Decision], host: MemoryCodeHost, box: Outbox, cap: int | None,
        now: datetime = NOW) -> list[dict[str, Any]]:
    return filing.file(ds, host, box, issue_cap=cap, now=now)


def test_icap_ac15_no_cap_sends_every_create(tmp_path: Path) -> None:  # ICAP-AC15; AC 1
    host, box = host_at(), Outbox.at(tmp_path)
    res = run(causes(6), host, box, None)
    assert [r["op"] for r in res] == ["filed"] * 6 and len(host.issues) == 6
    assert not box.entries()


def test_icap_ac21_no_cap_keeps_a_create_while_a_list_cannot_be_read_and_sends_it_once(tmp_path: Path) -> None:
    # ICAP-AC21, LFS-AC18; AC 1: nothing waits for a cap, and no create goes unmatched and unmuted
    for name, kw in (("closed", {"fail_closed": 2}), ("open", {"fail_search": 2})):
        host, box = host_at(**kw), Outbox.at(tmp_path / name)
        res = run(causes(2), host, box, None)
        assert [r["op"] for r in res] == ["list_unreadable"] * 2 and not host.issues  # nothing is created
        assert all(r["list"] == name and r["repo"] == REPO and r["title"] and "issue_cap" not in r for r in res)
        assert set(res[0]) == {"op", "repo", "fingerprint", "title", "list"}  # ids and enums, no free text
        kept = box.entries()
        assert len(kept) == 2 and all(e["list_unreadable"] is True and "capped" not in e and e["queued_at"]
                                      for e in kept)
        first = [e["queued_at"] for e in kept]
        res = run(causes(2), host, box, None)  # the lists can be read again: each cause opens one issue, once
        assert [r["op"] for r in res] == ["redelivered", "redelivered", "commented", "commented"]
        assert len(host.issues) == 2 and not box.entries() and first == sorted(first)
        res = run(causes(2), host, box, None)
        # and never a second one: the next sighting edits the one comment of each cause (SAC-B2)
        assert [r["op"] for r in res] == ["comment_edited"] * 2 and len(host.issues) == 2


def test_icap_ac21_a_waiting_create_stays_while_a_list_cannot_be_read(tmp_path: Path) -> None:  # ICAP-AC21; AC 1
    for name, kw in (("closed", {"fail_closed": 2}), ("open", {"fail_search": 2})):
        host, box = host_at(), Outbox.at(tmp_path / name)
        assert [r["op"] for r in run(causes(1), host, box, 0)] == ["capped"]  # a cap keeps it at one filing
        queued = box.entries()[0]["queued_at"]
        for key, n in kw.items():
            setattr(host, key, n)
        (res,) = run([], host, box, None)  # no cap at the next: the list fails twice, so it is not sent
        assert res["op"] == "list_unreadable" and res["list"] == name and not host.issues
        (entry,) = box.entries()
        assert entry["list_unreadable"] is True and "capped" not in entry and entry["queued_at"] == queued
        (res,) = run([], host, box, None)
        assert res["op"] == "redelivered" and len(host.issues) == 1 and not box.entries()


def test_icap_ac21_a_muted_or_open_cause_is_decided_when_the_list_is_read_again(tmp_path: Path) -> None:
    # ICAP-AC21; AC 1: the kept create meets the mute and the match by cause that it could not meet before
    host, box = host_at(), Outbox.at(tmp_path)
    assert [r["op"] for r in run(causes(2), host, box, None)] == ["filed"] * 2
    host.close(REPO, 1, "not_planned", (NOW - timedelta(hours=1)).isoformat())
    host.fail_search = 2
    assert [r["op"] for r in run(causes(2), host, box, None)] == ["list_unreadable"] * 2 and len(host.issues) == 2
    res = run([], host, box, None)
    assert sorted((r["op"], r.get("reason")) for r in res) == [("commented", None), ("outbox_dropped", "muted")]
    assert len(host.issues) == 2 and not box.entries()


def test_icap_ac21_under_a_cap_an_unread_list_is_kept_as_before(tmp_path: Path) -> None:  # ICAP-AC21, ICAP-AC7; AC 2
    for name, kw in (("closed", {"fail_closed": 2}), ("open", {"fail_search": 2})):
        host, box = host_at(**kw), Outbox.at(tmp_path / name)
        res = run(causes(2), host, box, 5)
        assert [r["op"] for r in res] == ["capped"] * 2 and all(r["note"] == "count_unreadable" for r in res)
        assert not host.issues and all(e["capped"] is True and "list_unreadable" not in e for e in box.entries())


def test_lfs_ac18_the_summary_the_reports_and_a_dry_run_say_what_is_kept(tmp_path: Path) -> None:  # LFS-AC18, SIL-AC64
    from tempergraph.improve import loop_summary, reports

    host, box, ds = host_at(fail_search=2), Outbox.at(tmp_path), causes(2)
    res = run(ds, host, box, None)
    made = reports.record_filing(tmp_path, ds, res, [], NOW)
    assert [(r["state"], r["kind"]) for r in made] == [("waiting", reports.NEW_ISSUE)] * 2
    rows = reports.listing([tmp_path])
    assert [(r["state"], r.get("reason")) for r in rows] == [("waiting", "list_unreadable")] * 2
    assert all(reports.report_line(r, full=True).endswith("(list_unreadable)") for r in rows)
    s = loop_summary.build(tmp_path, "demo", "C-1", res, issue_cap="none", waiting=len(reports.waiting_reports(tmp_path)))
    assert (s["list_unreadable"], s["capped"], s["filed"], s["waiting"], s["issue_cap"]) == (2, 0, 0, 2, "none")
    assert "list_unreadable" not in loop_summary.build(tmp_path, "demo", "C-2", [{"op": "filed"}], issue_cap="none")
    before = box.entries()
    reports.record_filing(tmp_path, [], run([], host, box, None), before, NOW)  # sent: none waits any more
    assert sorted(r["state"] for r in reports.listing([tmp_path])) == ["sent", "sent"]
    for name, kw in (("closed", {"fail_closed": 2}), ("open", {"fail_search": 2})):
        dry = filing.file(causes(1), host_at(**kw), Outbox.at(tmp_path / name), dry_run=True, now=NOW)
        assert dry[0]["op"] == "would_file" and "list_unreadable" in dry[0]["note"] and "capped" not in dry[0]
    (clean,) = filing.file(causes(1), host_at(), Outbox.at(tmp_path / "ok"), dry_run=True, now=NOW)
    assert "note" not in clean


def test_icap_ac15_a_cap_of_zero_still_keeps_every_create(tmp_path: Path) -> None:  # ICAP-AC15, ICAP-AC3; AC 1, AC 2
    host, box = host_at(), Outbox.at(tmp_path)
    res = run(causes(2), host, box, 0)
    assert [r["op"] for r in res] == ["capped"] * 2 and not host.issues and len(box.entries()) == 2


def test_icap_ac3_a_cap_of_two_opens_the_first_two_causes(tmp_path: Path) -> None:  # ICAP-AC3; AC 2
    host, box = host_at(), Outbox.at(tmp_path)
    res = run(causes(5), host, box, 2)
    assert [r["op"] for r in res] == ["filed", "filed", "capped", "capped", "capped"]
    assert [bare(i["title"]) for i in host.issues] == ["[loop] demo: cause_0", "[loop] demo: cause_1"]
    assert len(box.entries()) == 3


def test_icap_ac3_a_cap_of_zero_opens_none_and_keeps_every_create(tmp_path: Path) -> None:  # ICAP-AC3; AC 7
    host, box = host_at(), Outbox.at(tmp_path)
    res = run(causes(3), host, box, 0)
    assert [r["op"] for r in res] == ["capped"] * 3 and not host.issues
    assert [e["op"] for e in box.entries()] == ["create"] * 3


def test_icap_ac3_three_findings_of_one_cause_are_one_create(tmp_path: Path) -> None:  # ICAP-AC3; AC 2
    host, box = host_at(), Outbox.at(tmp_path)
    ds = [decide(friction(unit=u, fingerprint=f"{n:016x}"), [], REPO) for n, u in enumerate(("a", "b", "c"))]
    res = run(ds, host, box, 1)
    assert [r["op"] for r in res] == ["filed", "grouped", "grouped"] and len(host.issues) == 1
    assert not box.entries()


def seed(host: MemoryCodeHost, n: int, created: datetime, labels: list[str] | None = None, closed: bool = False) -> None:
    for _ in range(n):
        host.clock = lambda c=created: c  # type: ignore[assignment,misc]
        num = len(host.issues) + 1
        host.create(REPO, "t", f"<!-- other:{num} -->", labels if labels is not None else [LOOP_LABEL])
        if closed:
            host.close(REPO, num, "completed", created.isoformat())
    host.clock = lambda: NOW  # type: ignore[assignment]


def test_icap_ac4_the_count_is_the_hosts_day_count(tmp_path: Path) -> None:  # ICAP-AC4; AC 3
    host, box = host_at(), Outbox.at(tmp_path)
    seed(host, 2, NOW - timedelta(hours=3))  # two loop issues of another state root today
    seed(host, 1, NOW - timedelta(days=1))  # one the day before
    res = run(causes(3), host, box, 3)
    assert [r["op"] for r in res] == ["filed", "capped", "capped"] and len(host.issues) == 4


def test_icap_ac4_a_closed_issue_of_today_counts_and_an_unlabelled_one_does_not(tmp_path: Path) -> None:  # ICAP-AC4; AC 3
    host, box = host_at(), Outbox.at(tmp_path / "a")
    seed(host, 1, NOW - timedelta(hours=1), closed=True)
    assert [r["op"] for r in run(causes(1), host, box, 1)] == ["capped"]
    other, box = host_at(), Outbox.at(tmp_path / "b")
    seed(other, 1, NOW - timedelta(hours=1), labels=["bug"])
    assert [r["op"] for r in run(causes(1), other, box, 1)] == ["filed"]


def test_icap_ac4_the_filings_now_fixes_the_utc_day(tmp_path: Path) -> None:  # ICAP-AC4; AC 3
    host = host_at()
    seed(host, 1, NOW - timedelta(hours=1))
    assert [r["op"] for r in run(causes(1), host, Outbox.at(tmp_path / "a"), 1, now=NOW + timedelta(days=1))] == ["filed"]
    host2 = host_at()
    seed(host2, 1, NOW - timedelta(hours=1))
    assert [r["op"] for r in run(causes(1), host2, Outbox.at(tmp_path / "b"), 1, now=NOW + timedelta(hours=5))] == ["capped"]


def test_icap_ac5_a_create_over_the_cap_waits_in_the_outbox(tmp_path: Path) -> None:  # ICAP-AC5; AC 4
    host, box = host_at(), Outbox.at(tmp_path)
    run(causes(2), host, box, 1)
    (entry,) = Outbox.at(tmp_path).entries()
    assert entry["op"] == "create" and entry["queued_at"] and entry["fingerprint"] == f"{1:016x}"
    assert len(host.issues) == 1 and all(i["title"] != entry["title"] for i in host.issues)


def test_icap_ac5_a_create_the_cap_keeps_again_holds_its_first_queue_time(tmp_path: Path) -> None:  # ICAP-AC5; AC 4
    host, box = host_at(), Outbox.at(tmp_path)
    run(causes(2), host, box, 1)
    first = box.entries()[0]["queued_at"]
    first_old = (NOW - timedelta(days=2)).isoformat()
    entries = box.entries()
    box.remove()
    box.add({**entries[0], "queued_at": first_old})
    run([], host, box, 1)
    (kept,) = box.entries()
    assert kept["queued_at"] == first_old != first and kept["capped"] is True


def test_icap_ac5_an_entry_first_queued_31_days_ago_is_dropped(tmp_path: Path) -> None:  # ICAP-AC5; AC 4
    host, box = host_at(), Outbox.at(tmp_path)
    run(causes(2), host, box, 1)
    (entry,) = box.entries()
    box.remove()
    box.add({**entry, "queued_at": (NOW - timedelta(days=31)).isoformat()})
    res = run([], host, box, 0)
    assert [r["op"] for r in res] == ["outbox_dropped"] and res[0]["reason"] == "expired" and not box.entries()


def test_icap_ac6_each_capped_result_holds_the_cap_and_the_count(tmp_path: Path) -> None:  # ICAP-AC6; AC 4
    host, box = host_at(), Outbox.at(tmp_path)
    res = run(causes(5), host, box, 2)
    assert [r["op"] for r in res] == ["filed", "filed", "capped", "capped", "capped"]
    for n, r in enumerate(res[2:], start=2):
        assert {**r, "title": bare(r["title"])} == {"op": "capped", "repo": REPO, "fingerprint": f"{n:016x}",
                                                    "title": f"[loop] demo: cause_{n}", "issue_cap": 2, "day_count": 2}
    assert not [r for r in res if r["op"] == "grouped"]


def test_icap_ac6_a_cap_of_zero_reports_zero_and_zero(tmp_path: Path) -> None:  # ICAP-AC6; AC 4
    (res,) = run(causes(1), host_at(), Outbox.at(tmp_path), 0)
    assert res["op"] == "capped" and res["issue_cap"] == 0 and res["day_count"] == 0


def test_icap_ac7_a_count_that_cannot_be_read_keeps_every_create(tmp_path: Path) -> None:  # ICAP-AC7; AC 8
    closed, box = host_at(fail_closed=2), Outbox.at(tmp_path / "closed")
    res = run(causes(2), closed, box, 3)
    assert [r["op"] for r in res] == ["capped", "capped"] and not closed.issues and len(box.entries()) == 2
    assert all(r["note"] == "count_unreadable" and "day_count" not in r and r["issue_cap"] == 3 for r in res)
    opened, box = host_at(fail_search=2), Outbox.at(tmp_path / "open")
    res = run(causes(2), opened, box, 3)
    assert [r["op"] for r in res] == ["capped", "capped"] and not opened.issues and len(box.entries()) == 2
    assert all(r["note"] == "count_unreadable" for r in res)


def test_icap_ac7_a_read_that_fails_once_is_retried_and_the_create_is_sent(tmp_path: Path) -> None:  # ICAP-AC7; AC 8
    for kw in ({"fail_closed": 1}, {"fail_search": 1}):
        host = host_at(**kw)
        res = run(causes(1), host, Outbox.at(tmp_path / next(iter(kw))), 3)
        assert [r["op"] for r in res] == ["filed"] and len(host.issues) == 1


def test_icap_ac7_a_host_that_is_down_keeps_the_create(tmp_path: Path) -> None:  # ICAP-AC7; AC 8
    host, box = host_at(down=True), Outbox.at(tmp_path)
    res = run(causes(1), host, box, 3)
    assert [r["op"] for r in res] == ["capped"] and res[0]["note"] == "count_unreadable" and len(box.entries()) == 1
