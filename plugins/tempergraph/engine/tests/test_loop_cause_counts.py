"""Counts, judge answers, the held listing and the clusters keep key ids apart (CID-B4, CID-B6, CID-B7)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.executors.standins import standin
from tempergraph.improve import autonomy, child, filing, held, hold, proposals, record
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Candidate, decide
from tempergraph.improve.record import write_findings

from .test_cli import cli
from .test_loop_child import judge_says
from .test_run import registry

REPO = "team/notes"
CAUSE = "check_fail:draft"


def at(minutes: float = 0) -> str:
    return (datetime.now(UTC) - timedelta(minutes=minutes)).isoformat(timespec="seconds")


def finding(task: str, failed: list[str] | None, *, cause: str = CAUSE, side: str = "workflow",
            **kw: Any) -> dict[str, Any]:
    return {"kind": "finding", "thread": f"demo/{task}", "workflow": "demo", "workflow_version": "v1",
            "machine": "m1", "unit": "draft", "cause": cause, "class": "fault", "side": side, "count": 1,
            "remedy": "r", "fingerprint": record.fingerprint(side, "demo", cause, "draft"), "at": at(30),
            "request_digest": f"r-{task}", **({"failed": failed} if failed else {}), **kw}


def test_cid_ac4_the_pattern_rule_the_hold_and_the_machines_count_the_same_key_ids_or_none() -> None:
    # CID-AC4 (CID-B4)
    mine = finding("T-1", ["a"])
    history = [finding("T-2", ["a"]), finding("T-3", ["b"]), finding("T-4", ["b"]), finding("T-5", None)]
    c = Candidate(finding=mine, lens="outcome", calibrated=True, request_digest="r-T-1")
    assert decide(c, history, REPO).counts["runs"] == 3
    assert hold.runs_seen(Candidate(finding=mine), history, {}) == 3
    infra = finding("I-1", ["a"], cause="infra:spawn_failed", side="engine", **{"class": "infra"})
    other = finding("I-2", ["b"], cause="infra:spawn_failed", side="engine", machine="m2", **{"class": "infra"})
    assert decide(Candidate(finding=infra), [other], REPO).reason == "local"
    same = {**other, "failed": ["a"]}
    assert decide(Candidate(finding=infra), [same], REPO).reason == "recurring"


def test_cid_ac4_a_thread_count_merges_only_within_one_set_of_key_ids() -> None:
    # CID-AC4 (CID-B4), FFD-B8
    mine = finding("R-1", ["a"], cause="resume_no_progress", side="engine")
    other_ids = finding("R-1", ["b"], cause="resume_no_progress", side="engine")
    assert decide(Candidate(finding=mine), [other_ids], REPO).reason == "below_count"
    assert decide(Candidate(finding=mine), [{**mine}], REPO).action == "file"


def ticket(root: Path, task: str, lines: list[dict[str, Any]]) -> dict[str, Any]:
    write_findings(root, "demo", task, f"demo/{task}", lines)
    return {"ticket_id": f"t-{task}", "thread": f"demo/{task}", "workflow": "demo", "task_id": task,
            "state_root": str(root), "issue_repository": REPO, "dry_run": False, "executor": "claude",
            "fingerprints": sorted({x["fingerprint"] for x in lines}), "lenses": {"friction": True, "outcome": False}}


def answered(root: Path, task: str, f: dict[str, Any], attributed: bool, minutes: float = 10) -> None:
    """A `loop_judged` line in the form written before key ids: fingerprint and answer only."""
    log = child.loop_log(root, "demo", task)
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": at(minutes), "kind": "loop_judged",
                             "answers": [{"fingerprint": f["fingerprint"], "confidence": 0.5,
                                          "attributed": attributed}]}) + "\n")


def judged_exit(root: Path, a_answer: bool) -> list[str]:
    """Answers recorded for findings of `b` (attributed) and of `a`; the exit's finding of `a` is judged at 0.5."""
    cause = "tool_repeat"  # a cause no share of threads decides
    for task, failed, flag in (("B-1", ["b"], True), ("A-1", ["a"], a_answer)):
        f = finding(task, failed, cause=cause)
        write_findings(root, "demo", task, f"demo/{task}", [f])
        answered(root, task, f, flag)
    write_findings(root, "demo", "N-1", "demo/N-1", [finding("N-1", None, cause=cause)])  # a third run, no key id
    mine = finding("M-1", ["a"], cause=cause)
    out = child.process(ticket(root, "M-1", [mine]), registry(standin("claude", judges=[judge_says(0.5)])),
                        MemoryCodeHost())
    return [r["op"] for r in out["results"]]


