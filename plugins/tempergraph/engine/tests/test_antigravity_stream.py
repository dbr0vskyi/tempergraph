"""The `agy` stream parser reads every fixture line into SSN-B7 events, unknown-line records and counts (EAG-B13 to EAG-B31)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.contracts import Event
from tempergraph.executors import antigravity as agy
from tempergraph.executors.session import summarize

FIXTURES = Path(__file__).parent / "fixtures" / "agy"
SECRET_KEY = "sk-" + "a1B2c3D4e5F6g7H8i9J0k1L2"
BEARER = "Bearer " + "abcdefghijklmnop1234567890"


def stream_lines(name: str) -> list[bytes]:
    """The stream lines of a fixture file: its `EXIT=`, `STDERR first line:`, `STDERR structured line:` and `NOTE:` lines are not stream lines."""
    path = FIXTURES / name
    out = []
    for raw in path.read_bytes().split(b"\n"):
        if raw.startswith((b"EXIT=", b"STDERR first line:", b"STDERR structured line:", b"NOTE:")):
            continue
        out.append(raw)
    while out and out[-1] == b"":
        out.pop()
    return out


def read(name: str) -> agy.Reading:
    return agy.read_stream(stream_lines(name))


def kinds(events: list[Event]) -> list[str]:
    return [e.kind for e in events]


def line(obj: Any) -> bytes:
    return json.dumps(obj).encode()


def step(index: int, state: str, step_type: str = "tool", **more: Any) -> bytes:
    body = {"conversation_id": "c", "step_index": index, "state": state, "step_type": step_type, **more}
    return line({"event": "step_update", "step_update": body})


def tool(index: int, state: str, name: str = "read_file", **more: Any) -> bytes:
    return step(index, state, "tool", tool_name=name, tool_info={"name": name, **more.pop("info", {})}, **more)


def result(**more: Any) -> bytes:
    body = {"conversation_id": "c", "status": "SUCCESS", "response": "ok", "num_turns": 1, **more}
    return line({"event": "result", "result": body})


# -- EAG-AC12: session start, text, tools --------------------------------------------------------


def test_eag_ac12_observed_read_stream_gives_the_events_of_ssn_b7() -> None:
    r = read("observed/s02-read-file.jsonl")
    assert r.unknown == [] and all(n == 0 for n in r.counts.values())
    evs = r.events
    assert kinds(evs) == ["session_started", "model_delta", "text", "model_delta", "text", "tool_started",
                          "tool_finished", "model_delta", "text", "model_delta", "text", "model_delta", "text",
                          "result"]
    start = evs[0].data
    assert start["session_id"] == "<conversation-id>"
    assert start["model"] == "gemini-4-hydrogen-low"
    assert start["tools"][:2] == ["view_file", "write_to_file"]
    assert start["cwd"] == "/work/toy" and start["permission_mode"] == "request-review"
    deltas = [e for e in evs if e.kind == "model_delta"]
    assert deltas[0].data == {"chars": len("<text>")}
    assert [e for e in evs if e.kind == "text"][0].data == {"last_line": "<text>"}
    begun, ended = (e.data for e in evs if e.kind in ("tool_started", "tool_finished"))
    assert begun["name"] == "view_file" and begun["capability"] == "read" and begun["subagent"] is False
    assert ended["ok"] is True and begun["call_id"] == ended["call_id"] != ""
    res = evs[-1].data
    assert res["ok"] is True and res["text"] == "<text>" and res["usage"].reported_cost_usd is None


def test_eag_ac12_init_with_no_model_gives_a_null_model_and_no_result() -> None:
    r = read("observed/s11-no-result.jsonl")
    assert kinds(r.events) == ["session_started"]
    assert r.events[0].data["model"] is None  # AC 4: a stream with no result line gives no result event


def test_eag_ac12_scenario_2_through_summarize_gives_call_tools_session_and_tokens() -> None:
    # AC 1: the observed read stream, through the parser and `summarize`
    s =summarize(read("observed/s02-read-file.jsonl").events, 4.0)
    assert [(c.name, c.ok) for c in s.tool_calls] == [("view_file", True)]
    assert s.tools_at_start[:2] == ("view_file", "write_to_file")
    assert s.session_id == "<conversation-id>"
    assert s.result is not None
    usage = s.result["usage"]
    assert (usage.input_tokens, usage.output_tokens, usage.thinking_tokens, usage.cache_read_tokens) == (
        13030, 170, 90, 8470)
    assert s.result["total_tokens"] == 13190 and usage.turns == 1


def test_eag_ac12_both_tool_name_spellings_give_one_name_and_an_unlisted_name_is_unchanged() -> None:
    lines = [tool(1, "ACTIVE", "read_file"), tool(2, "ACTIVE", "view_file"), tool(3, "ACTIVE", "write_file"),
             tool(4, "ACTIVE", "write_to_file"), tool(5, "ACTIVE", "run_command"), tool(6, "ACTIVE", "teleport_file")]
    names = [e.data["name"] for e in agy.read_stream(lines).events]
    assert names == ["view_file", "view_file", "write_to_file", "write_to_file", "run_command", "teleport_file"]
    caps = [e.data["capability"] for e in agy.read_stream(lines).events]
    assert caps == ["read", "read", "write", "write", "shell", None]
    unmapped = agy.read_stream(stream_lines("assumed/events-and-steps.jsonl")[6:7])
    assert unmapped.events[0].data["name"] == "teleport_file" and unmapped.unknown == []


# -- EAG-AC13 (EAG-B20, EAG-B21): tool start and end


def test_eag_ac13_tools_pair_by_call_id_made_from_the_step_index() -> None:
    # EAG-AC13: observed read, write and shell scenarios each give one start and one ok end with one call_id
    evs = agy.read_stream([tool(2, "ACTIVE"), tool(2, "DONE"), tool(4, "ACTIVE"), tool(4, "DONE")]).events
    ids = [e.data["call_id"] for e in evs]
    assert ids[0] == ids[1] and ids[2] == ids[3] and ids[0] != ids[2]
    assert kinds(evs) == ["tool_started", "tool_finished", "tool_started", "tool_finished"]
    for name in ("s02-read-file", "s03-write-file", "s04-run-command"):
        got = read(f"observed/{name}.jsonl").events
        assert kinds(got).count("tool_started") == 1 and kinds(got).count("tool_finished") == 1
        started = next(e for e in got if e.kind == "tool_started").data
        finished = next(e for e in got if e.kind == "tool_finished").data
        assert finished["ok"] is True and finished["call_id"] == started["call_id"] != ""


def test_eag_ac13_error_step_gives_a_not_ok_end_with_the_typed_error_and_no_denied_event() -> None:
    # EAG-AC13: the observed ERROR step gives ok false, error_kind TOOL_ERROR and no denied event
    r = read("observed/s06-deny-rule.jsonl")
    ended =next(e for e in r.events if e.kind == "tool_finished").data
    started = next(e for e in r.events if e.kind == "tool_started").data
    assert ended["ok"] is False and ended["error_kind"] == "TOOL_ERROR" and ended["call_id"] == started["call_id"]
    assert "denied" not in kinds(r.events)
    assert r.events[-1].data["ok"] is True  # the result is ok by its status
    # an ERROR step with no error type gives a null kind; a DONE step with an error key is read by its state
    odd = agy.read_stream([tool(1, "ERROR"), tool(2, "DONE", info={"error": {"type": "X"}})]).events
    assert odd[0].data["error_kind"] is None and odd[1].data["ok"] is True
    sub = agy.read_stream([tool(3, "ACTIVE", subagent_info={"x": 1})]).events
    assert sub[0].data["subagent"] is True


def test_eag_ac12_steps_with_no_event_of_their_own_are_read_silently() -> None:
    r = agy.read_stream([step(0, "DONE", "user_input"), step(2, "DONE", "finish")])
    assert r.events == [] and r.unknown == []


# -- EAG-AC11: lines that cannot be read ---------------------------------------------------------


def test_eag_ac11_every_bad_line_gives_a_record_of_reason_and_length_and_no_text() -> None:
    # AC 3: a line that cannot be read leaves a reason and a length, never text or a guessed event
    raw =stream_lines("assumed/bad-lines.jsonl")
    assert len(raw) == 5
    r = agy.read_stream(raw)
    assert r.events == []
    assert [(u.reason, u.length) for u in r.unknown] == [
        ("not_json", 0), ("not_json", len(raw[1])), ("not_an_object", len(raw[2])), ("no_type", len(raw[3])),
        ("no_type", len(raw[4]))]
    assert set(r.counts) == set(agy.UNKNOWN_REASONS) and len(agy.UNKNOWN_REASONS) == 8
    assert r.counts["not_json"] == 2 and r.counts["not_an_object"] == 1 and r.counts["no_type"] == 2
    assert sum(r.counts.values()) == 5
    assert "CANARY" not in repr(r)


def test_eag_ac11_unknown_events_steps_states_and_wrong_types_leave_a_reason_and_no_guessed_event() -> None:
    raw = stream_lines("assumed/events-and-steps.jsonl")
    reasons = []
    for one in raw:
        got = agy.read_stream([one])
        reasons.append((got.events, [u.reason for u in got.unknown]))
    assert reasons[0] == ([], ["unknown_type"])  # hook
    assert reasons[1] == ([], ["unknown_type"])  # retry
    assert reasons[2] == ([], ["unknown_step"])  # subagent step type
    assert reasons[3] == ([], ["unknown_step"])  # system_message
    assert reasons[4] == ([], ["unknown_state"])  # a tool state never seen: no start, no end
    assert reasons[5] == ([], ["unknown_type"])
    assert reasons[7] == ([], ["field_wrong_type"])  # text_delta that is not a string: no text events
    total = agy.read_stream(raw)
    assert total.counts["unknown_type"] == 3 and total.counts["unknown_step"] == 2
    assert total.counts["unknown_state"] == 1 and total.counts["field_wrong_type"] == 1
    assert [e.kind for e in total.events] == ["tool_started"]  # the unmapped tool only


def test_eag_ac11_a_known_stream_counts_zero_for_every_reason() -> None:
    r = read("observed/s05-soft-denial.jsonl")
    assert r.counts == {reason: 0 for reason in agy.UNKNOWN_REASONS}


def test_eag_ac11_parts_missing_or_of_the_wrong_type_give_no_event() -> None:
    bad = [line({"event": "step_update", "step_update": "x"}), line({"event": "result", "result": [1]}),
           line({"event": "init", "init": 3}), step(1, "ACTIVE", "tool"),  # no tool name
           line({"event": "step_update", "step_update": {"step_index": "1", "state": "ACTIVE", "step_type": "tool",
                                                         "tool_name": "x"}}),
           line({"status": 7})]
    r = agy.read_stream(bad)
    assert r.events == [] and [u.reason for u in r.unknown] == ["field_wrong_type"] * 6


def test_eag_ac11_input_that_is_huge_invalid_or_deeply_nested_never_raises() -> None:
    inputs = [b"x" * 2_000_000, b'{"event":"init","a":"' + b"y" * 1_500_000 + b'"}', b"\xff\xfe\x00{", b"\xc3\x28",
              b"[" * 100_000, b'{"a":' * 50_000, b"\x00" * 10, b"1" * 10_000, b'{"status":"SUCCESS","result":' + b"[" * 9999]
    for one in inputs:
        r = agy.read_line(one)
        assert isinstance(agy.parse_line(one), list)
        assert all(u.length == len(one) for u in r.unknown)
    assert agy.read_line(b"\xff\xfe\x00{").unknown[0].reason == "not_json"
    assert agy.read_line(b"\xff\xfe\x00{").events == []
    assert agy.read_line(b"[" * 100_000).unknown[0].reason == "not_json"


def test_ssn_ac9_unreadable_and_unmapped_lines_push_no_event_and_the_result_still_comes() -> None:
    # SSN-AC9 (SSN-B12)
    s02 = stream_lines("observed/s02-read-file.jsonl")
    init, final = s02[0], s02[-1]
    hook = stream_lines("assumed/events-and-steps.jsonl")[0]
    stream = [init, b"this is not json", hook, final]
    whole = agy.read_stream(stream).events
    assert whole[-1].kind == "result" and whole[0].kind == "session_started"
    assert agy.parse_line(stream[1]) == [] and agy.parse_line(stream[2]) == []
    by_line = [e for one in stream for e in agy.parse_line(one)]
    assert by_line[-1].kind == "result" and kinds(by_line) == kinds(whole)
    assert kinds(agy.read_stream([init, final]).events) == kinds(whole)


def test_agu_ac1_the_recorded_quota_session_reads_as_an_error_result_and_one_unknown_step() -> None:
    # AGU-AC1, AC 1, AC 6: the at-once quota end of 1.6.7 gives one failed result; the `error_message` step is unknown
    # and changes no mark (EAG-B28)
    r = read("observed/s15-quota-at-once.jsonl")
    assert kinds(r.events) == ["result"]
    d = r.events[0].data
    assert d["ok"] is False and d["status"] == "ERROR" and d["finished_reason"] == "error"
    assert isinstance(d["error"], str) and d["error"].startswith("Individual quota reached.")
    assert [u.reason for u in r.unknown] == ["unknown_step"]
    assert r.counts["unknown_step"] == 1 and sum(r.counts.values()) == 1
    # the same recorded session, given its structured error line (the fixture records no exit code, so the test gives 3),
    # is a spent usage allowance
    structured = next(raw[len(b"STDERR structured line:"):].decode("utf-8").strip()
                      for raw in (FIXTURES / "observed/s15-quota-at-once.jsonl").read_bytes().split(b"\n")
                      if raw.startswith(b"STDERR structured line:"))
    o = agy.classify_outcome(r, 3, None, structured_error_line=structured)
    assert (o.ok, o.usage_limit, o.error_kind, o.infra_cause, o.class_word) == (
        False, True, "model", None, "allowance_spent")


def test_eag_ac11_parse_line_has_the_launchers_form_and_drops_the_records() -> None:
    got = agy.parse_line(stream_lines("observed/s07-error-no-init.jsonl")[0], None)
    assert kinds(got) == ["result"]
    assert agy.parse_line(b"not json") == []


# -- EAG-AC16: results, denials ------------------------------------------------------------------


def test_eag_ac16_success_error_unknown_status_and_the_plain_form_give_a_result() -> None:
    # AC 4: the result of a stream, by its status
    ok =agy.read_stream([result()]).events[0].data
    assert ok["ok"] is True and ok["status"] == "SUCCESS" and ok["text"] == "ok" and ok["session_id"] == "c"
    for name, sid in (("s07-error-no-init", "<conversation-id>"), ("s08-error-empty-conversation", None)):
        r = read(f"observed/{name}.jsonl")
        assert kinds(r.events) == ["result"] and r.unknown == []
        d = r.events[0].data
        assert d["ok"] is False and d["status"] == "ERROR" and d["finished_reason"] == "error"
        assert isinstance(d["error"], str) and d["error"] and d["session_id"] == sid
    plain = read("observed/s09-resume-pair.jsonl")
    assert kinds(plain.events) == ["result", "result"] and plain.unknown == []
    assert all(e.data["ok"] for e in plain.events)
    # statuses never seen: not ok with the word, and a record for the status
    for i, word in ((0, "TIMEOUT"), (1, "CANCELLED"), (2, "INTERRUPTED")):
        got = agy.read_stream([stream_lines("assumed/results.jsonl")[i]])
        assert got.events[0].data["ok"] is False and got.events[0].data["status"] == word
        assert [u.reason for u in got.unknown] == ["unknown_status"]
    assert agy.read_stream([result(status="CANCELED")]).counts["unknown_status"] == 1
    # an error that is an object is read; auth and quota errors are plain errors
    obj = agy.read_stream([stream_lines("assumed/results.jsonl")[3]])
    assert obj.events[0].data["ok"] is False and obj.unknown == []
    assert agy.read_stream(stream_lines("assumed/results.jsonl")[5:7]).unknown == []


def test_eag_ac16_a_result_with_usage_that_is_not_an_object_gives_null_figures_and_a_record() -> None:
    got = agy.read_stream([stream_lines("assumed/results.jsonl")[4]])
    d = got.events[0].data
    assert d["ok"] is True and d["total_tokens"] is None
    u = d["usage"]
    assert (u.input_tokens, u.output_tokens, u.thinking_tokens, u.cache_read_tokens) == (None,) * 4
    assert [x.reason for x in got.unknown] == ["field_wrong_type"] and got.counts["field_wrong_type"] == 1
    none = agy.read_stream([line({"event": "result", "result": {"status": "SUCCESS", "conversation_id": "c"}})])
    assert none.events[0].data["usage"].input_tokens is None and none.unknown == []


def test_eag_ac16_denied_actions_give_one_denied_event_each_and_the_result_stays_ok() -> None:
    r = read("observed/s05-soft-denial.jsonl")
    den = [e.data for e in r.events if e.kind == "denied"]
    # EAG-AC18: the mapped pair names the engine's tool, the display name stays in its own field
    assert den == [{"action": "command", "display_name": "Bash", "name": "run_command"}]
    assert kinds(r.events)[-2:] == ["denied", "result"] and r.events[-1].data["ok"] is True
    assert "denied" not in kinds(read("observed/s02-read-file.jsonl").events)
    two = result(denied_actions=[{"action": "a", "display_name": "A"}, {"action": "b", "display_name": "B"}])
    two_read = agy.read_stream([two])
    assert kinds(two_read.events) == ["denied", "denied", "result"]
    assert [e.data["name"] for e in two_read.events if e.kind == "denied"] == ["A", "B"]  # unmapped: unchanged
    other = agy.read_stream([result(denied_actions=[{"action": "edit", "display_name": "Bash"}])])
    assert [e.data["name"] for e in other.events if e.kind == "denied"] == ["Bash"]  # same name, another action
    assert summarize(r.events, 1.0).denied == ("run_command",)


# -- EAG-AC15: usage is the CLI's own and cumulative ---------------------------------------------


def test_eag_ac15_resume_results_carry_the_cli_figures_unchanged_and_cumulative() -> None:
    first, second = (e.data for e in read("observed/s09-resume-pair.jsonl").events)
    assert first["usage_cumulative"] is True and second["usage_cumulative"] is True
    assert (first["usage"].input_tokens, first["total_tokens"], first["usage"].turns) == (10670, 10700, 1)
    assert (second["usage"].input_tokens, second["usage"].output_tokens, second["usage"].thinking_tokens) == (
        13110, 40, 30)
    assert (second["usage"].cache_read_tokens, second["total_tokens"], second["usage"].turns) == (8470, 13150, 2)
    assert second["usage"].input_tokens != first["usage"].input_tokens + second["usage"].input_tokens
    assert second["usage"].reported_cost_usd is None and second["usage"].cache_write_tokens is None
    # a result with no usage carries nulls, never 0
    assert agy.read_stream([result()]).events[0].data["usage"].output_tokens is None


def test_ssn_ac10_a_resumed_result_is_cumulative_and_a_one_call_result_is_not() -> None:
    # SSN-AC10 (SSN-B13)
    from tempergraph.executors import claude

    second = read("observed/s09-resume-pair.jsonl").events[1].data
    u = second["usage"]
    assert second["usage_cumulative"] is True
    assert (u.input_tokens, u.output_tokens, u.thinking_tokens, u.cache_read_tokens, second["total_tokens"],
            u.turns) == (13110, 40, 30, 8470, 13150, 2)
    one = line({"type": "result", "subtype": "success", "is_error": False, "result": "ok", "session_id": "s",
                "num_turns": 1, "usage": {"input_tokens": 5, "output_tokens": 2}})
    got = [e for e in claude.parse_line(one) if e.kind == "result"]
    assert got and got[0].data.get("usage_cumulative") is not True


# -- EAG-AC14: scrubbing -------------------------------------------------------------------------


def test_eag_ac14_secret_like_strings_are_scrubbed_in_every_text_an_event_carries() -> None:
    # AC 6: no secret-like string survives in any text a parsed event carries
    lines =[tool(1, "ACTIVE"),
             step(2, "ACTIVE", "agent_response", text_delta=f"first\nkey is {SECRET_KEY}"),
             result(response=f"done {SECRET_KEY}", denied_actions=[{"action": f"run {SECRET_KEY}",
                                                                    "display_name": f"{BEARER}"}]),
             line({"event": "result", "result": {"status": "ERROR", "error": f"failed {BEARER}",
                                                 "finished_reason": "error", "conversation_id": ""}})]
    evs = agy.read_stream(lines).events
    blob = json.dumps([e.data for e in evs], default=str)
    assert SECRET_KEY not in blob and "abcdefghijklmnop1234567890" not in blob
    text = next(e for e in evs if e.kind == "text").data["last_line"]
    assert "[redacted]" in text
    assert [e.data["text"] for e in evs if e.kind == "result"][0].startswith("done [redacted]")
    assert "[redacted]" in [e.data["error"] for e in evs if e.kind == "result"][1]
    long = agy.read_stream([step(1, "DONE", "agent_response", text_delta="x" * 5000)]).events
    assert long[0].data == {"chars": 5000} and len(long[1].data["last_line"]) <= 200
