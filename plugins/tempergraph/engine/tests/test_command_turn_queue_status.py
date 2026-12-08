"""The place of a wait for the machine's turn on the status row and in `why` (DUR-AC21, STD-AC16; AC 3)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.observe import stop_document
from tempergraph.run import command_turn
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import two_step
from .test_command_turn_status import T1, T2, T3, alive, append, finished, last_seq, row, waiting


def placed(ts: str, prefix: str, **extra: Any) -> dict[str, Any]:
    return {**waiting(ts, prefix), "place": 3, "ahead": 2, "holder": "wf/h1", "holder_prefix": "make test", **extra}


def moved(base: int, **extra: Any) -> dict[str, Any]:
    return {"kind": "turn_wait", "ts": T2, "state": "moved", "waited_s": 4.0, "waiting_seq": base + 1,
            "place": 2, "ahead": 1, "holder": "wf/h1", "holder_prefix": "make test", **extra}


def test_dur_ac21_the_waiting_record_gives_place_ahead_holder_and_prefix(repo: Path) -> None:  # DUR-AC21
    log = finished(repo)
    append(log, placed(T1, "pytest"))
    with alive(repo):
        r = row(repo)
    assert r["turn_wait"] == {"prefix": "pytest", "cwd": "sub", "since": T1, "place": 3, "ahead": 2,
                              "holder": "wf/h1", "holder_prefix": "make test"}


def test_dur_ac21_the_latest_moved_record_gives_the_keys_and_does_not_end_the_wait(repo: Path) -> None:  # DUR-AC21
    log = finished(repo)
    base = last_seq(log)
    append(log, placed(T1, "pytest"), moved(base, ahead=1, place=2))
    with alive(repo):
        r = row(repo)
    assert r["turn_wait"]["since"] == T1 and r["turn_wait"]["place"] == 2 and r["turn_wait"]["ahead"] == 1
    got = command_turn.open_wait(log)
    assert got is not None and got["place"] == 2 and got["prefix"] == "pytest"


def test_dur_ac21_taken_or_spent_ends_a_moved_wait(repo: Path) -> None:  # DUR-AC21
    log = finished(repo)
    base = last_seq(log)
    append(log, placed(T1, "pytest"), moved(base),
           {"kind": "turn_wait", "ts": T3, "state": "taken", "waited_s": 8.0, "waiting_seq": base + 1})
    assert command_turn.open_wait(log) is None
    log2 = Path(str(log) + ".2")
    log2.write_text(log.read_text())
    base = last_seq(log2)
    append(log2, placed(T1, "pytest"), moved(base),
           {"kind": "turn_wait", "ts": T3, "state": "spent", "waited_s": 8.0, "waiting_seq": base + 1})
    assert command_turn.open_wait(log2) is None


def test_dur_ac21_a_record_with_no_place_gives_prefix_cwd_and_since_only(repo: Path) -> None:  # DUR-AC21
    log = finished(repo)
    append(log, waiting(T1, "make test"))
    got = command_turn.open_wait(log)
    assert got == {"prefix": "make test", "cwd": "sub", "since": T1}


def test_dur_ac21_a_record_with_no_holder_shows_no_holder(repo: Path) -> None:  # DUR-AC21
    log = finished(repo)
    append(log, {**waiting(T1, "pytest"), "place": 1, "ahead": 0})
    got = command_turn.open_wait(log)
    assert got is not None and got["place"] == 1 and "holder" not in got and "holder_prefix" not in got


def test_std_ac16_why_prints_place_and_holder_and_json_holds_them(repo: Path) -> None:  # STD-AC16
    log = finished(repo)
    append(log, placed(T1, "pytest"))
    root = state_root_path(repo)
    with alive(repo):
        shown = row(repo)["turn_wait"]
        model = stop_document.fit(stop_document.build(root, two_step(), "demo/T-1"))
    text = stop_document.to_text(model)
    assert len(text.splitlines()) == 1 and "place 3" in text and "2 ahead" in text
    assert "wf/h1" in text and "make test" in text
    assert json.loads(stop_document.to_json(model))["turn_wait"] == shown


def test_std_ac16_why_of_a_wait_with_no_place_prints_the_old_line(repo: Path) -> None:  # STD-AC16
    log = finished(repo)
    append(log, waiting(T1, "make test"))
    with alive(repo):
        model = stop_document.fit(stop_document.build(state_root_path(repo), two_step(), "demo/T-1"))
    assert "place" not in stop_document.to_text(model) and "place" not in model["turn_wait"]


def test_trn_b11_the_blocker_says_the_turn_passed_to_no_other_run() -> None:  # TRN-B11, SCR-B13
    from tempergraph.run.nodes import EngineNodes  # noqa: PLC0415

    class Ctx:
        command_turn_wait_s = 90

    node = EngineNodes.__new__(EngineNodes)
    node.ctx = Ctx()  # type: ignore[attr-defined]
    out = node._busy_judgement([], [{"prefix": "make test"}])
    problem = out["blockers"][-1]["problem"]
    assert "passed to no other run" in problem and "90 s" in problem and "waited" not in problem
    assert out["blockers"][-1]["place"] == "make test"
