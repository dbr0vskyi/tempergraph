"""The export of a run while it executes (TEL-B4, TEL-B34, TEL-B44, TEL-B45, TEL-B56, TEL-B57, TSX-B3).

Runs use stand-in executors and replaced transports: no optional package, no session, no host but loopback.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import ScriptedCall, ScriptedExecutor, answer, standin
from tempergraph.observe import sinks
from tempergraph.observe.telemetry import config, delivery, names, spans, wire
from tempergraph.run.runner import RunSettings, resume
from tempergraph.store.layout import home_path, run_dir, state_root_path

from .fixtures.workflows import two_step
from .test_cli import cli
from .test_run import DRAFT, NO_SLEEP, REVIEW, go, judge, records, registry, verdict_block
from .test_telemetry_delivery import Fake, Receiver, hanging, recording, refusing, spans_of, stand_in

CANARY = "canary-live-5"
INSTALL = "-m pip install 'tempergraph[otel]'"


def configure(*entries: dict[str, Any]) -> None:
    """The `otlp` sinks of the home folder's `sinks.json`; each entry is a loopback sink named `obs` unless it says."""
    folder = home_path() / "config"
    folder.mkdir(parents=True, exist_ok=True)
    rows = [{"name": "obs", "kind": "otlp", "endpoint": "http://127.0.0.1:6006", **e} for e in entries]
    (folder / "sinks.json").write_text(json.dumps({"sinks": rows}), encoding="utf-8")


def happy(draft: Any = DRAFT) -> ScriptedExecutor:
    return standin("claude", steps=[draft, REVIEW], judges=[judge(), judge()])


def exports(repo: Path, task: str = "T-1") -> list[dict[str, Any]]:
    return [r for r in records(repo, task) if r["kind"] == "export"]


def verdicts(repo: Path, task: str) -> list[Any]:
    return [(r["unit"], r.get("verdict"), r.get("token")) for r in records(repo, task) if r["kind"] == "gate"]


def outbox_spans(sink: str = "obs") -> int:
    return sum(len(spans_of(json.loads(p.read_text(encoding="utf-8"))))
               for p in delivery.outbox(home_path(), sink).glob("*.json"))


def sent_spans(fake: Fake) -> list[dict[str, Any]]:
    return [s for document in fake.sent for s in spans_of(document)]


def dropped_attribute(span: dict[str, Any]) -> int | None:
    """What a `segment` span in OTLP JSON says was dropped."""
    found = [a["value"] for a in span["attributes"] if a["key"] == "tempergraph.spans_dropped"]
    return int(found[0]["intValue"]) if found else None


def waiting_documents(sink: str = "obs") -> list[dict[str, Any]]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in delivery.outbox(home_path(), sink).glob("*.json")]


def whole_trace(repo: Path, sink: str = "obs", task: str = "T-1") -> list[spans.Span]:
    """Every span the run's stored records give, as the builder makes them for this sink."""
    entry = {"name": sink, "kind": "otlp", "endpoint": "http://127.0.0.1:6006"}
    folder = run_dir(state_root_path(repo), "demo", task)
    return spans.build(folder, key=delivery.sink_key(home_path(), sink), sink=config.read(entry, home_path()),
                       home=home_path()).spans


# -- a failure never changes the run, and every span is accounted for (TEL-AC3, TEL-AC10, TEL-AC21, AC 5) --------


class Raising:
    def send(self, document: dict[str, Any], timeout_s: float | None = None) -> None:
        raise RuntimeError("boom")


