"""The report of what changed between the version a registry entry saw before and the one it sees now (WCR-B1 to WCR-B4)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.package import change_report

from .fixtures.packages import change_notes, minimal_package, write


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
