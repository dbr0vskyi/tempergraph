"""Pre-binding a cause to an open issue a person filed (PBD-AC1 to PBD-AC9)."""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import bindings, filing, prebinding
from tempergraph.improve.codehost import LOOP_LABEL, CodeHostError, GhCodeHost, MemoryCodeHost
from tempergraph.store.layout import run_dir

from .test_cause_bindings_run import CANARY, DAY, rows_of, run_one, seed
from .test_cause_bindings_run import REPO as TEAM
from .test_loop_title_key_ids import bare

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


# ---- the matcher (PBD-AC2, PBD-AC3) ----

JB = {"workflow": "demo", "cause": "judge_blocked:c1"}
LINE = "tempergraph:bind=demo/judge_blocked"
BIND_OTHER = "tempergraph:bind=demo/check_fail"


def _issue(number: int, title: str = "t", body: str = "", comments: int = 0, kind: str = "person") -> dict[str, Any]:
    return {"number": number, "title": title, "body": body, "comments": comments, "author_kind": kind}


def _no_reads(number: int) -> list[dict[str, Any]]:
    raise AssertionError(f"the comments of #{number} were read")


def _numbers(found: prebinding.Found) -> list[int]:
    return [int(i["number"]) for i in found.issues]


@pytest.mark.parametrize("text", ["see c1", "`c1`", "c1.", "(c1)", "[c1]", "#c1", "x:c1", "c1, c2", "judge_blocked fails",
                                  "`judge_blocked`", "a.judge_blocked:b"])
def test_pbd_ac2_a_delimited_word_makes_a_candidate_in_the_body_or_the_title(text: str) -> None:
    for issue in (_issue(1, body=text), _issue(1, title=text)):
        found = prebinding.candidates([issue], JB, _no_reads)
        assert _numbers(found) == [1] and found.rule == "token", text


@pytest.mark.parametrize("text", ["c10", "xc1", "c1_x", "_c1", "c1-x", "-c1", "C1", "Judge_Blocked", "judge_blocked2",
                                  "my-judge_blocked", "nothing"])
def test_pbd_ac2_a_longer_word_or_another_case_makes_no_candidate(text: str) -> None:
    assert prebinding.candidates([_issue(1, body=text)], JB, _no_reads).issues == []


@pytest.mark.parametrize("kind", ["person", "bot", "other"])
def test_pbd_ac2_an_author_of_any_kind_counts(kind: str) -> None:
    found = prebinding.candidates([_issue(4, body="judge_blocked", kind=kind)], JB, _no_reads)
    assert _numbers(found) == [4]


def test_pbd_ac2_the_criterion_id_is_a_word_of_a_judge_blocked_cause() -> None:
    assert prebinding.words_of("judge_blocked:c1") == ["judge_blocked", "c1"]
    assert prebinding.words_of("check_fail:c1") == ["check_fail"]


def test_pbd_ac2_an_issue_with_the_loop_label_is_no_candidate() -> None:
    host = MemoryCodeHost()
    host.create(REPO, "a", "judge_blocked", [LOOP_LABEL])
    host.create(REPO, "b", "judge_blocked", ["bug"])
    found = prebinding.candidates(host.open_issues(REPO), JB, _no_reads)
    assert _numbers(found) == [2]


def test_pbd_ac2_a_pull_request_is_no_candidate() -> None:
    host = MemoryCodeHost()
    host.create(REPO, "a", "judge_blocked", ["bug"])
    host.issues[-1]["pull_request"] = True
    assert prebinding.candidates(host.open_issues(REPO), JB, _no_reads).issues == []


def test_pbd_ac2_an_issue_with_two_different_cause_codes_is_no_candidate() -> None:
    issues = [_issue(1, body="judge_blocked and check_fail"), _issue(2, title="judge_blocked")]
    assert _numbers(prebinding.candidates(issues, JB, _no_reads)) == [2]


