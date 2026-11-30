"""`status --json` rows carry the finalizer's result when a person still has steps to take (DUR-B11, DUR-AC7; task AC 8).
Every thread here is a real fixture run through `go`; the rows are read with `status` and nothing is written by hand."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.contracts import SettingDecl
from tempergraph.durability.status import status
from tempergraph.executors.standins import standin
from tempergraph.run.finalize import FinalizerResult
from tempergraph.store.layout import state_root_path

from .conftest import hash_tree
from .test_finalizer_outcomes import PR, happy, raises, skips, skips_quietly, spec_with
from .test_run import DRAFT, REVIEW, go, judge, records, verdict_block


def opens(ctx: Any) -> FinalizerResult:
    return FinalizerResult(outcome="opened", reason="published", url=PR)


FIELDS = ("thread_id", "workflow", "state", "alive", "pending_gates", "log_path", "exit_code")


def test_dur_ac7_status_rows_carry_the_finalizer_only_when_steps_remain(repo: Path) -> None:
    # DUR-AC7, DUR-B11, task AC 8
    fns = {"M-1": skips, "E-1": raises, "P-1": opens, "Q-1": skips_quietly}
    specs = {}
    for task, fn in fns.items():
        specs[task] = spec_with(fn)
        out = go(repo, happy(), specs[task], task=task)
        assert out.exit_code is ExitCode.FINISHED, out.message

    root = state_root_path(repo)
    before = hash_tree(root)
    rows = {r["thread_id"]: r for r in status(root, {"demo": specs["M-1"]})["threads"]}
    assert hash_tree(root) == before  # status read the state root and left it unchanged
    assert set(rows) == {f"demo/{t}" for t in fns}

    def fin(task: str) -> dict[str, Any]:
        got = [r for r in records(repo, task) if r["kind"] == "finalize"]
        assert len(got) == 1
        return got[0]

    manual = rows["demo/M-1"]["finalizer"]
    rec = fin("M-1")
    assert manual == {"outcome": rec["outcome"], "reason": rec["reason"], "manual_steps": rec["manual_steps"]}
    assert manual["manual_steps"] == ["add a remote", "push the branch"]

    raised = rows["demo/E-1"]["finalizer"]
    assert raised["outcome"] == "error" and raised["manual_steps"] == []

    assert "finalizer" not in rows["demo/P-1"] and "finalizer" not in rows["demo/Q-1"]
    assert fin("P-1")["outcome"] == "opened" and fin("Q-1")["outcome"] == "skipped"

    for row in rows.values():
        for key in FIELDS:
            assert key in row, (row["thread_id"], key)
        assert row["workflow"] == "demo" and row["exit_code"] == 0


LEVELS = SettingDecl(kind="choice", default="alpha", choices=("alpha", "beta"), meaning="A level of the fixture")


def delivery_spec(fn: Any, *, declared: bool = True) -> Any:
    return spec_with(fn, **({"settings": {"delivery": LEVELS}} if declared else {}))


def one_row(repo: Path, spec: Any, task: str) -> dict[str, Any]:
    root = state_root_path(repo)
    before = hash_tree(root)
    rows = status(root, {"demo": spec})["threads"]
    assert hash_tree(root) == before  # status wrote nothing
    return next(r for r in rows if r["thread_id"] == f"demo/{task}")


def test_dur_ac19_a_paused_run_shows_its_level_and_no_outcome(repo: Path) -> None:  # DUR-AC19, DUR-B19, AC 11
    spec = delivery_spec(opens)
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(verdict_block("UNVERIFIABLE"))])
    assert go(repo, ex, spec, task="D-1").exit_code is ExitCode.PAUSED
    row = one_row(repo, spec, "D-1")
    assert row["state"] == "paused" and row["delivery"] == {"level": "alpha"}

    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(verdict_block("UNVERIFIABLE"))])
    assert go(repo, ex, spec, task="D-2", flags={"settings.delivery": "beta"}).exit_code is ExitCode.PAUSED
    assert one_row(repo, spec, "D-2")["delivery"] == {"level": "beta"}


def test_dur_ac19_a_finished_run_shows_level_outcome_and_reason(repo: Path) -> None:  # DUR-AC19, DUR-B19, AC 11
    for task, fn, outcome, reason in (("F-1", opens, "opened", "published"), ("F-2", skips, "skipped", "no origin"),
                                      ("F-3", raises, "error", None)):
        out = go(repo, happy(), delivery_spec(fn), task=task, flags={"settings.delivery": "beta"})
        assert out.exit_code is ExitCode.FINISHED, out.message
        d = one_row(repo, delivery_spec(fn), task)["delivery"]
        assert d["level"] == "beta" and d["outcome"] == outcome and "reason" in d
        if reason:
            assert d["reason"] == reason
    assert "finalizer" not in one_row(repo, delivery_spec(opens), "F-1")


def test_dur_ac19_a_workflow_without_the_setting_shows_no_delivery(repo: Path) -> None:  # DUR-AC19, DUR-B20, AC 11
    assert go(repo, happy(), delivery_spec(opens, declared=False), task="N-1").exit_code is ExitCode.FINISHED
    assert "delivery" not in one_row(repo, delivery_spec(opens, declared=False), "N-1")


def test_dur_ac20_finalizer_keeps_its_rule_beside_delivery(repo: Path) -> None:  # DUR-AC20, DUR-B20, AC 11
    cases = {"A-1": (skips, True), "A-2": (raises, True), "A-3": (opens, False), "A-4": (skips_quietly, False)}
    for task, (fn, _) in cases.items():
        assert go(repo, happy(), delivery_spec(fn), task=task).exit_code is ExitCode.FINISHED
    for task, (fn, has_finalizer) in cases.items():
        row = one_row(repo, delivery_spec(fn), task)
        assert ("finalizer" in row) is has_finalizer, task
        assert row["delivery"]["level"] == "alpha" and row["delivery"]["outcome"] and "reason" in row["delivery"]
