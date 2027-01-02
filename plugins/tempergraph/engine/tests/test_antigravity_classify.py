"""The outcome of one `agy` session, named from its events, exit code, first error line and stop reason
(AGO-B1 to AGO-B19, EAG-B6, EAG-B14; AGO-AC1 to AGO-AC16).

Each test names the criteria it proves in its first comment: the spec's id and `AC <n>` of the task. Every fixture is
read with the reader below (the `EXIT=` and `STDERR first line:` lines of a file are its exit code and error line), parsed
with `read_stream` and given to `classify_outcome`; nothing here starts a process.
"""

from __future__ import annotations

import ast
import dataclasses
import json
import re
import subprocess
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.contracts import InfraCause
from tempergraph.executors import antigravity as agy

TESTS = Path(__file__).parent
FIXTURES = TESTS / "fixtures" / "agy"
ENGINE = TESTS.parent
SPECS = ENGINE.parent / "docs" / "specs"
SECRET = "sk-" + "a1B2c3D4e5F6g7H8i9J0k1L2"
KEEP: Any = object()

CLASS_WORDS = {"success", "tool_failed", "rule_denied", "soft_denial","unknown_conversation", "unknown_model", "unlisted_error",
               "sign_in_expired", "allowance_spent", "invalid_invocation", "not_stream_output", "no_result", "no_output",
               "engine_stop", "tool_stop", "tool_timeout", "unrecognised", "workspace_changed"}
OUTCOME_FIELDS = {"ok", "infra_cause", "error_kind", "partial", "timed_out", "usage_limit", "usage_limit_resets_at",
                  "denied", "exit_code", "status", "error_line", "class_word"}
USAGE = "flags provided but not defined: -x"


def load_fixture(rel: str) -> tuple[list[bytes], int | None, str | None]:
    """The stream lines, the exit code and the first error line of a fixture file."""
    stream: list[bytes] = []
    code: int | None = None
    err: str | None = None
    for raw in (FIXTURES / rel).read_bytes().split(b"\n"):
        if raw.startswith(b"EXIT="):
            code = int(raw[5:])
        elif raw.startswith(b"STDERR first line:"):
            err = raw[len(b"STDERR first line:"):].decode("utf-8").strip()
        elif raw.startswith(b"STDERR structured line:"):
            continue  # a meta line, read by `load_structured`
        else:
            stream.append(raw)
    while stream and stream[-1] == b"":
        stream.pop()
    return stream, code, err


def load_structured(rel: str) -> str | None:
    """The text after `STDERR structured line:` of a fixture file, or none."""
    for raw in (FIXTURES / rel).read_bytes().split(b"\n"):
        if raw.startswith(b"STDERR structured line:"):
            return raw[len(b"STDERR structured line:"):].decode("utf-8").strip()
    return None


def outcome_of_lines(lines: list[bytes], exit_code: Any, error_line: Any = None, stop: Any = None,
                     capabilities: Any = None, structured: Any = None, ended_at: Any = None) -> agy.Outcome:
    reading = agy.read_stream(lines)
    extra: dict[str, Any] = {}
    if structured is not None:
        extra["structured_error_line"] = structured
    if ended_at is not None:
        extra["ended_at"] = ended_at
    if capabilities is None:  # not given: the four-argument call
        return agy.classify_outcome(reading, exit_code, error_line, stop, **extra)
    return agy.classify_outcome(reading, exit_code, error_line, stop, capabilities, **extra)


def outcome_of(rel: str, exit_code: Any = KEEP, error_line: Any = KEEP, stop: Any = None,
               capabilities: Any = None, structured: Any = KEEP, ended_at: Any = None) -> agy.Outcome:
    lines, code, err = load_fixture(rel)
    return outcome_of_lines(lines, code if exit_code is KEEP else exit_code, err if error_line is KEEP else error_line,
                            stop, capabilities, load_structured(rel) if structured is KEEP else structured, ended_at)


QUOTA = "observed/s15-quota-at-once.jsonl"
QUOTA_TEXT = "Individual quota reached. Please upgrade your subscription to increase your limits."
STRUCTURED_QUOTA = ('AGY_ERROR: {"short_error":"RESOURCE_EXHAUSTED (code 429): x","status":"RESOURCE_EXHAUSTED",'
                    '"error_code":429,"code_kind":"http","retryable":true,"error_id":"<id>"}')


def structured_of(status: Any, code: Any) -> str:
    return "AGY_ERROR: " + json.dumps({"status": status, "error_code": code})


def observed() -> list[str]:
    return sorted(f"observed/{p.name}" for p in (FIXTURES / "observed").iterdir() if p.is_file())


def marks(o: agy.Outcome) -> tuple[Any, ...]:
    return o.ok, o.infra_cause, o.error_kind, o.partial, o.timed_out, o.usage_limit


