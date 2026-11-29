"""The home workflow registry and `workflows list|register|unregister|reinstall` (UPD-B20 to UPD-B24, PKG-B1)."""

from __future__ import annotations

import io
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tempergraph.author.scaffold import read_session, scaffold
from tempergraph.catalog import from_registry
from tempergraph.cli.main import main
from tempergraph.constants import ExitCode
from tempergraph.durability.lock import RunLock
from tempergraph.executors.registry import default_registry
from tempergraph.package import registry as reg
from tempergraph.store.layout import home_path, lock_path, state_root_path

from .conftest import hash_tree
from .fixtures.packages import change_notes, minimal_package, write
from .test_scaffold import session


def caps() -> dict[str, Any]:
    r = default_registry()
    return {n: r.get(n).capabilities() for n in r.available()}


def cli(cwd: Path, *argv: str) -> tuple[int, Any, str]:
    out, err = io.StringIO(), io.StringIO()
    code = main(list(argv), registry=default_registry(), cwd=cwd, out=out, err=err)
    text = out.getvalue()
    return code, json.loads(text) if text.strip() else None, err.getvalue()


@pytest.fixture
def pkg(tmp_path: Path) -> Path:
    return minimal_package(tmp_path / "src")


def test_register_list_and_catalog(pkg: Path, repo: Path) -> None:
    code, doc, err = cli(repo, "workflows", "register", str(pkg))
    assert code == 0, err
    assert doc["entry"]["state"] == "ok" and doc["entry"]["kind"] == "local"
    assert doc["entry"]["workflow_version"].startswith("0.1.0+")
    code, doc, _ = cli(repo, "workflows", "list", "--json")
    assert [(r["name"], r["state"]) for r in doc["workflows"]] == [("release-notes", "ok")]
    cat = from_registry()
    assert cat.specs["release-notes"].package_root == pkg.resolve()
    code, doc, _ = cli(repo, "list")
    row = doc["workflows"][0]
    assert row["state"] == "ok" and row["workflow_version"] == cat.packages["release-notes"].workflow_version


def test_register_check_writes_nothing(pkg: Path, repo: Path) -> None:
    home = home_path()
    before = hash_tree(home) if home.exists() else None
    code, doc, _ = cli(repo, "workflows", "register", str(pkg), "--check")
    assert code == 0 and doc["registered"] is False
    assert (hash_tree(home) if home.exists() else None) == before


