"""Stored reviews read back with no model call: the counts of `improve review summary` and the moves of
`improve review recheck`."""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.improve import review
from tempergraph.store.layout import now_iso, run_dir, state_root_path

from .test_cli import cli
from .test_review_observations import WEB, graded, write_session


def append(path: Path, *rows: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in rows))


def started(root: Path, task: str, version: str = "1.0.0") -> None:
    append(run_dir(root, "demo", task) / "run.jsonl", {"kind": "run_started", "workflow_version": version})


def stored(category: str, check: str = "unsupported", why: str | None = None, *, remedy: str = "",
           turns: tuple[int, ...] = (1,)) -> dict[str, Any]:
    return {"category": category, "turns": list(turns), "remedy_class": remedy, "check": check,
            **({"reason": why} if why else {})}


def done(root: Path, task: str, key: str, *observations: dict[str, Any], ts: str | None = None,
         view: bool = True) -> None:
    append(review.loop_log(root, "demo", task),
           {"ts": ts or now_iso(), "kind": "review_done", "session_key": key, "observations": list(observations),
            **({"view_turns": [[1, 1]]} if view else {})})


def test_srv_ac62_summary_counts_stored_reviews_of_a_window(repo: Path) -> None:  # SRV-AC62, AC 5
    root = state_root_path(repo)
    started(root, "S-1")
    started(root, "S-2", "2.0.0")
    unread = ("judge_unread", "brief")
    done(root, "S-1", "draft.1.judge", stored(unread[0], "kept"), stored(unread[0], why="fact_not_held"))
    done(root, "S-1", "draft.2.judge", stored(unread[0]))  # stored before reasons were: no reason word
    done(root, "S-1", "draft.3.judge")
    done(root, "S-1", "draft.3.judge")
    done(root, "S-1", "draft.4.judge", stored("made_up", why="unknown_category"))
    done(root, "S-1", "draft.1.step")
    done(root, "S-1", "draft.1.step", stored("tool_thrash", "kept"))
    done(root, "S-1", "draft.2.step", stored("tool_thrash", why="turn_not_in_view"))
    old = (datetime.now(UTC) - timedelta(days=8)).isoformat()
    done(root, "S-1", "draft.9.judge", stored(unread[0], "kept"), ts=old)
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


def test_srv_ac63_recheck_prints_the_moves_and_writes_nothing(repo: Path) -> None:  # SRV-AC63, AC 6
    root = state_root_path(repo)
    started(root, "R-1")
    said = graded("UNVERIFIABLE", evidence=f"the claim cites {WEB}")
    dropped = (stored("judge_unread", why="fact_not_held", remedy="brief"),
               stored("judge_out_of_reach", why="unknown_category", remedy="judge_view"))
    for n in (1, 2, 3):
        write_session(root, f"draft.{n}.judge", said=said, task="R-1")
    done(root, "R-1", "draft.1.judge", *dropped)
    done(root, "R-1", "draft.2.judge", *dropped)
    # no `view_turns`: the turns are those of the slices the earlier plan read
    append(review.loop_log(root, "demo", "R-1"), {"ts": now_iso(), "kind": "review_planned", "targets": [
        {"session_key": "draft.3.judge", "slices": [[1, 1]]}, {"session_key": "draft.2.step", "slices": [[2, 2]]}]})
    done(root, "R-1", "draft.3.judge", *dropped, view=False)
    write_session(root, "draft.1.step", task="R-1")
    done(root, "R-1", "draft.1.step", stored("tool_thrash", "kept", remedy="prompt"), stored("made_up"))
    write_session(root, "draft.2.step", task="R-1")
    done(root, "R-1", "draft.2.step", stored("instruction_ignored", remedy="prompt", turns=(1,)),
         stored("instruction_ignored", remedy="prompt", turns=(2,)), view=False)
    write_session(root, "draft.4.judge", said=said, task="R-1")  # its logs are pruned, its digest stays
    for name in ("activity.jsonl", "raw.jsonl"):
        (run_dir(root, "demo", "R-1") / "sessions" / "draft.4.judge" / name).unlink()
    done(root, "R-1", "draft.4.judge", dropped[1])
    done(root, "R-1", "draft.5.judge", dropped[1])  # no stored digest
    evidence = review.review_dir(root, "demo", "R-1") / "draft.1.judge.json"
    evidence.parent.mkdir(parents=True)
    evidence.write_text(json.dumps({"session_key": "draft.1.judge", "observations": list(dropped)}), encoding="utf-8")

    def state() -> dict[str, bytes]:
        return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}

    before = state()
    code, doc, err = cli(repo, None, "improve", "review", "recheck", "demo", "--json")
    assert code == 0, err
    assert (doc["workflow"], doc["version"], doc["window"]) == ("demo", None, "all")
    moves = {m["category"]: (m["to_kept"], m["to_dropped"], m["not_checked"]) for m in doc["moves"]}
    assert moves == {"judge_out_of_reach": (3, 0, 2), "judge_unread": (0, 0, 0), "tool_thrash": (0, 1, 0),
                     "instruction_ignored": (1, 0, 0), "unknown": (0, 0, 0)}
    code, text, _ = cli(repo, None, "improve", "review", "recheck", "demo")
    assert code == 0 and "plan:" not in text
    assert any("judge_out_of_reach" in ln and "3" in ln for ln in text.splitlines())
    assert state() == before

    code, shown, _ = cli(repo, None, "improve", "review", "show", "demo/R-1", "--json")
    assert [d["reason"] for d in shown["sessions"][0]["dropped"]] == ["fact_not_held", "unknown_category"]
    code, doc, _ = cli(repo, None, "improve", "review", "recheck", "demo", "--version", "9.9.9", "--json")
    assert code == 0 and doc["moves"] == []
