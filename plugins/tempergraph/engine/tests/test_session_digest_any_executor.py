"""The session digest and the review plans read a session on any executor that streams events (SRV-B65 to SRV-B68,
SRV-AC67 to SRV-AC70; task rd1).

A session directory is built the way the run writes it: `raw.jsonl` holds the executor's own lines, `activity.jsonl`
the rows `{"t", "n", "ev", ...data}` of the events the executor's parser mapped from them. The antigravity lines are the
recorded stream of `fixtures/agy/observed/s02-read-file.jsonl`, and the journal rows are what the executor's own
parser gives for them.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.executors import antigravity
from tempergraph.executors.standins import standin
from tempergraph.improve import digest, review
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import two_step
from .test_run import DRAFT, REVIEW, go, judge
from .test_session_review import bash, rec, session

AGY = Path(__file__).resolve().parent / "fixtures" / "agy" / "observed" / "s02-read-file.jsonl"
JOURNALED = ("text", "tool_started", "tool_finished")


def _write(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def agy_lines() -> list[str]:
    return [ln for ln in AGY.read_text(encoding="utf-8").splitlines() if ln.startswith("{")]  # not the `EXIT=` line


def agy_session(root: Path, name: str) -> Path:
    """A session on the antigravity executor: its recorded raw lines and the journal rows its parser maps from them."""
    sdir = root / name
    sdir.mkdir(parents=True)
    lines = agy_lines()
    (sdir / "raw.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    rows: list[dict[str, Any]] = []
    for ln in lines:
        for ev in antigravity.parse_line(ln.encode()):
            if ev.kind in JOURNALED:
                rows.append({"t": float(len(rows)), "n": len(rows) + 1, "ev": ev.kind, **dict(ev.data)})
    _write(sdir / "activity.jsonl", rows)
    return sdir


def other_session(root: Path, name: str, raw: list[dict[str, Any]], journal: list[dict[str, Any]]) -> Path:
    sdir = root / name
    sdir.mkdir(parents=True)
    _write(sdir / "raw.jsonl", raw)
    _write(sdir / "activity.jsonl", journal)
    return sdir


def calls_of(tool: str, n: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for i in range(n):
        rows += [{"ev": "tool_started", "call_id": f"k{i}", "name": tool, "capability": "read", "t": float(i)},
                 {"ev": "tool_finished", "call_id": f"k{i}", "ok": True, "duration_s": 0.1}]
    return rows


# -- SRV-B65: the digest of a session on any executor that streams events -----------------------------------------


def test_srv_ac67_a_digest_reads_turns_and_calls_from_the_journal_when_the_raw_stream_gives_none(tmp_path: Path
                                                                                              ) -> None:  # SRV-AC67, AC 1, AC 5
    d = digest.build(agy_session(tmp_path, "a.1.step"), rec("a.1.step", executor="antigravity"))
    assert d["capture"] == "full" and d["turns"] >= 1 and d["executor"] == "antigravity"
    (started,) = [ev.data["name"] for ln in agy_lines() for ev in antigravity.parse_line(ln.encode())
                  if ev.kind == "tool_started"]  # the name the executor's parser gives the recorded call
    assert set(d["tools"]) == {started} and d["tools"][started]["calls"] == 1 and d["tools"][started]["failures"] == 0

    odd = other_session(tmp_path, "b.1.step", [{"type": "assistant", "message": "x"}, {"hello": "world"}, {"event": "z"}],
                        [{"ev": "text", "last_line": "hi", "t": 0.0}, *calls_of("Grep", 2)])
    d = digest.build(odd, rec("b.1.step", executor="b"))
    assert d["tools"]["Grep"]["calls"] == 2 and d["turns"] >= 1 and d["capture"] == "full"

    empty = other_session(tmp_path, "c.1.step", [{"event": "init"}, {"event": "result"}], [{"ev": "session_started"}])
    d = digest.build(empty, rec("c.1.step", executor="b"))
    assert d["turns"] == 0 and d["tools"] == {} and d["capture"] == "full"


def test_srv_ac67_and_ac1_a_stream_that_gives_turns_is_read_as_before(tmp_path: Path) -> None:  # SRV-AC67, SRV-AC1, AC 1, AC 5
    both = session(tmp_path, "D-1", "draft.1.step", [bash("make")], texts=("one", "two"))  # raw: 3 turns
    d = digest.build(both, rec("draft.1.step"))
    assert d["turns"] == 3 and d["capture"] == "full"
    bare = session(tmp_path, "D-2", "draft.1.step", [bash("make")], texts=("one", "two"))
    journal = [json.loads(ln) for ln in (bare / "activity.jsonl").read_text().splitlines()]
    _write(bare / "activity.jsonl", [r for r in journal if r["ev"] != "text"])  # the journal's text events removed
    same = digest.build(bare, rec("draft.1.step"))
    assert same["turns"] == 3 and same["capture"] == "full"
    assert (same["tools"], same["repeats"], same["end"]) == (d["tools"], d["repeats"], d["end"])
    three = session(tmp_path, "D-3", "draft.1.step", [], texts=("a", "b", "c"))
    _write(three / "activity.jsonl", [{"ev": "text", "last_line": "a", "t": 0.0}, {"ev": "text", "last_line": "b", "t": 1.0}])
    assert digest.build(three, rec("draft.1.step"))["turns"] == 3  # the journal's two text events are not counted


# -- SRV-B13, SRV-B65: a full plan names such a session --------------------------------------------------------------


def test_srv_ac68_a_full_plan_lists_a_session_read_from_its_journal(tmp_path: Path) -> None:  # SRV-AC68, AC 2, AC 5
    turns_raw = session(tmp_path, "P-1", "x.1.step", [bash("make")])
    agy = agy_session(tmp_path, "y.1.step")
    digests = [digest.build(turns_raw, rec("x.1.step")), digest.build(agy, rec("y.1.step", executor="antigravity"))]
    plan = review.plan({"review": "full"}, digests)
    assert [t["session_key"] for t in plan["targets"]] == ["y.1.step", "x.1.step"] and plan["skipped"] == []
    assert plan["depth"] == "full"


# -- SRV-B66, SRV-B67: the skip reasons of a session with no turn ----------------------------------------------------


def _no_turn(key: str, end: dict[str, Any] | None, executor: str = "b", kind: str = "judge") -> dict[str, Any]:
    return {"session_key": key, "kind": kind, "unit": key.split(".")[0], "capture": "full", "turns": 0,
            "executor": executor, **({"end": end} if end is not None else {})}


def test_srv_ac69_a_session_that_ended_ok_with_no_turn_is_unreadable_and_any_other_is_infra_only(tmp_path: Path
                                                                                              ) -> None:  # SRV-AC69, AC 3, AC 4, AC 5
    ok, stalled, none = (_no_turn("a.1.judge", {"state": "ok"}), _no_turn("b.1.judge", {"state": "stalled"}),
                          _no_turn("c.1.judge", None))
    full = review.plan({"review": "full"}, [ok, stalled, none])
    assert {s["session_key"]: s for s in full["skipped"]} == {
        "a.1.judge": {"session_key": "a.1.judge", "reason": "unreadable_stream", "executor": "b"},
        "b.1.judge": {"session_key": "b.1.judge", "reason": "infra_only"},
        "c.1.judge": {"session_key": "c.1.judge", "reason": "infra_only"}}
    assert full["targets"] == [] and full["depth"] == "none"
    signals = [{"unit": u, "cause": "judge_unread_pass"} for u in ("a", "b", "c")]
    partial = review.plan({"review": "signals"}, [ok, stalled, none], signals=signals)
    assert sorted(partial["skipped"], key=lambda s: s["session_key"]) == sorted(full["skipped"],
                                                                               key=lambda s: s["session_key"])
    one = {**_no_turn("d.1.judge", {"state": "timed_out", "timeout_shape": "mixed"}), "turns": 1}
    assert [t["session_key"] for t in review.plan({"review": "full"}, [one])["targets"]] == ["d.1.judge"]
    # the same `ok` session as a directory whose raw stream and journal give no turn, through the digest
    sdir = other_session(tmp_path, "a.1.judge", [{"event": "init"}], [{"ev": "session_started"}])
    built = digest.build(sdir, rec("a.1.judge", executor="b"))
    assert built["end"] == {"state": "ok"} and built["turns"] == 0
    assert review.plan({"review": "full"}, [built])["skipped"] == [
        {"session_key": "a.1.judge", "reason": "unreadable_stream", "executor": "b"}]


# -- SRV-B68: the review verbs name the executor ----------------------------------------------------------------------


def test_srv_ac70_review_show_names_the_executor_of_an_unreadable_stream(repo: Path) -> None:  # SRV-AC70, AC 3, AC 5
    from .test_cli import cli
    from .test_review_recheck import append

    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    assert go(repo, ex, spec=dataclasses.replace(two_step(), session_review="off"), task="U-1").exit_code \
        is ExitCode.FINISHED
    append(review.loop_log(state_root_path(repo), "demo", "U-1"),
           {"ts": "2027-01-01T00:00:00Z", "kind": "review_planned", "reason": "person", "depth": "none", "targets": [],
            "skipped": [{"session_key": "draft.1.step", "reason": "unreadable_stream", "executor": "b"},
                        {"session_key": "review.1.step", "reason": "infra_only"}],
            "estimate_tokens": 0, "cap_usd": None})
    code, text, _ = cli(repo, None, "improve", "review", "show", "demo/U-1")
    assert code == 0
    (line,) = [ln for ln in str(text).splitlines() if "draft.1.step" in ln]
    assert "unreadable_stream" in line and "b" in line.split("unreadable_stream", 1)[1]
    assert [ln for ln in str(text).splitlines() if "review.1.step" in ln] == ["  skipped review.1.step: infra_only"]
    code, doc, _ = cli(repo, None, "improve", "review", "show", "demo/U-1", "--json")
    assert code == 0
    assert doc["plan"]["skipped"][0] == {"session_key": "draft.1.step", "reason": "unreadable_stream", "executor": "b"}
