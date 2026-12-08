"""The repository check reads the readable parts of a raised version (`.github/check-versions.py`, RLC-B1 to RLC-B9).

Each test builds a scratch git repository as `test_repository_versions.py` does and runs the script on a base and a
head. The comments name the spec criterion each test proves and the task's `AC 2`.
"""

from __future__ import annotations

import copy
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests.test_repository_versions import (
    bump,
    check,
    commit,
    manifest,
    notes_file,
    put,
    readable_notes,
    scratch,
)

Mutate = Callable[[dict[str, Any]], None]


def words(n: int) -> str:
    return " ".join(["word"] * n)


def raised(repo: Path, kind: str, mutate: Mutate | None = None) -> tuple[int, str, str]:
    """Seed a plugin at 1.0.0, raise it to 1.1.0 with readable notes changed by `mutate`; (exit, output, notes path)."""
    base = scratch(repo, kind)
    manifest(repo, kind, "1.1.0")
    notes = readable_notes("1.1.0", engine=kind == "eng")
    if mutate:
        mutate(notes)
    rel = f"plugins/{kind}/{notes_file(kind).format(v='1.1.0')}"
    put(repo, rel, notes)
    if kind == "eng":
        base_dir = "plugins/eng/engine"
        put(repo, f"{base_dir}/src/tempergraph/constants.py", 'ENGINE_VERSION = "1.1.0"\n')
        put(repo, f"{base_dir}/src/tempergraph/data/release.json", {"schema_version": 1, "engine_version": "1.1.0"})
        put(repo, f"{base_dir}/pyproject.toml", '[project]\nname = "tempergraph"\nversion = "1.1.0"\ndependencies = []\n')
    if kind == "pkg":
        put(repo, "plugins/pkg/stamp.json", {"workflow_version": "1.1.0+abcdef123456"})
    code, out = check(repo, base, commit(repo))
    return code, out, rel


def entry(notes: dict[str, Any]) -> dict[str, Any]:
    first: dict[str, Any] = notes["entries"][0]
    return first


# -- RLC-AC1 ----------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["eng", "pkg", "oth"])
def test_a_raised_version_with_every_readable_part_passes(repo: Path, kind: str) -> None:
    # RLC-AC1, AC 2
    def add_steps(notes: dict[str, Any]) -> None:
        e = entry(notes)
        e["breaking"], e["kind"] = True, "changed"
        e["migrate"] = {"action": "owner", "reason": "edit `run.x`"}
        e["note"] = "Edit `run.x` now."
        notes["release"]["upgrade"] = [{"text": "Edit `run.x`.", "ids": [e["id"]]}]

    code, out, _ = raised(repo, kind, add_steps)
    assert code == 0, out


# -- RLC-AC4: only a raised version is read ---------------------------------------------------------------------------


def test_a_version_that_is_not_raised_is_not_read_and_a_plugin_with_no_base_is_(repo: Path) -> None:
    # RLC-AC4, AC 2
    scratch(repo, "oth")
    put(repo, "plugins/oth/changes/1.0.0.json", {"schema_version": 1, "entries": [{"id": "E1.0.0-1"}]})
    base = commit(repo)
    put(repo, "plugins/oth/docs/a.md", "changed\n")  # not shipped content, the version stays
    code, out = check(repo, base, commit(repo))
    assert code == 0, out
    # no manifest at the base: the same notes are read as those of a raised version
    start = commit(repo)
    manifest(repo, "new", "0.0.1")
    put(repo, "plugins/new/changes/0.0.1.json", {"schema_version": 1, "entries": [{"id": "E0.0.1-1"}]})
    code, out = check(repo, start, commit(repo))
    assert code == 1 and "plugins/new/changes/0.0.1.json" in out, out


# -- RLC-AC5: a line and a group ----------------------------------------------------------------------------------------


def drop(key: str) -> Mutate:
    return lambda notes: entry(notes).pop(key)


def set_line(text: str) -> Mutate:
    return lambda notes: entry(notes).update(line=text)


@pytest.mark.parametrize("what", ["no line", "no group", "26 words", "201 characters"])
def test_an_entry_whose_line_or_group_is_missing_or_long_fails_naming_the_file_and_the_id(
        repo: Path, what: str) -> None:
    # RLC-AC5, AC 2
    mutate: Mutate = {
        "no line": drop("line"),
        "no group": drop("group"),
        "26 words": set_line(words(26)),
        "201 characters": set_line("a" * 201),
    }[what]
    code, out, rel = raised(repo, "oth", mutate)
    assert code == 1 and rel in out and "E1.1.0-1" in out, out


