"""What the loop writes in an issue or a comment holds no `@` and no free-text cause detail (LIT-B2, LIT-B3)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import filing
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox, decide

from .test_filing import declared_names, finding
from .test_loop_issues import NOW, REPO, section

RECORDS: list[dict[str, Any]] = [
    {"kind": "run_started", "ts": "2026-11-25T04:00:00+00:00", "engine_version": "0.3.0", "workflow_version": "v@1"},
    {"kind": "session_opened", "ts": "2026-11-25T04:00:03+00:00", "unit": "draft", "model": "claude@opus"},
    {"kind": "session_opened", "ts": "2026-11-25T04:00:04+00:00", "unit": "draft", "model": "claude-opus-4-5"},
    {"kind": "agent_run", "ts": "2026-11-25T04:01:00+00:00", "unit": "draft", "executor": "cl@ude", "ok": True},
]


def cand(fp: str = "ab12cd34ef56ab78", records: Any = RECORDS, declare: Any = (), **kw: Any) -> Candidate:
    f = finding(fingerprint=fp, thread="demo/T-9", **kw)
    names = declared_names(f)
    names["criteria"] = [*names.get("criteria", []), *declare]  # LRF-AC5: the criteria the run declares
    return Candidate(finding=f, confidence=0.9, attributed=True, records=records, declared=names)


def cand_declaring(declared: Any, fp: str = "ab12cd34ef56ab78", **kw: Any) -> Candidate:
    """A candidate whose ticket declares exactly `declared`: the cause detail is declared only when it names it."""
    return Candidate(finding=finding(fingerprint=fp, thread="demo/T-9", **kw), confidence=0.9, attributed=True,
                     records=RECORDS, declared=declared)


def test_lrf_ac5_a_declared_criterion_shows_and_an_undeclared_word_is_redacted(tmp_path: Path) -> None:  # LRF-AC5
    own = {"workflow": "demo", "units": ["draft"], "criteria": ["cites-sources"]}
    host = MemoryCodeHost()
    file_one(host, tmp_path, cand_declaring(own, cause="judge_blocked:cites-sources"))
    file_one(host, tmp_path, cand_declaring(own, fp="cd" * 8, cause="judge_blocked:k4w7"))
    declared_issue, undeclared_issue = host.issues
    assert declared_issue["title"] == "[loop] demo: judge_blocked:cites-sources"
    assert "`judge_blocked:cites-sources`" in section(declared_issue["body"], "## Summary")
    assert undeclared_issue["title"] == "[loop] demo: judge_blocked:redacted"
    assert "k4w7" not in undeclared_issue["title"] + undeclared_issue["body"]
    assert "`judge_blocked:redacted`" in section(undeclared_issue["body"], "## Summary")


def test_lrf_ac5_a_code_the_list_lacks_shows_its_code_and_redacted(tmp_path: Path) -> None:  # LRF-AC5
    host = MemoryCodeHost()
    file_one(host, tmp_path, cand_declaring({"workflow": "demo", "units": ["draft"], "criteria": ["zz9"]},
                                            cause="never_seen_code:zz9", side="engine"))
    (issue,) = host.issues
    assert issue["title"] == "[loop] demo: never_seen_code:redacted" and "zz9" not in issue["body"]


def file_one(host: MemoryCodeHost, tmp_path: Path, c: Candidate) -> list[dict[str, Any]]:
    return filing.file([decide(c, [], REPO)], host, Outbox.at(tmp_path), now=NOW)


def texts(host: MemoryCodeHost) -> list[str]:
    return [*(i["title"] + "\n" + i["body"] for i in host.issues), *(c["body"] for c in host.comments)]


def test_lit_ac2_no_title_body_or_comment_holds_an_at_sign(tmp_path: Path) -> None:  # LIT-AC2, AC 1
    host = MemoryCodeHost()
    c = cand(unit="dr@ft", workflow_version="v@2", executor_version="2@1", failed=["c@x"],
             cause="unknown_tool_name:Foo@bar", side="executor:claude")
    file_one(host, tmp_path, c)
    file_one(host, tmp_path, cand(fp="cd" * 8, unit="dr@ft", cause="unknown_tool_name:Foo@bar",
                                  side="executor:claude", failed=["c@x"]))  # a comment on the open issue
    assert len(host.issues) == 1 and host.comments
    assert texts(host) and not any("@" in t for t in texts(host))


def test_lit_ac2_a_model_id_and_unit_name_without_an_at_sign_are_shown(tmp_path: Path) -> None:  # LIT-AC2, AC 1
    host = MemoryCodeHost()
    file_one(host, tmp_path, cand(unit="draft"))
    body = host.issues[0]["body"]
    assert "claude-opus-4-5" in section(body, "## Environment") and "`draft`" in section(body, "## Summary")
    assert "claude@opus" not in body and "@" not in body


@pytest.mark.parametrize("cause", ["check_fail:a@b", "check_fail:two words", "check_fail:/a/path"])
def test_lit_ac3_a_cause_detail_that_is_no_id_shows_as_redacted(tmp_path: Path, cause: str) -> None:  # LIT-AC3, AC 1
    host = MemoryCodeHost()
    c = cand(cause=cause)
    d = decide(c, [], REPO)
    file_one(host, tmp_path, c)
    issue = host.issues[0]
    assert issue["title"] == "[loop] demo: check_fail:redacted"
    assert "`check_fail:redacted`" in section(issue["body"], "## Summary")
    assert "@" not in issue["body"] and "two words" not in issue["body"] and "/a/path" not in issue["body"]
    # the fingerprint and the cause key are those of the cause as it is
    assert "ab12cd34ef56ab78" in issue["body"]
    assert f"<!-- tempergraph:cause={filing.cause_key(c.finding)} -->" in issue["body"].splitlines()
    assert filing.cause_key(c.finding) != filing.cause_key(finding(cause="check_fail:redacted"))
    assert d.candidate.finding["cause"] == cause


def test_lit_ac3_two_causes_that_differ_in_free_text_open_two_issues_with_one_title(tmp_path: Path) -> None:
    # LIT-AC3, AC 1
    host = MemoryCodeHost()
    file_one(host, tmp_path, cand(fp="a1" * 8, cause="check_fail:one two"))
    file_one(host, tmp_path, cand(fp="b2" * 8, cause="check_fail:three four"))
    assert len(host.issues) == 2 and not host.comments
    assert host.issues[0]["title"] == host.issues[1]["title"]
    assert host.issues[0]["body"] != host.issues[1]["body"]
    assert f"<!-- {filing.marker('a1' * 8)} -->" in host.issues[0]["body"].splitlines()
    assert f"<!-- {filing.marker('b2' * 8)} -->" in host.issues[1]["body"].splitlines()


def test_lit_ac3_a_comment_shows_the_redacted_cause(tmp_path: Path) -> None:  # LIT-AC3, AC 1
    host = MemoryCodeHost()
    file_one(host, tmp_path, cand(fp="a1" * 8, cause="check_fail:one two"))
    file_one(host, tmp_path, cand(fp="a1" * 8, cause="check_fail:one two"))
    assert host.comments
    assert "`check_fail:redacted`" in host.comments[0]["body"] and "one two" not in host.comments[0]["body"]


def test_lit_ac3_a_detail_that_is_an_id_and_a_cause_with_no_detail_show_as_they_are(tmp_path: Path) -> None:
    # LIT-AC3, AC 1
    host = MemoryCodeHost()
    file_one(host, tmp_path, cand(fp="a1" * 8, cause="check_fail:draft"))
    file_one(host, tmp_path, cand(fp="b2" * 8, cause="retry_burst"))
    assert host.issues[0]["title"] == "[loop] demo: check_fail:draft"
    assert host.issues[1]["title"] == "[loop] demo: retry_burst"


def test_lit_ac3_a_workflow_name_with_an_at_sign_is_left_out_of_the_title(tmp_path: Path) -> None:  # LIT-AC3, AC 1
    host = MemoryCodeHost()
    file_one(host, tmp_path, cand(workflow="de@mo", cause="retry_burst"))
    assert host.issues[0]["title"] == "[loop] retry_burst"
    assert "@" not in host.issues[0]["body"]


LINE = "Written by tempergraph's improvement loop (unconfirmed)."
LINE_CONFIRMED = "Written by tempergraph's improvement loop (confirmed)."
EARLIER_LINES = ("Filed by tempergraph's improvement loop, sent with no confirmation.",
                 "Filed by tempergraph's improvement loop, sent after a confirmation.")


def _hidden_on_their_own_lines(text: str) -> None:
    lines = text.splitlines()
    assert any(ln.startswith("<!-- tempergraph:fp=") and ln.endswith(" -->") for ln in lines)


def test_lit_ac1_a_new_issue_and_a_comment_on_an_open_issue_begin_with_the_line(tmp_path: Path) -> None:
    # LIT-AC1, AC 2
    host = MemoryCodeHost()
    file_one(host, tmp_path, cand())
    file_one(host, tmp_path, cand(fp="cd" * 8))
    assert len(host.issues) == 1 and len(host.comments) == 1
    for text in (host.issues[0]["body"], host.comments[0]["body"]):
        assert text.splitlines()[0] == LINE == filing.first_line()
        _hidden_on_their_own_lines(text)
    assert host.issues[0]["body"].splitlines()[2].startswith("<!-- tempergraph:cause=")


def test_lit_ac1_a_pre_bind_comment_begins_with_the_line_then_its_sentence(tmp_path: Path) -> None:
    # LIT-AC1, AC 2
    from tempergraph.improve import prebinding

    host = MemoryCodeHost()
    host.create(REPO, "a person's issue", "it is slow\ntempergraph:bind=demo/slow_step", ["bug"])
    file_one(host, tmp_path, cand(cause="slow_step", side="workflow"))
    lines = host.comments[0]["body"].splitlines()
    assert lines[0] == LINE
    assert lines[1] == prebinding.opening_sentence("demo", "slow_step", ["draft"])
    assert lines[2].startswith("<!-- tempergraph:fp=")


def test_lit_ac1_a_bound_comment_begins_with_the_line_then_its_sentence(tmp_path: Path) -> None:
    # LIT-AC1, AC 2
    from .test_cause_bindings_run import DAY, seed

    host = MemoryCodeHost()
    seed(host, [("person", "duplicate of #1")], closed_days_ago=31, cause="slow_step")
    c = cand(cause="slow_step", side="workflow")
    filing.file([decide(c, [], REPO)], host, Outbox.at(tmp_path), now=DAY)
    lines = host.comments[0]["body"].splitlines()
    assert lines[0] == LINE and lines[1].startswith("This comment comes from tempergraph's improvement loop")
    assert lines[2].startswith("<!-- tempergraph:fp=")


def test_lit_ac1_a_confirmation_changes_the_line_to_the_confirmed_one() -> None:  # LIT-AC1, AC 1
    assert filing.first_line(None) == LINE
    assert filing.first_line("person") == LINE_CONFIRMED


@pytest.mark.parametrize("line", [LINE, LINE_CONFIRMED, *EARLIER_LINES])
def test_lit_ac1_a_text_with_each_of_the_four_lines_is_read_as_the_loops_own(  # LIT-AC1, AC 2
        tmp_path: Path, line: str) -> None:
    from tempergraph.improve import bindings

    c = cand()
    hidden = f"<!-- {filing.marker('ab12cd34ef56ab78')} -->\n<!-- tempergraph:cause={filing.cause_key(c.finding)} -->"
    host = MemoryCodeHost()
    host.create(REPO, "[loop] retry", f"{line}\n{hidden}\n\n## Summary\nold", ["tempergraph-loop", "machine-filed"])
    assert bindings.is_loop_comment(f"{line}\n{hidden}\n\n**Seen again**")
    assert bindings.is_loop_comment(f"<!-- tg-agent: kind=result agent=loop -->\n{line}\nnote")
    assert not bindings.is_loop_comment(line)  # the hidden lines decide, never the visible line alone
    file_one(host, tmp_path, c)
    assert len(host.issues) == 1 and len(host.comments) == 1  # the issue is the loop's own: it takes its comment
    assert host.comments[0]["body"].splitlines()[0] == LINE
    assert host.issues[0]["labels"] == ["tempergraph-loop", "machine-filed"]  # the labels are unchanged


@pytest.mark.parametrize("held", [LINE, LINE_CONFIRMED, *EARLIER_LINES])
def test_lit_ac1_place_line_keeps_a_held_line_and_a_confirmation_puts_the_confirmed_one(held: str) -> None:
    # LIT-AC1, AC 1, AC 2
    from tempergraph.improve.loop_text import AGENT_MARKER, place_line

    marker = f"{AGENT_MARKER} kind=result agent=loop -->"
    for head in ("", marker + "\n"):
        text = f"{head}{held}\nbody"
        assert place_line(text) == text
        assert place_line(text, "by hand") == f"{head}{LINE_CONFIRMED}\nbody"
    assert place_line("body") == LINE + "\nbody" and place_line("body", "by hand") == LINE_CONFIRMED + "\nbody"
    assert place_line(f"{marker}\nbody") == f"{marker}\n{LINE}\nbody"


def test_lit_ac1_free_text_of_the_run_is_in_no_first_line(tmp_path: Path) -> None:  # LIT-AC1, AC 2
    from .test_filing import CANARY

    host = MemoryCodeHost()
    file_one(host, tmp_path, cand(request=CANARY, note=CANARY, cause="retry_burst"))
    file_one(host, tmp_path, cand(fp="cd" * 8, request=CANARY, note=CANARY, cause="retry_burst"))
    for text in (host.issues[0]["body"], host.comments[0]["body"]):
        assert text.splitlines()[0] == LINE and CANARY not in text


def _comparison(workflow: str, before: str, after: str, regressed: bool = False) -> dict[str, Any]:
    def fig(version: str) -> dict[str, Any]:
        return {"version": version, "runs": 3, "cost_per_run": 1.0, "gate_pass_rate": 0.9, "outcome_met_share": 0.8}

    return {"workflow": workflow, "before": fig(before), "after": fig(after), "saved_per_run": 0.5,
            "regressed": regressed, "dropped": ["gate_pass_rate"] if regressed else []}


def test_lit_ac1_the_measurement_comment_begins_with_the_line_and_holds_no_at(  # LIT-AC1, LIT-AC2, AC 1, AC 2
        tmp_path: Path) -> None:
    from tempergraph.improve import measure

    host = MemoryCodeHost()
    host.create(REPO, "t", "b", [])
    out = measure.report(_comparison("de@mo", "v@1", "v2"), host, REPO, 1)
    assert out["reopened"] is False
    (comment,) = host.comments
    body = comment["body"]
    assert body.startswith(LINE + "\n") and "@" not in body
    assert "de@mo" not in body and "v@1" not in body and "demo" not in body
    assert "v2" in body and "Quality held." in body


def test_lit_ac1_a_measurement_comment_with_no_at_shows_its_names(tmp_path: Path) -> None:  # LIT-AC1, LIT-AC2, AC 2
    from tempergraph.improve import measure

    host = MemoryCodeHost()
    host.create(REPO, "t", "b", [])
    measure.report(_comparison("demo", "v1", "v2"), host, REPO, 1)
    body = host.comments[0]["body"]
    assert body.startswith(LINE + "\n") and "`demo`" in body and "v1" in body and "v2" in body


def test_lit_ac1_a_fallen_quality_reopens_first_and_comments_once(tmp_path: Path) -> None:  # LIT-AC1, SIL-AC11, AC 2
    from tempergraph.improve import measure

    host = MemoryCodeHost()
    host.create(REPO, "t", "b", [])
    host.issues[0]["state"] = "closed"
    out = measure.report(_comparison("demo", "v1", "v2", regressed=True), host, REPO, 1)
    assert out["reopened"] and host.issues[0]["state"] == "open" and len(host.comments) == 1
    assert host.comments[0]["body"].startswith(LINE + "\n") and "reopened" in host.comments[0]["body"]


def _comments_hold_no_at(host: MemoryCodeHost, own: int) -> None:
    mine = [c for c in host.comments if c["number"] == own]
    assert mine and not any("@" in c["body"] for c in mine)


def test_lit_ac2_a_pre_bind_comment_holds_no_at_sign_and_shows_the_redacted_cause(tmp_path: Path) -> None:
    # LIT-AC2, LIT-AC3, AC 1
    host = MemoryCodeHost()
    host.create(REPO, "a person's issue", "it is slow\ntempergraph:bind=demo/slow_step", ["bug"])
    c = cand(unit="dr@ft", cause="slow_step:a@b", side="workflow", failed=["c@x"])
    file_one(host, tmp_path, c)
    assert len(host.issues) == 1 and len(host.comments) == 1
    _comments_hold_no_at(host, 1)
    body = host.comments[0]["body"]
    assert "`slow_step:redacted`" in body.split("\n", 2)[1] and "a@b" not in body


def test_lit_ac2_a_bound_comment_holds_no_at_sign_and_shows_the_redacted_cause(tmp_path: Path) -> None:
    # LIT-AC2, LIT-AC3, AC 1
    from .test_cause_bindings_run import DAY, seed

    host = MemoryCodeHost()
    cause = "slow_step:a@b"
    seed(host, [("person", "duplicate of #1")], closed_days_ago=31, cause=cause)
    c = cand(unit="dr@ft", cause=cause, side="workflow", failed=["c@x"])
    got = filing.file([decide(c, [], REPO)], host, Outbox.at(tmp_path), now=DAY)
    assert [r["op"] for r in got if r["op"] != "bound"] == ["commented"] and len(host.issues) == 2
    _comments_hold_no_at(host, 1)
    body = host.comments[0]["body"]
    assert "`slow_step:redacted`" in body.split("\n", 2)[1] and "a@b" not in body
