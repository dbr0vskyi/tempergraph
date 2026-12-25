"""The spans of a thread, built from its records as the mapping table says (TTM-B1 to TTM-B11, TEL-B14 to TEL-B24).

No test needs the optional packages or a live session: a fixture thread is written to disk and the builder reads it.
The fixture helpers (`Thread`, `sink`, `KEY`) are for the later telemetry test files too.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.observe import sinks
from tempergraph.observe.telemetry import config, spans, wire

KEY = bytes(range(32))
T0 = datetime(2026, 1, 1, tzinfo=UTC)
CANARY = "canary-text-7"
SPEC = Path(__file__).resolve().parents[2] / "docs" / "specs" / "telemetry-trace-mapping.spec.md"


def iso(at: float) -> str:
    return (T0 + timedelta(seconds=at)).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def epoch(at: float) -> float:
    return (T0 + timedelta(seconds=at)).timestamp()


@pytest.fixture(autouse=True)
def offline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(wire, "missing_extra", lambda: False)


def sink(home: Path, **settings: object) -> config.OtlpSink:
    out = config.read({"name": "obs", "kind": "otlp", "endpoint": "http://127.0.0.1:6006", **settings}, home)
    assert out.reason is None, out.cause
    return out


class Thread:
    """A run folder written record by record, with the envelope the run log's writer adds."""

    def __init__(self, root: Path, workflow: str = "flow", task: str = "t1") -> None:
        self.folder = root / "state" / "runs" / workflow / task
        self.folder.mkdir(parents=True)
        self.id = f"{workflow}/{task}"
        self.seq = 0
        self.segment = 0
        self._lines([{"kind": "schema", "schema": 1}])

    def _lines(self, rows: list[dict[str, Any]], name: str = "run.jsonl") -> None:
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row) + "\n")

    def rec(self, kind: str, at: float, /, **fields: Any) -> None:
        self.seq += 1
        row = {"unit": None, "item": None, "attempt": None, "session_key": None, **fields, "kind": kind,
               "ts": iso(at), "seq": self.seq, "thread_id": self.id, "segment": self.segment}
        key = row["session_key"]
        if key and row["unit"] is None:
            head, _, _ = str(key).rpartition(".")
            unit, _, attempt = head.rpartition(".")
            row["unit"], _, item = unit.partition(".")
            row["item"], row["attempt"] = item or None, int(attempt)
        self._lines([row])

    def started(self, at: float, *, segment: int = 0, **fields: Any) -> None:
        self.segment = segment
        self.rec("run_started", at, **{"origin": "cli", "workflow_version": "1.0.0", **fields})

    def exit(self, at: float, code: int = 0, reason: str | None = "finished") -> None:
        self.rec("run_exit", at, exit_code=code, reason=reason)

    def entered(self, at: float, unit: str, visit: int = 1, source: str = "start", **fields: Any) -> None:
        self.rec("unit_entered", at, unit=unit, visit=visit, entered_from=source, **fields)

    def session(self, key: str, at: float, end: float | None, *, kind: str = "step", executor: str = "claude",
                model: str | None = "claude-sonnet-x", alias: str | None = "sonnet", usage: dict[str, Any] | None = None,
                attempt: dict[str, Any] | None = None, child: str | None = None, **agent: Any) -> None:
        """`attempt_start`, `session_opened` and, unless `end` is None, `agent_run`."""
        extra = {"child": child} if child else {}
        meta = self.folder / "sessions" / key / "meta.json"
        meta.parent.mkdir(parents=True, exist_ok=True)
        meta.write_text(json.dumps({"schema_version": 1, "session_key": key, "kind": kind, "executor": executor,
                                    "alias": alias, "model": model, "started_at": iso(at)}), encoding="utf-8")
        self.rec("attempt_start", at, session_key=key, session_kind=kind, executor=executor, alias=alias,
                 **{"prompt_digest": "0123456789abcdef", **(attempt or {})}, **extra)
        self.rec("session_opened", at, session_key=key, session_kind=kind, executor=executor, alias=alias, model=model,
                 **extra)
        if end is None:
            return
        fields: dict[str, Any] = {"ok": True, "tools": [], "cli_version": "1.2.3", "usage": {
            "input_tokens": 10, "output_tokens": 20, "cache_read_tokens": 3, "cache_write_tokens": 4,
            "estimated_cost_usd": 0.5, "reported_cost_usd": None,
            "by_model": {"claude-sonnet-x-20260101": {"output_tokens": 20}}, **(usage or {})}, **agent}
        self.rec("agent_run", end, session_key=key, session_kind=kind, executor=executor, alias=alias, **fields, **extra)

    def journal(self, key: str, *lines: dict[str, Any]) -> None:
        self._lines([dict(x) for x in lines], f"sessions/{key}/activity.jsonl")

    def check(self, at: float, unit: str, duration: float = 1.0, **fields: Any) -> None:
        self.rec("check", at, unit=unit, **{"result": "PASS", "environmental": False, "failed": [],
                                            "duration_s": duration, **fields})

    def judgement(self, at: float, unit: str, attempt: int = 1, **fields: Any) -> None:
        self.rec("judgement", at, unit=unit, attempt=attempt, **{
            "statuses": [{"n": 1, "id": "c1", "status": "MET"}, {"n": 2, "id": "c2", "status": "UNMET"}],
            "confidence": 0.85, "brief_digest": "bd0000aa", "criteria_digest": "cd0000bb", **fields})

    def gate(self, at: float, unit: str, token: str = "PROCEED", target: str = "end", **fields: Any) -> None:
        self.rec("gate", at, unit=unit, **{"verdict": token, "token": token, "route_target": target, **fields})

    def build(self, home: Path, dropped: dict[int, int] | None = None, **settings: object) -> spans.Trace:
        return spans.build(self.folder, key=KEY, sink=sink(home, **settings), home=home, dropped=dropped)


