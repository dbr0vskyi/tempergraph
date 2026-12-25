"""Edges of the landing review of dc1, run against a memory code host: an outbox entry written before this version,
a locked issue, a deleted comment, a chain and a circle of `duplicate of`. No live session."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.improve import filing
from tempergraph.improve.codehost import CodeHostError, MemoryCodeHost
from tempergraph.improve.filing import Outbox

from .test_loop_event_reports import REPO, d, file_all, fp, seed_closed, seed_open
from .test_seen_again_comment import file_one

NOW = datetime.now(UTC)


def old_entry(decision: Any, days: float = 1) -> dict[str, Any]:
    """A create that waited in the outbox of the version before this one: no `report`, no `sighting`."""
    f = decision.candidate.finding
    return {"op": "create", "repo": REPO, "title": "[loop] demo: judge_blocked:c1",
            "body": f"<!-- {filing.marker(f['fingerprint'])} -->\n<!-- tempergraph:cause={filing.cause_key(f)} -->\nbody",
            "labels": ["tempergraph-loop"], "fingerprint": f["fingerprint"], "comment": "old comment text",
            "queued_at": (NOW - timedelta(days=days)).isoformat(), "workflow": "demo", "cause": "judge_blocked:c1",
            "units": ["u"]}


def test_an_old_outbox_entry_is_delivered_once_as_a_sighting(tmp_path: Path) -> None:
    host = MemoryCodeHost()
    dec = d("judge_blocked:c1", 1, None)
    seed_open(host, dec)
    Outbox.at(tmp_path).add(old_entry(dec))
    filing.file([], host, Outbox.at(tmp_path), now=NOW)
    assert not Outbox.at(tmp_path).entries() and len(host.issues) == 1 and len(host.thread) == 1
    filing.file([], host, Outbox.at(tmp_path), now=NOW)  # never twice
    assert len(host.issues) == 1 and len(host.thread) == 1


def test_an_old_outbox_entry_of_a_muted_cause_is_dropped_with_its_reason(tmp_path: Path) -> None:
    host = MemoryCodeHost()
    dec = d("judge_blocked:c1", 1, None)
    seed_closed(host, dec)
    Outbox.at(tmp_path).add(old_entry(dec))
    got = filing.file([], host, Outbox.at(tmp_path), now=NOW)
    assert [(r["op"], r["reason"]) for r in got] == [("outbox_dropped", "muted")]
    assert not Outbox.at(tmp_path).entries() and not host.thread and len(host.issues) == 1


def test_an_old_outbox_entry_past_its_age_is_dropped_as_expired(tmp_path: Path) -> None:
    host = MemoryCodeHost()
    dec = d("judge_blocked:c1", 1, None)
    seed_open(host, dec)
    Outbox.at(tmp_path).add(old_entry(dec, days=400))
    got = filing.file([], host, Outbox.at(tmp_path), now=NOW)
    assert [(r["op"], r["reason"]) for r in got] == [("outbox_dropped", "expired")] and not host.thread


class Locked(MemoryCodeHost):
    """A locked issue: every write to it is refused."""

    def comment(self, repo: str, number: int, body: str) -> str:
        raise CodeHostError("locked")

    def edit_comment(self, repo: str, number: int, comment_id: int, body: str) -> None:
        raise CodeHostError("locked")


def test_a_locked_issue_keeps_the_sighting_waiting_and_adds_nothing(tmp_path: Path) -> None:
    host = Locked()
    (res,) = file_one(host, tmp_path, 0)
    assert res["op"] == "filed" or res["op"] == "queued"
    res = file_one(host, tmp_path, 1)[0]
    assert res["op"] == "queued" and not host.thread
    assert len(Outbox.at(tmp_path).entries()) >= 1
    later = filing.file([], host, Outbox.at(tmp_path), now=NOW + timedelta(days=400))  # it ends by age, not by a loop
    assert any(r.get("reason") == "expired" for r in later) and not Outbox.at(tmp_path).entries()


def test_a_deleted_comment_makes_a_waiting_edit_an_added_comment(tmp_path: Path) -> None:
    host = MemoryCodeHost()
    file_one(host, tmp_path, 0)
    file_one(host, tmp_path, 1, "a")
    host.fail_edit = 1
    assert file_one(host, tmp_path, 2, "b")[0]["op"] == "queued"
    host.thread[:] = []  # a person deleted the running comment
    filing.file([], host, Outbox.at(tmp_path), now=NOW)
    assert len(host.thread) == 1 and not Outbox.at(tmp_path).entries()


def named(host: MemoryCodeHost, number: int, target: int, reason: str | None) -> None:
    host.add_comment(REPO, number, f"duplicate of #{target}", "person", (NOW - timedelta(days=4)).isoformat())
    if reason:
        host.close(REPO, number, reason, (NOW - timedelta(days=4)).isoformat())


def test_a_chain_of_duplicates_is_followed_one_hop_and_a_circle_ends(tmp_path: Path) -> None:
    dec = d("judge_blocked:c1", 1, None)
    # a chain: the cause's closed issue 1 names 2, which was closed naming 3 (open): the sighting stops at 2
    host = MemoryCodeHost()
    seed_closed(host, dec, "duplicate")
    host.issues.append({"repo": REPO, "number": 2, "title": "p", "body": "p", "labels": [], "state": "open",
                        "url": f"https://example.test/{REPO}/issues/2", "created_at": NOW.isoformat()})
    host.issues.append({"repo": REPO, "number": 3, "title": "p", "body": "p", "labels": [], "state": "open",
                        "url": f"https://example.test/{REPO}/issues/3", "created_at": NOW.isoformat()})
    named(host, 1, 2, None)
    host.close(REPO, 2, "duplicate", (NOW - timedelta(days=4)).isoformat())
    named(host, 2, 3, None)
    file_all(host, tmp_path / "chain", dec)  # ends, and writes to no issue of the chain beyond its first hop
    assert not [c for c in host.thread if c["number"] == 3 and "tempergraph" in c["text"]]
    # a circle: 1 names 2, 2 names 1, both closed
    circle = MemoryCodeHost()
    seed_closed(circle, dec, "duplicate")
    circle.issues.append({"repo": REPO, "number": 2, "title": "p", "body": "p", "labels": [], "state": "open",
                          "url": f"https://example.test/{REPO}/issues/2", "created_at": NOW.isoformat()})
    named(circle, 1, 2, None)
    circle.close(REPO, 2, "duplicate", (NOW - timedelta(days=4)).isoformat())
    named(circle, 2, 1, None)
    got = file_all(circle, tmp_path / "circle", dec)
    assert {r["fingerprint"] for r in got if r.get("fingerprint")} == {fp(1)}
