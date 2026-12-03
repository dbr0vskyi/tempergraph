"""The form of the hold on the loop's filing for this workflow: the package declares a dry run (`loop_dry_run` true,
engine spec loop-filing-state, LFS-B1, LFS-B5) and no autonomy level, so a final exit of a thread records what it would
have filed and files nothing, `--no-dry-run` files for one thread, and the operator's hold at `record` still holds
everything. Each case is a fixture run of the package as committed through the engine's CLI, with stand-in sessions
and a code host that lives in memory: nothing here reaches a real code host."""

from __future__ import annotations

import importlib
import io
import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest
from tempergraph import detach
from tempergraph.catalog import Catalog
from tempergraph.cli.main import main
from tempergraph.constants import ExitCode
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import child
from tempergraph.improve import proposals as prp
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.record import findings_path
from tempergraph.package.loader import load_package
from tempergraph.run.runner import RunSettings

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
KEY = "run.loop_dry_run"


def _load(name: str) -> Any:
    here = str(ROOT / "tests")
    if here not in sys.path:
        sys.path.insert(0, here)  # the engine imports the module's check functions by name
    return importlib.import_module(name)


phc = _load("test_phase_coding")


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A user folder of the test's own, a loop child that only this test starts, and no hold from the caller."""
    folder = tmp_path / "home" / ".tempergraph"
    monkeypatch.setenv("TEMPERGRAPH_HOME", str(folder))
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "detached")
    monkeypatch.delenv("TEMPERGRAPH_AUTONOMY", raising=False)
    monkeypatch.setattr(detach, "start", lambda *a, **k: True)  # the child is started by `_drained` below
    return folder


def _cli(repo: Path, stand: Any, *argv: str) -> tuple[int, Any, str]:
    registry = Registry()
    if stand is not None:
        registry.register(stand)
    out, err = io.StringIO(), io.StringIO()
    code = main(list(argv), catalog=Catalog(specs={SPEC.name: phc._spec()}), registry=registry, cwd=repo, out=out,
                err=err, run_settings=lambda **kw: RunSettings(sleep=lambda s: None, **kw), signals=({}, True))
    text = out.getvalue()
    try:
        return code, (json.loads(text) if text.strip() else None), err.getvalue()
    except ValueError:
        return code, text, err.getvalue()


def _judge(req: Any) -> Any:
    """The loop's judge: every finding it is shown is the workflow's own, with a high confidence."""
    fps = [ln.split("`")[1] for ln in req.prompt.splitlines() if ln.startswith("- `") and "cause" in ln]
    rows = [{"fingerprint": fp, "attributed": True, "confidence": 0.9} for fp in fps]
    return answer("```json\n" + json.dumps({"findings": rows}) + "\n```", session_id="loop")


def _name_a_failing_thing(repo: Path, task: str) -> None:
    """The loop files a finding only when it names a unit and a failing thing (FFD-B17): the thread's findings hold a
    failed id, the way a check finding that names the criterion it failed does."""
    path = findings_path(repo / ".tempergraph", SPEC.name, task)
    doc = json.loads(path.read_text(encoding="utf-8"))
    for f in doc["findings"]:
        f["failed"] = ["c-fixture"]
    path.write_text(json.dumps(doc), encoding="utf-8")


def _exit(repo: Path, task: str, *argv: str) -> tuple[dict[str, Any], dict[str, Any], MemoryCodeHost]:
    """One thread run to its final exit, with a phase whose first attempt fails its gate (a finding for the loop):
    the ticket as the exit wrote it, the loop child's result and the code host after the child ended."""
    stand = phc.Stand(phases=1, fail={"p1": 1})
    code, _, err = _cli(repo, stand, "run", SPEC.name, "x", "--task-id", task, "--set", "code_mode.arm=phases",
                        "--json", *argv)
    assert code == ExitCode.FINISHED, err
    (path,) = sorted(child.tickets_dir(Path(os.environ["TEMPERGRAPH_HOME"])).glob("*.json"))
    doc = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**doc, "review": "off"}), encoding="utf-8")
    _name_a_failing_thing(repo, task)
    host = MemoryCodeHost()
    registry = Registry()
    registry.register(standin("claude", judges=[_judge]))
    (out,) = child.drain(registry=registry, host=lambda: host)
    return doc, out, host


def _ops(out: dict[str, Any]) -> list[str]:
    return [r["op"] for r in out["results"]]


def _summary(repo: Path, task: str) -> dict[str, Any]:
    lines = child.loop_log(repo / ".tempergraph", SPEC.name, task).read_text(encoding="utf-8").splitlines()
    found = [r for r in map(json.loads, lines) if r.get("kind") == "loop_summary"]
    assert found
    return dict(found[-1])