def named(trace: spans.Trace, name: str) -> list[spans.Span]:
    return [s for s in trace.spans if s.name == name]


def one(trace: spans.Trace, name: str) -> spans.Span:
    found = named(trace, name)
    assert len(found) == 1, (name, [s.name for s in trace.spans])
    return found[0]


def children(trace: spans.Trace, parent: spans.Span) -> list[spans.Span]:
    return sorted((s for s in trace.spans if s.parent_id == parent.span_id), key=lambda s: s.start)


def missing(span: spans.Span) -> list[str]:
    return list(span.attributes.get("tempergraph.missing", []))


def paused_thread(root: Path) -> Thread:
    """Unit `a` passes, unit `b` pauses at its gate, is answered `retry` 600 s later and finishes."""
    t = Thread(root)
    t.started(0)
    t.entered(1, "a")
    t.session("a.1.step", 2, 5)
    t.check(7, "a")
    t.gate(8, "a", "PROCEED", "b.step")
    t.entered(9, "b", source="proceed")
    t.session("b.1.step", 10, 12)
    t.session("b.1.judge", 13, 15, kind="judge")
    t.judgement(16, "b")
    t.gate(17, "b", "ESCALATE", "b.human")
    t.rec("pause", 18, unit="b", pause_kind="approval", decisions=["proceed", "retry"], resume="run " + CANARY)
    t.exit(19, 3, "paused")
    t.started(618, segment=1)
    t.rec("human", 618.5, unit="b", decision="retry", caller={})
    t.session("b.2.retry", 620, 622, kind="retry")
    t.gate(624, "b", "PROCEED", "end")
    t.rec("outcome", 625, verdict="met_with_open", criteria=[{"id": "x", "status": "MET"}, {"id": "y", "status": "n_a"},
                                                             {"id": "z", "status": "UNMET"}])
    t.exit(626)
    return t


# -- one trace, its nesting and ids (TTM-AC2, TEL-AC1, AC 1) ---------------------------------------------------


def test_a_paused_thread_is_one_trace_with_its_parts_in_order(tmp_path: Path) -> None:  # TTM-AC2, TEL-AC1, AC 1
    trace = paused_thread(tmp_path).build(tmp_path / "home")
    root = one(trace, "invoke_workflow flow")
    assert root.parent_id is None and len({s.trace_id for s in trace.spans}) == 1
    first, second = children(trace, root)
    assert (first.name, second.name) == ("segment 0", "segment 1")
    assert first.end <= second.start and second.start == epoch(618)
    assert root.start == first.start and root.end == second.end
    assert [s.name for s in children(trace, first)] == ["unit a", "unit b"]
    a, b = children(trace, first)
    assert a.end <= b.start
    (attempt,) = children(trace, a)
    assert [s.name for s in children(trace, attempt)] == ["invoke_agent step", "check a", "gate a"]
    (judged,) = children(trace, b)
    assert [s.name for s in children(trace, judged)] == ["invoke_agent step", "invoke_agent judge", "gate b"]
    answer, again = children(trace, second)
    assert (answer.name, again.name) == ("answer b", "unit b")
    assert again.attributes["tempergraph.visit"] == 1
    assert [s.attributes["tempergraph.attempt"] for s in children(trace, again)] == [2]
    for s in trace.spans:
        for child in children(trace, s):
            assert s.start <= child.start and child.end <= s.end, (s.name, child.name)
    assert all(s.closed for s in trace.spans)
    assert len({s.span_id for s in trace.spans}) == len(trace.spans)


def test_ids_are_the_same_in_every_process_and_build(tmp_path: Path) -> None:  # TTM-AC2, TEL-AC1, AC 1
    home = tmp_path / "home"
    t = paused_thread(tmp_path)
    here = t.build(home)
    ids = [(s.trace_id, s.span_id) for s in here.spans]
    code = ("import sys, json\nfrom pathlib import Path\nfrom tempergraph.observe.telemetry import config, spans, wire\n"
            "wire.missing_extra = lambda: False\nhome = Path(sys.argv[2])\n"
            "s = config.read({'name': 'obs', 'endpoint': 'http://127.0.0.1:6006'}, home)\n"
            "tr = spans.build(Path(sys.argv[1]), key=bytes(range(32)), sink=s, home=home)\n"
            "print(json.dumps([[x.trace_id, x.span_id] for x in tr.spans]))\n")
    out = subprocess.run([sys.executable, "-c", code, str(t.folder), str(home)], capture_output=True, text=True,
                         check=True)
    assert [tuple(x) for x in json.loads(out.stdout)] == ids
    assert [(s.trace_id, s.span_id) for s in t.build(home).spans] == ids
    assert all(re.fullmatch(r"[0-9a-f]{32}", a) and re.fullmatch(r"[0-9a-f]{16}", b) for a, b in ids)
    hashed = one(here, "invoke_workflow flow").attributes["tempergraph.thread_hash"]
    assert hashed == sinks.digest(KEY, t.id) and hashed != t.id


