"""Fixture runs of the loop child for the bindings of a cause (BND-AC1 to BND-AC12), through `child.process`."""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.executors.standins import standin
from tempergraph.improve import bindings, child, filing
from tempergraph.improve.codehost import LOOP_LABEL, MemoryCodeHost, NotFound

from .test_loop_child import friction_ticket, judge_says, loop_rows
from .test_run import registry

REPO = "team/notes"
DAY = datetime(2026, 6, 15, 12, 0, tzinfo=UTC)
CANARY = "CANARY-bnd-5e1f"


def key_of(cause: str = "slow_step") -> str:
    return filing.cause_key({"side": "workflow", "workflow": "demo", "cause": cause})


def filed_key() -> str:
    """The key of the exits' finding, which holds the id its check failed on (CID-B2); `key_of` is the key of an
    issue made without key ids, which that finding meets (CID-B3)."""
    return filing.cause_key({"side": "workflow", "workflow": "demo", "cause": "slow_step", "failed": ["c-fixture"]})


def set_day(monkeypatch: pytest.MonkeyPatch, day: datetime) -> None:
    """The loop child's UTC day: its filing time and the time of its records move together."""
    monkeypatch.setattr(child, "filing_clock", lambda: day)
    monkeypatch.setattr(child, "now_iso", lambda: day.isoformat(timespec="milliseconds").replace("+00:00", "Z"))


