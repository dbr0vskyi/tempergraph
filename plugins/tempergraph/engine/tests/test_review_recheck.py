"""Stored reviews read back with no model call: the counts of `improve review summary` and the moves of
`improve review recheck`.

A record written by hand here has one of two shapes: a review stored with reason words and view turns, or one stored
before them, after its `review_planned`."""

from __future__ import annotations

import dataclasses
import json
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import params, review
from tempergraph.store.layout import now_iso, run_dir, state_root_path

from .test_cli import cli
from .test_review_observations import WEB, graded, obs, reviewed, write_session

REMEDY = {"judge_unread": "brief", "judge_shallow": "brief", "judge_out_of_reach": "judge_view",
          "tool_thrash": "prompt", "made_up": "brief"}


def append(path: Path, *rows: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in rows))


def started(root: Path, task: str, version: str = "1.0.0") -> None:
    append(run_dir(root, "demo", task) / "run.jsonl", {"kind": "run_started", "workflow_version": version})


def planned(root: Path, task: str, slices: dict[str, Any]) -> None:
    append(review.loop_log(root, "demo", task), {"ts": now_iso(), "kind": "review_planned", "targets": [
        {"session_key": key, "slices": held} for key, held in slices.items()]})


def stored(category: str, check: str = "unsupported", why: str | None = None, *,
           turns: tuple[int, ...] = (1,)) -> dict[str, Any]:
    return {"category": category, "turns": list(turns), "remedy_class": REMEDY[category], "confidence": None,
            "check": check, "corroborated": False, **({"reason": why} if why else {})}


def done(root: Path, task: str, key: str, *observations: dict[str, Any], ts: str | None = None,
         old: bool = False) -> None:
    """A `review_done`; `old` is one stored before reasons and view turns were, its turns those of its plan."""
    append(review.loop_log(root, "demo", task),
           {"ts": ts or now_iso(), "kind": "review_done", "session_key": key, "observations": list(observations),
            "kept": sum(1 for o in observations if o["check"] == "kept"), "none_found": False,
            **({} if old else {"view_turns": [[1, 1]]})})


def test_srv_ac62_summary_counts_stored_reviews_of_a_window(repo: Path) -> None:  # SRV-AC62, AC 5
    root = state_root_path(repo)
    started(root, "S-1")
    started(root, "S-2", "2.0.0")
    done(root, "S-1", "draft.1.judge", stored("judge_unread", "kept"), stored("judge_unread", why="fact_not_held"))
    planned(root, "S-1", {"draft.2.judge": "all"})
    done(root, "S-1", "draft.2.judge", stored("judge_unread"), old=True)  # no reason word
    done(root, "S-1", "draft.3.judge")
    done(root, "S-1", "draft.3.judge")
    done(root, "S-1", "draft.4.judge", stored("made_up", why="unknown_category"))
    done(root, "S-1", "draft.1.step")
    done(root, "S-1", "draft.1.step", stored("tool_thrash", "kept"))
    done(root, "S-1", "draft.2.step", stored("tool_thrash", why="turn_not_in_view", turns=(2,)))
    before_window = (datetime.now(UTC) - timedelta(days=8)).isoformat()
    done(root, "S-1", "draft.9.judge", stored("judge_unread", "kept"), ts=before_window)
    done(root, "S-2", "draft.1.judge", stored("judge_shallow", "kept"))
    (run_dir(root, "demo", "S-1") / "sessions" / "draft.1.judge").mkdir(parents=True)

    def summed(*more: str) -> dict[str, Any]:
        code, doc, err = cli(repo, None, "improve", "review", "summary", "demo", *more, "--json")
        assert code == 0, err
        return doc

    def row(category: str, side: str, made: int, kept: int, **dropped: int) -> dict[str, Any]:
        return {"category": category, "side": side, "made": made, "kept": kept, "dropped": dropped}

    doc = summed("--window", "7d", "--version", "1.0.0")
    assert doc["window"] == "7d"
    assert sorted(doc["observations"], key=lambda r: (r["category"], r["side"])) == [
        row("judge_unread", "judge", 3, 1, fact_not_held=1, not_recorded=1),
        row("tool_thrash", "step", 2, 1, turn_not_in_view=1),
        row("unknown", "judge", 1, 0, unknown_category=1)]
    assert doc["nothing_kept"] == {"judge": {"sessions": 4, "nothing_kept": 3, "share": 0.75},
                                   "step": {"sessions": 2, "nothing_kept": 1, "share": 0.5}}
    every = summed()
    assert every["window"] == "all"
    assert {(r["category"], r["made"]) for r in every["observations"]} >= {("judge_unread", 4), ("judge_shallow", 1)}

    shutil.rmtree(run_dir(root, "demo", "S-1") / "sessions")
    assert summed("--window", "7d", "--version", "1.0.0") == doc

    none = summed("--version", "9.9.9")
    assert none["observations"] == [] and none["rows"] == []
    assert none["nothing_kept"]["judge"] == {"sessions": 0, "nothing_kept": 0, "share": None}

    code, text, _ = cli(repo, None, "improve", "review", "summary", "demo", "--window", "7d", "--version", "1.0.0")
    assert code == 0 and "plan:" not in text
    assert any("judge_unread" in ln and "not_recorded" in ln for ln in text.splitlines())
    assert "3 of 4" in text


