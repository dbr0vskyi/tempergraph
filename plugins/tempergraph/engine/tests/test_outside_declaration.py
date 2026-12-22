"""A repository declares an outside source per command prefix and a run setting switches it on (OCR-B1, OCR-B2)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Gate, Judge, Routing, Step, Workflow, callable_ref
from tempergraph.constants import ExitCode
from tempergraph.contracts import CallableRef, CheckResult, Criterion, GateSpec
from tempergraph.executors.standins import standin
from tempergraph.run import check_worker
from tempergraph.run import checks as checkmod
from tempergraph.run.commands import outside_source
from tempergraph.run.runner import start
from tempergraph.settings import CATALOG

from .conftest import hash_tree
from .fixtures.workflows import crit, named
from .test_cli import cli, happy
from .test_gate_back import A_DONE
from .test_run import NO_SLEEP, judge, records, registry


def _declare(root: Path, entries: Any, version: int = 1) -> None:
    (root / "tempergraph.commands.json").write_text(
        json.dumps({"schema_version": version, "outside_sources": entries}), encoding="utf-8")


def _entry(**kw: Any) -> dict[str, Any]:
    return {"prefix": "make test", "command": "make outside", "name": "elsewhere", "bound_s": 600, **kw}


def test_ocr_ac1_the_longest_matching_prefix_is_the_source(tmp_path: Path) -> None:  # OCR-AC1 (OCR-B1)
    _declare(tmp_path, [_entry(), _entry(prefix="make test unit", name="narrow", command="make outside unit")])
    got = outside_source(tmp_path, ("make", "test"))
    assert got is not None and got.name == "elsewhere" and got.command == "make outside"
    assert got.prefix == "make test" and got.bound_s == 600
    assert outside_source(tmp_path, ("make", "test", "other")).name == "elsewhere"  # type: ignore[union-attr]
    assert outside_source(tmp_path, ("make", "test", "unit")).name == "narrow"  # type: ignore[union-attr]
    assert outside_source(tmp_path, ("make", "testing")) is None
    assert outside_source(tmp_path, ("make",)) is None


@pytest.mark.parametrize("bad", [
    _entry(bound_s=0), _entry(bound_s="600"), _entry(bound_s=True), _entry(bound_s=86_401), _entry(name="Elsewhere"),
    _entry(name="else where"), _entry(name=""), _entry(name="x" * 41), _entry(command="make outside; rm x"),
    _entry(prefix="make ../x"), _entry(prefix=""), _entry(command=7)])
def test_ocr_ac1_an_entry_that_is_not_a_source_declares_none(tmp_path: Path, bad: dict[str, Any]) -> None:
    # OCR-AC1 (OCR-B1)
    _declare(tmp_path, [bad])
    assert outside_source(tmp_path, ("make", "test")) is None


def test_oso_ac5_an_absolute_first_word_is_a_declared_command(tmp_path: Path) -> None:  # OSO-AC5 (OSO-B5)
    _declare(tmp_path, [_entry(command="/opt/outside/ask-source")])
    got = outside_source(tmp_path, ("make", "test"))
    assert got is not None and got.command == "/opt/outside/ask-source"
    for bad in ("/opt/../bin/x", "make /opt/x", "/opt/x; rm y"):
        _declare(tmp_path, [_entry(command=bad)])
        assert outside_source(tmp_path, ("make", "test")) is None, bad


def test_ocr_ac1_an_entry_without_a_command_declares_none(tmp_path: Path) -> None:  # OCR-AC1 (OCR-B1)
    entry = _entry()
    del entry["command"]
    _declare(tmp_path, [entry])
    assert outside_source(tmp_path, ("make", "test")) is None


def test_ocr_ac1_a_file_that_cannot_be_read_as_a_declaration_declares_none(tmp_path: Path) -> None:
    # OCR-AC1 (OCR-B1)
    assert outside_source(tmp_path, ("make", "test")) is None  # no file
    _declare(tmp_path, [_entry()], version=2)
    assert outside_source(tmp_path, ("make", "test")) is None
    (tmp_path / "tempergraph.commands.json").write_text("not json", encoding="utf-8")
    assert outside_source(tmp_path, ("make", "test")) is None
    _declare(tmp_path, {"prefix": "make test"})  # not a list
    assert outside_source(tmp_path, ("make", "test")) is None
    _declare(tmp_path, ["make test", 3, None, _entry(name="ok")])  # bad items are dropped, a good one stays
    assert outside_source(tmp_path, ("make", "test")).name == "ok"  # type: ignore[union-attr]


def test_ocr_ac1_outside_results_is_a_run_setting_off_by_default() -> None:  # OCR-AC1 (OCR-B2)
    entry = CATALOG["outside_results"]
    assert entry.default is False and "run" in entry.scopes
    assert entry.check(True) is True and entry.check(False) is False


def test_ocr_ac1_the_flag_layer_accepts_true_and_refuses_a_non_boolean(repo: Path) -> None:  # OCR-AC1 (OCR-B2)
    code, doc, err = cli(repo, happy(), "run", "demo", "notes", "--check", "--set", "run.outside_results=true")
    assert code == 0 and not doc.get("refusals"), (err, doc)
    before = hash_tree(repo)
    code, doc, err = cli(repo, happy(), "run", "demo", "notes", "--check", "--set", "run.outside_results=maybe")
    assert code == 2 and any(r["code"] == "setting_value" for r in doc["refusals"]), (err, doc)
    assert hash_tree(repo) == before


def _gate(limit: int = 60) -> GateSpec:
    return GateSpec(criteria=(Criterion(text="-"),), check=CallableRef(module="fixture", qualname="check"),
                    check_timeout_s=limit)


@pytest.mark.parametrize("value", [True, False])
def test_ocr_ac1_the_setting_crosses_the_check_worker_document(value: bool) -> None:  # OCR-AC1 (OCR-B2)
    ctx = checkmod.CheckContext(unit="gate", workdir=Path("/tmp"), request={}, outside_results=value)
    doc = json.loads(json.dumps(check_worker.context_doc(_gate(), ctx)))
    assert doc["context"]["outside_results"] is value
    assert check_worker._context_from(doc).outside_results is value
    assert checkmod.CheckContext(unit="gate", workdir=Path("/tmp"), request={}).outside_results is False


@pytest.mark.parametrize("folder", [Path("/state/outside/wf/T-1"), None])
def test_osoac9_the_runs_layout_folder_crosses_the_check_worker_document(folder: Path | None) -> None:
    # OSO-AC9 (OSO-B9)
    ctx = checkmod.CheckContext(unit="gate", workdir=Path("/tmp"), request={}, outside_dir=folder)
    doc = json.loads(json.dumps(check_worker.context_doc(_gate(), ctx)))
    assert check_worker._context_from(doc).outside_dir == folder


def report_outside_results(ctx: Any) -> CheckResult:
    """A check that says, in its evidence, the value of the setting the engine handed it."""
    return CheckResult(result="PASS", evidence=f"outside_results={ctx.outside_results}")


def _flow() -> Any:
    units = {"a": Step(prompt="Do {request}", tools=["read"], gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")])),
             "b": Step(prompt="Then {request}", tools=["read"],
                       gate=Gate(check=callable_ref(report_outside_results), judge=Judge(stance="V."),
                                 criteria=[crit("c-b")], check_timeout_s=60))}
    return named(Workflow(order=["a", "b"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A step whose check reports the setting")))


@pytest.mark.parametrize(("flags", "expected"), [
    ({}, "False"), ({"run.outside_results": True}, "True"), ({"run.outside_results": False}, "False")])
def test_ocr_ac1_the_setting_reaches_the_check_a_run_builds(
        repo: Path, flags: dict[str, Any], expected: str) -> None:  # OCR-AC1 (OCR-B2)
    import dataclasses

    ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    out = start(_flow(), "T-1", {"request": "r"}, repo, registry(ex), dataclasses.replace(NO_SLEEP, flags=flags))
    assert out.exit_code is ExitCode.FINISHED, out.message
    seen = [str(r.get("evidence")) for r in records(repo) if r["kind"] == "check" and r["unit"] == "b"]
    assert seen and all(f"outside_results={expected}" in s for s in seen), seen
