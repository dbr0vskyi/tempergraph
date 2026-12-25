"""Every kind of text the loop writes, through the loop child and `improve outbox send`, holds no `@`, begins with the
visible line that is true about its confirmation, and is still read as the loop's own (LIT-B1 to LIT-B5; task AC 1,
AC 2, AC 3). The writes are made by `child.process` and by the verb against a memory code host: a new issue, a comment
on the loop's own issue, a pre-bind comment, a comment on the target of a closed duplicate, a trial's result comment
and entries of the filing outbox written before the line existed."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tempergraph.executors.standins import standin
from tempergraph.improve import bindings, child, filing, record
from tempergraph.improve.codehost import CodeHostError, MemoryCodeHost
from tempergraph.store.layout import state_root_path

from .test_cause_bindings_run import DAY, seed, set_day
from .test_cli import cli
from .test_loop_child import friction_ticket, judge_says
from .test_loop_issues import MARKER_LINE, MINE, pkg, trialled  # noqa: F401 - `pkg` is a fixture
from .test_loop_title_key_ids import bare
from .test_outbox_verbs import _set_cap
from .test_run import registry

AUTO = "Written by tempergraph's improvement loop (unconfirmed)."
HAND = "Written by tempergraph's improvement loop (confirmed)."
REPO = "team/notes"
TOOL = "mcp__srv@owner__run"  # a tool name as a session recorded it
CAUSE = f"unknown_tool_name:{TOOL}"
NOW = datetime(2026, 6, 15, 12, 0, tzinfo=UTC)


class Host(MemoryCodeHost):
    """A memory code host that can refuse every write."""

    refuse = False

    def create(self, repo: str, title: str, body: str, labels: list[str]) -> str:
        if self.refuse:
            raise CodeHostError("refused")
        return super().create(repo, title, body, labels)

    def comment(self, repo: str, number: int, body: str) -> str:
        if self.refuse:
            raise CodeHostError("refused")
        return super().comment(repo, number, body)


def exit_of(root: Path, n: int, host: Any, cause: str = CAUSE, **ticket: Any) -> list[dict[str, Any]]:
    """The loop child on the final exit of run `demo/F-<n>`, whose one finding holds `@` in its cause detail, in a
    criterion id and in two versions."""
    t = {**friction_ticket(root, n, (cause,), second_run=True), **ticket}  # HLF-B1: a second run saw the finding
    for task in (f"F-{n}", "F-prior"):  # the second run's finding names the same failing thing: a count takes one (CID-B4)
        path = record.findings_path(root, "demo", task)
        doc = json.loads(path.read_text())
        for f in doc["findings"]:
            f.update(failed=["crit@owner"], workflow_version="1.0@x", executor_version="2@1")
        path.write_text(json.dumps(doc))
    reg = registry(standin("claude", judges=[judge_says(0.9) for _ in range(4)]))
    return [r for r in child.process(t, reg, host)["results"] if r["op"] not in ("bound", "prebound")]


def texts(host: MemoryCodeHost) -> list[str]:
    return [*(i["title"] + "\n" + i["body"] for i in host.issues if "tempergraph-loop" in i["labels"]
              and i["body"].startswith("Written by")), *(c["body"] for c in host.comments)]


def clean(host: MemoryCodeHost) -> None:
    assert texts(host) and not any("@" in t or TOOL in t or "owner" in t for t in texts(host))


def first(text: str) -> str:
    lines = text.splitlines()
    return lines[1] if lines[0].startswith("<!-- tg-agent:") else lines[0]


def test_lit_every_text_of_an_automatic_send_has_the_line_and_no_mention(  # LIT-AC1, LIT-AC2, LIT-AC3; AC 1, AC 2, AC 3
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    set_day(monkeypatch, DAY)
    own = MemoryCodeHost()  # a new issue, then a comment on it
    root = tmp_path / "own" / ".tempergraph"
    assert [r["op"] for r in exit_of(root, 1, own)] == ["filed"]
    (issue,) = own.issues
    assert bare(issue["title"]) == "[loop] demo: unknown_tool_name:redacted"
    assert issue["body"].splitlines()[0] == AUTO and issue["body"].splitlines()[1].startswith("<!-- tempergraph:fp=")
    assert {"tempergraph-loop", "machine-filed"} <= set(issue["labels"])
    assert [r["op"] for r in exit_of(root, 2, own)] == ["commented"]  # its fingerprint is still read: no second issue
    assert len(own.issues) == 1 and own.comments[0]["number"] == 1
    assert own.comments[0]["body"].splitlines()[0] == AUTO and bindings.is_loop_comment(own.comments[0]["body"])
    clean(own)

    pre = MemoryCodeHost()  # a comment on the open issue of a person that names the cause
    pre.create(REPO, "a person's issue", "it is slow\ntempergraph:bind=demo/slow_step", ["bug"])
    assert [r["op"] for r in exit_of(tmp_path / "pre" / ".tempergraph", 1, pre, cause="slow_step")] == ["commented"]
    lines = pre.comments[0]["body"].splitlines()
    assert lines[0] == AUTO and "`slow_step`" in lines[1] and lines[2].startswith("<!-- tempergraph:fp=")
    assert bindings.is_loop_comment(pre.comments[0]["body"]) and len(pre.issues) == 1
    clean(pre)

    dup = MemoryCodeHost()  # a comment on the target a closed duplicate names
    seed(dup, [("person", "duplicate of #1")], closed_days_ago=31, cause=CAUSE)
    assert [r["op"] for r in exit_of(tmp_path / "dup" / ".tempergraph", 1, dup)] == ["commented"]
    lines = dup.comments[0]["body"].splitlines()
    assert lines[0] == AUTO and "`unknown_tool_name:redacted`" in lines[1] and dup.comments[0]["number"] == 1
    assert bindings.is_loop_comment(dup.comments[0]["body"]) and len(dup.issues) == 2
    assert not any("@" in c["body"] or TOOL in c["body"] for c in dup.comments)


def test_lit_a_trial_result_keeps_its_marker_in_each_kind_of_send(  # LIT-AC4, LIT-AC5; AC 1, AC 2
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    from tempergraph.improve import trials as trl

    root, _spec, out = trialled(repo, pkg, [MINE])
    out = {**out, "reason": "guard@owner"}
    host = Host()
    box = filing.Outbox.at(root)
    monkeypatch.setattr("tempergraph.cli.improve._host", lambda: host)
    trl.comment_result(root, out, host, autonomy="file")  # sent at once
    host.refuse = True
    trl.comment_result(root, out, host, autonomy="file")  # refused: queued
    code, doc, err = cli(repo, None, "improve", "outbox", "send")  # refused again by hand: it stays as it was
    assert code == 0 and (doc["sent"], doc["stayed"]) == (0, 1), err
    assert all(HAND not in str(e["body"]) for e in box.entries())
    host.refuse = False
    filing.file([], host, box, now=NOW)  # the loop's own filing sends it: nobody confirmed it
    assert len(host.comments) == 2 and not box.entries()
    host.refuse = True
    trl.comment_result(root, out, host, autonomy="file")
    host.refuse = False
    code, doc, err = cli(repo, None, "improve", "outbox", "send")  # by hand
    assert code == 0 and (doc["sent"], doc["stayed"]) == (1, 0), err
    kinds = [first(c["body"]) for c in host.comments]
    assert kinds == [AUTO, AUTO, HAND]
    for c in host.comments:
        assert c["body"].splitlines()[0] == MARKER_LINE and bindings.is_loop_comment(c["body"])
        assert "@" not in c["body"] and "owner" not in c["body"] and c["body"].count("Written by tempergraph's") == 1


def old_entries(person: int) -> list[dict[str, Any]]:
    """Entries as the outbox held them before the line, the label and the check on `@`."""
    fp = "<!-- tempergraph:fp=0123456789abcdef -->"
    return [{"op": "comment", "repo": REPO, "number": person, "body": fp + "\n\n**Seen again**: cc @owner",
             "fingerprint": "0123456789abcdef"},
            {"op": "create", "repo": REPO, "title": f"[loop] demo: {CAUSE}", "labels": ["tempergraph-loop"],
             "body": "<!-- tempergraph:fp=aaaabbbbccccdddd -->\n## Summary\ncc @owner", "fingerprint": "aaaabbbbccccdddd"}]


def outbox_of(repo: Path, entries: list[dict[str, Any]]) -> filing.Outbox:
    box = filing.Outbox.at(state_root_path(repo))
    for e in entries:
        box.add(e)
    return box


def stored(box: filing.Outbox) -> str:
    return "\n".join(str(e.get("body") or "") + "\n" + str(e.get("comment") or "") for e in box.entries())


def test_lit_an_old_entry_the_loop_sends_itself_has_the_line_and_no_mention(  # LIT-AC1, LIT-AC2, LIT-AC3; AC 1, AC 2
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    set_day(monkeypatch, DAY)
    host = Host(clock=lambda: DAY)  # type: ignore[call-arg]
    host.create(REPO, "a person's issue", "body", ["bug"])
    box = outbox_of(repo, old_entries(1))
    exit_of(state_root_path(repo), 1, host, cause="slow_step", issue_cap=50)  # the child takes the outbox first
    assert not box.entries()
    old_comment = host.comments[0]["body"]
    assert old_comment.splitlines()[0] == AUTO and "@" not in old_comment and bindings.is_loop_comment(old_comment)
    old_issue = next(i for i in host.issues if "aaaabbbbccccdddd" in i["body"])
    assert bare(old_issue["title"]) == "[loop] demo: unknown_tool_name:redacted"
    assert old_issue["body"].splitlines()[0] == AUTO and "@" not in old_issue["body"]
    assert {"tempergraph-loop", "machine-filed"} <= set(old_issue["labels"])


def test_lit_the_line_is_true_after_a_cap_and_after_a_refusal(  # LIT-AC5; AC 2
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    set_day(monkeypatch, DAY)
    root = state_root_path(repo)
    host = Host(clock=lambda: datetime.now(UTC))  # type: ignore[call-arg]
    host.create(REPO, "a person's issue", "body", ["bug"])
    host.issues[0]["created_at"] = "2026-01-01T00:00:00Z"
    monkeypatch.setattr("tempergraph.cli.improve._host", lambda: host)
    host.refuse = True
    exit_of(root, 1, host)  # the run's own create is refused and queued
    box = outbox_of(repo, old_entries(1))
    assert len(box.entries()) == 3
    code, doc, err = cli(repo, None, "improve", "outbox", "send")  # by hand, refused: all three go back
    assert code == 0 and (doc["sent"], doc["stayed"]) == (0, 3), err
    assert "after a confirmation" not in stored(box) and "@" not in "".join(
        str(e.get("title") or "") for e in box.entries() if e.get("fingerprint") != "aaaabbbbccccdddd")
    host.refuse = False
    _set_cap(1)
    code, doc, err = cli(repo, None, "improve", "outbox", "send")  # by hand under a cap of 1: one create stays
    assert code == 0 and (doc["sent"], doc["stayed"]) == (2, 1), err
    assert first(host.comments[0]["body"]) == HAND and first(host.issues[1]["body"]) == HAND
    assert "after a confirmation" not in stored(box)
    monkeypatch.setattr(child, "filing_clock", lambda: datetime.now(UTC))
    exit_of(root, 2, host, cause="slow_step", issue_cap=50)  # the loop's own filing sends the one that stayed
    assert not box.entries()
    late = host.issues[2]
    assert first(late["body"]) == AUTO and "after a confirmation" not in late["body"]
    assert not any("@" in i["title"] + i["body"] for i in host.issues[1:])
    assert not any("@" in c["body"] for c in host.comments)
