"""The pause of the reason `unread_place` carries the question and the files not opened, and no other pause does
(JUO-B6, JUO-B7, JUO-B9; JUO-AC6, JUO-AC9; task j2b AC 3, AC 2)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.executors.standins import standin
from tempergraph.improve import loop_report, report_fields, report_sets
from tempergraph.run import gate
from tempergraph.store.layout import state_root_path

from .test_judge_block_place import block, row
from .test_judge_reread import CLEAN, two_blockers
from .test_run import REVIEW, go, judge, records
from .test_unread_place_run import drive, one, partial, read, search, session, writes

QUESTION = "no retry was started: the judge did not open the places its grades rest on"
CANARY = "canary-zq9-file.md"


def both_unread(fix: str, *calls: Any) -> Any:
    """A judgement whose two failing blockers both carry the judge's mark: the first cites files, the second none."""
    return session(block([row(1, "PARTIAL", place="notes.md", fix=fix, unread=True), row(2, "PARTIAL", place="the design", unread=True)],
                         confidence=0.8), *calls)


def pause_of(repo: Path, fix: str, names: tuple[str, ...] = ()) -> dict[str, Any]:
    ex = standin("claude", steps=[writes("notes.md", *names)] * 2 + [REVIEW] * 2,
                 judges=[both_unread(fix, read("notes.md")), both_unread(fix, read("notes.md", 2)),
                         *[judge(CLEAN)] * 4])
    return go(repo, ex, two_blockers()).payload


def test_juo_ac6_the_pause_holds_the_question_and_the_files_not_opened(repo: Path) -> None:
    # JUO-AC6; task AC 3
    payload = pause_of(repo, f"see {CANARY} and notes.md", (CANARY,))
    assert payload["reason"] == "unread_place"
    assert payload["question"] == QUESTION
    entries = {e["criterion"]: e["files"] for e in payload["not_opened"]}
    assert entries == {"c-file": [CANARY], "c-two": []}  # notes.md was opened and is left out; no file, no files


def test_juo_ac6_a_mark_alone_from_sessions_with_no_count_still_lists_each_blocker_and_its_cited_files(
        repo: Path) -> None:
    # JUO-AC6 (JUO-B7); task AC 3: no recorded call, so no count and no `cited`; the cited files were not counted opened
    text = block([row(1, "PARTIAL", place="notes.md", fix=f"see {CANARY}", unread=True),
                  row(2, "PARTIAL", place="the design", unread=True)], confidence=0.8)
    ex = standin("claude", steps=[writes("notes.md", CANARY)] * 2 + [REVIEW] * 2,
                 judges=[judge(text), judge(text), *[judge(CLEAN)] * 4])
    payload = go(repo, ex, two_blockers()).payload
    assert payload["reason"] == "unread_place" and payload["question"] == QUESTION
    entries = {e["criterion"]: e["files"] for e in payload["not_opened"]}
    assert entries == {"c-file": ["notes.md", CANARY], "c-two": []}
    assert all("cited" not in r for r in records(repo) if r["kind"] == "judgement")


def test_juo_ac6_at_most_twenty_files_each_cut_to_two_hundred_characters(repo: Path) -> None:
    # JUO-AC6; task AC 3
    names = tuple(f"f{i:02d}.md" for i in range(25))
    payload = pause_of(repo, "see " + " ".join(names), names)
    files = payload["not_opened"][0]["files"]
    assert len(files) == 20 and files == list(names[:20])
    long = "x" * 205 + ".md"
    assert all(len(f) <= 200 for f in files)
    shown = gate._file_name(long)
    assert len(shown) == 200 and shown.endswith("…")


def test_juo_ac6_the_file_names_reach_no_pause_judgement_or_report_field(repo: Path) -> None:
    # JUO-AC6; task AC 3
    pause_of(repo, f"see {CANARY}", (CANARY,))
    for r in records(repo):
        if r["kind"] in ("pause", "judgement"):
            assert CANARY not in json.dumps(r) and "not_opened" not in r
    doc = loop_report.report(state_root_path(repo), ["demo"], None)
    assert CANARY not in json.dumps(doc) and "not_opened" not in json.dumps(doc)


def test_juo_ac6_a_no_place_pause_holds_neither_key(repo: Path) -> None:
    # JUO-AC6; task AC 3
    out, _ = drive(repo, [one([partial(owner_unknown=True)], search())])
    assert out.payload["reason"] == "no_place"
    assert "question" not in out.payload and "not_opened" not in out.payload


def test_juo_ac6_an_approval_holds_neither_key() -> None:
    # JUO-AC6; task AC 3
    spec = two_blockers()
    state = {"judgements": {"draft": {"not_opened": [{"criterion": "c-file", "files": ["a.md"]}]}}}
    for reason in ("approval", "no_place"):
        kind = "approval" if reason == "approval" else "escalation"
        p = gate.pause_payload(spec, "draft", kind, reason, state, "T-1")
        assert "question" not in p and "not_opened" not in p


def test_juo_ac9_the_report_shows_the_reason_and_the_words_of_reread_trigger_as_written() -> None:
    # JUO-AC9; task AC 2
    assert "unread_place" in report_sets.closed("reason")
    assert report_sets.closed("reread_trigger") == frozenset({"mark", "count", "both"})
    assert report_fields.admit("enum", "unread_place", allowed=report_sets.closed("reason")) == "unread_place"
    for word in ("mark", "count", "both"):
        assert report_fields.admit("enum", word, allowed=report_sets.closed("reread_trigger")) == word


def test_juo_ac9_a_run_paused_with_unread_place_records_a_reason_the_closed_list_holds(repo: Path) -> None:
    # JUO-AC9; task AC 2
    pause_of(repo, "see notes.md")
    reasons = {r.get("reason") for r in records(repo) if r["kind"] == "pause"}
    assert "unread_place" in reasons and reasons <= report_sets.closed("reason")
    triggers = {r["reread_trigger"] for r in records(repo) if r["kind"] == "judgement" and "reread_trigger" in r}
    assert triggers and triggers <= report_sets.closed("reread_trigger")
