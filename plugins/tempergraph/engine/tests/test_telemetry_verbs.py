"""`stats export` and `stats --drops` (TEL-B46 to TEL-B48, TSX-B1, TSX-B2, TSX-B4, TSX-B5, TTM-B11).

Threads are runs with stand-in executors, or copies of their run folders; transports are replaced or a stub
receiver listens on loopback. No optional package, no session.
"""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.durability.lock import RunLock
from tempergraph.executors.standins import ScriptedCall, ScriptedExecutor, answer, standin
from tempergraph.observe.rows import touch_index
from tempergraph.observe.telemetry import delivery, names, wire
from tempergraph.run.runner import RunSettings, start
from tempergraph.store.layout import home_path, lock_path, run_dir, state_root_path

from .conftest import hash_tree
from .fixtures.workflows import two_step
from .test_cli import cli
from .test_map import THREE, item_ok, mapped, planner
from .test_map import run as run_map
from .test_map_concurrent import ByItem, concurrent
from .test_map_concurrent import go as go_map
from .test_run import DRAFT, go, judge, records, registry, verdict_block
from .test_telemetry_delivery import Fake, Receiver, hanging, recording, refusing, spans_of, stand_in
from .test_telemetry_live import configure, dropped_attribute, happy, outbox_spans, sent_spans

CANARY = "canary-stored-3"
INSTALL = "-m pip install 'tempergraph[otel]'"
THREAD = names.ROWS["thread"].name.format(workflow="demo")
SEGMENT = names.ROWS["segment"].name.format(n=0)


def export(repo: Path, *argv: str) -> dict[str, Any]:
    code, doc, err = cli(repo, None, "stats", "export", *argv)
    assert code == 0, err
    return dict(doc)


def paused() -> ScriptedExecutor:
    return standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])


def working(tools: int = 0) -> ScriptedExecutor:
    """A run whose first session makes tool calls, so that its journal holds them."""
    draft = answer("Wrote notes.md\nARTIFACT notes: notes.md", session_id="s-draft", tools=("Read",) * tools,
                   calls=[ScriptedCall(name="Bash", ok=True, call_id="c1", capability="exec")])
    return happy(draft)