def test_a_killed_segment_ends_at_its_last_record_and_a_cut_line_is_skipped(tmp_path: Path) -> None:  # TTM-AC2, AC 1
    t = Thread(tmp_path)
    t.started(0)
    t.entered(1, "a")
    t.session("a.1.step", 2, None)
    with open(t.folder / "run.jsonl", "a", encoding="utf-8") as fh:
        fh.write('{"kind": "agent_run", "seq": 99, "ts": "2026-')
    trace = t.build(tmp_path / "home")
    segment = one(trace, "segment 0")
    assert segment.end == epoch(2) and not segment.closed
    assert {"tempergraph.exit_code", "tempergraph.exit_reason"} <= set(missing(segment))
    assert "tempergraph.exit_code" not in segment.attributes
    assert not one(trace, "invoke_agent step").closed


def test_a_child_unit_is_named_under_its_parent_unit(tmp_path: Path) -> None:  # TTM-AC2, AC 1
    t = Thread(tmp_path)
    t.started(0)
    t.entered(1, "a", child="sub")
    t.session("sub/a.1.step", 2, 3, child="sub")
    t.gate(4, "a", child="sub", target="b.step")
    t.exit(5)
    trace = t.build(tmp_path / "home")
    assert one(trace, "unit sub/a").attributes["tempergraph.unit"] == "sub/a"
    gate = one(trace, "gate sub/a")
    assert gate.attributes["tempergraph.route_target"] == "sub/b"
    assert one(trace, "invoke_agent step").attributes["gen_ai.agent.name"] == "flow.sub/a.step"


# -- the resource (TEL-AC1, AC 1) ------------------------------------------------------------------------------


def test_the_resource_names_the_machine_and_hashes_user_and_repository(tmp_path: Path) -> None:  # TEL-AC1, AC 1
    home = tmp_path / "home"
    t = Thread(tmp_path)
    t.started(0)
    t.exit(1)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    for key, value in (("user.name", "Ada Example"), ("user.email", "ada@example.invalid")):
        subprocess.run(["git", "-C", str(tmp_path), "config", key, value], check=True)
    hashed = t.build(home).resource
    assert hashed["service.name"] == "tempergraph" and hashed["service.version"]
    assert hashed["tempergraph.semconv"] == "1.41.0" and hashed["tempergraph.machine_id"]
    assert re.fullmatch(r"[0-9a-f]{32}", hashed["tempergraph.user"])
    assert re.fullmatch(r"[0-9a-f]{32}", hashed["tempergraph.repo_id"])
    by_name = t.build(home, user="name", repo="name").resource
    assert (by_name["tempergraph.user"], by_name["tempergraph.repo_id"]) == ("Ada Example", tmp_path.name)
    assert "tempergraph.user" not in t.build(home, user="none").resource


# -- sessions, requests and tools (TTM-AC3, AC 1) --------------------------------------------------------------


def test_sessions_of_every_kind_carry_their_values(tmp_path: Path) -> None:  # TTM-AC3, AC 1
    t = Thread(tmp_path)
    t.started(0)
    t.entered(1, "a")
    t.session("a.1.step", 2, 4, infra_cause="rate_limited", ok=False, attempt={"ladder": {"effort": "low"}})
    t.session("a.1.step", 5, 7, attempt={"ladder": {"effort": "low"}}, effort="high", applied_options=["effort"],
              usage={"reported_cost_usd": 0.75, "by_model": {"claude-opus-y": {"output_tokens": 999},
                     "claude-sonnet-x-small": {"output_tokens": 1}, "claude-sonnet-x-main": {"output_tokens": 9}}})
    t.session("a.1.judge", 8, 9, kind="judge", executor="antigravity", model="gemini-z", effort="mid",
              applied_options=[], usage={"by_model": {}, "cache_write_tokens": None})
    t.session("a.1.judge_reread", 10, 11, kind="judge_reread", provider="bedrock")
    t.session("a.r1.1.reader", 12, 13, kind="reader", executor="agent-sdk", timed_out=True, ok=False)
    t.gate(14, "a")
    t.exit(15)
    trace = t.build(tmp_path / "home")
    refused, step = named(trace, "invoke_agent step")
    judge = one(trace, "invoke_agent judge")
    reread, reader = one(trace, "invoke_agent judge_reread"), one(trace, "invoke_agent reader")
    (attempt,) = named(trace, "attempt 1")
    assert {s.parent_id for s in (refused, step, judge, reread, reader)} == {attempt.span_id}
    assert refused.attributes["tempergraph.outcome"] == "infra" and reader.attributes["tempergraph.outcome"] \
        == "timed_out"
    a = step.attributes
    assert (a["gen_ai.operation.name"], a["gen_ai.agent.name"], a["gen_ai.provider.name"]) == (
        "invoke_agent", "flow.a.step", "anthropic")
    assert (a["gen_ai.request.model"], a["gen_ai.response.model"]) == ("claude-sonnet-x", "claude-sonnet-x-main")
    assert (a["gen_ai.usage.input_tokens"], a["gen_ai.usage.output_tokens"],
            a["gen_ai.usage.cache_read.input_tokens"], a["gen_ai.usage.cache_creation.input_tokens"]) == (10, 20, 3, 4)
    assert (a["tempergraph.effort.declared"], a["tempergraph.effort.applied"]) == ("high", "high")
    assert (a["tempergraph.cost.estimated_usd"], a["tempergraph.cost.reported_usd"]) == (0.5, 0.75)
    assert (a["tempergraph.alias"], a["tempergraph.executor"], a["tempergraph.cli_version"],
            a["tempergraph.outcome"], a["tempergraph.workflow.version"]) == ("sonnet", "claude", "1.2.3", "ok", "1.0.0")
    assert refused.attributes["tempergraph.effort.declared"] == "low"
    assert "tempergraph.effort.applied" in missing(refused)
    g = judge.attributes
    assert g["gen_ai.provider.name"] == "gcp.gemini" and g["tempergraph.effort.declared"] == "mid"
    assert {"gen_ai.response.model", "tempergraph.effort.applied",
            "gen_ai.usage.cache_creation.input_tokens"} <= set(missing(judge))
    assert "tempergraph.cost.reported_usd" not in missing(judge)
    assert reread.attributes["gen_ai.provider.name"] == "aws.bedrock"
    assert reader.attributes["gen_ai.provider.name"] == "anthropic"
    assert not [s for s in trace.spans if s.kind == "CLIENT"]