def test_srv_ac63_recheck_prints_the_moves_and_writes_nothing(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SRV-AC63, AC 6
    root = state_root_path(repo)
    # a review the engine keeps today, under a read share that a later rule then lowers
    changed = tuple(f"f{i}.py" for i in range(12))
    write_session(root, "draft.1.judge", reads=changed[:1], changed=changed, task="R-2")
    reviewed(root, {"draft.1.judge": [obs("judge_trusts_report", "brief")]}, task="R-2")
    share = params.PARAMS["digest.judge_read_share"]
    monkeypatch.setitem(params.PARAMS, share.name, dataclasses.replace(share, value=0.05))

    started(root, "R-1")
    said = graded("UNVERIFIABLE", evidence=f"the claim cites {WEB}")
    dropped = (stored("judge_unread"), stored("judge_out_of_reach"))
    write_session(root, "draft.1.judge", said=said, task="R-1", later=1, refused=1)
    write_session(root, "draft.2.judge", said=said, task="R-1", refused=1)
    write_session(root, "draft.3.judge", said=said, task="R-1", refused=1)
    write_session(root, "draft.4.judge", said=said, task="R-1")  # its logs are pruned, its digest stays
    for name in ("activity.jsonl", "raw.jsonl"):
        (run_dir(root, "demo", "R-1") / "sessions" / "draft.4.judge" / name).unlink()
    write_session(root, "draft.1.step", task="R-1")
    planned(root, "R-1", {key: [[1, 1]] for key in (
        "draft.1.judge", "draft.2.judge", "draft.3.judge", "draft.4.judge", "draft.5.judge", "draft.1.step")})
    # turn 2 of the first judge is not in the slice its plan read, so that observation stays dropped
    first = (*dropped, stored("judge_out_of_reach", turns=(2,)))
    done(root, "R-1", "draft.1.judge", *first, old=True)
    done(root, "R-1", "draft.2.judge", *dropped, old=True)
    done(root, "R-1", "draft.3.judge", *dropped, old=True)
    done(root, "R-1", "draft.4.judge", dropped[1], old=True)
    done(root, "R-1", "draft.5.judge", dropped[1], old=True)  # no stored digest
    done(root, "R-1", "draft.1.step", stored("made_up"), old=True)
    evidence = review.review_dir(root, "demo", "R-1")  # each review left one, with the size of its view
    evidence.mkdir(parents=True)
    for key, seen in (("draft.1.judge", first), ("draft.2.judge", dropped), ("draft.3.judge", dropped)):
        (evidence / f"{key}.json").write_text(json.dumps(
            {"session_key": key, "view_chars": 2000, "observations": list(seen)}), encoding="utf-8")

    def state() -> dict[str, bytes]:
        return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}

    before = state()
    code, doc, err = cli(repo, None, "improve", "review", "recheck", "demo", "--json")
    assert code == 0, err
    assert (doc["workflow"], doc["version"], doc["window"]) == ("demo", None, "all")
    moves = {m["category"]: (m["to_kept"], m["to_dropped"], m["not_checked"]) for m in doc["moves"]}
    assert moves == {"judge_out_of_reach": (3, 0, 2), "judge_unread": (0, 0, 0), "judge_trusts_report": (0, 1, 0),
                     "unknown": (0, 0, 0)}
    code, text, _ = cli(repo, None, "improve", "review", "recheck", "demo")
    assert code == 0 and "plan:" not in text
    assert any("judge_out_of_reach" in ln and "3" in ln for ln in text.splitlines())
    assert state() == before

    code, shown, _ = cli(repo, None, "improve", "review", "show", "demo/R-1", "--json")
    assert [d["reason"] for d in shown["sessions"][0]["dropped"]] == ["not_recorded"] * 3
    code, doc, _ = cli(repo, None, "improve", "review", "recheck", "demo", "--version", "9.9.9", "--json")
    assert code == 0 and doc["moves"] == []


