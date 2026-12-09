"""The change notes of a released version stay as released (`.github/check-versions.py`, RLC-B14, issue #537).

A version is released at the base when the plugin has a manifest at the base and the version is not higher than the
manifest's version there. Each test builds a scratch git repository, commits a base and a head, and runs the script
on the two revisions. The comments name the criterion of the task (`AC <n>`) and of the spec (`RLC-AC14`).
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import REPO_ROOT
from tests.test_repository_versions import (
    SCRIPT,
    SHIPPED,
    bump,
    check,
    commit,
    git,
    notes_file,
    put,
    readable_notes,
    scratch,
)

KINDS = ["eng", "pkg", "oth"]


def released(repo: Path, kind: str) -> str:
    """A base where 1.0.0 was released and the plugin is at 1.1.0: both versions are released at that base."""
    scratch(repo, kind)
    bump(repo, kind, "1.1.0")
    return commit(repo)


def raise_head(repo: Path, kind: str) -> None:
    """Raise the head to 1.2.0 with its notes, so that the version check of shipped content passes and only the rule of
    released notes is left to fail (the engine's notes are shipped content, VER-B19)."""
    bump(repo, kind, "1.2.0")


def rel(kind: str, version: str) -> str:
    return f"plugins/{kind}/{notes_file(kind).format(v=version)}"


def notes(repo: Path, kind: str, version: str) -> dict[str, Any]:
    doc: dict[str, Any] = json.loads((repo / rel(kind, version)).read_text(encoding="utf-8"))
    return doc


def second_entry(version: str) -> dict[str, Any]:
    entry = copy.deepcopy(readable_notes(version)["entries"][0])
    entry["id"] = f"E{version}-2"
    return entry


# -- AC 1: a new entry in the notes of a released version fails, naming the file and the id ----------------------


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("version", ["1.0.0", "1.1.0"])
def test_a_new_entry_in_the_notes_of_a_released_version_fails_naming_the_file_and_the_id(
        repo: Path, kind: str, version: str) -> None:
    # AC 1, RLC-AC14
    base = released(repo, kind)
    doc = notes(repo, kind, version)
    doc["entries"].append(second_entry(version))
    put(repo, rel(kind, version), doc)
    raise_head(repo, kind)
    code, out = check(repo, base, commit(repo))
    assert code == 1, out
    assert rel(kind, version) in out and f"E{version}-2" in out and "added" in out, out


def test_new_notes_for_an_old_version_fail_naming_each_entry(repo: Path) -> None:
    # AC 1, RLC-AC14
    base = released(repo, "eng")
    put(repo, rel("eng", "0.9.0"), readable_notes("0.9.0", engine=True))
    raise_head(repo, "eng")
    code, out = check(repo, base, commit(repo))
    assert code == 1 and rel("eng", "0.9.0") in out and "E0.9.0-1" in out, out


def test_a_new_entry_fails_even_when_the_head_raises_the_version(repo: Path) -> None:
    # AC 1, RLC-AC14: the note belongs in the notes of the raised version, not in those of the released one
    base = released(repo, "eng")
    bump(repo, "eng", "1.2.0")
    doc = notes(repo, "eng", "1.1.0")
    doc["entries"].append(second_entry("1.1.0"))
    put(repo, rel("eng", "1.1.0"), doc)
    code, out = check(repo, base, commit(repo))
    assert code == 1 and rel("eng", "1.1.0") in out and "E1.1.0-2" in out, out


# -- AC 2: an entry removed from the notes of a released version fails the same way -----------------------------


@pytest.mark.parametrize("kind", KINDS)
def test_an_entry_removed_from_the_notes_of_a_released_version_fails_naming_the_file_and_the_id(
        repo: Path, kind: str) -> None:
    # AC 2, RLC-AC14
    scratch(repo, kind)
    doc = notes(repo, kind, "1.0.0")
    doc["entries"].append(second_entry("1.0.0"))
    put(repo, rel(kind, "1.0.0"), doc)
    bump(repo, kind, "1.1.0")
    base = commit(repo)
    doc["entries"] = doc["entries"][:1]
    put(repo, rel(kind, "1.0.0"), doc)
    raise_head(repo, kind)
    code, out = check(repo, base, commit(repo))
    assert code == 1, out
    assert rel(kind, "1.0.0") in out and "E1.0.0-2" in out and "removed" in out, out


def test_the_notes_file_of_a_released_version_removed_fails_naming_its_entries(repo: Path) -> None:
    # AC 2, RLC-AC14
    base = released(repo, "pkg")
    put(repo, rel("pkg", "1.0.0"), None)
    raise_head(repo, "pkg")
    code, out = check(repo, base, commit(repo))
    assert code == 1 and rel("pkg", "1.0.0") in out and "E1.0.0-1" in out, out


def two_entries_released(repo: Path, kind: str) -> str:
    """A base at 1.1.0 whose released notes of 1.0.0 hold two entries."""
    scratch(repo, kind)
    doc = notes(repo, kind, "1.0.0")
    doc["entries"].append(second_entry("1.0.0"))
    put(repo, rel(kind, "1.0.0"), doc)
    bump(repo, kind, "1.1.0")
    return commit(repo)


@pytest.mark.parametrize("kind", KINDS)
def test_an_entry_repeated_in_the_notes_of_a_released_version_fails_naming_the_id(repo: Path, kind: str) -> None:
    # AC 1, RLC-AC14: a repeated id is a note added, though the set of ids is the same
    base = two_entries_released(repo, kind)
    doc = notes(repo, kind, "1.0.0")
    doc["entries"].append(copy.deepcopy(doc["entries"][1]))
    put(repo, rel(kind, "1.0.0"), doc)
    raise_head(repo, kind)
    code, out = check(repo, base, commit(repo))
    assert code == 1, out
    assert rel(kind, "1.0.0") in out and "entry E1.0.0-2 appears 2 times" in out, out


def test_the_entries_of_released_notes_put_in_another_order_fail(repo: Path) -> None:
    # AC 4, RLC-AC14: the order is what a reader of the notes sees, not wording (RLC-B10 changes no other field)
    base = two_entries_released(repo, "eng")
    doc = notes(repo, "eng", "1.0.0")
    doc["entries"].reverse()
    put(repo, rel("eng", "1.0.0"), doc)
    raise_head(repo, "eng")
    code, out = check(repo, base, commit(repo))
    assert code == 1 and rel("eng", "1.0.0") in out and "the order of the entries changes" in out, out


@pytest.mark.parametrize("broken", ["{not json", "[]"])
def test_released_notes_that_do_not_parse_at_the_base_fail_naming_the_base_problem(repo: Path, broken: str) -> None:
    # AC 1, AC 2, RLC-AC14: the head's change cannot be judged, and no head entry is reported as added
    scratch(repo, "oth")
    put(repo, rel("oth", "1.0.0"), broken)
    bump(repo, "oth", "1.1.0")
    base = commit(repo)
    put(repo, rel("oth", "1.0.0"), readable_notes("1.0.0"))
    raise_head(repo, "oth")
    code, out = check(repo, base, commit(repo))
    assert code == 1 and rel("oth", "1.0.0") in out and "at the base cannot be read" in out, out
    assert "added" not in out, out


# -- AC 3: the notes of a raised version, and a change that touches no notes file, are judged as before ----------


@pytest.mark.parametrize("kind", KINDS)
def test_a_new_entry_in_the_notes_of_the_raised_version_passes(repo: Path, kind: str) -> None:
    # AC 3, RLC-AC14
    base = released(repo, kind)
    bump(repo, kind, "1.2.0")
    doc = notes(repo, kind, "1.2.0")
    doc["entries"].append(second_entry("1.2.0"))
    put(repo, rel(kind, "1.2.0"), doc)
    code, out = check(repo, base, commit(repo))
    assert code == 0, out


def test_a_note_added_to_a_version_raised_on_a_branch_and_not_yet_at_the_base_passes(repo: Path) -> None:
    # AC 3, RLC-AC14: the base (main) is at 1.1.0, the branch raised 1.2.0 earlier and adds a second note now
    base = released(repo, "eng")
    bump(repo, "eng", "1.2.0")
    commit(repo)
    doc = notes(repo, "eng", "1.2.0")
    doc["entries"].append(second_entry("1.2.0"))
    put(repo, rel("eng", "1.2.0"), doc)
    put(repo, f"plugins/eng/{SHIPPED['eng']}", "changed again\n")
    code, out = check(repo, base, commit(repo))
    assert code == 0, out


@pytest.mark.parametrize("kind", KINDS)
def test_a_change_that_touches_no_notes_file_is_judged_as_before(repo: Path, kind: str) -> None:
    # AC 3, RLC-AC14
    base = released(repo, kind)
    put(repo, f"plugins/{kind}/{SHIPPED[kind]}", "changed\n")
    code, out = check(repo, base, commit(repo))
    assert code == 1 and "shipped content changed and the version is not higher" in out, out
    assert "released" not in out, out
    git(repo, "checkout", base, "--", f"plugins/{kind}/{SHIPPED[kind]}")
    put(repo, f"plugins/{kind}/docs/a.md", "changed\n")
    code, out = check(repo, base, commit(repo))
    assert code == 0, out


def test_a_head_behind_a_base_that_released_more_notes_passes(repo: Path) -> None:
    # AC 3, RLC-AC14: the base (main) released 1.1.1 after the head forked at 1.1.0 and raised 1.2.0; the head never
    # held the notes of 1.1.1, so it removed none of them
    fork = released(repo, "eng")
    bump(repo, "eng", "1.1.1")
    base = commit(repo)
    git(repo, "checkout", "-q", "-b", "side", fork)
    bump(repo, "eng", "1.2.0")
    code, out = check(repo, base, commit(repo))
    assert code == 0, out


def test_a_plugin_with_no_manifest_at_the_base_has_no_released_version(repo: Path) -> None:
    # AC 3, RLC-AC14
    base = commit(repo)
    scratch(repo, "pkg")
    doc = notes(repo, "pkg", "1.0.0")
    doc["entries"].append(second_entry("1.0.0"))
    put(repo, rel("pkg", "1.0.0"), doc)
    code, out = check(repo, base, commit(repo))
    assert code == 0, out


# -- AC 4: a wording edit of a released note may change its `line`, its `group` and the `release`, nothing else --


@pytest.mark.parametrize("kind", KINDS)
def test_a_new_line_group_and_release_in_released_notes_pass(repo: Path, kind: str) -> None:
    # AC 4, RLC-AC14 (RLC-B10: the release-content skill writes these three and no other field)
    base = released(repo, kind)
    doc = notes(repo, kind, "1.0.0")
    doc["entries"][0]["line"] = "A new thing, said again for a reader."
    doc["entries"][0]["group"] = "Other things"
    doc["release"]["summary"] = "One change, summed up again."
    put(repo, rel(kind, "1.0.0"), doc)
    raise_head(repo, kind)
    code, out = check(repo, base, commit(repo))
    assert code == 0, out


def test_release_content_added_to_released_notes_that_had_none_passes(repo: Path) -> None:
    # AC 4, RLC-AC14 (RLC-B3: older notes hold no release content and may be given it)
    scratch(repo, "eng")
    bare = notes(repo, "eng", "1.0.0")
    for entry in bare["entries"]:
        del entry["line"], entry["group"]
    del bare["release"]
    put(repo, rel("eng", "1.0.0"), bare)
    bump(repo, "eng", "1.1.0")
    base = commit(repo)
    put(repo, rel("eng", "1.0.0"), readable_notes("1.0.0", engine=True))
    raise_head(repo, "eng")
    code, out = check(repo, base, commit(repo))
    assert code == 0, out


@pytest.mark.parametrize(("field", "value"), [
    ("subject", "Another thing."),
    ("note", "Another thing is added."),
    ("kind", "behaviour"),
    ("breaking", True),
    ("migrate", {"action": "owner", "reason": "a person decides"}),
    ("proof", ["X-AC1"]),
])
def test_another_field_of_a_released_note_changed_fails_naming_the_file_the_id_and_the_field(
        repo: Path, field: str, value: Any) -> None:
    # AC 4, RLC-AC14
    base = released(repo, "oth")
    doc = notes(repo, "oth", "1.0.0")
    doc["entries"][0][field] = value
    put(repo, rel("oth", "1.0.0"), doc)
    raise_head(repo, "oth")
    code, out = check(repo, base, commit(repo))
    assert code == 1, out
    assert rel("oth", "1.0.0") in out and "E1.0.0-1" in out and f"`{field}`" in out, out


def test_a_top_level_field_of_released_notes_changed_fails_naming_it(repo: Path) -> None:
    # AC 4, RLC-AC14
    base = released(repo, "eng")
    doc = notes(repo, "eng", "1.0.0")
    doc["engine_version"] = "1.0.1"
    put(repo, rel("eng", "1.0.0"), doc)
    raise_head(repo, "eng")
    code, out = check(repo, base, commit(repo))
    assert code == 1 and rel("eng", "1.0.0") in out and "`engine_version`" in out, out


def test_released_notes_that_no_longer_parse_fail_naming_the_file(repo: Path) -> None:
    # AC 4, RLC-AC14
    base = released(repo, "pkg")
    put(repo, rel("pkg", "1.0.0"), "{not json")
    raise_head(repo, "pkg")
    code, out = check(repo, base, commit(repo))
    assert code == 1 and rel("pkg", "1.0.0") in out, out


# -- where the rule is stated (AC 1, AC 4) ---------------------------------------------------------------------


def test_the_script_and_contributing_state_the_rule() -> None:
    # AC 1, AC 4
    doc = SCRIPT.read_text(encoding="utf-8")
    contributing = (REPO_ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
    for text in (doc, contributing):
        assert "released at the base" in text
        assert "not higher than" in text
        assert "`line`" in text and "`group`" in text and "`release`" in text
