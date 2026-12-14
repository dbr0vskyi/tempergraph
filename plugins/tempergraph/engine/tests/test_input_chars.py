"""`attempt_start` holds the characters of each value a session's prompt names, never the text (VAL-B14, VAL-AC10)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tempergraph.api import Gate, Judge, Routing, Step, Value, Workflow
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import answer, standin

from .fixtures.workflows import crit, named
from .test_run import MET, go, judge, records

SECRET = "PLANTED-" + "s" * 112  # 120 characters


def _say(**values: str) -> Any:
    return answer("Done.\n" + "\n".join(f"ARTIFACT {k}: {v}" for k, v in values.items()), session_id="s")


def _wf() -> Any:
    first = Step(prompt="Write the notes for {request}", tools=["read"],
                 produces={"a": Value(max_chars=300), "b": Value(max_chars=300)},
                 gate=Gate(judge=Judge(stance="Verify.", references=[]), criteria=[crit("c1")]))
    second = Step(prompt="Use {a} and {b} for {request}", tools=["read"], produces={"c": Value(max_chars=100)},
                  gate=Gate(judge=Judge(stance="Verify.", references=["a"]), criteria=[crit("c2")]))
    return named(Workflow(order=["p", "w"], units={"p": first, "w": second}, issue_repository="acme/notes",
                          routing=Routing(description="Two value steps")))


def _starts(repo: Path, task: str) -> list[dict[str, Any]]:
    return [r for r in records(repo, task) if r["kind"] == "attempt_start"]


def test_val_ac10_attempt_start_holds_the_characters_of_each_value_a_prompt_names(repo: Path) -> None:
    """VAL-AC10 (VAL-B14), AC 3: step, retry and judge sessions; a prompt naming no value holds `{}`."""
    ex = standin("claude", steps=[_say(a=SECRET, b="b" * 40), _say(c="x" * 101), _say(c="y" * 100)],
                 judges=[judge(MET), judge(MET)])
    out = go(repo, ex, _wf(), task="IC-1")
    assert out.exit_code is ExitCode.FINISHED, out.message
    starts = _starts(repo, "IC-1")
    got = [(r["session_key"].rsplit(".", 1)[-1], r["input_chars"]) for r in starts]
    assert got == [
        ("step", {}),  # the first prompt names no value
        ("judge", {"a": 120, "b": 40}),  # a judge reads the unit's own values
        ("step", {"a": 120, "b": 40}),
        ("retry", {"a": 120, "b": 40}),  # a retry's record holds it too
        ("judge", {"a": 120, "c": 100}),  # a reference and the subject
    ]


def test_val_ac10_a_reask_session_whose_prompt_names_no_value_holds_an_empty_input_chars(repo: Path) -> None:
    """VAL-AC10 (VAL-B14), AC 3: a judge answer with no block is re-asked; the re-ask prompt names no value, so its
    record holds `{}` while the judge's own holds the values; `agent_run` does not carry `input_chars`."""
    ex = standin("claude", steps=[_say(a=SECRET, b="b" * 40), _say(c="y" * 100)],
                 judges=[judge("no block"), judge(MET), judge(MET)])
    assert go(repo, ex, _wf(), task="IC-3").exit_code is ExitCode.FINISHED
    starts = _starts(repo, "IC-3")
    reask = [r for r in starts if r["session_kind"] == "judge_reask"]
    judged = [r for r in starts if r["session_kind"] == "judge"]
    assert reask and all(r["input_chars"] == {} for r in reask)
    assert judged[0]["input_chars"] == {"a": 120, "b": 40}
    assert all("input_chars" not in r for r in records(repo, "IC-3") if r["kind"] == "agent_run")


def test_val_ac10_no_record_holds_the_text_of_a_value(repo: Path) -> None:
    """VAL-AC10 (VAL-B14), AC 3: a planted string in a value is in no field of an `attempt_start`."""
    ex = standin("claude", steps=[_say(a=SECRET, b="b" * 40), _say(c="y" * 100)], judges=[judge(MET), judge(MET)])
    assert go(repo, ex, _wf(), task="IC-2").exit_code is ExitCode.FINISHED
    starts = _starts(repo, "IC-2")
    assert starts and all("input_chars" in r for r in starts)
    assert SECRET not in "".join(str(r) for r in starts)
    assert all(isinstance(n, int) for r in starts for n in r["input_chars"].values())
