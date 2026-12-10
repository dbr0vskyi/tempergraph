"""The judge node counts the files a judge session opened, starts the one re-read on that count and writes the
record (JUO-B1 to JUO-B5, JUO-B8, JUO-B9; JUO-AC4, JUO-AC5, JUO-AC7, JUO-AC8; task j2b AC 1, AC 2, AC 3, AC 5)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import ScriptedCall, ScriptedExecutor, answer, standin

from .test_judge_block_place import block, row
from .test_judge_reread import CLEAN, request_kinds, two_blockers
from .test_run import DRAFT, REVIEW, go, judge, records


def search(n: int = 1) -> ScriptedCall:
    return ScriptedCall(name="Grep", ok=True, call_id=f"s{n}", capability="search", target="release")


def read(path: str, n: int = 1) -> ScriptedCall:
    return ScriptedCall(name="Read", ok=True, call_id=f"r{n}", capability="read", target=path)


def session(text: str, *calls: ScriptedCall) -> Any:
    return answer(text, session_id="j", calls=list(calls))


def put(repo: Path, *names: str) -> None:
    for name in names:
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{name}\n")


def partial(place: str = "notes.md", **kw: Any) -> dict[str, Any]:
    return row(1, "PARTIAL", place=place, fix="write it", **kw)


def writes(*names: str) -> Any:
    """A step that writes the files into the run's own workspace (the judge reads that one, not the checkout)."""
    def step(req: Any) -> Any:
        put(req.workdir, *names)
        return DRAFT

    return step


def drive(repo: Path, judges: list[Any], steps: int = 2) -> tuple[Any, ScriptedExecutor]:
    ex = standin("claude", steps=[writes("notes.md")] * steps + [REVIEW] * 2,
                 judges=[*judges, *[judge(CLEAN)] * 4])
    return go(repo, ex, two_blockers()), ex


def one(rows: list[dict[str, Any]], *calls: ScriptedCall) -> Any:
    return session(block([*rows, row(2, "MET")], confidence=0.8), *calls)


def judgement(repo: Path) -> dict[str, Any]:
    return [r for r in records(repo) if r["kind"] == "judgement"][0]


def test_juo_ac4_a_partial_blocker_with_no_mark_and_no_read_gets_one_reread_and_never_a_second(repo: Path) -> None:
    # JUO-AC4; task AC 1
    first = one([partial()], search())
    out, ex = drive(repo, [first, one([partial()], search(2))])
    assert request_kinds(ex)[:3] == ["step", "judge", "judge_reread"]
    assert request_kinds(ex).count("judge_reread") == 1
    assert out.exit_code is ExitCode.PAUSED


def test_juo_ac4_a_judge_that_read_the_cited_file_is_not_asked_again(repo: Path) -> None:
    # JUO-AC4; task AC 1
    _, ex = drive(repo, [one([partial()], read("notes.md"))])
    assert "judge_reread" not in request_kinds(ex)
    assert request_kinds(ex)[:3] == ["step", "judge", "retry"]


def test_juo_ac4_a_judge_that_read_another_changed_path_is_not_asked_again(repo: Path) -> None:
    # JUO-AC4; task AC 1
    step = writes("notes.md", "src/other.py")
    ex = standin("claude", steps=[step, step, REVIEW, REVIEW],
                 judges=[one([partial()], read("src/other.py")), *[judge(CLEAN)] * 4])
    go(repo, ex, two_blockers())
    assert "judge_reread" not in request_kinds(ex)
    assert request_kinds(ex)[:3] == ["step", "judge", "retry"]


@pytest.mark.parametrize("name", ["owner_unknown", "no_file", "no_calls"])
def test_juo_ac4_no_reread_for_an_owner_unknown_blocker_a_blocker_citing_no_file_or_a_session_with_no_count(
        repo: Path, name: str) -> None:
    # JUO-AC4; task AC 1
    if name == "owner_unknown":
        first: Any = one([partial(owner_unknown=True)], search())
    elif name == "no_file":
        first = one([partial("somewhere in the design")], search())
    else:
        first = judge(block([partial(), row(2, "MET")], confidence=0.8))
    _, ex = drive(repo, [first])
    assert "judge_reread" not in request_kinds(ex)


def test_juo_ac5_a_reread_that_still_rests_on_an_unopened_place_pauses_once_with_no_retry(repo: Path) -> None:
    # JUO-AC5; task AC 3, AC 5
    out, ex = drive(repo, [one([partial()], search()), one([partial()], search(2))])
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "unread_place"
    assert request_kinds(ex).count("judge") + request_kinds(ex).count("judge_reread") == 2
    assert "retry" not in request_kinds(ex) and request_kinds(ex).count("step") == 1


def test_juo_ac5_an_unmarked_unmet_blocker_citing_no_file_beside_a_marked_one_is_retried(repo: Path) -> None:
    # JUO-AC5; task AC 3, AC 5
    first = session(block([partial(unread=True), row(2, "UNMET", place="the design")], confidence=0.8), search())
    _, ex = drive(repo, [first])
    assert "judge_reread" not in request_kinds(ex) and "retry" in request_kinds(ex)


def test_juo_ac5_an_owner_unknown_only_blocker_pauses_with_no_place(repo: Path) -> None:
    # JUO-AC5; task AC 5
    out, ex = drive(repo, [one([partial(owner_unknown=True)], search())])
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "no_place"
    assert "retry" not in request_kinds(ex)


