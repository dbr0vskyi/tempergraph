"""Reading who holds the machine's turn and who waits, with `status --turn` (TRR-B1 to TRR-B5; TRR-AC1 to TRR-AC4)."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tempergraph.durability.lock import RunLock
from tempergraph.store.layout import home_path, lock_path, run_dir, state_root_path

from .test_cli import cli

CANARY = "zq9-canary-argument"
HELD_AT = 1_780_000_000  # whole seconds, so that the instant has one reading
HELD_ISO = datetime.fromtimestamp(HELD_AT, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
WAITS = {"a": ("make test", "2026-12-01T10:00:01Z"), "b": ("pytest", "2026-12-01T10:00:02Z"),
         "c": ("make lint", "2026-12-01T10:00:03Z")}


def _hashes(*roots: Path) -> dict[str, str]:
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for r in roots for p in sorted(r.rglob("*"))
            if p.is_file()}


def _wait_log(root: Path, name: str) -> None:
    prefix, ts = WAITS[name]
    d = run_dir(root, "w", name)
    d.mkdir(parents=True, exist_ok=True)
    recs = [{"seq": 1, "kind": "run_started", "ts": "2026-12-01T09:00:00Z"},
            {"seq": 2, "kind": "turn_wait", "ts": ts, "state": "waiting", "prefix": prefix, "cwd": None,
             "at_base": False}]
    (d / "run.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")


@contextlib.contextmanager
def _turn(repo: Path, *, waiting: tuple[str, ...] = ("a", "b", "c"), lost: tuple[str, ...] = (),
          holder: bool = True) -> Iterator[Path]:
    """A home folder whose turn is held by the live run `w/h` and whose queue holds `waiting` in order."""
    root, home = state_root_path(repo), home_path()
    locks: list[RunLock] = []
    queue_runs: list[dict[str, Any]] = []
    try:
        for name in ("h", *waiting, *lost):
            path = lock_path(root, "w", name)
            path.parent.mkdir(parents=True, exist_ok=True)
            if name not in lost:
                locks.append(RunLock(path).acquire())
        d = home / "locks" / "command-turn"
        d.mkdir(parents=True, exist_ok=True)
        if holder:
            (d / "turn.json").write_text(json.dumps({
                "thread": "w/h", "run_lock": str(lock_path(root, "w", "h")), "token": "t1", "tokens": ["t1"],
                "prefix": "make build", "since": float(HELD_AT), "argv": [CANARY]}), encoding="utf-8")
        for seq, name in enumerate((*waiting, *lost), 1):
            if name in WAITS:
                _wait_log(root, name)
            queue_runs.append({"thread": f"w/{name}", "run_lock": str(lock_path(root, "w", name)),
                               "waiters": [{"token": f"q{seq}", "pid": os.getpid(), "seq": seq}], "argv": [CANARY]})
        (d / "queue.json").write_text(json.dumps({"seq": 9, "passes": 0, "runs": queue_runs}), encoding="utf-8")
        yield root
    finally:
        for lk in locks:
            lk.release()


def test_trr_ac1_the_holder_and_the_three_waiting_runs_are_printed_in_order(repo: Path) -> None:  # TRR-AC1, AC 7
    with _turn(repo):
        code, text, err = cli(repo, None, "status", "--turn")
    assert code == 0, err
    lines = str(text).splitlines()
    held = [ln for ln in lines if "w/h" in ln]
    assert len(held) == 1 and "make build" in held[0] and HELD_ISO in held[0]
    assert str(state_root_path(repo)) in str(text)
    for place, name in enumerate(("a", "b", "c"), 1):
        prefix, ts = WAITS[name]
        mine = [ln for ln in lines if f"w/{name}" in ln]
        assert len(mine) == 1, text
        assert prefix in mine[0] and ts in mine[0] and str(place) in mine[0]
    order = [str(text).index(f"w/{n}") for n in ("h", "a", "b", "c")]
    assert order == sorted(order)


def test_trr_ac1_a_waiting_run_whose_runner_was_lost_is_not_printed(repo: Path) -> None:  # TRR-AC1 (TRR-B2)
    with _turn(repo, waiting=("a", "b"), lost=("c",)):
        code, text, _ = cli(repo, None, "status", "--turn")
    assert code == 0 and "w/a" in text and "w/b" in text and "w/c" not in text


def test_trr_ac1_a_run_whose_log_is_missing_has_no_wait_start(repo: Path) -> None:  # TRR-AC1 (TRR-B2)
    with _turn(repo, waiting=("a", "x")):
        code, doc, _ = cli(repo, None, "status", "--turn", "--json")
    assert code == 0
    assert [w["since"] for w in doc["waiting"]] == [WAITS["a"][1], None]


def test_trr_ac1_with_no_turn_file_it_says_no_run_holds_the_turn_and_exits_0(repo: Path) -> None:  # TRR-AC1
    code, text, err = cli(repo, None, "status", "--turn")
    assert code == 0, err
    assert "no run holds the turn" in str(text).lower()
    d = home_path() / "locks" / "command-turn"
    d.mkdir(parents=True, exist_ok=True)
    (d / "turn.json").write_text("{not json", encoding="utf-8")  # an unreadable file leaves the turn free
    code, text, _ = cli(repo, None, "status", "--turn")
    assert code == 0 and "no run holds the turn" in str(text).lower()
    code, doc, _ = cli(repo, None, "status", "--turn", "--json")
    assert code == 0 and doc["holder"] is None and doc["waiting"] == []


def test_trr_ac2_the_json_document_holds_the_same_facts_and_no_command_arguments(repo: Path) -> None:  # TRR-AC2
    with _turn(repo) as root:
        code, doc, err = cli(repo, None, "status", "--turn", "--json")
        _, text, _ = cli(repo, None, "status", "--turn")
    assert code == 0, err
    assert next(iter(doc)) == "schema_version"
    assert doc["holder"] == {"thread_id": "w/h", "state_root": str(root), "prefix": "make build", "since": HELD_ISO}
    assert [(w["place"], w["thread_id"], w["prefix"], w["since"]) for w in doc["waiting"]] == [
        (1, "w/a", "make test", WAITS["a"][1]), (2, "w/b", "pytest", WAITS["b"][1]),
        (3, "w/c", "make lint", WAITS["c"][1])]
    assert all(w["state_root"] == str(root) for w in doc["waiting"])
    assert CANARY not in json.dumps(doc) and CANARY not in str(text)  # TRR-B3


def test_trr_ac3_the_read_changes_no_file_and_creates_no_lock_file(repo: Path) -> None:  # TRR-AC3, AC 7
    with _turn(repo) as root:
        before = _hashes(home_path(), root)
        for argv in (("status", "--turn"), ("status", "--turn", "--json")):
            assert cli(repo, None, *argv)[0] == 0
        assert _hashes(home_path(), root) == before
    assert not (home_path() / "locks" / "command-turn" / "turn.lock").exists()


@pytest.mark.parametrize("extra", [["w/a"], ["--detail"], ["--all-roots"]])
def test_trr_ac4_the_turn_is_read_alone_and_the_refusal_names_both(repo: Path, extra: list[str]) -> None:  # TRR-AC4
    with _turn(repo) as root:
        before = _hashes(home_path(), root)
        code, _, err = cli(repo, None, "status", "--turn", *extra)
        assert _hashes(home_path(), root) == before
    assert code == 2
    assert "--turn" in err and extra[0] in err


@pytest.mark.parametrize("option", ["--short", "--full", "--finished"])
def test_trr_ac4_the_turn_is_refused_with_the_line_and_document_options(repo: Path, option: str) -> None:  # TRR-AC4
    with _turn(repo) as root:
        before = _hashes(home_path(), root)
        code, text, err = cli(repo, None, "status", "--turn", option)
        assert _hashes(home_path(), root) == before
    assert code == 2 and not text
    assert "--turn" in err and option in err


def test_trr_ac4_the_turn_document_is_printed_with_json(repo: Path) -> None:  # TRR-AC4
    with _turn(repo):
        code, doc, err = cli(repo, None, "status", "--turn", "--json")
    assert code == 0, err
    assert next(iter(doc)) == "schema_version" and doc["holder"]["thread_id"] == "w/h"
