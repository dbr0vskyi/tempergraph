"""The loop decides the finding of a defect record in a pass of its own, with no model session (PPD-AC11; task le1
AC 6). Written before the source rows of phase 3 (the parameter, the `agent_record` decision, the ticket's defect lens,
the pass the verb hands over); the tests fail without them."""

from __future__ import annotations

import dataclasses
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.executors.standins import standin
from tempergraph.improve import child
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.store.layout import state_root_path

from .fixtures.packages import minimal_package
from .fixtures.workflows import two_step
from .test_autonomy import write_setting
from .test_cli import cli, happy
from .test_defect_records_write import AGENT, FIELDS, PERSON
from .test_improve_filed import ran


@pytest.fixture(autouse=True)
def finished(repo: Path) -> None:
    for task in ("T-1", "T-2", "T-3"):
        ran(repo, task, 2)


@pytest.fixture
def host(monkeypatch: pytest.MonkeyPatch) -> MemoryCodeHost:
    """The one fake code host every loop pass of a test files to; no session may start in any pass."""
    h = MemoryCodeHost()
    monkeypatch.setattr(child, "GhCodeHost", lambda: h)
    return h


def record(repo: Path, thread: str, signals: Any = PERSON, spec: Any = None) -> dict[str, Any]:
    spec = spec or dataclasses.replace(two_step(), issue_repository="team/notes")
    ex = standin("claude", steps=[], judges=[])  # any call of a session fails the test
    code, doc, err = cli(repo, ex, "improve", "defect", thread, *FIELDS, "--json", signals=signals,
                         catalog=Catalog(specs={"demo": spec}))
    assert code == 0, err
    assert not ex.calls
    return doc["records"][0]  # type: ignore[no-any-return]


def results(repo: Path, task: str) -> list[dict[str, Any]]:
    log = child.loop_log(state_root_path(repo), "demo", task)
    rows = [json.loads(ln) for ln in log.read_text().splitlines()] if log.is_file() else []
    return [r for r in rows if r.get("kind") in ("loop_result", "issue_filed", "issue_commented")]


def backlog_causes(repo: Path) -> list[str]:
    code, doc, err = cli(repo, None, "improve", "backlog", "demo", "--json")
    assert code == 0, err
    return [c["cause"] for c in doc["clusters"]]


def test_ppd_ac11_a_persons_record_follows_the_rules_of_any_fault_finding(  # PPD-AC11, AC 6
        repo: Path, monkeypatch: pytest.MonkeyPatch, host: MemoryCodeHost) -> None:
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "inline")
    record(repo, "demo/T-1")
    assert not host.issues
    assert [r["reason"] for r in results(repo, "T-1")] == ["one_run"]  # a first sighting is held, as any fault is
    record(repo, "demo/T-2")  # a second thread's record of the fingerprint
    assert len(host.issues) == 1
    assert [r["op"] for r in results(repo, "T-2")] == ["filed"]


def test_ppd_ac11_the_loop_off_decides_nothing(repo: Path, monkeypatch: pytest.MonkeyPatch,
                                              host: MemoryCodeHost) -> None:  # PPD-AC11, AC 6
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "off")
    record(repo, "demo/T-1")
    record(repo, "demo/T-2")
    assert not host.issues and results(repo, "T-1") == [] and results(repo, "T-2") == []
    assert "defect:stray_file:c-file" in backlog_causes(repo)  # the record is still a finding of the backlog


def test_ppd_ac11_an_agents_record_files_only_when_the_parameter_is_one(  # PPD-AC11, AC 6
        repo: Path, monkeypatch: pytest.MonkeyPatch, host: MemoryCodeHost) -> None:
    from tempergraph.improve import params

    monkeypatch.setenv("TEMPERGRAPH_LOOP", "inline")
    record(repo, "demo/T-1", AGENT)
    record(repo, "demo/T-2", AGENT)
    assert not host.issues
    assert [r["reason"] for r in results(repo, "T-1") + results(repo, "T-2")] == ["agent_record", "agent_record"]
    assert "defect:stray_file:c-file" in backlog_causes(repo)  # reported and clustered, not filed

    p = params.PARAMS["defects.agent_may_file"]
    assert p.value == 0 and p.provenance == "default_no_data" and p.source
    monkeypatch.setitem(params.PARAMS, p.name, dataclasses.replace(p, value=1))
    record(repo, "demo/T-3", AGENT)
    assert len(host.issues) == 1  # the same fingerprint now seen by three threads files

    # a person's record never reads the parameter
    monkeypatch.setitem(params.PARAMS, p.name, p)
    other = len(host.issues)
    before = len(results(repo, "T-3"))
    record(repo, "demo/T-3", PERSON)
    after = results(repo, "T-3")[before:]
    assert after and "agent_record" not in {r.get("reason") for r in after}  # decided by the rules of any fault
    assert len(host.issues) == other  # the cause has an open issue, so the sighting adds a comment, not an issue


def test_ppd_ac11_a_loop_autonomy_hold_of_the_settings_applies_to_a_defect_pass(
        repo: Path, monkeypatch: pytest.MonkeyPatch, host: MemoryCodeHost) -> None:  # PPD-AC11, AC 6
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "inline")
    write_setting(repo, loop_autonomy="record")
    record(repo, "demo/T-1")
    record(repo, "demo/T-2")  # a second thread: without the hold this files
    assert not host.issues
    assert [r["reason"] for r in results(repo, "T-2")] == ["autonomy_record"]


def test_ppd_ac11_a_threads_own_dry_run_applies_to_a_defect_pass(
        repo: Path, monkeypatch: pytest.MonkeyPatch, host: MemoryCodeHost) -> None:  # PPD-AC11, AC 6
    spec = dataclasses.replace(two_step(), issue_repository="team/notes")
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "off")
    for task in ("D-1", "D-2"):
        code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", task, "--dry-run",
                           catalog=Catalog(specs={"demo": spec}))
        assert code == 0, err
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "inline")
    record(repo, "demo/D-1")
    record(repo, "demo/D-2")
    assert not host.issues
    assert [r["op"] for r in results(repo, "D-2")] == ["would_file"]


def test_ppd_ac11_a_defect_pass_at_autonomy_propose_starts_no_session(
        repo: Path, monkeypatch: pytest.MonkeyPatch, host: MemoryCodeHost) -> None:  # PPD-AC11, AC 6
    package = minimal_package(repo / "workflows", "demo")
    manifest = json.loads((package / "tempergraph.json").read_text())
    (package / "tempergraph.json").write_text(json.dumps({**manifest, "improvement": {"autonomy": "propose"}}))
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "package"], cwd=repo, check=True, capture_output=True)
    spec = dataclasses.replace(two_step(), issue_repository="team/notes", improvement_mode="stable",
                               package_root=package)
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "inline")
    record(repo, "demo/T-1", spec=spec)  # each `record` fails on any session call
    record(repo, "demo/T-2", spec=spec)
    assert len(host.issues) == 1  # the pass ran at `propose` and filed as any fault does
    log = child.loop_log(state_root_path(repo), "demo", "T-2").read_text()
    assert '"propose"' not in log and "loop_proposed" not in log  # the proposer was not reached


def test_ppd_ac11_the_loop_report_lists_the_parameter_with_its_provenance(repo: Path) -> None:  # PPD-AC11, AC 6
    code, doc, err = cli(repo, None, "report", "--loop", "all", "--json")
    assert code == 0, err
    (p,) = [p for p in doc["params"] if p["name"] == "defects.agent_may_file"]
    assert p["value"] == 0 and p["provenance"] == "default_no_data" and p["source"]