def jl(obj: Any) -> bytes:
    return json.dumps(obj).encode()


def result_line(status: str = "SUCCESS", **more: Any) -> bytes:
    body = {"conversation_id": "c", "status": status, "response": "", "num_turns": 1, **more}
    return jl({"event": "result", "result": body})


def error_result(text: Any, **more: Any) -> bytes:
    return result_line("ERROR", error=text, finished_reason="error", **more)


INIT = jl({"event": "init", "conversation_id": "c", "init": {"cwd": "/work", "tools": [], "permission_mode": "strict"}})


def tool_step(index: int, state: str, name: str = "write_file", **info: Any) -> bytes:
    body = {"conversation_id": "c", "step_index": index, "state": state, "step_type": "tool", "tool_name": name,
            "tool_info": {"name": name, **info}}
    return jl({"event": "step_update", "step_update": body})


def results_line(n: int) -> bytes:
    return load_fixture("assumed/results.jsonl")[0][n - 1]


# -- AGO-AC1, AGO-AC3: every observed fixture --------------------------------------------------------------


def test_every_observed_fixture_gets_one_outcome_with_a_class_word_AGO_AC1_AC1():
    # AGO-AC1, AGO-B1, AGO-B2, AGO-B3; AC 1
    assert set(agy.CLASSES) == CLASS_WORDS
    assert all(isinstance(why, str) and why for why in agy.CLASSES.values())
    assert {f.name for f in dataclasses.fields(agy.Outcome)} >= OUTCOME_FIELDS
    names = observed()
    assert len(names) == 15
    for rel in names:
        for line in (KEEP, None):
            o = outcome_of(rel, error_line=line)
            assert isinstance(o, agy.Outcome) and o.class_word in agy.CLASSES, rel
            assert o.error_line is None or len(o.error_line) <= agy.CLIP, rel
            assert o.usage_limit is (rel == QUOTA) and not o.assumed, rel


def test_each_observed_fixture_has_the_class_word_of_its_table_row_AGO_AC1_AC1():
    # AGO-AC1, AGO-B3; AC 1, AC 2, AC 4, AC 5, AC 6, AC 7, AC 8
    from .test_antigravity_shapes import exit_table

    checked = 0
    for row in exit_table():
        if not row["status"].startswith("observed"):
            continue
        for rel in row["fixtures"]:
            # a `rule_denied` row is given only when the declared capabilities are known (AGO-B20)
            o = outcome_of(rel, capabilities=frozenset() if row["class"] == "rule_denied" else None)
            assert o.class_word == row["class"], (rel, o.class_word)
            assert o.ok is (row["class"] in ("success", "tool_failed", "rule_denied")), rel
            if row["class"] in ("invalid_invocation", "not_stream_output") or o.error_kind is not None:
                assert o.infra_cause is None, rel
            checked += 1
    assert checked >= 9


def test_the_error_line_alone_changes_no_mark_AGO_AC3_AC1():
    # AGO-AC3, AGO-B5; AC 1
    for rel in observed():
        assert marks(outcome_of(rel)) == marks(outcome_of(rel, error_line=None)), rel
    clean_with_notice = outcome_of("observed/s01-init-text.jsonl", error_line="permission refused: command")
    assert clean_with_notice.ok is True and clean_with_notice.class_word == "success"


# -- AGO-AC4, AGO-AC16, AGO-AC6: a session that ended SUCCESS ----------------------------------------------------


@pytest.mark.parametrize("rel", ["observed/s01-init-text.jsonl", "observed/s02-read-file.jsonl",
                                 "observed/s03-write-file.jsonl", "observed/s04-run-command.jsonl",
                                 "observed/s10-plain-json.json"])
def test_a_clean_success_is_ok_and_marks_nothing_AGO_AC4_AC2(rel: str):
    # AGO-AC4, AGO-B6; AC 2
    o = outcome_of(rel)
    assert (o.ok, o.class_word) == (True, "success")
    assert (o.infra_cause, o.error_kind, o.usage_limit, o.partial, o.timed_out) == (None, None, False, False, False)
    assert o.exit_code == 0 and o.status == "SUCCESS" and o.denied == ()


def test_a_success_with_a_step_of_an_unknown_type_is_still_a_success_AGO_AC4_AC2():
    # AGO-B6 second scenario; AC 2
    unknown_step = jl({"event": "step_update", "step_update": {"conversation_id": "c", "step_index": 1, "state": "DONE",
                                                               "step_type": "subagent"}})
    o = outcome_of_lines([INIT, unknown_step, result_line()], 0)
    assert (o.ok, o.class_word) == (True, "success")


