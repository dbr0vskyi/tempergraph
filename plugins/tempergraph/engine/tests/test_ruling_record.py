"""Each ruling given is listed in the outcome record, with no text and no change of verdict (RCW-AC9, RCW-AC10,
RCW-AC11).

The fixture names no workflow package: a workflow with a final outcome whose gates pass, rulings given on resume,
and reruns that keep or drop them.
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
from .test_run import DRAFT, MET, REVIEW, judge, records, verdict_block, with_outcome_spec

RULE = "Keep the public API unchanged CANARY-RULING"
HOLD = verdict_block("UNVERIFIABLE")
ENTRY_KEYS = {"id", "given_at", "applies_to", "at", "caller_kind"}


def outcome_of(repo: Path, task: str) -> dict[str, Any]:
    found = [r for r in records(repo, task) if r["kind"] == "outcome"]
    assert len(found) == 1
    return found[0]


def paused_twice(repo: Path, cat: Catalog, task: str) -> Any:
    """Pause at the draft's judge, give a ruling as a person, pause at the review's judge."""
    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE", "MET"))])
    code, _, err = cli(repo, ex, "run", "demo", "notes", "--task-id", task, catalog=cat)
    assert code == 3, err
    ex.steps, ex.judges = [DRAFT, REVIEW], [judge(MET2), judge(HOLD)]
    code, _, err = cli(repo, ex, "resume", "demo", task, "--decision", "retry", "--ruling", "--feedback", RULE,
                       catalog=cat)
    assert code == 3, err
    return ex


def finish(repo: Path, cat: Catalog, task: str, ex: Any, *argv: str) -> dict[str, Any]:
    ex.steps, ex.judges = [REVIEW], [judge(MET), judge(MET, sid="o")]
    code, _, err = cli(repo, ex, "resume", "demo", task, "--decision", "retry", *argv, catalog=cat)
    assert code == 0, err
    return outcome_of(repo, task)


def test_two_rulings_are_listed_without_text(repo: Path) -> None:  # RCW-AC9, RCW-AC10
    cat = Catalog(specs={"demo": with_outcome_spec()})
    ex = paused_twice(repo, cat, "R-1")
    rec = finish(repo, cat, "R-1", ex, "--ruling", "--feedback", "second " + RULE, "--as-agent", "--reason", "plan")
    assert rec["verdict"] == "met"
    assert [e["id"] for e in rec["rulings"]] == ["r1", "r2"]
    assert [e["caller_kind"] for e in rec["rulings"]] == ["person", "agent"]
    assert all(set(e) == ENTRY_KEYS and e["given_at"] and e["at"] for e in rec["rulings"])
    assert "CANARY-RULING" not in json.dumps(rec)
    code, doc, err = cli(repo, None, "outcome", "show", "demo", catalog=cat)
    assert code == 0, err


def test_a_revoked_ruling_stays_listed(repo: Path) -> None:  # RCW-AC9
    cat = Catalog(specs={"demo": with_outcome_spec()})
    ex = paused_twice(repo, cat, "R-2")
    rec = finish(repo, cat, "R-2", ex, "--revoke-ruling", "r1")
    assert rec["verdict"] == "met" and [e["id"] for e in rec["rulings"]] == ["r1"]
    assert set(rec["rulings"][0]) == ENTRY_KEYS


def test_a_run_with_no_ruling_has_no_key_and_is_read(repo: Path) -> None:  # RCW-AC10, RCW-AC11
    cat = Catalog(specs={"demo": with_outcome_spec()})
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(MET2), judge(MET), judge(MET, sid="o")])
    code, _, err = cli(repo, ex, "run", "demo", "notes", "--task-id", "R-3", catalog=cat)
    assert code == 0, err
    rec = outcome_of(repo, "R-3")
    assert rec["verdict"] == "met" and "rulings" not in rec
    code, _, err = cli(repo, None, "outcome", "show", "demo", catalog=cat)
    assert code == 0, err


def stats_row(task: str) -> dict[str, Any]:
    found, _ = rows.read_rows(sorted((home_path() / "stats").glob("*.jsonl")))
    return [r for r in found if r.get("kind") == "run" and r.get("thread_id") == f"demo/{task}"][-1]


def test_the_run_row_counts_the_rulings(repo: Path) -> None:  # RCW-AC12, RCW-AC13, RCW-AC14, AC 3
    cat = Catalog(specs={"demo": with_outcome_spec()})
    ex = paused_twice(repo, cat, "R-5")
    rec = finish(repo, cat, "R-5", ex, "--ruling", "--feedback", "second " + RULE, "--as-agent", "--reason", "plan")
    row = stats_row("R-5")
    segment = [r for r in ledger(repo) if r["kind"] == "run_segment" and r["thread_id"] == "demo/R-5"][-1]
    assert row["rulings_given"] == len(rec["rulings"]) == 2 and type(row["rulings_given"]) is int
    assert "rulings_given" not in segment or segment["rulings_given"] == 2
    assert "CANARY-RULING" not in json.dumps(rec) + json.dumps(row) + json.dumps(segment)
    # a run with none: no field, never 0
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(MET2), judge(MET), judge(MET, sid="o")])
    code, _, err = cli(repo, ex, "run", "demo", "notes", "--task-id", "R-6", catalog=cat)
    assert code == 0, err
    assert "rulings_given" not in stats_row("R-6")
    code, doc, err = cli(repo, None, "stats", "--by", "ticket", catalog=cat)  # rows with and without a count are read
    assert code == 0, err
    assert "CANARY-RULING" not in json.dumps(doc)


def test_a_rerun_keeps_or_drops_the_rulings(repo: Path) -> None:  # RCW-AC9, RCW-AC11
    cat = Catalog(specs={"demo": with_outcome_spec()})
    ex = paused_twice(repo, cat, "R-4")
    finish(repo, cat, "R-4", ex)
    ex = standin("claude", steps=[REVIEW], judges=[judge(MET), judge(MET, sid="o")])
    code, _, err = cli(repo, ex, "rerun", "demo", "R-4", "--from", "review", catalog=cat)
    assert code == 0, err
    assert [e["id"] for e in outcome_of(repo, "R-4~r1")["rulings"]] == ["r1"]
    ex = standin("claude", steps=[REVIEW], judges=[judge(MET), judge(MET, sid="o")])
    code, _, err = cli(repo, ex, "rerun", "demo", "R-4", "--from", "review", "--drop-rulings", catalog=cat)
    assert code == 0, err
    assert "rulings" not in outcome_of(repo, "R-4~r2")