def test_register_refusals(pkg: Path, repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    plain = tmp_path / "plain"
    plain.mkdir()
    code, _, err = cli(repo, "workflows", "register", str(plain))
    assert code == ExitCode.USAGE and "not-a-package" in err
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude"))
    cached = minimal_package(tmp_path / "claude" / "plugins" / "cache" / "mk" / "release-notes", "release-notes")
    code, _, err = cli(repo, "workflows", "register", str(cached))
    assert code == ExitCode.USAGE and "plugin-cache-path" in err
    (pkg / "prompts/draft.md").unlink()
    code, doc, err = cli(repo, "workflows", "register", str(pkg))
    assert code == ExitCode.USAGE and "not-valid" in err
    assert "text-ref" in {f["code"] for f in doc["findings"]}
    assert not reg.registry_path().exists()


def test_name_taken_by_another_path(pkg: Path, repo: Path, tmp_path: Path) -> None:
    assert cli(repo, "workflows", "register", str(pkg))[0] == 0
    other = minimal_package(tmp_path / "other")
    code, _, err = cli(repo, "workflows", "register", str(other))
    assert code == ExitCode.USAGE and "name-taken" in err
    assert cli(repo, "workflows", "register", str(pkg))[0] == 0  # same path again: refreshed in place


def _git_in(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.email=t@example.invalid", "-c", "user.name=T", *args], cwd=cwd, check=True,
                   capture_output=True)


def _rungs(doc: Any) -> dict[str, Any]:
    return {r["name"]: r for r in doc["rungs"]}


def _scaffolded(tmp_path: Path, where: Path) -> Path:
    """A package that passes rungs 1 to 6 of `author verify` (the scaffold of the authoring session)."""
    scaffold(read_session(session(tmp_path / f"session-{abs(hash(str(where)))}")), where)
    return where


def _checkout_pair(tmp_path: Path) -> tuple[Path, Path]:
    """A git repository holding the package at `pkgs/release-notes`, and a linked worktree of it."""
    main_repo = tmp_path / "checkout"
    main_repo.mkdir()
    _scaffolded(tmp_path, main_repo / "pkgs" / "release-notes")
    _git_in(main_repo, "init", "-q", "-b", "main")
    _git_in(main_repo, "add", "-A")
    _git_in(main_repo, "commit", "-q", "-m", "init")
    linked = tmp_path / "linked"
    _git_in(main_repo, "worktree", "add", "-q", "-b", "wt", str(linked))
    return main_repo / "pkgs" / "release-notes", linked / "pkgs" / "release-notes"


def test_verify_accepts_another_checkout_of_the_registered_package(tmp_path: Path, repo: Path) -> None:
    """SCF-AC9: rung 7 passes for a linked worktree's copy and leaves the registry as it was."""
    main_pkg, linked_pkg = _checkout_pair(tmp_path)
    assert cli(repo, "workflows", "register", str(main_pkg))[0] == 0
    before = reg.registry_path().read_bytes()
    code, doc, err = cli(repo, "author", "verify", str(linked_pkg), "--json")
    rung = _rungs(doc)["register"]
    assert rung["state"] == "passed" and str(main_pkg.resolve()) in rung["note"], (
        err, [r for r in doc["rungs"] if r["findings"]])
    assert code == 0, doc
    assert reg.registry_path().read_bytes() == before
    code, _, err = cli(repo, "workflows", "register", str(linked_pkg))
    assert code == ExitCode.USAGE and "name-taken" in err
    assert reg.registry_path().read_bytes() == before
    code, doc, _ = cli(repo, "author", "verify", str(main_pkg), "--json")
    assert code == 0 and _rungs(doc)["register"]["state"] == "passed"
    assert [e["path"] for e in reg.read_entries()] == [str(main_pkg.resolve())]


def test_verify_still_refuses_a_different_package_claiming_the_name(tmp_path: Path, repo: Path) -> None:
    """SCF-AC10: another repository, or another folder of the same repository, fails rung 7 with `name-taken`."""
    main_pkg, _ = _checkout_pair(tmp_path)
    assert cli(repo, "workflows", "register", str(main_pkg))[0] == 0
    stranger = _scaffolded(tmp_path, tmp_path / "elsewhere" / "release-notes")
    sibling = _scaffolded(tmp_path, main_pkg.parent / "other" / "release-notes")
    before = reg.registry_path().read_bytes()
    for claimant in (stranger, sibling):
        code, doc, _ = cli(repo, "author", "verify", str(claimant), "--json")
        rung = _rungs(doc)["register"]
        assert code == ExitCode.USAGE and rung["state"] == "failed", doc
        assert "name-taken" in {f["code"] for f in rung["findings"]}
        assert reg.registry_path().read_bytes() == before


def test_unregister_keeps_files_and_refuses_live_threads(pkg: Path, repo: Path) -> None:
    assert cli(repo, "workflows", "register", str(pkg))[0] == 0
    lock = RunLock(lock_path(state_root_path(repo), "release-notes", "R-9"))
    lock.acquire()
    try:
        code, _, err = cli(repo, "workflows", "unregister", "release-notes")
        assert code == ExitCode.USAGE and "release-notes:R-9" in err
    finally:
        lock.release()
    code, doc, _ = cli(repo, "workflows", "unregister", "release-notes")
    assert code == 0 and doc["unregistered"] == "release-notes"
    assert (pkg / "tempergraph.json").exists() and reg.read_entries() == []
    code, _, err = cli(repo, "workflows", "unregister", "release-notes")
    assert code == ExitCode.USAGE and "unknown-workflow" in err


def test_missing_path_keeps_its_entry(pkg: Path, repo: Path, tmp_path: Path) -> None:
    assert cli(repo, "workflows", "register", str(pkg))[0] == 0
    pkg.rename(tmp_path / "moved")
    code, doc, _ = cli(repo, "workflows", "reinstall", "--all")
    assert code == ExitCode.USAGE and doc["workflows"][0]["entry"]["state"] == "missing"
    assert [e["name"] for e in reg.read_entries()] == ["release-notes"]  # never lost (ADR `registered-workflows-are-reinstalled-and-pinned-never-lost`)


def test_reinstall_clears_a_pin_that_no_longer_applies(pkg: Path, repo: Path) -> None:
    assert cli(repo, "workflows", "register", str(pkg))[0] == 0
    entries = reg.read_entries()
    entries[0]["engine_pin"] = {"engine": "0.0.0", "reason": "workflow_api", "since": "2026-11-01"}
    entries[0]["state"] = "pinned"
    reg.write_entries(entries)
    code, doc, _ = cli(repo, "workflows", "reinstall", "release-notes")
    assert code == 0
    assert doc["workflows"][0]["entry"]["engine_pin"] is None and doc["workflows"][0]["entry"]["state"] == "ok"


def test_reinstall_reports_broken_and_pending_dependencies(pkg: Path, repo: Path) -> None:
    assert cli(repo, "workflows", "register", str(pkg))[0] == 0
    write(pkg, "workflow/pyproject.toml", '[project]\nname = "tgwf-release-notes"\ndependencies = ["rich>=13"]\n')
    code, doc, _ = cli(repo, "workflows", "reinstall", "release-notes")
    entry = doc["workflows"][0]["entry"]
    assert code == 0 and entry["dependencies"] == "pending"  # no managed environment before T8.2
    write(pkg, "tempergraph.json", {"schema_version": 1, "name": "release-notes", "entry": "release_notes:workflow",
                                    "workflow_api": 99})
    code, doc, _ = cli(repo, "workflows", "reinstall", "release-notes")
    row = doc["workflows"][0]
    assert code == ExitCode.USAGE and row["entry"]["reason"] == "workflow_api_newer" and "update" in row["remedy"]
    code, _, err = cli(repo, "workflows", "reinstall")
    assert code == ExitCode.USAGE and "a name or --all" in err


def _bump(root: Path, version: str, *, revision: int | None = None) -> None:
    """Move a fixture package to `version` (its manifest, its change notes and optionally its outcome revision)."""
    plugin = json.loads((root / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    plugin["version"] = version
    write(root, ".claude-plugin/plugin.json", plugin)
    write(root, f"changes/{version}.json", change_notes(version))
    if revision is not None:
        outcome = json.loads((root / "outcome.json").read_text(encoding="utf-8"))
        outcome["revision"] = revision
        write(root, "outcome.json", outcome)


def _previous(entry: dict[str, Any]) -> dict[str, Any]:
    return entry["previous"]


def test_a_reconcile_keeps_the_previous_state_of_a_plugin_entry(pkg: Path, tmp_path: Path) -> None:
    """UPD-AC10: a plugin entry moved by a reconcile keeps the last-seen state in `previous`."""
    cache = tmp_path / "cache"
    folder = cache / "mk" / "release-notes-tgraph" / "0.1.0"
    shutil.copytree(pkg, folder)
    reg.reconcile(caps(), cache=cache)
    first = reg.read_entries()[0]
    assert "previous" not in first and first["outcome_revision"] == 1
    newer = cache / "mk" / "release-notes-tgraph" / "0.2.0"
    shutil.copytree(pkg, newer)
    _bump(newer, "0.2.0", revision=2)
    reg.reconcile(caps(), cache=cache)
    entry = reg.read_entries()[0]
    assert entry["version"] == "0.2.0" and entry["outcome_revision"] == 2
    assert _previous(entry) == {"version": "0.1.0", "workflow_version": first["workflow_version"],
                                "outcome_revision": 1, "seen_at": first["last_checked_at"]}


def test_a_reinstall_keeps_the_previous_state_of_a_local_entry(pkg: Path, repo: Path) -> None:
    """UPD-AC10: a reinstall of a local entry whose package moved keeps the last-seen state in `previous`."""
    assert cli(repo, "workflows", "register", str(pkg))[0] == 0
    first = reg.read_entries()[0]
    _bump(pkg, "0.2.0")
    reg.reinstall(["release-notes"], caps())
    entry = reg.read_entries()[0]
    assert entry["version"] == "0.2.0"
    assert _previous(entry) == {"version": "0.1.0", "workflow_version": first["workflow_version"],
                                "outcome_revision": 1, "seen_at": first["last_checked_at"]}


def test_a_registration_of_the_path_keeps_the_previous_state(pkg: Path) -> None:
    """UPD-AC10: registering the same path again after the package moved keeps the arrow."""
    reg.register(pkg, caps())
    first = reg.read_entries()[0]
    _bump(pkg, "0.2.0")
    reg.register(pkg, caps())
    entry = reg.read_entries()[0]
    assert entry["version"] == "0.2.0"
    assert _previous(entry)["version"] == "0.1.0"
    assert _previous(entry)["workflow_version"] == first["workflow_version"]
    assert _previous(entry)["seen_at"] == first["last_checked_at"]


def test_an_unchanged_check_leaves_previous_as_it_is(pkg: Path, tmp_path: Path) -> None:
    """UPD-AC11: the same version and content id leave `previous` alone, also the second check of `after_update`."""
    cache = tmp_path / "cache"
    shutil.copytree(pkg, cache / "mk" / "release-notes-tgraph" / "0.1.0")
    reg.reconcile(caps(), cache=cache)
    newer = cache / "mk" / "release-notes-tgraph" / "0.2.0"
    shutil.copytree(pkg, newer)
    _bump(newer, "0.2.0")
    reg.after_update(caps(), previous=None, engine="9.9.9", cache=cache)
    entry = reg.read_entries()[0]
    assert _previous(entry)["version"] == "0.1.0" and entry["version"] == "0.2.0"
    again = reg.check_package(newer, caps(), entry)
    assert again.entry["previous"] == entry["previous"]


def test_a_second_change_keeps_only_the_last_seen_state(pkg: Path, repo: Path) -> None:
    """UPD-AC11: 0.1.0, then 0.2.0, then 0.3.0 gives `previous` at 0.2.0."""
    assert cli(repo, "workflows", "register", str(pkg))[0] == 0
    _bump(pkg, "0.2.0")
    reg.reinstall(["release-notes"], caps())
    _bump(pkg, "0.3.0")
    reg.reinstall(["release-notes"], caps())
    entry = reg.read_entries()[0]
    assert entry["version"] == "0.3.0" and _previous(entry)["version"] == "0.2.0"


def test_an_entry_without_previous_reads_as_having_none(pkg: Path) -> None:
    """UPD-AC11: an entry written before this change has no `previous` and no `outcome_revision`; its first move
    records `previous.outcome_revision` as null."""
    first = reg.check_package(pkg, caps(), {"kind": "local", "name": "release-notes", "path": str(pkg)})
    old = {k: v for k, v in first.entry.items() if k not in ("previous", "outcome_revision")}
    same = reg.check_package(pkg, caps(), old)
    assert "previous" not in same.entry
    _bump(pkg, "0.2.0")
    moved = reg.check_package(pkg, caps(), old)
    assert moved.entry["previous"]["version"] == "0.1.0"
    assert moved.entry["previous"]["outcome_revision"] is None


def test_an_unchanged_version_with_a_new_content_id_records_previous(pkg: Path) -> None:
    """UPD-AC12: a changed prompt under an unchanged `version` records `previous` and still warns."""
    first = reg.check_package(pkg, caps(), {"kind": "plugin", "name": "release-notes"})
    write(pkg, "prompts/draft.md", "A changed prompt for {request}.\n")
    again = reg.check_package(pkg, caps(), first.entry)
    assert "version-not-bumped" in {f.code for f in again.findings if f.severity == "warning"}
    prev = _previous(again.entry)
    assert prev["version"] == again.entry["version"] == "0.1.0"
    assert prev["workflow_version"] == first.entry["workflow_version"] != again.entry["workflow_version"]


def _text_list(cwd: Path) -> str:
    out = io.StringIO()
    code = main(["workflows", "list"], registry=default_registry(), cwd=cwd, out=out, err=io.StringIO())
    assert code == 0
    return out.getvalue()


def _moved_entry(pkg: Path, repo: Path, *, notes: int, previous: str | None) -> None:
    """Register `pkg` at 0.2.0 holding `notes` change-note entries, with `previous` as the last-seen version."""
    assert cli(repo, "workflows", "register", str(pkg))[0] == 0
    doc = change_notes("0.2.0")
    doc["entries"] = [{**doc["entries"][0], "id": f"E0.2.0-{i}"} for i in range(1, notes + 1)]
    plugin = json.loads((pkg / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    plugin["version"] = "0.2.0"
    write(pkg, ".claude-plugin/plugin.json", plugin)
    write(pkg, "changes/0.2.0.json", doc)
    entries = reg.read_entries()
    entries[0]["version"] = "0.2.0"
    if previous is None:
        entries[0].pop("previous", None)
    else:
        entries[0]["previous"] = {"version": previous, "workflow_version": "x", "outcome_revision": 1,
                                  "seen_at": "2026-11-01T00:00:00Z"}
    reg.write_entries(entries)


def test_list_shows_the_previous_version_and_the_change_count(pkg: Path, repo: Path) -> None:
    """UPD-AC13: `previous_version` and `changes_since_previous` in the JSON, the arrow form in the text."""
    _moved_entry(pkg, repo, notes=3, previous="0.1.0")
    row = cli(repo, "workflows", "list", "--json")[1]["workflows"][0]
    assert row["previous_version"] == "0.1.0" and row["changes_since_previous"] == 3
    assert "0.1.0 -> 0.2.0 (3 changes)" in _text_list(repo)


def test_list_reads_one_change_and_shows_the_version_alone_otherwise(pkg: Path, repo: Path) -> None:
    """UPD-AC13"""
    _moved_entry(pkg, repo, notes=1, previous="0.1.0")
    assert "0.1.0 -> 0.2.0 (1 change)" in _text_list(repo)
    _moved_entry(pkg, repo, notes=1, previous=None)
    row = cli(repo, "workflows", "list", "--json")[1]["workflows"][0]
    assert row["previous_version"] is None and row["changes_since_previous"] == 0
    text = _text_list(repo)
    assert "0.2.0" in text and "->" not in text
    _moved_entry(pkg, repo, notes=1, previous="0.2.0")
    row = cli(repo, "workflows", "list", "--json")[1]["workflows"][0]
    assert row["previous_version"] in (None, "0.2.0") and row["changes_since_previous"] == 0
    assert "->" not in _text_list(repo)


def test_version_not_bumped_for_a_plugin_entry(pkg: Path) -> None:
    first = reg.check_package(pkg, caps(), {"kind": "plugin", "name": "release-notes"})
    write(pkg, "prompts/draft.md", "A changed prompt for {request}.\n")
    again = reg.check_package(pkg, caps(), first.entry)
    assert "version-not-bumped" in {f.code for f in again.findings if f.severity == "warning"}
    local = reg.check_package(pkg, caps(), {**first.entry, "kind": "local"})
    assert "version-not-bumped" not in {f.code for f in local.findings}
