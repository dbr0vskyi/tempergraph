"""One line for each thread with `status` (STL-B1 to STL-B4, STL-B12 to STL-B14; STL-AC1, STL-AC2)."""

from __future__ import annotations

import contextlib
import io
import json
import time
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.cli.main import main
from tempergraph.constants import ExitCode
from tempergraph.contracts import SessionResult, Usage
from tempergraph.durability import status as st
from tempergraph.durability.lock import RunLock
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import standin
from tempergraph.store.layout import lock_path, run_dir, state_root_path

from .fixtures.workflows import two_step
from .test_cli import PERSON, cli, happy, settings
from .test_run import DRAFT, judge, verdict_block

THREADS = ("F", "P", "U", "S", "N")  # finished, paused at a gate, usage limit, stopped, unfinished
FACTS = ("state", "exit", "cost", "unit", "visit", "attempt", "last")


class Tty(io.StringIO):
    """Standard output that is a terminal."""

    def isatty(self) -> bool:
        return True


def status(repo: Path, *argv: str, tty: bool = False) -> tuple[int, str, str]:
    out, err = (Tty() if tty else io.StringIO()), io.StringIO()
    code = main(["status", *argv], catalog=Catalog(specs={"demo": two_step()}), registry=Registry(), cwd=repo,
                out=out, err=err, run_settings=settings, signals=PERSON)
    return code, out.getvalue(), err.getvalue()


def build_world(repo: Path) -> None:
    """Five threads of `demo` in the states a line shows; `F` has the alias `fin`."""
    code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", "F", "--alias", "fin")
    assert code == 0, err
    paused = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    assert cli(repo, paused, "run", "demo", "notes", "--task-id", "P")[0] == ExitCode.PAUSED
    limit = SessionResult(ok=False, usage_limit=True, usage_limit_resets_at=1_795_317_000.0, usage=Usage())
    assert cli(repo, standin("claude", steps=[limit] * 3), "run", "demo", "notes", "--task-id", "U")[0] == ExitCode.PAUSED
    assert cli(repo, happy(), "run", "demo", "notes", "--task-id", "S", "--pause-before", "draft")[0] == ExitCode.PAUSED
    assert cli(repo, happy(), "resume", "demo", "S", "--decision", "stop")[0] == ExitCode.STOPPED
    assert cli(repo, happy(), "run", "demo", "notes", "--task-id", "N", "--pause-before", "draft")[0] == ExitCode.PAUSED
    (run_dir(state_root_path(repo), "demo", "N") / "breakpoint.json").unlink()  # nothing marks the stop: unfinished


@pytest.fixture
def world(repo: Path) -> Path:
    build_world(repo)
    return repo


def log_of(repo: Path, task: str) -> list[dict[str, Any]]:
    path = run_dir(state_root_path(repo), "demo", task) / "run.jsonl"
    return [r for r in map(json.loads, path.read_text(encoding="utf-8").splitlines()) if isinstance(r.get("seq"), int)]


def append(repo: Path, task: str, *recs: dict[str, Any]) -> None:
    last = log_of(repo, task)[-1]["seq"]
    with (run_dir(state_root_path(repo), "demo", task) / "run.jsonl").open("a", encoding="utf-8") as fh:
        for i, rec in enumerate(recs, 1):
            fh.write(json.dumps({"seq": last + i, "thread_id": f"demo/{task}", "segment": 1,
                                 "ts": "2026-12-01T10:00:00Z", **rec}) + "\n")


@contextlib.contextmanager
def alive(repo: Path, task: str) -> Iterator[None]:
    lock = RunLock(lock_path(state_root_path(repo), "demo", task)).acquire()
    try:
        yield
    finally:
        lock.release()


def parse(line: str) -> dict[str, str]:
    toks = line.split()
    return {"thread_id": toks[0], **dict(t.split("=", 1) for t in toks[1:])}


def dash(value: Any) -> str:
    return "-" if value is None else str(value)


def money(value: float) -> str:
    return f"{value:.2f}"


def row_of(repo: Path, tid: str) -> dict[str, Any]:
    code, doc, err = cli(repo, None, "status", tid)  # standard output is a pipe: the status document
    assert code == 0, err
    return dict(doc["threads"][0])


def wanted(repo: Path, task: str) -> dict[str, str]:
    """The facts of a line as the status row and the run log give them."""
    row, recs = row_of(repo, f"demo/{task}"), log_of(repo, task)
    unit = next((r for r in reversed(recs) if r.get("unit")), None)
    entered = [r for r in recs if r["kind"] == "unit_entered" and unit and r["unit"] == unit["unit"]]
    cost = row.get("cost") or {}
    reported, estimated = cost.get("reported"), cost.get("estimated")
    return {"state": row["state"], "exit": dash(row.get("exit_reason")),
            "cost": money(reported) if reported is not None else f"~{money(estimated)}" if estimated is not None else "-",
            "unit": dash(unit and unit["unit"]), "visit": dash(entered[-1].get("visit") if entered else None),
            "attempt": dash(unit and unit.get("attempt")), "last": recs[-1]["kind"]}


def seconds_since(ts: str) -> int:
    return int(time.time() - datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp())


