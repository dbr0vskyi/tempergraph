"""A defect record's free-text note stays on this machine and is read only by the listing of its thread (PPD-AC4; task
le1 AC 3). A canary in the note must reach no finding, issue, comment, report, cluster name, aggregate row or carried
thread."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph import improve
from tempergraph.catalog import Catalog
from tempergraph.improve import child
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import two_step
from .test_carry import BRANCH, World, finish_on, git
from .test_cli import cli
from .test_defect_records_write import FIELDS
from .test_improve_filed import ran

CANARY = "zebra-canary-4471"


@pytest.fixture(autouse=True)
def finished(repo: Path) -> None:
    for task in ("T-1", "T-2"):
        ran(repo, task, 2)


def everything_but_the_notes(root: Path) -> list[Path]:
    return [p for p in root.rglob("*") if p.is_file() and p.name != "defect-notes.jsonl"]


def test_ppd_ac4_a_canary_in_a_note_is_in_the_local_listing_and_nowhere_else(  # PPD-AC4, AC 3
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = MemoryCodeHost()
    monkeypatch.setattr(child, "GhCodeHost", lambda: host)
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "inline")
    spec = dataclasses.replace(two_step(), issue_repository="team/notes")
    catalog = Catalog(specs={"demo": spec})
    for task in ("T-1", "T-2"):  # two threads' records: the loop files an issue for the second
        code, _, err = cli(repo, None, "improve", "defect", f"demo/{task}", *FIELDS, "--note", f"{CANARY} {task}",
                           catalog=catalog)
        assert code == 0, err
    assert host.issues, "the loop filed nothing, so the issue text was not read"
    root = state_root_path(repo)
    assert CANARY in (root / "improve" / "defect-notes.jsonl").read_text()
    assert oct((root / "improve" / "defect-notes.jsonl").stat().st_mode & 0o777) == "0o600"
    sent = json.dumps([host.issues, host.comments])
    assert CANARY not in sent
    for p in everything_but_the_notes(root):  # findings, loop logs, the store, clusters' sources: none holds it
        assert CANARY not in p.read_bytes().decode("utf-8", "replace"), p
    shown: list[Any] = []
    for argv in (("improve", "backlog", "demo", "--json"), ("improve", "backlog", "demo"),
                 ("report", "--loop", "all", "--json"), ("report", "--loop"), ("improve", "held", "--json"),
                 ("improve", "filed", "--json")):
        code, doc, err = cli(repo, None, *argv, catalog=catalog)
        assert code == 0, (argv, err)
        shown.append([doc, err])
    assert CANARY not in json.dumps(shown)


def test_ppd_ac4_the_listing_of_a_thread_shows_its_notes(repo: Path) -> None:  # PPD-AC4, AC 3
    # needs the reading verb of phase 4: `improve defects <thread>`
    code, _, err = cli(repo, None, "improve", "defect", "demo/T-1", *FIELDS, "--note", CANARY)
    assert code == 0, err
    code, _, err = cli(repo, None, "improve", "defect", "demo/T-1", *FIELDS, "--unit", "review")
    assert code == 0, err
    code, text, err = cli(repo, None, "improve", "defects", "demo/T-1")
    assert code == 0 and CANARY in text, err
    code, doc, err = cli(repo, None, "improve", "defects", "demo/T-1", "--json")
    assert code == 0, err
    by_unit = {r["unit"]: r.get("note") for r in doc["records"]}
    assert CANARY in str(by_unit["draft"])
    assert by_unit["review"] in (None, "")  # a record given no note lists none


def test_ppd_ac4_a_carried_thread_holds_no_note(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PPD-AC4, AC 3
    world = World(tmp_path, repo, monkeypatch)
    a = world.paused_on_a()
    code, _, err = finish_on(a)
    assert code == 0, err
    code, _, err = cli(a, None, "improve", "defect", "demo/t1", *FIELDS, "--note", CANARY)
    assert code == 0, err
    code, _, err = cli(a, None, "carry", "push", "demo", "t1")
    if code == 0:  # a finished thread may carry nothing more; when it does, the note is not in it
        assert git(world.remote, "grep", "-c", "-e", CANARY, BRANCH, check=False) == ""
    assert CANARY not in git(world.remote, "log", "--all", "-p", check=False)


def test_ppd_ac4_no_module_that_files_or_publishes_names_the_notes_file() -> None:  # PPD-AC4, AC 3
    folder = Path(improve.__file__).parent
    for name in ("filing.py", "reports.py", "issue_context.py", "local_report.py"):
        assert "defect-notes" not in (folder / name).read_text(encoding="utf-8"), name