def test_cid_ac4_a_judge_answer_counts_for_its_key_ids_only(tmp_path: Path) -> None:
    # CID-AC4 (CID-B4): the answer about `b` does not count, so one of two answers is no majority
    assert judged_exit(tmp_path / "no", a_answer=False) == ["recorded"]
    assert judged_exit(tmp_path / "yes", a_answer=True) == ["filed"]


def reused(root: Path, first: list[str]) -> int:
    """A thread whose earlier finding holds `first`, answered, then handed a finding of `a`: judge sessions run."""
    earlier = finding("E-1", first, at=at(60))
    write_findings(root, "demo", "E-1", "demo/E-1", [earlier])
    answered(root, "E-1", earlier, True, minutes=45)
    ex = standin("claude", judges=[judge_says(0.9)])
    child.process(ticket(root, "E-1", [earlier, finding("E-1", ["a"], at=at(1))]), registry(ex), MemoryCodeHost())
    return len(ex.calls)


def test_cid_ac4_a_recorded_answer_of_the_thread_is_reused_only_for_its_key_ids(tmp_path: Path) -> None:
    # CID-AC4 (CID-B4), SIL-B49
    assert reused(tmp_path / "other", ["b"]) == 1
    assert reused(tmp_path / "same", ["a"]) == 0


def test_cid_ac4_the_held_listing_takes_off_only_the_filed_key_ids(tmp_path: Path) -> None:
    # CID-AC4 (CID-B4), HLF-B9, HLF-B12
    root = tmp_path
    host = MemoryCodeHost()
    judges = lambda: registry(standin("claude", judges=[judge_says(0.9)]))  # noqa: E731
    child.process(ticket(root, "H-1", [finding("H-1", ["a"]), finding("H-1", ["b"])]), judges(), host)
    assert sorted(r["cause"] for r in held.listing([root])) == [CAUSE, CAUSE]
    child.process(ticket(root, "H-2", [finding("H-2", ["a"], at=at())]), judges(), host)
    assert len(host.issues) == 1
    assert [(r["thread"], r["runs"]) for r in held.listing([root])] == [("demo/H-1", 1)]


def test_cid_ac6_backlog_lists_one_cluster_for_each_set_of_key_ids(repo: Path) -> None:
    # CID-AC6 (CID-B6)
    root = repo / ".tempergraph"
    write_findings(root, "demo", "C-1", "demo/C-1", [finding("C-1", ["a"]), finding("C-1", ["b"])])
    code, doc, _ = cli(repo, None, "improve", "backlog", "demo", "--json")
    assert code == 0 and len(doc["clusters"]) == 2


def test_cid_ac6_a_proposal_without_key_ids_counts_as_the_latest_of_a_keyed_cluster(tmp_path: Path) -> None:
    # CID-AC6 (CID-B7)
    root = tmp_path
    write_findings(root, "demo", "P-1", "demo/P-1", [finding("P-1", None)])
    (plain,) = proposals.clusters(root, "demo")
    write_findings(root, "demo", "P-1", "demo/P-1", [finding("P-1", ["a"])])
    (keyed,) = proposals.clusters(root, "demo")
    assert keyed["cluster_id"] != plain["cluster_id"]
    folder = proposals.proposals_dir(root)
    folder.mkdir(parents=True)
    (folder / "p1.json").write_text(json.dumps({"schema_version": 1, "proposal_id": "p1", "workflow": "demo",
                                                "cluster_id": plain["cluster_id"], "state": "opened",
                                                "at": at()}))
    got, skipped, seen = autonomy.pick(root, "demo", set(keyed["findings"]), None, set())
    assert got is None and seen and skipped == [("live_proposal", keyed["cluster_id"])]
    assert filing.cause_key(finding("P-1", ["a"])) != filing.cause_key(finding("P-1", None))