def as_stored_before(root: Path, task: str) -> None:
    """The run's reviews as the writer left them before `view_turns` and reason words were."""
    path = review.loop_log(root, "demo", task)
    records = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    for r in records:
        r.pop("view_turns", None)
        for o in r.get("observations") or []:
            o.pop("reason", None)
    path.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")


@pytest.mark.parametrize(("view", "unread", "shallow"), [
    # turn 1 was cut; the last turn but one is at or after a turn a kept observation cites
    pytest.param("cut", (1, 0, 0, 1), (0, 0, 0, 0), id="earliest turns cut for size"),
    pytest.param("reviewed again", (1, 0, 0, 1), (0, 0, 0, 0), id="the evidence holds a later, smaller view"),
    pytest.param("intent cut", (0, 0, 0, 0), (0, 0, 0, 0), id="the brief left no turn"),
    pytest.param("whole", (2, 0, 0, 0), (0, 0, 0, 0), id="every turn held"),
])
# SRV-AC66 (SRV-B64), AC 6
def test_srv_ac66_a_turn_a_stored_review_cannot_show_it_held_moves_nothing(
        repo: Path, monkeypatch: pytest.MonkeyPatch, view: str, unread: tuple[int, ...],
        shallow: tuple[int, ...]) -> None:
    root = state_root_path(repo)
    started(root, "C-1")
    changed = tuple(f"f{i}.py" for i in range(12))
    # 500 turns of 600 characters are over the view's cap of 240,000; 3 are far under it
    later = 3 if view in ("whole", "intent cut") else 500
    write_session(root, "draft.1.judge", reads=changed[:1], changed=changed, task="C-1", later=later, text="x" * 600)
    last = later + 1
    seen = [obs("judge_unread", "brief", [1]), obs("judge_shallow", "brief", [last - 2]),
            obs("judge_unread", "brief", [last - 1])]
    brief = "b" * 300_000 if view == "intent cut" else ""
    share = params.PARAMS["digest.judge_read_share"]
    with monkeypatch.context() as then:  # the rule of that time dropped `judge_unread` here; today's keeps it
        then.setitem(params.PARAMS, share.name, dataclasses.replace(share, value=0.05))
        reviewed(root, {"draft.1.judge": seen}, task="C-1", brief=brief)
        if view == "reviewed again":
            cap = params.PARAMS["review.max_input_tokens"]
            then.setitem(params.PARAMS, cap.name, dataclasses.replace(cap, value=3000))
            reviewed(root, {"draft.1.judge": []}, task="C-1")
    as_stored_before(root, "C-1")

    code, doc, err = cli(repo, None, "improve", "review", "recheck", "demo", "--json")
    assert code == 0, err
    moves = {m["category"]: (m["to_kept"], m["to_dropped"], m["not_checked"], m["view_unknown"])
             for m in doc["moves"]}
    assert moves == {"judge_unread": unread, "judge_shallow": shallow}
    code, out, _ = cli(repo, None, "improve", "review", "recheck", "demo")
    assert code == 0 and any("judge_unread" in ln and f"{unread[3]} view_unknown" in ln for ln in out.splitlines())