@pytest.mark.parametrize("status", ["UNMET"])
def test_juo_ac5_an_unmet_blocker_citing_an_unopened_file_is_reread_and_paused(repo: Path, status: str) -> None:
    # JUO-AC5; task AC 3, AC 5
    out, ex = drive(repo, [one([row(1, status, place="notes.md")], search()),
                           one([row(1, status, place="notes.md")], search(2))])
    assert out.payload["reason"] == "unread_place" and "retry" not in request_kinds(ex)


def test_juo_ac5_an_unverifiable_judgement_keeps_unresolved_gap(repo: Path) -> None:
    # JUO-AC5; task AC 5
    again = one([row(1, "UNVERIFIABLE", place="notes.md")], search(2))
    out, ex = drive(repo, [one([row(1, "UNVERIFIABLE", place="notes.md")], search()), again])
    assert out.payload["reason"] == "unresolved_gap" and "retry" not in request_kinds(ex)


def test_juo_ac5_an_unreadable_judgement_keeps_its_pause(repo: Path) -> None:
    # JUO-AC5; task AC 5
    out, ex = drive(repo, [judge("no block"), judge("still none")])
    assert out.exit_code is ExitCode.PAUSED and "retry" not in request_kinds(ex)
    assert out.payload["reason"] != "unread_place"


def test_juo_ac5_a_discarded_judgement_keeps_its_pause(repo: Path) -> None:
    # JUO-AC5; task AC 5
    outside = answer(block([partial(), row(2, "MET")], confidence=0.8), tools=("Read", "Write"), session_id="j",
                     calls=[search()])
    out, ex = drive(repo, [outside])
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] != "unread_place"
    assert "judge_reread" not in request_kinds(ex)


def test_juo_ac5_a_gap_only_judgement_and_a_pass_keep_their_verdicts(repo: Path) -> None:
    # JUO-AC5; task AC 5
    out, ex = drive(repo, [session(block([row(1, "MET"), row(2, "MET")], gap=True, confidence=0.8), search())])
    assert out.exit_code is not ExitCode.PAUSED and "judge_reread" not in request_kinds(ex)


def test_juo_ac5_a_passing_judge_keeps_its_verdict(repo: Path) -> None:
    # JUO-AC5; task AC 5
    out, ex = drive(repo, [judge(CLEAN)])
    assert out.exit_code is not ExitCode.PAUSED and "judge_reread" not in request_kinds(ex)


def test_juo_ac7_the_record_holds_the_counts_of_the_blocker_of_the_session(repo: Path) -> None:
    # JUO-AC7; task AC 2
    first = session(block([row(1, "PARTIAL", place="notes.md", fix="see README.md"),
                           row(2, "UNMET", place="the design")], confidence=0.8), read("README.md"))
    drive(repo, [first])
    assert judgement(repo)["cited"] == {"c-file": {"files": 2, "opened": 1}, "c-two": {"files": 0, "opened": 0}}


def test_juo_ac7_a_reread_leaves_the_counts_of_the_rereads_session(repo: Path) -> None:
    # JUO-AC7; task AC 2
    first = one([partial(unread=True)], search())
    second = session(block([row(1, "PARTIAL", place="notes.md", fix="see README.md"), row(2, "MET")],
                           confidence=0.8), read("README.md"))
    drive(repo, [first, second])
    assert judgement(repo)["cited"] == {"c-file": {"files": 2, "opened": 1}}


def test_juo_ac7_a_judge_with_no_count_leaves_no_cited_and_a_record_with_none_still_reads(repo: Path) -> None:
    # JUO-AC7; task AC 2
    drive(repo, [judge(block([partial(), row(2, "MET")], confidence=0.8))])
    rec = judgement(repo)
    assert "cited" not in rec and "reread_trigger" not in rec
    from tempergraph.observe import report as rep

    thread = rep.fold(records(repo))
    assert thread is not None
    json.dumps(records(repo))


def test_juo_ac8_the_reread_trigger_is_mark_count_or_both(repo: Path, tmp_path: Path) -> None:
    # JUO-AC8; task AC 2
    marked = one([partial(unread=True)], read("README.md"))  # the judge's mark; the session read a file it cites
    drive(repo, [marked, judge(CLEAN)])
    assert judgement(repo)["reread_trigger"] == "mark"


def test_juo_ac8_the_count_alone_starts_the_reread(repo: Path) -> None:
    # JUO-AC8; task AC 2
    drive(repo, [one([partial()], search()), judge(CLEAN)])
    assert judgement(repo)["reread_trigger"] == "count"


def test_juo_ac8_a_mark_on_one_blocker_and_the_count_on_another_give_both(repo: Path) -> None:
    # JUO-AC8; task AC 2
    first = session(block([row(1, "PARTIAL", place="the design", unread=True),
                           row(2, "PARTIAL", place="notes.md")], confidence=0.8), search())
    drive(repo, [first, judge(CLEAN)])
    assert judgement(repo)["reread_trigger"] == "both"


def test_juo_ac8_a_run_with_no_reread_leaves_no_trigger(repo: Path) -> None:
    # JUO-AC8; task AC 2
    drive(repo, [judge(CLEAN), judge(CLEAN)])
    assert all("reread_trigger" not in r for r in records(repo) if r["kind"] == "judgement")
