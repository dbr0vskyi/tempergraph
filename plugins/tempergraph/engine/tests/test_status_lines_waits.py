"""What a line says a thread waits for, and the JSON form of the lines (STL-B5, STL-B6, STL-B11; STL-AC3, STL-AC4)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.contracts import SessionResult, Usage
from tempergraph.executors.standins import standin

from .test_cli import cli
from .test_status_lines import alive, append, build_world, dash, log_of, parse, row_of, status

KEYS = {"thread_id", "state", "exit", "cost", "unit", "visit", "attempt", "last", "age_s", "waits"}
T1 = "2026-12-01T10:00:00Z"


@pytest.fixture
def world(repo: Path) -> Path:
    build_world(repo)
    return repo


def waits_of(repo: Path, task: str) -> str | None:
    code, out, err = status(repo, f"demo/{task}", "--short")
    assert code == 0, err
    return parse(out.strip()).get("waits")


def test_stl_ac3_a_pause_at_a_gate_waits_for_a_person(world: Path) -> None:  # STL-AC3 (STL-B5), AC 3
    gate = row_of(world, "demo/P")["pending_gates"][0]
    assert waits_of(world, "P") == f"person:{gate['kind']}"


def test_stl_ac3_a_usage_limit_pause_names_the_instant_or_a_dash(world: Path, repo: Path) -> None:  # STL-AC3 (STL-B5)
    gate = row_of(world, "demo/U")["pending_gates"][0]
    assert waits_of(world, "U") == f"usage_limit:{gate['usage_limit_resets_at']}"
    nameless = SessionResult(ok=False, usage_limit=True, usage_limit_resets_at=None, usage=Usage())
    assert cli(repo, standin("claude", steps=[nameless] * 3), "run", "demo", "notes", "--task-id", "V")[0] == ExitCode.PAUSED
    assert waits_of(world, "V") == "usage_limit:-"


def test_stl_ac3_a_running_thread_waits_for_the_turn_behind_a_holder(world: Path) -> None:  # STL-AC3 (STL-B11)
    base = log_of(world, "F")[-1]["seq"]
    append(world, "F", {"kind": "run_started"},
           {"kind": "turn_wait", "state": "waiting", "prefix": "make test", "cwd": None, "at_base": False},
           {"kind": "turn_wait", "state": "moved", "waiting_seq": base + 2, "place": 3, "holder": "w/h",
            "ahead": 2})
    with alive(world, "F"):
        assert waits_of(world, "F") == "turn:3:w/h"


def test_stl_ac3_a_place_or_holder_not_recorded_is_a_dash(world: Path) -> None:  # STL-AC3 (STL-B11)
    append(world, "F", {"kind": "run_started"},
           {"kind": "turn_wait", "state": "waiting", "prefix": "make test", "cwd": None, "at_base": False})
    with alive(world, "F"):
        assert waits_of(world, "F") == "turn:-:-"


def test_stl_ac3_a_running_thread_waits_for_an_outside_source_until_the_call_ends(world: Path) -> None:  # STL-AC3 (STL-B11)
    base = log_of(world, "F")[-1]["seq"]
    append(world, "F", {"kind": "run_started"},
           {"kind": "outside_wait", "state": "asked", "source": "elsewhere", "prefix": "make test", "bound_s": 60})
    with alive(world, "F"):
        assert waits_of(world, "F") == "outside:elsewhere"
    append(world, "F", {"kind": "outside_wait", "state": "ended", "waiting_seq": base + 2,
                        "outside_result": "answered"})
    with alive(world, "F"):
        assert waits_of(world, "F") is None


def test_stl_ac3_a_thread_that_waits_for_none_prints_none(world: Path) -> None:  # STL-AC3
    for task in ("F", "S", "N"):
        assert waits_of(world, task) is None
    append(world, "F", {"kind": "run_started"})
    with alive(world, "F"):
        assert waits_of(world, "F") is None  # running, and waiting for nothing


def test_stl_ac3_two_waits_are_joined_by_a_comma(world: Path) -> None:  # STL-AC3 (STL-B11)
    append(world, "F", {"kind": "run_started"},
           {"kind": "turn_wait", "state": "waiting", "prefix": "make test", "cwd": None, "at_base": False},
           {"kind": "outside_wait", "state": "asked", "source": "elsewhere", "prefix": "x", "bound_s": 60})
    with alive(world, "F"):
        assert waits_of(world, "F") == "turn:-:-,outside:elsewhere"


def lines_json(repo: Path, *argv: str) -> dict[str, Any]:
    code, out, err = status(repo, *argv, "--json")
    assert code == 0, err
    doc = json.loads(out)
    assert isinstance(doc, dict)
    return doc


@pytest.mark.parametrize("argv", [("--short", "demo/P"), ("demo/P", "demo/F", "demo/U", "demo/S", "demo/N")])
def test_stl_ac4_the_json_document_holds_the_facts_of_the_text_lines(world: Path, argv: tuple[str, ...]) -> None:  # STL-AC4 (STL-B6), AC 3
    doc = lines_json(world, *argv)
    assert next(iter(doc)) == "schema_version"
    assert {"threads", "left_out"} <= set(doc)
    selected = [a for a in argv if a != "--short"]
    assert [t["thread_id"] for t in doc["threads"]] == selected
    for entry in doc["threads"]:
        assert set(entry) == KEYS  # no other key of the status row
        _, text, _ = status(world, entry["thread_id"], "--short")
        line = parse(text.strip())
        for fact in ("state", "unit", "visit", "attempt", "last"):
            assert dash(entry[fact]) == line[fact]
        assert dash(entry["exit"]) == line["exit"]
        assert dash(entry["age_s"]) != "-" and abs(int(line["age_s"]) - entry["age_s"]) <= 60
        assert ",".join(entry["waits"]) == line.get("waits", "")
        row = row_of(world, entry["thread_id"])
        assert entry["cost"] == {"reported": (row.get("cost") or {}).get("reported"),
                                 "estimated": (row.get("cost") or {}).get("estimated")}


def test_stl_ac4_a_fact_not_recorded_is_null_and_no_wait_is_an_empty_list(world: Path) -> None:  # STL-AC4 (STL-B6)
    from tempergraph.store.layout import run_dir, state_root_path

    (run_dir(state_root_path(world), "demo", "N") / "run.jsonl").write_text("", encoding="utf-8")
    entry = lines_json(world, "--short", "demo/N")["threads"][0]
    assert (entry["unit"], entry["visit"], entry["attempt"], entry["last"], entry["age_s"]) == (None,) * 5
    assert entry["waits"] == []
