"""Waiting creates under the daily per-repository cap (ICAP-AC5, ICAP-AC6, ICAP-AC8, ICAP-AC9; task AC 5 to AC 7)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.improve import filing
from tempergraph.improve.codehost import LOOP_LABEL, CodeHostError, MemoryCodeHost
from tempergraph.improve.filing import Decision, Outbox, decide

from .test_filing import friction
from .test_loop_title_key_ids import bare

REPO = "team/notes"
NOW = datetime(2026, 11, 24, 12, 0, tzinfo=UTC)


def causes(n: int, start: int = 0) -> list[Decision]:
    return [decide(friction(cause=f"cause_{i}", fingerprint=f"{i:016x}"), [], REPO) for i in range(start, start + n)]


def host_at(**kw: Any) -> MemoryCodeHost:
    return MemoryCodeHost(clock=lambda: NOW, **kw)


def waiting(box: Outbox, n: int, times: dict[int, str | None], start: int = 0) -> None:
    """`n` waiting creates (cause_<start>...) with the queue time given for each index; None leaves it out."""
    scratch = Outbox.at(box.path.parent / "scratch")
    filing.file(causes(n, start), host_at(), scratch, issue_cap=0, now=NOW)
    entries = scratch.entries()
    scratch.remove()
    lines = []
    for i, e in enumerate(entries):
        e.pop("capped", None)
        e.pop("queued_at", None)
        at = times.get(start + i)
        if at:
            e["queued_at"] = at
        lines.append(json.dumps(e))
    box.path.parent.mkdir(parents=True, exist_ok=True)
    with open(box.path, "a", encoding="utf-8") as fh:
        fh.write("".join(ln + "\n" for ln in lines))


def hours(n: int) -> str:
    return (NOW - timedelta(hours=n)).isoformat(timespec="seconds")


def twelve(box: Outbox) -> None:
    """Index 0 has no queue time; index i (1 to 11) was queued i hours ago, so index 11 is the oldest."""
    waiting(box, 12, {i: hours(i) for i in range(1, 12)})


def fps(entries: list[dict[str, Any]]) -> set[str]:
    return {str(e["fingerprint"]) for e in entries}


def test_icap_ac15_no_cap_sends_waiting_creates_oldest_first_then_new_ones(tmp_path: Path) -> None:  # ICAP-AC15; AC 1
    host, box = host_at(), Outbox.at(tmp_path)
    waiting(box, 3, {0: hours(1), 1: hours(5), 2: hours(3)})
    res = filing.file(causes(2, 3), host, box, issue_cap=None, now=NOW)
    assert [r["op"] for r in res] == ["redelivered"] * 3 + ["filed"] * 2
    assert [r["fingerprint"] for r in res[:3]] == [f"{i:016x}" for i in (1, 2, 0)]
    assert len(host.issues) == 5 and not box.entries() and not [r for r in res if r["op"] == "capped"]


def test_icap_ac15_no_cap_still_drops_a_muted_waiting_create(tmp_path: Path) -> None:  # ICAP-AC15, ICAP-AC8; AC 1
    host, box = host_at(), Outbox.at(tmp_path)
    waiting(box, 2, {0: hours(5), 1: hours(1)})
    muted = box.entries()[0]
    body_lines = [ln for ln in muted["body"].splitlines() if ln.startswith("<!-- tempergraph:")]
    host.create(REPO, "old", "\n".join(body_lines), [LOOP_LABEL])
    host.issues[0].update(created_at=(NOW - timedelta(days=3)).isoformat())
    host.close(REPO, 1, "not_planned", (NOW - timedelta(days=1)).isoformat())
    res = filing.file([], host, box, issue_cap=None, now=NOW)
    assert [(r["op"], r.get("reason")) for r in res] == [("outbox_dropped", "muted"), ("redelivered", None)]
    assert not box.entries()


def test_icap_ac8_twelve_waiting_creates_under_a_cap_of_three_send_the_oldest_three(tmp_path: Path) -> None:  # ICAP-AC8; AC 5, AC 6
    host, box = host_at(), Outbox.at(tmp_path)
    twelve(box)
    res = filing.file([], host, box, issue_cap=3, now=NOW)
    assert [r["op"] for r in res].count("redelivered") == 3
    assert [r["fingerprint"] for r in res if r["op"] == "redelivered"] == [f"{i:016x}" for i in (11, 10, 9)]
    assert len(host.issues) == 3 and len(box.entries()) == 9
    assert f"{0:016x}" in fps(box.entries())  # the entry with no queue time is last
    again = filing.file([], host, box, issue_cap=3, now=NOW)
    assert not [r for r in again if r["op"] == "redelivered"] and len(host.issues) == 3 and len(box.entries()) == 9


def test_icap_ac8_a_reopen_between_creates_does_not_count_the_creates_twice(tmp_path: Path) -> None:  # ICAP-AC8; AC 5
    host, box = host_at(), Outbox.at(tmp_path)
    waiting(box, 3, {0: hours(5), 1: hours(3), 2: hours(2)})
    box.add({"op": "reopen", "repo": REPO, "number": 1, "queued_at": hours(4)})  # between the first and second create
    res = filing.file([], host, box, issue_cap=3, now=NOW)
    assert [r["op"] for r in res] == ["redelivered", "redelivered", "redelivered", "redelivered"]
    assert len(host.issues) == 3 and not box.entries() and not [r for r in res if r["op"] == "capped"]
    again = filing.file(causes(1, start=9), host, box, issue_cap=3, now=NOW)
    assert [r["op"] for r in again] == ["capped"] and again[0]["day_count"] == 3


def test_icap_ac3_new_creates_after_a_reopen_are_counted_once(tmp_path: Path) -> None:  # ICAP-AC3; AC 2
    host, box = host_at(), Outbox.at(tmp_path)
    box.add({"op": "reopen", "repo": REPO, "number": 1, "queued_at": hours(4)})
    res = filing.file(causes(5), host, box, issue_cap=3, now=NOW)
    assert [r["op"] for r in res].count("filed") == 3 and [r["op"] for r in res].count("capped") == 2
    assert len(host.issues) == 3


def test_icap_ac8_a_waiting_create_is_sent_before_a_new_create(tmp_path: Path) -> None:  # ICAP-AC8; AC 5
    host, box = host_at(), Outbox.at(tmp_path)
    waiting(box, 1, {5: hours(2)}, start=5)
    res = filing.file(causes(1), host, box, issue_cap=1, now=NOW)
    assert [r["op"] for r in res] == ["redelivered", "capped"]
    assert [bare(i["title"]) for i in host.issues] == ["[loop] demo: cause_5"]
    assert [e["fingerprint"] for e in box.entries()] == [f"{0:016x}"]


def test_icap_ac8_a_muted_waiting_create_is_dropped_and_takes_no_place(tmp_path: Path) -> None:  # ICAP-AC8; AC 5
    host, box = host_at(), Outbox.at(tmp_path)
    waiting(box, 2, {0: hours(5), 1: hours(1)})
    muted = box.entries()[0]
    body_lines = [ln for ln in muted["body"].splitlines() if ln.startswith("<!-- tempergraph:")]
    host.create(REPO, "old", "\n".join(body_lines), [LOOP_LABEL])
    host.issues[0].update(created_at=(NOW - timedelta(days=3)).isoformat())
    host.close(REPO, 1, "not_planned", (NOW - timedelta(days=1)).isoformat())
    res = filing.file([], host, box, issue_cap=1, now=NOW)
    assert [(r["op"], r.get("reason")) for r in res] == [("outbox_dropped", "muted"), ("redelivered", None)]
    assert bare([i["title"] for i in host.issues][-1]) == "[loop] demo: cause_1" and not box.entries()


def test_icap_ac6_each_waiting_create_that_stays_gets_a_capped_result(tmp_path: Path) -> None:  # ICAP-AC6; AC 6
    host, box = host_at(), Outbox.at(tmp_path)
    twelve(box)
    before = {e["fingerprint"]: e.get("queued_at") for e in box.entries()}
    res = filing.file([], host, box, issue_cap=3, now=NOW)
    capped = [r for r in res if r["op"] == "capped"]
    assert len(capped) == 9 and all(r["issue_cap"] == 3 and r["day_count"] == 3 and r["repo"] == REPO for r in capped)
    kept = box.entries()
    assert len(kept) == 9 and all(e["capped"] is True for e in kept)
    assert all(e.get("queued_at") == before[e["fingerprint"]] for e in kept if before[e["fingerprint"]])


def test_icap_ac6_an_entry_first_queued_31_days_ago_is_dropped_and_takes_no_place(tmp_path: Path) -> None:  # ICAP-AC6, ICAP-AC5; AC 6
    host, box = host_at(), Outbox.at(tmp_path)
    twelve(box)
    waiting(box, 1, {20: (NOW - timedelta(days=31)).isoformat(timespec="seconds")}, start=20)
    res = filing.file([], host, box, issue_cap=3, now=NOW)
    dropped = [r for r in res if r["op"] == "outbox_dropped"]
    assert len(dropped) == 1 and dropped[0]["reason"] == "expired" and dropped[0]["fingerprint"] == f"{20:016x}"
    assert [r["op"] for r in res].count("redelivered") == 3 and len(box.entries()) == 9


def test_icap_ac9_a_comment_is_sent_under_a_cap_of_zero(tmp_path: Path) -> None:  # ICAP-AC9; AC 7
    host, box = host_at(), Outbox.at(tmp_path)
    filing.file(causes(1), host, box, issue_cap=3, now=NOW)
    res = filing.file(causes(1), host, box, issue_cap=0, now=NOW)
    assert [r["op"] for r in res] == ["commented"] and len(host.issues) == 1 and not box.entries()


def test_icap_ac9_a_waiting_create_with_an_open_issue_is_a_comment_at_the_cap(tmp_path: Path) -> None:  # ICAP-AC9; AC 7
    host, box = host_at(), Outbox.at(tmp_path)
    filing.file(causes(1), host, box, issue_cap=3, now=NOW)  # cause_0 has an open issue; the day's count is 1
    waiting(box, 1, {0: hours(2)})
    res = filing.file([], host, box, issue_cap=1, now=NOW)
    assert [r["op"] for r in res] == ["commented"] and len(host.issues) == 1 and not box.entries()


class RefusingHost(MemoryCodeHost):
    def comment(self, repo: str, number: int, body: str) -> str:
        raise CodeHostError("refused")


def kept_for_cap(host: MemoryCodeHost, box: Outbox) -> tuple[dict[str, Any], list[str]]:
    """cause_0 is sent and cause_1 is kept for the cap of 1; returns the kept entry and its marker lines."""
    filing.file(causes(2), host, box, issue_cap=1, now=NOW)
    (entry,) = box.entries()
    assert entry["capped"] is True and entry["fingerprint"] == f"{1:016x}"
    lines = [ln for ln in entry["body"].splitlines() if ln.startswith("<!-- tempergraph:")]
    return entry, lines


def put_back(box: Outbox, first: dict[str, Any]) -> None:
    (kept,) = box.entries()
    assert kept["op"] == "create" and "capped" not in kept and kept["queued_at"] == first["queued_at"]


def test_icap_ac10_a_refused_comment_of_a_kept_create_goes_back_without_the_mark(tmp_path: Path) -> None:  # ICAP-AC10
    host, box = RefusingHost(clock=lambda: NOW), Outbox.at(tmp_path)
    first, lines = kept_for_cap(host, box)
    host.create(REPO, "someone's", "\n".join(lines), [LOOP_LABEL])  # the cause now has an open issue
    res = filing.file([], host, box, issue_cap=1, now=NOW)
    assert not [r for r in res if r["op"] in ("capped", "commented")]
    put_back(box, first)


def test_icap_ac10_an_unreadable_binding_puts_a_kept_create_back_without_the_mark(tmp_path: Path) -> None:  # ICAP-AC10
    host, box = MemoryCodeHost(clock=lambda: NOW), Outbox.at(tmp_path)
    first, lines = kept_for_cap(host, box)
    host.create(REPO, "old", "\n".join(lines), [LOOP_LABEL])
    n = len(host.issues)
    host.issues[-1]["created_at"] = (NOW - timedelta(days=40)).isoformat()
    host.add_comment(REPO, n, "duplicate of #1", "person", (NOW - timedelta(days=39)).isoformat())
    host.close(REPO, n, "duplicate", (NOW - timedelta(days=31)).isoformat())
    host.fail_comments = 2
    res = filing.file([], host, box, issue_cap=1, now=NOW)
    assert not [r for r in res if r["op"] in ("capped", "redelivered", "commented")]
    put_back(box, first)


def test_icap_ac10_a_refused_comment_on_a_bound_target_puts_a_kept_create_back_without_the_mark(tmp_path: Path) -> None:  # ICAP-AC10
    host, box = RefusingHost(clock=lambda: NOW), Outbox.at(tmp_path)
    first, lines = kept_for_cap(host, box)
    host.create(REPO, "old", "\n".join(lines), [LOOP_LABEL])
    n = len(host.issues)
    host.issues[-1]["created_at"] = (NOW - timedelta(days=40)).isoformat()
    host.add_comment(REPO, n, "duplicate of #1", "person", (NOW - timedelta(days=39)).isoformat())
    host.close(REPO, n, "duplicate", (NOW - timedelta(days=31)).isoformat())
    res = filing.file([], host, box, issue_cap=1, now=NOW)
    assert not [r for r in res if r["op"] in ("capped", "commented")]
    put_back(box, first)


def test_icap_ac9_a_refused_comment_goes_back_without_a_capped_mark(tmp_path: Path) -> None:  # ICAP-AC9; AC 7
    host, box = RefusingHost(clock=lambda: NOW), Outbox.at(tmp_path)
    filing.file(causes(1), host, box, issue_cap=3, now=NOW)
    waiting(box, 1, {0: hours(2)})
    res = filing.file([], host, box, issue_cap=1, now=NOW)
    assert not [r for r in res if r["op"] == "capped"]
    (kept,) = box.entries()
    assert kept["op"] == "create" and "capped" not in kept and kept["queued_at"] == hours(2)
