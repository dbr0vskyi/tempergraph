"""The typed result of a cause analysis on the cause's open issue (LAR-AC1 to LAR-AC4; task l4, AC 4 and AC 5).

Every filing goes to a `MemoryCodeHost`; the state root holds the findings of the thread and `improve/analyses/`
records written with `analysis.write_record`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.improve import analysis, analysis_result, filing, reports
from tempergraph.improve import proposals as prp
from tempergraph.improve.codehost import CodeHostError, MemoryCodeHost
from tempergraph.improve.filing import Candidate, Drafts, Outbox, decide

from .test_filing import CANARY, finding

REPO = "team/notes"
NOW = datetime(2026, 11, 24, 12, 0, tzinfo=UTC)
MARK = "Cause analysis"
FINDING = finding()


@dataclass(kw_only=True)
class NoAnalysisComment(MemoryCodeHost):
    """A host that refuses the analysis comment (until `refuse` is cleared) and takes every other write."""

    refuse: bool = True

    def comment(self, repo: str, number: int, body: str) -> str:
        if self.refuse and MARK in body:
            raise CodeHostError("unreachable")
        return super().comment(repo, number, body)


def world(tmp_path: Path) -> Path:
    """A state root holding the thread's findings (one fault finding, so one cluster)."""
    root = tmp_path / "state"
    folder = root / "runs" / "demo" / "T-1"
    folder.mkdir(parents=True)
    (folder / "findings.json").write_text(json.dumps({"findings": [FINDING]}), encoding="utf-8")
    return root


def cluster_id() -> str:
    return prp.cluster_key(FINDING)


def record(root: Path, analysis_id: str = "a1b2c3d4e5f6", at: str = "2026-11-23T10:00:00+00:00", **kw: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "analysis_id": analysis_id, "workflow": "demo", "cluster_id": cluster_id(), "at": at, "state": "recorded",
        "refusal": None, "cause": f"a sentence {CANARY}", "place": "engine", "remedy_class": "engine",
        "evidence": [f"finding:{CANARY}"], "confidence": 0.8,
        "candidates": [{"files": [f"src/{CANARY}.py"], "change": f"change {CANARY}", "test": f"test {CANARY}"}],
        "sub_causes": [{"cause": f"sub {CANARY}", "place": "request", "remedy_class": "request", "share": 60,
                        "evidence": ["run:r1"]},
                       {"cause": "other", "place": "environment", "remedy_class": "environment", "share": 40,
                        "evidence": ["run:r2"]}]}
    return analysis.write_record(root, {**body, **kw})


def candidate(root: Path, **kw: Any) -> Candidate:
    return Candidate(finding=FINDING, confidence=0.9, attributed=True, rates_root=root, **kw)


def run(host: MemoryCodeHost, tmp_path: Path, root: Path, written: set[Any] | None = None, **kw: Any) -> list[dict[str, Any]]:
    cand = kw.pop("cand", None) or candidate(root)
    return filing.file([decide(cand, [], REPO)], host, Outbox.at(tmp_path), analyses_written=written, now=NOW, **kw)


def analysis_comments(host: MemoryCodeHost) -> list[dict[str, Any]]:
    return [c for c in host.comments if MARK in c["body"]]


def marks(results: list[dict[str, Any]]) -> set[tuple[str, int, str]]:
    return {(r["repo"], r["number"], r["analysis_id"]) for r in results if r.get("op") == "analysis_commented"}


def test_a_recorded_analysis_is_one_comment_on_the_open_issue(tmp_path: Path) -> None:  # LAR-AC1; AC 4
    root, host = world(tmp_path), MemoryCodeHost()
    record(root)
    results = run(host, tmp_path, root)
    (got,) = analysis_comments(host)
    assert got["repo"] == REPO and got["number"] == 1
    body = got["body"]
    assert body.splitlines()[0] == "Written by tempergraph's improvement loop (unconfirmed)."
    assert "`engine`" in body and "0.8" in body
    assert "`request`" in body and "`environment`" in body and "60" in body and "40" in body
    assert marks(results) == {(REPO, 1, "a1b2c3d4e5f6")}


def test_a_record_with_no_sub_cause_gives_a_comment_with_none(tmp_path: Path) -> None:  # LAR-AC1; AC 4
    root, host = world(tmp_path), MemoryCodeHost()
    record(root, sub_causes=[])
    run(host, tmp_path, root)
    (got,) = analysis_comments(host)
    assert "`engine`" in got["body"] and "Sub-cause" not in got["body"]