@pytest.mark.parametrize("broken", ["transport", "span", "root", "build"])
def test_an_exporter_that_raises_changes_nothing(monkeypatch: pytest.MonkeyPatch, repo: Path,
                                                 broken: str) -> None:  # TEL-AC3, TEL-AC21, AC 5
    base = go(repo, happy(), task="T-0")
    configure({})
    fake = recording(monkeypatch)
    failing = names.ROWS["gate"].name.format(unit="draft")
    if broken == "root":  # the thread's span goes last, after the segment's own
        failing = names.ROWS["thread"].name.format(workflow="demo")

    def raise_on_one(span: spans.Span, real: Any = wire.span_json) -> Any:
        if span.name == failing:
            raise ValueError("boom")
        return real(span)

    def raise_always(*args: object, **kwargs: object) -> None:
        raise ValueError("boom")

    if broken == "transport":
        monkeypatch.setattr(wire, "transport", lambda sink: Raising())
    elif broken in ("span", "root"):
        monkeypatch.setattr(wire, "span_json", raise_on_one)
    else:
        monkeypatch.setattr(spans, "build", raise_always)
    out = go(repo, happy())
    assert base.exit_code is ExitCode.FINISHED
    assert (out.exit_code, out.reason) == (base.exit_code, base.reason)
    assert verdicts(repo, "T-1") == verdicts(repo, "T-0") != []
    [row] = exports(repo)
    if broken == "transport":
        assert (row["sent"], row["outbox"]) == (0, outbox_spans()) and row["outbox"] > 0
    elif broken in ("span", "root"):
        assert row["dropped"] == {"failed": 1} and row["sent"] == len(sent_spans(fake)) > 0
        assert failing not in [s["name"] for s in sent_spans(fake)]
        [segment] = [s for s in sent_spans(fake) if s["name"] == names.ROWS["segment"].name.format(n=0)]
        assert dropped_attribute(segment) == 1  # TTM-B2: the trace says what the record says
    else:
        assert (row["sent"], row["outbox"], row["reason"]) == (0, 0, "failed")


@pytest.mark.parametrize("sink_names", [("obs",), ("obs", "second")])
def test_a_silent_receiver_costs_at_most_max_wait_and_the_surplus_is_counted(
        monkeypatch: pytest.MonkeyPatch, repo: Path, sink_names: tuple[str, ...]) -> None:
    # TEL-AC10, TEL-AC21, AC 5
    many = answer("Wrote notes.md\nARTIFACT notes: notes.md", session_id="s-draft", tools=("Read",) * 2500)
    began = time.monotonic()
    assert go(repo, happy(many), task="T-0").exit_code is ExitCode.FINISHED
    bare = time.monotonic() - began
    configure(*({"name": name, "max_wait_s": 4} for name in sink_names))
    fake = hanging(monkeypatch)
    try:
        began = time.monotonic()
        out = go(repo, happy(many))
        took = time.monotonic() - began
    finally:
        fake.release.set()
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert took - bare < 4 + 3, (took, bare)  # one bound for all sinks, not the sum; 3 s of slack for a slow machine
    rows = {r["sink"]: r for r in exports(repo)}
    assert set(rows) == set(sink_names)
    for name, row in rows.items():
        assert row["sent"] == 0 and row["dropped"]["full"] > 0
        assert row["outbox"] == outbox_spans(name) <= 2048
        built = len(whole_trace(repo, name))
        assert row["outbox"] + sum(row["dropped"].values()) == built > 2500
        [segment] = [s for d in waiting_documents(name) for s in spans_of(d)
                     if s["name"] == names.ROWS["segment"].name.format(n=0)]
        assert dropped_attribute(segment) == sum(row["dropped"].values())  # TTM-B2: kept, and it counts them all


# -- what starts an export and what it records (TEL-AC20, TEL-AC6, TSX-AC1, TEL-AC9, AC 5) ----------------------


def test_no_otlp_sink_sends_nothing(monkeypatch: pytest.MonkeyPatch, repo: Path) -> None:  # TEL-AC6, AC 5
    fake = recording(monkeypatch)
    assert go(repo, happy()).exit_code is ExitCode.FINISHED
    assert fake.sent == [] and fake.schemes == [] and exports(repo) == []


def test_a_sink_alone_sends_the_trace(monkeypatch: pytest.MonkeyPatch, repo: Path,
                                      caplog: pytest.LogCaptureFixture) -> None:  # TEL-AC20, TEL-AC6, AC 3, AC 5
    caplog.set_level(logging.DEBUG)
    stand_in(monkeypatch)
    headers = home_path() / "config" / "headers"
    headers.mkdir(parents=True)
    (headers / "obs").write_text(f"x-api-key: {CANARY}\n", encoding="utf-8")
    receiver = Receiver()
    try:
        configure({"endpoint": f"http://127.0.0.1:{receiver.port}", "headers_profile": "obs"})
        out = go(repo, happy())
    finally:
        receiver.close()
    assert out.exit_code is ExitCode.FINISHED and out.warnings == []
    documents = [json.loads(data) for _, _, data in receiver.requests]
    assert all(set(d) == {"resourceSpans"} for d in documents)  # spans and no metric
    for path, sent_headers, _ in receiver.requests:
        assert path == "/v1/traces" and ("x-api-key", CANARY) in sent_headers
    assert CANARY not in json.dumps(records(repo)) + caplog.text
    got = [s for d in documents for s in spans_of(d)]
    assert sorted(s["spanId"] for s in got) == sorted(s.span_id for s in whole_trace(repo))  # each once, all
    [row] = exports(repo)
    assert row | {"sent": len(got), "dropped": {}, "outbox": 0, "reason": None, "sink": "obs"} == row


