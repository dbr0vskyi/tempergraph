"""Selectors that select no thread, finished threads left out, and options that do not fit (STL-B7 to STL-B10;
STL-AC5 to STL-AC7)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin

from .conftest import hash_tree
from .test_cli import cli, happy
from .test_run import DRAFT, judge, verdict_block
from .test_status_lines import status


@pytest.fixture
def world(repo: Path) -> Path:
    """Five finished threads (`F-0` to `F-4`, the first with the alias `first`) and two paused ones."""
    for n in range(5):
        extra = ("--alias", "first") if n == 0 else ()
        code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", f"F-{n}", *extra)
        assert code == 0, err
    for task in ("P", "Q"):
        paused = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
        assert cli(repo, paused, "run", "demo", "notes", "--task-id", task)[0] == ExitCode.PAUSED
    return repo


def state_hash(repo: Path) -> dict[str, str]:
    return hash_tree(repo / ".tempergraph")


def test_stl_ac5_an_unknown_selector_is_named_and_the_others_are_shown(world: Path) -> None:  # STL-AC5 (STL-B7), AC 4
    before = state_hash(world)
    code, out, err = status(world, "demo/P", "nosuch", "demo/Q", "--short")
    assert code == 2
    assert [ln.split()[0] for ln in out.splitlines()] == ["demo/P", "demo/Q"]
    assert "nosuch" in err
    code, out, err = status(world, "demo/P", "demo/missing", "--short")  # a thread id that names no thread
    assert code == 2 and out.splitlines()[0].startswith("demo/P ") and "demo/missing" in err
    assert state_hash(world) == before


def test_stl_ac5_two_unknown_selectors_print_no_line_and_both_are_named(world: Path) -> None:  # STL-AC5 (STL-B7)
    code, out, err = status(world, "nosuch", "other")
    assert code == 2 and out == "" and "nosuch" in err and "other" in err


def test_stl_ac5_the_json_form_holds_the_found_threads_and_the_exit_is_2(world: Path) -> None:  # STL-AC5 (STL-B7)
    code, out, err = status(world, "demo/P", "nosuch", "--json")
    assert code == 2 and "nosuch" in err
    assert [t["thread_id"] for t in json.loads(out)["threads"]] == ["demo/P"]


@pytest.mark.parametrize("argv", [("--short",), ("demo", "--short"), ()])
def test_stl_ac6_finished_threads_are_left_out_and_counted(world: Path, argv: tuple[str, ...]) -> None:  # STL-AC6 (STL-B8), AC 4
    code, out, err = status(world, *argv, tty=not argv)  # no selector on a terminal is the line form too
    assert code == 0, err
    lines = out.splitlines()
    assert sorted(ln.split()[0] for ln in lines[:2]) == ["demo/P", "demo/Q"]
    assert len(lines) == 3 and "5" in lines[2] and "--finished" in lines[2]
    code, out, _ = status(world, *argv, "--json", "--short")
    doc = json.loads(out)
    assert len(doc["threads"]) == 2 and doc["left_out"] == {"finished": 5, "option": "--finished"}


def test_stl_ac6_finished_lists_every_thread_and_prints_no_left_out_line(world: Path) -> None:  # STL-AC6 (STL-B9)
    code, out, err = status(world, "--short", "--finished")
    assert code == 0, err
    assert len(out.splitlines()) == 7 and "left out" not in out
    doc = json.loads(status(world, "--short", "--finished", "--json")[1])
    assert len(doc["threads"]) == 7 and doc["left_out"]["finished"] == 0


def test_stl_ac6_a_finished_thread_named_by_id_or_alias_is_always_printed(world: Path) -> None:  # STL-AC6 (STL-B8)
    code, out, err = status(world, "--short", "demo/F-3", "first")
    assert code == 0, err
    assert [ln.split()[0] for ln in out.splitlines()] == ["demo/F-3", "demo/F-0"]
    code, out, _ = status(world, "demo/F-3", "--short")
    assert len(out.splitlines()) == 1 and "left out" not in out
    code, out, _ = status(world, "demo", "demo/F-3", "--short")  # named once, listed with the rest
    assert out.splitlines().count(next(ln for ln in out.splitlines() if ln.startswith("demo/F-3 "))) == 1
    assert "4 finished threads left out" in out


@pytest.mark.parametrize("argv, named", [
    (("demo/P", "--short", "--full"), ("--short", "--full")),
    (("demo/P", "--detail", "--short"), ("--detail", "--short")),
    (("demo/P", "--detail", "--full"), ("--detail", "--full")),
    (("demo/P", "demo/Q", "--detail"), ("--detail",)),
    (("--all-roots", "--short"), ("--all-roots", "--short")),
    (("demo/P", "demo/Q", "--all-roots"), ("--all-roots",)),
])
def test_stl_ac7_options_that_do_not_fit_are_refused_before_any_read(
        world: Path, argv: tuple[str, ...], named: tuple[str, ...]) -> None:  # STL-AC7 (STL-B10), AC 4
    before = state_hash(world)
    code, out, err = status(world, *argv)
    assert code == 2 and out == ""
    assert all(n in err for n in named), err
    assert state_hash(world) == before