def test_a_second_filing_writes_nothing_more_and_a_newer_analysis_one_more(tmp_path: Path) -> None:  # LAR-AC1; AC 4
    root, host = world(tmp_path), MemoryCodeHost()
    record(root)
    written = marks(run(host, tmp_path, root))
    assert len(analysis_comments(host)) == 1
    again = run(host, tmp_path, root, written)  # the same thread or another: the marker is the one input
    assert len(analysis_comments(host)) == 1 and not marks(again)
    record(root, "b2c3d4e5f6a7", at="2026-11-24T09:00:00+00:00", confidence=0.5)
    written |= marks(run(host, tmp_path, root, written))
    assert len(analysis_comments(host)) == 2 and "0.5" in analysis_comments(host)[1]["body"]
    run(host, tmp_path, root, written)
    assert len(analysis_comments(host)) == 2


def test_the_marker_is_read_from_every_threads_loop_log(tmp_path: Path) -> None:  # LAR-AC1; AC 4
    root = world(tmp_path)
    for thread, rec in (("T-1", {"kind": "analysis_commented", "repo": REPO, "number": 1, "analysis_id": "aa11"}),
                        ("T-2", {"kind": "analysis_commented", "repo": REPO, "number": 2, "analysis_id": "bb22"}),
                        ("T-3", {"kind": "issue_commented", "repo": REPO, "number": 3})):
        folder = root / "runs" / "demo" / thread
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "loop.jsonl").write_text(json.dumps({"ts": "x", **rec}) + "\nnot json\n", encoding="utf-8")
    assert analysis_result.written(root) == {(REPO, 1, "aa11"), (REPO, 2, "bb22")}


def test_a_dry_run_adds_no_comment_and_keeps_a_draft(tmp_path: Path) -> None:  # LAR-AC1; AC 4
    root, host = world(tmp_path), MemoryCodeHost()
    run(host, tmp_path, root)  # the issue is open
    record(root)
    drafts = Drafts(tmp_path / "rundir", "t")
    results = run(host, tmp_path, root, dry_run=True, drafts=drafts)
    assert not analysis_comments(host)
    (would,) = [r for r in results if r.get("op") == "would_comment" and r.get("analysis_id")]
    assert would["analysis_id"] == "a1b2c3d4e5f6" and would["draft"]
    kept = json.loads((tmp_path / "rundir" / would["draft"]).read_text(encoding="utf-8"))
    assert MARK in kept["body"]


def test_a_refused_delivery_goes_to_the_outbox(tmp_path: Path) -> None:  # LAR-AC1; AC 4
    root, host = world(tmp_path), NoAnalysisComment()
    record(root)
    results = run(host, tmp_path, root)
    assert not analysis_comments(host) and not marks(results)
    assert any(MARK in str(e.get("body")) for e in Outbox.at(tmp_path).entries())


def test_a_queued_analysis_comment_is_not_queued_again_and_is_marked_when_redelivered(tmp_path: Path) -> None:  # LAR-AC1; AC 4
    root, host = world(tmp_path), NoAnalysisComment()
    record(root)
    run(host, tmp_path, root)
    run(host, tmp_path, root)  # the next pass: the first copy is still queued, so no second one waits
    queued = [e for e in Outbox.at(tmp_path).entries() if MARK in str(e.get("body"))]
    assert len(queued) == 1 and queued[0]["analysis_id"] == "a1b2c3d4e5f6"
    host.refuse = False
    results = run(host, tmp_path, root)  # the host takes it: the outbox sends it, once, and marks it written
    assert len(analysis_comments(host)) == 1 and not Outbox.at(tmp_path).entries()
    assert marks(results) == {(REPO, 1, "a1b2c3d4e5f6")}
    run(host, tmp_path, root, marks(results))
    assert len(analysis_comments(host)) == 1


def test_an_analysis_sent_by_the_outbox_command_is_not_written_again(tmp_path: Path) -> None:  # LAR-AC1; AC 4
    root, host = world(tmp_path), NoAnalysisComment()
    record(root)
    run(host, tmp_path, root)  # refused: it waits in the outbox
    host.refuse = False
    box = Outbox.at(tmp_path)
    before = [dict(e) for e in box.entries()]
    sent = filing.file([], host, box, now=NOW)  # what `improve outbox send` does: no loop record is written
    reports.record_filing(root, [], sent, before, NOW)
    assert len(analysis_comments(host)) == 1 and not Outbox.at(tmp_path).entries()
    assert analysis_result.written(root) == {(REPO, 1, "a1b2c3d4e5f6")}
    run(host, tmp_path, root, analysis_result.written(root))  # the next pass of the loop
    assert len(analysis_comments(host)) == 1