def _status(repo: Path, task: str) -> dict[str, Any]:
    code, doc, err = _cli(repo, None, "status", f"{SPEC.name}/{task}", "--json")
    assert code == 0, err
    (row,) = [r for r in doc["threads"] if r["thread_id"] == f"{SPEC.name}/{task}"]
    return dict(row)


def _files_nothing(out: dict[str, Any], host: MemoryCodeHost) -> bool:
    return not host.issues and not host.comments and not {"filed", "commented"} & set(_ops(out))


def test_the_package_declares_the_dry_run_and_no_autonomy_level() -> None:
    # LFS-B1: the declaration is the workflow's own default of `run.loop_dry_run`
    manifest = json.loads((ROOT / "tempergraph.json").read_text(encoding="utf-8"))
    assert "autonomy" not in (manifest.get("improvement") or {})
    assert SPEC.loop_dry_run is True
    assert prp.autonomy(SPEC) == "file"  # the level is the default: the dry run is what holds the filing
    assert phc._spec().loop_dry_run is True and phc._spec().package_root == SPEC.package_root


def test_config_show_names_the_workflow_as_the_layer_of_the_dry_run(repo: Path, home: Path) -> None:
    # LFS-B1
    code, doc, err = _cli(repo, None, "config", "show", SPEC.name)
    assert code == 0, err
    (row,) = [r for r in doc["rows"] if r["key"] == KEY]
    assert row["value"] is True and row["layer"] == "workflow:default"


@pytest.mark.parametrize("argv", [(), ("--dry-run",)], ids=["no-argument", "dry-run"])
def test_a_final_exit_files_nothing_and_records_what_it_would_file(
        repo: Path, home: Path, argv: tuple[str, ...]) -> None:
    # LFS-B5, LFS-B7: no create and no comment; `would_file` with a title; the two words of the exit
    doc, out, host = _exit(repo, "H-1", *argv)
    source = "argument" if argv else "workflow"
    assert doc["dry_run"] is True and doc["autonomy"] == "file"
    assert (doc["filing"], doc["filing_source"]) == ("dry_run", source)
    assert _files_nothing(out, host)
    would = [r for r in out["results"] if r["op"] == "would_file"]
    assert would and all(r["title"] for r in would)
    lines = child.loop_log(repo / ".tempergraph", SPEC.name, "H-1").read_text(encoding="utf-8").splitlines()
    recorded = [r for r in map(json.loads, lines) if r.get("kind") == "loop_result" and r.get("op") == "would_file"]
    assert len(recorded) == len(would)
    summary = _summary(repo, "H-1")
    assert (summary["filing"], summary["filing_source"]) == ("dry_run", source) and not summary.get("filed")
    row = _status(repo, "H-1")
    assert (row["filing"], row["filing_source"]) == ("dry_run", source)


def test_only_an_explicit_no_dry_run_files(repo: Path, home: Path) -> None:
    # LFS-B5: the argument overrides the declared dry run for that thread
    doc, out, host = _exit(repo, "H-2", "--no-dry-run")
    assert doc["dry_run"] is False and (doc["filing"], doc["filing_source"]) == ("file", "argument")
    assert "filed" in _ops(out) and host.issues and "would_file" not in _ops(out)
    summary = _summary(repo, "H-2")
    assert (summary["filing"], summary["filing_source"]) == ("file", "argument")


@pytest.mark.parametrize("how", ["variable", "setting"])
@pytest.mark.parametrize("argv", [(), ("--no-dry-run",)], ids=["no-argument", "no-dry-run"])
def test_the_operators_hold_at_record_still_holds_everything(
        repo: Path, home: Path, monkeypatch: pytest.MonkeyPatch, how: str, argv: tuple[str, ...]) -> None:
    # LFS-B6: `TEMPERGRAPH_AUTONOMY=record` and `loop_autonomy` `record` win over the declaration and the argument
    if how == "variable":
        monkeypatch.setenv("TEMPERGRAPH_AUTONOMY", "record")
    else:
        (home / "config").mkdir(parents=True)
        (home / "config" / "settings.json").write_text(json.dumps(
            {"schema_version": 1, "defaults": {"run.loop_autonomy": "record"}}), encoding="utf-8")
    doc, out, host = _exit(repo, "H-3", *argv)
    assert doc["autonomy"] == "record" and (doc["filing"], doc["filing_source"]) == ("held", "machine_hold")
    assert _files_nothing(out, host) and "would_file" not in _ops(out)
    assert {r["reason"] for r in out["results"]} == {"autonomy_record"}
    summary = _summary(repo, "H-3")
    assert (summary["filing"], summary["filing_source"]) == ("held", "machine_hold")


repo = phc.repo
