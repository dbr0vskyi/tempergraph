"""The step's statement in the full form of the stop document (SDF-B7, SDF-B11; SDF-AC6, SDF-AC8, SDF-AC12):
`why <thread> --full` gives the statement of the newest attempt that ended with a blocked line or a claim, whole,
scrubbed and marked as the step's own words.

Real threads through stand-in executors give the records; the text of a reply is the one the stand-in says.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Gate, Judge, Routing, Step, Workflow
from tempergraph.catalog import Catalog
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import answer, standin
from tempergraph.observe import stop_document

from .fixtures.workflows import crit, named, two_step
from .test_agent_reason import PERSON, decide
from .test_cli import cli
from .test_reports import paused_run
from .test_run import DRAFT, MET, go, judge, verdict_block

KEY = "sk-ant-CANARY0123456789abcdef"


def one_step() -> Any:
    unit = Step(prompt="Write the note for {request}", tools=["read"], produces={"note": "file"},
                gate=Gate(judge=Judge(stance="Verify.", references=["note"]), criteria=[crit("c1")]))
    return named(Workflow(order=["w"], units={"w": unit}, issue_repository="acme/notes",
                          routing=Routing(description="One step")))


def say(tail: str, head: str = "Done.") -> Any:
    return answer(f"{head}\nARTIFACT note: n.md\n{tail}", session_id="s")


def full(repo: Path, spec: Any, *argv: str, task: str = "T-1") -> Any:
    code, out, err = cli(repo, None, "why", f"demo/{task}", "--full", *argv, catalog=Catalog(specs={"demo": spec}))
    assert code == 0, err
    return out


def statement_of(repo: Path, spec: Any, task: str = "T-1") -> dict[str, Any] | None:
    """The statement of the JSON form; the text form must hold the same words."""
    js = full(repo, spec, "--json", task=task)
    text = full(repo, spec, task=task)
    got = js.get("statement")
    if got is None:
        assert "statement (" not in text
        return None
    assert "statement (the step's own words)" in text
    lines = text.splitlines()
    at = next(i for i, ln in enumerate(lines) if ln.startswith("statement (the step's own words)"))
    head = lines[at]
    assert f"{got['unit']} attempt {got['attempt']}" in head
    if got.get("claimed_unit"):
        assert f"claims a fault of {got['claimed_unit']}" in head
    assert (got["text"] if got["text"] is not None else "not recorded") in "\n".join(lines[at + 1:at + 3])
    return dict(got)


# AC 4 of the task: the step's own statement, whole, with its unit and attempt
def test_sdf_ac6_a_blocked_line_gives_the_statement_whole_with_unit_and_attempt(repo: Path) -> None:
    # SDF-AC6, SDF-AC8: pause reason `blocked`
    spec = one_step()
    ex = standin("claude", steps=[say("BLOCKED: need the key", head="Tried " + "w" * 300)], judges=[judge(MET)])
    out = go(repo, ex, spec)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "blocked"
    got = statement_of(repo, spec)
    assert got is not None and got["source"] == "step" and got["unit"] == "w" and got["attempt"] == 1
    assert got["claimed_unit"] is None
    assert "w" * 300 in got["text"] and "BLOCKED: need the key" in got["text"]


def test_sdf_ac6_a_claim_on_a_unit_the_gate_lists_names_the_claimed_unit(repo: Path) -> None:
    # SDF-AC6, SDF-AC8: the claimant stops at the claim (the judge cannot decide it)
    claim = answer("The notes name no version\nUPSTREAM draft: notes.md names no version", session_id="s-claim")
    ex = standin("claude", steps=[DRAFT, claim], judges=[judge(), judge(verdict_block("UNVERIFIABLE"))])
    out = go(repo, ex)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "upstream"
    got = statement_of(repo, two_step())
    assert got is not None and got["unit"] == "review" and got["attempt"] == 1 and got["claimed_unit"] == "draft"
    assert "notes.md names no version" in got["text"]


def test_sdf_ac6_a_claim_on_an_unlisted_unit_names_the_claimed_unit_from_the_blocked_head(repo: Path) -> None:
    # SDF-AC6, SDF-AC8
    claim = answer("Wrong plan\nUPSTREAM plan: the plan names no phase", session_id="s-claim")
    ex = standin("claude", steps=[DRAFT, claim], judges=[judge(), judge()])
    out = go(repo, ex)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "blocked"
    got = statement_of(repo, two_step())
    assert got is not None and got["unit"] == "review" and got["claimed_unit"] == "plan"
    assert "the plan names no phase" in got["text"]


def test_sdf_ac6_a_thread_that_records_no_reply_gives_a_null_text_and_not_recorded(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # SDF-AC6, SDF-AC8: an older thread: the record holds no reply
    spec = one_step()
    ex = standin("claude", steps=[say("BLOCKED: need the key")], judges=[judge(MET)])
    assert go(repo, ex, spec).exit_code is ExitCode.PAUSED
    real = stop_document._snapshot

    def stripped(*a: Any, **k: Any) -> Any:
        snap = real(*a, **k)
        for rec in ((snap.values or {}).get("attempts") or {}).values():
            rec["text"] = ""
        return snap

    monkeypatch.setattr(stop_document, "_snapshot", stripped)
    got = statement_of(repo, spec)
    assert got is not None and got["text"] is None and got["unit"] == "w"


def test_sdf_ac6_a_thread_paused_at_a_failed_check_has_no_statement(repo: Path) -> None:
    # SDF-AC6: not a blocked or claimed stop
    paused_run(repo, "T-1")
    assert statement_of(repo, two_step()) is None


def test_sdf_ac12_a_later_attempt_with_no_blocked_line_leaves_no_statement(repo: Path) -> None:
    # SDF-AC12: attempt 1 ends blocked, a person retries, attempt 2 ends with none and fails its judge
    spec = one_step()
    ex = standin("claude", steps=[say("BLOCKED: need the key"), say("")],
                 judges=[judge(verdict_block("UNVERIFIABLE"))])
    assert go(repo, ex, spec).exit_code is ExitCode.PAUSED
    first = statement_of(repo, spec)
    assert first is not None and first["attempt"] == 1
    out = decide(repo, ex, "retry", PERSON, spec=spec, operator_reason="other")
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert statement_of(repo, spec) is None


def test_sdf_ac12_a_reply_over_8000_characters_is_the_stored_cut_on_one_line_and_scrubbed(repo: Path) -> None:
    # SDF-AC12: the stored text is the whole; two lines read on one line; a key planted in it is in no output
    spec = one_step()
    long = answer(f"{KEY}\n" + "x" * 9000 + "\nARTIFACT note: n.md\nBLOCKED: need the key", session_id="s")
    ex = standin("claude", steps=[long], judges=[judge(MET)])
    assert go(repo, ex, spec).exit_code is ExitCode.PAUSED
    got = statement_of(repo, spec)
    assert got is not None and len(got["text"]) == 8000 and got["text"].endswith("…")
    assert "\n" not in got["text"] and KEY not in got["text"] and KEY[:12] not in got["text"]
    text = full(repo, spec)
    assert KEY not in text and KEY[:12] not in text


def test_sdf_ac12_a_two_line_reply_reads_on_one_line(repo: Path) -> None:
    # SDF-AC12
    spec = one_step()
    ex = standin("claude", steps=[say("BLOCKED: need the key", head="First line\nSecond line")], judges=[judge(MET)])
    assert go(repo, ex, spec).exit_code is ExitCode.PAUSED
    got = statement_of(repo, spec)
    assert got is not None and "\n" not in got["text"] and "First line Second line" in got["text"]

