"""One lock per repository around the count and the creates (ICAP-AC12; task AC 12)."""

from __future__ import annotations

import threading
import time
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


def both(host: MemoryCodeHost, tmp_path: Path, repo_a: str, repo_b: str) -> list[list[dict[str, Any]]]:
    out: list[list[dict[str, Any]]] = [[], []]

    def call(n: int, repo: str, tag: str) -> None:
        out[n] = filing.file(two_creates(repo, tag), host, Outbox.at(tmp_path / tag), issue_cap=1)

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