def test_each_item_of_a_map_has_an_attempt_of_its_own(tmp_path: Path) -> None:  # TTM-AC3, AC 1
    t = Thread(tmp_path)
    t.started(0)
    t.entered(1, "m")
    t.session("m.x.1.step", 2, 4)
    t.session("m.y.1.step", 3, 5)
    t.gate(6, "m", item="y")
    t.exit(7)
    trace = t.build(tmp_path / "home")
    attempts = named(trace, "attempt 1")
    assert len(attempts) == 2
    assert all(len(children(trace, a)) >= 1 for a in attempts)


def test_requests_come_from_the_record_and_tools_from_the_journal(tmp_path: Path) -> None:  # TTM-AC3, AC 1
    t = Thread(tmp_path)
    t.started(0)
    t.entered(1, "a")
    t.session("a.1.step", 10, 20, executor="messages-api", tools=["Bash"], requests=[
        {"input_tokens": 5, "output_tokens": 6, "finish_reasons": ["tool_use"], "start": iso(11), "end": iso(12)},
        {"input_tokens": 7}])
    t.session("a.1.judge", 30, 40, kind="judge", tools=["Bash", "Read", "Edit"])
    # the judge's first try left a call unfinished; its retry starts the line numbers again
    t.journal("a.1.judge", {"t": 0.1, "n": 1, "ev": "session_started"},
              {"t": 1.0, "n": 2, "ev": "tool_started", "call_id": "1", "name": "Bash", "capability": "shell",
               "input_summary": CANARY},
              {"t": 4.0, "n": 3, "ev": "tool_finished", "call_id": "1", "ok": True},
              {"t": 5.0, "n": 4, "ev": "tool_started", "call_id": "2", "name": "Edit", "capability": "write"},
              {"t": 99.0, "n": 5, "ev": "tool_started", "call_id": "3", "name": "Read", "capability": "read"},
              {"t": 120.0, "n": 6, "ev": "tool_finished", "call_id": "3", "ok": False})
    t.session("a.1.judge", 41, 50, kind="judge")
    t.journal("a.1.judge", {"t": 0.1, "n": 1, "ev": "session_started"},
              {"t": 2.0, "n": 2, "ev": "tool_started", "call_id": "1", "name": "Grep", "capability": "read"},
              {"t": 3.0, "n": 3, "ev": "tool_finished", "call_id": "1", "ok": True})
    t.session("a.1.judge_reread", 51, 52, kind="judge_reread", tools=["Bash"])
    t.gate(55, "a")
    t.exit(56)
    trace = t.build(tmp_path / "home")
    step = one(trace, "invoke_agent step")
    first, second = [s for s in trace.spans if s.name.startswith("chat ")]  # in the order of the record's list
    assert {first.parent_id, second.parent_id} == {step.span_id} and first.kind == "CLIENT"
    assert (first.start, first.end) == (epoch(11), epoch(12))
    assert first.attributes["gen_ai.response.finish_reasons"] == ["tool_use"]
    assert first.attributes["gen_ai.usage.output_tokens"] == 6
    assert {"gen_ai.usage.output_tokens", "gen_ai.response.finish_reasons"} <= set(missing(second))
    bash = one(trace, "execute_tool Bash")
    assert (bash.start, bash.end) == (epoch(31), epoch(34))
    assert (bash.attributes["gen_ai.tool.name"], bash.attributes["tempergraph.tool.capability"],
            bash.attributes["tempergraph.tool.ok"]) == ("Bash", "shell", True)
    judges = named(trace, "invoke_agent judge")
    assert bash.parent_id == judges[0].span_id
    edit = one(trace, "execute_tool Edit")
    assert edit.end == judges[0].end and "tempergraph.tool.ok" in missing(edit)
    read = one(trace, "execute_tool Read")
    assert (read.start, read.end) == (judges[0].end, judges[0].end)
    grep = one(trace, "execute_tool Grep")
    assert grep.parent_id == judges[1].span_id and grep.start == epoch(43)
    reread = one(trace, "invoke_agent judge_reread")
    assert not children(trace, reread) and "gen_ai.tool.name" in missing(reread)