def test_pbd_ac3_a_bind_line_in_a_body_makes_a_candidate_by_line_whatever_else_it_holds() -> None:
    issues = [_issue(1, body=f"judge_blocked check_fail\n{LINE}\n"), _issue(2, body="judge_blocked")]
    found = prebinding.candidates(issues, JB, _no_reads)
    assert found.rule == "line" and _numbers(found) == [1]


def test_pbd_ac3_a_bind_line_in_a_collaborators_comment_makes_a_candidate_by_line() -> None:
    issues = [_issue(1, body="judge_blocked", comments=1), _issue(2, body="judge_blocked", comments=1)]
    comments = {1: [{"text": "no", "author_kind": "person"}], 2: [{"text": f"hi\n{LINE}\n", "author_kind": "person"}]}
    found = prebinding.candidates(issues, JB, lambda n: comments[n])
    assert found.rule == "line" and _numbers(found) == [2]


@pytest.mark.parametrize("text, kind", [(LINE, "other"), (LINE, "bot"), (f"<!-- tg-agent: x -->\n{LINE}", "person"),
                                        (f"see {LINE} in prose", "person")])
def test_pbd_ac3_other_comments_and_prose_make_no_candidate_by_line(text: str, kind: str) -> None:
    found = prebinding.candidates([_issue(1, body="judge_blocked", comments=1)], JB,
                                  lambda n: [{"text": text, "author_kind": kind}])
    assert found.rule == "token" and _numbers(found) == [1]


def test_pbd_ac3_the_comments_of_an_issue_with_no_token_and_no_bind_text_are_not_read() -> None:
    issues = [_issue(1, body="nothing here", comments=3), _issue(2, body="judge_blocked", comments=0)]
    found = prebinding.candidates(issues, JB, _no_reads)
    assert _numbers(found) == [2]


def test_pbd_ac3_an_issue_whose_body_holds_the_bind_text_has_its_comments_read() -> None:
    read: list[int] = []

    def reader(n: int) -> list[dict[str, Any]]:
        read.append(n)
        return [{"text": LINE, "author_kind": "person"}]

    found = prebinding.candidates([_issue(5, body=f"{BIND_OTHER}", comments=1)], JB, reader)
    assert read == [5] and found.rule == "line" and _numbers(found) == [5]


def test_pbd_ac3_a_comment_read_failing_twice_is_reported_not_raised_and_once_is_retried() -> None:
    calls: list[int] = []

    def flaky(n: int) -> list[dict[str, Any]]:
        calls.append(n)
        if len(calls) < 2:
            raise CodeHostError("x")
        return []

    issue = _issue(1, body="judge_blocked", comments=1)
    assert _numbers(prebinding.candidates([issue], JB, flaky)) == [1] and len(calls) == 2

    def broken(n: int) -> list[dict[str, Any]]:
        raise CodeHostError("x")

    assert prebinding.candidates([issue], JB, broken).failed


# ---- the filing (PBD-AC4 to PBD-AC7) ----


def _person(host: MemoryCodeHost, title: str, body: str = "", kind: str | None = None) -> int:
    host.create(TEAM, title, body, ["bug"])
    if kind:
        host.issues[-1]["author_kind"] = kind
    return len(host.issues)


@dataclass
class Spy(MemoryCodeHost):
    calls: list[str] = field(default_factory=list)
    refuse_comments: bool = False

    def open_issues(self, repo: str) -> list[dict[str, Any]]:
        self.calls.append("open_issues")
        return super().open_issues(repo)

    def loop_issues(self, repo: str, state: str) -> list[dict[str, Any]]:
        self.calls.append(f"loop_{state}")
        return super().loop_issues(repo, state)

    def comment(self, repo: str, number: int, body: str) -> str:
        if self.refuse_comments:
            raise CodeHostError("refused")
        return super().comment(repo, number, body)


