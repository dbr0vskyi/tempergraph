"""A step value over its `max_chars` is refused with a finding, or kept whole when declared so (VAL-B10, VAL-B11)."""

from __future__ import annotations

from tempergraph.api import Value
from tempergraph.render.output import parse_output


def _out(**values: str) -> str:
    return "Done.\n" + "\n".join(f"ARTIFACT {k}: {v}" for k, v in values.items())


def test_val_ac1_a_value_over_its_size_is_refused_with_key_size_written_and_allowed() -> None:
    """VAL-AC1 (VAL-B10), AC 1."""
    out = parse_output(_out(note="x" * 101), {"note": Value(max_chars=100)})
    assert "note" not in out.values
    assert out.issues == ["value_overflow:note:101:100"]
    assert out.overflows == [{"key": "note", "chars": 101, "max_chars": 100, "outcome": "failed"}]


def test_val_ac1_a_value_of_exactly_its_size_is_stored_whole() -> None:
    """VAL-AC1 (VAL-B10), AC 3."""
    out = parse_output(_out(note="x" * 100), {"note": Value(max_chars=100)})
    assert out.values["note"] == "x" * 100
    assert out.issues == []
    assert out.overflows == []


def test_val_ac1_an_optional_value_over_its_size_is_refused_alike() -> None:
    """VAL-AC1 (VAL-B10), AC 1."""
    out = parse_output(_out(note="x" * 101), {"note": Value(max_chars=100, optional=True)})
    assert "note" not in out.values
    assert out.issues == ["value_overflow:note:101:100"]


def test_val_ac1_the_size_is_counted_after_trim() -> None:
    """VAL-AC1 (VAL-B10), AC 1."""
    out = parse_output(_out(note="   " + "x" * 100 + "   "), {"note": Value(max_chars=100)})
    assert out.values["note"] == "x" * 100
    assert out.issues == []


def test_val_ac1_a_value_over_its_size_and_outside_choices_gives_both_findings() -> None:
    """VAL-AC1 (VAL-B10), AC 1."""
    out = parse_output(_out(route="z" * 20), {"route": Value(max_chars=10, choices=["a", "b"])})
    assert out.values == {}
    assert out.issues == ["value_overflow:route:20:10", "value_invalid:route"]


def test_val_ac1_two_over_size_keys_give_one_finding_each() -> None:
    """VAL-AC1 (VAL-B10), AC 1."""
    out = parse_output(_out(a="x" * 11, b="y" * 12), {"a": Value(max_chars=10), "b": Value(max_chars=10)})
    assert out.issues == ["value_overflow:a:11:10", "value_overflow:b:12:10"]
    assert [o["key"] for o in out.overflows] == ["a", "b"]


def test_val_ac7_a_value_declared_keep_is_stored_whole() -> None:
    """VAL-AC7 (VAL-B11), AC 1."""
    out = parse_output(_out(note="  " + "x" * 250 + "  "), {"note": Value(max_chars=100, overflow="keep")})
    assert out.values["note"] == "x" * 250
    assert out.issues == []
    assert out.overflows == [{"key": "note", "chars": 250, "max_chars": 100, "outcome": "kept"}]


def test_val_ac7_a_kept_value_still_meets_its_pattern() -> None:
    """VAL-AC7 (VAL-B11), AC 1."""
    out = parse_output(_out(note="x" * 250), {"note": Value(max_chars=100, overflow="keep", pattern=r"y+")})
    assert out.values == {}
    assert out.issues == ["value_invalid:note"]


def test_val_ac8_a_value_of_exactly_its_size_reports_no_overflow_even_when_kept() -> None:
    """VAL-AC8 (VAL-B12), AC 2."""
    out = parse_output(_out(note="x" * 100), {"note": Value(max_chars=100, overflow="keep")})
    assert out.overflows == []


# --- stand-in runs -------------------------------------------------------------------------------------------------

from pathlib import Path  # noqa: E402
from typing import Any  # noqa: E402

from tempergraph.api import Gate, Judge, Routing, Step, Workflow  # noqa: E402
from tempergraph.constants import ExitCode  # noqa: E402
from tempergraph.executors.standins import answer, standin  # noqa: E402

from .fixtures.workflows import crit, named  # noqa: E402
from .test_run import MET, go, judge, records  # noqa: E402


def _wf(**produces: Any) -> Any:
    unit = Step(prompt="Write the note for {request}", tools=["read"], produces=produces,
                gate=Gate(judge=Judge(stance="Verify.", references=list(produces)), criteria=[crit("c1")]))
    return named(Workflow(order=["w"], units={"w": unit}, issue_repository="acme/notes",
                          routing=Routing(description="One value step")))


