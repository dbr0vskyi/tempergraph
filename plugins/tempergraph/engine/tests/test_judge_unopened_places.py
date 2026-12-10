"""The files a finding cites and the files a judge session opened (JUO-B1, JUO-B2, JUO-B3)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tempergraph.run.unopened import cited_files, counted, opened_files


@pytest.fixture
def ws(tmp_path: Path) -> Path:
    for rel in ("src/a.py", "docs/b.md", "a.py", "gen/out.py", "src/c.py"):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x\n", encoding="utf-8")
    return tmp_path


def test_juo_ac1_place_with_a_range_and_a_second_file_in_a_sentence_of_fix(ws: Path) -> None:  # JUO-AC1
    got = cited_files("src/a.py:10-20", "open `docs/b.md` lines 4 to 9.", ws)
    assert got == ["src/a.py", "docs/b.md"]


def test_juo_ac1_the_longest_path_wins(ws: Path) -> None:  # JUO-AC1
    assert cited_files("src/a.py", "", ws) == ["src/a.py"]


def test_juo_ac1_an_absolute_path_inside_the_workspace_is_found(ws: Path) -> None:  # JUO-AC1
    assert cited_files(f"{ws}/src/a.py:3", "", ws) == ["src/a.py"]


def test_juo_ac1_a_file_is_listed_once(ws: Path) -> None:  # JUO-AC1
    assert cited_files("src/a.py", "see src/a.py:4", ws) == ["src/a.py"]


@pytest.mark.parametrize("place, fix", [
    ("src/", ""),
    ("", "rewrite src/*.py"),
    ("nowhere.py", "missing/x.py"),
    ("/etc/passwd", "../outside.py"),
    ("", ""),
])
def test_juo_ac1_folders_globs_missing_and_outside_paths_cite_nothing(ws: Path, place: str, fix: str) -> None:  # JUO-AC1
    assert cited_files(place, fix, ws) == []


def test_juo_ac1_a_file_a_judge_may_skip_pattern_leaves_out_cites_nothing(ws: Path) -> None:  # JUO-AC1
    assert cited_files("gen/out.py", "", ws, skip=("gen/**",)) == []
    assert cited_files("gen/out.py src/a.py", "", ws, skip=("gen/**",)) == ["src/a.py"]


def call(name: str, capability: str | None, target: str | None, ok: bool = True) -> dict[str, Any]:
    return {"name": name, "capability": capability, "target": target, "ok": ok}


def test_juo_ac2_a_read_opens_its_file_and_a_search_and_a_listing_open_none(ws: Path) -> None:  # JUO-AC2
    calls = [call("Read", "read", "a.py"), call("Grep", "search", "foo"), call("Glob", "list", "src")]
    assert opened_files(calls, ws, can_read=True, changed=("x.txt",)) == frozenset({"a.py"})


def test_juo_ac2_a_read_that_ended_with_an_error_opens_nothing(ws: Path) -> None:  # JUO-AC2
    calls = [call("Read", "read", "src/c.py", ok=False), call("Grep", "search", "foo")]
    assert opened_files(calls, ws, can_read=True, changed=("x.txt",)) == frozenset()


def test_juo_ac2_an_absolute_target_inside_the_workspace_is_the_relative_file(ws: Path) -> None:  # JUO-AC2
    got = opened_files([call("Read", "read", str(ws / "src" / "a.py"))], ws, can_read=True, changed=("x",))
    assert got == frozenset({"src/a.py"})


def test_juo_ac3_no_call_gives_no_count_and_not_an_empty_one(ws: Path) -> None:  # JUO-AC3
    assert opened_files(None, ws, can_read=True, changed=("x",)) is None
    assert opened_files([], ws, can_read=True, changed=("x",)) is None


def test_juo_ac3_calls_with_no_target_give_no_count(ws: Path) -> None:  # JUO-AC3
    calls = [call("Read", "read", None), call("Grep", "search", None)]
    assert opened_files(calls, ws, can_read=True, changed=("x",)) is None


def test_juo_ac3_a_judge_whose_tools_include_none_that_reads_gives_no_count(ws: Path) -> None:  # JUO-AC3
    calls = [call("Grep", "search", "foo"), call("Glob", "list", "src")]
    assert opened_files(calls, ws, can_read=False, changed=("x",)) is None


def test_juo_ac3_an_attempt_with_no_recorded_changed_paths_gives_no_count(ws: Path) -> None:  # JUO-AC3
    calls = [call("Read", "read", "a.py")]
    assert opened_files(calls, ws, can_read=True, changed=None) is None


def test_juo_ac7_the_numbers_of_one_blocker() -> None:  # JUO-AC7
    assert counted(["a.py", "b.py"], frozenset({"a.py"})) == {"files": 2, "opened": 1}
    assert counted([], frozenset({"a.py"})) == {"files": 0, "opened": 0}