def agrees(repo: Path, task: str) -> dict[str, str]:
    code, out, err = status(repo, f"demo/{task}", "--short")
    assert code == 0, err
    got = parse(out.strip())
    want = wanted(repo, task)
    assert {k: got[k] for k in FACTS} == want, out
    assert 0 <= seconds_since(log_of(repo, task)[-1]["ts"]) - int(got["age_s"]) <= 60
    return got


def test_stl_ac1_several_selectors_print_one_line_each_in_order_once(world: Path) -> None:  # STL-AC1 (STL-B1), AC 3
    code, out, err = status(world, "demo/P", "demo/F", "fin")  # `fin` is the alias of `demo/F`
    assert code == 0, err
    lines = out.splitlines()
    assert [ln.split()[0] for ln in lines] == ["demo/P", "demo/F"]
    code, out, _ = status(world, "demo/N", "demo/S", "demo/P")
    assert [ln.split()[0] for ln in out.splitlines()] == ["demo/N", "demo/S", "demo/P"]


def test_stl_ac1_the_form_follows_the_options_the_count_and_the_terminal(world: Path) -> None:  # STL-AC1 (STL-B2, STL-B3, STL-B12)
    one = "demo/P"
    _, out, _ = status(world, one, tty=True)
    assert len(out.splitlines()) == 1 and out.startswith(f"{one} state=")
    _, out, _ = status(world, one)  # a pipe
    assert json.loads(out)["threads"][0]["thread_id"] == one and "generated_at" in json.loads(out)
    _, out, _ = status(world, one, "--json", tty=True)
    assert "generated_at" in json.loads(out)
    for tty in (False, True):
        _, out, _ = status(world, one, "--short", tty=tty)
        assert len(out.splitlines()) == 1 and out.startswith(f"{one} state=")
        _, out, _ = status(world, one, "--full", tty=tty)
        assert json.loads(out)["threads"][0]["thread_id"] == one and "generated_at" in json.loads(out)
    _, out, _ = status(world, "--short", "demo/F", "demo/P", tty=True)
    assert len(out.splitlines()) == 2
    code, out, err = status(world, "--full", "demo/P", "demo/F", "fin")
    assert code == 0, err
    assert [r["thread_id"] for r in json.loads(out)["threads"]] == ["demo/P", "demo/F"]


@pytest.mark.parametrize("task", THREADS)
def test_stl_ac2_a_line_holds_the_facts_of_the_row_and_the_run_log(world: Path, task: str) -> None:  # STL-AC2 (STL-B4, STL-B13, STL-B14), AC 3
    got = agrees(world, task)
    if task == "F":
        assert got["state"] == "finished" and got["exit"] != "-" and "waits" not in got


def test_stl_ac2_a_running_thread_prints_its_state_and_newest_record(world: Path) -> None:  # STL-AC2 (STL-B4)
    append(world, "F", {"kind": "run_started"})
    with alive(world, "F"):
        got = agrees(world, "F")
    assert got["state"] == "running" and got["last"] == "run_started"


def test_stl_ac2_a_finished_line_is_the_same_with_the_record_current_or_missing(world: Path) -> None:  # STL-AC2 (STL-B4)
    path = run_dir(state_root_path(world), "demo", "F") / "short-record.json"
    assert path.exists()
    with_record = {k: v for k, v in agrees(world, "F").items() if k != "age_s"}
    path.unlink()
    without = {k: v for k, v in agrees(world, "F").items() if k != "age_s"}
    assert with_record == without and with_record["state"] == "finished"


def test_stl_ac2_a_fact_not_recorded_is_a_dash_and_never_zero(world: Path) -> None:  # STL-AC2 (STL-B4, STL-B14)
    (run_dir(state_root_path(world), "demo", "N") / "run.jsonl").write_text("", encoding="utf-8")
    code, out, err = status(world, "demo/N", "--short")
    assert code == 0, err
    got = parse(out.strip())
    assert (got["unit"], got["visit"], got["attempt"], got["last"], got["age_s"]) == ("-",) * 5


def test_stl_ac2_a_thread_whose_row_cannot_be_read_prints_state_unreadable(
        world: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # STL-AC2 (STL-B4)
    real = st.row

    def failing(root: Path, spec: Any, tid: str) -> dict[str, Any]:
        if tid == "demo/P":
            raise OSError("unreadable")
        return real(root, spec, tid)

    monkeypatch.setattr(st, "row", failing)
    code, out, err = status(world, "demo/P", "demo/S", "--short")
    assert code == 0, err
    lines = [parse(ln) for ln in out.splitlines()]
    assert lines[0]["thread_id"] == "demo/P" and lines[0]["state"] == "unreadable"
    assert lines[0]["exit"] == "-" and lines[0]["cost"] == "-"
    assert lines[1]["state"] != "unreadable"


def test_stl_ac2_cost_is_the_reported_total_else_the_estimate_marked_with_a_tilde(world: Path) -> None:  # STL-AC2 (STL-B13)
    _, out, _ = status(world, "demo/F", "--short")
    cost = row_of(world, "demo/F").get("cost") or {}
    if cost.get("reported") is not None:
        assert f"cost={money(cost['reported'])}" in out
    elif cost.get("estimated") is not None:
        assert f"cost=~{money(cost['estimated'])}" in out
    else:
        assert "cost=-" in out
