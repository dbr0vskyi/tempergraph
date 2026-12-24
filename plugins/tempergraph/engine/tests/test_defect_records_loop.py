"""The loop decides the finding of a defect record in a pass of its own, with no model session, and files it with its
kind and criterion named, to the repository of the workflow it is a finding of (PPD-AC11, PPD-AC12, PPD-AC13; task le1
AC 6)."""

from __future__ import annotations

import dataclasses
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import standin
from tempergraph.improve import child, defects
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.store.layout import state_root_path

from .fixtures.packages import minimal_package
from .fixtures.subworkflows import home_dir, parent_spec, register_workflow
from .fixtures.workflows import two_step
from .test_autonomy import write_setting
from .test_cli import cli, happy
from .test_defect_records_write import AGENT, FIELDS, PERSON
from .test_improve_filed import ran

pytestmark = pytest.mark.usefixtures("no_real_model")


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


def record(repo: Path, thread: str, signals: Any = PERSON, spec: Any = None, kind: str = "stray_file"
           ) -> dict[str, Any]:
    spec = spec or dataclasses.replace(two_step(), issue_repository="team/notes")
    ex = standin("claude", steps=[], judges=[])  # any call of a session fails the test
    fields = [kind if f == "stray_file" else f for f in FIELDS]
    code, doc, err = cli(repo, ex, "improve", "defect", thread, *fields, "--json", signals=signals,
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


def test_ppd_ac11_an_agents_record_follows_the_rules_of_a_persons_unless_the_switch_is_off(  # PPD-AC11, AC 6
        repo: Path, monkeypatch: pytest.MonkeyPatch, host: MemoryCodeHost) -> None:
    from tempergraph.improve import params

    p = params.PARAMS["defects.agent_may_file"]
    assert p.value == 1 and p.provenance == "owner_decision" and p.source  # the default: an agent's record files
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "inline")
    record(repo, "demo/T-1", AGENT)
    assert [r["reason"] for r in results(repo, "T-1")] == ["one_run"]  # held as a person's first sighting is
    record(repo, "demo/T-2", AGENT)
    (issue,) = host.issues  # the second thread's record of the fingerprint files, as a person's does
    assert "**Recorded by** `agent`." in issue["body"]
    assert "defect:stray_file:c-file" in backlog_causes(repo)

    monkeypatch.setitem(params.PARAMS, p.name, dataclasses.replace(p, value=0))  # the switch turned off
    record(repo, "demo/T-3", AGENT)
    assert [r["reason"] for r in results(repo, "T-3")] == ["agent_record"]
    assert len(host.issues) == 1  # nothing more is filed for an agent's record; it is counted and clustered
    assert "defect:stray_file:c-file" in backlog_causes(repo)
    before = len(results(repo, "T-3"))
    record(repo, "demo/T-3", PERSON)  # a person's record never reads the switch
    after = results(repo, "T-3")[before:]
    assert after and "agent_record" not in {r.get("reason") for r in after}
    assert len(host.issues) == 1  # the cause has an open issue, so the sighting adds a comment, not an issue


def test_ppd_ac11_an_agents_records_with_the_switch_off_open_no_issue(  # PPD-AC11, AC 6
        repo: Path, monkeypatch: pytest.MonkeyPatch, host: MemoryCodeHost) -> None:
    from tempergraph.improve import params

    p = params.PARAMS["defects.agent_may_file"]
    monkeypatch.setitem(params.PARAMS, p.name, dataclasses.replace(p, value=0))
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "inline")
    record(repo, "demo/T-1", AGENT)
    record(repo, "demo/T-2", AGENT)
    assert not host.issues
    assert [r["reason"] for r in results(repo, "T-1") + results(repo, "T-2")] == ["agent_record", "agent_record"]
    assert "defect:stray_file:c-file" in backlog_causes(repo)  # reported and clustered, not filed