def soft_denial_variants() -> dict[str, tuple[list[bytes], int | None, str | None]]:
    lines, code, notice = load_fixture("observed/s05-soft-denial.jsonl")
    done = list(lines)
    done[3] = done[3].replace(b'"state":"ERROR"', b'"state":"DONE"')
    assert done[3] != lines[3]
    return {"observed": (lines, code, notice), "tool step ended DONE": (done, code, notice)}


@pytest.mark.parametrize("variant", ["observed", "tool step ended DONE"])
def test_a_soft_denial_is_not_a_success_AGO_AC16_AC3(variant: str):
    # AGO-AC16, EAG-B6, AGO-B5; AC 3
    lines, code, notice = soft_denial_variants()[variant]
    o = outcome_of_lines(lines, code, notice)
    assert (o.ok, o.error_kind, o.class_word, o.infra_cause) == (False, "denied", "soft_denial", None)
    assert o.denied == ("run_command",)  # EAG-AC18: the engine's tool name
    assert notice and o.error_line is not None and o.error_line.startswith(notice[:40]) and len(o.error_line) <= 200
    without = outcome_of_lines(lines, code, None)
    assert marks(without) == marks(o) and without.class_word == "soft_denial"
    # AGO-AC19, AGO-B21: the state of the tool step decides nothing about the outcome's class and marks
    seen = outcome_of_lines(*soft_denial_variants()["observed"])
    assert (marks(o), o.class_word, o.denied) == (marks(seen), seen.class_word, seen.denied)


def test_a_soft_denial_carries_the_notice_scrubbed_AGO_AC16_AC3():
    # AGO-AC16; AC 3
    lines, code, _ = soft_denial_variants()["observed"]
    o = outcome_of_lines(lines, code, f"jetski: no output produced {SECRET} " + "x" * 400)
    assert o.error_line is not None and SECRET not in o.error_line and len(o.error_line) <= 200


def test_a_deny_rule_is_a_failed_tool_call_that_keeps_the_session_ok_AGO_AC6_AC4():
    # AGO-AC6, AGO-B7; AC 4
    lines, code, err = load_fixture("observed/s06-deny-rule.jsonl")
    seen = outcome_of_lines(lines, code, err)
    assert (seen.ok, seen.class_word, seen.error_kind, seen.infra_cause) == (True, "tool_failed", None, None)
    assert seen.failed_calls == (("write_to_file", "TOOL_ERROR"),)
    other = [ln.replace(b"Matches user-configured deny rule", b"Some other words of the tool") for ln in lines]
    assert other != lines
    assert outcome_of_lines(other, code, err) == seen  # the message decides nothing


def test_a_failed_call_of_an_undeclared_capability_is_rule_denied_AGO_AC17_AC10():
    # AGO-AC17, AGO-B20, AGO-B3; AC 10; AGO-AC19 (a deny rule and another failure look alike)
    lines, code, err = load_fixture("observed/s06-deny-rule.jsonl")
    seen = outcome_of_lines(lines, code, err, None, frozenset({"read", "shell"}))
    genuine = [ln.replace(b"Matches user-configured deny rule", b"No space left on device") for ln in lines]
    assert genuine != lines
    assert outcome_of_lines(genuine, code, err, None, frozenset({"read", "shell"})) == seen
    assert (seen.ok, seen.class_word, seen.error_kind, seen.infra_cause) == (True, "rule_denied", None, None)
    assert seen.denied == ("write_to_file",)
    assert seen.failed_calls == (("write_to_file", "TOOL_ERROR"),)
    other = [ln.replace(b"Matches user-configured deny rule", b"Some other words of the tool") for ln in lines]
    assert other != lines
    assert outcome_of_lines(other, code, err, None, frozenset({"read"})) == outcome_of_lines(
        lines, code, err, None, frozenset({"read"}))  # no message is read
    assert outcome_of_lines(lines, code, err, None, frozenset()).class_word == "rule_denied"  # a given empty set
    # a set holding the capability, or no set: a plain failed call
    assert outcome_of_lines(lines, code, err, None, frozenset({"write"})).class_word == "tool_failed"
    assert outcome_of_lines(lines, code, err).class_word == "tool_failed"
    assert agy.classify_outcome(agy.read_stream(lines), code, err, None, None).class_word == "tool_failed"


