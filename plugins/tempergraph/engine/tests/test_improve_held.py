"""`improve held [--json]` lists the findings the loop holds back, count first, from the loop logs and findings of the
state root, shows no text of a run, asks no host and writes nothing (HLF-AC8, HLF-AC9, HLF-AC10)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import record
from tempergraph.store.layout import run_dir, state_root_path

from .conftest import hash_tree
from .test_cli import cli

CANARY = "zebra-canary-77"
NOW = datetime.now(UTC)


def ago(days: float) -> str:
    return (NOW - timedelta(days=days)).isoformat(timespec="seconds")


def fp(n: int) -> str:
    return f"bb{n:014d}"


def put(repo: Path, task: str, n: int, *, at: float = 1, cause: str = "judge_blocked:c1", unit: str = "draft",
        **extra: Any) -> None:
    """The thread `demo/<task>` recorded fingerprint `n`, `at` days ago."""
    row = {"kind": "finding", "thread": f"demo/{task}", "workflow": "demo", "unit": unit, "cause": cause,
           "class": "fault", "side": "workflow", "count": 1, "fingerprint": fp(n), "at": ago(at),
           "request_digest": task, "machine": "m", **extra}
    root = state_root_path(repo)
    old = record.read_findings(root, "demo", task)
    record.write_findings(root, "demo", task, f"demo/{task}", [*old, row])


def log(repo: Path, task: str, row: dict[str, Any], at: float = 1) -> None:
    path = run_dir(state_root_path(repo), "demo", task) / "loop.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": ago(at), **row}) + "\n")


def held(repo: Path, task: str, n: int, reason: str = "one_run", at: float = 1, **kw: Any) -> None:
    put(repo, task, n, at=at, **kw)
    log(repo, task, {"kind": "loop_result", "op": "recorded", "reason": reason, "fingerprint": fp(n), "runs": 1}, at)


def listed(repo: Path, *argv: str) -> tuple[Any, str]:
    code, doc, err = cli(repo, None, "improve", "held", *argv)
    assert code == 0, err
    return doc, err


def test_hlf_ac8_the_count_comes_first_then_one_line_each_newest_first(repo: Path) -> None:  # HLF-AC8, AC 3
    held(repo, "T-1", 1, "one_run", at=3, cause="review_repeat:r1")
    held(repo, "T-2", 2, "never_filed", at=1, cause="pushback", unit="plan")
    for task in ("T-3", "T-4"):  # two more runs saw the second fingerprint
        put(repo, task, 2, cause="pushback", unit="plan")
    text, _ = listed(repo)
    lines = text.strip().splitlines()
    assert lines[0] == "2 held" and len(lines) == 3
    for word in ("demo", "demo/T-2", "pushback", "plan", "never_filed", "3"):
        assert word in lines[1]
    for word in ("demo", "demo/T-1", "review_repeat:r1", "draft", "one_run", "1"):
        assert word in lines[2]
    doc, _ = listed(repo, "--json")
    assert list(doc).index("count") < list(doc).index("held") and doc["count"] == 2
    assert [(r["thread"], r["cause"], r["unit"], r["reason"], r["runs"], r["workflow"]) for r in doc["held"]] == [
        ("demo/T-2", "pushback", "plan", "never_filed", 3, "demo"),
        ("demo/T-1", "review_repeat:r1", "draft", "one_run", 1, "demo")]
    assert all(set(r) == {"workflow", "thread", "cause", "unit", "reason", "runs"} for r in doc["held"])


def test_hlf_ac8_none_held_says_zero_and_lists_no_row(repo: Path) -> None:  # HLF-AC8
    text, _ = listed(repo)
    assert text.strip() == "0 held"
    doc, _ = listed(repo, "--json")
    assert doc["count"] == 0 and doc["held"] == []


def test_hlf_ac9_only_a_finding_held_inside_the_window_is_listed(repo: Path) -> None:  # HLF-AC9
    held(repo, "T-1", 1, at=31)
    held(repo, "T-2", 2, at=29)
    doc, _ = listed(repo, "--json")
    assert [r["thread"] for r in doc["held"]] == ["demo/T-2"]


@pytest.mark.parametrize("later", [{"kind": "issue_filed"}, {"kind": "issue_commented"}, {"kind": "comment_edited"},
                                   {"kind": "loop_result", "op": "grouped"}])
def test_hlf_ac9_a_finding_that_later_files_leaves_the_list(repo: Path, later: dict[str, Any]) -> None:  # HLF-AC9
    held(repo, "T-1", 1, at=3)
    held(repo, "T-3", 3, at=3)  # a finding that nothing filed stays
    put(repo, "T-2", 1)
    log(repo, "T-2", {**later, "fingerprint": fp(1)}, at=1)
    doc, _ = listed(repo, "--json")
    assert [r["thread"] for r in doc["held"]] == ["demo/T-3"]


def test_hlf_ac9_two_held_sightings_of_one_cause_are_both_listed_with_the_runs_counted_now(repo: Path) -> None:
    # HLF-AC9
    held(repo, "T-1", 1, at=5)
    held(repo, "T-2", 1, "never_filed", at=2)
    put(repo, "T-3", 1)  # a third run saw it, not held at all
    doc, _ = listed(repo, "--json")
    assert [(r["thread"], r["runs"]) for r in doc["held"]] == [("demo/T-2", 3), ("demo/T-1", 3)]


def test_hlf_ac14_a_finding_held_at_several_exits_lists_once_with_its_latest_reason(repo: Path) -> None:  # HLF-AC14; AC 7
    held(repo, "T-1", 1, "hold_unavailable", at=4)
    log(repo, "T-1", {"kind": "loop_result", "op": "recorded", "reason": "one_run", "fingerprint": fp(1)}, at=2)
    held(repo, "T-2", 2, "one_run", at=3)
    log(repo, "T-2", {"kind": "loop_result", "op": "recorded", "reason": "one_run", "fingerprint": fp(2)}, at=1)
    text, _ = listed(repo)
    lines = text.strip().splitlines()
    assert lines[0] == "2 held" and len(lines) == 3
    doc, _ = listed(repo, "--json")
    assert doc["count"] == 2 and len(doc["held"]) == 2
    assert {r["thread"]: r["reason"] for r in doc["held"]} == {"demo/T-1": "one_run", "demo/T-2": "one_run"}


def test_hlf_ac15_a_dry_runs_held_row_is_marked_in_text_and_json(repo: Path) -> None:  # HLF-AC15; AC 7, AC 9
    held(repo, "T-1", 1, "hold_unavailable", at=3, request=CANARY, feedback=CANARY, notes=CANARY)
    log(repo, "T-1", {"kind": "loop_result", "op": "recorded", "reason": "one_run", "fingerprint": fp(1),
                      "dry_run": True}, at=2)
    held(repo, "T-2", 2, "hold_unavailable", at=1)
    held(repo, "T-3", 3, "one_run", at=5)
    log(repo, "T-3", {"kind": "loop_result", "op": "recorded", "reason": "one_run", "fingerprint": fp(3),
                      "dry_run": True}, at=4)
    log(repo, "T-3", {"kind": "loop_result", "op": "recorded", "reason": "never_filed", "fingerprint": fp(3)}, at=3.5)
    text, _ = listed(repo)
    lines = text.strip().splitlines()
    assert lines[0] == "3 held" and len(lines) == 4
    assert [ln.endswith(" dry run") for ln in lines[1:]] == [False, True, False]
    assert CANARY not in text
    doc, _ = listed(repo, "--json")
    assert doc["count"] == 3
    marked = {r["thread"]: r.get("dry_run") for r in doc["held"]}
    assert marked == {"demo/T-1": True, "demo/T-2": None, "demo/T-3": None}
    assert doc["held"][0]["reason"] == "hold_unavailable" and "dry_run" not in doc["held"][0]
    for r in doc["held"]:
        assert set(r) - {"dry_run"} == {"workflow", "thread", "cause", "unit", "reason", "runs"}


def test_hlf_ac8_a_row_of_an_earlier_engine_has_no_mark_and_threads_stay_apart(repo: Path) -> None:  # HLF-AC8
    held(repo, "T-1", 1, "one_run", at=3)
    held(repo, "T-2", 1, "one_run", at=2)
    doc, _ = listed(repo, "--json")
    assert doc["count"] == 2
    assert all(set(r) == {"workflow", "thread", "cause", "unit", "reason", "runs"} and r["runs"] == 2
               for r in doc["held"])
    assert {r["thread"] for r in doc["held"]} == {"demo/T-1", "demo/T-2"}


def test_hlf_ac10_no_host_request_no_write_and_no_text_of_a_run(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # HLF-AC10
    from tempergraph.cli import improve as cli_improve
    from tempergraph.improve import codehost

    calls: list[str] = []

    def host() -> Any:
        calls.append("host")
        raise AssertionError("no code host is built")

    monkeypatch.setattr(cli_improve, "_host", host)
    monkeypatch.setattr(codehost, "GhCodeHost", host)
    held(repo, "T-1", 1, request=CANARY, feedback=CANARY, notes=CANARY, remedy=CANARY)
    evidence = run_dir(state_root_path(repo), "demo", "T-1") / "evidence" / "record.json"
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text(json.dumps({"request": CANARY, "feedback": CANARY, "notes": CANARY}))
    before = hash_tree(state_root_path(repo))
    for argv in ((), ("--json",)):
        code, _doc, err = cli(repo, None, "improve", "held", *argv)
        assert code == 0, err
        out = cli(repo, None, "improve", "held", *argv)
        assert CANARY not in json.dumps(out[1]) and CANARY not in out[2]
    assert not calls and hash_tree(state_root_path(repo)) == before
