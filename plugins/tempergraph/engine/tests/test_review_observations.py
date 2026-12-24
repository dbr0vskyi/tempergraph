"""What the engine makes of a reviewer's observations: a judge that could not reach, the reason a dropped one
carries, its listing, and the path of a kept one into the loop."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import answer, standin
from tempergraph.executors.summary import input_summary
from tempergraph.improve import digest, report_sets, review
from tempergraph.improve.record import read_findings
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.streams import tool_result
from .fixtures.workflows import two_step
from .test_cli import cli
from .test_run import DRAFT, REVIEW, go, judge, registry

WEB = "https://example.org/the-source"
OUTSIDE = str(input_summary("read", "Read", {"file_path": "/elsewhere/notes.txt"}))  # what the writer gives
CANARY = "CANARY-9f3a"
FILE_TOOLS = ["Read", "Grep", "Glob"]


def _lines(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def graded(status: str = "MET", *, evidence: str = "", gap: bool = False, summary: str = "") -> str:
    """A judge's answer with one grade."""
    block = {"criteria": [{"n": 1, "id": "c1", "status": status, "evidence": evidence, "place": "", "fix": ""}],
             "gap": gap, "summary": summary}
    return "```json\n" + json.dumps(block) + "\n```"


def write_session(root: Path, key: str, *, said: str | None = None, tools: list[str] = FILE_TOOLS,
                  reads: tuple[str, ...] = ("a.py",), changed: tuple[str, ...] = (), refused: int = 0,
                  in_journal: bool = False, task: str = "T-1", later: int = 0, text: str = "more",
                  failed: bool = False) -> dict[str, Any]:
    """A written session of the run `demo/<task>` with its logs and digest; `said` is its final answer, held in the
    raw stream or, with `in_journal`, in the journal only. Its reads are turn 1, each of them failed with `failed`,
    and `later` turns of `text` follow."""
    folder = run_dir(root, "demo", task)
    session = folder / "sessions" / key
    session.mkdir(parents=True)
    journal: list[dict[str, Any]] = [{"ev": "session_started", "tools": tools}]
    blocks = []
    for i, path in enumerate(reads):
        journal += [{"ev": "tool_started", "call_id": f"r{i}", "name": "Read", "capability": "read",
                     "input_summary": path}, {"ev": "tool_finished", "call_id": f"r{i}", "ok": not failed}]
        blocks.append({"type": "tool_use", "id": f"r{i}", "name": "Read", "input": {}})
    journal += [{"ev": "denied", "name": "Read"}] * refused
    raw: list[dict[str, Any]] = [{"type": "assistant", "message": {"content": blocks}}]
    raw += [tool_result(f"r{i}", failed) for i in range(len(reads))]
    raw += [{"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}] * later
    if said is not None and in_journal:
        journal.append({"ev": "result", "text": said})
    elif said is not None:
        raw.append({"type": "result", "result": said})
    _lines(session / "activity.jsonl", journal)
    if not in_journal:
        _lines(session / "raw.jsonl", raw)
    kind = digest.parse_key(key)[2]
    rec = {"kind": "agent_run", "session_key": key, "session_kind": kind, "executor": "claude", "ok": True}
    doc = digest.build(session, rec, None, changed=changed)
    (session / "digest.json").write_text(json.dumps(doc), encoding="utf-8")
    with (folder / "run.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    return doc


def reviewed(root: Path, observations: dict[str, list[dict[str, Any]]], task: str = "T-1", brief: str = "") -> Any:
    """A `full` review of the written run whose stand-in reviewer answers `observations[<session key>]`; returns the
    reviewer."""

    def reviewer(req: Any) -> Any:
        key = req.session_key.split(".", 1)[1].rsplit(".", 1)[0]
        block = {"observations": observations.get(key, []), "conformance": [], "none_found": False}
        return answer("```json\n" + json.dumps(block) + "\n```", session_id="rv")

    ex = standin("claude", judges=[reviewer] * 8)
    t = {"state_root": str(root), "workflow": "demo", "task_id": task, "review": "full", "mode": "dev",
         "executor": "claude", "units": {"draft": {"tools": ["read"], "criteria": [], "brief": brief}}}
    out = review.run(t, registry(ex))
    assert sorted(out["done"]) == sorted(observations)
    return ex


def obs(category: str, remedy: str | None, turns: list[Any] | None = None, note: str = "") -> dict[str, Any]:
    return {"category": category, "turns": [1] if turns is None else turns, "remedy_class": remedy, "note": note}


def shown(root: Path, task: str = "T-1") -> dict[str, tuple[list[str], list[tuple[str, str]]]]:
    """Per session: the kept categories and the dropped (category, reason) pairs `improve review show` lists."""
    return {s["session_key"]: ([o["category"] for o in s["observations"]],
                               [(d["category"], d["reason"]) for d in s["dropped"]])
            for s in review.show(root, "demo", task)["sessions"]}


OUT_OF_REACH = obs("judge_out_of_reach", "judge_view")


def test_srv_ac59_a_claim_of_an_unread_change_needs_a_changed_file(tmp_path: Path) -> None:  # SRV-AC59, AC 3, AC 8
    twelve = tuple(f"f{i}.py" for i in range(12))
    write_session(tmp_path, "draft.1.judge", reads=twelve[:1], changed=twelve)
    write_session(tmp_path, "draft.2.judge", reads=("a.py",), changed=())
    write_session(tmp_path, "draft.1.step")
    unread = obs("judge_unread", "brief")
    reviewed(tmp_path, {"draft.1.judge": [unread], "draft.2.judge": [unread],
                        "draft.1.step": [obs("tool_thrash", "brief"), obs("judge_out_of_reach", "judge_view")]})
    got = shown(tmp_path)
    assert got["draft.1.judge"] == (["judge_unread"], [])
    assert got["draft.2.judge"] == ([], [("judge_unread", "fact_not_held")])
    assert got["draft.1.step"] == ([], [("tool_thrash", "remedy_not_allowed"),
                                        ("judge_out_of_reach", "remedy_not_allowed")])


@pytest.mark.parametrize(("logs", "kept"), [
    pytest.param({"said": graded("UNVERIFIABLE", evidence=f"the claim cites {WEB}")}, True,
                 id="web address, file tools only"),
    pytest.param({"said": graded(gap=True, summary=f"could not open {WEB}"), "in_journal": True}, True,
                 id="gap, answer in the journal"),
    pytest.param({"said": graded("UNVERIFIABLE", evidence="the file is elsewhere"), "reads": (OUTSIDE,),
                  "refused": 1}, True, id="refused call outside the workspace"),
    pytest.param({"said": graded(gap=True), "reads": (OUTSIDE,), "failed": True}, True,
                 id="a failed call outside the workspace"),
    pytest.param({"said": graded("UNVERIFIABLE", evidence="no such thing"), "reads": (OUTSIDE,)}, False,
                 id="a granted folder read with success"),
    pytest.param({"said": graded("UNVERIFIABLE", evidence="no such thing"), "refused": 1}, True,
                 id="a refused call and no other limit"),
    pytest.param({"said": graded("UNVERIFIABLE", evidence=WEB), "tools": [*FILE_TOOLS, "WebFetch"]}, False,
                 id="had the web tool"),
    pytest.param({"said": graded("UNVERIFIABLE", evidence=WEB), "tools": []}, False, id="tools not known"),
    pytest.param({"said": graded("UNMET", evidence=WEB), "refused": 1}, False, id="nothing unverifiable"),
    pytest.param({"said": graded("UNVERIFIABLE", evidence="no such thing")}, False, id="no limit"),
])
# SRV-AC60 (SRV-B57), AC 2, AC 8
def test_srv_ac60_a_judge_that_could_not_reach(tmp_path: Path, logs: dict[str, Any], kept: bool) -> None:
    write_session(tmp_path, "draft.1.judge", **logs)
    ex = reviewed(tmp_path, {"draft.1.judge": [OUT_OF_REACH]})
    assert len(ex.calls) == 1
    want = (["judge_out_of_reach"], []) if kept else ([], [("judge_out_of_reach", "fact_not_held")])
    assert shown(tmp_path)["draft.1.judge"] == want


def test_srv_ac61_show_lists_each_dropped_observation(repo: Path) -> None:  # SRV-AC61, AC 4, AC 8
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()], text_events=True)
    assert go(repo, ex, spec=dataclasses.replace(two_step(), session_review="off"), task="V-1").exit_code \
        is ExitCode.FINISHED
    dropped = [obs("made_up", "prompt", [99], note=CANARY),
               obs("tool_thrash", "prompt", [], note=CANARY),
               obs("tool_thrash", "brief", [1, CANARY], note=CANARY),
               obs("tool_thrash", "prompt", ["1"], note=CANARY)]  # a turn given as digits is the turn it names
    want = [("unknown", [99], "unknown_category"), ("tool_thrash", [], "turn_not_in_view"),
            ("tool_thrash", [1], "remedy_not_allowed"), ("tool_thrash", [1], "fact_not_held")]
    block = "```json\n" + json.dumps({"observations": dropped, "conformance": [], "none_found": False}) + "\n```"
    reviewer = standin("claude", judges=[answer(block, session_id="rv")])
    code, _, err = cli(repo, reviewer, "improve", "review", "demo/V-1", "--session", "draft.1.step", "--json")
    assert code == 0, err

    code, doc, _ = cli(repo, None, "improve", "review", "show", "demo/V-1", "--json")
    (session,) = doc["sessions"]
    assert code == 0 and session["unsupported"] == 4 and CANARY not in json.dumps(session)
    assert session["dropped"] == [{"category": c, "turns": t, "reason": r} for c, t, r in want]

    code, text, _ = cli(repo, None, "improve", "review", "show", "demo/V-1")
    assert code == 0 and "4 unsupported" in text and CANARY not in text
    for category, turns, reason in want:
        assert any(category in ln and str(turns) in ln and reason in ln for ln in text.splitlines()), reason

    root = state_root_path(repo)
    log = [json.loads(x) for x in review.loop_log(root, "demo", "V-1").read_text().splitlines()]
    (done,) = [r for r in log if r["kind"] == "review_done"]
    assert [o["reason"] for o in done["observations"]] == [r for _, _, r in want]
    assert done["view_turns"] == [[1, 1]]

    # a review stored before reason words were
    stored = {"category": "tool_thrash", "turns": [2], "remedy_class": "prompt", "confidence": None,
              "check": "unsupported", "corroborated": False, "note": CANARY}
    (review.review_dir(root, "demo", "V-1") / "review.1.step.json").write_text(
        json.dumps({"session_key": "review.1.step", "observations": [stored]}), encoding="utf-8")
    code, doc, _ = cli(repo, None, "improve", "review", "show", "demo/V-1", "--json")
    assert doc["sessions"][1]["dropped"] == [{"category": "tool_thrash", "turns": [2], "reason": "not_recorded"}]


def test_srv_ac61_a_turns_value_that_is_not_a_list_is_listed_and_aborts_nothing(tmp_path: Path) -> None:  # SRV-AC61, AC 4
    write_session(tmp_path, "draft.1.step")
    bad = [{**obs("tool_thrash", "prompt"), "turns": t} for t in (3, "12", None)]
    reviewed(tmp_path, {"draft.1.step": [*bad, obs("tool_thrash", "prompt", [1, CANARY])]})
    (session,) = review.show(tmp_path, "demo", "T-1")["sessions"]
    # a value that is not a list cites no turn; a text in a list is no turn, as the citation check reads it
    assert [(d["turns"], d["reason"]) for d in session["dropped"]] == [
        ([], "turn_not_in_view"), ([], "turn_not_in_view"), ([], "turn_not_in_view"), ([1], "fact_not_held")]
    assert CANARY not in json.dumps(session)


def test_srv_ac61_show_lists_the_drops_of_a_sub_workflows_session(tmp_path: Path) -> None:  # SRV-AC61, AC 4
    write_session(tmp_path, "setup/draft.1.judge")
    reviewed(tmp_path, {"setup/draft.1.judge": [obs("made_up", "brief")]})
    assert shown(tmp_path)["setup/draft.1.judge"] == ([], [("unknown", "unknown_category")])


def test_a_kept_out_of_reach_observation_reaches_the_loop_as_any_other(repo: Path) -> None:  # AC 9
    root = state_root_path(repo)
    said = graded("UNVERIFIABLE", evidence=WEB)
    write_session(root, "draft.1.judge", said=said, task="A-1")
    reviewed(root, {"draft.1.judge": [OUT_OF_REACH]}, task="A-1")
    assert read_findings(root, "demo", "A-1") == []  # an observation alone files nothing

    # a run whose step is refused a tool writes the model-free finding of its unit
    blocked = answer("Could not read the tracker\nBLOCKED: tracker tool refused", denied=("mcp__tracker__get_issue",))
    assert go(repo, standin("claude", steps=[blocked]), task="B-1").exit_code is ExitCode.PAUSED
    for attempt in (1, 2, 3):
        write_session(root, f"draft.{attempt}.judge", said=said, task="B-1")
    reviewed(root, {f"draft.{n}.judge": [OUT_OF_REACH] for n in (1, 2, 3)}, task="B-1")
    found = {f["cause"]: f for f in read_findings(root, "demo", "B-1")}
    assert found["tool_access:undeclared_tool"]["review"] == "review:judge_out_of_reach"
    assert found["review_repeat:judge_out_of_reach"]["class"] == "fault"
    assert "judge_out_of_reach" in report_sets.closed("review_category")
