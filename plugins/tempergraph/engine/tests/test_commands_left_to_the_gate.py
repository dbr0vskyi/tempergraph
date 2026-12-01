"""A check preview leaves a command that cannot finish to the gate (LTG-B1 to LTG-B7); phase 1: the marker fields and
the share reaching the check worker."""
from __future__ import annotations

from pathlib import Path

from tempergraph.contracts import GateSpec
from tempergraph.api import callable_ref
from tempergraph.run.check_worker import _context_from, context_doc
from tempergraph.run.checks import CheckContext, command_run_from
from tempergraph.run.commands import CommandRun


def _gate() -> GateSpec:
    return GateSpec(check=callable_ref(command_run_from))


def test_ltg_ac1_a_left_run_goes_through_its_json_form_and_back(tmp_path: Path) -> None:  # LTG-AC1 (LTG-B1, LTG-B5), AC 1
    run = CommandRun(argv=("sleep", "9"), not_started=True, left_to_gate=True, recorded_s=40.0, prefix="sleep",
                     cwd="sub", limit_s=12.5)
    doc = run.to_json()
    assert doc["left_to_gate"] is True and doc["recorded_s"] == 40.0
    back = command_run_from(doc)
    assert back.left_to_gate is True and back.recorded_s == 40.0 and back.not_started
    assert back.prefix == "sleep" and back.cwd == "sub" and back.limit_s == 12.5


def test_ltg_ac1_a_run_of_an_older_document_is_not_left(tmp_path: Path) -> None:  # LTG-AC1 (LTG-B1), AC 1
    back = command_run_from({"argv": ["sleep", "1"], "finished": True, "exit_code": 0})
    assert back.left_to_gate is False and back.recorded_s is None


def test_ltg_ac4_the_share_reaches_the_worker_context(tmp_path: Path) -> None:  # LTG-AC4 (LTG-B4), AC 3
    ctx = CheckContext(unit="draft", workdir=tmp_path, request={}, defer_share=0.5)
    doc = context_doc(_gate(), ctx)
    assert doc["context"]["defer_share"] == 0.5
    assert _context_from(doc).defer_share == 0.5
    del doc["context"]["defer_share"]
    assert _context_from(doc).defer_share == 0.8
