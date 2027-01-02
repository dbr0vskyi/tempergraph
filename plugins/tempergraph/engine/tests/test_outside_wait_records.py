"""The records that frame a call to an outside source, the status row's `outside_wait` and `why`'s words
(ORD-B1 to ORD-B4; ORD-AC1 to ORD-AC3)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph import git as gitmod
from tempergraph.durability import status as st
from tempergraph.observe import stop_document
from tempergraph.run import checks as checkmod
from tempergraph.run import outside_read
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import two_step
from .test_command_turn_status import T1, T2, alive, append, finished, last_seq, row
from .test_outside_calls import CMD, COMMAND, FAKE, Repo
from .test_stop_document import exited, gate, made, rec, started, status_row


@pytest.fixture
def source(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Repo:
    """A repository whose base commit declares the source `elsewhere` for COMMAND (the fixture of the call tests)."""
    root = tmp_path / "repo"
    root.mkdir()
    gitmod.git(["init", "--quiet"], root)
    for k, v in (("user.email", "t@example.invalid"), ("user.name", "t"), ("commit.gpgsign", "false")):
        gitmod.git(["config", k, v], root)
    mode_file = tmp_path / "mode.json"
    monkeypatch.setenv("FAKE_MODE", str(mode_file))
    r = Repo(root, tmp_path, mode_file, tmp_path / "starts.log", tmp_path / "cmd.log", tmp_path / "runs.jsonl")
    r.commit({"fake.py": FAKE, "cmd.py": CMD, "a.txt": "0\n"}, "zero")
    r.declare()
    r.mode()
    return r


def _call(r: Repo, **kw: Any) -> tuple[list[dict[str, Any]], list[int], checkmod.CheckContext]:
    """Run COMMAND once with a recorder that notes how many times the source had started at each record."""
    got: list[dict[str, Any]] = []
    starts: list[int] = []

    def record(doc: dict[str, Any]) -> None:
        got.append(doc)
        starts.append(r.starts())

    ctx = r.ctx(**kw)
    ctx.outside_record = record
    ctx.run(COMMAND, reuse=True)
    return got, starts, ctx


def _word_of_entry(ctx: checkmod.CheckContext) -> str:
    entries, _count, _ = checkmod.command_entries([x.to_json() for x in ctx.runs])
    return str(entries[0]["outside_result"])


def test_ord_ac1_a_used_answer_is_framed_by_asked_before_the_source_and_ended_after(source: Repo) -> None:  # ORD-AC1, AC 10
    got, starts, ctx = _call(source)
    assert [g["state"] for g in got] == ["asked", "ended"]
    assert starts == [0, 1]  # the source had not started at `asked` and had at `ended`
    assert (got[0]["source"], got[0]["prefix"], got[0]["bound_s"]) == ("elsewhere", COMMAND, 60)
    assert got[1]["outside_result"] == "answered" == _word_of_entry(ctx)


def test_ord_ac1_the_asked_record_holds_the_seconds_given_not_the_declared_bound(
        source: Repo, tmp_path: Path) -> None:  # ORD-AC1, OSS-AC2 (OCR-B7)
    folder = tmp_path / "runs" / "wf" / "T-0"
    folder.mkdir(parents=True)
    run = {"argv": ["python3", "cmd.py"], "cwd": None, "finished": True, "outcome": "finished", "duration_s": 20.0,
           "source": "elsewhere", "outside_result": "answered", "reported_s": 20.0}
    (folder / "command_runs.jsonl").write_text(json.dumps({"key": "k", "run": run}) + "\n", encoding="utf-8")
    got, _starts, _ctx = _call(source, runs_root=tmp_path / "runs" / "wf")
    assert got[0]["state"] == "asked" and got[0]["bound_s"] == 25  # the usual time, not the declared 60


def test_ord_ac1_ended_holds_the_word_of_an_answer_naming_a_commit_whose_tree_differs(source: Repo) -> None:  # ORD-AC1
    old = gitmod.git(["rev-parse", "HEAD"], source.root).strip()
    source.commit({"a.txt": "1\n"})
    source.mode(answer={"commit": old})
    got, _starts, ctx = _call(source)
    assert [g["state"] for g in got] == ["asked", "ended"]
    assert got[1]["outside_result"] == "tree differs" == _word_of_entry(ctx)


def test_ord_ac1_ended_holds_the_word_of_a_source_ended_at_its_bound(source: Repo) -> None:  # ORD-AC1
    source.mode(exit=1)
    got, _starts, ctx = _call(source)
    assert [g["state"] for g in got] == ["asked", "ended"]
    assert got[1]["outside_result"] == "unavailable" == _word_of_entry(ctx)


def test_ord_ac1_a_command_with_no_source_and_a_call_left_not_asked_write_neither(source: Repo) -> None:  # ORD-AC1
    got, _starts, _ctx = _call(source, setting=False)  # no source is asked
    assert got == []
    (source.root / "dirty.txt").write_text("x", encoding="utf-8")  # an unclean workspace: the call is left `not asked`
    got, starts, ctx = _call(source)
    assert got == [] and source.starts() == 0
    assert _word_of_entry(ctx) == "not asked"


def _asked(ts: str, source: str = "elsewhere", prefix: str = "make test") -> dict[str, Any]:
    return {"kind": "outside_wait", "ts": ts, "state": "asked", "source": source, "prefix": prefix, "bound_s": 60}


def test_ord_ac2_the_status_row_names_a_call_that_has_not_ended(repo: Path) -> None:  # ORD-AC2, AC 10
    log = finished(repo)
    base = last_seq(log)
    append(log, _asked(T1))
    with alive(repo):
        r = row(repo)
        assert r["outside_wait"] == {"source": "elsewhere", "prefix": "make test", "since": T1}
        assert outside_read.open_asked(log) == r["outside_wait"]
    append(log, {"kind": "outside_wait", "ts": T2, "state": "ended", "waiting_seq": base + 1,
                 "outside_result": "answered"})
    with alive(repo):
        assert "outside_wait" not in row(repo)


def test_ord_ac2_a_thread_resumed_after_its_runner_was_lost_in_a_call_holds_none(repo: Path) -> None:  # ORD-AC2
    log = finished(repo)
    append(log, _asked(T1))
    assert "outside_wait" not in row(repo)  # the runner is lost: its lock is free
    append(log, {"kind": "run_started", "ts": T2})
    with alive(repo):
        assert "outside_wait" not in row(repo)
    assert outside_read.open_asked(log.parent / "missing.jsonl") is None
    assert st.row(state_root_path(repo), two_step(), "demo/T-1")["state"] != "running"


def _check_with(*commands: dict[str, Any]) -> list[dict[str, Any]]:
    return [started(), rec("unit_entered", 2, unit="review", visit=1),
            rec("check", 3, unit="review", result="FAIL", failed=["c1"], commands=list(commands)),
            rec("pause", 4, unit="review", pause_kind="escalation", reason="x"), exited(3, "escalation")]


def test_ord_ac3_why_gives_each_call_its_prefix_source_and_closed_word_in_both_forms() -> None:  # ORD-AC3, AC 10
    asked = {"state": "run", "prefix": "make test", "cwd": ".", "at_base": False, "source": "elsewhere",
             "outside_result": "tree differs"}
    plain = {"state": "run", "prefix": "git log", "cwd": ".", "at_base": False}
    doc = made(status_row(gate()), recs=_check_with(asked, plain))
    assert doc["attempt"]["check"]["outside"] == [
        {"prefix": "make test", "source": "elsewhere", "outside_result": "tree differs"}]
    text = stop_document.to_text(doc)
    lines = [ln for ln in text.splitlines() if "elsewhere" in ln]
    assert len(lines) == 1 and "make test" in lines[0] and "tree differs" in lines[0]
    assert json.loads(stop_document.to_json(doc))["attempt"]["check"]["outside"] == doc["attempt"]["check"]["outside"]


def test_ord_ac3_a_check_that_asked_no_source_has_no_outside_key_and_no_line() -> None:  # ORD-AC3
    plain = {"state": "run", "prefix": "git log", "cwd": ".", "at_base": False}
    doc = made(status_row(gate()), recs=_check_with(plain))
    assert "outside" not in doc["attempt"]["check"]
    assert "outside" not in stop_document.to_text(doc)