def test_each_segment_records_each_sink_once(monkeypatch: pytest.MonkeyPatch, repo: Path) -> None:  # TSX-AC1, AC 5
    fake = recording(monkeypatch)
    configure({}, {"name": "later", "content": "messages"})
    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    first = go(repo, ex)
    assert first.exit_code is ExitCode.PAUSED
    ex.steps, ex.judges = [REVIEW], [judge()]
    second = resume(two_step(), "T-1", repo, registry(ex), decision="proceed", settings=NO_SLEEP)
    assert second.exit_code is ExitCode.FINISHED
    for out in (first, second):
        assert out.warnings[0].startswith("not_in_release: sink 'later':"), out.warnings
    rows = exports(repo)
    assert sorted((r["segment"], r["sink"]) for r in rows) == [(0, "later"), (0, "obs"), (1, "later"), (1, "obs")]
    for row in rows:
        if row["sink"] == "obs":
            assert row["sent"] > 0 and row["reason"] is None and row["dropped"] == {}
        else:
            assert (row["sent"], row["outbox"], row["reason"]) == (0, 0, "not_in_release")
    assert sum(r["sent"] for r in rows) == len(sent_spans(fake))
    ids = [s["spanId"] for s in sent_spans(fake)]
    assert len({s["traceId"] for s in sent_spans(fake)}) == 1
    assert len(ids) == len(set(ids)) + 1  # the thread's span goes again at the end of the second segment


@pytest.mark.parametrize("word", ["no_extra", "no_headers"])
def test_a_disabled_sink_says_why_and_the_run_goes_on(monkeypatch: pytest.MonkeyPatch, repo: Path,
                                                      word: str) -> None:  # TEL-AC9, AC 5
    fake = recording(monkeypatch)
    if word == "no_extra":
        monkeypatch.setattr(wire, "missing_extra", lambda: True)
    configure({"headers_profile": "absent"} if word == "no_headers" else {})
    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    first = go(repo, ex)
    ex.steps, ex.judges = [REVIEW], [judge()]
    second = resume(two_step(), "T-1", repo, registry(ex), decision="proceed", settings=NO_SLEEP)
    assert (first.exit_code, second.exit_code) == (ExitCode.PAUSED, ExitCode.FINISHED)
    for out in (first, second):
        assert out.warnings[0].startswith(f"{word}: sink 'obs':"), out.warnings
        assert out.warnings[0].endswith(INSTALL) == (word == "no_extra")
    assert fake.sent == []
    assert [(r["reason"], r["sent"], r["outbox"]) for r in exports(repo)] == [(word, 0, 0)] * 2


# -- no text, loopback only, and what was refused waits (TCL-AC1, CST-AC19, TEL-AC8, TEL-AC11, AC 4) -------------


def with_canary() -> ScriptedExecutor:
    draft = answer(f"Wrote notes.md {CANARY}\nARTIFACT notes: notes.md", session_id="s-draft",
                   calls=[ScriptedCall(name="Bash", ok=True, call_id="c1", capability="exec", target=CANARY)])
    said = verdict_block("MET").replace("notes.md:1 shows it", CANARY)
    return standin("claude", steps=[draft, REVIEW], judges=[judge(said), judge(said)])


@pytest.mark.parametrize("accepts", [True, False])
def test_no_text_and_no_key_leaves_a_run(monkeypatch: pytest.MonkeyPatch, repo: Path,
                                         caplog: pytest.LogCaptureFixture, accepts: bool) -> None:
    # TCL-AC1, CST-AC19, AC 4
    caplog.set_level(logging.DEBUG)
    fake = recording(monkeypatch, *([] if accepts else [wire.Rejected("http_500")] * 100))
    configure({})
    from tempergraph.run.runner import start

    ex = with_canary()
    out = start(two_step(), "T-1", {"request": f"Release notes {CANARY}"}, repo, registry(ex),
                RunSettings(sleep=lambda s: None))
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert CANARY in ex.calls[0].request.prompt  # it was there to leak
    waiting = [p.read_text(encoding="utf-8") for p in delivery.outbox(home_path(), "obs").glob("*.json")]
    exported = json.dumps(fake.sent) + "".join(waiting)
    assert exported != "[]" and bool(waiting) is not accepts
    said = exported + json.dumps(exports(repo)) + json.dumps(out.warnings) + caplog.text
    key = (home_path() / "outbox" / "obs.key").read_text(encoding="ascii")
    assert CANARY not in said and key not in said