def test_the_filing_clock_makes_two_utc_days(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # BND-AC6
    day1 = datetime.now(UTC).replace(hour=12, minute=0, second=0, microsecond=0)
    day2 = day1 + timedelta(days=1)
    root = tmp_path / ".tempergraph"
    host = MemoryCodeHost()
    reg = registry(standin("claude", judges=[judge_says(0.5) for _ in range(8)]))
    set_day(monkeypatch, day1)
    for n in (1, 2, 3):  # the third exit files the one issue
        child.process(friction_ticket(root, n), reg, host)
    assert len(host.issues) == 1
    ops = [[r["op"] for r in child.process(friction_ticket(root, n), reg, host)["results"]] for n in (4, 5)]
    assert ops == [["commented"], ["comment_edited"]]  # SAC-B2: the fifth edits the comment, no second one is added
    commented = [r for n in (4, 5) for r in loop_rows(root, f"F-{n}") if r["kind"] == "issue_commented"]
    assert [r["ts"][:10] for r in commented] == [day1.date().isoformat()]
    set_day(monkeypatch, day2)  # the next UTC day edits the same one
    out = child.process(friction_ticket(root, 6), reg, host)
    assert [r["op"] for r in out["results"]] == ["comment_edited"]
    assert len(host.comments) == 1  # still the one comment of the issue
    edited = [r for r in loop_rows(root, "F-6") if r["kind"] == "comment_edited"]
    assert edited[0]["ts"][:10] == day2.date().isoformat()


def test_the_clock_of_the_retry_wait_keeps_its_meaning() -> None:
    assert isinstance(child.clock(), float)
    assert isinstance(child.filing_clock(), datetime) and child.filing_clock().tzinfo is not None


def iso(days_ago: float) -> str:
    return (DAY - timedelta(days=days_ago)).isoformat().replace("+00:00", "Z")


def seed(host: MemoryCodeHost, comments: list[tuple[str, str]], closed_days_ago: float | None = 10,
         reason: str = "duplicate", cause: str = "slow_step", people: int = 1) -> int:
    """People's issues with no loop label (numbers 1..people when the host is new) and the cause's loop issue, closed
    after `comments` (author kind, text) as a person or the host would. Returns the loop issue's number."""
    for k in range(people if not host.issues else 0):
        host.create(REPO, f"person's issue {k}", "body", ["bug"])
    host.create(REPO, f"[loop] demo: {cause}", f"{filing._cause_line(key_of(cause))}\nbody", [LOOP_LABEL])
    host.issues[-1]["created_at"] = iso(40)  # opened long before the exits: it is no part of the day's count (ICAP-B4)
    n = len(host.issues)
    for i, (kind, text) in enumerate(comments):
        if kind == "bot-standing":  # an agent's account (bot-classed) that holds standing on the repository
            host.add_comment(REPO, n, text, "bot", iso(40 - i), standing=True)
        else:
            host.add_comment(REPO, n, text, kind, iso(40 - i))
    if closed_days_ago is not None:
        host.close(REPO, n, reason, iso(closed_days_ago))
    return n


def run_one(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, host: Any, n: int = 1, *, root: Path | None = None,
            causes: tuple[str, ...] = ("slow_step",), day: datetime = DAY, ticket: dict[str, Any] | None = None
            ) -> tuple[list[dict[str, Any]], Path]:
    root = root or tmp_path / ".tempergraph"
    set_day(monkeypatch, day)
    reg = registry(standin("claude", judges=[judge_says(0.9) for _ in range(4)]))
    t = {**friction_ticket(root, n, causes, second_run=True), **(ticket or {})}  # HLF-B1: a second run saw it
    results = child.process(t, reg, host)["results"]
    return [r for r in results if r["op"] != "bound"], root  # the `bound` records are read from the loop log


def rows_of(root: Path, n: int, op: str | None = None, kind: str = "loop_result") -> list[dict[str, Any]]:
    return [r for r in loop_rows(root, f"F-{n}") if r["kind"] == kind and (op is None or r.get("op") == op)]


@pytest.mark.parametrize("ago", [10, 31])
def test_a_duplicate_close_with_a_target_comments_there_and_opens_nothing(  # BND-AC1, BND-AC2, BND-AC8
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ago: int) -> None:
    host = MemoryCodeHost()
    src = seed(host, [("person", "Duplicate of #1")], closed_days_ago=ago)
    results, root = run_one(tmp_path, monkeypatch, host)
    assert [r["op"] for r in results] == ["commented"] and results[0]["number"] == 1
    assert len(host.issues) == 2 and [c["number"] for c in host.comments] == [1]
    (commented,) = rows_of(root, 1, kind="issue_commented")
    assert commented["number"] == 1 and commented["repo"] == REPO
    (bound,) = rows_of(root, 1, "bound")
    assert bound["cause_key"] == filed_key() and bound["source"] == src and bound["target"] == 1
    assert not {"body", "text", "comment"} & set(bound)


def test_a_reopened_loop_issue_takes_the_comment_itself(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # BND-AC1
    host = MemoryCodeHost()
    src = seed(host, [("person", "duplicate of #1")], closed_days_ago=31)
    host.reopen(REPO, src)
    results, root = run_one(tmp_path, monkeypatch, host)
    assert [r["op"] for r in results] == ["commented"] and results[0]["number"] == src
    assert [c["number"] for c in host.comments] == [src] and not rows_of(root, 1, "bound")


def test_two_numbers_give_the_first_and_a_newer_person_comment_replaces_it(  # BND-AC2
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    seed(host, [("person", "duplicate of #1, and duplicate of #3")], people=3)
    results, _ = run_one(tmp_path, monkeypatch, host)
    assert results[0]["number"] == 1
    host.add_comment(REPO, 4, "it is duplicate of #3 after all", "person", iso(5))
    results, _ = run_one(tmp_path, monkeypatch, host, 2)
    assert [r["op"] for r in results] == ["commented"] and results[0]["number"] == 3


@pytest.mark.parametrize("kind", ["bot", "other"])
def test_a_comment_by_a_bot_or_an_other_binds_nothing(  # BND-AC2
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str) -> None:
    host = MemoryCodeHost()
    seed(host, [(kind, "duplicate of #1")], closed_days_ago=10)
    results, root = run_one(tmp_path, monkeypatch, host)
    assert [r["op"] for r in results] == ["muted"] and not host.comments and not rows_of(root, 1, "bound")


@pytest.mark.parametrize("comment", ["duplicate of #2", "duplicate of #3", "duplicate of #99", "see the other one"])
def test_a_target_that_cannot_bind_leaves_iss_b3_unchanged(  # BND-AC3
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, comment: str) -> None:
    for ago, op in ((10, "muted"), (31, "filed")):
        host = MemoryCodeHost()
        seed(host, [("person", comment)], closed_days_ago=ago)  # issue 3 is a pull request
        host.create(REPO, "a pull request", "b", ["bug"])
        host.issues[-1]["pull_request"] = True
        results, root = run_one(tmp_path / f"{ago}", monkeypatch, host)
        assert [r["op"] for r in results] == [op] and not host.comments, (comment, ago)
        assert not rows_of(root, 1, "bound") and not rows_of(root, 1, "binding_unreadable")
        assert len(host.issues) == (4 if op == "filed" else 3)


def test_a_read_that_fails_twice_opens_nothing_and_leaves_binding_unreadable(  # BND-AC4
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name, kw in (("comments", {"fail_comments": 2}), ("target", {"fail_issue": 2})):
        host = MemoryCodeHost(**kw)
        seed(host, [("person", f"duplicate of #1 {CANARY}")], closed_days_ago=31)
        before = len(host.issues)
        results, root = run_one(tmp_path / name, monkeypatch, host)
        assert [r["op"] for r in results] == ["binding_unreadable"], name
        assert len(host.issues) == before and not host.comments, name
        (row,) = rows_of(root, 1, "binding_unreadable")
        assert row["cause_key"] == filed_key() and CANARY not in json.dumps(row)
        assert not rows_of(root, 1, "bound")


def test_a_read_that_fails_once_is_retried(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # BND-AC4
    host = MemoryCodeHost(fail_comments=1, fail_issue=1)
    seed(host, [("person", "duplicate of #1")], closed_days_ago=31)
    results, _ = run_one(tmp_path, monkeypatch, host)
    assert [r["op"] for r in results] == ["commented"] and [c["number"] for c in host.comments] == [1]


def test_a_failed_closed_read_keeps_the_create(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # BND-AC4, ISS-AC6
    host = MemoryCodeHost(fail_closed=2)
    seed(host, [("person", "duplicate of #1")], closed_days_ago=10)
    issues = len(host.issues)
    results, _ = run_one(tmp_path, monkeypatch, host)
    assert [r["op"] for r in results] == ["list_unreadable"] and results[0]["list"] == "closed"  # no cap: ICAP-AC21
    assert len(host.issues) == issues


class NoBindingReads(MemoryCodeHost):
    def issue_comments(self, repo: str, number: int) -> list[dict[str, Any]]:
        raise AssertionError("the comments were read")

    def issue(self, repo: str, number: int) -> dict[str, Any]:
        raise AssertionError("the target was read")


def test_the_hold_at_record_reads_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # BND-AC4
    host = NoBindingReads()
    seed(host, [("person", "duplicate of #1")], closed_days_ago=31)
    results, _ = run_one(tmp_path, monkeypatch, host, ticket={"autonomy": "record"})
    assert [r["op"] for r in results] == ["recorded"] and not host.comments


def test_a_dry_run_decides_by_the_binding_and_keeps_none(  # LFS-AC14, LFS-AC10, BND-AC1
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    seed(host, [("person", "duplicate of #1")], closed_days_ago=31)
    results, root = run_one(tmp_path, monkeypatch, host, ticket={"dry_run": True})
    assert [r["op"] for r in results] == ["would_comment"] and results[0]["number"] == 1  # the target, as a filing
    assert not host.comments and len(host.issues) == 2 and not rows_of(root, 1, "bound")
    assert not list(root.rglob(bindings.FILE))  # a dry run learns nothing for a later filing


def test_the_comment_on_a_target_begins_with_the_sentence(  # BND-AC5
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    src = seed(host, [("person", f"duplicate of #1 {CANARY}")], closed_days_ago=31)
    results, _ = run_one(tmp_path, monkeypatch, host, 1, causes=("slow_step",))
    assert [r["op"] for r in results] == ["commented"]
    (c,) = host.comments
    line, after = c["body"].split("\n", 1)
    assert line == "Written by tempergraph's improvement loop (unconfirmed)."  # LIT-B1
    first, rest = after.split("\n", 1)
    assert first == bindings.opening_sentence("demo", "slow_step", ["draft"], src)
    assert "improvement loop" in first and "`slow_step`" in first and "`demo`" in first and f"#{src}" in first
    assert "reopening" in first
    assert "**Seen again**" in rest and "## Environment" in rest and "## Evidence" in rest
    assert "duplicate of #" not in c["body"].lower() and CANARY not in c["body"]


@pytest.mark.parametrize("line", [
    "Written by tempergraph's improvement loop (unconfirmed).",
    "Written by tempergraph's improvement loop (confirmed).",
    "Filed by tempergraph's improvement loop, sent with no confirmation.",
    "Filed by tempergraph's improvement loop, sent after a confirmation.",
])
def test_a_comment_with_the_visible_line_and_a_hidden_line_is_not_a_persons(line: str) -> None:  # BND-AC13, AC 2
    text = f"{line}\n<!-- tempergraph:fp=ab12cd34ef56ab78 -->\n\n**Seen again**"
    assert bindings.is_loop_comment(text)
    assert not bindings.is_loop_comment(line)  # the visible line alone proves nothing: the hidden lines decide


def test_two_causes_bound_to_one_target_share_the_comment_of_the_day(  # BND-AC6
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    seed(host, [("person", "duplicate of #1")], closed_days_ago=31)
    seed(host, [("person", "duplicate of #1")], closed_days_ago=31, cause="other_step")
    first, root = run_one(tmp_path, monkeypatch, host, 1)
    second, _ = run_one(tmp_path, monkeypatch, host, 2, causes=("other_step",))
    assert [r["op"] for r in first] == ["commented"] and [r["op"] for r in second] == ["comment_edited"]
    assert [c["number"] for c in host.comments] == [1]  # one running comment that counts both
    text = host.comments[0]["body"]
    assert "Sightings: 2" in text.splitlines() and not rows_of(root, 2, "comment_capped")
    assert sum("improvement loop: it saw the cause" in ln for ln in text.splitlines()) == 2
    third, _ = run_one(tmp_path, monkeypatch, host, 3, causes=("other_step",), day=DAY + timedelta(days=1))
    assert [r["op"] for r in third] == ["comment_edited"] and [c["number"] for c in host.comments] == [1]


def test_two_causes_of_two_workflows_bound_to_one_target_share_the_comment_of_the_day(  # BND-AC6, FFD-AC17
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from tempergraph.improve import record

    host = MemoryCodeHost()
    seed(host, [("person", "duplicate of #1")], closed_days_ago=31)  # the cause of workflow `demo`
    host.create(REPO, "[loop] other: slow_step", "x", [LOOP_LABEL])  # the cause of workflow `other`
    other_key = filing.cause_key({"side": "workflow", "workflow": "other", "cause": "slow_step"})
    host.issues[-1]["body"] = f"{filing._cause_line(other_key)}\nbody"
    host.add_comment(REPO, len(host.issues), "duplicate of #1", "person", iso(40))
    host.close(REPO, len(host.issues), "duplicate", iso(31))
    first, root = run_one(tmp_path, monkeypatch, host, 1)
    fp = record.fingerprint("workflow", "other", "slow_step", "draft")
    row = {"kind": "finding", "thread": "other/F-2", "workflow": "other", "unit": "draft", "cause": "slow_step",
           "class": "fault", "side": "workflow", "count": 1, "remedy": "r", "fingerprint": fp,
           "failed": ["c-fixture"], "at": datetime.now(UTC).isoformat(timespec="seconds"), "request_digest": "r2", "machine": "m"}
    path = record.findings_path(root, "other", "F-2")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema_version": 1, "thread": "other/F-2", "findings": [row]}))
    record.write_findings(root, "other", "F-prior", "other/F-prior", [{**row, "thread": "other/F-prior"}])  # HLF-B1
    t = {**friction_ticket(root, 2), "thread": "other/F-2", "workflow": "other", "task_id": "F-2",
         "fingerprints": [fp]}
    reg = registry(standin("claude", judges=[judge_says(0.9) for _ in range(4)]))
    second = child.process(t, reg, host)["results"]
    assert [r["op"] for r in first] == ["commented"]
    assert [r["op"] for r in second if r["op"] != "bound"] == ["comment_edited"]
    assert [c["number"] for c in host.comments] == [1]  # one running comment on the target, over both workflows
    assert "`other`" in host.comments[0]["body"] and "`demo`" in host.comments[0]["body"]


def test_a_target_closed_as_completed_opens_a_regression_issue(  # BND-AC7
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    seed(host, [("person", "duplicate of #1")], closed_days_ago=31)
    host.close(REPO, 1, "completed", iso(100))
    results, _ = run_one(tmp_path, monkeypatch, host)
    assert [r["op"] for r in results] == ["filed"] and not host.comments
    summary = host.issues[-1]["body"].split("## Summary\n", 1)[1].split("\n## ", 1)[0]
    assert "Possible regression of #1" in summary
    results, _ = run_one(tmp_path, monkeypatch, host, 2)
    assert [r["op"] for r in results] == ["commented"] and host.comments[0]["number"] == len(host.issues)


@pytest.mark.parametrize("reason", ["not_planned", "duplicate"])
def test_a_target_closed_not_planned_or_duplicate_mutes_from_its_close(  # BND-AC7
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reason: str) -> None:
    host = MemoryCodeHost()
    seed(host, [("person", "duplicate of #1")], closed_days_ago=60)
    host.create(REPO, "third", "b", ["bug"])
    host.add_comment(REPO, 1, "duplicate of #3", "person", iso(11))
    host.close(REPO, 1, reason, iso(10))
    host.fail_issue = 0
    results, root = run_one(tmp_path, monkeypatch, host)
    assert [r["op"] for r in results] == ["muted"] and results[0]["url"] == host.issues[0]["url"]
    assert not host.comments and len(host.issues) == 3
    host.close(REPO, 1, reason, iso(31))
    results, _ = run_one(tmp_path, monkeypatch, host, 2)
    assert [r["op"] for r in results] == ["filed"]
    assert "regression" not in host.issues[-1]["body"].lower()


@pytest.mark.parametrize("reason", ["", "stale"])
def test_a_target_closed_with_no_or_another_reason_opens_a_plain_issue(  # BND-AC7
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reason: str) -> None:
    host = MemoryCodeHost()
    seed(host, [("person", "duplicate of #1")], closed_days_ago=60)
    host.close(REPO, 1, reason, iso(5))
    results, _ = run_one(tmp_path, monkeypatch, host)
    assert [r["op"] for r in results] == ["filed"] and not host.comments
    assert "regression" not in host.issues[-1]["body"].lower()


def test_a_reopened_target_takes_the_comments(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # BND-AC7
    host = MemoryCodeHost()
    seed(host, [("person", "duplicate of #1")], closed_days_ago=31)
    host.close(REPO, 1, "completed", iso(5))
    host.reopen(REPO, 1)
    results, _ = run_one(tmp_path, monkeypatch, host)
    assert [r["op"] for r in results] == ["commented"] and host.comments[0]["number"] == 1


def test_the_first_filing_writes_one_bound_record_and_the_record_file(  # BND-AC8
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    src = seed(host, [("person", f"duplicate of #1 {CANARY}")], closed_days_ago=31)
    _, root = run_one(tmp_path, monkeypatch, host)
    data = json.loads((root / "filing-bindings.json").read_text())
    assert list(data) == [REPO] and list(data[REPO]) == [filed_key()]
    rec = data[REPO][filed_key()]
    assert rec["source"] == src and rec["target"] == 1 and CANARY not in json.dumps(data)
    if os.name == "posix":
        assert (root / "filing-bindings.json").stat().st_mode & 0o777 == 0o600
    assert len(rows_of(root, 1, "bound")) == 1


class CountingHost(MemoryCodeHost):
    reads: int = 0

    def issue_comments(self, repo: str, number: int) -> list[dict[str, Any]]:
        self.reads += 1
        return super().issue_comments(repo, number)


def test_a_matching_record_saves_the_read_and_writes_no_second_bound_record(  # BND-AC8, BND-AC9
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = CountingHost()
    seed(host, [("person", "duplicate of #1")], closed_days_ago=31)
    run_one(tmp_path, monkeypatch, host, 1)
    assert host.reads == 1
    results, root = run_one(tmp_path, monkeypatch, host, 2, day=DAY + timedelta(days=1))
    assert [r["op"] for r in results] == ["comment_edited"] and host.reads == 2  # the second read is of the running comment
    assert not rows_of(root, 2, "bound")


def test_a_second_state_root_writes_the_same_record(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # BND-AC9
    host = MemoryCodeHost()
    seed(host, [("person", "duplicate of #1")], closed_days_ago=31)
    _, a = run_one(tmp_path / "a", monkeypatch, host, 1)
    results, b = run_one(tmp_path / "b", monkeypatch, host, 1, day=DAY + timedelta(days=1))
    assert results[0]["number"] == 1
    assert json.loads((a / "filing-bindings.json").read_text()) == json.loads((b / "filing-bindings.json").read_text())
    assert len(rows_of(b, 1, "bound")) == 1


def test_a_reclosed_source_or_a_newer_comment_replaces_the_target(  # BND-AC9
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    src = seed(host, [("person", "duplicate of #1")], closed_days_ago=31, people=2)
    day = DAY
    _, root = run_one(tmp_path, monkeypatch, host, 1, day=day)
    host.reopen(REPO, src)
    host.add_comment(REPO, src, "duplicate of #2", "person", iso(3))
    host.close(REPO, src, "duplicate", iso(2))
    results, _ = run_one(tmp_path, monkeypatch, host, 2, day=day + timedelta(days=1))
    assert results[0]["number"] == 2 and rows_of(root, 2, "bound")[0]["target"] == 2
    assert json.loads((root / "filing-bindings.json").read_text())[REPO][filed_key()]["target"] == 2
    host.add_comment(REPO, src, "no, duplicate of #1", "person", iso(1))  # a new comment, same close
    results, _ = run_one(tmp_path, monkeypatch, host, 3, day=day + timedelta(days=2))
    assert results[0]["number"] == 1
    assert json.loads((root / "filing-bindings.json").read_text())[REPO][filed_key()]["target"] == 1


def test_an_unreadable_record_file_never_stops_the_filing(  # BND-AC9
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    seed(host, [("person", "duplicate of #1")], closed_days_ago=31)
    root = tmp_path / ".tempergraph"
    root.mkdir()
    (root / "filing-bindings.json").write_text("{not json")
    results, _ = run_one(tmp_path, monkeypatch, host, 1)
    assert [r["op"] for r in results] == ["commented"]
    assert json.loads((root / "filing-bindings.json").read_text())[REPO][filed_key()]["target"] == 1


def test_the_replay_of_five_causes_over_five_exits_on_two_utc_days(  # BND-AC12, BND-AC1, BND-AC6
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    day1 = datetime.now(UTC).replace(hour=12, minute=0, second=0, microsecond=0)  # the findings are stamped now
    monkeypatch.setitem(globals(), "DAY", day1)  # the closes of `seed` are relative to this day
    host = MemoryCodeHost()
    causes = ("c_one", "c_two", "c_three", "c_four", "c_five")
    seed(host, [("person", "Duplicate of #1")], 31, cause=causes[0], people=3)  # one number
    seed(host, [("person", "a duplicate of #2, and also duplicate of #3")], 31, cause=causes[1])  # two numbers
    seed(host, [("person", "duplicate of #1 and duplicate of #3")], 31, cause=causes[2])  # first is c_one's target
    seed(host, [], 10, cause=causes[3])  # closed as a duplicate with no comment
    before = len(host.issues)
    assert before == 7
    reg = registry(standin("claude", judges=[judge_says(0.5) for _ in range(8)]))  # the count of three decides
    root = tmp_path / ".tempergraph"
    outcomes: list[list[str]] = []
    for n in range(1, 6):
        set_day(monkeypatch, day1 if n <= 3 else day1 + timedelta(days=1))
        out = child.process(friction_ticket(root, n, causes), reg, host)
        outcomes.append(sorted(r["op"] for r in out["results"] if r["op"] != "bound"))
    early = outcomes[0] + outcomes[1]
    assert "filed" not in early and "commented" not in early
    assert outcomes[2].count("filed") == 1  # the pattern rule is met at the third exit, for the fifth cause only
    assert outcomes[2].count("muted") == 1 and outcomes[2].count("commented") == 2
    assert len(host.issues) == before + 1  # one issue opens over the five exits
    assert "c_five" in host.issues[-1]["title"]
    sent = [r["number"] for n in range(1, 6) for r in rows_of(root, n, kind="issue_commented")]
    assert len(sent) == len(set(sent))  # one running comment for each target, then edits
    assert {c["number"] for c in host.comments} <= {1, 2, before + 1}
    assert "muted" in outcomes[3] and "muted" in outcomes[4]


class Gone(MemoryCodeHost):
    """A host that answers HTTP 410 for the closed issue's comments or for the target."""

    gone: str = "comments"

    def issue_comments(self, repo: str, number: int) -> list[dict[str, Any]]:
        if self.gone == "comments":
            raise NotFound("HTTP 410 Gone")
        return super().issue_comments(repo, number)

    def issue(self, repo: str, number: int) -> dict[str, Any]:
        if self.gone == "target" and number == 1:
            raise NotFound("HTTP 410 Gone")
        return super().issue(repo, number)


@pytest.mark.parametrize("gone", ["comments", "target"])
def test_a_410_for_the_source_comments_or_the_target_binds_nothing(  # BND-AC3
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, gone: str) -> None:
    for ago, op in ((10, "muted"), (31, "filed")):
        host = Gone()
        host.gone = gone
        seed(host, [("person", "duplicate of #1")], closed_days_ago=ago)
        results, root = run_one(tmp_path / f"{gone}{ago}", monkeypatch, host)
        assert [r["op"] for r in results] == [op] and not host.comments, (gone, ago)
        assert not rows_of(root, 1, "bound") and not rows_of(root, 1, "binding_unreadable")


AGENT = [
    "<!-- tg-agent: improvement-loop -->\nduplicate of #1",
    "\n  \n  <!-- tg-agent: x -->\nduplicate of #1",
]
MARKED = [
    "duplicate of #1\n<!-- tempergraph:fp=abc123 -->",
    "duplicate of #1\ntempergraph:fp=abc123",
    "duplicate of #1\n  tempergraph:cause=demo/slow_step",
    "duplicate of #1\n<!-- tempergraph:cause=demo/slow_step -->",
]


@pytest.mark.parametrize("text", MARKED)
def test_a_marked_or_loop_comment_of_a_person_binds_nothing(  # BND-AC13
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str) -> None:
    host = MemoryCodeHost()
    seed(host, [("person", text)], closed_days_ago=10)
    results, root = run_one(tmp_path, monkeypatch, host)
    assert [r["op"] for r in results] == ["muted"] and not host.comments and not rows_of(root, 1, "bound")


@pytest.mark.parametrize("kind", ["person", "bot-standing"])
@pytest.mark.parametrize("text", AGENT)
def test_a_marked_agent_comment_with_standing_binds(  # BND-AC13, BND-AC2
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str, text: str) -> None:
    host = MemoryCodeHost()
    seed(host, [(kind, text)], closed_days_ago=10)
    results, root = run_one(tmp_path, monkeypatch, host)
    assert [r["op"] for r in results] == ["commented"] and results[0]["number"] == 1
    assert len(rows_of(root, 1, "bound")) == 1


@pytest.mark.parametrize("kind", ["bot", "other"])
def test_a_marked_agent_comment_with_no_standing_or_unmarked_bot_binds_nothing(  # BND-AC13, BND-AC2
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str) -> None:
    host = MemoryCodeHost()
    seed(host, [(kind, AGENT[0]), ("bot-standing", "duplicate of #1")], closed_days_ago=10)
    results, root = run_one(tmp_path, monkeypatch, host)
    assert [r["op"] for r in results] == ["muted"] and not host.comments and not rows_of(root, 1, "bound")


def test_a_newer_loop_line_comment_leaves_an_older_plain_one_binding(  # BND-AC13
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    seed(host, [("person", "duplicate of #1"), ("person", "<!-- tg-agent: x -->\n<!-- tempergraph:fp=ab -->\nduplicate of #2")],
         people=2)
    results, _ = run_one(tmp_path, monkeypatch, host)
    assert [r["op"] for r in results] == ["commented"] and results[0]["number"] == 1


@pytest.mark.parametrize("reason", ["duplicate", "not_planned", "completed", ""])
def test_a_named_duplicate_binds_on_any_close_reason(  # AC 3, BND-AC1, BND-AC2
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reason: str) -> None:
    host = MemoryCodeHost()
    seed(host, [("person", "duplicate of #1")], closed_days_ago=10, reason=reason)
    results, root = run_one(tmp_path, monkeypatch, host)
    assert [r["op"] for r in results] == ["commented"] and results[0]["number"] == 1
    assert len(host.issues) == 2 and len(rows_of(root, 1, "bound")) == 1


@pytest.mark.parametrize("reason,op", [("duplicate", "muted"), ("not_planned", "muted"), ("completed", "filed"),
                                       ("", "filed")])
def test_a_close_naming_no_duplicate_is_read_by_its_reason(  # BND-AC1
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reason: str, op: str) -> None:
    host = MemoryCodeHost()
    seed(host, [("person", "fixed elsewhere")], closed_days_ago=10, reason=reason)
    results, root = run_one(tmp_path, monkeypatch, host)
    assert [r["op"] for r in results] == [op] and not host.comments and not rows_of(root, 1, "bound")


def test_a_plain_comment_that_mentions_the_words_in_prose_still_binds(  # BND-AC13
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    seed(host, [("person", "duplicate of #1; the marker tg-agent: and tempergraph:fp= are only words here")])
    results, _ = run_one(tmp_path, monkeypatch, host)
    assert [r["op"] for r in results] == ["commented"] and results[0]["number"] == 1


def test_three_failed_utc_days_give_a_binding_up_and_an_answered_read_resets(  # BND-AC4, BND-AC14
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for ago, op in ((10, "muted"), (31, "filed")):
        sub = tmp_path / f"{ago}"
        host = MemoryCodeHost(fail_comments=1000)
        seed(host, [("person", f"duplicate of #1 {CANARY}")], closed_days_ago=ago + 10)
        host.close(REPO, 2, "duplicate", iso(ago))
        day = DAY
        root = sub / ".tempergraph"
        out1, _ = run_one(sub, monkeypatch, host, 1, root=root, day=day)
        out2, _ = run_one(sub, monkeypatch, host, 2, root=root, day=day + timedelta(days=1))
        assert [r["op"] for r in out1 + out2] == ["binding_unreadable"] * 2 and len(host.issues) == 2
        # a day with no filing between neither adds nor resets: the next filing is on day 5
        out3, _ = run_one(sub, monkeypatch, host, 3, root=root, day=day + timedelta(days=4))
        assert [r["op"] for r in out3] == [op] and out3[0]["note"] == "binding_given_up"
        stored = json.loads((root / "filing-bindings.json").read_text(encoding="utf-8"))
        assert CANARY not in json.dumps(stored)
        days = stored[REPO][filed_key()]["failed_days"]
        assert days == [(day + timedelta(days=k)).date().isoformat() for k in (0, 1, 4)]
        if op == "filed":  # the new open loop issue now takes every later comment
            continue
        # a read the host answers after the give-up binds again, and resets the days
        host.fail_comments = 0
        host.close(REPO, 2, "duplicate", iso(ago))
        out4, _ = run_one(sub, monkeypatch, host, 4, root=root, day=day + timedelta(days=5))
        assert [r["op"] for r in out4] == ["commented"] and out4[0]["number"] == 1
        stored = json.loads((root / "filing-bindings.json").read_text(encoding="utf-8"))
        assert "failed_days" not in stored[REPO][filed_key()]


def test_an_answered_read_restarts_the_count_at_day_one(  # BND-AC4
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost(fail_comments=1000)
    seed(host, [("person", "see the other one")], closed_days_ago=10)
    root = tmp_path / ".tempergraph"
    for k in (0, 1):
        out, _ = run_one(tmp_path, monkeypatch, host, k + 1, root=root, day=DAY + timedelta(days=k))
        assert [r["op"] for r in out] == ["binding_unreadable"]
    host.fail_comments = 0  # answered: no target named; the days reset
    out, _ = run_one(tmp_path, monkeypatch, host, 3, root=root, day=DAY + timedelta(days=2))
    assert [r["op"] for r in out] == ["muted"] and "note" not in out[0]
    host.fail_comments = 1000
    out, _ = run_one(tmp_path, monkeypatch, host, 4, root=root, day=DAY + timedelta(days=3))
    assert [r["op"] for r in out] == ["binding_unreadable"]  # day 1 again, not day 3
