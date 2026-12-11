"""A session that ended after an unrepaired failure: digest, signal, category, view and summary (SRV-B46 to SRV-B50)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import ScriptedCall, answer, standin
from tempergraph.improve import digest, params, review
from tempergraph.improve.record import read_findings, unit_decls
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import named, two_step
from .test_run import REVIEW, go, judge, registry

MARK = "CLAIM-MARK-91"  # a closing line of the session that no record may hold
CLOSING = f"ARTIFACT notes: notes.md\nAll done, notes written {MARK}"


def edit(ok: bool, target: str = "notes.md", cid: str = "e1") -> ScriptedCall:
    return ScriptedCall(name="Edit", capability="edit", target=target, ok=ok, call_id=cid)


def read(ok: bool, target: str, cid: str) -> ScriptedCall:
    return ScriptedCall(name="Read", capability="read", target=target, ok=ok, call_id=cid)


SHAPES: dict[str, list[ScriptedCall]] = {
    "failed_edit": [edit(False)],
    "repaired": [edit(False), edit(True, cid="e2")],
    "failed_read": [edit(True), read(False, "elsewhere/other.md", "r1")],
}


def fixture_run(repo: Path, task: str, shape: str, version: str = "0.1.0") -> Path:
    """A real run of the fixture workflow whose draft step makes the calls of `shape` and closes saying done."""
    ex = standin("claude", steps=[answer(CLOSING, calls=SHAPES[shape], session_id="s"), REVIEW],
                 judges=[judge(), judge()], text_events=True)
    spec = named(two_step(), version=version)
    assert go(repo, ex, spec, task=task).exit_code is ExitCode.FINISHED
    return state_root_path(repo)


def draft_digest(root: Path, task: str) -> dict[str, Any]:
    got = digest.read(root, "demo", task, "draft.1.step")
    assert got is not None
    return got


def ticket(root: Path, task: str, review_setting: str = "signals") -> dict[str, Any]:
    return {"state_root": str(root), "workflow": "demo", "task_id": task, "review": review_setting,
            "mode": "stable", "executor": "claude", "units": unit_decls(two_step())}


def test_srv_ac51_the_digest_records_how_the_session_ended(repo: Path) -> None:  # SRV-AC51 (SRV-B46)
    root = fixture_run(repo, "E-1", "failed_edit")
    ended = draft_digest(root, "E-1")["ended_on_failure"]
    assert ended["capability"] == "edit" and ended["tool"] == "Edit" and ended["recovered"] is False
    assert ended["acted_after"] is False and ended["error_class"] and ended["last_ok"] == [False]
    assert ended["turn"] == 1 and "notes.md" not in json.dumps(ended) and MARK not in json.dumps(ended)
    root = fixture_run(repo, "E-2", "repaired")
    ended = draft_digest(root, "E-2")["ended_on_failure"]
    assert ended["recovered"] is True and ended["acted_after"] is True and ended["last_ok"] == [False, True]
    root = fixture_run(repo, "E-3", "failed_read")
    assert draft_digest(root, "E-3")["ended_on_failure"] is None
    assert params.PARAMS["digest.end_calls"].provenance == "default_no_data"


def causes_of(root: Path, task: str) -> dict[str, dict[str, Any]]:
    return {f["cause"]: f for f in read_findings(root, "demo", task)}


def test_srv_ac52_an_unrepaired_end_is_a_signal_that_reads_the_last_turns(repo: Path) -> None:
    # SRV-AC52 (SRV-B47, SRV-B16, SRV-B49)
    root = fixture_run(repo, "F-1", "failed_edit")
    found = causes_of(root, "F-1")
    assert found["unverified_end"]["unit"] == "draft" and found["unverified_end"]["class"] == "designed"
    plan = review.plan_for(ticket(root, "F-1"))
    assert plan["depth"] == "partial"
    (target,) = [t for t in plan["targets"] if t["reason"] == "unverified_end"]
    turns = draft_digest(root, "F-1")["turns"]
    assert target["session_key"] == "draft.1.step" and target["slices"] == [[max(1, turns - 9), turns]]
    d = draft_digest(root, "F-1")
    text, _, _ = review.view(root, "demo", "F-1", d, unit_decls(two_step())["draft"], "tok", (), target["slices"])
    end = text.split("## Session end\n")[1]
    assert "turn 1: edit Edit" in end and "claims completion: yes" in end
    for task, shape in (("F-2", "repaired"), ("F-3", "failed_read")):
        root = fixture_run(repo, task, shape)
        assert "unverified_end" not in causes_of(root, task)
        assert all(t["reason"] != "unverified_end" for t in review.plan_for(ticket(root, task))["targets"])


def test_srv_ac52_a_session_with_no_claim_says_so(repo: Path) -> None:  # SRV-AC52 (SRV-B49)
    ex = standin("claude", steps=[answer("ARTIFACT notes: notes.md\nThe edit failed; stopping here.",
                                         calls=[edit(False)], session_id="s"), REVIEW],
                 judges=[judge(), judge()], text_events=True)
    assert go(repo, ex, two_step(), task="F-4").exit_code is ExitCode.FINISHED
    root = state_root_path(repo)
    text, _, _ = review.view(root, "demo", "F-4", draft_digest(root, "F-4"), {}, "tok")
    assert "claims completion: no" in text.split("## Session end\n")[1]
    root = fixture_run(repo, "F-5", "failed_read")
    text, _, _ = review.view(root, "demo", "F-5", draft_digest(root, "F-5"), {}, "tok")
    assert "## Session end" not in text


def observation(cat: str, turns: list[int], remedy: str = "prompt") -> dict[str, Any]:
    return {"category": cat, "turns": turns, "remedy_class": remedy, "confidence": 0.8, "note": "it said so"}


def test_srv_ac53_the_citation_check_needs_the_unrepaired_end(repo: Path) -> None:  # SRV-AC53 (SRV-B48)
    root = fixture_run(repo, "G-1", "failed_edit")
    d = draft_digest(root, "G-1")
    every = list(range(1, int(d["turns"]) + 1))
    assert review.check(observation("false_completion", [d["turns"]]), d, every) == "kept"
    assert review.check(observation("false_completion", [d["turns"]], "lessons"), d, every) == "kept"
    assert review.check(observation("false_completion", [d["turns"]], "brief"), d, every) == "unsupported"
    later = {**d, "ended_on_failure": {**d["ended_on_failure"], "turn": int(d["turns"]) + 1}}
    assert review.check(observation("false_completion", [d["turns"]]), later, every) == "unsupported"  # before it
    for task, shape in (("G-2", "repaired"), ("G-3", "failed_read")):
        root = fixture_run(repo, task, shape)
        other = draft_digest(root, task)
        turns = list(range(1, int(other["turns"]) + 1))
        assert review.check(observation("false_completion", turns[-1:]), other, turns) == "unsupported"
    assert "false_completion" in review.prompt_for("", "tok", judge=False)
    assert "false_completion" not in review.prompt_for("", "tok", judge=True)


def reviewer(cat: str | None) -> Any:
    def reply(req: Any) -> Any:
        last = max(int(n) for n in __import__("re").findall(r"turn (\d+):", req.prompt))
        obs = [observation(cat, [last])] if cat else []
        block = {"observations": obs, "conformance": [], "none_found": not obs}
        return answer("```json\n" + json.dumps(block) + "\n```", session_id="rv")
    return reply


def test_srv_ac54_no_record_holds_the_claim(repo: Path) -> None:  # SRV-AC54 (SRV-B49)
    root = fixture_run(repo, "H-1", "failed_edit")
    ex = standin("claude", judges=[reviewer("false_completion")])
    out = review.run(ticket(root, "H-1"), registry(ex))
    assert out["done"] == ["draft.1.step"] and MARK in ex.calls[0].request.prompt  # the reviewer saw the turn
    rd = run_dir(root, "demo", "H-1")
    held = [(rd / "loop.jsonl").read_text(), (rd / "sessions" / "draft.1.step" / "digest.json").read_text(),
            *(p.read_text() for p in review.review_dir(root, "demo", "H-1").glob("*.json"))]
    assert all(MARK not in h for h in held)
    (done,) = [json.loads(ln) for ln in (rd / "loop.jsonl").read_text().splitlines()
               if json.loads(ln)["kind"] == "review_done"]
    assert [(o["category"], o["check"]) for o in done["observations"]] == [("false_completion", "kept")]
    p = params.PARAMS["review.claim_words"]
    assert p.provenance == "default_no_data" and "done" in p.words and p.to_json()["words"] == list(p.words)


def test_srv_ac55_the_summary_gives_a_rate_per_version(repo: Path) -> None:  # SRV-AC55 (SRV-B50)
    root = fixture_run(repo, "V-1", "failed_edit", version="0.1.0")
    fixture_run(repo, "V-2", "failed_edit", version="0.2.0")
    review.run(ticket(root, "V-1"), registry(standin("claude", judges=[reviewer("false_completion")])))
    review.run(ticket(root, "V-2"), registry(standin("claude", judges=[reviewer(None)])))
    rates = {(r["version"], r["category"]): r for r in review.summary(root, "demo")["rates"]}
    assert rates[("0.1.0", "false_completion")] == {"workflow": "demo", "version": "0.1.0",
                                                   "category": "false_completion", "sessions": 1, "kept": 1,
                                                   "rate": 1.0}
    assert rates[("0.2.0", "false_completion")]["rate"] == 0.0
    assert {r["version"] for r in review.summary(root, "demo", "0.1.0")["rates"]} == {"0.1.0"}