def test_ppd_ac14_an_issue_names_the_writer_of_the_record_that_led_to_it(  # PPD-AC14, AC 6
        repo: Path, monkeypatch: pytest.MonkeyPatch, host: MemoryCodeHost) -> None:
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "inline")
    record(repo, "demo/T-1", PERSON)
    record(repo, "demo/T-2", AGENT)  # this one leads to the issue
    (issue,) = host.issues
    assert "**Recorded by** `agent`." in issue["body"] and "`person`" not in issue["body"].split("## Environment")[0]
    assert "agent" not in issue["title"] and "person" not in issue["title"]
    host.issues.clear()
    record(repo, "demo/T-1", AGENT, kind="document_gap")  # a second kind: an agent's record first, a person's second
    record(repo, "demo/T-2", PERSON, kind="document_gap")
    (issue,) = host.issues
    assert "**Recorded by** `person`." in issue["body"] and "`agent`" not in issue["body"].split("## Environment")[0]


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


def test_ppd_ac12_the_filed_issue_names_the_kind_and_the_criterion(  # PPD-AC12, AC 6
        repo: Path, monkeypatch: pytest.MonkeyPatch, host: MemoryCodeHost) -> None:
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "inline")
    record(repo, "demo/T-1")
    record(repo, "demo/T-2")
    (issue,) = host.issues
    for part in ("title", "body"):
        assert "defect:stray_file:c-file" in issue[part], part
    spec = dataclasses.replace(two_step(), issue_repository="team/notes")
    for task in ("T-1", "T-2"):  # a second kind, on two threads: an issue of its own with a title of its own
        code, _, err = cli(repo, None, "improve", "defect", f"demo/{task}", "--unit", "draft", "--criterion", "c-file",
                           "--kind", "document_gap", "--severity", "noted", "--decidable", "yes",
                           catalog=Catalog(specs={"demo": spec}))
        assert code == 0, err
    assert len(host.issues) == 2
    titles = {i["title"] for i in host.issues}
    assert len(titles) == 2 and any("defect:document_gap:c-file" in t for t in titles)


def test_ppd_ac12_a_criterion_nothing_declares_is_redacted_in_the_issue(  # PPD-AC12, AC 6
        repo: Path, monkeypatch: pytest.MonkeyPatch, host: MemoryCodeHost) -> None:
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "inline")
    spec = dataclasses.replace(two_step(), issue_repository="team/notes")
    root = state_root_path(repo)
    for task in ("T-1", "T-2"):  # past `validate`, which would refuse the criterion
        thread = f"demo/{task}"
        rec = defects.record(root, {
            "thread": thread, "workflow": "demo", "unit": "draft", "criterion": "c-nobody", "defect_kind": "stray_file",
            "severity": "noted", "decidable": "yes", "fix_commit": None, "note": None,
            "run_ended_at": datetime.now(UTC).isoformat(timespec="seconds"), "workflow_version": "0.1.0",
        }, "person", datetime.now(UTC))
        fingerprint = defects.finding(rec, thread, "demo")["fingerprint"]
        defects.hand_to_loop(root, spec, task, thread, [fingerprint], Registry())
    (issue,) = host.issues
    for part in ("title", "body"):
        assert "defect:stray_file:redacted" in issue[part], part
        assert "c-nobody" not in issue[part], part


def test_ppd_ac13_a_childs_records_file_to_the_childs_repository(  # PPD-AC13, AC 6
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, host: MemoryCodeHost) -> None:
    register_workflow(home_dir(), tmp_path / "pkgs", "kid", issue_repository="acme/kid")
    parent = dataclasses.replace(parent_spec("demo", workflow="kid"), issue_repository="team/notes")
    catalog = Catalog(specs={"demo": parent})
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "inline")
    for task in ("T-1", "T-2"):
        code, _, err = cli(repo, None, "improve", "defect", f"demo/{task}", "--unit", "setup/work", "--criterion",
                           "c-work", "--kind", "stray_file", "--severity", "noted", "--decidable", "yes",
                           catalog=catalog)
        assert code == 0, err
    (issue,) = host.issues
    assert issue["repo"] == "acme/kid"
    assert issue["title"].startswith("[loop] kid: defect:stray_file:c-work")


def test_ppd_ac11_the_loop_report_lists_the_parameter_with_its_provenance(repo: Path) -> None:  # PPD-AC11, AC 6
    code, doc, err = cli(repo, None, "report", "--loop", "all", "--json")
    assert code == 0, err
    (p,) = [p for p in doc["params"] if p["name"] == "defects.agent_may_file"]
    assert p["value"] == 1 and p["provenance"] == "owner_decision" and p["source"]