@pytest.mark.parametrize("line", [words(25), "a" * 200])
def test_a_line_of_25_words_or_200_characters_passes(repo: Path, line: str) -> None:
    # RLC-AC5, AC 2
    code, out, _ = raised(repo, "oth", set_line(line))
    assert code == 0, out


# -- RLC-AC6: a summary and a highlight -----------------------------------------------------------------------------


def release_of(mutate: Callable[[dict[str, Any]], None]) -> Mutate:
    return lambda notes: mutate(notes["release"])


@pytest.mark.parametrize("what", ["no release", "no summary", "81 words", "no highlight"])
def test_a_missing_release_summary_or_highlight_or_a_long_summary_fails_naming_the_file(
        repo: Path, what: str) -> None:
    # RLC-AC6, AC 2
    mutate: Mutate = {
        "no release": lambda notes: notes.pop("release"),
        "no summary": release_of(lambda r: r.pop("summary")),
        "81 words": release_of(lambda r: r.update(summary=words(81))),
        "no highlight": release_of(lambda r: r.update(highlights=[])),
    }[what]
    code, out, rel = raised(repo, "oth", mutate)
    assert code == 1 and rel in out, out


@pytest.mark.parametrize("highlights", [None, 3, True, "one text", {"a": "b"}], ids=["null", "number", "boolean", "text", "object"])
def test_a_highlights_value_that_is_not_a_list_fails_naming_the_file_and_no_traceback(
        repo: Path, highlights: Any) -> None:
    # RLC-AC6, AC 2
    code, out, rel = raised(repo, "oth", release_of(lambda r: r.update(highlights=highlights)))
    assert code == 1 and rel in out and "no highlight" in out, out
    assert "Traceback" not in out, out


def test_a_summary_of_80_words_passes(repo: Path) -> None:
    # RLC-AC6, AC 2
    code, out, _ = raised(repo, "oth", release_of(lambda r: r.update(summary=words(80))))
    assert code == 0, out


# -- RLC-AC7: the title and the intro of an engine version ---------------------------------------------------------


@pytest.mark.parametrize("what", ["no title", "13 words", "no intro", "61 words"])
def test_an_engine_version_without_a_title_or_intro_or_with_a_long_one_fails_naming_the_file(
        repo: Path, what: str) -> None:
    # RLC-AC7, AC 2
    mutate: Mutate = {
        "no title": release_of(lambda r: r.pop("title")),
        "13 words": release_of(lambda r: r.update(title=words(13))),
        "no intro": release_of(lambda r: r.pop("intro")),
        "61 words": release_of(lambda r: r.update(intro=words(61))),
    }[what]
    code, out, rel = raised(repo, "eng", mutate)
    assert code == 1 and rel in out, out


def test_an_engine_title_of_12_words_and_an_intro_of_60_pass_and_another_plugin_needs_neither(repo: Path) -> None:
    # RLC-AC7, AC 2
    code, out, _ = raised(repo, "eng", release_of(lambda r: r.update(title=words(12), intro=words(60))))
    assert code == 0, out


def test_another_plugin_with_no_title_and_no_intro_passes(repo: Path) -> None:
    # RLC-AC7, AC 2
    notes = readable_notes("1.1.0")
    assert "title" not in notes["release"] and "intro" not in notes["release"]
    code, out, _ = raised(repo, "pkg")
    assert code == 0, out


# -- RLC-AC8: what to do when upgrading -----------------------------------------------------------------------------


def make_breaking(notes: dict[str, Any]) -> None:
    e = entry(notes)
    e["kind"], e["breaking"] = "changed", True


def make_owner(notes: dict[str, Any]) -> None:
    entry(notes)["migrate"] = {"action": "owner", "reason": "do it by hand"}


def step(text: str | None, ids: list[str]) -> Mutate:
    def put_step(notes: dict[str, Any]) -> None:
        item: dict[str, Any] = {"ids": ids}
        if text is not None:
            item["text"] = text
        notes["release"]["upgrade"] = [item]

    return put_step


