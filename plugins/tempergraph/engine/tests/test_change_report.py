"""The report of what changed between the version a registry entry saw before and the one it sees now (WCR-B1 to WCR-B4)."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

from tempergraph import constants
from tempergraph.cli.main import main
from tempergraph.executors.registry import default_registry
from tempergraph.install import update as upd
from tempergraph.package import change_report
from tempergraph.package import registry as reg
from tempergraph.store.layout import home_path, state_root_path

from .conftest import ENGINE_ROOT, hash_tree
from .fixtures.packages import change_notes, minimal_package, write

REPORT_KEYS = {"previous_version", "version", "entries", "revisions", "missing", "reason"}


def entry_for(root: Path, previous: str | None, version: str, *, prev_rev: int | None = None, rev: int = 1,
              prev_wv: str = "a", wv: str = "b") -> dict[str, Any]:
    e: dict[str, Any] = {"name": "release-notes", "path": str(root), "version": version, "workflow_version": wv,
                         "outcome_revision": rev}
    if previous is not None:
        e["previous"] = {"version": previous, "workflow_version": prev_wv, "outcome_revision": prev_rev,
                         "seen_at": "2026-11-01T00:00:00Z"}
    return e


def notes(root: Path, *versions: str) -> None:
    for v in versions:
        write(root, f"changes/{v}.json", change_notes(v))


def test_entries_of_the_range_oldest_first(tmp_path: Path) -> None:
    """WCR-AC1: only the versions above `previous.version` up to `version`, in version order."""
    root = minimal_package(tmp_path, version="0.1.0")
    notes(root, "0.2.0", "0.3.0", "0.4.0")
    rep = change_report.build(entry_for(root, "0.1.0", "0.3.0"))
    assert [(x["version"], x["id"]) for x in rep["entries"]] == [("0.2.0", "E0.2.0-1"), ("0.3.0", "E0.3.0-1")]
    assert rep["previous_version"] == "0.1.0" and rep["version"] == "0.3.0"
    assert rep["missing"] == [] and rep["reason"] is None
    assert set(rep["entries"][0]) == {"version", "id", "kind", "breaking", "subject"}


def test_versions_order_as_numbers_not_text(tmp_path: Path) -> None:
    """WCR-AC1: 0.9.0 comes before 0.10.0."""
    root = minimal_package(tmp_path, version="0.8.0")
    notes(root, "0.9.0", "0.10.0")
    rep = change_report.build(entry_for(root, "0.8.0", "0.10.0"))
    assert [x["version"] for x in rep["entries"]] == ["0.9.0", "0.10.0"]


def test_an_object_without_an_id_unreadable_versions_and_no_previous_list_nothing(tmp_path: Path) -> None:
    """WCR-AC1: no raise for an unreadable version, a stray file name or an entry with no `previous`."""
    root = minimal_package(tmp_path, version="0.1.0")
    doc = change_notes("0.2.0")
    doc["entries"].append({"kind": "changed", "subject": "no id"})
    write(root, "changes/0.2.0.json", doc)
    write(root, "changes/1.0.json", change_notes("1.0.0"))
    rep = change_report.build(entry_for(root, "0.1.0", "0.2.0"))
    assert [x["id"] for x in rep["entries"]] == ["E0.2.0-1"]
    odd = change_report.build(entry_for(root, "not-a-version", "0.2.0"))
    assert odd["entries"] == []
    none = change_report.build(entry_for(root, None, "0.2.0"))
    assert none["previous_version"] is None and none["entries"] == [] and none["revisions"] == []
    assert none["reason"] is None and none["missing"] == []
    assert change_report.build({"name": "x"})["entries"] == []


def test_outcome_revision_notes_of_the_range(tmp_path: Path) -> None:
    """WCR-AC2: the revisions above the previous one up to the current one, with note, at and origin."""
    root = minimal_package(tmp_path)
    outcome = json.loads((root / "outcome.json").read_text(encoding="utf-8"))
    outcome["revisions"] = [{"revision": n, "at": f"2026-11-{n - 10:02d}T00:00:00Z", "origin": "authored",
                             "note": f"note {n}"} for n in range(30, 36)]
    write(root, "outcome.json", outcome)
    rep = change_report.build(entry_for(root, "0.1.0", "0.2.0", prev_rev=31, rev=34))
    assert [r["revision"] for r in rep["revisions"]] == [32, 33, 34]
    assert rep["revisions"][0] == {"revision": 32, "at": "2026-11-22T00:00:00Z", "origin": "authored",
                                   "note": "note 32"}
    assert change_report.build(entry_for(root, "0.1.0", "0.2.0", prev_rev=None, rev=34))["revisions"] == []


def test_a_revision_without_a_note_lists_a_null_note(tmp_path: Path) -> None:
    """WCR-AC2"""
    root = minimal_package(tmp_path)
    outcome = json.loads((root / "outcome.json").read_text(encoding="utf-8"))
    outcome["revisions"] = [{"revision": 1, "at": "t", "origin": "authored"},
                            {"revision": 2, "at": "t", "origin": "revise_session"}]
    write(root, "outcome.json", outcome)
    rep = change_report.build(entry_for(root, "0.1.0", "0.2.0", prev_rev=1, rev=2))
    assert rep["revisions"] == [{"revision": 2, "at": "t", "origin": "revise_session", "note": None}]


def test_a_missing_or_unreadable_file_is_named_and_is_no_error(tmp_path: Path) -> None:
    """WCR-AC3: the file of `version` absent, and a file of the range that is not JSON, go under `missing`."""
    root = minimal_package(tmp_path, version="0.1.0")
    notes(root, "0.2.0")
    write(root, "changes/0.3.0.json", "{not json")
    rep = change_report.build(entry_for(root, "0.1.0", "0.4.0"))
    assert [x["id"] for x in rep["entries"]] == ["E0.2.0-1"]
    assert set(rep["missing"]) == {"changes/0.3.0.json", "changes/0.4.0.json"}


def test_a_gone_path_names_the_file_of_version(tmp_path: Path) -> None:
    """WCR-AC3"""
    rep = change_report.build(entry_for(tmp_path / "gone", "0.1.0", "0.2.0"))
    assert rep["entries"] == [] and rep["revisions"] == [] and rep["missing"] == ["changes/0.2.0.json"]


def test_an_unchanged_or_lowered_version_gives_a_reason_and_lists_nothing(tmp_path: Path) -> None:
    """WCR-AC4"""
    root = minimal_package(tmp_path, version="0.3.0")
    notes(root, "0.1.0", "0.2.0", "0.4.0")
    same = change_report.build(entry_for(root, "0.3.0", "0.3.0", prev_rev=0, rev=1))
    assert same["reason"] == "version-not-moved" and same["entries"] == [] and same["revisions"] == []
    lowered = change_report.build(entry_for(root, "0.4.0", "0.3.0"))
    assert lowered["reason"] == "version-lowered" and lowered["entries"] == [] and lowered["revisions"] == []
    assert change_report.build(entry_for(root, "0.2.0", "0.3.0"))["reason"] is None


def test_json_and_text_forms_of_a_report(tmp_path: Path) -> None:
    """WCR-AC5: fixed JSON keys, and the text form of WCR-B6."""
    root = minimal_package(tmp_path, version="0.1.0")
    notes(root, "0.2.0")
    write(root, "outcome.json", {"revision": 3, "revisions": [
        {"revision": 2, "at": "2026-11-02T00:00:00Z", "origin": "improve", "note": "tightened"},
        {"revision": 3, "at": "2026-11-03T00:00:00Z", "origin": "owner", "note": None}]})
    rep = change_report.build(entry_for(root, "0.1.0", "0.3.0", prev_rev=1, rev=3))
    assert set(rep) == {"previous_version", "version", "entries", "revisions", "missing", "reason"}
    assert all(set(r) == {"revision", "at", "origin", "note"} for r in rep["revisions"])
    assert change_report.count(rep) == 1 and rep["reason"] is None
    lines = change_report.lines(rep)
    assert lines[0] == "0.1.0 -> 0.3.0"
    e = rep["entries"][0]
    assert f"  {e['id']} {e['kind']} not breaking: {e['subject']}" in lines
    assert "  revision 2: tightened" in lines
    assert "  missing: changes/0.3.0.json" in lines
    moved = change_report.build(entry_for(root, "0.2.0", "0.2.0"))
    assert change_report.lines(moved) == ["0.2.0 -> 0.2.0",
                                          "  no change notes are listed because the version did not move"]
    down = change_report.build(entry_for(root, "0.3.0", "0.2.0"))
    assert change_report.lines(down)[-1] == "  no change notes are listed because the version went down"


# -- the checks and the whole path (WUP-AC8, UPD-AC12, WCR-AC6, UPD-AC10) -----------------------------------------------


def caps() -> dict[str, Any]:
    r = default_registry()
    return {n: r.get(n).capabilities() for n in r.available()}


def cli(cwd: Path, *argv: str) -> tuple[int, Any, str]:
    out, err = io.StringIO(), io.StringIO()
    code = main(list(argv), registry=default_registry(), cwd=cwd, out=out, err=err)
    text = out.getvalue()
    return code, json.loads(text) if text.startswith("{") else text, err.getvalue()


def set_version(root: Path, version: str) -> None:
    plugin = json.loads((root / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    write(root, ".claude-plugin/plugin.json", {**plugin, "version": version})


def update_check(*flags: str) -> list[Any]:
    out = io.StringIO()
    upd.update(["--check", *flags], out=out, engine=ENGINE_ROOT)
    text = out.getvalue()
    return [json.loads(ln) for ln in text.splitlines()] if "--json" in flags else text.splitlines()


def test_upgrade_check_carries_the_report_under_changes_and_writes_nothing(repo: Path, tmp_path: Path) -> None:
    """WUP-AC8, WUP-AC1: JSON keys of WCR-B5, null without `previous` or registration, text form, read-only."""
    pkg = minimal_package(tmp_path / "src")
    assert cli(repo, "workflows", "register", str(pkg))[0] == 0
    set_version(pkg, "0.2.0")
    notes(pkg, "0.2.0")
    entries = reg.read_entries()
    entries[0]["version"] = "0.2.0"
    entries[0]["previous"] = {"version": "0.1.0", "workflow_version": "x", "outcome_revision": 1,
                              "seen_at": "2026-11-01T00:00:00Z"}
    reg.write_entries(entries)
    state = state_root_path(repo)

    def snapshot() -> tuple[dict[str, str], ...]:
        return hash_tree(pkg), hash_tree(home_path()), hash_tree(state) if state.exists() else {}

    before = snapshot()
    code, doc, err = cli(repo, "upgrade", "release-notes", "--check", "--format", "json")
    assert code == 0, err
    assert set(doc["changes"]) == REPORT_KEYS
    assert doc["changes"]["previous_version"] == "0.1.0" and doc["changes"]["version"] == "0.2.0"
    assert [e["id"] for e in doc["changes"]["entries"]] == ["E0.2.0-1"]
    code, text, err = cli(repo, "upgrade", "release-notes", "--check", "--format", "text")
    assert code == 0, err
    head = text.splitlines()[0]
    assert head == f"upgrade release-notes: engine unstamped to {constants.ENGINE_VERSION}"
    assert "0.1.0 -> 0.2.0" in text and "  E0.2.0-1 changed not breaking: the draft step" in text
    assert snapshot() == before

    entries = reg.read_entries()
    entries[0].pop("previous")
    reg.write_entries(entries)
    assert cli(repo, "upgrade", "release-notes", "--check", "--format", "json")[1]["changes"] is None
    bare = minimal_package(tmp_path / "other", name="plain-notes")
    assert cli(repo, "upgrade", str(bare), "--check", "--format", "json")[1]["changes"] is None


def _unchanged_version_entry(pkg: Path) -> None:
    """A `plugin` entry whose content moved under the same version."""
    got = reg.check_package(pkg, caps(), {"kind": "plugin", "name": "release-notes", "path": str(pkg)})
    write(pkg, "prompts/draft.md", "A changed prompt for {request}.\n")
    again = reg.check_package(pkg, caps(), got.entry)
    reg.write_entries([again.entry])
    assert "version-not-bumped" in {f.code for f in again.findings if f.severity == "warning"}


def test_an_unchanged_version_says_why_nothing_is_listed(repo: Path, tmp_path: Path) -> None:
    """UPD-AC12: `version-not-bumped` stays, and every output gives `version-not-moved` and lists nothing."""
    pkg = minimal_package(tmp_path / "src")
    notes(pkg, "0.2.0")
    _unchanged_version_entry(pkg)
    (line,) = [ln for ln in update_check("--json") if ln["kind"] == "changes"]
    assert line["reason"] == "version-not-moved" and line["entries"] == [] and line["revisions"] == []
    assert "no change notes are listed because the version did not move" in line["says"]
    assert any("because the version did not move" in ln for ln in update_check())
    doc = cli(repo, "upgrade", "release-notes", "--check", "--format", "json")[1]
    assert doc["changes"]["reason"] == "version-not-moved" and doc["changes"]["entries"] == []
    text = cli(repo, "upgrade", "release-notes", "--check", "--format", "text")[1]
    assert "no change notes are listed because the version did not move" in text


def test_a_lowered_version_says_so(repo: Path, tmp_path: Path) -> None:
    """UPD-AC12"""
    pkg = minimal_package(tmp_path / "src", version="0.1.0")
    got = reg.check_package(pkg, caps(), {"kind": "plugin", "name": "release-notes", "path": str(pkg)})
    set_version(pkg, "0.0.9")
    notes(pkg, "0.0.9")
    again = reg.check_package(pkg, caps(), got.entry)
    reg.write_entries([again.entry])
    (line,) = [ln for ln in update_check("--json") if ln["kind"] == "changes"]
    assert line["reason"] == "version-lowered" and line["entries"] == []
    doc = cli(repo, "upgrade", "release-notes", "--check", "--format", "json")[1]
    assert doc["changes"]["reason"] == "version-lowered"
    assert any("because the version went down" in ln for ln in update_check())


def test_the_whole_path_from_a_registration_to_the_three_outputs(repo: Path, tmp_path: Path) -> None:
    """WCR-AC6, UPD-AC10: a package at 0.1.0 replaced by one two versions later shows both files and three notes."""
    pkg = minimal_package(tmp_path / "src")
    assert cli(repo, "workflows", "register", str(pkg))[0] == 0
    set_version(pkg, "0.3.0")
    notes(pkg, "0.2.0", "0.3.0")
    outcome = json.loads((pkg / "outcome.json").read_text(encoding="utf-8"))
    outcome["revision"] = 4
    outcome["revisions"] = [{"revision": n, "at": f"2026-11-0{n}T00:00:00Z", "origin": "authored",
                             "note": f"revision note {n}"} for n in (2, 3, 4)]
    write(pkg, "outcome.json", outcome)
    reg.reinstall(None, caps())
    (entry,) = reg.read_entries()
    assert entry["previous"]["version"] == "0.1.0" and entry["version"] == "0.3.0"
    rep = change_report.build(entry)
    assert [(e["version"], e["id"]) for e in rep["entries"]] == [("0.2.0", "E0.2.0-1"), ("0.3.0", "E0.3.0-1")]
    assert [r["note"] for r in rep["revisions"]] == ["revision note 2", "revision note 3", "revision note 4"]
    assert rep["missing"] == [] and rep["reason"] is None
    row = cli(repo, "workflows", "list", "--json")[1]["workflows"][0]
    assert row["previous_version"] == "0.1.0" and row["changes_since_previous"] == 2
    (line,) = [ln for ln in update_check("--json") if ln["kind"] == "changes"]
    assert {k: line[k] for k in REPORT_KEYS} == rep
    assert cli(repo, "upgrade", "release-notes", "--check", "--format", "json")[1]["changes"] == rep
