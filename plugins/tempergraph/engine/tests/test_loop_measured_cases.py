"""The measured cases of the loop's reports end to end against a memory code host, and a canary over every line a
report publishes (AC 9: OEV-AC2, CID-AC2, CID-AC3, BND-AC1, OVL-AC1, SAC-AC3; ISS-B10, BND-B4, OEV-B8)."""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any

from tempergraph.improve import filing
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Outbox, decide

from .test_filing import friction
from .test_loop_cause_identity import REPO as KEY_REPO
from .test_loop_cause_identity import at, finding, issue, plain_line, send
from .test_loop_event_reports import CANARY, d, file_all, four, fp, ops
from .test_loop_issue_cap_lock import SlowCreate, same_cause
from .test_seen_again_comment import count_of, file_one, only


def test_one_pause_with_four_findings_is_one_issue_and_no_free_text(tmp_path: Path) -> None:  # AC 9, OEV-AC2
    host = MemoryCodeHost()
    results = file_all(host, tmp_path, *four())
    assert len(host.issues) == 1 and not host.comments
    assert ops(results) == {fp(1): "filed", fp(2): "grouped", fp(3): "grouped", fp(4): "grouped"}
    assert "judge_blocked:c1" in host.issues[0]["title"]


def test_a_changed_key_meets_an_old_open_muted_and_bound_issue_unchanged(tmp_path: Path) -> None:
    # AC 9, CID-AC2, CID-AC3, BND-AC1: issues made before key ids exist take the keyed sightings; none is rewritten
    host = MemoryCodeHost()
    old_open = issue(host, plain_line("check_fail:draft"))
    before = (host.issues[0]["body"], host.issues[0]["state"])
    send(host, tmp_path / "a", finding(["a"], unit="other"))
    send(host, tmp_path / "a", finding(["b"], thread="demo/T-2"))
    assert len(host.issues) == 1 and {c["number"] for c in host.comments} == {old_open}
    assert (host.issues[0]["body"], host.issues[0]["state"]) == before

    muted = MemoryCodeHost()
    n = issue(muted, plain_line("check_fail:draft"))
    muted.close(KEY_REPO, n, "not_planned", at(10))
    assert [r["op"] for r in send(muted, tmp_path / "b", finding(["a"]))] == ["muted"]
    assert len(muted.issues) == 1 and not muted.comments

    bound = MemoryCodeHost()
    target = issue(bound, "person's")
    old = issue(bound, plain_line("check_fail:draft"))
    bound.add_comment(KEY_REPO, old, f"duplicate of #{target}", "person", at(20))
    bound.close(KEY_REPO, old, "duplicate", at(19))
    send(bound, tmp_path / "c", finding(["a"]))
    assert len(bound.issues) == 2 and {c["number"] for c in bound.comments} == {target}


def test_two_filings_of_one_cause_at_once_leave_one_issue_and_one_comment(tmp_path: Path) -> None:
    # AC 9, OVL-AC1: separate state roots, the hold is the machine's
    host = SlowCreate()

    def run(tag: str) -> None:
        filing.file(same_cause(KEY_REPO, tag), host, Outbox.at(tmp_path / tag), issue_cap=None)

    first = threading.Thread(target=run, args=("a",))
    second = threading.Thread(target=run, args=("b",))
    first.start()
    time.sleep(0.1)
    second.start()
    first.join()
    second.join()
    assert len(host.issues) == 1 and len(host.comments) == 1


def test_a_refused_edit_waits_and_a_later_filing_delivers_it(tmp_path: Path) -> None:  # AC 9, SAC-AC3
    host = MemoryCodeHost()
    file_one(host, tmp_path, 0)
    file_one(host, tmp_path, 1)
    host.fail_edit = 1
    (res,) = file_one(host, tmp_path, 2)
    assert res["op"] == "queued" and count_of(only(host)) == 1
    filing.file([], host, Outbox.at(tmp_path))
    assert count_of(only(host)) == 2 and not Outbox.at(tmp_path).entries()


def test_no_published_line_holds_free_text(tmp_path: Path) -> None:  # AC 9, ISS-B10, OEV-B8
    host = MemoryCodeHost()
    file_all(host, tmp_path, *four())  # a report with followers
    file_all(host, tmp_path, d("no_change", 9, [9], count=3))  # a later sighting, counted on the one comment
    file_all(host, tmp_path, d("judge_blocked:c1", 10, [4, 9], thread="demo/T-2"), dry_run=True)
    rows: list[Any] = [*host.issues, *host.comments]
    assert rows
    for row in rows:
        assert CANARY not in str(row)
    decision = decide(friction(cause="same", fingerprint="a" + "0" * 15), [], KEY_REPO)
    out = filing.file([decision], host, Outbox.at(tmp_path / "x"), issue_cap=None, dry_run=True)
    assert CANARY not in str(out)