def _say(**values: str) -> Any:
    return answer("Done.\n" + "\n".join(f"ARTIFACT {k}: {v}" for k, v in values.items()), session_id="s")


def _overflow(repo: Path, task: str) -> list[dict[str, Any]]:
    return [r for r in records(repo, task) if r["kind"] == "value_overflow"]


def test_val_ac6_an_over_size_value_fails_the_attempt_and_the_retry_prompt_holds_the_finding(repo: Path) -> None:
    """VAL-AC6 (VAL-B10), AC 1."""
    ex = standin("claude", steps=[_say(note="x" * 101), _say(note="x" * 100)], judges=[judge(MET)])
    out = go(repo, ex, _wf(note=Value(max_chars=100)), task="O-1")
    assert out.exit_code is ExitCode.FINISHED, out.message
    retry = ex.calls[1]
    assert retry.request.kind == "retry"
    assert "note" in retry.request.prompt and "101" in retry.request.prompt and "100" in retry.request.prompt
    assert "value_overflow:note" in retry.request.prompt
    recs = records(repo, "O-1")
    gates = [r["verdict"] for r in recs if r["kind"] == "gate"]
    assert gates == ["RETRY", "PROCEED"]  # the refused attempt is retried, the next one proceeds
    # the refused attempt failed the built-in output contract, so no judge was consulted for it
    assert len([r for r in recs if r["kind"] == "judgement"]) == 1


def test_val_ac6_a_value_of_exactly_its_size_is_stored_whole_with_no_finding(repo: Path) -> None:
    """VAL-AC6 (VAL-B10), AC 3."""
    ex = standin("claude", steps=[_say(note="x" * 100)], judges=[judge(MET)])
    assert go(repo, ex, _wf(note=Value(max_chars=100)), task="O-2").exit_code is ExitCode.FINISHED
    assert [c.kind for c in ex.calls] == ["step", "judge"]
    assert "x" * 100 in ex.calls[1].request.prompt
    assert _overflow(repo, "O-2") == []


def test_val_ac6_an_optional_over_size_value_is_refused_alike(repo: Path) -> None:
    """VAL-AC6 (VAL-B10), AC 1."""
    ex = standin("claude", steps=[_say(note="x" * 101), _say(note="ok")], judges=[judge(MET)])
    assert go(repo, ex, _wf(note=Value(max_chars=100, optional=True)), task="O-3").exit_code is ExitCode.FINISHED
    assert ex.calls[1].request.kind == "retry" and "101" in ex.calls[1].request.prompt


def test_val_ac7_a_kept_value_is_stored_whole_and_fails_no_attempt(repo: Path) -> None:
    """VAL-AC7 (VAL-B11), AC 1."""
    ex = standin("claude", steps=[_say(note="x" * 250)], judges=[judge(MET)])
    out = go(repo, ex, _wf(note=Value(max_chars=100, overflow="keep")), task="O-4")
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert [c.kind for c in ex.calls] == ["step", "judge"]


def test_val_ac7_a_kept_value_outside_its_pattern_is_refused(repo: Path) -> None:
    """VAL-AC7 (VAL-B11), AC 1."""
    ex = standin("claude", steps=[_say(note="x" * 250), _say(note="yyy")], judges=[judge(MET)])
    wf = _wf(note=Value(max_chars=100, overflow="keep", pattern=r"y+"))
    assert go(repo, ex, wf, task="O-5").exit_code is ExitCode.FINISHED
    assert ex.calls[1].request.kind == "retry" and "value_invalid" in ex.calls[1].request.prompt


def test_val_ac8_one_record_for_each_over_size_value_with_no_text(repo: Path) -> None:
    """VAL-AC8 (VAL-B12), AC 2."""
    secret = "q" * 120
    ex = standin("claude", steps=[_say(a=secret, b="z" * 100, c="w" * 250), _say(a="ok", b="ok", c="w" * 250)],
                 judges=[judge(MET)])
    wf = _wf(a=Value(max_chars=100), b=Value(max_chars=100), c=Value(max_chars=100, overflow="keep"))
    assert go(repo, ex, wf, task="O-6").exit_code is ExitCode.FINISHED
    rows = _overflow(repo, "O-6")
    by = [(r["key"], r["chars"], r["max_chars"], r["outcome"]) for r in rows]
    assert by == [("a", 120, 100, "failed"), ("c", 250, 100, "kept"), ("c", 250, 100, "kept")]
    assert all("unit" in r and "attempt" in r for r in rows)
    assert secret not in "".join(str(r) for r in rows)


