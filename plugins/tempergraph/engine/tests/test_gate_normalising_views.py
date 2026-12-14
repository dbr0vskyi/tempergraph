"""The check preview reports a normalising step's repairs and refusals and changes nothing (NRM-B11, NRM-B12, NRM-AC9)."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

from tempergraph.api import CheckFinding, CheckResult, Gate, Normalise
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.observe import report as rep
from tempergraph.observe.detail import detail
from tempergraph.run import checks as checkmod
from tempergraph.run import selfcheck
from tempergraph.run.log import RunLog
from tempergraph.store.layout import run_dir, state_root_path

from .conftest import hash_tree
from .fixtures.workflows import two_step
from .test_cli import cli
from .test_run import DRAFT, REVIEW, go, judge

STATE = "state"


def ok_check(ctx: Any) -> CheckResult:
    return CheckResult(result="PASS", findings=[CheckFinding(status="pass", message="fine")])


def strip_ends(text: str) -> str:
    return "\n".join(line.rstrip() for line in text.split("\n"))


def strip_and_drop(text: str) -> str:
    lines = [line.rstrip() for line in text.split("\n")]
    del lines[1]
    return "\n".join(lines)


def lines_of(text: str) -> Any:
    return [line.rstrip() for line in text.split("\n")]


def _ticket(tmp_path: Path, repair: Any, artifacts: dict[str, Any]) -> tuple[Path, str]:
    root = tmp_path / STATE
    gate = Gate(check=ok_check, normalise=[Normalise(name="trim", artifact="doc", repair=repair, extract=lines_of)])
    ctx = checkmod.CheckContext(unit="draft", workdir=tmp_path, request={}, attempt=2, artifacts=artifacts)
    ticket = selfcheck.issue(root, gate, ctx, thread="demo/S-1", limit=3)
    return root, ticket


def _state(root: Path) -> dict[str, str]:
    return {k: v for k, v in hash_tree(root).items() if "tickets/" not in k}


def _preview(root: Path, ticket: str) -> str:
    out = io.StringIO()
    assert selfcheck.run(root, ticket, out) == 0
    return out.getvalue()


def test_nrm_ac9_a_retry_preview_prints_one_line_for_a_repair_and_changes_nothing(tmp_path: Path) -> None:
    # NRM-AC9; AC 5 (the preview reports what would be repaired and changes nothing)
    f = tmp_path / "doc.md"
    f.write_bytes(b"a\nb\nc\nd  \ne  \nf\n")
    root, ticket = _ticket(tmp_path, strip_ends, {"draft": {"doc": "doc.md"}})
    before_state, before_bytes = _state(root), f.read_bytes()
    text = _preview(root, ticket)
    assert "  pass | - | - | fine" in text  # the check's own findings stay
    assert text.count("repair") == text.count("repair: trim | doc | place 4 | count 2") == 1
    assert text.index("fine") < text.index("repair: trim")
    again = _preview(root, ticket)
    assert again.count("repair: trim | doc | place 4 | count 2") == 1  # the file is as it was, so the same line
    assert f.read_bytes() == before_bytes and _state(root) == before_state
    assert not list(tmp_path.rglob("run.jsonl")) and not list(tmp_path.glob(".repair-*"))


def test_nrm_ac9_a_first_attempt_with_no_file_artifact_prints_no_repair_line(tmp_path: Path) -> None:
    root, ticket = _ticket(tmp_path, strip_ends, {})
    assert "repair" not in _preview(root, ticket)


def _repair(log: RunLog, kind: str, outcome: str, count: int = 0, attempt: int = 1, reason: str | None = None) -> None:
    log.write("repair", unit="draft", item=None, attempt=attempt, artifact="notes", kind=kind, outcome=outcome,
              reason=reason, error=None, place=1, count=count)


def _thread(repo: Path, task: str, write: Any) -> dict[str, Any]:
    """The detail of a thread of a real run whose log is then replaced by one holding `write`'s records."""
    assert go(repo, standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()]), task=task).exit_code \
        is ExitCode.FINISHED
    root = state_root_path(repo)
    path = run_dir(root, "demo", task) / "run.jsonl"
    path.unlink()
    log = RunLog(path)
    log.write("unit_entered", unit="draft", visit=1, entered_from="start")
    write(log)
    doc = detail(root, two_step(), f"demo/{task}")
    assert doc is not None
    return doc