# -- checks, gates, verdicts, pauses, answers, outcome (TTM-AC4, TTM-AC5, AC 1) --------------------------------


def test_check_gate_verdict_and_criteria(tmp_path: Path) -> None:  # TTM-AC4, AC 1
    t = Thread(tmp_path)
    t.started(0)
    t.entered(1, "a")
    t.session("a.1.step", 2, 3)
    t.check(5, "a", 1.5, result="FAIL", environmental=True, failed=["c1", "c2"])
    t.session("a.1.judge", 6, 7, kind="judge")
    t.session("a.1.judge_reread", 8, 9, kind="judge_reread")
    t.judgement(10, "a", statuses=[{"n": 1, "id": "c1", "status": "MET"}, {"n": 2, "id": "c2", "status": "UNMET"},
                                   {"n": 3, "id": "", "status": "N/A"}], reread={"criteria": ["c2", 3], "gap": False},
                evidence=CANARY)
    t.gate(12, "a", "RETRY", "a.step", verdict="RETRY")
    t.exit(13)
    trace = t.build(tmp_path / "home")
    check = one(trace, "check a")
    assert (check.start, check.end) == (epoch(3.5), epoch(5))
    assert (check.attributes["tempergraph.check.result"], check.attributes["tempergraph.check.environmental"],
            check.attributes["tempergraph.check.failed"]) == ("FAIL", True, ["c1", "c2"])
    gate = one(trace, "gate a")
    assert gate.start == epoch(10) and gate.end == epoch(12)
    a = gate.attributes
    assert (a["tempergraph.verdict"], a["tempergraph.route_target"], a["tempergraph.criteria.met"],
            a["tempergraph.criteria.total"]) == ("RETRY", "a", 2, 3)
    (verdict,) = gate.events
    assert verdict.name == "gen_ai.evaluation.result"
    assert verdict.attributes == {"gen_ai.evaluation.score.value": 0.85, "gen_ai.evaluation.score.label": "RETRY"}
    judge = one(trace, "invoke_agent judge")
    assert [(e.attributes["gen_ai.evaluation.name"], e.attributes["gen_ai.evaluation.score.label"])
            for e in judge.events] == [("c1", "MET"), ("c2", "UNMET"), ("3", "N/A")]
    reread = one(trace, "invoke_agent judge_reread")
    assert [e.attributes["gen_ai.evaluation.name"] for e in reread.events] == ["c2", "3"]
    for s in (judge, reread):
        assert (s.attributes["tempergraph.brief_digest"], s.attributes["tempergraph.criteria_digest"]) == ("bd0000aa", "cd0000bb")
    step = one(trace, "invoke_agent step")
    assert not step.events and "tempergraph.brief_digest" not in missing(step)


def test_a_gate_with_no_judge_lists_its_score_as_missing(tmp_path: Path) -> None:  # TTM-AC4, AC 1
    t = Thread(tmp_path)
    t.started(0)
    t.entered(1, "s")
    t.gate(2, "s", "PROCEED")
    t.entered(3, "s", 2, "back:s")
    t.gate(4, "s", "RETRY", verdict=None)
    t.gate(5, "s", "PROCEED")
    t.exit(6)
    trace = t.build(tmp_path / "home")
    first, second, third = named(trace, "gate s")
    assert second.attributes["tempergraph.verdict"] == "RETRY"
    assert "gen_ai.evaluation.score.value" in missing(first) and "tempergraph.criteria.met" in missing(first)
    assert [s.attributes["tempergraph.visit"] for s in named(trace, "unit s")] == [1, 2]
    assert named(trace, "unit s")[1].attributes["tempergraph.entered_from"] == "back:s"
    assert len(named(trace, "attempt 2")) == 1  # a unit with no session counts its gates


def test_pause_answer_and_outcome(tmp_path: Path) -> None:  # TTM-AC5, AC 1
    home = tmp_path / "home"
    trace = paused_thread(tmp_path).build(home)
    first, second = named(trace, "segment 0") + named(trace, "segment 1")
    (pause,) = first.events
    assert pause.name == "tempergraph.pause"
    assert pause.attributes == {"tempergraph.pause.kind": "approval", "tempergraph.decisions": ["proceed", "retry"]}
    assert not second.events
    answer = one(trace, "answer b")
    assert children(trace, second)[0] is answer
    assert (answer.start, answer.end) == (epoch(618), epoch(618.5))
    assert answer.attributes["tempergraph.decision"] == "retry" and answer.attributes["tempergraph.wait_s"] == 600.5
    paused_gate = one(trace, "unit a") and named(trace, "gate b")[0]
    assert [(link.trace_id, link.span_id) for link in answer.links] == [(paused_gate.trace_id, paused_gate.span_id)]
    (outcome,) = one(trace, "invoke_workflow flow").events
    assert outcome.name == "tempergraph.outcome"
    assert outcome.attributes == {"tempergraph.outcome.verdict": "met_with_open", "tempergraph.criteria.met": 2,
                                  "tempergraph.criteria.total": 3}