def copy_thread(repo: Path, task: str, *, exit_code: int | None = None, year: str | None = None,
                cut: str | None = None) -> Path:
    """A copy of the run folder of `demo/T-1` as `demo/<task>`, its records changed as the arguments say."""
    root = state_root_path(repo)
    target = run_dir(root, "demo", task)
    shutil.copytree(run_dir(root, "demo", "T-1"), target)
    lines = []
    for line in (target / "run.jsonl").read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        if cut is not None and record.get("kind") == cut:
            break
        if exit_code is not None and record.get("kind") == "run_exit":
            record["exit_code"] = exit_code
        if year is not None and "ts" in record:
            record["ts"] = year + record["ts"][4:]
        lines.append(json.dumps(record))
    (target / "run.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target


def by_id(found: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {s["spanId"]: s for s in found}


# -- a stored thread is sent as the live trace (TEL-AC15, TSX-AC2, TTM-AC7, AC 7) ------------------------------


def test_a_receiver_started_afterwards_gets_the_thread_as_one_trace_with_no_text(
        monkeypatch: pytest.MonkeyPatch, repo: Path) -> None:  # TEL-AC15, AC 1, AC 7
    out = start(two_step(), "T-1", {"request": f"Release notes {CANARY}"}, repo, registry(working()),
                RunSettings(sleep=lambda s: None))
    assert out.exit_code is ExitCode.FINISHED, out.message
    stand_in(monkeypatch)
    receiver = Receiver()
    try:
        configure({"endpoint": f"http://127.0.0.1:{receiver.port}"})
        before = hash_tree(state_root_path(repo))
        doc = export(repo, "demo/T-1")
        first = len(receiver.requests)
        export(repo, "demo/T-1")
    finally:
        receiver.close()
    got, again = ([s for _, _, data in part for s in spans_of(json.loads(data))]
                  for part in (receiver.requests[:first], receiver.requests[first:]))
    assert by_id(again) == by_id(got)  # a repeated export gives the same trace
    above = next(s for s in got if s["name"] == names.ROWS["gate"].name.format(unit="draft"))
    nesting = [above["name"]]
    while above.get("parentSpanId"):
        above = by_id(got)[above["parentSpanId"]]
        nesting.append(above["name"])
    assert nesting == ["gate draft", "attempt 1", "unit draft", SEGMENT, THREAD]
    assert hash_tree(state_root_path(repo)) == before
    assert (doc["sink"], doc["threads"], doc["spans_sent"], doc["spans_queued"], doc["unread"]) == (
        "obs", 1, len(got), 0, [])
    assert doc["schema_version"] == 1 and len({s["traceId"] for s in got}) == 1
    assert {THREAD, SEGMENT} <= {s["name"] for s in got}
    assert CANARY not in b"".join(data for _, _, data in receiver.requests).decode()
    # TSX-B1: the run had no sink, so nothing of it was dropped, and no value is missing for that
    assert dropped_attribute(next(s for s in got if s["name"] == SEGMENT)) == 0
    assert "tempergraph.spans_dropped" not in doc["missing"]


def test_a_window_sends_the_threads_that_ended_in_it(monkeypatch: pytest.MonkeyPatch,
                                                    repo: Path) -> None:  # TEL-AC15, TSX-AC6, AC 7
    assert go(repo, happy()).exit_code is ExitCode.FINISHED
    assert go(repo, paused(), task="T-2").exit_code is ExitCode.PAUSED
    copy_thread(repo, "T-3", exit_code=1)  # stopped
    copy_thread(repo, "T-4", exit_code=5)  # failed
    copy_thread(repo, "T-5", year="2020")  # ended before the window
    (run_dir(state_root_path(repo), "demo", "T-9") / "run.jsonl").mkdir(parents=True)  # cannot be read
    fake = recording(monkeypatch)
    configure({})
    before = hash_tree(state_root_path(repo))
    doc = export(repo, "--since", "2021-01-01")
    assert (doc["threads"], doc["unread"]) == (3, ["demo/T-9"])
    assert doc["spans_sent"] == len(sent_spans(fake)) > 0
    assert len({s["traceId"] for s in sent_spans(fake)}) == 3
    empty = export(repo, "--since", "2999-01-01")
    assert (empty["threads"], empty["spans_sent"], empty["spans_queued"]) == (0, 0, 0)
    fake.sent.clear()
    assert export(repo, "demo/T-2")["threads"] == 1  # a paused thread is sent when it is named
    assert {THREAD, SEGMENT} <= {s["name"] for s in sent_spans(fake)}
    assert hash_tree(state_root_path(repo)) == before


def test_the_stored_trace_is_the_live_one_and_pruned_values_are_missing(
        monkeypatch: pytest.MonkeyPatch, repo: Path) -> None:  # TSX-AC2, TTM-AC7, AC 7
    live = recording(monkeypatch)
    configure({})
    assert go(repo, working()).exit_code is ExitCode.FINISHED
    sent_live = by_id(sent_spans(live))
    stored = recording(monkeypatch)
    doc = export(repo, "demo/T-1")
    assert by_id(sent_spans(stored)) == sent_live  # TSX-B1: ids, names, parents, times and attributes

    status = cli(repo, None, "status")[1]["threads"]
    kept = hash_tree(state_root_path(repo))
    stored.sent.clear()  # the receiver deletes the trace
    assert cli(repo, None, "status")[1]["threads"] == status and hash_tree(state_root_path(repo)) == kept

    for journal in run_dir(state_root_path(repo), "demo", "T-1").glob("sessions/*/activity.jsonl"):
        journal.unlink()
    pruned = export(repo, "demo/T-1")
    after = by_id(sent_spans(stored))
    assert "gen_ai.tool.name" in pruned["missing"] and "gen_ai.tool.name" not in doc["missing"]
    assert set(after) < set(sent_live)  # the tool spans are gone, and nothing is new
    for span_id, span in after.items():
        assert (span["name"], span.get("parentSpanId")) == (
            sent_live[span_id]["name"], sent_live[span_id].get("parentSpanId"))


class SecondItemLast(ByItem):
    """A concurrent map's stand-in whose second item starts its step only once the first item's gate has left."""

    def __init__(self, sent: Fake) -> None:
        super().__init__(THREE[:2])
        self.fake = sent

    def run_step(self, req: SessionRequest, sink: Any) -> SessionResult:
        if self.whose(req) == ("phase", "p2"):
            wait_for_gate(self.fake)
        return super().run_step(req, sink)


def wait_for_gate(fake: Fake) -> None:
    """Holds the caller until the live export has sent a `gate` span of the map (10 s at most)."""
    name, deadline = names.ROWS["gate"].name.format(unit="phase"), time.monotonic() + 10
    while name not in [s["name"] for s in sent_spans(fake)] and time.monotonic() < deadline:
        time.sleep(0.01)


@pytest.mark.parametrize("mode", ["sequential", "concurrent"])
def test_a_map_sent_live_is_the_stored_trace(monkeypatch: pytest.MonkeyPatch, repo: Path, mode: str) -> None:
    # TSX-AC2 (TSX-B1), TEL-B15, AC 1, AC 7: a unit that goes on after an item's gate is sent once, when it has ended
    live = recording(monkeypatch)
    configure({})
    if mode == "sequential":
        def second(req: SessionRequest) -> SessionResult:
            wait_for_gate(live)
            return item_ok()

        steps = [planner(THREE[:2]), item_ok(), second, answer("Joined.", session_id="join")]
        out, _ = run_map(repo, mapped(), steps, [judge(), judge(), judge(), judge()], task="T-1")
    else:
        out = go_map(repo, concurrent(concurrency=1), SecondItemLast(live), task="T-1")
    assert out.exit_code is ExitCode.FINISHED, out.message
    sent = sent_spans(live)
    stored = recording(monkeypatch)
    export(repo, "demo/T-1")
    assert len(sent) == len(by_id(sent)) and by_id(sent) == by_id(sent_spans(stored))


def test_a_running_thread_sends_its_closed_spans_only(monkeypatch: pytest.MonkeyPatch,
                                                     repo: Path) -> None:  # TEL-AC15, AC 7
    assert go(repo, happy()).exit_code is ExitCode.FINISHED
    copy_thread(repo, "T-6", cut="run_exit")
    fake = recording(monkeypatch)
    configure({})
    lock = RunLock(lock_path(state_root_path(repo), "demo", "T-6")).acquire()
    try:
        export(repo, "demo/T-6")
    finally:
        lock.release()
    running = {s["name"] for s in sent_spans(fake)}
    assert running and not {THREAD, SEGMENT} & running
    fake.sent.clear()
    export(repo, "demo/T-6")  # a killed process: what it left is sent
    assert {THREAD, SEGMENT} <= {s["name"] for s in sent_spans(fake)}


# -- no sink to send to, and a failing receiver (TSX-AC3, TSX-AC4, AC 7) ---------------------------------------


@pytest.mark.parametrize(("case", "argv", "cause"), [
    ("none", ("demo/T-1",), "no `otlp` sink"),
    ("two", ("demo/T-1",), "second"),
    ("directory", ("demo/T-1", "--sink", "share"), "share"),
    ("refused", ("demo/T-1",), "not_in_release"),
    ("no_extra", ("demo/T-1",), "no_extra"),
    ("unknown", ("demo/T-404",), "demo/T-404"),
    ("both", ("demo/T-1", "--since", "2021-01-01"), "--since"),
    ("neither", (), "--since")])
def test_export_exits_2_and_sends_nothing(monkeypatch: pytest.MonkeyPatch, repo: Path, tmp_path: Path, case: str,
                                          argv: tuple[str, ...], cause: str) -> None:  # TSX-AC3, AC 7
    assert go(repo, happy()).exit_code is ExitCode.FINISHED
    fake = recording(monkeypatch)
    share = {"name": "share", "kind": "directory", "path": str(tmp_path / "share")}
    entries: dict[str, list[dict[str, Any]]] = {
        "none": [share], "two": [{}, {"name": "second"}], "directory": [{}, share],
        "refused": [{"content": "messages"}]}
    configure(*entries.get(case, [{}]))
    if case == "no_extra":
        monkeypatch.setattr(wire, "missing_extra", lambda: True)
    code, _, err = cli(repo, None, "stats", "export", *argv)
    assert code == 2 and cause in err, err
    assert (INSTALL in err) == (case == "no_extra")
    assert fake.sent == []


@pytest.mark.parametrize("receiver", ["refusing", "silent"])
def test_a_failing_receiver_queues_the_spans_and_exits_0(monkeypatch: pytest.MonkeyPatch, repo: Path,
                                                         receiver: str) -> None:  # TSX-AC4, AC 7
    assert go(repo, working(tools=150)).exit_code is ExitCode.FINISHED
    if receiver == "refusing":
        refusing(monkeypatch)
    else:
        hanging(monkeypatch)
        monkeypatch.setattr(wire, "TIMEOUT_S", 0.3)
    configure({})
    before = hash_tree(state_root_path(repo))
    doc = export(repo, "demo/T-1")
    assert doc["spans_sent"] == 0 and doc["spans_queued"] == outbox_spans() > 100
    assert doc["missing"] and hash_tree(state_root_path(repo)) == before


@pytest.mark.parametrize("why", [wire.Unreachable("ConnectionRefusedError"), wire.Rejected("http_500")])
def test_export_stops_at_a_failed_connection_and_goes_on_after_a_rejection(
        monkeypatch: pytest.MonkeyPatch, repo: Path, why: wire.SendError) -> None:  # TSX-AC4, AC 7
    assert go(repo, working(tools=150)).exit_code is ExitCode.FINISHED
    copy_thread(repo, "T-3")
    fake = recording(monkeypatch, why)  # only the first request fails; the receiver takes the rest
    configure({})
    doc = export(repo, "--since", "2021-01-01")
    assert doc["threads"] == 2 and doc["spans_queued"] == outbox_spans()
    if isinstance(why, wire.Unreachable):
        assert (doc["spans_sent"], fake.sent) == (0, []) and doc["spans_queued"] > 300
    else:
        assert doc["spans_queued"] == 100 and doc["spans_sent"] == len(sent_spans(fake)) > 200


# -- what was dropped is shown (TEL-AC14, AC 6) ----------------------------------------------------------------


def test_drops_shows_the_counts_of_every_root_and_changes_nothing(
        monkeypatch: pytest.MonkeyPatch, repo: Path, tmp_path: Path) -> None:  # TEL-AC14, AC 6
    recording(monkeypatch)
    configure({})
    real = wire.span_json
    failing = names.ROWS["gate"].name.format(unit="draft")

    def raise_on_one(span: Any) -> Any:
        if span.name == failing:
            raise ValueError("boom")
        return real(span)

    with monkeypatch.context() as patch:
        patch.setattr(wire, "span_json", raise_on_one)
        assert go(repo, happy()).exit_code is ExitCode.FINISHED
    [recorded] = [r for r in records(repo) if r["kind"] == "export"]

    other = tmp_path / "other" / ".tempergraph"
    folder = run_dir(other, "flow", "t2")
    folder.mkdir(parents=True)
    rows = [{"kind": "export", "seq": n, "segment": n, "ts": ts, "sink": "obs", "sent": 10,
             "dropped": {"full": 952}, "outbox": 7, "reason": None}
            for n, ts in enumerate(("2020-01-01T00:00:00.000Z", "2030-01-01T00:00:00.000Z"))]
    (folder / "run.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    assert touch_index(other)

    before = [hash_tree(p) for p in (state_root_path(repo), other, home_path())]
    code, doc, err = cli(repo, None, "stats", "--drops", "--json")
    assert code == 0, err
    shown = {(r["sink"], r["state_root"], r["thread_id"]): r for r in doc["rows"]}
    mine = shown[("obs", str(state_root_path(repo).resolve()), "demo/T-1")]
    assert (mine["sent"], mine["dropped"], mine["outbox"], mine["reasons"]) == (
        recorded["sent"], {"failed": 1}, 0, [])
    theirs = shown[("obs", str(other.resolve()), "flow/t2")]
    assert (theirs["sent"], theirs["dropped"], theirs["outbox"]) == (20, {"full": 1904}, 14)
    assert len(shown) == 2

    since = cli(repo, None, "stats", "--drops", "--since", "2029-01-01")[1]
    [late] = since["rows"]
    assert (late["thread_id"], late["dropped"]) == ("flow/t2", {"full": 952})
    assert [hash_tree(p) for p in (state_root_path(repo), other, home_path())] == before


def test_drops_says_that_no_sink_exports(repo: Path) -> None:  # TEL-AC14, TSX-AC5, AC 6
    assert go(repo, happy()).exit_code is ExitCode.FINISHED
    before = [hash_tree(p) for p in (state_root_path(repo), home_path())]
    code, doc, err = cli(repo, None, "stats", "--drops")
    assert code == 0, err
    assert doc["rows"] == [] and doc["message"] == "no sink exports"
    assert [hash_tree(p) for p in (state_root_path(repo), home_path())] == before


def test_spans_that_could_not_be_encoded_or_kept_are_counted_by_the_verb(
        monkeypatch: pytest.MonkeyPatch, repo: Path) -> None:  # TSX-AC4, AC 7
    assert go(repo, working(tools=5)).exit_code is ExitCode.FINISHED
    refusing(monkeypatch)
    configure({})

    def disk_full(*args: object, **kwargs: object) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(delivery, "keep", disk_full)
    doc = export(repo, "demo/T-1")
    assert (doc["spans_sent"], doc["spans_queued"]) == (0, 0) and doc["spans_failed"] > 5  # not silent
    real = wire.span_json
    failing = names.ROWS["gate"].name.format(unit="draft")

    def raise_on_one(span: Any) -> Any:
        if span.name == failing:
            raise ValueError("boom")
        return real(span)

    monkeypatch.setattr(wire, "span_json", raise_on_one)
    recording(monkeypatch)
    assert export(repo, "demo/T-1")["spans_failed"] == 1


def test_a_receiver_that_rejects_some_spans_is_not_sent_them_again(
        monkeypatch: pytest.MonkeyPatch, repo: Path) -> None:  # TEL-B60, TSX-AC4
    assert go(repo, working()).exit_code is ExitCode.FINISHED
    fake = recording(monkeypatch, wire.Partial(2))
    configure({})
    doc = export(repo, "demo/T-1")
    assert doc["spans_rejected"] == 2 and doc["spans_queued"] == 0 and doc["spans_sent"] == len(sent_spans(fake)) - 2


def test_a_stored_thread_of_a_workflow_that_is_no_longer_registered_is_exported(
        monkeypatch: pytest.MonkeyPatch, repo: Path) -> None:  # TEL-B47
    assert go(repo, working()).exit_code is ExitCode.FINISHED
    root = state_root_path(repo)
    shutil.copytree(run_dir(root, "demo", "T-1"), run_dir(root, "gone", "T-9"))  # the catalog holds only `demo`
    fake = recording(monkeypatch)
    configure({})
    doc = export(repo, "gone/T-9")
    assert doc["spans_sent"] == len(sent_spans(fake)) > 5 and doc["unread"] == []


def test_drops_names_a_killed_segment_and_the_spans_waiting_for_a_sink_that_is_gone(
        monkeypatch: pytest.MonkeyPatch, repo: Path) -> None:  # TEL-B46, TEL-B36
    assert go(repo, working()).exit_code is ExitCode.FINISHED
    copy_thread(repo, "T-killed", cut="run_exit")  # the process died: no `run_exit`, no `export` record
    refusing(monkeypatch)
    configure({})
    assert export(repo, "demo/T-1")["spans_queued"] > 5
    configure({"name": "other"})  # the sink `obs` is not configured any more
    code, doc, err = cli(repo, None, "stats", "--drops")
    assert code == 0, err
    assert doc["unexported"] == [{"state_root": str(state_root_path(repo).resolve()), "thread_id": "demo/T-killed"}] \
        or [u["thread_id"] for u in doc["unexported"]] == ["demo/T-killed"]
    [waiting] = doc["waiting"]
    assert (waiting["sink"], waiting["configured"]) == ("obs", False) and waiting["spans"] > 5


def test_forget_counts_and_removes_the_spans_of_a_gone_state_root_and_nothing_else(
        monkeypatch: pytest.MonkeyPatch, repo: Path) -> None:  # TEL-B36
    assert go(repo, working()).exit_code is ExitCode.FINISHED
    refusing(monkeypatch)
    configure({})
    queued = export(repo, "demo/T-1")["spans_queued"]
    box = delivery.outbox(home_path(), "obs")
    (marker,) = box.glob("*.root")
    code, doc, _ = cli(repo, None, "stats", "forget", "--check")
    assert code == 0 and doc["span_outbox"] == []  # the root is there
    marker.write_text(str(repo / "gone-root"), encoding="utf-8")
    code, doc, _ = cli(repo, None, "stats", "forget", "--check")
    assert doc["span_outbox"] == [{"sink": "obs", "state_root": str(repo / "gone-root"), "spans": queued}]
    assert list(box.glob("*.json"))  # a check removes nothing
    code, doc, _ = cli(repo, None, "stats", "forget")
    assert doc["span_outbox"][0]["spans"] == queued and not list(box.glob("*.json")) and not list(box.glob("*.root"))
