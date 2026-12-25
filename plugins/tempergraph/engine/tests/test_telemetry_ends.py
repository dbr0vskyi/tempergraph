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
from tempergraph.observe.telemetry import names, wire
from tempergraph.run.runner import resume, start

from .test_fallback_breakpoint import FAIL, PASS, WORK, wf
from .test_fallback_breakpoint import go as go_breakpoint
from .test_map import THREE, item_ok, mapped, p2_fails_once, planner
from .test_map_concurrent import FOUR, ByItem, concurrent
from .test_run import NO_SLEEP, registry
from .test_telemetry_delivery import recording
from .test_telemetry_live import configure, sent_spans, whole_trace

AMBIENT = {names.SPANS_DROPPED, names.MISSING}  # what a live export counts at the end and a stored one cannot


def values(span: dict[str, Any]) -> dict[str, Any]:
    return {a["key"]: a["value"] for a in span["attributes"] if a["key"] not in AMBIENT}


def same_live_and_stored(repo: Path, fake: Any, task: str) -> dict[str, dict[str, Any]]:
    """Every span the live export sent, the last time it was sent, is the span the stored records give."""
    stored = {s.span_id: wire.span_json(s) for s in whole_trace(repo, task=task)}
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