@pytest.mark.parametrize(("word", "shown"), [("answer:" + CANARY, "answer"), ("rewind:a", "rewind"),
                                             ("back:a", "back")])  # `a` is no unit of this thread
def test_the_decision_word_of_an_answer(tmp_path: Path, word: str, shown: str) -> None:  # TTM-AC5, AC 1
    t = Thread(tmp_path)
    t.started(0)
    t.rec("pause", 1, unit="q", pause_kind="question", decisions=["answer"])
    t.exit(2, 3, "paused")
    t.started(10, segment=1)
    t.rec("human", 11, unit="q", decision=word)
    t.exit(12)
    trace = t.build(tmp_path / "home")
    answer = one(trace, "answer q")
    assert answer.attributes["tempergraph.decision"] == shown and not answer.links
    assert not one(trace, "invoke_workflow flow").events


# -- what a record lacks, and the dropped count (TTM-AC6, AC 1) ------------------------------------------------


def test_a_value_a_record_lacks_is_listed_and_never_invented(tmp_path: Path) -> None:  # TTM-AC6, AC 1
    t = Thread(tmp_path)
    t.started(0)
    t.entered(1, "a")
    full = {"effort": "high", "applied_options": ["effort"]}
    t.session("a.1.step", 2, 3, **full)
    t.session("a.1.retry", 4, 5, kind="retry", attempt={"prompt_digest": None}, **full)
    t.gate(6, "a")
    t.exit(7)
    home = tmp_path / "home"
    trace = t.build(home)
    assert missing(one(trace, "invoke_agent step")) == []
    bare = one(trace, "invoke_agent retry")
    assert missing(bare) == ["tempergraph.prompt_digest"] and "tempergraph.prompt_digest" not in bare.attributes
    segment = one(trace, "segment 0")
    assert missing(segment) == ["tempergraph.spans_dropped"]
    counted = one(t.build(home, dropped={0: 4}), "segment 0")
    assert counted.attributes["tempergraph.spans_dropped"] == 4 and missing(counted) == []


# -- the names are the table's and no other (TTM-AC1, AC 2) ----------------------------------------------------


def table(both: bool) -> tuple[set[str], set[str], set[str]]:
    """The span name templates, event names and attribute names of the table of TTM-B1 at one `conventions` value."""
    templates: set[str] = set()
    events: set[str] = set()
    attributes: set[str] = set()
    name = re.compile(r"(?:gen_ai|tempergraph|openinference|llm|tool|input|output)(?:\.[a-z_]+)+")
    rows = SPEC.read_text(encoding="utf-8").split("### TTM-B1 ")[1].split("\n### ")[0]
    for line in rows.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.startswith("| `") or len(cells) != 6 or cells[4] != "-":
            continue
        _, part, _, listed, _, more = cells
        quoted = re.findall(r"`([^`]+)`", part)
        if part.startswith("event"):
            events.add(quoted[0])
        elif not part.startswith("attribute"):
            templates.add(quoted[0])
        attributes |= {n for n in re.findall(r"`([^`]+)`", listed) if name.fullmatch(n)}
        if both:
            attributes |= {n for n in re.findall(r"`([^`]+)`", more) if name.fullmatch(n)}
    return templates, events, attributes


@pytest.mark.parametrize("conventions", ["genai", "both"])
def test_the_export_and_the_table_hold_the_same_names(tmp_path: Path, conventions: str) -> None:  # TTM-AC1, AC 2
    home = tmp_path / "home"
    full = paused_thread(tmp_path)
    other = Thread(tmp_path, task="t2")
    other.started(0)
    other.entered(1, "a")
    other.session("a.1.step", 2, 8, executor="messages-api", effort="high", applied_options=["effort"],
                  usage={"reported_cost_usd": 1.0}, requests=[{"input_tokens": 1, "output_tokens": 2,
                                                               "finish_reasons": ["stop"]}])
    other.journal("a.1.step", {"t": 1.0, "n": 1, "ev": "tool_started", "call_id": "1", "name": "Bash",
                               "capability": "shell"}, {"t": 2.0, "n": 2, "ev": "tool_finished", "call_id": "1",
                                                        "ok": True})
    other.gate(9, "a")
    other.exit(10)
    traces = [full.build(home, dropped={0: 0, 1: 0}, conventions=conventions),
              other.build(home, conventions=conventions)]
    every = [s for trace in traces for s in trace.spans]
    templates, events, attributes = table(conventions == "both")
    assert templates and events and attributes
    patterns = {t: re.compile(re.sub(r"\\\{[a-z]+\\\}", ".+", re.escape(t))) for t in templates}
    for s in every:
        assert [t for t, p in patterns.items() if p.fullmatch(s.name)], s.name
    assert {t for t, p in patterns.items() if any(p.fullmatch(s.name) for s in every)} == templates
    assert {e.name for s in every for e in s.events} == events
    held = {k for s in every for k in s.attributes} | {k for s in every for e in s.events for k in e.attributes}
    assert held == attributes
    if conventions == "genai":
        assert not [k for k in held if k.startswith(("openinference", "llm"))]


