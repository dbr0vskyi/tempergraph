"""The version facts held together by tests: the four places of the engine version (VER-B30), the catalog that
states no version (VER-B31), the rise of a changelog file's version (VER-B32) and the "Versions" section of
CONTRIBUTING.md (AC 8)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from tempergraph.package import changelog

from .conftest import REPO_ROOT

ENGINE_PLUGIN = REPO_ROOT / "plugins" / "tempergraph"
CATALOG = REPO_ROOT / ".claude-plugin" / "marketplace.json"


# -- VER-B30: the four places of the engine version -------------------------------------------------------------


def engine_places(plugin: Path) -> dict[str, str]:
    manifest = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
    constants = (plugin / "engine" / "src" / "tempergraph" / "constants.py").read_text()
    pyproject = (plugin / "engine" / "pyproject.toml").read_text()
    release = json.loads((plugin / "engine" / "src" / "tempergraph" / "data" / "release.json").read_text())
    const = re.search(r'^ENGINE_VERSION\s*=\s*"([^"]+)"', constants, re.M)
    proj = re.search(r'^version\s*=\s*"([^"]+)"', pyproject, re.M)
    return {
        "plugin.json": manifest,
        "constants.py": const.group(1) if const else "<missing>",
        "pyproject.toml": proj.group(1) if proj else "<missing>",
        "release.json": str(release["engine_version"]),
    }


def differing_places(plugin: Path) -> list[str]:
    places = engine_places(plugin)
    want = places["plugin.json"]
    return [f"{name} states {version}, plugin.json states {want}"
            for name, version in places.items() if name != "plugin.json" and version != want]


def scratch_plugin(root: Path, **versions: str) -> Path:
    v = {"plugin": "1.2.3", "constants": "1.2.3", "pyproject": "1.2.3", "release": "1.2.3", **versions}
    base = root / "plugins" / "tempergraph"
    (base / ".claude-plugin").mkdir(parents=True)
    (base / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "tempergraph", "version": v["plugin"]}))
    src = base / "engine" / "src" / "tempergraph"
    (src / "data").mkdir(parents=True)
    (src / "constants.py").write_text(f'ENGINE_VERSION = "{v["constants"]}"\n')
    (base / "engine" / "pyproject.toml").write_text(f'[project]\nname = "x"\nversion = "{v["pyproject"]}"\n')
    (src / "data" / "release.json").write_text(json.dumps({"engine_version": v["release"], "released_at": None}))
    return base


def test_the_four_places_of_the_engine_version_agree_in_this_repository() -> None:  # VER-AC16, AC 1
    assert differing_places(ENGINE_PLUGIN) == []


def test_the_engine_version_has_a_change_note_with_an_entry() -> None:  # VER-B21, AC 9
    version = engine_places(ENGINE_PLUGIN)["plugin.json"]
    note = ENGINE_PLUGIN / "engine" / "src" / "tempergraph" / "data" / "changelog" / f"{version}.json"
    assert note.is_file(), f"no change note for {version}"
    assert json.loads(note.read_text())["entries"]


def test_four_equal_places_give_no_difference(tmp_path: Path) -> None:  # VER-AC16, AC 1
    assert differing_places(scratch_plugin(tmp_path)) == []


@pytest.mark.parametrize(("place", "key"), [("constants.py", "constants"), ("pyproject.toml", "pyproject"),
                                            ("release.json", "release")])
def test_a_place_that_differs_is_named_with_both_versions(tmp_path: Path, place: str, key: str) -> None:
    # VER-AC16, AC 1
    lines = differing_places(scratch_plugin(tmp_path, **{key: "9.9.9"}))
    assert len(lines) == 1
    assert place in lines[0] and "9.9.9" in lines[0] and "1.2.3" in lines[0]


# -- VER-B31: the catalog states no version ---------------------------------------------------------------------


def catalog_versions(catalog: Path) -> list[str]:
    plugins: list[dict[str, Any]] = json.loads(catalog.read_text())["plugins"]
    return [f"{p['name']} states a version ({p['version']}) in the catalog" for p in plugins if "version" in p]


def test_the_catalog_of_this_repository_states_no_version() -> None:  # VER-AC17, AC 7
    assert catalog_versions(CATALOG) == []


def test_a_catalog_entry_with_a_version_is_named(tmp_path: Path) -> None:  # VER-AC17, AC 7
    cat = tmp_path / "marketplace.json"
    cat.write_text(json.dumps({"plugins": [
        {"name": "alpha", "source": "./a", "description": "d"},
        {"name": "beta", "source": "./b", "description": "d", "version": "1.0.0"}]}))
    lines = catalog_versions(cat)
    assert len(lines) == 1 and "beta" in lines[0] and "alpha" not in lines[0]


def test_a_catalog_of_name_source_and_description_passes(tmp_path: Path) -> None:  # VER-AC17, AC 7
    cat = tmp_path / "marketplace.json"
    cat.write_text(json.dumps({"plugins": [{"name": "alpha", "source": "./a", "description": "d"}]}))
    assert catalog_versions(cat) == []


# -- VER-B32: a file's version rises by what its entries call for -----------------------------------------------


def required_rise(entries: list[dict[str, Any]], previous: tuple[int, int, int]) -> str:
    """The part a release must raise over `previous`: major, minor or patch (VER-B32)."""
    if any(e.get("breaking") for e in entries):
        return "minor" if previous[0] == 0 else "major"
    if any(e.get("kind") in ("added", "deprecated") for e in entries):
        return "minor"
    return "patch"


def rise_problems(files: list[tuple[tuple[int, int, int], Path]]) -> list[str]:
    out = []
    for (prev, _), (cur, path) in zip(files, files[1:], strict=False):
        need = required_rise(json.loads(path.read_text())["entries"], prev)
        floor = {"major": (prev[0] + 1, 0, 0), "minor": (prev[0], prev[1] + 1, 0),
                 "patch": (prev[0], prev[1], prev[2] + 1)}[need]
        if cur < floor:
            out.append(f"{path.name}: {need} part must rise over {'.'.join(map(str, prev))}")
    return out


def scratch_changelog(root: Path, files: dict[str, list[dict[str, Any]]]) -> list[tuple[tuple[int, int, int], Path]]:
    root.mkdir(parents=True, exist_ok=True)
    for version, entries in files.items():
        (root / f"{version}.json").write_text(
            json.dumps({"schema_version": 1, "engine_version": version, "entries": entries}))
    return changelog.releases(root)


def test_every_shipped_changelog_file_rises_as_its_entries_call_for() -> None:  # VER-AC18, AC 8
    assert rise_problems(changelog.releases()) == []


def test_the_running_engine_versions_change_note_exists_and_its_rise_is_right() -> None:  # VER-AC18, AC 9
    from tempergraph.constants import ENGINE_VERSION

    found = [p for _, p in changelog.releases() if p.stem == ENGINE_VERSION]
    assert len(found) == 1, f"no change note for {ENGINE_VERSION}"
    entries = json.loads(found[0].read_text())["entries"]
    assert entries
    for e in entries:
        assert changelog.entry_problems(e) == [], e["id"]
    assert rise_problems(changelog.releases()) == []


def test_no_changelog_file_is_above_the_engine_version() -> None:  # VER-AC18, VER-AC16, AC 4
    from tempergraph.constants import ENGINE_VERSION

    running = tuple(int(p) for p in ENGINE_VERSION.split("."))
    files = changelog.releases()
    assert all(version <= running for version, _ in files)
    assert files[-1][0] == running and files[-1][1].stem == ENGINE_VERSION


def test_the_engine_change_notes_hold_their_release_content() -> None:  # RLC-AC1, AC 4
    import importlib.util

    from tempergraph.constants import ENGINE_VERSION

    spec = importlib.util.spec_from_file_location("check_versions", REPO_ROOT / ".github" / "check-versions.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    note = ENGINE_PLUGIN / "engine" / "src" / "tempergraph" / "data" / "changelog" / f"{ENGINE_VERSION}.json"
    assert module.content_problems(json.loads(note.read_text()), True) == []


def test_a_change_note_adds_the_command_killed_pause_with_a_minor_rise() -> None:  # AC 9, VER-B32
    found = []
    for version, path in changelog.releases():
        entries = json.loads(path.read_text())["entries"]
        if any(e.get("kind") == "added" and "command_killed" in e.get("note", "") for e in entries):
            found.append(version)
    assert found, "no change note of kind added names command_killed"
    assert any(v >= (0, 7, 0) for v in found)


def test_a_breaking_entry_that_raises_only_the_patch_part_fails(tmp_path: Path) -> None:  # VER-AC18, AC 8
    files = scratch_changelog(tmp_path / "a", {"1.0.0": [{"kind": "changed", "breaking": False}],
                                               "1.0.1": [{"kind": "tightened", "breaking": True}]})
    assert len(rise_problems(files)) == 1 and "1.0.1.json" in rise_problems(files)[0]


def test_a_breaking_entry_while_the_major_part_is_zero_needs_the_minor_part(tmp_path: Path) -> None:
    # VER-AC18, AC 8
    bad = scratch_changelog(tmp_path / "a", {"0.1.0": [{"kind": "changed", "breaking": False}],
                                             "0.1.1": [{"kind": "tightened", "breaking": True}]})
    good = scratch_changelog(tmp_path / "b", {"0.1.0": [{"kind": "changed", "breaking": False}],
                                              "0.2.0": [{"kind": "tightened", "breaking": True}]})
    assert rise_problems(bad) != [] and rise_problems(good) == []


def test_an_added_entry_that_raises_only_the_patch_part_fails(tmp_path: Path) -> None:  # VER-AC18, AC 8
    files = scratch_changelog(tmp_path / "a", {"1.0.0": [{"kind": "changed", "breaking": False}],
                                               "1.0.1": [{"kind": "added", "breaking": False}]})
    assert len(rise_problems(files)) == 1


def test_a_correct_rise_passes_and_the_first_file_has_no_predecessor(tmp_path: Path) -> None:
    # VER-AC18, AC 8
    files = scratch_changelog(tmp_path / "a", {"1.0.0": [{"kind": "tightened", "breaking": True}],
                                               "1.1.0": [{"kind": "added", "breaking": False}],
                                               "1.1.1": [{"kind": "behaviour", "breaking": False}],
                                               "2.0.0": [{"kind": "removed", "breaking": True}]})
    assert rise_problems(files) == []


# -- AC 4, AC 6: the change notes of the packages and the monitor ------------------------------------------------

NOTED = [("temperspec-tgraph", "0.10.0"), ("release-notes-tgraph", "0.1.1"), ("doc-refresh-tgraph", "0.1.1"),
         ("tempergraph-monitor", "0.4.1")]
PACKAGES = ["temperspec-tgraph", "release-notes-tgraph", "doc-refresh-tgraph"]


@pytest.mark.parametrize(("name", "version"), NOTED)
def test_a_plugin_states_its_new_version_and_its_change_notes(name: str, version: str) -> None:
    # VER-AC15, VER-AC7, AC 4, AC 6, AC 13, VER-B32
    root = REPO_ROOT / "plugins" / name
    assert json.loads((root / ".claude-plugin" / "plugin.json").read_text())["version"] == version
    notes = json.loads((root / "changes" / f"{version}.json").read_text())
    assert notes["schema_version"] == 1
    entries = notes["entries"]
    assert entries
    assert [e["id"] for e in entries] == [f"E{version}-{n}" for n in range(1, len(entries) + 1)]
    for e in entries:
        assert changelog.entry_problems(e) == [], e["id"]


def test_the_temperspec_note_names_the_outcome_revisions() -> None:  # VER-AC15, VER-AC7, AC 4
    notes = json.loads((REPO_ROOT / "plugins" / "temperspec-tgraph" / "changes" / "0.2.0.json").read_text())
    assert any("outcome" in e["note"].lower() and re.search(r"\d+", e["note"]) for e in notes["entries"])


# -- AC 5: the packages are stamped on the engine of this repository ------------------------------------------


@pytest.mark.parametrize("name", PACKAGES)
def test_a_package_is_stamped_on_the_new_engine(name: str) -> None:  # VER-AC7, AC 5
    from tempergraph.constants import ENGINE_VERSION

    root = REPO_ROOT / "plugins" / name
    stamp = json.loads((root / "stamp.json").read_text())
    manifest = json.loads((root / ".claude-plugin" / "plugin.json").read_text())["version"]
    assert stamp["workflow_version"].split("+")[0] == manifest
    assert stamp["engine_version"] == ENGINE_VERSION
    known = {e["id"] for _, p in changelog.releases() for e in json.loads(p.read_text())["entries"]}
    assert {a["id"] for a in stamp["entries_applied"]} <= known


# -- AC 8: the "Versions" section of CONTRIBUTING.md ------------------------------------------------------------


def test_contributing_has_the_versions_headings_in_order_after_section_six() -> None:  # AC 8
    text = (REPO_ROOT / "CONTRIBUTING.md").read_text()
    lines = text.splitlines()
    wanted = ["## Versions", "### One version for each plugin", "### What raises which part",
              "### Where change notes live", "### The build digest stays a suffix"]
    at = []
    for heading in wanted:
        assert heading in lines, f"CONTRIBUTING.md lacks the heading {heading!r}"
        at.append(lines.index(heading))
    assert at == sorted(at)
    assert at[0] > lines.index("## 6. Licence and conduct")
