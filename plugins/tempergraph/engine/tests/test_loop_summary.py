"""The loop's summary, in the loop log and beside what waits in `attention` (SIL-B22, CLI-B20, SIL-AC14, CLI-AC10)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.docs import append_jsonl
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import child, loop_summary
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.record import append_findings
from tempergraph.store.layout import run_dir, state_root_path

from .conftest import hash_tree
from .test_cli import cli
from .test_loop_child import outcome_ticket
from .test_reports import paused_run
from .test_review_repeat import build_code_run, kept_block, write_reviews
from .test_run import DRAFT, REVIEW, go, judge, registry, verdict_block
from .test_session_review import ticket

NOTE = "NOTE-TEXT"  # the note the fixture reviews keep in their local evidence


def summaries(root: Path, task: str) -> list[dict[str, Any]]:
    path = run_dir(root, "demo", task) / "loop.jsonl"
    rows = [json.loads(ln) for ln in path.read_text().splitlines()] if path.exists() else []
    return [r for r in rows if r["kind"] == "loop_summary"]


def write_summary(root: Path, task: str, ts: str, recorded: int, filed: int,
                  top: list[tuple[str, str, float]], review_failed: dict[str, int] | None = None) -> None:
    append_jsonl(run_dir(root, "demo", task) / "loop.jsonl", {
        "ts": ts, "kind": "loop_summary", "thread": f"demo/{task}", "recorded": recorded, "filed": filed,
        "top": [{"category": c, "unit": u, "confidence": f} for c, u, f in top],
        **({} if review_failed is None else {"review_failed": review_failed})})


def write_loop(root: Path, task: str, rows: list[dict[str, Any]]) -> None:
    for r in rows:
        append_jsonl(run_dir(root, "demo", task) / "loop.jsonl", {"ts": "2026-11-22T10:00:00Z", **r})


def finished_run(repo: Path, task: str) -> None:
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    assert go(repo, ex, task=task).exit_code is ExitCode.FINISHED


def test_a_summary_counts_findings_and_keeps_three_observations_by_confidence(tmp_path: Path) -> None:  # SIL-AC14, AC 1
    fake = [{"kind": "finding", "thread": "demo/S-1", "unit": "draft", "cause": f"check_fail:{n}", "class": "fault",
             "fingerprint": f"fp{n}", "side": "workflow"} for n in range(14)]
    append_findings(tmp_path, "demo", "S-1", "demo/S-1", fake)
    write_reviews(tmp_path, "S-1", [("a.1.step", [("tool_thrash", "kept")]), ("b.1.step", [("wasted_turns", "kept")]),
                                    ("c.1.step", [("prompt_misread", "kept")]), ("d.1.step", [("tool_thrash", "kept")]),
                                    ("e.1.step", [("tool_thrash", "kept"), ("judge_shallow", "unsupported")])])
    path = run_dir(tmp_path, "demo", "S-1") / "loop.jsonl"
    rows = [json.loads(ln) for ln in path.read_text().splitlines()]
    for r, conf in zip(rows, (0.7, 0.7, 0.55, 0.5, 0.45), strict=True):
        r["observations"] = [{**o, "confidence": conf if o["check"] == "kept" else 0.99} for o in r["observations"]]
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    s = loop_summary.build(tmp_path, "demo", "S-1", [])
    assert s["kind"] == "loop_summary" and s["recorded"] == 14 and s["filed"] == 0
    assert s["top"] == [{"category": "tool_thrash", "unit": "a", "confidence": 0.7},
                        {"category": "wasted_turns", "unit": "b", "confidence": 0.7},
                        {"category": "prompt_misread", "unit": "c", "confidence": 0.55}]
    assert NOTE not in json.dumps(s)


def test_filed_counts_the_issues_the_child_opened_or_commented_on(tmp_path: Path) -> None:  # SIL-AC14
    results = [{"op": "filed"}, {"op": "commented"}, {"op": "recorded"}, {"op": "would_file"}]
    assert loop_summary.build(tmp_path, "demo", "S-2", results)["filed"] == 2


def test_a_loop_with_nothing_to_report_writes_zero_counts(tmp_path: Path) -> None:  # SIL-AC14
    s = loop_summary.build(tmp_path, "demo", "S-3", [])
    assert (s["recorded"], s["filed"], s["top"]) == (0, 0, [])


def test_sil_ac64_a_summary_holds_the_capped_count_and_the_cap(tmp_path: Path) -> None:  # SIL-AC64
    results = [{"op": "filed"}, {"op": "capped"}, {"op": "capped"}, {"op": "recorded"}]
    s = loop_summary.build(tmp_path, "demo", "C-1", results, issue_cap=2)
    assert (s["capped"], s["issue_cap"], s["filed"]) == (2, 2, 1)
    s = loop_summary.build(tmp_path, "demo", "C-2", [{"op": "filed"}], issue_cap=2)
    assert (s["capped"], s["issue_cap"]) == (0, 2)
    s = loop_summary.build(tmp_path, "demo", "C-3", [{"op": "would_file"}, {"op": "would_file", "capped": True}],
                           issue_cap=0)
    assert (s["capped"], s["issue_cap"]) == (0, 0)
    # AC 3: no cap is the word none; no argument holds no key
    s = loop_summary.build(tmp_path, "demo", "C-4", [{"op": "filed"}], issue_cap="none")
    assert (s["capped"], s["issue_cap"]) == (0, "none")
    assert "issue_cap" not in loop_summary.build(tmp_path, "demo", "C-5", [{"op": "filed"}])


def rec(reason: str | None) -> dict[str, Any]:
    return {"op": "recorded", **({} if reason is None else {"reason": reason})}


def test_sil_ac65_a_summary_counts_the_findings_held_back_by_reason(tmp_path: Path) -> None:  # SIL-AC65
    held = [rec("below_count"), rec("designed"), rec("no_failing_thing"), rec("no_failing_thing"), rec("polish"),
            rec("undecided"), rec("undecided"), rec("local")]
    want = {"below_count": 1, "designed": 1, "no_failing_thing": 2, "polish": 1, "undecided": 2, "local": 1}
    assert loop_summary.build(tmp_path, "demo", "H-1", [*held, {"op": "filed"}])["held_back"] == want
    assert loop_summary.build(tmp_path, "demo", "H-1", [*held, {"op": "would_file"}])["held_back"] == want  # dry run


def test_sil_ac65_a_child_held_by_autonomy_record_counts_every_finding(tmp_path: Path) -> None:  # SIL-AC65
    results = [rec("autonomy_record") for _ in range(3)]
    assert loop_summary.build(tmp_path, "demo", "H-2", results)["held_back"] == {"autonomy_record": 3}


def test_sil_ac65_no_recorded_result_gives_an_empty_count_and_no_reason_counts_as_unknown(tmp_path: Path) -> None:  # SIL-AC65
    assert loop_summary.build(tmp_path, "demo", "H-3", [{"op": "filed"}, {"op": "capped"}])["held_back"] == {}
    assert loop_summary.build(tmp_path, "demo", "H-3", [rec(None)])["held_back"] == {"unknown": 1}


def test_sil_ac65_the_child_writes_held_back_in_its_summary(tmp_path: Path) -> None:  # SIL-AC65
    from tempergraph.improve import record

    from .test_loop_child import friction_ticket

    root = tmp_path / ".tempergraph"
    for n in (1, 2):  # two earlier runs of the same finding, each with its own request
        friction_ticket(root, n)
    ticket_3 = friction_ticket(root, 3, causes=("slow_step", "input", "wasted_step", "check_fail:draft"))
    path = record.findings_path(root, "demo", "F-3")
    doc = json.loads(path.read_text())
    for f in doc["findings"]:
        if f["cause"] == "slow_step":
            del f["failed"]  # the count is met and it names no failing thing
        if f["cause"] == "input":
            f["class"] = "designed"
        if f["cause"] == "check_fail:draft":
            f["repeat_class"], f["signals"] = "polish", {"repaired": 1}
    path.write_text(json.dumps(doc))
    sure = record.fingerprint("workflow", "demo", "slow_step", "draft")

    def judged(req: Any) -> Any:  # confident about the slow step only; the others are below the filing floor
        fps = [ln.split("`")[1] for ln in req.prompt.splitlines() if ln.startswith("- `") and "cause" in ln]
        rows = [{"fingerprint": fp, "attributed": True, "confidence": 0.9 if fp == sure else 0.5} for fp in fps]
        return answer("```json\n" + json.dumps({"findings": rows}) + "\n```", session_id="loop")

    reg = registry(standin("claude", judges=[judged]))
    child.process(ticket_3, reg, MemoryCodeHost())
    (s,) = summaries(root, "F-3")
    assert s["filed"] == 0 and s["recorded"] == 4
    assert s["held_back"] == {"no_failing_thing": 1, "designed": 1, "below_count": 1, "polish": 1}


def failed(key: str | None, cls: str | None) -> dict[str, Any]:
    return {"kind": "review_failed", **({} if key is None else {"session_key": key}),
            **({} if cls is None else {"error_class": cls})}


def test_sil_ac16_a_summary_counts_the_failed_reviews_by_class(tmp_path: Path) -> None:  # SIL-AC16 (SIL-B24)
    write_loop(tmp_path, "F-1", [failed("a.1.step", "usage_limit"), failed("b.1.step", "usage_limit"),
                                 failed("c.1.step", "unparsed")])
    assert loop_summary.build(tmp_path, "demo", "F-1", [])["review_failed"] == {"usage_limit": 2, "unparsed": 1}


def test_sil_ac16_a_child_with_no_failed_review_has_an_empty_count(tmp_path: Path) -> None:  # SIL-AC16
    assert loop_summary.build(tmp_path, "demo", "F-2", [])["review_failed"] == {}
    write_loop(tmp_path, "F-2", [{"kind": "review_done", "session_key": "a.1.step"}])
    assert loop_summary.build(tmp_path, "demo", "F-2", [])["review_failed"] == {}


def test_sil_ac16_a_review_that_ended_done_on_its_retry_is_not_counted(tmp_path: Path) -> None:  # SIL-AC16
    write_loop(tmp_path, "F-3", [failed("a.1.step", "usage_limit"), failed("b.1.step", "usage_limit"),
                                 {"kind": "review_done", "session_key": "a.1.step", "retry": True},
                                 {**failed("b.1.step", "timed_out"), "retry": True}])  # a second failure: the latest class
    assert loop_summary.build(tmp_path, "demo", "F-3", [])["review_failed"] == {"timed_out": 1}


def test_sil_ac16_a_failed_review_naming_no_session_counts_as_one_error(tmp_path: Path) -> None:  # SIL-AC16
    write_loop(tmp_path, "F-4", [{"kind": "review_failed", "error": "RuntimeError"}, failed(None, None),
                                 failed("a.1.step", None)])
    assert loop_summary.build(tmp_path, "demo", "F-4", [])["review_failed"] == {"error": 3}


def test_cli_ac11_a_loop_that_read_nothing_is_shown_with_its_failed_reviews(repo: Path) -> None:  # CLI-AC11
    finished_run(repo, "A-6")
    root = state_root_path(repo)
    write_summary(root, "A-6", "2026-11-22T10:00:00Z", 0, 0, [], {"usage_limit": 16})
    before = hash_tree(root)
    code, doc, _ = cli(repo, None, "attention", "--json")
    assert code == 0 and doc["items"] == [] and hash_tree(root) == before
    (entry,) = doc["loop"]
    assert entry["thread"] == "demo/A-6" and entry["recorded"] == 0 and entry["top"] == []
    assert entry["review_failed"] == {"usage_limit": 16}
    text = cli(repo, None, "attention")[1]
    assert "Nothing is waiting" not in text and "usage_limit 16" in text
    assert "tempergraph improve review show demo/A-6" in text


def test_cli_ac11_a_summary_with_no_failed_review_shows_nothing(repo: Path) -> None:  # CLI-AC11, CLI-AC10
    finished_run(repo, "A-7")
    write_summary(state_root_path(repo), "A-7", "2026-11-22T10:00:00Z", 0, 0, [], {})
    assert cli(repo, None, "attention", "--json")[1]["loop"] == []
    finished_run(repo, "A-8")  # an older record has no `review_failed` key at all
    write_summary(state_root_path(repo), "A-8", "2026-11-22T11:00:00Z", 0, 0, [])
    code, doc, _ = cli(repo, None, "attention", "--json")
    assert code == 0 and doc["loop"] == [] and "Nothing is waiting" in cli(repo, None, "attention")[1]


def test_cli_ac11_the_summary_of_a_finding_carries_an_empty_failed_count(repo: Path) -> None:  # CLI-AC10
    finished_run(repo, "A-9")
    write_summary(state_root_path(repo), "A-9", "2026-11-22T10:00:00Z", 2, 0, [])
    (entry,) = cli(repo, None, "attention", "--json")[1]["loop"]
    assert entry["review_failed"] == {}


def test_the_child_writes_one_summary_per_ticket(tmp_path: Path) -> None:  # SIL-AC14
    root = tmp_path / ".tempergraph"
    host = MemoryCodeHost()
    reg = registry(standin("claude"))
    child.process(outcome_ticket(root, 1, calibrated=False), reg, host)
    (s,) = summaries(root, "O-1")
    assert s["thread"] == "demo/O-1" and s["recorded"] == 1 and s["filed"] == 0 and s["top"] == []
    child.process(outcome_ticket(root, 2, calibrated=True), reg, host)
    child.process(outcome_ticket(root, 3, calibrated=True), reg, host)  # the third run meets the pattern: filed
    (s3,) = summaries(root, "O-3")
    assert s3["recorded"] == 1 and s3["filed"] == 1 and len(host.issues) == 1


def test_a_review_leaves_its_finding_and_top_observations_in_the_summary(tmp_path: Path) -> None:  # SIL-AC14
    build_code_run(tmp_path, "S-4")
    t = {**ticket(tmp_path, "S-4"), "thread": "demo/S-4", "ticket_id": "t1", "fingerprints": [], "units": {},
         "lenses": {"friction": False, "outcome": False}, "dry_run": False, "issue_repository": "team/notes"}
    child.process(t, registry(standin("claude", judges=[kept_block()] * 3)), MemoryCodeHost())
    (s,) = summaries(tmp_path, "S-4")
    # the `review_repeat` finding is recorded; one run saw it, so it is held and counted by its reason (SRV-B28, HLF-B6)
    assert s["recorded"] == 1 and s["filed"] == 0 and s["held_back"] == {"one_run": 1}
    assert [(o["category"], o["unit"]) for o in s["top"]] == [("prompt_misread", "code")] * 3
    assert all(set(o) == {"category", "unit", "confidence"} for o in s["top"])  # no note text


def test_attention_shows_the_newest_summary_of_each_workflow_beside_the_items(repo: Path) -> None:  # CLI-AC10
    finished_run(repo, "A-1")
    root = state_root_path(repo)
    write_summary(root, "A-1", "2026-11-22T10:00:00Z", 3, 0, [("tool_thrash", "draft", 0.7), ("wasted_turns", "review", 0.6)])
    before = hash_tree(root)
    code, doc, _ = cli(repo, None, "attention", "--json")
    assert code == 0 and hash_tree(root) == before  # it creates nothing
    assert doc["items"] == []  # a summary is never an item waiting on a person
    (entry,) = doc["loop"]
    assert (entry["workflow"], entry["thread"], entry["recorded"], entry["filed"]) == ("demo", "demo/A-1", 3, 0)
    assert entry["top"] == [{"category": "tool_thrash", "unit": "draft", "confidence": 0.7},
                            {"category": "wasted_turns", "unit": "review", "confidence": 0.6}]
    assert entry["command"] == "tempergraph improve review show demo/A-1"
    code, text, _ = cli(repo, None, "attention")
    assert code == 0 and "Nothing is waiting" not in text
    assert "3 recorded" in text and "0 filed" in text and "tool_thrash" in text
    assert "tempergraph improve review show demo/A-1" in text and hash_tree(root) == before


def test_attention_shows_only_the_later_thread_of_a_workflow(repo: Path) -> None:  # CLI-AC10
    finished_run(repo, "A-2")
    finished_run(repo, "A-3")
    root = state_root_path(repo)
    write_summary(root, "A-2", "2026-11-22T10:00:00Z", 1, 0, [("tool_thrash", "draft", 0.7)])
    write_summary(root, "A-3", "2026-11-22T11:00:00Z", 2, 1, [("wasted_turns", "draft", 0.6)])
    doc = cli(repo, None, "attention", "--json")[1]
    assert [e["thread"] for e in doc["loop"]] == ["demo/A-3"]


def test_a_summary_with_nothing_in_it_shows_nothing(repo: Path) -> None:  # CLI-AC10
    finished_run(repo, "A-4")
    write_summary(state_root_path(repo), "A-4", "2026-11-22T10:00:00Z", 0, 0, [])
    code, doc, _ = cli(repo, None, "attention", "--json")
    assert code == 0 and doc["loop"] == [] and doc["items"] == []
    assert "Nothing is waiting" in cli(repo, None, "attention")[1]


def scripted_exit(root: Path, monkeypatch: Any, own: str = "acme/self", reopen: bool = False) -> dict[str, Any]:
    """A child that opens one issue, comments on one and keeps a create for the cap, while one entry already waits
    (and, with `reopen`, an entry that reopens an issue, which is no report)."""
    from datetime import UTC, datetime

    from tempergraph.improve.filing import Outbox

    reg = registry(standin("claude"))
    host = MemoryCodeHost()
    child.process(outcome_ticket(root, 1, calibrated=True), reg, host)
    child.process(outcome_ticket(root, 2, calibrated=True), reg, host)
    now = datetime.now(UTC).isoformat()
    Outbox.at(root).add({"op": "comment", "repo": "team/notes", "number": 9, "body": "b", "fingerprint": "old",
                         "queued_at": now})
    if reopen:
        Outbox.at(root).add({"op": "reopen", "repo": "team/notes", "number": 12, "queued_at": now})

    def fake(decisions: Any, host: Any, box: Any, **kw: Any) -> list[dict[str, Any]]:
        fp = decisions[0].candidate.finding["fingerprint"]
        box.add({"op": "create", "repo": "team/notes", "title": "t", "body": "b", "fingerprint": "capfp",
                 "queued_at": now, "capped": True})
        return [{"op": "filed", "repo": "team/notes", "url": "https://example.test/team/notes/issues/5",
                 "fingerprint": fp},
                {"op": "commented", "repo": "team/notes", "number": 2,
                 "url": "https://example.test/team/notes/issues/2", "fingerprint": "other"},
                {"op": "capped", "repo": "team/notes", "fingerprint": "capfp"}]

    monkeypatch.setattr(child.filing, "file", fake)
    child.process({**outcome_ticket(root, 3, calibrated=True), "own_repository": own}, reg, host)
    (s,) = summaries(root, "O-3")
    return s


def test_sil_ac66_a_summary_names_what_was_sent_and_counts_waiting_and_withheld(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC66 (AC 3)
    root = tmp_path / ".tempergraph"
    s = scripted_exit(root, monkeypatch)
    assert s["sent"] == [
        {"kind": "new issue", "repo": "team/notes", "number": 5, "url": "https://example.test/team/notes/issues/5"},
        {"kind": "comment", "repo": "team/notes", "number": 2, "url": "https://example.test/team/notes/issues/2"}]
    assert s["waiting"] == 2 and s["withheld"] == 0 and s["filed"] == 2


def test_sil_ac66_waiting_counts_reports_and_not_the_entries_that_reopen_an_issue(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC66 (AC 3)
    s = scripted_exit(tmp_path / ".tempergraph", monkeypatch, reopen=True)
    assert s["waiting"] == 2


def test_sil_ac66_a_dry_run_counts_each_withheld_report_once_and_a_quiet_child_sends_nothing(
        tmp_path: Path) -> None:  # SIL-AC66
    root = tmp_path / ".tempergraph"
    reg = registry(standin("claude"))
    child.process(outcome_ticket(root, 1, calibrated=True), reg, MemoryCodeHost())
    child.process(outcome_ticket(root, 2, calibrated=True), reg, MemoryCodeHost())
    child.process({**outcome_ticket(root, 3, calibrated=True), "dry_run": True}, reg, MemoryCodeHost())
    s = summaries(root, "O-3")[0]
    assert s["withheld"] == 1 and s["sent"] == [] and s["waiting"] == 0
    q = summaries(root, "O-1")[0]
    assert (q["sent"], q["waiting"], q["withheld"]) == ([], 0, 0)


def test_sil_ac66_status_detail_shows_the_three_in_its_loop_block(repo: Path) -> None:  # SIL-AC66
    finished_run(repo, "D-1")
    append_jsonl(run_dir(state_root_path(repo), "demo", "D-1") / "loop.jsonl", {
        "ts": "2026-11-22T10:00:00Z", "kind": "loop_summary", "thread": "demo/D-1", "recorded": 1, "filed": 1,
        "top": [], "review_failed": {}, "sent": [{"kind": "comment", "repo": "a/b", "number": 3, "url": "u"}],
        "waiting": 2, "withheld": 1})
    code, doc, _ = cli(repo, None, "status", "demo/D-1", "--detail", "--json")
    assert code == 0 and doc["loop"]["sent"][0]["number"] == 3
    assert (doc["loop"]["waiting"], doc["loop"]["withheld"]) == (2, 1)


def test_sil_ac72_attention_names_each_sent_report_the_counts_and_the_notice(repo: Path) -> None:  # SIL-AC72 (AC 1, 3)
    from tempergraph.improve import reports

    finished_run(repo, "N-1")
    root = state_root_path(repo)
    text_notice = reports.notice(["acme/notes"])
    append_jsonl(run_dir(root, "demo", "N-1") / "loop.jsonl", {
        "ts": "2026-11-22T10:00:00Z", "kind": "loop_summary", "thread": "demo/N-1", "recorded": 0, "filed": 2,
        "top": [], "review_failed": {}, "waiting": 1, "withheld": 0, "notice": text_notice,
        "sent": [{"kind": "new issue", "repo": "acme/notes", "number": 5, "url": "https://x.test/acme/notes/issues/5"},
                 {"kind": "comment", "repo": "acme/notes", "number": 2, "url": "https://x.test/acme/notes/issues/2"}]})
    before = hash_tree(root)
    code, doc, _ = cli(repo, None, "attention", "--json")
    (entry,) = doc["loop"]
    assert [x["number"] for x in entry["sent"]] == [5, 2] and entry["waiting"] == 1 and entry["withheld"] == 0
    assert entry["notice"] == text_notice
    text = cli(repo, None, "attention")[1]
    assert "https://x.test/acme/notes/issues/5" in text and "https://x.test/acme/notes/issues/2" in text
    assert "1 waiting" in text and "0 withheld" in text and "improve reports" in text
    assert hash_tree(root) == before
    finished_run(repo, "N-2")  # nothing to report: still no entry
    write_summary(root, "N-2", "2026-11-22T11:00:00Z", 0, 0, [])
    assert cli(repo, None, "attention", "--json")[1]["loop"] == []  # the newest summary holds nothing


def inline_exit(repo: Path, monkeypatch: pytest.MonkeyPatch, task: str, summary: dict[str, Any] | None,
                before: dict[str, Any] | None = None, verb: str = "run", mode: str = "inline") -> tuple[int, Any, str]:
    """The final exit of `run`, `resume` or `rerun` (`verb`) whose loop child ends before the command does
    (`TEMPERGRAPH_LOOP=inline`); the child is a stand-in that writes `summary` for the thread, and `before` is a
    summary of an earlier exit of that thread. `mode` is the loop mode of the command under test."""
    from tempergraph.store.layout import now_iso

    root = state_root_path(repo)
    thread = f"{task}~r1" if verb == "rerun" else task
    log = run_dir(root, "demo", thread) / "loop.jsonl"
    if before is not None:
        append_jsonl(log, {"kind": "loop_summary", "thread": f"demo/{thread}", **before})

    def drain(**_: Any) -> list[Any]:
        if summary is not None:
            append_jsonl(log, {"ts": now_iso(), "kind": "loop_summary", "thread": f"demo/{thread}", **summary})
        return []

    monkeypatch.setattr(child, "hand_off", lambda *a, **k: Path("ticket"))  # a ticket was written
    monkeypatch.setattr(child, "drain", drain)
    monkeypatch.setattr(child, "launch", lambda *a, **k: None, raising=False)  # a detached child is never started
    if verb == "run":
        monkeypatch.setenv("TEMPERGRAPH_LOOP", mode)
        ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
        return cli(repo, ex, "run", "demo", "notes", "--task-id", task, "--json")
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "off")  # the first run hands nothing to the loop
    if verb == "resume":
        first = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE", "MET"))])
        assert go(repo, first, task=task).exit_code is ExitCode.PAUSED
        monkeypatch.setenv("TEMPERGRAPH_LOOP", mode)
        ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
        return cli(repo, ex, "resume", "demo", task, "--decision", "retry", "--json")
    base = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    assert go(repo, base, task=task).exit_code is ExitCode.FINISHED
    monkeypatch.setenv("TEMPERGRAPH_LOOP", mode)
    ex = standin("claude", steps=[REVIEW], judges=[judge()])
    return cli(repo, ex, "rerun", "demo", task, "--from", "review", "--task-id", thread, "--json")


VERBS = ("run", "resume", "rerun")


@pytest.mark.parametrize("verb", VERBS)
def test_sil_ac73_a_final_exit_whose_child_ended_names_what_it_sent_and_the_counts(
        repo: Path, monkeypatch: pytest.MonkeyPatch, verb: str) -> None:  # SIL-AC73 (AC 3)
    from tempergraph.improve import reports

    sent = [{"kind": "new issue", "repo": "acme/notes", "number": 5, "url": "https://x.test/acme/notes/issues/5"},
            {"kind": "comment", "repo": "acme/notes", "number": 2, "url": "https://x.test/acme/notes/issues/2"}]
    text = reports.notice(["acme/notes"])
    code, doc, err = inline_exit(repo, monkeypatch, "X-1", {"recorded": 0, "filed": 2, "top": [], "review_failed": {},
                                                            "sent": sent, "waiting": 1, "withheld": 0, "notice": text},
                                 verb=verb)
    assert code == 0, err
    for x in sent:
        assert reports.report_line({**x, "state": "sent"}) in err
    assert "1 waiting, 0 withheld" in err and text in err
    assert doc["loop"] == {"sent": sent, "waiting": 1, "withheld": 0, "notice": text}


@pytest.mark.parametrize("verb", VERBS)
def test_sil_ac74_a_final_exit_shows_no_report_of_an_earlier_exit_or_of_a_quiet_child(
        repo: Path, monkeypatch: pytest.MonkeyPatch, verb: str) -> None:  # SIL-AC74 (AC 3)
    old = {"ts": "2026-01-01T00:00:00Z", "recorded": 0, "filed": 1, "top": [], "review_failed": {},
           "sent": [{"kind": "comment", "repo": "a/b", "number": 3, "url": "https://x.test/a/b/issues/3"}],
           "waiting": 4, "withheld": 3}
    code, doc, err = inline_exit(repo, monkeypatch, "X-2", None, before=old, verb=verb)  # the child wrote none now
    assert code == 0 and "loop" not in doc and "https://x.test/a/b/issues/3" not in err and "waiting" not in err
    code, doc, err = inline_exit(repo, monkeypatch, "X-3", {"recorded": 0, "filed": 0, "top": [], "review_failed": {},
                                                            "sent": [], "waiting": 0, "withheld": 0}, verb=verb)
    assert code == 0 and "loop" not in doc and "waiting" not in err


def test_sil_ac74_a_command_in_the_default_mode_names_no_report_and_the_reads_show_them_later(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC74 (AC 3)
    from tempergraph.improve import reports

    sent = [{"kind": "new issue", "repo": "acme/notes", "number": 5, "url": "https://x.test/acme/notes/issues/5"}]
    monkeypatch.delenv("TEMPERGRAPH_LOOP", raising=False)
    monkeypatch.setattr(child, "hand_off", lambda *a, **k: Path("ticket"))
    monkeypatch.setattr(child, "launch", lambda *a, **k: None, raising=False)  # the child starts after the print
    monkeypatch.setattr(child, "drain", lambda **_: [])
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    code, doc, err = cli(repo, ex, "run", "demo", "notes", "--task-id", "D-1", "--json")
    assert code == 0 and "sent" not in (doc.get("loop") or {}) and "waiting" not in err and "x.test" not in err
    append_jsonl(run_dir(state_root_path(repo), "demo", "D-1") / "loop.jsonl", {
        "ts": "2999-01-01T00:00:00Z", "kind": "loop_summary", "thread": "demo/D-1", "recorded": 0, "filed": 1,
        "top": [], "review_failed": {}, "sent": sent, "waiting": 0, "withheld": 0})
    assert "https://x.test/acme/notes/issues/5" in cli(repo, None, "attention")[1]
    detail = cli(repo, None, "status", "demo/D-1", "--detail", "--json")[1]
    assert detail["loop"]["sent"][0]["number"] == 5
    assert reports.report_line({**sent[0], "state": "sent"}) in cli(repo, None, "attention")[1]


def test_the_items_of_paused_threads_are_unchanged_beside_a_summary(repo: Path) -> None:  # CLI-AC10
    paused_run(repo, "A-5")
    write_summary(state_root_path(repo), "A-5", "2026-11-22T10:00:00Z", 1, 0, [])
    doc = cli(repo, None, "attention", "--json")[1]
    assert [i["thread_id"] for i in doc["items"]] == ["demo/A-5"] and "recorded" not in doc["items"][0]
    assert [e["thread"] for e in doc["loop"]] == ["demo/A-5"]
    text = cli(repo, None, "attention")[1]
    assert text.index("tempergraph resume demo A-5") < text.index("tempergraph improve review show demo/A-5")


def test_lrf_ac8_a_summary_counts_the_reports_withheld_for_an_undeclared_field(tmp_path: Path) -> None:  # LRF-AC8
    results = [{"op": "undeclared_field", "field": "x", "section": "summary", "fingerprint": "ab"},
               {"op": "undeclared_field", "field": "y", "section": "run", "fingerprint": "cd"},
               {"op": "muted", "fingerprint": "ef"}]
    s = loop_summary.build(tmp_path, "demo", "U-1", results, withheld=3)
    assert s["undeclared_field"] == 2 and s["withheld"] == 3
    assert "undeclared_field" not in loop_summary.build(tmp_path, "demo", "U-1", [{"op": "muted"}], withheld=1)
    assert "undeclared_field" not in loop_summary.build(tmp_path, "demo", "U-1", [])


def test_lrf_ac8_a_report_withheld_for_a_refused_value_counts_in_withheld_and_has_no_member(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # LRF-AC8
    results = [{"op": "refused_value", "field": "x", "section": "summary", "fingerprint": "ab"},
               {"op": "refused_value", "field": "y", "section": "run", "fingerprint": "cd"}]
    s = loop_summary.build(tmp_path, "demo", "U-1", results, withheld=2)
    assert s["withheld"] == 2 and "refused_value" not in s and "undeclared_field" not in s

    from tempergraph.improve import filing

    from .test_cause_bindings_run import run_one

    real = filing.body

    def refusing(*args: Any, collector: Any = None, **kw: Any) -> str:
        out = real(*args, collector=collector, **kw)
        if collector is not None:
            collector.emit("run log", "record_kind", "two words")
        return out

    monkeypatch.setattr(filing, "body", refusing)
    results, root = run_one(tmp_path, monkeypatch, MemoryCodeHost(), causes=("slow_step",))
    assert [r["op"] for r in results] == ["refused_value"]
    (child,) = summaries(root, "F-1")
    assert child["withheld"] == 1 and "refused_value" not in child and "undeclared_field" not in child


def test_lrf_ac8_the_child_writes_the_undeclared_count_and_the_withheld_total(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # LRF-AC8
    from tempergraph.improve import report_fields

    from .test_cause_bindings_run import run_one
    from .test_cause_bindings_run import seed as seed_cause

    monkeypatch.delitem(report_fields.FIELDS, ("summary", "lens"))
    host = MemoryCodeHost()
    seed_cause(host, [], closed_days_ago=1, reason="not_planned", cause="slow_step")  # muted
    results, root = run_one(tmp_path, monkeypatch, host, causes=("slow_step", "wasted_step", "retry_burst"))
    assert sorted(r["op"] for r in results) == ["muted", "undeclared_field", "undeclared_field"]
    (s,) = summaries(root, "F-1")
    assert s["undeclared_field"] == 2 and s["withheld"] == 3
