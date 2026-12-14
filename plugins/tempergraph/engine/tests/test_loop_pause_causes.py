"""The other causes of one pause under `## Run` (LRC-B14, LRC-AC8; AC 3 of task l4), filed to a fake code host."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tempergraph.improve import filing
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox, decide

from .test_filing import finding

REPO = "team/notes"
ROW = "Other causes of this pause"


def cand(cause: str, n: int, exit_code: int = 3, thread: str = "demo/T-1", started: str = "s1") -> Candidate:
    f = finding(cause=cause, fingerprint=f"{n:016x}", thread=thread, segment_exit=exit_code, segment_started=started,
                unit="draft", failed=["c-fixture"])
    return Candidate(finding=f, confidence=0.9, attributed=True)


def key(c: Candidate) -> str:
    return filing.cause_key(c.finding)


def run_section(text: str) -> str:
    return text.split("## Run\n", 1)[1].split("\n## ", 1)[0]


def file_all(host: MemoryCodeHost, tmp_path: Path, *cands: Candidate) -> list[dict[str, Any]]:
    return filing.file([decide(c, [], REPO) for c in cands], host, Outbox.at(tmp_path))


def test_each_issue_of_a_pause_names_the_cause_key_of_the_other(tmp_path: Path) -> None:
    # LRC-AC8, AC 3
    a, b = cand("retry_burst", 1), cand("no_change", 2)
    host = MemoryCodeHost()
    file_all(host, tmp_path, a, b)
    assert len(host.issues) == 2
    for issue, own, other in zip(host.issues, (a, b), (b, a), strict=True):
        run = run_section(issue["body"])
        assert ROW in run and key(other) in run and key(own) not in run
        assert other.finding["cause"] not in run  # no other fact of the other cause


def test_a_seen_again_comment_of_a_pause_names_the_other_cause_key(tmp_path: Path) -> None:
    # LRC-AC8, AC 3
    host = MemoryCodeHost()
    file_all(host, tmp_path, cand("retry_burst", 1), cand("no_change", 2))
    a2, b2 = cand("retry_burst", 3, thread="demo/T-2"), cand("no_change", 4, thread="demo/T-2")
    file_all(host, tmp_path, a2, b2)
    assert len(host.issues) == 2 and len(host.comments) == 2
    for comment, other in zip(host.comments, (b2, a2), strict=True):
        run = run_section(comment["body"])
        assert ROW in run and key(other) in run


def test_a_pause_with_one_cause_says_none(tmp_path: Path) -> None:
    # LRC-AC8, AC 3
    host = MemoryCodeHost()
    file_all(host, tmp_path, cand("retry_burst", 1))
    assert f"{ROW}: none" in run_section(host.issues[0]["body"])


def test_a_segment_that_ended_in_an_exit_shows_no_key(tmp_path: Path) -> None:
    # LRC-AC8, AC 3
    host = MemoryCodeHost()
    a, b = cand("retry_burst", 1, exit_code=1), cand("no_change", 2, exit_code=1)
    file_all(host, tmp_path, a, b)
    for issue in host.issues:
        assert ROW not in issue["body"] and key(a) not in run_section(issue["body"])
        assert key(b) not in run_section(issue["body"])


def test_causes_of_another_segment_are_not_named(tmp_path: Path) -> None:
    # LRC-AC8, AC 3: only the findings of the same thread and segment count
    host = MemoryCodeHost()
    a, b = cand("retry_burst", 1), cand("no_change", 2, started="s2")
    file_all(host, tmp_path, a, b)
    assert all(f"{ROW}: none" in run_section(i["body"]) for i in host.issues)


def test_at_most_twenty_other_causes_are_shown(tmp_path: Path) -> None:
    # LRC-AC8, AC 3
    cands = [cand(f"judge_blocked:c-{n}", n + 1) for n in range(23)]
    host = MemoryCodeHost()
    file_all(host, tmp_path, *cands)
    run = run_section(host.issues[0]["body"])
    shown = [c for c in cands[1:] if key(c) in run]
    assert len(shown) == 20 and key(cands[0]) not in run