def test_nrm_ac10_the_detail_document_counts_repaired_lines_and_refusals_per_kind(repo: Path) -> None:
    # NRM-AC10
    def write(log: RunLog) -> None:
        _repair(log, "a", "repaired", 3, attempt=1)
        _repair(log, "a", "repaired", 2, attempt=2)
        _repair(log, "a", "refused", 0, attempt=2, reason="meaning")
        _repair(log, "b", "repaired", 4, attempt=2)

    doc = _thread(repo, "T-1", write)
    assert doc["repairs"] == {"a": {"repaired": 5, "refused": 1}, "b": {"repaired": 4, "refused": 0}}


def test_nrm_ac10_a_thread_with_no_repair_record_holds_no_repairs(repo: Path) -> None:
    # NRM-AC10
    assert "repairs" not in _thread(repo, "T-1", lambda log: None)
    fresh = go(repo, standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()]), task="T-2")
    assert fresh.exit_code is ExitCode.FINISHED
    doc = detail(state_root_path(repo), two_step(), "demo/T-2")
    assert doc is not None and "repairs" not in doc


def _log_thread(repo: Path, task: str, write: Any) -> None:
    log = RunLog(run_dir(state_root_path(repo), "demo", task) / "run.jsonl")
    log.write("run_started", workflow_version="1")
    write(log)


def test_nrm_ac11_report_shows_the_period_and_each_thread_per_kind(repo: Path) -> None:
    # NRM-AC11
    def first(log: RunLog) -> None:
        _repair(log, "a", "repaired", 5)

    def second(log: RunLog) -> None:
        _repair(log, "a", "repaired", 2)
        _repair(log, "a", "refused", 0, reason="meaning")

    _log_thread(repo, "T-1", first)
    _log_thread(repo, "T-2", second)
    _log_thread(repo, "T-3", lambda log: None)
    root = state_root_path(repo)
    doc = rep.report(root, None)["repairs"]
    assert doc["period"] == {"a": {"repaired": 7, "refused": 1}}
    assert doc["threads"] == {"demo/T-1": {"a": {"repaired": 5, "refused": 0}},
                              "demo/T-2": {"a": {"repaired": 2, "refused": 1}}}
    code, text, _ = cli(repo, None, "report", "all", "--json")
    assert code == 0 and (json.loads(text) if isinstance(text, str) else text)["repairs"] == doc
    code, text, _ = cli(repo, None, "report", "all")
    assert code == 0 and "repairs: a repaired 7 refused 1" in text
    assert "demo/T-1: a repaired 5 refused 0" in text and "demo/T-2: a repaired 2 refused 1" in text


def test_nrm_ac11_a_period_with_no_repair_record_shows_no_repair_figure(repo: Path) -> None:
    # NRM-AC11
    _log_thread(repo, "T-1", lambda log: None)
    assert "repairs" not in rep.report(state_root_path(repo), None)
    code, text, _ = cli(repo, None, "report", "all")
    assert code == 0 and "repair" not in text


def test_nrm_ac9_a_refusal_line_names_the_reason(tmp_path: Path) -> None:
    f = tmp_path / "doc.md"
    f.write_bytes(b"a\nb  \nc\n")
    root, ticket = _ticket(tmp_path, strip_and_drop, {"draft": {"doc": "doc.md"}})
    before_state = _state(root)
    text = _preview(root, ticket)
    assert "repair refused (meaning): trim | doc | place 2 | count 1" in text
    assert f.read_bytes() == b"a\nb  \nc\n" and _state(root) == before_state
