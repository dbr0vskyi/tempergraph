"""One lock per repository around the count and the creates (ICAP-AC12; task AC 12)."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import filing
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Decision, Outbox, decide

from .test_filing import friction

REPO_A = "team/notes"
REPO_B = "team/other"


@dataclass
class SlowCreate(MemoryCodeHost):
    delay: float = 0.4

    def create(self, repo: str, title: str, body: str, labels: list[str]) -> str:
        time.sleep(self.delay)
        return super().create(repo, title, body, labels)


def two_creates(repo: str, tag: str) -> list[Decision]:
    return [decide(friction(cause=f"{tag}_{i}", fingerprint=f"{tag}{i:015x}"[:16]), [], repo) for i in range(2)]


def both(host: MemoryCodeHost, tmp_path: Path, repo_a: str, repo_b: str, cap: int | None = 1,
         decisions: Callable[[str, str], list[Decision]] = two_creates) -> list[list[dict[str, Any]]]:
    out: list[list[dict[str, Any]]] = [[], []]

    def call(n: int, repo: str, tag: str) -> None:
        out[n] = filing.file(decisions(repo, tag), host, Outbox.at(tmp_path / tag), issue_cap=cap)

    first = threading.Thread(target=call, args=(0, repo_a, "a"))
    second = threading.Thread(target=call, args=(1, repo_b, "b"))
    first.start()
    time.sleep(0.1)  # the second starts before the first has ended
    second.start()
    first.join()
    second.join()
    return out


def test_icap_ac12_two_filings_on_one_repository_open_one_issue(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ICAP-AC12; AC 12
    monkeypatch.setenv("TEMPERGRAPH_HOME", str(tmp_path / "home"))
    host = SlowCreate()
    got = both(host, tmp_path, REPO_A, REPO_A)
    assert len(host.issues) == 1
    assert sum(len(Outbox.at(tmp_path / t).entries()) for t in ("a", "b")) == 3
    assert [r["op"] for r in got[0]] == ["filed", "capped"] and [r["op"] for r in got[1]] == ["capped", "capped"]
    assert list((tmp_path / "home" / "locks" / "loop-issue-cap").glob("*.lock"))


def test_icap_ac12_filings_on_two_repositories_open_one_issue_each(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ICAP-AC12; AC 12
    monkeypatch.setenv("TEMPERGRAPH_HOME", str(tmp_path / "home"))
    host = SlowCreate()
    both(host, tmp_path, REPO_A, REPO_B)
    assert sorted(i["repo"] for i in host.issues) == [REPO_A, REPO_B]
    assert len(list((tmp_path / "home" / "locks" / "loop-issue-cap").glob("*.lock"))) == 2


def test_icap_ac12_a_lock_not_got_keeps_the_creates_as_an_unreadable_count(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ICAP-AC12, ICAP-AC7; AC 8, AC 12
    from tempergraph.durability import lock

    monkeypatch.setenv("TEMPERGRAPH_HOME", str(tmp_path / "home"))

    def refuse(path: Path, timeout_s: float = 60.0) -> Any:
        raise lock.LockHeld(path, {})

    monkeypatch.setattr(lock, "exclusive", refuse)
    host = MemoryCodeHost()
    res = filing.file(two_creates(REPO_A, "a"), host, Outbox.at(tmp_path / "a"), issue_cap=3)
    assert [r["op"] for r in res] == ["capped", "capped"] and all(r["note"] == "count_unreadable" for r in res)
    assert not host.issues and len(Outbox.at(tmp_path / "a").entries()) == 2


def test_icap_ac15_a_lock_not_got_stops_no_create_under_no_cap(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ICAP-AC15; AC 1
    from tempergraph.durability import lock

    monkeypatch.setenv("TEMPERGRAPH_HOME", str(tmp_path / "home"))

    def refuse(path: Path, timeout_s: float = 60.0) -> Any:
        raise lock.LockHeld(path, {})

    monkeypatch.setattr(lock, "exclusive", refuse)
    host = MemoryCodeHost()
    res = filing.file(two_creates(REPO_A, "a"), host, Outbox.at(tmp_path / "a"), issue_cap=None)
    assert [r["op"] for r in res] == ["filed", "filed"] and len(host.issues) == 2
    assert not Outbox.at(tmp_path / "a").entries()


def test_icap_ac15_no_cap_takes_no_repository_lock(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ICAP-AC15; AC 1
    monkeypatch.setenv("TEMPERGRAPH_HOME", str(tmp_path / "home"))
    host = MemoryCodeHost()
    filing.file(two_creates(REPO_A, "a"), host, Outbox.at(tmp_path / "a"), issue_cap=None)
    assert len(host.issues) == 2
    assert not list((tmp_path / "home" / "locks" / "loop-issue-cap").glob("*"))


def same_cause(repo: str, tag: str) -> list[Decision]:
    return [decide(friction(cause="same", fingerprint=f"{tag}{0:015x}"[:16]), [], repo)]


def own_cause(repo: str, tag: str) -> list[Decision]:
    return [decide(friction(cause=f"cause_{tag}", fingerprint=f"{tag}{0:015x}"[:16]), [], repo)]


def test_icap_ac17_two_filings_of_one_cause_leave_one_issue_and_one_comment_under_a_cap(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ICAP-AC17; AC 5
    monkeypatch.setenv("TEMPERGRAPH_HOME", str(tmp_path / "home"))
    host = SlowCreate()
    both(host, tmp_path, REPO_A, REPO_A, cap=5, decisions=same_cause)
    assert len(host.issues) == 1 and len(host.comments) == 1


def test_icap_ac17_two_filings_of_one_cause_leave_one_issue_and_one_comment_under_no_cap(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ICAP-AC17, ICAP-AC9; AC 5
    # ICAP-AC9: one issue and one comment, with no bound involved
    monkeypatch.setenv("TEMPERGRAPH_HOME", str(tmp_path / "home"))
    host = SlowCreate()
    both(host, tmp_path, REPO_A, REPO_A, cap=None, decisions=same_cause)
    assert len(host.issues) == 1 and len(host.comments) == 1
    assert "Sightings: 1" in host.comments[0]["body"].splitlines()  # the second filing is counted, under no bound
    assert list((tmp_path / "home" / "locks" / "loop-issue-cause").glob("*.lock"))


@pytest.mark.parametrize("caps", [(5, None), (None, 5)])
def test_icap_ac17_two_filings_of_one_cause_under_mixed_cap_settings_leave_one_issue_and_one_comment(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caps: tuple[int | None, int | None]) -> None:  # ICAP-AC17; AC 5
    monkeypatch.setenv("TEMPERGRAPH_HOME", str(tmp_path / "home"))
    host = SlowCreate()

    def call(tag: str, cap: int | None) -> None:
        filing.file(same_cause(REPO_A, tag), host, Outbox.at(tmp_path / tag), issue_cap=cap)

    first = threading.Thread(target=call, args=("a", caps[0]))
    second = threading.Thread(target=call, args=("b", caps[1]))
    first.start()
    time.sleep(0.1)  # the second starts before the first has ended
    second.start()
    first.join()
    second.join()
    assert len(host.issues) == 1 and len(host.comments) == 1


def test_icap_ac17_two_filings_of_two_causes_under_no_cap_leave_one_issue_each(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ICAP-AC17; AC 5
    monkeypatch.setenv("TEMPERGRAPH_HOME", str(tmp_path / "home"))
    host = SlowCreate()
    both(host, tmp_path, REPO_A, REPO_A, cap=None, decisions=own_cause)
    assert len(host.issues) == 2 and not host.comments
