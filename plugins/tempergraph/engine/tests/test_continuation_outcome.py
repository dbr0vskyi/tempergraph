"""What a continuing thread left out is listed in its outcome record, caps the verdict and is counted (OUT-B37,
OUT-B38, OUT-AC18, CST-B25, CST-B26, CST-AC15).

The fixture names no workflow package: a workflow with a final outcome whose gates all pass, run through `run` with
`--continues` and a scripted judge.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.catalog import Catalog
from tempergraph.executors.standins import standin
from tempergraph.observe import rows
from tempergraph.store.layout import home_path

from .test_cli import cli
from .test_outcome_record import MET2, ledger
from .test_run import DRAFT, MET, REVIEW, judge, records, with_outcome_spec


def passing() -> Any:
    return standin("claude", steps=[DRAFT, REVIEW], judges=[judge(MET2), judge(MET), judge(MET, sid="o")])


def run_to_end(repo: Path, cat: Catalog, task: str, *extra: str) -> None:
    code, _, err = cli(repo, passing(), "run", "demo", "notes", "--task-id", task, *extra, catalog=cat)
    assert code == 0, err


def outcome_of(repo: Path, task: str) -> dict[str, Any]:
    found = [r for r in records(repo, task) if r["kind"] == "outcome"]
    assert len(found) == 1
    return found[0]


def stats_row(task: str) -> dict[str, Any]:
    found, _ = rows.read_rows(sorted((home_path() / "stats").glob("*.jsonl")))
    return next(r for r in found if r.get("kind") == "run" and r.get("thread_id") == f"demo/{task}")


def segment_row(repo: Path, task: str) -> dict[str, Any]:
    return [r for r in ledger(repo) if r["kind"] == "run_segment" and r["thread_id"] == f"demo/{task}"][-1]


def test_a_left_out_criterion_is_listed_capped_and_counted(repo: Path) -> None:  # AC 2, OUT-AC18, CST-AC15
    cat = Catalog(specs={"demo": with_outcome_spec()})
    run_to_end(repo, cat, "BASE")
    run_to_end(repo, cat, "LEFT", "--continues", "demo/BASE", "--left-out", "docs=later", "--left-out", "perf=next")
    plain = outcome_of(repo, "BASE")
    rec = outcome_of(repo, "LEFT")
    assert rec["left_out"] == [{"label": "docs", "reason": "later", "status": "left_out"},
                               {"label": "perf", "reason": "next", "status": "left_out"}]
    assert rec["verdict"] == "met_with_open" and plain["verdict"] == "met"
    assert [(c["id"], c["status"]) for c in rec["criteria"]] == [(c["id"], c["status"]) for c in plain["criteria"]]
    assert all(e["status"] != "MET" for e in rec["left_out"])
    assert "left_out" not in plain
    run_row = stats_row("LEFT")
    ledger_row = segment_row(repo, "LEFT")
    assert run_row["criteria_left_out"] == ledger_row["criteria_left_out"] == 2
    assert ledger_row["outcome"]["left_out"] == rec["left_out"]
    assert "criteria_left_out" not in stats_row("BASE") and "criteria_left_out" not in segment_row(repo, "BASE")
    code, doc, err = cli(repo, None, "stats", "--by", "ticket", catalog=cat)
    assert code == 0, err
    groups = doc["by"]["groups"]
    assert groups["LEFT"]["criteria_left_out"] == 2 and groups["BASE"]["criteria_left_out"] == 0
    assert doc["totals"]["criteria_left_out"] == 2


def test_a_start_that_only_changed_a_criterion_leaves_the_base_record(repo: Path) -> None:  # AC 2, OUT-AC18, CST-AC15
    cat = Catalog(specs={"demo": with_outcome_spec()})
    run_to_end(repo, cat, "BASE")
    run_to_end(repo, cat, "CHG", "--continues", "demo/BASE", "--changed", "scope=smaller")
    rec = outcome_of(repo, "CHG")
    assert rec["verdict"] == "met" and "left_out" not in rec
    assert "criteria_left_out" not in stats_row("CHG") and "criteria_left_out" not in segment_row(repo, "CHG")
    sink_free = json.dumps(stats_row("CHG"))
    assert "left_out" not in sink_free


def test_a_run_that_left_a_criterion_out_is_not_counted_as_met(repo: Path) -> None:  # OUT-AC19 (OUT-B39)
    from tempergraph.improve import aims, measure
    from tempergraph.run import outcome_record

    cat = Catalog(specs={"demo": with_outcome_spec()})
    run_to_end(repo, cat, "BASE")
    run_to_end(repo, cat, "LEFT", "--continues", "demo/BASE", "--left-out", "docs=later")
    root = repo / ".tempergraph"
    segs = [r for r in ledger(repo) if r["kind"] == "run_segment"]
    assert {r["thread_id"]: r["outcome"]["verdict"] for r in segs} == {"demo/BASE": "met", "demo/LEFT": "met_with_open"}
    got = measure.window_figures(root, "demo", "w", segs)
    assert got["outcomes"] == {"met": 1, "met_with_open": 1} and got["outcome_met_share"] == 0.5
    assert {r["thread"]: r["left_out"] for r in aims.recent_runs(root, "demo")} == {"demo/BASE": False, "demo/LEFT": True}
    rev = outcome_record.measures(with_outcome_spec(), root / "ledger.jsonl")["revisions"]
    assert [r["met_rate"] for r in rev] == [0.5]
