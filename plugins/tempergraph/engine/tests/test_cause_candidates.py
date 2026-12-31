"""Candidates of a new issue are found by shared fields and named with them (PBD-AC11 to PBD-AC13)."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import prebinding
from tempergraph.improve.codehost import LOOP_LABEL, CodeHostError, GhCodeHost, MemoryCodeHost

from .test_cause_bindings_run import CANARY, rows_of, run_one
from .test_cause_bindings_run import REPO as TEAM

REPO = "acme/widgets"
FIX = "0123456789abcdef0123456789abcdef01234567"


def _gh_with(text: str, seen: list[list[str]]) -> GhCodeHost:
    host = GhCodeHost()

    def run(args: list[str], payload: dict[str, Any] | None = None) -> str:
        seen.append(args)
        return text

    host._run = run  # type: ignore[method-assign]
    return host


def _issue(host: MemoryCodeHost, title: str, body: str = "", labels: Sequence[str] = ("bug",)) -> int:
    host.create(TEAM, title, body, list(labels))
    return len(host.issues)


def _related(results: Sequence[dict[str, Any]]) -> list[tuple[str, str, list[str]]]:
    (filed,) = [r for r in results if r["op"] == "filed"]
    return [(r["ref"], r["source"], r["fields"]) for r in filed["related"]]


def _section(body: str) -> list[str]:
    return body.split("## Possibly related\n", 1)[1].split("\n## ", 1)[0].strip().splitlines()


# ---- the matcher: fields, order (PBD-AC11, PBD-AC12) ----

FINDING = {"workflow": "demo", "cause": "judge_blocked:c1", "failed": ["c1"], "unit": "draft", "check_id": "chk-7",
           "standard": "docs/std.md#ab12cd34"}


def _src(ref: str, kind: str, text: str, **kw: Any) -> prebinding.Source:
    return prebinding.Source(ref=ref, kind=kind, text=text, **kw)


def test_pbd_ac11_a_field_is_shared_as_a_whole_token_and_a_symptom_word_alone_is_no_candidate() -> None:
    got = prebinding.related(FINDING, [
        _src("#1", "open_issue", "judge_blocked slow, c10 and xc1"),               # the cause code and longer words
        _src("#2", "open_issue", "the c1 criterion fails"),                          # a criterion
        _src("#3", "closed_issue", "see chk-7 and demo/draft"),                      # a check id and a unit
        _src("#4", "pull_request", "uses docs/std.md"),                              # the file of a standard
        _src("#5", "open_issue", f"fixed in {FIX[:7]}"),                             # a commit's first 7 characters
        _src("#6", "open_issue", f"fixed in {FIX[:6]}"),                             # 6 are too few
    ], commits=[FIX])
    assert {r["ref"]: r["fields"] for r in got} == {
        "#2": ["criterion"], "#3": ["check", "unit"], "#4": ["standard"], "#5": ["commit"]}


def test_pbd_ac11_an_event_is_shared_only_through_the_records_that_tie_a_source_to_it() -> None:
    got = prebinding.related(FINDING, [
        _src("#1", "open_loop_issue", "no field in its text", events=(3, 4)),
        _src("#2", "open_issue", "event 3 is written here, no field"),
        _src("#3", "open_loop_issue", "no field in its text", events=(9,)),
    ], events=[4, 5])
    assert [(r["ref"], r["fields"]) for r in got] == [("#1", ["event"])]


def test_pbd_ac12_candidates_are_ordered_by_strongest_field_then_count_then_open_then_number() -> None:
    got = prebinding.related(FINDING, [
        _src("#9", "open_issue", "demo/draft"),                                    # unit only
        _src("#8", "open_issue", f"{FIX[:8]}"),                                    # commit
        _src("#7", "closed_issue", "c1"),                                          # criterion, closed
        _src("#6", "open_issue", "c1 and demo/draft"),                             # criterion + unit
        _src("#5", "open_issue", "c1"),                                            # criterion, open
        _src("#4", "closed_issue", "c1"),                                          # criterion, closed, lower number
        _src("p1", "proposal", "c1"),                                              # a proposal after the ties
        _src("#3", "open_issue", "c1"),
    ], commits=[FIX])
    assert [r["ref"] for r in got] == ["#6", "#3", "#5", "p1", "#4", "#7", "#8", "#9"]
    assert [r["source"] for r in got][3] == "proposal"


def test_pbd_ac12_a_dead_proposal_counts_as_closed_and_a_live_one_as_open() -> None:
    got = prebinding.related(FINDING, [_src("a", "closed_proposal", "c1"), _src("b", "proposal", "c1"),
                                       _src("#2", "closed_issue", "c1")])
    assert [r["ref"] for r in got] == ["b", "#2", "a"]


# ---- through a filing (PBD-AC11, PBD-AC12) ----


def test_pbd_ac11_sources_open_and_closed_loop_and_others_and_pull_requests_are_listed_with_their_fields(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # AC 7, PBD-AC11
    host = MemoryCodeHost()
    word = _issue(host, "slow_step again", "slow_step is slow")                       # #1 the cause code only
    person = _issue(host, "person", f"c-fixture fails {CANARY}")                      # #2 open, a person's
    closed = _issue(host, "closed person", "c-fixture")                               # #3 closed
    host.close(TEAM, closed, "not_planned", "2026-05-01T00:00:00Z")
    other = _issue(host, "[loop] demo: other_step", "c-fixture", [LOOP_LABEL])       # #4 an open loop issue
    host.pulls.append({"repo": TEAM, "number": 7, "title": "fix", "body": "c-fixture", "state": "open"})
    host.pulls.append({"repo": TEAM, "number": 8, "title": "old", "body": "c-fixture", "state": "closed"})
    results, root = run_one(tmp_path, monkeypatch, host)
    got = _related(results)
    assert [(r, s) for r, s, _ in got] == [(f"#{person}", "open_issue"), (f"#{other}", "open_loop_issue"),
                                           ("#7", "pull_request"), (f"#{closed}", "closed_issue")]
    assert all(f == ["criterion"] for _, _, f in got) and f"#{word}" not in [r for r, _, _ in got]
    body = host.issues[-1]["body"]
    assert len(_section(body)) == 4 and CANARY not in body
    (issue_filed,) = rows_of(root, 1, kind="issue_filed")
    assert [r["ref"] for r in issue_filed["related"]] == [r for r, _, _ in got]
    assert {"open_issue", "closed_issue", "open_loop_issue", "closed_loop_issue", "pull_request"} <= set(
        issue_filed["searched"])
    assert issue_filed["unread"] == []


def test_pbd_ac12_every_candidate_is_shown_unless_a_limit_is_given(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    for i in range(7):
        _issue(host, f"p{i}", "c-fixture")
    results, _ = run_one(tmp_path, monkeypatch, host)
    order = [r for r, _, _ in _related(results)]
    assert order == [f"#{n}" for n in range(1, 8)]
    assert [ln.split(" ")[1] for ln in _section(host.issues[-1]["body"])] == order  # seven lines, in the order of `related`


def test_pbd_ac12_a_given_limit_shows_that_many_and_related_keeps_all(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    for i in range(7):
        _issue(host, f"p{i}", "c-fixture")
    results, _ = run_one(tmp_path, monkeypatch, host, ticket={"limits": {"loop_related_max": 5}})
    assert [r for r, _, _ in _related(results)] == [f"#{n}" for n in range(1, 8)]
    assert len(_section(host.issues[-1]["body"])) == 5 and "#6" not in host.issues[-1]["body"]


def test_pbd_ac12_the_dry_run_shows_the_same_lines(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    for i in range(7):
        _issue(host, f"p{i}", "c-fixture")
    from tempergraph.store.layout import run_dir

    def drafted(ticket: dict[str, Any]) -> tuple[dict[str, Any], str]:
        results, root = run_one(tmp_path, monkeypatch, host, ticket={"dry_run": True, **ticket})
        (would,) = [r for r in results if r["op"] == "would_file"]
        path = run_dir(root, "demo", "F-1") / would["draft"]
        return would, json.loads(path.read_text(encoding="utf-8"))["body"]

    would, text = drafted({})
    assert len(would["related"]) == 7 and len(_section(text)) == 7
    would, text = drafted({"limits": {"loop_related_max": 5}})
    assert len(would["related"]) == 7 and len(_section(text)) == 5 and "#6" not in text


def test_pbd_ac12_a_proposal_is_listed_after_the_issue_that_ties_with_it(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    n = _issue(host, "person", "c-fixture")
    folder = tmp_path / ".tempergraph" / "improve" / "proposals"
    folder.mkdir(parents=True)
    (folder / "abc123.json").write_text(json.dumps({
        "proposal_id": "abc123", "workflow": "demo", "state": "drafted", "rule": "c-fixture is missed",
        "cluster": {"unit": "other", "cause": "slow_step", "findings": []}}), encoding="utf-8")
    results, _ = run_one(tmp_path, monkeypatch, host)
    assert [(r, s) for r, s, _ in _related(results)] == [(f"#{n}", "open_issue"), ("abc123", "proposal")]
    assert "abc123" in host.issues[-1]["body"] and "c-fixture is missed" not in host.issues[-1]["body"]


def test_pbd_ac12_a_source_that_cannot_be_read_is_named_and_the_filing_goes_on(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost(fail_pulls=2)
    n = _issue(host, "person", "c-fixture")
    host.pulls.append({"repo": TEAM, "number": 7, "title": "fix", "body": "c-fixture", "state": "open"})
    results, root = run_one(tmp_path, monkeypatch, host)
    assert [(r, s) for r, s, _ in _related(results)] == [(f"#{n}", "open_issue")]
    text = "\n".join(_section(host.issues[-1]["body"]))
    assert "pull_request" in text and "not read" in text
    (issue_filed,) = rows_of(root, 1, kind="issue_filed")
    assert issue_filed["unread"] == ["pull_request"] and "pull_request" not in issue_filed["searched"]
    (filed,) = [r for r in results if r["op"] == "filed"]
    assert filed["unread"] == ["pull_request"] and "pull_request" not in filed["searched"]


def test_pbd_ac12_a_read_that_fails_once_is_retried(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost(fail_pulls=1)
    host.pulls.append({"repo": TEAM, "number": 7, "title": "fix", "body": "c-fixture", "state": "open"})
    results, _ = run_one(tmp_path, monkeypatch, host)
    assert _related(results) == [("#7", "pull_request", ["criterion"])]


def test_pbd_ac11_a_cause_with_no_candidate_and_every_source_read_lists_nothing(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    _issue(host, "slow_step", "slow_step only")
    results, _ = run_one(tmp_path, monkeypatch, host)
    (filed,) = [r for r in results if r["op"] == "filed"]
    assert filed["related"] == [] and filed["unread"] == [] and "Possibly related" not in host.issues[-1]["body"]


# ---- the reads of the code host (PBD-AC13) ----


def _page(rows: list[dict[str, Any]]) -> str:
    return "\n".join(json.dumps(r) for r in rows) + "\n"


def test_pbd_ac13_closed_issues_are_read_by_one_paged_rest_list_without_the_loop_label() -> None:
    seen: list[list[str]] = []
    rows = [{"number": 1, "title": "a", "body": "b", "comments": 0, "labels": [], "user": {"login": "x", "type": "User"},
             "author_association": "OWNER"},
            {"number": 2, "title": "l", "body": "", "labels": [{"name": LOOP_LABEL}]},
            {"number": 3, "title": "p", "body": "", "labels": [], "pull_request": {"url": "x"}}]
    got = _gh_with(_page(rows), seen).closed_issues(REPO)
    assert [i["number"] for i in got] == [1] and got[0]["title"] == "a" and got[0]["body"] == "b"
    (argv,) = seen
    assert argv[:3] == ["api", "--method", "GET"] and f"repos/{REPO}/issues" in argv
    assert "state=closed" in argv and "--paginate" in argv
    assert all("search" not in a and "graphql" not in a for a in argv)


def test_pbd_ac13_open_pull_requests_are_read_by_one_paged_rest_list() -> None:
    seen: list[list[str]] = []
    rows = [{"number": 7, "title": "fix", "body": "c1", "draft": True}, {"number": 8, "title": "x", "body": None}]
    got = _gh_with(_page(rows), seen).open_pulls(REPO)
    assert [(p["number"], p["title"], p["body"]) for p in got] == [(7, "fix", "c1"), (8, "x", "")]
    (argv,) = seen
    assert f"repos/{REPO}/pulls" in argv and "state=open" in argv and "--paginate" in argv
    assert all("search" not in a and "graphql" not in a for a in argv)


@pytest.mark.parametrize("read", ["closed_issues", "open_pulls"])
def test_pbd_ac13_a_bad_repository_is_refused_before_any_request(read: str) -> None:
    seen: list[list[str]] = []
    with pytest.raises(CodeHostError):
        getattr(_gh_with("", seen), read)("not a repo")
    assert seen == []


def test_pbd_ac13_the_memory_host_answers_the_same_reads_and_fails_on_demand() -> None:
    host = MemoryCodeHost(fail_pulls=1, fail_closed_issues=1)
    n = _issue(host, "done", "c1")
    host.close(TEAM, n, "completed", "2026-05-01T00:00:00Z")
    _issue(host, "loop", "c1", [LOOP_LABEL])
    host.pulls.append({"repo": TEAM, "number": 7, "title": "fix", "body": "c1", "state": "open"})
    host.pulls.append({"repo": TEAM, "number": 8, "title": "gone", "body": "c1", "state": "closed"})
    with pytest.raises(CodeHostError):
        host.closed_issues(TEAM)
    with pytest.raises(CodeHostError):
        host.open_pulls(TEAM)
    assert [i["number"] for i in host.closed_issues(TEAM)] == [n]
    assert [p["number"] for p in host.open_pulls(TEAM)] == [7]
