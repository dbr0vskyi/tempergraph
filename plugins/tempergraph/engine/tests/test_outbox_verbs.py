"""`improve outbox list` and `improve outbox clear` on a fixture filing outbox (CLI-B21 to CLI-B23, CLI-B26; task AC 2)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tempergraph.constants import ExitCode
from tempergraph.store.layout import state_root_path

from .conftest import hash_tree
from .test_cli import cli


def _ago(days: float) -> str:
    return (datetime.now(UTC) - timedelta(days=days)).isoformat(timespec="seconds")


def write_outbox(repo: Path, entries: list[dict]) -> Path:
    path = state_root_path(repo) / "filing-outbox.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(e) + "\n" for e in entries), encoding="utf-8")
    return path


def fixture(repo: Path) -> Path:
    return write_outbox(repo, [
        {"op": "create", "repo": "acme/notes", "title": "loop: a cause", "body": "SECRET BODY",
         "fingerprint": "f1", "queued_at": _ago(2)},
        {"op": "comment", "repo": "acme/notes", "number": 7, "body": "SECRET COMMENT", "fingerprint": "f1",
         "queued_at": _ago(3)},
        {"op": "reopen", "repo": "acme/notes", "number": 12, "queued_at": _ago(1)},
        {"op": "comment", "repo": "acme/other", "number": 3, "body": "SECRET"},
    ])


def entries_of(repo: Path) -> list[dict]:
    code, doc, err = cli(repo, None, "improve", "outbox", "list")
    assert code == 0, err
    return doc["entries"]


def test_cli_ac12_list_prints_entries_oldest_first_without_a_body_and_writes_nothing(repo: Path) -> None:  # CLI-AC12, AC 2
    path = fixture(repo)
    before = hash_tree(state_root_path(repo))
    code, doc, _ = cli(repo, None, "improve", "outbox", "list")
    assert code == 0 and doc["schema_version"] == 1
    got = doc["entries"]
    assert [e["age_days"] for e in got] == [3.0, 2.0, 1.0, None]  # oldest first, one decimal, no queue time last
    assert [e["op"] for e in got[:3]] == ["comment", "create", "reopen"]
    create = next(e for e in got if e["op"] == "create")
    assert create["title"] == "loop: a cause" and create["repo"] == "acme/notes" and create["fingerprint"] == "f1"
    assert "number" not in create
    comment = next(e for e in got if e["op"] == "comment" and e["repo"] == "acme/notes")
    assert comment["number"] == 7 and "title" not in comment
    bare = next(e for e in got if e["repo"] == "acme/other")
    assert bare["age_days"] is None and bare["fingerprint"] is None
    assert "SECRET" not in json.dumps(doc) and all("body" not in e for e in got)
    assert hash_tree(state_root_path(repo)) == before and path.exists()


def test_cli_ac12_an_absent_outbox_lists_no_entry_and_writes_nothing(repo: Path) -> None:  # CLI-AC12, AC 2
    root = state_root_path(repo)
    before = hash_tree(root)
    code, doc, _ = cli(repo, None, "improve", "outbox", "list")
    assert code == 0 and doc["entries"] == []
    assert hash_tree(root) == before


def test_cli_ac13_clear_by_fingerprint_removes_those_and_keeps_the_others(repo: Path) -> None:  # CLI-AC13, AC 2
    fixture(repo)
    code, doc, err = cli(repo, None, "improve", "outbox", "clear", "--fingerprint", "f1")
    assert code == 0, err
    assert doc["removed"] == 2 and "caller" in doc
    assert sorted(e["op"] for e in entries_of(repo)) == ["comment", "reopen"]


def test_cli_ac13_clear_all_empties_the_outbox_and_prints_the_caller_block(repo: Path) -> None:  # CLI-AC13, AC 2
    fixture(repo)
    code, doc, err = cli(repo, None, "improve", "outbox", "clear", "--all")
    assert code == 0, err
    assert doc["removed"] == 4 and doc["caller"]
    assert entries_of(repo) == []


def test_cli_ac13_an_outbox_of_entries_with_no_fingerprint_is_untouched_by_a_fingerprint(repo: Path) -> None:  # CLI-AC13, AC 2
    write_outbox(repo, [{"op": "reopen", "repo": "acme/notes", "number": 12}, {"op": "comment", "repo": "a/b", "number": 1}])
    code, doc, _ = cli(repo, None, "improve", "outbox", "clear", "--fingerprint", "f1")
    assert code == 0 and doc["removed"] == 0
    assert len(entries_of(repo)) == 2


@pytest.mark.parametrize("argv", [(), ("--all", "--fingerprint", "f1")])
def test_cli_ac13_clear_without_one_scope_is_refused_and_leaves_the_outbox(repo: Path, argv: tuple[str, ...]) -> None:  # CLI-AC13, AC 2
    path = fixture(repo)
    raw = path.read_bytes()
    code, _, err = cli(repo, None, "improve", "outbox", "clear", *argv)
    assert code == ExitCode.USAGE
    assert "--all" in err and "--fingerprint" in err
    assert path.read_bytes() == raw


def test_cli_ac15_the_help_names_list_and_clear(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:  # CLI-AC15, AC 2
    capsys.readouterr()
    cli(repo, None, "improve", "outbox", "--help")
    text = capsys.readouterr().out
    assert "list" in text and "clear" in text and "send" in text


def test_icap_ac10_list_marks_an_entry_kept_for_the_cap_and_no_other(repo: Path) -> None:  # ICAP-AC10
    write_outbox(repo, [
        {"op": "create", "repo": "acme/notes", "title": "t", "body": "b", "fingerprint": "f1", "queued_at": _ago(1),
         "capped": True},
        {"op": "comment", "repo": "acme/notes", "number": 7, "body": "c", "fingerprint": "f2", "queued_at": _ago(2)},
    ])
    before = hash_tree(state_root_path(repo))
    got = entries_of(repo)
    create = next(e for e in got if e["op"] == "create")
    comment = next(e for e in got if e["op"] == "comment")
    assert create["capped"] is True and "capped" not in comment
    assert hash_tree(state_root_path(repo)) == before


def test_icap_ac10_a_refused_delivery_puts_a_kept_create_back_and_the_listing_drops_the_mark(
    repo: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:  # ICAP-AC10
    from tempergraph.improve import filing
    from tempergraph.improve.codehost import LOOP_LABEL, CodeHostError, MemoryCodeHost
    from tempergraph.improve.filing import Outbox, decide

    from .test_filing import friction

    class Refusing(MemoryCodeHost):
        refuse = False

        def comment(self, repo: str, number: int, body: str) -> str:
            if self.refuse:
                raise CodeHostError("refused")
            return super().comment(repo, number, body)

    now = datetime.now(UTC)
    host = Refusing(clock=lambda: now)
    box = Outbox.at(state_root_path(repo))
    found = [decide(friction(cause=f"cause_{i}", fingerprint=f"{i:016x}"), [], "team/notes") for i in range(2)]
    filing.file(found, host, box, issue_cap=1, now=now)  # cause_0 is sent, cause_1 is kept for the cap
    (kept,) = box.entries()
    assert kept["capped"] is True
    assert [e.get("capped") for e in entries_of(repo)] == [True]
    lines = [ln for ln in kept["body"].splitlines() if ln.startswith("<!-- tempergraph:")]
    host.create("team/notes", "someone's", "\n".join(lines), [LOOP_LABEL])  # the cause now has an open issue
    host.refuse = True
    filing.file([], host, box, issue_cap=1, now=now)
    (back,) = entries_of(repo)
    assert back["op"] == "create" and "capped" not in back


def _creates(n: int, *, old: int = 0) -> list[dict]:
    rows = [{"op": "create", "repo": "acme/notes", "title": f"loop: cause {i}", "body": f"body {i}",
             "fingerprint": f"fp{i:02d}", "queued_at": _ago(1 + i / 100)} for i in range(n)]
    rows += [{"op": "create", "repo": "acme/notes", "title": f"loop: old {i}", "body": "x", "fingerprint": f"old{i}",
              "queued_at": _ago(31)} for i in range(old)]
    return rows


def _set_cap(cap: int) -> None:
    from tempergraph.store.layout import home_path

    path = home_path() / "config" / "settings.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema_version": 1, "defaults": {"run.loop_issue_cap": cap}}), encoding="utf-8")


def test_icap_ac13_the_verb_reads_the_cap_the_settings_files_give(repo: Path) -> None:  # ICAP-AC13, AC 1
    from tempergraph.cli.improve import _file_issue_cap
    from tempergraph.store.layout import home_path

    root = state_root_path(repo)
    path = home_path() / "config" / "settings.json"
    path.parent.mkdir(parents=True, exist_ok=True)

    def write(doc: object) -> None:
        path.write_text(doc if isinstance(doc, str) else json.dumps({"schema_version": 1, **doc}), encoding="utf-8")

    path.unlink(missing_ok=True)
    assert _file_issue_cap(root) is None
    write("{not json")
    assert _file_issue_cap(root) is None
    write({"defaults": {"run.loop_issue_cap": 51}})
    assert _file_issue_cap(root) is None
    write({"defaults": {"run.loop_dry_run": True}})
    assert _file_issue_cap(root) is None
    write({"defaults": {"run.loop_issue_cap": 0}})
    assert _file_issue_cap(root) == 0
    write({"defaults": {"run.loop_issue_cap": 7}})
    assert _file_issue_cap(root) == 7
    write({"defaults": {"run.loop_issue_cap": 7}, "overrides": [{"workflow": "*", "set": {"run.loop_issue_cap": 4}}]})
    assert _file_issue_cap(root) == 4


def test_icap_ac13_send_delivers_under_the_cap_the_settings_give(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ICAP-AC13
    from tempergraph.improve.codehost import MemoryCodeHost

    host = MemoryCodeHost()
    monkeypatch.setattr("tempergraph.cli.improve._host", lambda: host)
    _set_cap(3)
    write_outbox(repo, _creates(12, old=1))
    code, doc, err = cli(repo, None, "improve", "outbox", "send")
    assert code == 0, err
    assert (doc["sent"], doc["stayed"], doc["dropped"]) == (3, 9, 1) and doc["caller"]
    assert len(host.issues) == 3 and len(entries_of(repo)) == 9
    code, doc, _ = cli(repo, None, "improve", "outbox", "list")
    assert code == 0 and len(doc["entries"]) == 9
    code, doc, _ = cli(repo, None, "improve", "outbox", "send")  # the same UTC day: none
    assert code == 0 and (doc["sent"], doc["stayed"]) == (0, 9) and len(host.issues) == 3


def test_lfs_ac18_list_marks_an_entry_kept_for_an_unread_list(repo: Path) -> None:  # LFS-AC18
    write_outbox(repo, [
        {"op": "create", "repo": "acme/notes", "title": "loop: a", "body": "B", "fingerprint": "f1",
         "queued_at": _ago(2), "list_unreadable": True},
        {"op": "create", "repo": "acme/notes", "title": "loop: b", "body": "B", "fingerprint": "f2",
         "queued_at": _ago(1), "capped": True}])
    first, second = entries_of(repo)
    assert first["list_unreadable"] is True and "capped" not in first
    assert second["capped"] is True and "list_unreadable" not in second


def test_icap_ac15_send_under_no_cap_delivers_every_create(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ICAP-AC13, ICAP-AC15; AC 1
    from tempergraph.improve.codehost import MemoryCodeHost
    from tempergraph.store.layout import home_path

    host = MemoryCodeHost()
    monkeypatch.setattr("tempergraph.cli.improve._host", lambda: host)
    (home_path() / "config" / "settings.json").unlink(missing_ok=True)
    write_outbox(repo, _creates(12, old=1))
    code, doc, err = cli(repo, None, "improve", "outbox", "send")
    assert code == 0, err
    assert (doc["sent"], doc["stayed"], doc["dropped"]) == (12, 0, 1)
    assert len(host.issues) == 12 and not entries_of(repo)


def test_lit_ac1_send_by_hand_begins_an_issue_and_a_comment_with_the_confirmed_line(  # LIT-AC1, AC 2
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from tempergraph.improve.codehost import MemoryCodeHost

    host = MemoryCodeHost()
    host.create("acme/notes", "a person's issue", "body", ["bug"])
    monkeypatch.setattr("tempergraph.cli.improve._host", lambda: host)
    _set_cap(3)
    line = "Written by tempergraph's improvement loop (unconfirmed)."
    write_outbox(repo, [
        {"op": "create", "repo": "acme/notes", "title": "[loop] a cause", "body": line + "\nbody", "fingerprint": "f1",
         "labels": ["tempergraph-loop"], "queued_at": _ago(2)},
        {"op": "comment", "repo": "acme/notes", "number": 1, "body": line + "\nnote", "fingerprint": "f1",
         "queued_at": _ago(3)},
    ])
    code, doc, err = cli(repo, None, "improve", "outbox", "send")
    assert code == 0, err
    assert (doc["sent"], doc["stayed"], doc["dropped"]) == (2, 0, 0)
    confirmed = "Written by tempergraph's improvement loop (confirmed)."
    assert host.issues[-1]["body"].startswith(confirmed + "\n") and line not in host.issues[-1]["body"]
    assert host.comments[0]["body"].startswith(confirmed + "\n") and line not in host.comments[0]["body"]


def test_icap_ac14_send_to_another_repository_gives_the_notice_the_same_for_a_person_and_an_agent(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ICAP-AC14 (AC 1, AC 2)
    from tempergraph.improve import reports
    from tempergraph.improve.codehost import MemoryCodeHost

    host = MemoryCodeHost()
    monkeypatch.setattr("tempergraph.cli.improve._host", lambda: host)
    _set_cap(3)
    notices = []
    agent = ({"CLAUDECODE": "1"}, False)
    for n, signals in enumerate((({}, True), agent)):
        write_outbox(repo, [{"op": "create", "repo": "acme/notes", "title": f"[loop] c{n}", "body": "body",
                             "fingerprint": f"fp{n}", "queued_at": _ago(1)}])
        code, doc, err = cli(repo, None, "improve", "outbox", "send", signals=signals)
        assert code == 0, err
        assert doc["notice"] in err and "acme/notes" in doc["notice"]
        for word in ("--dry-run", "loop_dry_run", "TEMPERGRAPH_AUTONOMY=record", "TEMPERGRAPH_LOOP=off",
                     "improve reports"):
            assert word in doc["notice"]
        notices.append(doc["notice"])
    assert notices[0] == notices[1] == reports.notice(["acme/notes"])
    sent = [r for r in reports.ledger_rows(state_root_path(repo)) if r["state"] == "sent"]
    assert len(sent) == 2 and all(r["number"] and r["url"] for r in sent)


def test_icap_ac14_a_ledger_that_cannot_be_written_leaves_the_notice_of_a_send(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ICAP-AC14 (AC 1)
    from tempergraph.improve import reports
    from tempergraph.improve.codehost import MemoryCodeHost

    host = MemoryCodeHost()
    monkeypatch.setattr("tempergraph.cli.improve._host", lambda: host)
    _set_cap(3)
    (state_root_path(repo) / reports.FILE).mkdir(parents=True)  # the ledger cannot be written
    write_outbox(repo, [{"op": "create", "repo": "acme/notes", "title": "[loop] c", "body": "body",
                         "fingerprint": "fp1", "queued_at": _ago(1)}])
    code, doc, err = cli(repo, None, "improve", "outbox", "send")
    assert code == 0 and len(host.issues) == 1, err
    assert doc["notice"] == reports.notice(["acme/notes"]) and doc["notice"] in err


def test_icap_ac14_a_send_that_sends_nothing_carries_no_notice(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ICAP-AC14
    from tempergraph.improve.codehost import MemoryCodeHost

    monkeypatch.setattr("tempergraph.cli.improve._host", lambda: MemoryCodeHost(down=True))
    write_outbox(repo, _creates(2))
    code, doc, err = cli(repo, None, "improve", "outbox", "send")
    assert code == 0 and "notice" not in doc and err == ""


def test_icap_ac13_send_of_twelve_creates_with_no_old_entry_drops_none(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ICAP-AC13
    from tempergraph.improve.codehost import MemoryCodeHost

    host = MemoryCodeHost()
    monkeypatch.setattr("tempergraph.cli.improve._host", lambda: host)
    _set_cap(3)
    write_outbox(repo, _creates(12))
    code, doc, err = cli(repo, None, "improve", "outbox", "send")
    assert code == 0, err
    assert (doc["sent"], doc["stayed"], doc["dropped"]) == (3, 9, 0)


def test_icap_ac13_send_on_an_absent_outbox_prints_zeros_and_writes_nothing(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ICAP-AC13
    from tempergraph.improve.codehost import MemoryCodeHost

    monkeypatch.setattr("tempergraph.cli.improve._host", lambda: MemoryCodeHost())
    root = state_root_path(repo)
    before = hash_tree(root)
    code, doc, err = cli(repo, None, "improve", "outbox", "send")
    assert code == 0, err
    assert (doc["sent"], doc["stayed"], doc["dropped"]) == (0, 0, 0)
    assert hash_tree(root) == before


def test_icap_ac13_send_with_a_down_host_exits_zero_and_keeps_every_entry(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ICAP-AC13
    from tempergraph.improve.codehost import MemoryCodeHost

    monkeypatch.setattr("tempergraph.cli.improve._host", lambda: MemoryCodeHost(down=True))
    write_outbox(repo, _creates(4))
    code, doc, err = cli(repo, None, "improve", "outbox", "send")
    assert code == 0, err
    assert doc["sent"] == 0 and doc["stayed"] == 4 and len(entries_of(repo)) == 4