def test_a_host_beyond_loopback_is_refused_and_the_run_starts(monkeypatch: pytest.MonkeyPatch,
                                                             repo: Path) -> None:  # TEL-AC8, AC 4
    fake = recording(monkeypatch)
    configure({"endpoint": "http://10.1.2.3:6006"})
    out = go(repo, happy())
    assert out.exit_code is ExitCode.FINISHED and out.warnings[0].startswith("not_in_release: sink 'obs': 10.1.2.3")
    assert fake.sent == [] and [r["reason"] for r in exports(repo)] == ["not_in_release"]


def test_spans_of_a_refusing_receiver_wait_for_a_flush(monkeypatch: pytest.MonkeyPatch,
                                                      repo: Path) -> None:  # TEL-AC11, AC 4
    refusing(monkeypatch)
    configure({})
    assert go(repo, happy()).exit_code is ExitCode.FINISHED
    [row] = exports(repo)
    assert row["sent"] == 0 and row["outbox"] == outbox_spans() > 0
    fake = recording(monkeypatch)
    code, doc, err = cli(repo, None, "stats", "flush")
    assert code == 0, err
    assert len(sent_spans(fake)) == row["outbox"] and outbox_spans() == 0


def test_waiting_spans_go_only_to_the_receiver_of_their_repository(monkeypatch: pytest.MonkeyPatch,
                                                                  repo: Path) -> None:  # TEL-AC11, AC 6
    configure({"endpoint": "http://127.0.0.1:6006"})  # the home folder's `obs`, which this repository replaces
    own = state_root_path(repo) / "config"
    own.mkdir(parents=True, exist_ok=True)
    (own / "sinks.json").write_text(json.dumps({"sinks": [
        {"name": "obs", "kind": "otlp", "endpoint": "http://127.0.0.1:6007"}]}), encoding="utf-8")
    refusing(monkeypatch)
    assert go(repo, happy()).exit_code is ExitCode.FINISHED
    queued = outbox_spans()
    assert queued > 0
    got: list[tuple[str, int]] = []

    class To:
        def __init__(self, sink: config.OtlpSink) -> None:
            self.endpoint = sink.endpoint

        def send(self, document: dict[str, Any], timeout_s: float | None = None) -> None:
            got.append((self.endpoint, len(spans_of(document))))

    monkeypatch.setattr(wire, "transport", To)
    away = state_root_path(repo).with_name("moved-away")
    state_root_path(repo).rename(away)  # what this repository named cannot be read: nothing goes anywhere
    assert sinks.main(["flush"]) == 0
    assert got == [] and outbox_spans() == queued
    away.rename(state_root_path(repo))
    assert sinks.main(["flush"]) == 0  # the background flush, which is given no repository
    assert {endpoint for endpoint, _ in got} == {"http://127.0.0.1:6007"}
    assert sum(n for _, n in got) == queued and outbox_spans() == 0


# -- a surplus at one gate, a refused file, a partial answer, the order of warnings ---------------------------------


def test_more_than_the_queue_holds_closing_at_one_gate_is_not_dropped_by_a_healthy_receiver(
        monkeypatch: pytest.MonkeyPatch, repo: Path) -> None:  # TEL-B34
    many = answer("Wrote notes.md\nARTIFACT notes: notes.md", session_id="s-draft", tools=("Read",) * 2500)
    fake = recording(monkeypatch)
    send = fake.send

    def slowly(document: dict[str, Any], timeout_s: float | None = None) -> None:
        time.sleep(0.02)  # a receiver that answers, but not within the time the spans take to close
        send(document, timeout_s)

    monkeypatch.setattr(fake, "send", slowly)
    configure({})
    assert go(repo, happy(many)).exit_code is ExitCode.FINISHED
    [row] = exports(repo)
    assert row["dropped"] == {} and row["outbox"] == 0 and row["sent"] == len(sent_spans(fake)) > 2500
    assert len({s["spanId"] for s in sent_spans(fake)}) == len(whole_trace(repo))