# -- no text, credential values replaced, values bounded (TCL-AC1, TCL-AC3, TEL-AC12, AC 4) --------------------


def everything(trace: spans.Trace) -> str:
    return json.dumps([trace.resource, [
        [s.name, s.attributes, [[e.name, e.attributes] for e in s.events]] for s in trace.spans]])


def test_no_text_field_reaches_a_span(tmp_path: Path) -> None:  # TCL-AC1, AC 4
    t = Thread(tmp_path)
    text = {"evidence": CANARY, "notes": [CANARY], "resume": CANARY, "question": CANARY, "label": CANARY,
            "request": CANARY, "last_text": CANARY, "input_summary": CANARY, "gap_statement": CANARY,
            "remarks": [CANARY]}
    t.started(0, **text)
    t.entered(1, "a", **text)
    t.session("a.1.step", 2, 3, attempt=text, tools=["Bash"], **text)
    t.journal("a.1.step", {"t": 0.1, "n": 1, "ev": "text", "last_line": CANARY, "text": CANARY},
              {"t": 0.2, "n": 2, "ev": "tool_started", "call_id": "1", "name": "Bash", "capability": "shell",
               "input_summary": CANARY, "arguments": CANARY},
              {"t": 0.3, "n": 3, "ev": "tool_finished", "call_id": "1", "ok": True, "result": CANARY})
    t.check(4, "a", **text)
    t.session("a.1.judge", 5, 6, kind="judge", **text)
    t.judgement(7, "a", **text)
    t.gate(8, "a", **text)
    t.rec("pause", 9, unit="a", pause_kind="approval", decisions=["proceed"], **text)
    t.rec("outcome", 10, verdict="met", criteria=[{"id": "c1", "status": "MET", "label": CANARY}], **text)
    t.rec("run_exit", 11, exit_code=0, **{**text, "reason": "finished"})
    assert CANARY not in everything(t.build(tmp_path / "home", conventions="both"))


def test_credentials_are_replaced_and_long_values_cut(tmp_path: Path) -> None:  # TCL-AC3, TEL-AC12, AC 4
    secret = "ghp_" + "a" * 30
    key = "sk-ant-" + "b" * 30
    t = Thread(tmp_path)
    t.started(0)
    t.entered(1, secret)
    t.session(f"{secret}.1.step", 2, 3, alias=key, cli_version="v" * 300)
    t.gate(4, secret)
    t.exit(5)
    trace = t.build(tmp_path / "home")
    sent = everything(trace)
    assert secret not in sent and key not in sent
    assert one(trace, "unit [redacted]").attributes["tempergraph.unit"] == "[redacted]"
    session = one(trace, "invoke_agent step")
    assert session.attributes["tempergraph.alias"] == "[redacted]"
    assert session.attributes["gen_ai.agent.name"] == "flow.[redacted].step"
    assert session.attributes["tempergraph.cli_version"] == "withheld"  # a long free string is no version
    assert re.fullmatch(r"[0-9a-f]{16}", session.span_id) and re.fullmatch(r"[0-9a-f]{32}", session.trace_id)


# -- a killed process and the resume that reruns its session (TTM-B8, TTM-B10) ----------------------------------


def test_a_session_killed_and_rerun_under_one_key_keeps_each_segments_own_figures(tmp_path: Path) -> None:
    t = Thread(tmp_path)
    t.started(0)
    t.entered(1, "a")
    t.session("a.1.step", 2, None)  # the process dies inside the session: no `agent_run`, no `run_exit`
    t.started(100, segment=1)
    t.entered(101, "a")
    t.session("a.1.step", 102, 110, usage={"input_tokens": 77, "output_tokens": 88, "estimated_cost_usd": 1.5})
    t.journal("a.1.step", {"n": 1, "ev": "tool_started", "call_id": "c1", "name": "Read", "t": 1.0},
              {"n": 2, "ev": "tool_finished", "call_id": "c1", "ok": True, "t": 2.0})  # the killed try wrote none
    t.gate(112, "a", "PROCEED", "end")
    t.exit(113)
    trace = t.build(tmp_path / "home")
    killed, rerun = sorted(named(trace, "invoke_agent step"), key=lambda s: s.start)
    assert killed.segment == 0 and rerun.segment == 1
    assert killed.end <= epoch(2) and "tempergraph.usage.input_tokens" not in killed.attributes
    assert {"gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens"} <= set(missing(killed))
    assert rerun.attributes["gen_ai.usage.input_tokens"] == 77 and rerun.end == epoch(110)
    first, second = children(trace, one(trace, "invoke_workflow flow"))
    assert first.end <= second.start  # the killed session does not stretch its segment into the later one
    assert not missing(rerun) or "gen_ai.usage.input_tokens" not in missing(rerun)
    (tool,) = named(trace, "execute_tool Read")
    assert tool.parent_id == rerun.span_id  # the rerun's journal is not given to the killed session