def test_rule_denied_needs_a_mapped_tool_and_no_denied_event_AGO_AC17_AC10():
    # AGO-AC17, AGO-B20; AC 10
    def failed(name: str, index: int = 2) -> list[bytes]:
        return [tool_step(index, "ACTIVE", name), tool_step(index, "ERROR", name, error={"type": "TOOL_ERROR"})]

    nothing = frozenset({"read"})
    # a tool no table maps stays a plain failure
    unmapped = outcome_of_lines([INIT, *failed("made_up_tool"), result_line()], 0, None, None, nothing)
    assert unmapped.class_word == "tool_failed" and unmapped.denied == ()
    # a declared and an undeclared failed call: the undeclared name only in `denied`, both in `failed_calls`
    both = outcome_of_lines([INIT, *failed("view_file", 2), *failed("write_to_file", 3), result_line()], 0, None,
                            None, nothing)
    assert both.class_word == "rule_denied" and both.ok is True
    assert both.denied == ("write_to_file",)
    assert [n for n, _ in both.failed_calls] == ["view_file", "write_to_file"]
    # a declared failed call alone is a plain failure
    declared = outcome_of_lines([INIT, *failed("view_file"), result_line()], 0, None, None, nothing)
    assert declared.class_word == "tool_failed" and declared.denied == ()
    # a session with a denied event stays a soft denial
    lines, code, notice = soft_denial_variants()["observed"]
    assert outcome_of_lines(lines, code, notice, None, frozenset()).class_word == "soft_denial"


# -- AGO-AC7: an error result ----------------------------------------------------------------------------


@pytest.mark.parametrize("rel,word", [("observed/s07-error-no-init.jsonl", "unknown_conversation"),
                                      ("observed/s14-error-plain-form.json", "unknown_conversation"),
                                      ("observed/s08-error-empty-conversation.jsonl", "unknown_model")])
def test_an_observed_error_result_is_a_model_failure_named_by_the_tools_wording_AGO_AC7_AC5(rel: str, word: str):
    # AGO-AC7, EAG-B14, AGO-B8, AGO-B9; AC 5
    o = outcome_of(rel)
    assert (o.ok, o.error_kind, o.infra_cause, o.class_word) == (False, "model", None, word)
    assert o.exit_code == 1 and o.status == "ERROR"
    assert marks(o) == marks(outcome_of(rel, error_line=None))


def test_an_error_result_of_another_text_is_unlisted_and_spends_the_same_counter_AGO_AC7_AC5():
    # AGO-AC7, AGO-B8, AGO-B9, AGO-B10; AC 5
    texts = {"plain string": "boom", "near miss of the conversation wording": 'conversation "c1" not found here',
             "near miss of the model wording": "invalid model selection (--model \"m\" --effort \"\"): model m is "
                                               "not recognized as a known model or custom model in setting",
             "object with a message": {"type": "UNKNOWN", "message": "boom"}, "no text": None}
    for why, text in texts.items():
        o = outcome_of_lines([error_result(text)], 1, None)
        assert (o.ok, o.error_kind, o.infra_cause, o.class_word) == (False, "model", None, "unlisted_error"), why
    first_line_only = outcome_of_lines([error_result('conversation "c1" not found\nsecond line')], 1)
    assert first_line_only.class_word == "unknown_conversation"


def test_a_planted_credential_is_scrubbed_in_every_field_of_an_error_outcome_AGO_AC7_AC5():
    # AGO-AC7, EAG-B31; AC 5
    for text in (f"boom {SECRET}", f'conversation "{SECRET}" not found', {"type": "X", "message": f"boom {SECRET}"}):
        o = outcome_of_lines([error_result(text)], 1, f"error: {SECRET}")
        assert SECRET not in repr(o), text


# -- AGO-AC8, AGO-AC9, AGO-AC10: a stream with no result ---------------------------------------------------


def test_an_invalid_invocation_is_not_a_stream_with_no_output_AGO_AC8_AC6():
    # AGO-AC8, AGO-B11; AC 6
    o = outcome_of("observed/s12-invalid-flag.jsonl")
    assert (o.ok, o.infra_cause, o.error_kind, o.class_word) == (False, None, "unknown", "invalid_invocation")
    assert o.exit_code == 2 and o.error_line == "flags provided but not defined: -<flag>"
    assert outcome_of("observed/s12-invalid-flag.jsonl", exit_code=1).class_word == "no_output"
    assert outcome_of("observed/s12-invalid-flag.jsonl", exit_code=1).infra_cause is InfraCause.NO_OUTPUT
    assert outcome_of_lines([], 2, USAGE).class_word == "invalid_invocation"
    assert outcome_of_lines([], 2, None).class_word == "unrecognised"


def test_plain_text_is_not_the_no_result_of_a_stream_AGO_AC9_AC7():
    # AGO-AC9, AGO-B12; AC 7
    o = outcome_of("observed/s13-bad-output-format.txt")
    assert (o.ok, o.infra_cause, o.error_kind, o.class_word) == (False, None, "unknown", "not_stream_output")
    after_init = outcome_of_lines([INIT, b"<text>"], 0)
    assert (after_init.class_word, after_init.infra_cause, after_init.ok) == ("no_result", InfraCause.NO_RESULT, False)


