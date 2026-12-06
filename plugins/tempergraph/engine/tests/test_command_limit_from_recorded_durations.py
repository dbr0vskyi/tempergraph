"""A gate's command is given seconds that follow its recorded durations (CLRD-B1 to CLRD-B10; ADR
`a-gate-limit-follows-the-recorded-durations-of-its-commands`). Engine fixtures with limits of seconds only."""

from __future__ import annotations

from pathlib import Path

from tempergraph.contracts import CallableRef, Criterion, GateSpec
from tempergraph.run import check_worker
from tempergraph.run import checks as checkmod

from .conftest import hash_tree
from .test_cli import cli, happy


def test_clrd_ac3_run_check_refuses_a_ceiling_outside_one_to_four_before_spend(repo: Path) -> None:  # CLRD-AC3 (CLRD-B3)
    before = hash_tree(repo)
    for value in ("0.5", "5"):
        code, doc, err = cli(repo, happy(), "run", "demo", "notes", "--check",
                             "--set", f"run.check_timeout_ceiling={value}")
        assert code == 2 and doc["status"] == "error", (value, err)
        assert any(r["code"] == "setting_value" for r in doc["refusals"]), (value, doc)
    assert hash_tree(repo) == before  # no thread folder, no session started


def test_clrd_ac3_run_refuses_a_ceiling_outside_one_to_four_before_spend(repo: Path) -> None:  # CLRD-AC3 (CLRD-B3)
    before = hash_tree(repo)
    for value in ("0.5", "5"):
        code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", "C-1",
                           "--set", f"run.check_timeout_ceiling={value}")
        assert code == 2 and "from 1 to 4" in err, (value, err)  # the range message of `setting_value`
    assert hash_tree(repo) == before  # no thread folder, no session started


def test_clrd_ac3_resume_refuses_a_ceiling_outside_one_to_four_before_spend(repo: Path) -> None:  # CLRD-AC3 (CLRD-B3)
    from tempergraph.executors.standins import standin

    from .test_run import DRAFT, REVIEW, judge, verdict_block

    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    code, _, _ = cli(repo, ex, "run", "demo", "notes", "--task-id", "C-2")
    assert code == 3
    ex.steps, ex.judges = [REVIEW], [judge()]
    before = hash_tree(repo)
    for value in ("0.5", "5"):
        code, _, err = cli(repo, ex, "resume", "demo", "C-2", "--decision", "proceed",
                           "--set", f"run.check_timeout_ceiling={value}")
        assert code == 2 and "from 1 to 4" in err, (value, err)  # the range message of `setting_value`
    assert hash_tree(repo) == before  # the paused thread is untouched


def test_clrd_ac3_run_check_accepts_the_bounds_one_and_four(repo: Path) -> None:  # CLRD-AC3 (CLRD-B3)
    for value in ("1", "4"):
        code, doc, err = cli(repo, happy(), "run", "demo", "notes", "--check",
                             "--set", f"run.check_timeout_ceiling={value}")
        assert code == 0 and not doc.get("refusals"), (value, err, doc)


def _gate(limit: int) -> GateSpec:
    return GateSpec(criteria=(Criterion(text="-"),), check=CallableRef(module="fixture", qualname="check"),
                    check_timeout_s=limit)


def test_clrd_ac3_the_context_document_carries_the_ceiling() -> None:  # CLRD-AC3 (CLRD-B3)
    ctx = checkmod.CheckContext(unit="gate", workdir=Path("/tmp"), request={}, ceiling=3.0)
    doc = check_worker.context_doc(_gate(60), ctx)
    assert doc["context"]["ceiling"] == 3.0
    back = check_worker._context_from(doc)
    assert back.ceiling == 3.0


def test_clrd_ac3_a_document_without_a_ceiling_reads_two() -> None:  # CLRD-AC3 (CLRD-B3)
    ctx = checkmod.CheckContext(unit="gate", workdir=Path("/tmp"), request={})
    doc = check_worker.context_doc(_gate(60), ctx)
    assert doc["context"]["ceiling"] == 2.0
    del doc["context"]["ceiling"]  # a document of an older engine
    assert check_worker._context_from(doc).ceiling == 2.0
