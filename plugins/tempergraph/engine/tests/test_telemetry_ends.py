"""The thread ends and resumes of the store, each as a real run on stand-in executors: what the live export sent is
what the stored thread gives (TSX-B1, TSX-AC2, TTM-B6, TTM-B8). The synthetic cases of a killed process are in
`test_telemetry_trace.py`."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.observe.telemetry import config, delivery, names, spans, wire
from tempergraph.run.runner import resume, start
from tempergraph.store.layout import home_path, run_dir, state_root_path

from .fixtures.workflows import two_step
from .test_fallback_breakpoint import FAIL, PASS, WORK, wf
from .test_fallback_breakpoint import go as go_breakpoint
from .test_gate_back import _state_file  # noqa: F401  (the fixture of `test_gate_back`)
from .test_map import THREE, item_ok, mapped, p2_fails_once, planner
from .test_map_concurrent import FOUR, ByItem, concurrent
from .test_run import NO_SLEEP, judge, records, registry
from .test_telemetry_delivery import recording
from .test_telemetry_live import configure, sent_spans


def values(span: dict[str, Any]) -> dict[str, Any]:
    return {a["key"]: a["value"] for a in span["attributes"]}


def as_stats_export_builds(repo: Path, task: str) -> list[spans.Span]:
    """The spans `stats export` builds for the thread: the drops of each segment from its `export` records."""
    folder = run_dir(state_root_path(repo), "demo", task)
    recs = [r for r in records(repo, task)]
    dropped = {r["segment"]: 0 for r in recs if r.get("kind") == "run_exit"}
    dropped |= {r["segment"]: sum((r.get("dropped") or {}).values()) for r in recs
                if r.get("kind") == "export" and r.get("sink") == "obs"}
    entry = {"name": "obs", "kind": "otlp", "endpoint": "http://127.0.0.1:6006"}
    return spans.build(folder, key=delivery.sink_key(home_path(), "obs"), sink=config.read(entry, home_path()),
                       home=home_path(), dropped=dropped).spans


def same_live_and_stored(repo: Path, fake: Any, task: str) -> dict[str, dict[str, Any]]:
    """Every span the live export sent, the last time it was sent, is the span the stored records give."""
    stored = {s.span_id: wire.span_json(s) for s in as_stats_export_builds(repo, task)}
    live = {s["spanId"]: s for s in sent_spans(fake)}
    assert set(live) == set(stored), (sorted(stored[i]["name"] for i in set(stored) - set(live)),
                                      sorted(live[i]["name"] for i in set(live) - set(stored)))
    for span_id, mine in stored.items():
        sent = live[span_id]
        for key in ("name", "traceId", "parentSpanId", "startTimeUnixNano", "endTimeUnixNano", "events", "links"):
            assert sent.get(key) == mine.get(key), (mine["name"], key)
        assert values(sent) == values(mine), mine["name"]
    return stored


def named(stored: dict[str, dict[str, Any]], prefix: str) -> list[dict[str, Any]]:
    return [s for s in stored.values() if s["name"].startswith(prefix)]


def decision(span: dict[str, Any]) -> str:
    return str(values(span)["tempergraph.decision"]["stringValue"])


@pytest.fixture
def live(monkeypatch: pytest.MonkeyPatch) -> Any:
    configure({})
    return recording(monkeypatch)


def test_a_finished_thread(repo: Path, live: Any) -> None:
    ex = standin("claude", steps=[WORK] * 3, judges=[PASS] * 3)
    assert go_breakpoint(repo, wf(), ex).exit_code is ExitCode.FINISHED
    stored = same_live_and_stored(repo, live, "F-1")
    assert named(stored, "answer") == []


def test_a_breakpoint_that_goes_on_has_its_answer_span(repo: Path, live: Any) -> None:  # TTM-B6
    spec = wf()
    ex = standin("claude", steps=[WORK] * 3, judges=[PASS] * 3)
    assert go_breakpoint(repo, spec, ex, pause_before=("build",)).exit_code is ExitCode.PAUSED
    done = resume(spec, "F-1", repo, registry(ex), decision="proceed", settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message
    stored = same_live_and_stored(repo, live, "F-1")
    [answer] = named(stored, "answer build")
    assert decision(answer) == "proceed" and values(answer)["tempergraph.wait_s"]["doubleValue"] >= 0
    [resumed] = named(stored, "segment 1")
    assert answer["parentSpanId"] == resumed["spanId"] and answer["startTimeUnixNano"] == resumed["startTimeUnixNano"]
    [pause] = [e for e in named(stored, "segment 0")[0]["events"] if e["name"] == names.PAUSE_EVENT]
    assert pause["attributes"]


def test_a_breakpoint_that_stops_and_then_goes_on_has_one_answer_span_each(repo: Path, live: Any) -> None:  # TTM-B6
    spec = wf()
    ex = standin("claude", steps=[WORK] * 3, judges=[PASS] * 3)
    assert go_breakpoint(repo, spec, ex, pause_before=("plan",)).exit_code is ExitCode.PAUSED
    stop = resume(spec, "F-1", repo, registry(ex), decision="stop", settings=NO_SLEEP)
    assert stop.exit_code is ExitCode.STOPPED
    done = resume(spec, "F-1", repo, registry(ex), settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message
    stored = same_live_and_stored(repo, live, "F-1")
    assert [decision(a) for a in sorted(named(stored, "answer"), key=lambda a: a["startTimeUnixNano"])] == ["stop"]


def test_two_breakpoints_one_on_the_resume(repo: Path, live: Any) -> None:  # TTM-B6
    spec = wf()
    ex = standin("claude", steps=[WORK] * 3, judges=[PASS] * 3)
    go_breakpoint(repo, spec, ex, pause_before=("plan",))
    again = resume(spec, "F-1", repo, registry(ex), decision="proceed",
                   settings=dataclasses.replace(NO_SLEEP, pause_before=("plan", "manual_brief")))
    assert again.exit_code is ExitCode.PAUSED
    done = resume(spec, "F-1", repo, registry(ex), decision="proceed", settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message
    stored = same_live_and_stored(repo, live, "F-1")
    assert sorted(decision(a) for a in named(stored, "answer")) == ["proceed", "proceed"]
    assert {a["name"] for a in named(stored, "answer")} == {"answer plan", "answer manual_brief"}


def test_a_back_trip_and_a_retry(repo: Path, live: Any) -> None:
    ex = standin("claude", steps=[WORK] * 4, judges=[FAIL, PASS, PASS, PASS])
    out = go_breakpoint(repo, wf(retry_budget=2), ex)
    assert out.exit_code is ExitCode.FINISHED, out.message
    stored = same_live_and_stored(repo, live, "F-1")
    assert len(named(stored, "attempt")) >= 4


def test_a_serial_map_with_a_pause_and_an_answer(repo: Path, live: Any) -> None:
    from .test_fallback_breakpoint import FAIL as UNMET  # noqa: F401
    from .test_map import FAIL as ITEM_FAIL
    from .test_run import judge

    spec = mapped(check=p2_fails_once)
    steps = [planner(THREE), item_ok(), item_ok(), item_ok(), item_ok(), item_ok()]
    ex = standin("claude", steps=steps, judges=[judge(), judge(), judge(), judge(ITEM_FAIL), judge(ITEM_FAIL)])
    out = start(spec, "M-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.PAUSED, out.message
    ex2 = standin("claude", steps=[item_ok(), WORK], judges=[judge(), judge()])
    done = resume(spec, "M-1", repo, registry(ex2), decision="retry", settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message
    stored = same_live_and_stored(repo, live, "M-1")
    assert [decision(a) for a in named(stored, "answer")] == ["retry"]
    assert len(named(stored, "unit phase")) >= 1


def test_a_concurrent_map(repo: Path, live: Any) -> None:
    ex = ByItem(FOUR, hold_s=0.05)
    out = start(concurrent(concurrency=2), "M-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED, out.message
    same_live_and_stored(repo, live, "M-1")


def test_a_usage_limit_pause_and_its_resume(repo: Path, live: Any) -> None:
    import time

    from .test_run import DRAFT, REVIEW, go
    from .test_usage_limit import refused

    ex = standin("claude", steps=[refused(time.time() + 3600)])
    assert go(repo, ex, two_step(), task="U-1").exit_code is ExitCode.PAUSED
    ex.steps, ex.judges = [DRAFT, REVIEW], [judge(), judge()]
    done = resume(two_step(), "U-1", repo, registry(ex), settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message
    stored = same_live_and_stored(repo, live, "U-1")
    assert {s["name"] for s in stored.values()} >= {"segment 0", "segment 1"}


def test_a_gate_pause_that_is_stopped_and_then_continued(repo: Path, live: Any) -> None:
    from .test_run import DRAFT, REVIEW, go, verdict_block

    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    assert go(repo, ex, two_step(), task="S-1").exit_code is ExitCode.PAUSED
    stop = resume(two_step(), "S-1", repo, registry(ex), decision="stop", settings=NO_SLEEP)
    assert stop.exit_code is ExitCode.STOPPED, stop.message
    ex.steps, ex.judges = [DRAFT, REVIEW], [judge(), judge()]
    done = resume(two_step(), "S-1", repo, registry(ex), decision="retry", settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message
    stored = same_live_and_stored(repo, live, "S-1")
    # the `retry` that reopens a stopped thread is in the ledger and not in `run.jsonl`: no span can be made of it
    assert sorted(decision(a) for a in named(stored, "answer")) == ["stop"]


def test_a_script_unit_sent_back_is_one_trace_live_and_stored(repo: Path, live: Any) -> None:  # TSX-B1
    from .test_gate_back import A_DONE, fail, finding, fixture, plan
    from .test_gate_back import PASS as CHECK_PASS
    from .test_run import go as run_go

    plan(fail(finding("c-a", "first problem", "notes.md", "do it")), CHECK_PASS)
    ex = standin("claude", steps=[A_DONE, A_DONE], judges=[judge(), judge()])
    assert run_go(repo, ex, fixture(), task="B-1").exit_code is ExitCode.FINISHED
    stored = same_live_and_stored(repo, live, "B-1")
    by_id = {s["spanId"]: s for s in stored.values()}
    for span in stored.values():  # every child lies inside its parent, as sent
        parent = by_id.get(span.get("parentSpanId"))
        if parent is not None:
            assert parent["startTimeUnixNano"] <= span["startTimeUnixNano"], span["name"]
            assert span["endTimeUnixNano"] <= parent["endTimeUnixNano"], span["name"]
