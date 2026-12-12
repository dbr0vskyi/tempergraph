"""A canary in any text of a run reaches no report (specs loop-failure-facts LFF-B8, security SEC-B9, judge-and-verdict
JDG-B29; task l2 AC 5). Engine fixture workflows that name no workflow (EWB)."""

from __future__ import annotations

import dataclasses
import re
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import filing
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox

from .test_filing import NOW, declared_names
from .test_loop_report_fields import REPO, _candidate, _finding_for
from .test_report_pairs import D1, D2, LONG, PAIR, _evidence, _judgement, _records

FINDING, EVIDENCE, FIX, REASON, PLACE, TRACKED = (
    f"zq9canary{w}" for w in ("FINDING", "EVIDENCE", "FIX", "REASON", "PLACE", "TRACKED")
)
TEXTS = (FINDING, EVIDENCE, FIX, REASON, PLACE)


def _canary_records() -> list[dict[str, Any]]:
    js = [_judgement(1, visit=1), _judgement(2, visit=1)]
    out: list[dict[str, Any]] = []
    for r in _records(js, files={1: 2, 2: 3}):
        if r["kind"] == "judgement":
            r = {**r, "evidence": EVIDENCE, "fix": FIX, "reason": REASON, "problem": FINDING,
                 "place": f"{PLACE}.py:9", "places": {"c1": {"path": f"src/{TRACKED}.py", "line": 9,
                                                              "digest": D1, "chars": 40}}}
        out.append(r)
    out.append({"kind": "check", "unit": "draft", "attempt": 2, "result": "FAIL", "failed": ["c1"],
                "evidence": EVIDENCE, "message": FINDING})
    # the facts the rule line and the new rows read: a loop budget, ids a check failed and a judgement blocked, and a
    # killed command, each beside a text of the run that must not reach the report
    out.append({"kind": "budget", "unit": "draft", "counter": "loops:draft", "used": 1, "limit": 1, "message": FINDING})
    out.append({"kind": "check", "unit": "draft", "attempt": 3, "result": "FAIL", "failed": ["c1"], "evidence": EVIDENCE})
    out.append({"kind": "judgement", "unit": "draft", "attempt": 3, "blockers": ["c2"], "reason": REASON, "fix": FIX})
    out.append({"kind": "pause", "unit": "draft", "reason": "command_killed", "message": FINDING,
                "command_killed": [{"limit_s": 100, "elapsed_s": 100, "last_finished_s": 40, "command": FINDING}]})
    return out


def _cand(own: str) -> Candidate:
    f = _finding_for("judge_blocked:c1", failed=[])
    c = _candidate(f, records=_canary_records())
    return dataclasses.replace(c, declared={**declared_names(f), "texts": {"c1": "The note names the owner"}},
                               own_repository=own)


def _everything(tmp_path: Path, own: str) -> str:
    d = filing.decide(_cand(own), [], REPO, now=NOW)
    assert d.action == "file"
    host = MemoryCodeHost(clock=lambda: NOW)
    box = Outbox.at(tmp_path)
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["filed"]
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["commented"]
    parts: list[str] = []
    for issue in host.issues:
        parts += [issue["title"], issue["body"], *map(str, issue.get("labels", []))]
    parts += [c["body"] for c in host.comments]
    return "\n".join(parts)


@pytest.mark.parametrize("own", [REPO, "other/repo", None])
def test_lff_ac17_a_canary_in_a_text_of_a_run_is_in_no_report(tmp_path: Path, own: str | None) -> None:  # LFF-AC17, SEC-AC11, AC 5
    got = _everything(tmp_path, own or "")
    for canary in TEXTS:
        assert canary not in got, canary


def test_lrf_ac3_the_file_name_of_a_tracked_path_is_in_no_report_to_another_repository(tmp_path: Path) -> None:  # LRF-AC3, SEC-AC11, AC 5
    assert TRACKED not in _everything(tmp_path / "other", "other/repo")
    assert TRACKED not in _everything(tmp_path / "unknown", "")


def test_lrf_ac3_the_own_repository_may_hold_the_tracked_path_and_still_no_text(tmp_path: Path) -> None:  # LRF-AC3, AC 5
    got = _everything(tmp_path, REPO)
    assert TRACKED in got  # the one allowed place of the record
    assert not any(c in got for c in TEXTS)


RULE_CAUSES = ("loop_budget_spent", "retries_spent", "step_timeout")


def _rule_everything(tmp_path: Path, own: str, cause: str) -> tuple[str, list[dict[str, Any]]]:
    """Issue and comments of a filing of `cause` over the canary records, and its results."""
    from .test_filing import finding

    f = finding(cause=cause, unit="draft")
    c = dataclasses.replace(_candidate(f, records=_canary_records()), declared=declared_names(f), own_repository=own)
    d = filing.decide(c, [], REPO, now=NOW)
    host = MemoryCodeHost(clock=lambda: NOW)
    results = filing.file([d], host, Outbox.at(tmp_path), now=NOW)
    parts: list[str] = []
    for issue in host.issues:
        parts += [issue["title"], issue["body"], *map(str, issue.get("labels", []))]
    parts += [x["body"] for x in host.comments]
    return "\n".join(parts), results


@pytest.mark.parametrize("own", [REPO, "other/repo", ""])
@pytest.mark.parametrize("cause", RULE_CAUSES)
def test_lrr_ac1_the_rule_line_and_its_rows_hold_no_canary_and_no_tracked_file_name(  # LRR-AC1, AC 5
        tmp_path: Path, own: str, cause: str) -> None:
    got, results = _rule_everything(tmp_path, own, cause)
    assert "## Suggested remedy" in got
    for canary in TEXTS:
        assert canary not in got, canary
    if own != REPO:
        assert TRACKED not in got
    assert not [r for r in results if r.get("op") == "undeclared_field"]