def test_a_stream_with_no_result_is_named_by_what_it_held_AGO_AC10_AC8():
    # AGO-AC10, EAG-B14, AGO-B13, AGO-B1; AC 8
    o = outcome_of("observed/s11-no-result.jsonl")
    assert (o.ok, o.class_word, o.infra_cause, o.error_kind) == (False, "no_result", InfraCause.NO_RESULT, None)
    empty = outcome_of_lines([], 1)
    assert (empty.ok, empty.class_word, empty.infra_cause) == (False, "no_output", InfraCause.NO_OUTPUT)
    for reason in ("timeout", "idle", "signal", "stop"):
        stopped = outcome_of("observed/s11-no-result.jsonl", exit_code=137, stop=reason)
        assert (stopped.ok, stopped.class_word, stopped.infra_cause, stopped.error_kind) == (False, "engine_stop", None, None)
        assert stopped.partial is True
    assert outcome_of("observed/s11-no-result.jsonl", stop="timeout").timed_out is True
    assert outcome_of("observed/s11-no-result.jsonl", exit_code=137).class_word == "no_result"


# -- AGO-AC11: a combination no behaviour names ----------------------------------------------------------


def test_a_combination_no_row_names_is_unrecognised_and_carries_its_inputs_AGO_AC11_AC10():
    # AGO-AC11, AGO-B14; AC 10
    ok_stream = load_fixture("observed/s01-init-text.jsonl")[0]
    error_stream = load_fixture("observed/s07-error-no-init.jsonl")[0]
    seen_status = jl({"event": "result", "result": {"conversation_id": "c", "status": "PAUSED", "response": ""}})
    cases: dict[str, tuple[list[bytes], Any, str | None, str | None]] = {
        "ERROR with exit 0": (error_stream, 0, "oops", "ERROR"),
        "SUCCESS with exit 1": (ok_stream, 1, "oops", "SUCCESS"),
        "no line, exit 2, no error line": ([], 2, None, None),
        "an unseen status with exit 0": ([seen_status], 0, "oops", "PAUSED"),
        "SUCCESS with exit 3": (ok_stream, 3, "oops", "SUCCESS"),
        "ERROR with exit 2": (error_stream, 2, "oops", "ERROR"),
    }
    for why, (lines, code, err, status) in cases.items():
        o = outcome_of_lines(lines, code, err)
        assert (o.ok, o.error_kind, o.infra_cause, o.class_word) == (False, "unknown", None, "unrecognised"), why
        assert (o.exit_code, o.status, o.error_line) == (code, status, err), why


# -- AGO-AC13: what no probe observed ---------------------------------------------------------------------


@pytest.mark.parametrize("line", [results_line(1), result_line("TIMEOUT")])
@pytest.mark.parametrize("code", [0, 1])
def test_a_timeout_the_tool_reports_is_assumed_AGO_AC13_AC9(line: bytes, code: int):
    # AGO-AC13, AGO-B15, AGO-B19; AC 9
    o = outcome_of_lines([line], code)
    assert (o.ok, o.timed_out, o.error_kind, o.class_word, o.assumed) == (False, True, None, "tool_timeout", True)


@pytest.mark.parametrize("line", [results_line(2), results_line(3), result_line("CANCELED"), result_line("CANCELLED"),
                                  result_line("INTERRUPTED")])
@pytest.mark.parametrize("code", [0, 1])
def test_a_stop_the_tool_reports_is_assumed_AGO_AC13_AC9(line: bytes, code: int):
    # AGO-AC13, AGO-B16, AGO-B19; AC 9
    o = outcome_of_lines([line], code)
    assert (o.ok, o.partial, o.error_kind, o.class_word, o.assumed) == (False, True, "unknown", "tool_stop", True)


def test_the_sign_in_and_quota_wordings_are_assumed_and_only_a_failed_session_is_limited_AGO_AC13_AC9():
    # AGO-AC13, AGO-B17, AGO-B18, AGO-B19, SSN-B11; AC 9
    sign_in = outcome_of_lines([results_line(6)], 1)
    assert (sign_in.ok, sign_in.error_kind, sign_in.infra_cause, sign_in.class_word, sign_in.assumed) == (
        False, "auth", None, "sign_in_expired", True)
    assert sign_in.usage_limit is False
    assert outcome_of_lines([results_line(6)], 0).class_word == "unrecognised"
    success = outcome_of("observed/s01-init-text.jsonl", error_line="quota exceeded")
    assert (success.ok, success.usage_limit, success.assumed) == (True, False, False)
    for rel in observed():
        o = outcome_of(rel)
        assert o.assumed is False and o.usage_limit is (rel == QUOTA), rel


