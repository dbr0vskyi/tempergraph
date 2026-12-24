"""The loop's filing for this workflow: the package declares no dry run and no autonomy level, so filing is the default
(engine spec loop-filing-state, LFS-B2, LFS-B7), the level is `propose` (PRP-AC17), and a final exit of a thread files
its findings in the workflow's `issue_repository`. `--dry-run` holds one thread, a declared `loop_dry_run` holds the workflow, the
operator's hold at `record` holds everything, and `TEMPERGRAPH_LOOP=off` hands nothing to the loop. Each case is a
fixture run of the package as committed through the engine's CLI, with stand-in sessions and a code host that lives in
memory: nothing here reaches a real code host."""

from __future__ import annotations

import dataclasses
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
from tempergraph.improve.loop_text import first_line
from tempergraph.improve.record import findings_path, read_findings, write_findings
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


def _cli(repo: Path, stand: Any, *argv: str, spec: Any = None) -> tuple[int, Any, str]:
    registry = Registry()
    if stand is not None:
        registry.register(stand)
    out, err = io.StringIO(), io.StringIO()
    code = main(list(argv), catalog=Catalog(specs={SPEC.name: spec or phc._spec()}), registry=registry, cwd=repo, out=out,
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


def _second_thread(repo: Path, task: str) -> None:
    """HLF-B1: the loop holds a finding that one run saw; a second thread of the workflow recorded the same
    fingerprints, so the exit's findings pass the hold."""
    root = repo / ".tempergraph"
    other = f"{task}-other"
    lines = [{**f, "thread": f"{SPEC.name}/{other}"} for f in read_findings(root, SPEC.name, task)]
    write_findings(root, SPEC.name, other, f"{SPEC.name}/{other}", lines)


def _exit(repo: Path, task: str, *argv: str, spec: Any = None) -> tuple[dict[str, Any], dict[str, Any],
                                                                      MemoryCodeHost]:
    """One thread run to its final exit, with a phase whose first attempt fails its gate (a finding for the loop):
    the ticket as the exit wrote it, the loop child's result and the code host after the child ended."""
    stand = phc.Stand(phases=1, fail={"p1": 1})
    code, _, err = _cli(repo, stand, "run", SPEC.name, "x", "--task-id", task, "--set", "code_mode.arm=phases",
                        "--json", *argv, spec=spec)
    assert code == ExitCode.FINISHED, err
    (path,) = sorted(child.tickets_dir(Path(os.environ["TEMPERGRAPH_HOME"])).glob("*.json"))
    doc = json.loads(path.read_text(encoding="utf-8"))
    # PRP-AC17: the package root is inside this repository, so a proposer at `propose` would make a git worktree and a
    # branch here; the child drains the ticket at `file` (a ticket at `record` keeps its level)
    held = {"autonomy": "file"} if doc["autonomy"] == "propose" else {}
    path.write_text(json.dumps({**doc, "review": "off", **held}), encoding="utf-8")
    _name_a_failing_thing(repo, task)
    _second_thread(repo, task)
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


def _declared_dry() -> Any:
    """The package's workflow with the definition switch on: `loop_dry_run` declared true (LFS-B1)."""
    return dataclasses.replace(phc._spec(), loop_dry_run=True)


def _would_file(repo: Path, task: str, out: dict[str, Any]) -> None:
    would = [r for r in out["results"] if r["op"] == "would_file"]
    assert would and all(r["title"] for r in would)
    lines = child.loop_log(repo / ".tempergraph", SPEC.name, task).read_text(encoding="utf-8").splitlines()
    recorded = [r for r in map(json.loads, lines) if r.get("kind") == "loop_result" and r.get("op") == "would_file"]
    assert len(recorded) == len(would)


def test_the_package_declares_no_dry_run_and_no_autonomy_level() -> None:
    # LFS-B2, PRP-AC17: nothing in the package holds the filing, so filing is the default and the level is `propose`
    manifest = json.loads((ROOT / "tempergraph.json").read_text(encoding="utf-8"))
    assert "autonomy" not in (manifest.get("improvement") or {})
    assert SPEC.loop_dry_run is None
    assert prp.autonomy(SPEC) == "propose"
    assert SPEC.issue_repository == "dbr0vskyi/tempergraph"
    assert phc._spec().loop_dry_run is None and phc._spec().package_root == SPEC.package_root


def test_config_show_names_no_workflow_layer_for_the_dry_run(repo: Path, home: Path) -> None:
    # LFS-B1: no layer of the package sets `run.loop_dry_run`
    code, doc, err = _cli(repo, None, "config", "show", SPEC.name)
    assert code == 0, err
    rows = [r for r in doc["rows"] if r["key"] == KEY]
    assert all(r["value"] is not True and not str(r["layer"]).startswith("workflow") for r in rows)


def test_a_final_exit_files_by_default_and_shows_the_source(repo: Path, home: Path) -> None:
    # LFS-B2, LFS-B7, HLF-AC1: no argument and no declaration: `filing` is `file` from the source `default`;
    # a second thread recorded the fingerprints, so one issue opens
    doc, out, host = _exit(repo, "H-1")
    assert doc["dry_run"] is False and doc["autonomy"] == "propose"  # PRP-AC17
    assert (doc["filing"], doc["filing_source"]) == ("file", "default")
    assert "filed" in _ops(out) and host.issues and "would_file" not in _ops(out)
    for issue in host.issues:  # where it goes, its labels and its visible first line
        assert issue["repo"] == SPEC.issue_repository
        assert {"tempergraph-loop", "machine-filed", "needs-triage", "side:workflow"} <= set(issue["labels"])
        assert issue["title"].startswith(f"[loop] {SPEC.name}: ")
        assert issue["body"].splitlines()[0] == first_line()
    summary = _summary(repo, "H-1")
    assert (summary["filing"], summary["filing_source"]) == ("file", "default") and summary.get("filed")
    row = _status(repo, "H-1")
    assert (row["filing"], row["filing_source"]) == ("file", "default")


def test_dry_run_on_one_run_files_nothing_and_records_what_it_would_file(repo: Path, home: Path) -> None:
    # LFS-B5, LFS-B7: the argument holds that thread: no create and no comment; `would_file` with a title
    doc, out, host = _exit(repo, "H-2", "--dry-run")
    assert doc["dry_run"] is True and (doc["filing"], doc["filing_source"]) == ("dry_run", "argument")
    assert _files_nothing(out, host)
    _would_file(repo, "H-2", out)
    summary = _summary(repo, "H-2")
    assert (summary["filing"], summary["filing_source"]) == ("dry_run", "argument") and not summary.get("filed")
    row = _status(repo, "H-2")
    assert (row["filing"], row["filing_source"]) == ("dry_run", "argument")


def test_a_declared_dry_run_still_holds_the_workflow_and_an_argument_lifts_it(repo: Path, home: Path) -> None:
    # LFS-B1, LFS-B5: the definition switch works on this package: declared, a thread is dry from the source `workflow`
    doc, out, host = _exit(repo, "H-3", spec=_declared_dry())
    assert doc["dry_run"] is True and (doc["filing"], doc["filing_source"]) == ("dry_run", "workflow")
    assert _files_nothing(out, host)
    _would_file(repo, "H-3", out)
    doc, out, host = _exit(repo, "H-4", "--no-dry-run", spec=_declared_dry())
    assert doc["dry_run"] is False and (doc["filing"], doc["filing_source"]) == ("file", "argument")
    assert "filed" in _ops(out) and host.issues


@pytest.mark.parametrize("how", ["variable", "setting"])
@pytest.mark.parametrize("argv", [(), ("--no-dry-run",)], ids=["no-argument", "no-dry-run"])
def test_the_operators_hold_at_record_holds_everything(
        repo: Path, home: Path, monkeypatch: pytest.MonkeyPatch, how: str, argv: tuple[str, ...]) -> None:
    # LFS-B6: `TEMPERGRAPH_AUTONOMY=record` and `loop_autonomy` `record` win over the default and the argument
    if how == "variable":
        monkeypatch.setenv("TEMPERGRAPH_AUTONOMY", "record")
    else:
        (home / "config").mkdir(parents=True)
        (home / "config" / "settings.json").write_text(json.dumps(
            {"schema_version": 1, "defaults": {"run.loop_autonomy": "record"}}), encoding="utf-8")
    doc, out, host = _exit(repo, "H-5", *argv)
    assert doc["autonomy"] == "record" and (doc["filing"], doc["filing_source"]) == ("held", "machine_hold")
    assert _files_nothing(out, host) and "would_file" not in _ops(out)
    assert {r["reason"] for r in out["results"]} == {"autonomy_record"}
    summary = _summary(repo, "H-5")
    assert (summary["filing"], summary["filing_source"]) == ("held", "machine_hold")


def test_the_loop_switched_off_is_handed_nothing(repo: Path, home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # engine SIL-B1: with `TEMPERGRAPH_LOOP=off` the loop does not run: no ticket, so no judge and no filing
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "off")
    stand = phc.Stand(phases=1, fail={"p1": 1})
    code, _, err = _cli(repo, stand, "run", SPEC.name, "x", "--task-id", "H-6", "--set", "code_mode.arm=phases",
                        "--json")
    assert code == ExitCode.FINISHED, err
    assert not sorted(child.tickets_dir(Path(os.environ["TEMPERGRAPH_HOME"])).glob("*.json"))


repo = phc.repo
