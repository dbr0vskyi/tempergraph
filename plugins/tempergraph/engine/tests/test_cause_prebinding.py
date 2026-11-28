"""Pre-binding a cause to an open issue a person filed (PBD-AC1 to PBD-AC9)."""

from __future__ import annotations

import json
from typing import Any

import pytest

from tempergraph.improve.codehost import CodeHostError, GhCodeHost, MemoryCodeHost

REPO = "acme/widgets"


def _gh_with(text: str, seen: list[list[str]]) -> GhCodeHost:
    host = GhCodeHost()

    def run(args: list[str], payload: dict[str, Any] | None = None) -> str:
        seen.append(args)
        return text

    host._run = run  # type: ignore[method-assign]
    return host


def _row(number: int, labels: list[str], pr: bool = False, kind: str = "User", assoc: str = "OWNER") -> dict[str, Any]:
    row: dict[str, Any] = {"number": number, "title": f"t{number}", "body": f"b{number}", "comments": number,
                           "labels": [{"name": n} for n in labels], "author_association": assoc,
                           "user": {"login": "ann", "type": kind}}
    if pr:
        row["pull_request"] = {"url": "x"}
    return row


def test_pbd_ac1_the_open_issues_are_read_by_one_paged_rest_list_without_the_loop_label() -> None:
    seen: list[list[str]] = []
    rows = [_row(1, ["bug"]), _row(2, ["tempergraph-loop"]), _row(3, [], pr=True), _row(4, [], kind="Bot", assoc="NONE"),
            _row(5, ["bug", "tempergraph-loop"])]
    host = _gh_with("\n".join(json.dumps(r) for r in rows) + "\n", seen)
    got = host.open_issues(REPO)
    assert got == [{"number": 1, "title": "t1", "body": "b1", "author_kind": "person", "comments": 1},
                   {"number": 4, "title": "t4", "body": "b4", "author_kind": "bot", "comments": 4}]
    assert len(seen) == 1
    argv = seen[0]
    assert argv[:3] == ["api", "--method", "GET"]
    assert f"repos/{REPO}/issues" in argv
    assert "state=open" in argv
    assert "--paginate" in argv
    assert all("search" not in a and "graphql" not in a for a in argv)


@pytest.mark.parametrize("repo", ["not a repo", "acme", ""])
def test_pbd_ac1_a_bad_repository_is_refused_before_any_request(repo: str) -> None:
    seen: list[list[str]] = []
    with pytest.raises(CodeHostError):
        _gh_with("", seen).open_issues(repo)
    assert seen == []


def _mem() -> MemoryCodeHost:
    host = MemoryCodeHost()
    base = {"repo": REPO, "state": "open", "url": "u", "body": "x"}
    host.issues += [
        {**base, "number": 1, "title": "no labels key"},
        {**base, "number": 2, "title": "person", "labels": []},
        {**base, "number": 3, "title": "bot", "labels": ["bug"], "author_kind": "bot"},
        {**base, "number": 4, "title": "pr", "labels": [], "pull_request": {"url": "x"}},
        {**base, "number": 5, "title": "closed", "labels": [], "state": "closed"},
        {**base, "number": 6, "title": "loop", "labels": ["tempergraph-loop"]},
        {**base, "number": 7, "title": "other repo", "labels": [], "repo": "acme/other"},
    ]
    host.add_comment(REPO, 2, "hi", "person", "2026-01-01T00:00:00Z")
    return host


def test_pbd_ac1_the_memory_host_gives_the_same_shape() -> None:
    got = _mem().open_issues(REPO)
    assert got == [{"number": 2, "title": "person", "body": "x", "author_kind": "person", "comments": 1},
                   {"number": 3, "title": "bot", "body": "x", "author_kind": "bot", "comments": 0}]


def test_pbd_ac1_the_memory_host_fails_on_demand_and_when_down() -> None:
    host = _mem()
    host.fail_open_issues = 2
    for _ in range(2):
        with pytest.raises(CodeHostError):
            host.open_issues(REPO)
    assert len(host.open_issues(REPO)) == 2
    host.down = True
    with pytest.raises(CodeHostError):
        host.open_issues(REPO)