# -- AGO-AC2: every input gets an outcome ---------------------------------------------------------------


def test_no_input_raises_AGO_AC2_AC1():
    # AGO-AC2, AGO-B4; AC 1
    ok_stream = load_fixture("observed/s01-init-text.jsonl")[0]
    for code in ("0", 0.0, True, False, None, [0], b"0", float("nan")):
        o = outcome_of_lines(ok_stream, code)
        assert o.exit_code is None and o.class_word == "unrecognised" and o.ok is False, repr(code)
    assert outcome_of_lines(ok_stream, 10**30).exit_code == 10**30
    for err in ("x" * 2_000_000, b"\xff\xfe\xfa" * 100, b"\xff" * 1_500_000, "\x00\r\n" * 50, 42, ["a"], ""):
        o = outcome_of_lines(ok_stream, 0, err)
        assert o.class_word == "success"
        assert o.error_line is None or len(o.error_line) <= 200
    assert outcome_of_lines([], 1, "x" * 2_000_000).error_line is not None
    huge = outcome_of_lines([], 1, "x" * 2_000_000)
    assert huge.error_line is not None and len(huge.error_line) <= 200
    # the cases no criterion asks for
    assert outcome_of_lines([], None).class_word == "no_output"
    no_event = outcome_of_lines([jl({"event": "step_update", "step_update": {"step_type": "user_input", "state": "DONE"}})],
                                1)
    assert no_event.class_word == "no_output"
    step_only = tool_step(1, "DONE", "read_file")
    assert outcome_of_lines([step_only], 0).class_word == "unrecognised"
    assert outcome_of_lines([INIT, result_line(), result_line()], 0).class_word == "unrecognised"
    assert outcome_of_lines([INIT, step_only], 0, None, "no such reason").ok is False
    assert outcome_of_lines([result_line("ERROR", error="boom")], 1).class_word == "unrecognised"
    assert outcome_of_lines([error_result({"type": "NOT_KNOWN", "message": "m"})], 1).class_word == "unlisted_error"
    assert outcome_of_lines([result_line(status=None)], 0).class_word in agy.CLASSES  # type: ignore[arg-type]
    assert outcome_of_lines([b"\xff\xfe", b"{", b""], 0).class_word == "not_stream_output"
    both = outcome_of_lines([INIT, result_line("TIMEOUT")], 0, None, "timeout")
    assert both.class_word == "tool_timeout"
    assert agy.classify_outcome(agy.Reading(), 1, None).class_word == "no_output"
    assert agy.classify_outcome(None, 1, None).class_word in agy.CLASSES  # type: ignore[arg-type]


def test_a_changed_workspace_names_the_session_workspace_changed_AGO_AC20_AC4():
    # AGO-AC20, AGO-B22; AC 4
    clean = outcome_of("observed/s01-init-text.jsonl")
    assert clean.class_word == "success"
    changed = agy.workspace_changed(clean)
    assert (changed.ok, changed.error_kind, changed.infra_cause, changed.class_word) == (False, "unknown", None,
                                                                                         "workspace_changed")
    # the other marks stay as the other behaviours gave them
    stopped = outcome_of("observed/s11-no-result.jsonl", exit_code=137, stop="timeout")
    kept = agy.workspace_changed(stopped)
    assert (kept.timed_out, kept.partial, kept.class_word, kept.ok) == (True, True, "workspace_changed", False)
    spent = agy.workspace_changed(outcome_of(QUOTA, exit_code=1))
    assert (spent.usage_limit, spent.class_word) == (True, "workspace_changed")
    denied = agy.workspace_changed(outcome_of("observed/s05-soft-denial.jsonl"))
    assert denied.denied == ("run_command",) and denied.class_word == "workspace_changed"


def test_an_outcome_starts_no_process_and_reads_no_clock_or_file_AGO_AC2_AC12(monkeypatch: pytest.MonkeyPatch):
    # AGO-AC2, AGO-AC1; AC 12
    def refuse(*_a: Any, **_k: Any) -> Any:
        raise AssertionError("the function reached for the outside world")

    lines, code, err = load_fixture("observed/s05-soft-denial.jsonl")
    reading = agy.read_stream(lines)
    with monkeypatch.context() as m:
        m.setattr(subprocess, "Popen", refuse)
        m.setattr(time, "time", refuse)
        m.setattr(time, "monotonic", refuse)
        m.setattr(Path, "read_text", refuse)
        m.setattr(Path, "read_bytes", refuse)
        m.setattr(Path, "open", refuse)
        m.setattr("os.getenv", refuse)
        o = agy.classify_outcome(reading, code, err)
    assert o.class_word == "soft_denial"


