"""Every loop report names the read-only command that prints its finding's local report (LFR-B9), against a fake host."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph import settings
from tempergraph.improve import filing
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox, decide

from .test_filing import CANARY, finding
from .test_loop_issue_context import RECORDS
from .test_loop_issues import NOW, REPO, section

FP1, FP2, FP3 = "a" * 16, "b" * 16, "c" * 16
THREAD = "a/t1"


def cand(unit: str, fp: str, cause: str = "judge_unread_pass", **kw: Any) -> Candidate:
    return Candidate(finding=finding(unit=unit, fingerprint=fp, cause=cause, thread=THREAD, workflow="a", **kw),
                     confidence=0.9, attributed=True, records=RECORDS, mode="dev", judge_executor="claude",
                     declared={"workflow": "a", "units": ["plan", "expand", "phase", "code"], "aliases": ["opus"],
                               "criteria": ["c-file", "c-fixture"]})


def file_all(host: MemoryCodeHost, tmp_path: Path, *cs: Candidate) -> list[dict[str, Any]]:
    return filing.file([decide(c, [], REPO) for c in cs], host, Outbox.at(tmp_path), now=NOW)


def command(fp: str) -> str:
    return f"tempergraph improve reports show {THREAD} {fp}"


def named(text: str, fp: str) -> list[str]:
    """The typed lines of a report that name the command for `fp` (a numbered line with the command in a code span)."""
    return [x for x in text.splitlines() if f"`{command(fp)}`" in x]


def test_lfr_ac6_the_issue_and_the_seen_again_comment_name_the_command(tmp_path: Path) -> None:  # LFR-AC6, AC 1
    host = MemoryCodeHost()
    (first,) = file_all(host, tmp_path, cand("plan", FP1))
    assert first["op"] == "filed" and len(host.issues) == 1
    assert len(named(section(host.issues[0]["body"], "## Steps to reproduce"), FP1)) == 1
    (again,) = file_all(host, tmp_path, cand("expand", FP2))
    assert again["op"] == "commented" and len(host.comments) == 1
    assert len(named(section(host.comments[0]["body"], "## Steps to reproduce"), FP2)) == 1


def test_lfr_ac6_one_cause_at_three_units_names_one_command_for_each_fingerprint(tmp_path: Path) -> None:  # LFR-AC6
    host = MemoryCodeHost()
    res = file_all(host, tmp_path, cand("plan", FP1), cand("expand", FP2), cand("phase", FP3))
    assert [r["op"] for r in res] == ["filed", "grouped", "grouped"] and len(host.issues) == 1
    steps = section(host.issues[0]["body"], "## Steps to reproduce")
    for fp in (FP1, FP2, FP3):
        assert len(named(steps, fp)) == 1, fp
    # the other three typed lines keep their text
    assert f"tempergraph status {THREAD} --detail --unit plan" in steps
    assert f"tempergraph logs {THREAD} --kind run" in steps
    assert f"tempergraph rerun a {THREAD} --from plan --check" in steps


def test_lfs_ac20_the_default_report_goes_with_no_prompt_no_wait_and_no_new_setting(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # LFS-AC20, AC 5
    keys = sorted(settings.CATALOG)
    closed = io.StringIO()
    closed.close()
    monkeypatch.setattr("sys.stdin", closed)  # a read from standard input would raise
    monkeypatch.setattr("builtins.input", lambda *a, **k: pytest.fail("a report asked a person"))
    host = MemoryCodeHost()
    (res,) = file_all(host, tmp_path, cand("plan", FP1))
    assert res["op"] == "filed"
    assert sorted(settings.CATALOG) == keys and not [k for k in keys if "excerpt" in k or "confirm" in k]
    body = host.issues[0]["body"]
    lines = body.splitlines()
    assert lines[0] == filing.first_line()  # LIT-B1: a write sent with no confirmation
    (line,) = named(body, FP1)
    i = lines.index(line)
    assert lines[i - 1].startswith("3. `tempergraph rerun")  # only the named command lines are new
    assert "tempergraph improve reports show" not in "\n".join(lines[:i] + lines[i + 1:])


def test_the_confirmed_excerpt_is_not_built_and_a_canary_in_local_text_leaves_nowhere(
        tmp_path: Path) -> None:  # AC 3, AC 4 (not built: the owner put them off, D51), AC 5, LFS-AC20, LFR-AC5
    host = MemoryCodeHost()
    c = cand("plan", FP1, evidence=f"the judge wrote {CANARY}", fix=f"fix {CANARY}", message=f"check said {CANARY}")
    file_all(host, tmp_path, c)
    file_all(host, tmp_path, cand("expand", FP2, evidence=CANARY, fix=CANARY, message=CANARY))
    sent = [json.dumps(x) for x in (*host.issues, *host.comments)]
    assert sent and all(CANARY not in s for s in sent)
    for issue in host.issues:
        assert CANARY not in issue["title"] and not any(CANARY in str(lab) for lab in issue.get("labels", []))