def test_the_resource_names_are_the_ones_the_spec_lists_and_no_other(tmp_path: Path) -> None:  # TEL-AC4, TEL-AC1
    text = (SPEC.parent / "telemetry-export.spec.md").read_text(encoding="utf-8")
    listed: set[str] = set()
    for head in ("### TEL-B32 ", "### TEL-B33 "):
        block = text.split(head, 1)[1].split("\n### ", 1)[0]
        listed |= {m for m in re.findall(r"`([a-z_.]+)`", block.split("\n- GIVEN", 1)[0]) if "." in m}
    assert listed == {"service.name", "service.version", "tempergraph.machine_id", "tempergraph.semconv",
                      "tempergraph.user", "tempergraph.repo_id"}
    trace = paused_thread(tmp_path).build(tmp_path / "home")
    assert set(trace.resource) == listed  # an extra name or a missing one fails here
    none = paused_thread(tmp_path / "other").build(tmp_path / "home", user="none")
    assert set(none.resource) == listed - {"tempergraph.user"}
    assert trace.resource["tempergraph.semconv"] == config.SEMCONV


# -- no free text in any span, whatever field it is in (TCL-B1, TTM-B6) -------------------------------------------


NAMES_KEPT = {"kind", "ts", "seq", "thread_id", "segment", "unit", "item", "attempt", "session_key", "child", "visit",
              "id", "n", "model", "alias", "call_id", "ev", "t", "name", "duration_s", "confidence", "route_target"}  # declared names


def planted(value: Any) -> Any:
    if isinstance(value, str):
        return CANARY
    if isinstance(value, list):
        return [planted(x) for x in value]
    if isinstance(value, dict):
        return {k: (v if k in NAMES_KEPT or k == "by_model" else planted(v)) for k, v in value.items()}
    return value


def rich_thread(root: Path) -> Thread:
    t = Thread(root)
    t.started(0)
    t.entered(1, "a")
    t.session("a.1.step", 2, 5, usage={"by_model": {"claude-sonnet-x-20260101": {"output_tokens": 20}}},
              requests=[{"input_tokens": 1, "output_tokens": 2, "finish_reasons": ["end_turn"],
                         "start": iso(2), "end": iso(3)}], tools=["Read"], effort="high",
              applied_options=["effort"], provider="bedrock")
    t.journal("a.1.step", {"n": 1, "ev": "tool_started", "call_id": "c1", "name": "Read", "t": 1.0,
                           "capability": "read"},
              {"n": 2, "ev": "tool_finished", "call_id": "c1", "ok": True, "t": 2.0})
    t.check(7, "a", failed=["c1", "free text of a check"])
    t.session("a.1.judge", 8, 9, kind="judge")
    t.judgement(10, "a")
    t.gate(11, "a", "BACK", "b.step")
    t.entered(12, "b", source="back:a")
    t.gate(13, "b", "ESCALATE", "b.human")
    t.rec("pause", 14, unit="b", pause_kind="input", decisions=["answer:<name>=<value>", "proceed", "back:<unit>"],
          resume="run " + CANARY)
    t.exit(15, 3, "escalation")
    t.started(100, segment=1)
    t.rec("human", 101, unit="b", decision=f"event:approved={CANARY}", caller={"kind": "agent"})
    t.gate(103, "b", "PROCEED", "end")
    t.rec("outcome", 104, verdict="met", criteria=[{"id": "c1", "status": "MET"}])
    t.exit(105)
    return t


def test_a_canary_in_every_field_of_every_record_leaves_in_no_span(tmp_path: Path) -> None:  # TCL-B1, TTM-B6
    t = rich_thread(tmp_path)
    clean = json.dumps([wire.span_json(s) for s in t.build(tmp_path / "home").spans])
    assert "event:approved" not in clean and CANARY not in clean
    assert "approved" not in clean and '"event"' in clean  # the keyword is sent, the name and value are not
    path = t.folder / "run.jsonl"
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    path.write_text("".join(json.dumps(r if r.get("kind") in ("schema",) else planted(r)) + "\n" for r in rows),
                    encoding="utf-8")
    spans_out = t.build(tmp_path / "home").spans
    assert len(spans_out) > 10
    sent = json.dumps([wire.span_json(s) for s in spans_out])
    assert CANARY not in sent and "free text" not in sent
    assert "withheld" in sent  # what is no declared name and no closed word is the fixed word


def test_a_decision_leaves_as_a_closed_word_and_back_keeps_a_unit_of_the_thread(tmp_path: Path) -> None:  # TTM-B6
    trace = rich_thread(tmp_path).build(tmp_path / "home")
    answer = one(trace, "answer b")
    assert answer.attributes["tempergraph.decision"] == "event"
    pause = [e for s in trace.spans for e in s.events if e.name == "tempergraph.pause"][0]
    assert pause.attributes["tempergraph.decisions"] == ["answer", "proceed", "back"]  # `<unit>` is no unit of it
    check = one(trace, "check a")
    assert check.attributes["tempergraph.check.failed"] == ["c1", "withheld"]
    assert named(trace, "unit b")[0].attributes["tempergraph.entered_from"] == "back:a"