@pytest.mark.parametrize("own", [REPO, "other/repo", ""])
def test_lar_ac3_a_filed_analysis_comment_holds_no_canary_and_no_file_name(tmp_path: Path, own: str) -> None:  # LAR-AC3, AC 5
    from .test_loop_analysis_result import MARK, analysis_comments, candidate, record, run, world

    root, host = world(tmp_path), MemoryCodeHost()
    record(root, cause=f"sentence {TRACKED} {FINDING}", place=f"src/{TRACKED}.py",
           candidates=[{"files": [f"src/{TRACKED}.py"], "change": FIX, "test": REASON}])
    cand = dataclasses.replace(candidate(root), records=_canary_records(), own_repository=own)
    results = run(host, tmp_path, root, cand=cand)
    (comment,) = analysis_comments(host)
    assert MARK in comment["body"] and "`withheld`" in comment["body"]
    text = "\n".join([*(i["title"] + i["body"] for i in host.issues), *(c["body"] for c in host.comments)])
    for canary in (*TEXTS, TRACKED):
        assert canary not in text, canary
    assert not [r for r in results if r.get("op") == "undeclared_field"]


@pytest.mark.parametrize("own", [REPO, "other/repo", ""])
def test_lar_ac3_a_queued_analysis_comment_holds_no_canary_when_the_outbox_sends_it(tmp_path: Path, own: str) -> None:  # LAR-AC3, AC 5
    from .test_loop_analysis_result import (
        MARK,
        NoAnalysisComment,
        analysis_comments,
        candidate,
        record,
        run,
        world,
    )

    root, host = world(tmp_path), NoAnalysisComment()
    record(root, cause=f"sentence {TRACKED} {FINDING}", place=f"src/{TRACKED}.py",
           candidates=[{"files": [f"src/{TRACKED}.py"], "change": FIX, "test": REASON}])
    cand = dataclasses.replace(candidate(root), records=_canary_records(), own_repository=own)
    run(host, tmp_path, root, cand=cand)
    queued = [str(e.get("body")) for e in Outbox.at(tmp_path).entries() if MARK in str(e.get("body"))]
    host.refuse = False
    filing.file([], host, Outbox.at(tmp_path), now=NOW)  # the redelivery sends the queued body as it was gated
    sent = [c["body"] for c in analysis_comments(host)]
    assert len(queued) == 1 and sent == queued
    for canary in (*TEXTS, TRACKED):
        assert canary not in sent[0], canary


def test_each_new_field_is_declared_only_as_a_type_and_free_text_is_not_a_field() -> None:  # LRR-AC1, LAR-AC3, AC 5
    from tempergraph.improve import report_fields

    new = {("run", "loop_budget_used"): "number", ("run", "loop_budget_limit"): "number",
           ("run", "check_failed_id"): "id", ("run", "judge_blocked_id"): "id", ("run", "other_cause_key"): "digest",
           ("remedy", "rule_id"): "enum", ("remedy", "rule_field"): "enum",
           ("comment", "analysis_remedy_class"): "enum", ("comment", "analysis_place"): "enum",
           ("comment", "analysis_confidence"): "number", ("comment", "analysis_share"): "number",
           ("comment", "analysis_id"): "digest"}
    for key, kind in new.items():
        assert report_fields.FIELDS[key] == kind, key
    assert report_fields.first_undeclared([(s, [n]) for s, n in new]) is None
    for text_field in ("analysis_cause", "analysis_change", "analysis_test", "analysis_file", "analysis_citation"):
        assert report_fields.first_undeclared({"comment": [text_field]}) == (text_field, "comment")


def test_jdg_ac20_a_digest_is_named_for_what_it_digests_and_is_16_hex_digits(tmp_path: Path) -> None:  # JDG-AC20, LFF-AC17, AC 5
    got = _everything(tmp_path, "other/repo")
    pairs = [ln for ln in _evidence(got) if ln.startswith(PAIR)]
    assert pairs
    for ln in pairs:
        assert "finding digest" in ln
        assert re.search(r"finding digest `?[0-9a-f]{16}\b", ln)
    where = [ln for ln in got.splitlines() if ln.startswith("**Where**")]
    assert where and "path digest" in where[0] and TRACKED not in where[0]


def test_jdg_ac20_a_digest_is_shown_only_for_a_text_of_40_characters_or_more(tmp_path: Path) -> None:  # JDG-AC20, AC 5
    for chars, shown in ((LONG, True), (39, False), (40, True)):
        recs = _records([_judgement(1, visit=1, chars=chars, digest=D1), _judgement(2, visit=1, chars=chars, digest=D2)])
        f = _finding_for("judge_blocked:c1", failed=[])
        c = dataclasses.replace(_candidate(f, records=recs), declared=declared_names(f), own_repository=REPO)
        d = filing.decide(c, [], REPO, now=NOW)
        host = MemoryCodeHost(clock=lambda: NOW)
        filing.file([d], host, Outbox.at(tmp_path / str(chars)), now=NOW)
        lines = [ln for ln in _evidence(host.issues[0]["body"]) if ln.startswith(PAIR)]
        assert lines
        assert (D2 in lines[0]) is shown
        assert ("too short" in lines[0]) is (not shown)
