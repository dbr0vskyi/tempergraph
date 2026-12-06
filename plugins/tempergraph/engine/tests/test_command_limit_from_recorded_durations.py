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


# ---- Phase 2: the recorded duration of a command (CLRD-B2; the reader of run.recorded) ----

import json  # noqa: E402
import shutil  # noqa: E402
from collections.abc import Callable  # noqa: E402
from typing import Any  # noqa: E402

import pytest  # noqa: E402

from tempergraph.run import recorded  # noqa: E402

ARGV = ["make", "check"]


def _seed(runs_root: Path, thread: str, duration: float | None, *, argv: list[str] = ARGV, cwd: str | None = None,
          finished: bool = True, outcome: str = "finished", waited: float | None = None,
          overlapped: bool | None = None, at_base: bool = False) -> None:
    """One row of `<runs_root>/<thread>/command_runs.jsonl`, shaped as `checks._store` writes it."""
    run: dict[str, Any] = {"argv": argv, "cwd": cwd, "finished": finished, "outcome": outcome,
                           "duration_s": duration, "at_base": at_base}
    if waited is not None:
        run["waited_s"] = waited
    if overlapped is not None:
        run["overlapped"] = overlapped
    folder = runs_root / thread
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "command_runs.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"key": "k", "at_base": at_base, "run": run}) + "\n")


def test_clrd_ac2_the_longest_finished_run_of_every_thread_counts(tmp_path: Path) -> None:  # CLRD-AC2 (CLRD-B2)
    root = tmp_path / "state" / "runs" / "demo"
    _seed(root, "T-1", 40)
    _seed(root, "T-2", 90)
    _seed(root, "T-2", 300, finished=False, outcome="killed")  # a killed run counts for nothing
    _seed(tmp_path / "state" / "runs" / "other", "O-1", 400)  # another workflow's thread is not read
    assert recorded.recorded_duration(root, ARGV, None) == 90


def test_clrd_ac2_a_run_that_waited_or_overlapped_counts_for_nothing(tmp_path: Path) -> None:  # CLRD-AC2 (CLRD-B2)
    root = tmp_path / "runs" / "demo"
    _seed(root, "T-1", 200, waited=5.0, overlapped=False)
    _seed(root, "T-1", 150, waited=0.0, overlapped=True)
    _seed(root, "T-2", 60, waited=0.0, overlapped=False)
    assert recorded.recorded_duration(root, ARGV, None) == 60


def test_clrd_ac2_a_row_with_neither_fact_counts_and_another_folder_does_not(tmp_path: Path) -> None:  # CLRD-AC2
    root = tmp_path / "runs" / "demo"
    _seed(root, "T-1", 50)  # neither waited_s nor overlapped: counts
    _seed(root, "T-1", 500, cwd="sub")  # the same argument list in another folder: does not
    assert recorded.recorded_duration(root, ARGV, None) == 50


def test_clrd_ac2_a_run_at_the_base_counts_like_one_in_the_workspace(tmp_path: Path) -> None:  # CLRD-AC2 (CLRD-B2)
    root = tmp_path / "runs" / "demo"
    _seed(root, "T-1", 70, at_base=True)
    assert recorded.recorded_duration(root, ARGV, None) == 70


def test_clrd_ac2_no_qualifying_run_gives_none(tmp_path: Path) -> None:  # CLRD-AC2 (CLRD-B2)
    root = tmp_path / "runs" / "demo"
    assert recorded.recorded_duration(root, ARGV, None) is None  # no thread at all
    _seed(root, "T-1", 300, finished=False, outcome="killed")
    _seed(root, "T-1", 80, waited=3.0)
    assert recorded.recorded_duration(root, ARGV, None) is None


def test_clrd_ac2_a_file_that_did_not_change_is_not_parsed_again(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # CLRD-AC2 (CLRD-B2)
    root = tmp_path / "runs" / "demo"
    _seed(root, "T-1", 30)
    parses: list[Path] = []
    real: Callable[[Path], list[dict[str, Any]]] = recorded._read_rows

    def counting(path: Path) -> list[dict[str, Any]]:
        parses.append(path)
        return real(path)

    monkeypatch.setattr(recorded, "_read_rows", counting)
    assert recorded.recorded_duration(root, ARGV, None) == 30
    assert recorded.recorded_duration(root, ARGV, None) == 30
    assert len(parses) == 1  # the second read found the same size and modification time
    _seed(root, "T-1", 45)  # an appended row changes the file: it is read at the next read
    assert recorded.recorded_duration(root, ARGV, None) == 45
    assert len(parses) == 2


def test_clrd_ac2_a_cut_row_an_unreadable_file_and_a_removed_thread_count_for_nothing(tmp_path: Path) -> None:  # CLRD-AC2 (CLRD-B2)
    root = tmp_path / "runs" / "demo"
    _seed(root, "T-1", 25)
    with open(root / "T-1" / "command_runs.jsonl", "a", encoding="utf-8") as fh:
        fh.write('{"key": "k", "run": {"argv": ["make"')  # a half-written last line
    assert recorded.recorded_duration(root, ARGV, None) == 25
    _seed(root, "T-2", 10)
    (root / "T-2" / "command_runs.jsonl").unlink()
    (root / "T-2" / "command_runs.jsonl").mkdir()  # an unreadable file: a folder in its place
    assert recorded.recorded_duration(root, ARGV, None) == 25
    shutil.rmtree(root / "T-2")  # a thread folder removed between two reads
    assert recorded.recorded_duration(root, ARGV, None) == 25


def test_clrd_ac2_the_context_document_carries_the_runs_root(tmp_path: Path) -> None:  # CLRD-AC2 (CLRD-B2)
    runs_root = tmp_path / "runs" / "demo"
    ctx = checkmod.CheckContext(unit="gate", workdir=Path("/tmp"), request={}, runs_root=runs_root)
    doc = check_worker.context_doc(_gate(60), ctx)
    assert doc["context"]["runs_root"] == str(runs_root)
    assert check_worker._context_from(doc).runs_root == runs_root
    del doc["context"]["runs_root"]  # a document of an older engine
    assert check_worker._context_from(doc).runs_root is None