def test_a_partial_answer_is_counted_and_not_kept(monkeypatch: pytest.MonkeyPatch, repo: Path) -> None:  # TEL-B60
    fake = recording(monkeypatch, wire.Partial(1))
    configure({})
    assert go(repo, happy()).exit_code is ExitCode.FINISHED
    [row] = exports(repo)
    assert row["dropped"] == {"rejected": 1} and row["outbox"] == 0 and row["sent"] == len(sent_spans(fake)) - 1
    assert outbox_spans() == 0


def test_a_sinks_file_refused_as_a_whole_is_said_once_per_segment(monkeypatch: pytest.MonkeyPatch,
                                                                  repo: Path) -> None:  # TSX-B3
    fake = recording(monkeypatch)
    folder = home_path() / "config"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "sinks.json").write_text(json.dumps({"sinks": [
        {"name": "obs", "kind": "otlp", "endpoint": "http://127.0.0.1:6006"}, {"name": "d", "kind": "directory"}]}),
        encoding="utf-8")
    out = go(repo, happy())
    assert out.exit_code is ExitCode.FINISHED and fake.sent == []
    assert len(out.warnings) == 1 and out.warnings[0].startswith("bad_setting: sink 'sinks.json':")
    assert str(home_path()) not in out.warnings[0]
    [row] = exports(repo)
    assert (row["sink"], row["reason"], row["sent"]) == ("sinks.json", "bad_setting", 0)


def test_run_check_says_which_otlp_sink_a_run_would_refuse(monkeypatch: pytest.MonkeyPatch, repo: Path) -> None:
    # TEL-B38, TSX-B3 (the preflight of `run --check`)
    from tempergraph.observe.telemetry import export

    monkeypatch.setattr(wire, "missing_extra", lambda: True)
    configure({}, {"name": "later", "content": "messages"})
    said = export.refusals(home_path(), state_root_path(repo))
    assert [w.split(":")[0] for w in said] == ["no_extra", "not_in_release"] or any(w.startswith("no_extra") for w in said)
    assert any(INSTALL in w for w in said)


def test_a_rerun_gives_the_install_command_first_and_exports_its_own_thread(monkeypatch: pytest.MonkeyPatch,
                                                                         repo: Path) -> None:  # TEL-B38
    import dataclasses

    from tempergraph.run import rerun as rerun_module
    from tempergraph.run.rerun import rerun

    real = rerun_module._workspace_plan
    monkeypatch.setattr(rerun_module, "_workspace_plan", lambda *a, **k: dataclasses.replace(
        real(*a, **k), warnings=("plan_note: stands for any warning of the rerun's own plan",)))
    configure({})
    assert go(repo, happy()).exit_code is ExitCode.FINISHED
    monkeypatch.setattr(wire, "missing_extra", lambda: True)
    ex = standin("claude", steps=[REVIEW], judges=[judge()])
    out = rerun(two_step(), "T-1", repo, registry(ex), start_at="review", task_id="T-2", settings=NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert out.warnings[0].startswith("no_extra: sink 'obs':") and out.warnings[0].endswith(INSTALL)
    assert out.warnings[1].startswith("plan_note:"), out.warnings  # the plan's own warnings follow the export's
    assert [(r["sink"], r["reason"]) for r in exports(repo, "T-2")] == [("obs", "no_extra")]


def test_a_sender_that_crashes_changes_nothing_and_prints_no_traceback(
        monkeypatch: pytest.MonkeyPatch, repo: Path, capfd: pytest.CaptureFixture[str]) -> None:  # TEL-B4
    recording(monkeypatch)
    configure({})
    real = wire.request_json
    calls: list[int] = []

    def crash_once(resource: Any, encoded: Any) -> Any:
        if not calls and threading.current_thread().name.startswith("export-"):
            calls.append(1)
            raise SystemExit(3)  # not an Exception: only the sender thread's own catch holds it
        return real(resource, encoded)

    monkeypatch.setattr(wire, "request_json", crash_once)
    assert go(repo, happy()).exit_code is ExitCode.FINISHED
    [row] = exports(repo)
    assert row["reason"] == "failed" and calls
    assert "Traceback" not in capfd.readouterr().err


def test_a_run_with_no_otlp_sink_imports_no_telemetry_module(repo: Path) -> None:  # TEL-B56
    import sys

    held = {k: sys.modules.pop(k) for k in list(sys.modules) if k.startswith("tempergraph.observe.telemetry")}
    try:
        assert go(repo, happy()).exit_code is ExitCode.FINISHED
        assert not [k for k in sys.modules if k.startswith("tempergraph.observe.telemetry")]
    finally:
        sys.modules.update(held)