def test_no_analysis_a_refused_or_no_cause_one_writes_nothing(tmp_path: Path) -> None:  # LAR-AC2; AC 4
    for case in ("none", "refused after recorded", "no cause"):
        sub = tmp_path / case.replace(" ", "-")
        sub.mkdir()
        root, host = world(sub), MemoryCodeHost()
        if case == "refused after recorded":
            record(root, "a1b2c3d4e5f6", at="2026-11-22T10:00:00+00:00")
            record(root, "b2c3d4e5f6a7", at="2026-11-23T10:00:00+00:00", state="refused", refusal="uncited")
        if case == "no cause":
            record(root, state="no_cause_found", cause=None, place=None, remedy_class=None, confidence=None,
                   sub_causes=[])
        results = run(host, sub, root)
        assert not analysis_comments(host) and not marks(results), case


def test_a_cause_with_no_open_issue_gets_no_analysis_comment(tmp_path: Path) -> None:  # LAR-AC2; AC 4
    root = world(tmp_path)
    record(root)
    muted = MemoryCodeHost()  # muted: closed as not planned a day ago
    run(muted, tmp_path, root)
    muted.close(REPO, 1, "not_planned", NOW.isoformat())
    muted.comments.clear()
    assert not marks(run(muted, tmp_path, root)) and not analysis_comments(muted)
    capped = MemoryCodeHost()  # capped: no create under a cap of 0
    assert not marks(run(capped, tmp_path, root, issue_cap=0))
    assert not capped.issues and not analysis_comments(capped)
    down = MemoryCodeHost(down=True)  # queued: the create is refused
    assert not marks(run(down, tmp_path, root)) and not analysis_comments(down)


def test_no_text_of_the_analysis_reaches_the_filing(tmp_path: Path) -> None:  # LAR-AC3; AC 5
    for own in (None, "other/repo"):  # a report to the run's own repository and to another one
        sub = tmp_path / str(own).replace("/", "-")
        sub.mkdir()
        root, host = world(sub), MemoryCodeHost()
        record(root, place="src/pkg/steps.py", remedy_class="prompt",
               sub_causes=[{"cause": "s", "place": "src/pkg/other.py", "remedy_class": "flow", "share": 30,
                            "evidence": ["run:r1"]}])
        run(host, sub, root, cand=candidate(root, own_repository=own or REPO))
        (got,) = analysis_comments(host)
        text = json.dumps([host.issues, host.comments])
        assert CANARY not in text and "src/pkg" not in text
        assert got["body"].count("`withheld`") == 2 and "a1b2c3d4e5f6" in got["body"]


def test_the_comment_holds_declared_types_only(tmp_path: Path) -> None:  # LAR-AC3; AC 5
    root, host = world(tmp_path), MemoryCodeHost()
    record(root, cause="sentence", candidates=[{"files": ["f.py"], "change": "c", "test": "t"}])
    run(host, tmp_path, root)
    body = analysis_comments(host)[0]["body"]
    for value in ("sentence", "f.py", "finding:", "run:r1", "demo"):
        assert value not in body
    assert "`engine`" in body and "a1b2c3d4e5f6" in body


def test_the_analysis_comment_is_not_a_seen_again_comment(tmp_path: Path) -> None:  # LAR-AC4; AC 4
    root, host = world(tmp_path), MemoryCodeHost()
    run(host, tmp_path, root)  # the issue
    record(root)
    ident = (REPO, 1)
    full = {ident: 99}  # the issue got its "seen again" comments of the UTC day
    run(host, tmp_path, root, comments_today=full)
    assert len(analysis_comments(host)) == 1
    assert [r["op"] for r in run(host, tmp_path, root, {(REPO, 1, "a1b2c3d4e5f6")}, comments_today={ident: 0})] == ["commented"]
    assert len(analysis_comments(host)) == 1  # the "seen again" comment is still added, the analysis not again
    seen = [c for c in host.comments if "Seen again" in c["body"]]
    assert len(seen) == 1


def test_an_analysis_comment_does_not_count_among_the_days_comments(tmp_path: Path) -> None:  # LAR-AC4; AC 4
    root = world(tmp_path)
    folder = root / "runs" / "demo" / "T-1"
    stamp = NOW.isoformat()
    (folder / "loop.jsonl").write_text(
        json.dumps({"ts": stamp, "kind": "analysis_commented", "repo": REPO, "number": 1, "analysis_id": "aa11"}) + "\n",
        encoding="utf-8")
    assert filing.comments_by_day(root, None, NOW) == {}