@pytest.mark.parametrize("what", ["breaking", "owner", "no text", "unknown id"])
def test_a_note_no_step_names_or_a_step_naming_an_unknown_id_fails_naming_the_file_and_the_id(
        repo: Path, what: str) -> None:
    # RLC-AC8, VER-AC15, AC 2
    def mutate(notes: dict[str, Any]) -> None:
        if what == "breaking":
            make_breaking(notes)
        elif what == "owner":
            make_owner(notes)
        elif what == "no text":
            make_owner(notes)
            step(None, ["E1.1.0-1"])(notes)
        else:
            step("Do it.", ["E9.9.9-9"])(notes)

    code, out, rel = raised(repo, "oth", mutate)
    expected = "E9.9.9-9" if what == "unknown id" else "E1.1.0-1"
    assert code == 1 and rel in out and expected in out, out


def test_an_action_note_named_by_a_step_with_a_text_passes(repo: Path) -> None:
    # RLC-AC8, AC 2
    def mutate(notes: dict[str, Any]) -> None:
        make_owner(notes)
        step("Do it by hand.", ["E1.1.0-1"])(notes)

    code, out, _ = raised(repo, "oth", mutate)
    assert code == 0, out


# -- RLC-AC9: a code span that the notes do not state ---------------------------------------------------------------


def test_a_line_with_a_code_span_its_entry_lacks_fails_naming_the_file_and_the_span(repo: Path) -> None:
    # RLC-AC9, AC 2
    code, out, rel = raised(repo, "oth", set_line("Adds `--nowhere` to the command."))
    assert code == 1 and rel in out and "--nowhere" in out, out


def test_a_summary_with_a_code_span_no_entry_holds_fails_naming_the_file_and_the_span(repo: Path) -> None:
    # RLC-AC9, AC 2
    code, out, rel = raised(repo, "oth", release_of(lambda r: r.update(summary="Adds `--ghost` to a command.")))
    assert code == 1 and rel in out and "--ghost" in out, out


def test_a_highlight_whose_code_span_is_in_another_entrys_note_passes(repo: Path) -> None:
    # RLC-AC9, AC 2
    def mutate(notes: dict[str, Any]) -> None:
        second = copy.deepcopy(entry(notes))
        second.update(id="E1.1.0-2", note="A second thing takes `--other`.", line="A second thing.")
        notes["entries"].append(second)
        notes["release"]["highlights"] = ["The `--other` option."]

    code, out, _ = raised(repo, "oth", mutate)
    assert code == 0, out


def test_a_line_whose_code_span_is_in_its_own_entrys_note_passes(repo: Path) -> None:
    # RLC-AC9, AC 2
    def mutate(notes: dict[str, Any]) -> None:
        entry(notes)["note"] = "Adds `--here`."
        entry(notes)["line"] = "Adds `--here`."

    code, out, _ = raised(repo, "oth", mutate)
    assert code == 0, out


# -- RLC-AC1: this repository's own engine notes ---------------------------------------------------------------------


def test_the_engine_notes_of_the_current_version_pass_the_check(repo: Path) -> None:
    # RLC-AC1, AC 2
    from tempergraph.constants import ENGINE_VERSION
    from tests.conftest import SRC

    own = json.loads((SRC / "data" / "changelog" / f"{ENGINE_VERSION}.json").read_text(encoding="utf-8"))
    base = scratch(repo, "eng", eng="0.0.1")
    bump(repo, "eng", ENGINE_VERSION, notes=False)
    put(repo, f"plugins/eng/{notes_file('eng').format(v=ENGINE_VERSION)}", own)
    code, out = check(repo, base, commit(repo))
    assert code == 0, out


# -- RLC-AC3: notes with none of the parts are read like any other --------------------------------------------------


def test_a_childs_notes_with_no_line_no_group_and_no_release_are_read_for_their_rules(tmp_path: Path) -> None:
    # RLC-AC3, AC 2
    from tempergraph.package.changelog import child_notes

    detect = [{"kind": "field", "path": "old"}]
    (tmp_path / "changes").mkdir()
    (tmp_path / "changes" / "2.0.0.json").write_text(json.dumps({
        "schema_version": 1,
        "entries": [{"id": "E2.0.0-1", "audience": "workflow", "kind": "changed", "breaking": True,
                     "surface": "spec_field", "subject": "x", "detect": detect,
                     "migrate": {"action": "owner", "reason": "r"}, "note": "n"}],
    }), encoding="utf-8")
    got = child_notes(tmp_path)
    assert len(got) == 1
    assert got[0]["detect"] == detect and got[0]["migrate"]["action"] == "owner"