def test_val_ac8_a_session_that_did_not_end_ok_writes_no_record(repo: Path) -> None:
    """VAL-AC8 (VAL-B12), AC 2."""
    import dataclasses

    bad = dataclasses.replace(_say(note="x" * 101), ok=False, timed_out=True)
    ex = standin("claude", steps=[bad, _say(note="x" * 100)], judges=[judge(MET)])
    go(repo, ex, _wf(note=Value(max_chars=100)), task="O-7")
    assert _overflow(repo, "O-7") == []


def test_val_ac9_a_judge_is_given_the_whole_stored_value(repo: Path) -> None:
    """VAL-AC9 (VAL-B13), AC 2."""
    ex = standin("claude", steps=[_say(kept="k" * 250, exact="e" * 100)], judges=[judge(MET)])
    wf = _wf(kept=Value(max_chars=100, overflow="keep"), exact=Value(max_chars=100))
    assert go(repo, ex, wf, task="O-8").exit_code is ExitCode.FINISHED
    prompt = ex.calls[1].request.prompt
    assert ex.calls[1].kind == "judge"
    assert "k" * 250 in prompt and "e" * 100 in prompt


def test_val_ac6_the_first_prompt_states_the_size_where_it_asks_for_the_value(repo: Path) -> None:
    """VAL-AC6 (VAL-B10), AC 1: a step is told its size before it can be refused for it."""
    ex = standin("claude", steps=[_say(note="x" * 100)], judges=[judge(MET)])
    assert go(repo, ex, _wf(note=Value(max_chars=100)), task="P-1").exit_code is ExitCode.FINISHED
    assert "`ARTIFACT note: <one line of at most 100 characters>`" in ex.calls[0].request.prompt
    ex = standin("claude", steps=[_say(note="x" * 250)], judges=[judge(MET)])
    assert go(repo, ex, _wf(note=Value(max_chars=100, overflow="keep")), task="P-2").exit_code is ExitCode.FINISHED
    assert "`ARTIFACT note: <one line>`" in ex.calls[0].request.prompt  # kept whole: no size to hold to


def _spent(repo: Path, task: str, on_budget_spent: str) -> tuple[Any, list[dict[str, Any]], Any]:
    unit = Step(prompt="Write the note for {request}", tools=["read"], produces={"note": Value(max_chars=100)},
                gate=Gate(judge=Judge(stance="Verify.", references=["note"]), criteria=[crit("c1")], retry_budget=2,
                          on_budget_spent=on_budget_spent))
    wf = named(Workflow(order=["w"], units={"w": unit}, issue_repository="acme/notes",
                        routing=Routing(description="One value step")))
    ex = standin("claude", steps=[_say(note="x" * 130), _say(note="x" * 120), _say(note="x" * 110)], judges=[])
    out = go(repo, ex, wf, task=task)
    return out, records(repo, task), ex


def test_bud_b8_a_retry_budget_spent_on_an_over_size_value_stops_with_exit_5_under_stop(repo: Path) -> None:
    """BUD-B8, VAL-B10: every attempt writes the value over its size; a gate set to `stop` ends the run re-openable."""
    out, recs, ex = _spent(repo, "S-1", "stop")
    assert out.exit_code is ExitCode.BUDGET_OR_INFRA, out.message
    assert [c.request.kind for c in ex.calls] == ["step", "retry", "retry"]  # the budget of 2 retries, and no judge
    assert [(r["chars"], r["max_chars"], r["outcome"]) for r in recs if r["kind"] == "value_overflow"] == [
        (130, 100, "failed"), (120, 100, "failed"), (110, 100, "failed")]
    assert [r["verdict"] for r in recs if r["kind"] == "gate"] == ["RETRY", "RETRY", "RETRY"]
    assert not [r for r in recs if r["kind"] == "pause"]


def test_hum_b8_a_retry_budget_spent_on_an_over_size_value_pauses_as_budget_under_ask(repo: Path) -> None:
    """HUM-B8, VAL-B10: the same run under a gate set to `ask` pauses with kind `budget` for a person's answer."""
    out, recs, _ = _spent(repo, "S-2", "ask")
    assert out.exit_code is ExitCode.PAUSED, out.message
    (pause,) = [r for r in recs if r["kind"] == "pause"]
    assert pause["unit"] == "w" and pause["pause_kind"] == "budget"
    assert len([r for r in recs if r["kind"] == "value_overflow"]) == 3