def test_nothing_is_registered_AGO_AC1_AC12():
    # AGO-AC1; AC 12
    from tempergraph.constants import EXECUTOR_NAMES, SHIPPED_EXECUTORS
    from tempergraph.executors.registry import default_registry

    assert default_registry().available() == ["claude"]
    assert "antigravity" not in SHIPPED_EXECUTORS
    assert EXECUTOR_NAMES == ("claude", "agent-sdk", "messages-api", "antigravity")


# -- the task's own rules: ids, spec size, change note, verification ---------------------------------------


def test_every_new_test_carries_a_criterion_id_AGO_AC1_AC14():
    # AGO-AC1, EAG-AC3; AC 14
    ids = re.compile(r"\b(?:AGO|EAG)-(?:AC|B)\d+\b|\bAC\d+\b|\bAC \d+\b")
    for name in ("test_antigravity_classify.py", "test_antigravity_gate.py"):
        text = (TESTS / name).read_text(encoding="utf-8")
        lines = text.splitlines()
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                head = " ".join(lines[node.lineno - 1:node.body[0].lineno])
                body = ast.get_docstring(node) or ""
                assert ids.search(node.name) or ids.search(head) or ids.search(body), f"{name}: {node.name} has no id"


def test_the_outcome_specs_stay_within_the_length_limit_AGO_AC15_AC15():
    # AGO-AC15; AC 15
    for name in ("executor-antigravity-outcome.spec.md", "executor-antigravity.spec.md"):
        path = SPECS / name
        assert len(path.read_text(encoding="utf-8").splitlines()) <= 400, name
        assert path.stat().st_size <= 30_720, name


def test_one_change_note_says_the_outcome_is_named_in_a_test_only_AGO_AC1_AC16():
    # AGO-AC1; AC 16
    notes = json.loads((ENGINE / "src" / "tempergraph" / "data" / "changelog" / "0.12.1.json").read_text("utf-8"))
    mine = [e for e in notes["entries"] if "AGO-AC1" in e["proof"]]
    assert len(mine) == 1
    entry = mine[0]
    assert entry["kind"] == "behaviour" and entry["breaking"] is False
    assert len(entry["line"].split()) <= 25
    assert entry["group"] in {e["group"] for e in notes["entries"] if e is not entry}
    assert not entry["line"].startswith("The engine reads Antigravity output lines")


def quota_lines(response: str = "", tokens: int = 0, text: str | None = None) -> list[bytes]:
    body = QUOTA_TEXT + " Resets in 1h19m46s." if text is None else text
    return [error_result(body, response=response, usage={"input_tokens": tokens, "output_tokens": tokens,
                                                         "total_tokens": 2 * tokens})]


@pytest.mark.parametrize("code", [1, 0, 3])
def test_a_session_on_the_spent_allowance_is_allowance_spent_AGU_AC1_AC1(code: int):
    # AGU-AC1, AGO-B18; AC 1
    structured = load_structured(QUOTA)
    assert structured is not None
    for lines in (load_fixture(QUOTA)[0], quota_lines("some text", 40)):  # at once, and part-way
        for given in (structured, structured_of("RESOURCE_EXHAUSTED", None), structured_of("UNAVAILABLE", 429)):
            o = outcome_of_lines(lines, code, None, structured=given)
            assert (o.ok, o.usage_limit, o.error_kind, o.infra_cause, o.class_word, o.assumed) == (
                False, True, "model", None, "allowance_spent", False), (code, given)


def test_a_session_with_one_sign_only_keeps_its_class_AGU_AC2_AC4():
    # AGU-AC2, AGO-B18; AC 4
    lines = load_fixture(QUOTA)[0]
    for given in (None, structured_of("INTERNAL", 500)):
        one = outcome_of_lines(lines, 1, None, structured=given)
        assert (one.class_word, one.usage_limit) == ("unlisted_error", False), given
        other = outcome_of_lines(lines, 2, None, structured=given)
        assert (other.class_word, other.usage_limit) == ("unrecognised", False), given
    other_text = quota_lines(text="Something else went wrong.")
    one = outcome_of_lines(other_text, 1, None, structured=load_structured(QUOTA))
    assert (one.class_word, one.usage_limit) == ("unlisted_error", False)
    assert outcome_of_lines(other_text, 3, None, structured=load_structured(QUOTA)).class_word == "unrecognised"


def test_the_quota_wording_in_the_models_own_output_is_no_sign_AGU_AC2_AC4():
    # AGU-AC2, AGO-B18; AC 4: only the result's error text and the structured line are signs
    said = ('{"event":"step_update","step_update":{"conversation_id":"<conversation-id>","step_index":1,'
            '"state":"ACTIVE","step_type":"agent_response","text_delta":"' + QUOTA_TEXT + '"}}').encode()
    lines = [said, *quota_lines(response=QUOTA_TEXT, text="Something else went wrong.")]
    for code, word in ((1, "unlisted_error"), (3, "unrecognised")):
        o = outcome_of_lines(lines, code, None, structured=load_structured(QUOTA))
        assert (o.class_word, o.usage_limit) == (word, False), code


