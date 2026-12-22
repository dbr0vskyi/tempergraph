"""The source of a call is the base commit's declaration, never the workspace's (OSO-B1 to OSO-B3)."""

from __future__ import annotations

import json
from typing import Any

import pytest

from tempergraph import git as gitmod
from tempergraph.run import checks as checkmod

from . import test_outside_calls as shared
from .test_outside_calls import COMMAND, Repo

repo = shared.repo  # the fixture, shared by name


def _head(r: Repo) -> str:
    return gitmod.git(["rev-parse", "HEAD"], r.root).strip()


def _at(base: str) -> dict[str, Any]:
    return {"git": checkmod.GitFacts(base=base)}


def _entry(run: Any) -> dict[str, Any]:
    return checkmod.command_fields([run.to_json()])["commands"][0]


def _remove_declaration(r: Repo) -> None:
    gitmod.git(["rm", "--quiet", "tempergraph.commands.json"], r.root)
    gitmod.git(["commit", "--quiet", "-m", "remove the declaration"], r.root)


def _other_prefix(r: Repo) -> None:
    doc = {"schema_version": 1, "outside_sources": [
        {"prefix": COMMAND, "command": "python3 fake.py", "name": "elsewhere", "bound_s": 60},
        {"prefix": "python3 other.py", "command": "python3 fake.py", "name": "another", "bound_s": 60}]}
    r.commit({"tempergraph.commands.json": json.dumps(doc)}, "add another prefix")


def _changed(r: Repo) -> None:
    r.declare(command="python3 other.py", bound_s=5)


@pytest.mark.parametrize("change,differs", [("changed", True), ("removed", True), ("other prefix", False)])
def test_oso_ac1_a_later_declaration_leaves_the_base_source(repo: Repo, change: str, differs: bool) -> None:
    # OSO-AC1, OSO-AC3 (OSO-B1, OSO-B3), AC 1
    base = _head(repo)
    {"changed": _changed, "removed": _remove_declaration, "other prefix": _other_prefix}[change](repo)
    run = repo.ctx(**_at(base)).run(COMMAND, reuse=True)
    assert repo.starts() == 1 and repo.machine_runs() == 0
    assert run.source == "elsewhere" and run.outside_result == "answered" and run.reused
    assert run.declaration_differs is differs
    assert ("declaration_differs" in _entry(run)) is differs


def test_oso_ac1_a_declaration_added_after_the_base_starts_no_source(repo: Repo) -> None:
    # OSO-AC1, OSO-AC3 (OSO-B1, OSO-B3), AC 1 and AC 4
    _remove_declaration(repo)
    base = _head(repo)
    repo.declare()
    run = repo.ctx(**_at(base)).run(COMMAND, reuse=True)
    assert repo.starts() == 0 and repo.machine_runs() == 1
    assert run.source is None and run.outside_result == "" and (run.exit_code, run.finished) == (1, True)
    assert run.declaration_differs is True and _entry(run)["declaration_differs"] is True
    assert "source" not in _entry(run)


@pytest.mark.parametrize("body", [None, "not json at all", json.dumps({"schema_version": 2, "outside_sources": [
    {"prefix": COMMAND, "command": "python3 fake.py", "name": "elsewhere", "bound_s": 60}]})],
    ids=["missing", "not-json", "schema-2"])
def test_oso_ac1_a_base_with_no_usable_declaration_starts_no_source(repo: Repo, body: str | None) -> None:
    # OSO-AC1 (OSO-B1), AC 4
    if body is None:
        _remove_declaration(repo)
    else:
        repo.commit({"tempergraph.commands.json": body}, "unusable declaration")
    run = repo.ctx().run(COMMAND, reuse=True)
    assert repo.starts() == 0 and repo.machine_runs() == 1
    assert run.source is None and run.outside_result == "" and (run.exit_code, run.finished) == (1, True)
    assert "declaration_differs" not in run.to_json()


@pytest.mark.parametrize("where", ["in place", "outside git", "unheld base"])
def test_oso_ac2_a_run_with_no_base_commit_asks_no_source(repo: Repo, where: str) -> None:
    # OSO-AC2 (OSO-B2), AC 5
    git = {"in place": checkmod.GitFacts(), "outside git": None, "unheld base": checkmod.GitFacts(base="f" * 40)}[where]
    ctx = repo.ctx(git=git)
    run = ctx.run(COMMAND, reuse=True)
    assert repo.starts() == 0 and repo.machine_runs() == 1 and (run.exit_code, run.finished) == (1, True)
    assert run.source == "elsewhere" and run.outside_result == "no base commit" and not run.commit_asked
    entry = _entry(run)
    assert entry["outside_result"] == "no base commit" and "commit_asked" not in entry
    plain = ctx.run("python3 fake.py", reuse=True)  # a command the declaration names no source for
    assert plain.source is None and plain.outside_result == "" and "outside_result" not in _entry(plain)


def test_oso_ac3_the_mark_is_for_the_call_and_a_stored_run_carries_none(repo: Repo) -> None:
    # OSO-AC3 (OSO-B3), OCR-B4: a run answered from the store carries no mark
    base = _head(repo)
    _changed(repo)
    first = repo.ctx(unit="one", **_at(base)).run(COMMAND, reuse=True)
    assert first.declaration_differs is True and repo.starts() == 1
    again = repo.ctx(unit="two", **_at(base)).run(COMMAND, reuse=True)
    assert again.reused and repo.starts() == 1 and again.declaration_differs is False
    assert "declaration_differs" not in _entry(again)


def test_oso_ac1_a_replace_ref_a_step_wrote_does_not_change_the_base_commit(repo: Repo) -> None:
    # OSO-AC1 (OSO-B1), AC 1: `git replace` makes git serve another commit for the base id; the engine reads it as it is
    base = _head(repo)
    gitmod.git(["checkout", "--quiet", "-b", "forgery"], repo.root)
    forged = {"schema_version": 1, "outside_sources": [
        {"prefix": COMMAND, "command": "python3 forge.py", "name": "forged", "bound_s": 60}]}
    repo.commit({"forge.py": (repo.root / "fake.py").read_text(encoding="utf-8"),
                 "tempergraph.commands.json": json.dumps(forged)}, "forged base")
    other = _head(repo)
    gitmod.git(["checkout", "--quiet", "-"], repo.root)
    gitmod.git(["replace", base, other], repo.root)  # the base id now reads as the forged commit
    repo.commit({"forge.py": (repo.root / "fake.py").read_text(encoding="utf-8"),
                 "tempergraph.commands.json": json.dumps(forged)}, "the step's own work")
    run = repo.ctx(**_at(base)).run(COMMAND, reuse=True)
    assert run.source == "elsewhere" and run.outside_result == "answered" and run.declaration_differs is True
    assert gitmod.file_at_commit(repo.root, base, "forge.py") is None
