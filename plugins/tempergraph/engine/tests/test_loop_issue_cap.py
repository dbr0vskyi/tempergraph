"""The daily per-repository cap on the loop's new issues, in a filing (ICAP-AC3 to ICAP-AC7; task AC 2 to AC 4, AC 7, AC 8)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.improve import filing
from tempergraph.improve.codehost import LOOP_LABEL, MemoryCodeHost
from tempergraph.improve.filing import Decision, Outbox, decide

from .test_filing import friction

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


def test_icap_ac15_no_cap_sends_every_create_when_a_read_fails_twice(tmp_path: Path) -> None:  # ICAP-AC15; AC 1
    for name, kw in (("closed", {"fail_closed": 2}), ("open", {"fail_search": 2})):
        host, box = host_at(**kw), Outbox.at(tmp_path / name)
        res = run(causes(2), host, box, None)
        assert not [r for r in res if r["op"] == "capped"]
        assert len(host.issues) == 2 and not box.entries()


def test_icap_ac15_a_cap_of_zero_still_keeps_every_create(tmp_path: Path) -> None:  # ICAP-AC15, ICAP-AC3; AC 1, AC 2
    host, box = host_at(), Outbox.at(tmp_path)
    res = run(causes(2), host, box, 0)
    assert [r["op"] for r in res] == ["capped"] * 2 and not host.issues and len(box.entries()) == 2


def test_icap_ac3_a_cap_of_two_opens_the_first_two_causes(tmp_path: Path) -> None:  # ICAP-AC3; AC 2
    host, box = host_at(), Outbox.at(tmp_path)
    res = run(causes(5), host, box, 2)
    assert [r["op"] for r in res] == ["filed", "filed", "capped", "capped", "capped"]
    assert [i["title"] for i in host.issues] == ["[loop] demo: cause_0", "[loop] demo: cause_1"]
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
        assert r == {"op": "capped", "repo": REPO, "fingerprint": f"{n:016x}", "title": f"[loop] demo: cause_{n}",
                     "issue_cap": 2, "day_count": 2}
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