def test_a_success_result_given_the_quota_line_is_success_AGU_AC3_AC1():
    # AGU-AC3, AGO-B18; AC 1
    o = outcome_of("observed/s01-init-text.jsonl", exit_code=0, structured=load_structured(QUOTA))
    assert (o.class_word, o.ok, o.usage_limit) == ("success", True, False)


def test_the_reset_is_counted_from_the_end_of_the_process_AGU_AC4_AC2():
    # AGU-AC4, AGU-B1; AC 2
    end = 1_800_000_000.0
    structured = load_structured(QUOTA)
    for tail, seconds in (("Resets in 2h5m9s.", 7509), ("Resets in 45m10s.", 2710), ("Resets in 7s.", 7)):
        o = outcome_of_lines(quota_lines(text=f"{QUOTA_TEXT} {tail}"), 1, None, structured=structured, ended_at=end)
        assert (o.class_word, o.usage_limit, o.usage_limit_resets_at) == ("allowance_spent", True, end + seconds), tail
    for text in (QUOTA_TEXT, QUOTA_TEXT + " Resets in a while."):
        o = outcome_of_lines(quota_lines(text=text), 1, None, structured=structured, ended_at=end)
        assert (o.usage_limit, o.usage_limit_resets_at) == (True, None), text
    o = outcome_of_lines(quota_lines(), 1, None, structured=structured)
    assert (o.usage_limit, o.usage_limit_resets_at) == (True, None)


@pytest.mark.parametrize("prefix", ["error: ", "Error: ", "ERROR: ", ""])
def test_a_first_error_line_is_matched_whatever_the_case_of_its_prefix_AGO_AC21_AC4(prefix: str):
    # AGO-AC21, AGO-B23; AC 4
    o = outcome_of("observed/s12-invalid-flag.jsonl", exit_code=2, error_line=prefix + "flags provided but not defined: -x")
    assert o.class_word == "invalid_invocation"
    other = outcome_of("observed/s12-invalid-flag.jsonl", exit_code=2, error_line="notice: flags provided but not defined: -x")
    assert other.class_word == "unrecognised"


@pytest.mark.parametrize("structured", ["AGY_ERROR: {not json", "AGY_ERROR: [1, 2]", 'AGY_ERROR: {"status": 5}',
                                        'AGY_ERROR: {"error_code": "429"}', "AGY_ERROR: " + "x" * 2_000_000, 42, b"\xff"])
def test_an_unreadable_structured_line_raises_nothing_AGO_B4_AC4(structured: Any):
    # AGO-AC2, AGO-B4; AC 4
    o = outcome_of_lines(load_fixture(QUOTA)[0], 1, None, structured=structured)
    assert (o.class_word, o.usage_limit) == ("unlisted_error", False)


def test_the_specs_of_the_usage_limit_hold_their_ids_and_size_AGU_AC1_AC7():
    # AGU-AC1, AGO-AC21; AC 7
    names = ("executor-antigravity-usage-limit.spec.md", "executor-antigravity-outcome.spec.md")
    texts = {n: (SPECS / n).read_text(encoding="utf-8") for n in names}
    alltext = "\n".join(p.read_text(encoding="utf-8") for p in SPECS.glob("*.spec.md"))
    for bid in ("AGO-B18", "AGU-B1", "AGO-B23"):
        assert len(re.findall(rf"^### {bid} ", alltext, re.M)) == 1, bid
    crit = "\n".join(texts.values())
    for cid in [f"AGU-AC{n}" for n in range(1, 7)] + ["AGO-AC21"]:
        assert re.search(rf"^- {cid} \((?:[A-Z]+-B\d+)", crit, re.M), cid
    for n, t in texts.items():
        assert len(t.splitlines()) <= 400 and len(t.encode("utf-8")) <= 30_720, n


def test_every_test_file_of_the_verification_exists_AGO_AC1_AC17():
    # AGO-AC1, EAG-AC3; AC 17
    for name in ("stream", "shapes", "containment", "classify", "gate"):
        assert (TESTS / f"test_antigravity_{name}.py").is_file(), name
    for name in ("claude_executor", "conformance", "launcher", "preflight", "source_rules", "scrub", "docs",
                 "spec_form", "spec_budget", "cause_bindings_documents", "check_back_target_documents",
                 "contract_tables", "improvement_aims", "engine_names_no_workflow_setting", "blueprint",
                 "release_content"):
        assert (TESTS / f"test_{name}.py").is_file(), name