def _ops(results: Sequence[dict[str, Any]]) -> list[str]:
    return [str(r["op"]) for r in results]


def _refs(related: Sequence[dict[str, Any]]) -> list[str]:
    """PBD-AC7: `related` is a list of reference, source kind and fields."""
    assert all(set(r) == {"ref", "source", "fields"} for r in related)
    return [str(r["ref"]) for r in related]


def _lines(body: str) -> list[str]:
    return body.split("## Possibly related\n", 1)[1].split("\n## ", 1)[0].strip().splitlines()


def test_pbd_ac4_one_candidate_by_line_gets_the_comment_and_no_issue_opens(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    n = _person(host, f"bug: slow_step {CANARY}", "it is slow\ntempergraph:bind=demo/slow_step", kind="bot")
    results, root = run_one(tmp_path, monkeypatch, host, ticket={"request_text": CANARY})
    assert _ops(results) == ["prebound", "commented"] and len(host.issues) == 1
    (c,) = host.comments
    assert c["number"] == n and results[1]["number"] == n
    line, first = c["body"].split("\n", 2)[:2]
    assert line == "Written by tempergraph's improvement loop (unconfirmed)."  # LIT-B1
    assert first == prebinding.opening_sentence("demo", "slow_step", ["draft"])
    assert "`demo`" in first and "`slow_step`" in first and "`draft`" in first
    assert "**Seen again**" in c["body"] and CANARY not in c["body"] and "duplicate of #" not in c["body"].lower()


def test_pbd_ac4_a_candidate_by_line_wins_over_one_by_token(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    _person(host, "slow_step seen")
    b = _person(host, "other", "tempergraph:bind=demo/slow_step")
    results, _ = run_one(tmp_path, monkeypatch, host)
    assert _ops(results) == ["prebound", "commented"] and [c["number"] for c in host.comments] == [b]
    assert results[0]["rule"] == "line"


@pytest.mark.parametrize("bodies", [("tempergraph:bind=demo/slow_step", "tempergraph:bind=demo/slow_step"),
                                    ("slow_step", "slow_step")])
def test_pbd_ac4_two_candidates_by_the_rule_that_applies_open_an_issue(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bodies: tuple[str, str]) -> None:
    host = MemoryCodeHost()
    for i, b in enumerate(bodies):
        _person(host, f"p{i}", b)
    results, root = run_one(tmp_path, monkeypatch, host)
    assert _ops(results) == ["filed"] and len(host.issues) == 3 and not host.comments
    assert not rows_of(root, 1, "prebound")


def test_pbd_ac4_an_open_loop_issue_of_the_cause_takes_the_comment(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    _person(host, "slow_step")
    key = filing.cause_key({"side": "workflow", "workflow": "demo", "cause": "slow_step"})
    host.create(TEAM, "[loop] demo: slow_step", f"{filing._cause_line(key)}\nx", [LOOP_LABEL])
    results, root = run_one(tmp_path, monkeypatch, host)
    assert _ops(results) == ["commented"] and [c["number"] for c in host.comments] == [2]
    assert not rows_of(root, 1, "prebound")


def test_pbd_ac4_the_open_target_of_a_closed_duplicate_takes_the_comment(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    seed(host, [("person", "duplicate of #1")], closed_days_ago=31)  # #1 a person's issue, #2 the closed loop issue
    _person(host, "slow_step again")
    results, root = run_one(tmp_path, monkeypatch, host)
    assert _ops(results) == ["commented"] and [c["number"] for c in host.comments] == [1]
    assert not rows_of(root, 1, "prebound")


def test_pbd_ac4_a_muted_cause_and_a_failed_loop_read_comment_on_no_candidate(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = Spy()
    seed(host, [("person", "see")], closed_days_ago=10, reason="not_planned")
    _person(host, "slow_step")
    results, _ = run_one(tmp_path / "m", monkeypatch, host)
    assert _ops(results) == ["muted"] and not host.comments and "open_issues" not in host.calls
    host2 = Spy(fail_search=2)
    _person(host2, "slow_step")
    held = len(host2.issues)
    results, _ = run_one(tmp_path / "f", monkeypatch, host2)
    assert _ops(results) == ["list_unreadable"] and results[0]["list"] == "open"  # ISS-AC6: the create is kept
    assert not host2.comments and len(host2.issues) == held  # no comment on a candidate; the new issue names the loop's open issues as unread


def test_pbd_ac6_a_prebind_leaves_one_record_with_ids_and_no_text(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PBD-AC6: a cause sent by its line leaves one `prebound` record, ids only.
    host = MemoryCodeHost()
    n = _person(host, f"slow_step {CANARY}", f"{CANARY}\ntempergraph:bind=demo/slow_step")
    _, root = run_one(tmp_path, monkeypatch, host)
    (row,) = rows_of(root, 1, "prebound")
    assert row["cause_key"] == filing.cause_key(  # CID-B2: the exit's finding holds the id its check failed on
        {"side": "workflow", "workflow": "demo", "cause": "slow_step", "failed": ["c-fixture"]})
    assert row["number"] == n and row["rule"] == "line" and row["repo"] == TEAM
    assert set(row) <= {"ts", "kind", "op", "cause_key", "repo", "number", "rule"} and CANARY not in json.dumps(row)


def test_pbd_ac6_a_prebind_by_line_is_recorded_with_its_rule(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PBD-AC6: a cause sent by its line leaves one `prebound` record with the rule.
    host = MemoryCodeHost()
    _person(host, "x", "tempergraph:bind=demo/slow_step")
    _, root = run_one(tmp_path, monkeypatch, host)
    (row,) = rows_of(root, 1, "prebound")
    assert row["rule"] == "line"


def test_pbd_ac6_a_pre_bind_is_not_remembered_a_second_candidate_or_a_close_opens_an_issue(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PBD-AC6: nothing remembers the pre-bind; a second candidate or a close opens a new issue.
    bind = "tempergraph:bind=demo/slow_step"
    host = MemoryCodeHost()
    _person(host, "slow_step", bind)
    first, _ = run_one(tmp_path, monkeypatch, host, 1)
    assert _ops(first) == ["prebound", "commented"]
    _person(host, "slow_step too", bind)
    second, _ = run_one(tmp_path, monkeypatch, host, 2, day=DAY + timedelta(days=1))
    assert _ops(second) == ["filed"] and _refs(second[0]["related"]) == ["#1", "#2"] and len(host.comments) == 1
    assert all(r["fields"] == ["bind"] and r["source"] == "open_issue" for r in second[0]["related"])
    host2 = MemoryCodeHost()
    _person(host2, "slow_step", bind)
    run_one(tmp_path / "b", monkeypatch, host2, 1)
    host2.close(TEAM, 1, "completed", "2026-06-15T00:00:00Z")
    third, _ = run_one(tmp_path / "b", monkeypatch, host2, 2, day=DAY + timedelta(days=1))
    assert _ops(third) == ["filed"] and third[0]["related"] == [] and len(host2.comments) == 1


# ---- the bound and the outbox (PBD-AC5) ----


def test_pbd_ac5_two_causes_prebound_to_one_issue_leave_one_comment_that_counts_both(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # PBD-AC4, PBD-AC5
    host = MemoryCodeHost()
    n = _person(host, "slow_step and other_step", "tempergraph:bind=demo/slow_step\ntempergraph:bind=demo/other_step")
    first, root = run_one(tmp_path, monkeypatch, host, 1)
    second, _ = run_one(tmp_path, monkeypatch, host, 2, causes=("other_step",))
    assert _ops(first) == ["prebound", "commented"] and _ops(second) == ["prebound", "comment_edited"]
    assert len(host.comments) == 1 and host.comments[0]["number"] == n
    assert not rows_of(root, 2, "comment_capped")
    assert len(rows_of(root, 1, "prebound")) == 1 and len(rows_of(root, 2, "prebound")) == 1
    third, _ = run_one(tmp_path, monkeypatch, host, 3, day=DAY + timedelta(days=1))
    assert _ops(third) == ["prebound", "comment_edited"]
    text = host.comments[0]["body"]
    assert "Sightings: 3" in text.splitlines()
    (sentence,) = [ln for ln in text.splitlines() if "because this open issue names" in ln]  # each cause, at every edit
    assert "`slow_step`" in sentence and "`other_step`" in sentence


def test_pbd_ac5_a_refused_comment_waits_in_the_outbox_and_is_sent_with_the_next_filing(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = Spy(refuse_comments=True)
    n = _person(host, "slow_step", "tempergraph:bind=demo/slow_step")
    results, root = run_one(tmp_path, monkeypatch, host)
    assert _ops(results) == ["prebound", "queued"] and not host.comments
    (entry,) = [json.loads(ln) for ln in (root / "filing-outbox.jsonl").read_text().splitlines()]
    assert entry["op"] == "comment" and entry["number"] == n and entry["repo"] == TEAM
    host.refuse_comments = False
    results, _ = run_one(tmp_path, monkeypatch, host, 2, causes=("unrelated_step",))
    assert [c["number"] for c in host.comments] == [n] and "redelivered" in _ops(results)


# ---- the new issue and the failed search (PBD-AC7, PBD-AC1) ----


def test_pbd_ac7_two_candidates_give_a_new_issue_that_lists_their_numbers_and_no_title_word(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    _person(host, f"slow_step {CANARY}", "c-fixture")
    _person(host, f"also {CANARY}", "c-fixture slow_step")
    results, root = run_one(tmp_path, monkeypatch, host)
    assert _ops(results) == ["filed"] and _refs(results[0]["related"]) == ["#1", "#2"]
    text = host.issues[-1]["body"]
    assert text.index("## Summary") < text.index("## Possibly related") < text.index("## Environment")
    assert _lines(text) == ["- #1 (open_issue): criterion", "- #2 (open_issue): criterion"] and CANARY not in text
    (issue_filed,) = rows_of(root, 1, kind="issue_filed")
    assert issue_filed["related"] == results[0]["related"]


def test_pbd_ac7_every_candidate_is_listed_lowest_numbers_first_unless_a_limit_is_given(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # PBD-AC12
    host = MemoryCodeHost()
    for i in range(7):
        _person(host, f"p{i}", "c-fixture")
    results, _ = run_one(tmp_path, monkeypatch, host)
    assert _refs(results[0]["related"]) == [f"#{n}" for n in range(1, 8)]
    assert len(_lines(host.issues[-1]["body"])) == 7
    assert [ln.split(" ")[1] for ln in _lines(host.issues[-1]["body"])] == [f"#{n}" for n in range(1, 8)]
    host = MemoryCodeHost()
    for i in range(7):
        _person(host, f"p{i}", "c-fixture")
    results, _ = run_one(tmp_path / "limited", monkeypatch, host, ticket={"limits": {"loop_related_max": 5}})
    assert _refs(results[0]["related"]) == [f"#{n}" for n in range(1, 8)]  # all in `related`, five shown
    assert len(_lines(host.issues[-1]["body"])) == 5 and "#6" not in host.issues[-1]["body"]


def test_pbd_ac7_no_candidate_gives_no_section_and_an_empty_related(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    _person(host, "unrelated", "nothing")
    results, _ = run_one(tmp_path, monkeypatch, host)
    assert _ops(results) == ["filed"] and results[0]["related"] == []
    assert "Possibly related" not in host.issues[-1]["body"] and "note" not in results[0]


def test_pbd_ac7_a_list_read_failing_twice_files_with_the_note_and_no_comment(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost(fail_open_issues=2)
    _person(host, "slow_step")
    results, _ = run_one(tmp_path, monkeypatch, host)
    assert _ops(results) == ["filed"] and results[0]["note"] == "prebind_search_failed" and not host.comments


def test_pbd_ac7_a_list_read_failing_once_is_retried(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost(fail_open_issues=1)
    n = _person(host, "slow_step", "tempergraph:bind=demo/slow_step")
    results, _ = run_one(tmp_path, monkeypatch, host)
    assert _ops(results) == ["prebound", "commented"] and host.comments[0]["number"] == n


def test_pbd_ac7_one_candidate_by_a_shared_field_gets_no_comment_and_is_listed(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    _person(host, "slow_step seen", "it is slow, c-fixture")
    results, root = run_one(tmp_path, monkeypatch, host)
    assert _ops(results) == ["filed"] and _refs(results[0]["related"]) == ["#1"]
    assert not host.comments and not rows_of(root, 1, "prebound")
    text = host.issues[-1]["body"]
    assert _lines(text) == ["- #1 (open_issue): criterion"]
    (issue_filed,) = rows_of(root, 1, kind="issue_filed")
    assert issue_filed["related"] == results[0]["related"]


def test_pbd_ac7_an_issue_that_holds_only_the_cause_code_is_no_candidate_and_gets_no_comment(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    _person(host, "slow_step seen", "slow_step is slow")
    results, _ = run_one(tmp_path, monkeypatch, host)
    assert _ops(results) == ["filed"] and results[0]["related"] == [] and not host.comments
    assert "Possibly related" not in host.issues[-1]["body"]


def test_pbd_ac7_a_new_issue_after_a_closed_target_lists_the_candidates(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    seed(host, [("person", "duplicate of #1")], closed_days_ago=31, reason="completed")
    host.close(TEAM, 1, "completed", "2026-06-01T00:00:00Z")  # the target; the new issue links it as the regression
    other = _person(host, "an older report", "c-fixture")
    host.close(TEAM, other, "completed", "2026-05-01T00:00:00Z")
    results, _ = run_one(tmp_path, monkeypatch, host)
    (filed,) = [r for r in results if r["op"] == "filed"]
    assert [(r["ref"], r["source"]) for r in filed["related"]] == [(f"#{other}", "closed_issue")]


def test_pbd_ac7_a_comment_read_failing_twice_files_with_the_note(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost(fail_comments=2)
    n = _person(host, "slow_step")
    host.add_comment(TEAM, n, "hello", "person", "2026-01-01T00:00:00Z")
    results, _ = run_one(tmp_path, monkeypatch, host)
    assert _ops(results) == ["filed"] and results[0]["note"] == "prebind_search_failed" and not host.comments


def test_pbd_ac7_both_notes_are_joined_by_a_space(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(bindings, "learn", lambda *a, **k: bindings.Binding("none", given_up=True))
    host = MemoryCodeHost(fail_open_issues=2)
    seed(host, [("person", "duplicate of #1")], closed_days_ago=31)
    _person(host, "slow_step")
    results, _ = run_one(tmp_path, monkeypatch, host)
    assert _ops(results) == ["filed"] and results[0]["note"] == "binding_given_up prebind_search_failed"


def test_pbd_ac1_a_filing_of_two_causes_reads_the_open_issues_once_for_a_repository(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = Spy()
    _person(host, "unrelated")
    results, _ = run_one(tmp_path, monkeypatch, host, causes=("slow_step", "other_step"))
    assert _ops(results) == ["filed", "filed"] and host.calls.count("open_issues") == 1


# ---- the dry run (PBD-AC8) ----

DRY = {"dry_run": True}


@dataclass
class Recorder(MemoryCodeHost):
    calls: list[str] = field(default_factory=list)

    def open_issues(self, repo: str) -> list[dict[str, Any]]:
        self.calls.append("open_issues")
        return super().open_issues(repo)

    def loop_issues(self, repo: str, state: str) -> list[dict[str, Any]]:
        self.calls.append(f"loop_{state}")
        return super().loop_issues(repo, state)

    def issue_comments(self, repo: str, number: int) -> list[dict[str, Any]]:
        self.calls.append(f"comments_{number}")
        return super().issue_comments(repo, number)

    def create(self, repo: str, title: str, body: str, labels: list[str]) -> str:
        self.calls.append("create")
        return super().create(repo, title, body, labels)

    def comment(self, repo: str, number: int, body: str) -> str:
        self.calls.append("comment")
        return super().comment(repo, number, body)

    def reopen(self, repo: str, number: int) -> None:
        self.calls.append("reopen")
        super().reopen(repo, number)


def test_pbd_ac8_a_dry_run_reads_the_lists_and_comments_and_writes_nothing(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = Recorder()
    n = _person(host, "slow_step", "x")
    host.add_comment(TEAM, n, "tempergraph:bind=demo/slow_step", "person", "2026-01-01T00:00:00Z")
    host.calls.clear()
    results, root = run_one(tmp_path, monkeypatch, host, ticket=DRY)
    assert _ops(results) == ["would_bind"]
    # LFS-B9: the closed list is read first, as a filing does, to tell a cause it would mute (no comment, no draft)
    assert host.calls == ["loop_open", "loop_closed", "open_issues", f"comments_{n}"]
    assert len(host.issues) == 1 and not host.comments  # ICAP-AC11: no create to count
    (row,) = results
    assert row["number"] == n and row["rule"] == "line" and row["repo"] == TEAM
    assert row["cause_key"] == filing.cause_key(  # CID-B2: the exit's finding holds the id its check failed on
        {"side": "workflow", "workflow": "demo", "cause": "slow_step", "failed": ["c-fixture"]})
    assert set(row) == {"op", "cause_key", "repo", "number", "rule", "draft"}
    assert not rows_of(root, 1, "prebound")


def test_pbd_ac8_one_candidate_by_a_shared_field_is_a_would_file_that_lists_it(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = Recorder()
    _person(host, "slow_step seen", "it is slow, c-fixture")
    host.calls.clear()
    results, root = run_one(tmp_path, monkeypatch, host, ticket=DRY)
    assert _ops(results) == ["would_file"] and "comment" not in host.calls and "create" not in host.calls
    (row,) = results
    draft = json.loads((run_dir(root, "demo", "F-1") / row["draft"]).read_text(encoding="utf-8"))
    assert draft["op"] == "create"
    assert _lines(draft["body"]) == ["- #1 (open_issue): criterion"]
    assert len(host.issues) == 1 and not host.comments


def test_pbd_ac8_every_other_group_gives_would_file_records(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = Recorder()
    _person(host, "slow_step", "tempergraph:bind=demo/slow_step")
    _person(host, "other_step")
    _person(host, "other_step again")
    host.calls.clear()
    results, _ = run_one(tmp_path, monkeypatch, host, causes=("slow_step", "other_step", "third_step"), ticket=DRY)
    assert _ops(results) == ["would_bind", "would_file", "would_file"]
    assert bare(results[1]["title"]) == "[loop] demo: other_step" and bare(results[2]["title"]) == "[loop] demo: third_step"
    assert all(r["fingerprint"] and r["reason"] and "note" not in r for r in results[1:])
    assert not {"create", "comment", "reopen"} & set(host.calls)  # ICAP-AC11: `loop_closed` may be read to count


def test_pbd_ac8_a_cause_an_open_loop_issue_matches_gives_would_comment(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = Recorder()
    _person(host, "slow_step")
    key = filing.cause_key({"side": "workflow", "workflow": "demo", "cause": "slow_step"})
    host.create(TEAM, "[loop] demo: slow_step", f"{filing._cause_line(key)}\nx", [LOOP_LABEL])
    host.calls.clear()
    results, _ = run_one(tmp_path, monkeypatch, host, ticket=DRY)
    assert _ops(results) == ["would_comment"] and "open_issues" not in host.calls and "comment" not in host.calls


def test_pbd_ac8_a_read_failing_twice_gives_would_file_with_the_note(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = Recorder(fail_open_issues=2)
    _person(host, "slow_step")
    results, _ = run_one(tmp_path / "a", monkeypatch, host, ticket=DRY)
    assert _ops(results) == ["would_file"] and results[0]["note"] == "prebind_search_failed"
    host2 = Recorder(fail_comments=2)
    n = _person(host2, "slow_step")
    host2.add_comment(TEAM, n, "hello", "person", "2026-01-01T00:00:00Z")
    results, _ = run_one(tmp_path / "b", monkeypatch, host2, ticket=DRY)
    assert _ops(results) == ["would_file"] and results[0]["note"] == "prebind_search_failed"


def test_pbd_ac8_findings_are_grouped_by_cause_and_recorded_results_keep_their_order(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = Recorder()
    _person(host, "unrelated")
    host.calls.clear()
    results, _ = run_one(tmp_path, monkeypatch, host, causes=("slow_step", "other_step"), ticket=DRY)
    assert _ops(results) == ["would_file", "would_file"] and host.calls.count("open_issues") == 1
    assert host.calls.count("loop_open") == 1


def test_pbd_ac8_a_host_with_no_open_issues_read_gives_would_file(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    class Old:
        def loop_issues(self, repo: str, state: str) -> list[dict[str, Any]]:
            return []

    results, _ = run_one(tmp_path, monkeypatch, Old(), ticket=DRY)
    assert _ops(results) == ["would_file"] and "note" not in results[0]


# ---- the replay (PBD-AC9) ----


def test_pbd_ac9_the_replay_over_four_issues_and_four_groups(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    one = _person(host, "criterion c1", "the criterion c1 is unmet\ntempergraph:bind=demo/judge_blocked")
    two = _person(host, "no_change seen", "tempergraph:bind=demo/no_change")
    _person(host, "something else", "nothing to match")
    _person(host, "listing", "check_fail timeout refused")
    causes = ("judge_blocked:c1", "no_change", "tool_repeat", "check_fail")
    results, root = run_one(tmp_path, monkeypatch, host, causes=causes)
    assert _ops(results) == ["prebound", "commented", "prebound", "commented", "filed", "filed"]
    assert [r["number"] for r in results if r["op"] == "prebound"] == [one, two]
    # PBD-AC9: an empty `related`; the issue that holds only the cause code is no candidate
    assert [r["related"] for r in results if r["op"] == "filed"] == [[], []]
    assert len(host.issues) == 6


@pytest.mark.parametrize("code", ["review_repeat", "artifact_observation"])
def test_pbd_ac10_a_cause_that_names_a_review_category_is_matched_by_its_category(code: str) -> None:
    # PBD-AC10 (PBD-B2, PBD-B3)

    f = {"workflow": "demo", "cause": f"{code}:tool_thrash", "unit": "a"}
    by_token = prebinding.candidates([_issue(1, body="the steps keep tool_thrash"), _issue(2, body=f"see {code}")],
                                     f, lambda n: [])
    assert by_token.rule == "token" and [i["number"] for i in by_token.issues] == [1]
    lines = [_issue(3, body=f"x\ntempergraph:bind=demo/{code}:tool_thrash\n"),
             _issue(4, body=f"x\ntempergraph:bind=demo/{code}:prompt_misread\n"),
             _issue(5, body=f"x\ntempergraph:bind=demo/{code}\n")]
    by_line = prebinding.candidates(lines, f, lambda n: [])
    assert by_line.rule == "line" and [i["number"] for i in by_line.issues] == [3]
