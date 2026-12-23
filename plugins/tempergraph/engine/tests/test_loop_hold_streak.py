"""`attention` names a hold unavailable for passes in a row (HLF-B14, HLF-B15, HLF-B16)."""

from __future__ import annotations

from pathlib import Path

from tempergraph.docs import append_jsonl
from tempergraph.store.layout import run_dir, state_root_path

from .conftest import hash_tree
from .test_cli import cli
from .test_loop_summary import finished_run


def write_pass(root: Path, task: str, ts: str | None, filed: int, held: dict[str, int] | None = None) -> None:
    rec: dict[str, object] = {"kind": "loop_summary", "thread": f"demo/{task}", "recorded": 0, "filed": filed,
                              "top": [], "review_failed": {}, "held_back": held or {}}
    if ts is not None:
        rec["ts"] = ts
    append_jsonl(run_dir(root, "demo", task) / "loop.jsonl", rec)


FAIL = {"hold_unavailable": 2}


def threads(repo: Path, *tasks: str) -> Path:
    for t in tasks:
        finished_run(repo, t)
    return state_root_path(repo)


def hold_lines(text: str) -> list[str]:
    return [ln for ln in text.splitlines() if ln.startswith("  hold  ")]


def test_hlf_ac16_three_failing_passes_over_threads_give_one_line_and_a_member(repo: Path) -> None:  # HLF-AC16; AC 1
    root = threads(repo, "H-1", "H-2")
    write_pass(root, "H-1", "2026-11-22T10:00:00.000Z", 0, FAIL)
    write_pass(root, "H-2", "2026-11-22T11:00:00.000Z", 0, FAIL)
    write_pass(root, "H-1", "2026-11-22T12:00:00.000Z", 0, FAIL)
    before = hash_tree(root)
    code, doc, _ = cli(repo, None, "attention", "--json")
    assert code == 0 and doc["items"] == []
    (entry,) = doc["loop"]
    assert entry["hold_unavailable"] == {"passes": 3, "since": "2026-11-22T10:00:00.000Z"}
    text = cli(repo, None, "attention")[1]
    assert hold_lines(text) == ["  hold  demo: unavailable for 3 consecutive passes since 2026-11-22T10:00:00.000Z"]
    assert "Nothing is waiting" not in text
    assert hash_tree(root) == before


def test_hlf_ac17_the_rules_of_the_streak(repo: Path) -> None:  # HLF-AC17; AC 2
    root = threads(repo, "R-1", "R-2")
    # a failing pass then a good pass: no word
    write_pass(root, "R-1", "2026-11-22T10:00:00.000Z", 0, FAIL)
    write_pass(root, "R-1", "2026-11-22T11:00:00.000Z", 1)
    assert "hold_unavailable" not in str(cli(repo, None, "attention", "--json")[1]["loop"])
    assert hold_lines(cli(repo, None, "attention")[1]) == []
    # a single newest failing pass: no word
    write_pass(root, "R-2", "2026-11-22T12:00:00.000Z", 0, FAIL)
    assert hold_lines(cli(repo, None, "attention")[1]) == []
    # a pass with nothing filed and nothing held neither ends nor counts
    write_pass(root, "R-2", "2026-11-22T13:00:00.000Z", 0)
    write_pass(root, "R-2", "2026-11-22T14:00:00.000Z", 0, FAIL)
    (entry,) = cli(repo, None, "attention", "--json")[1]["loop"]
    assert entry["hold_unavailable"] == {"passes": 2, "since": "2026-11-22T12:00:00.000Z"}
    # a good pass ends the line at the next read, and nothing is written
    write_pass(root, "R-1", "2026-11-22T15:00:00.000Z", 1)
    before = hash_tree(root)
    doc = cli(repo, None, "attention", "--json")[1]
    assert all("hold_unavailable" not in e for e in doc["loop"])
    assert hold_lines(cli(repo, None, "attention")[1]) == [] and hash_tree(root) == before


def test_hlf_ac17_equal_times_order_by_thread_and_a_summary_without_ts_is_no_pass(repo: Path) -> None:  # HLF-AC17
    root = threads(repo, "E-1", "E-2")
    write_pass(root, "E-2", "2026-11-22T10:00:00.000Z", 1)
    write_pass(root, "E-1", "2026-11-22T10:00:00.000Z", 0, FAIL)  # ordered before E-2's good pass: not newest
    write_pass(root, "E-1", None, 0, FAIL)  # no ts: no pass
    assert hold_lines(cli(repo, None, "attention")[1]) == []
    write_pass(root, "E-1", "2026-11-22T10:00:01.000Z", 0, FAIL)
    assert hold_lines(cli(repo, None, "attention")[1]) == []  # one failing pass after E-2's good pass
    write_pass(root, "E-1", "2026-11-22T10:00:02.000Z", 0, FAIL)
    (entry,) = cli(repo, None, "attention", "--json")[1]["loop"]
    assert entry["hold_unavailable"] == {"passes": 2, "since": "2026-11-22T10:00:01.000Z"}


def test_hlf_ac17_idle_passes_between_and_after_failing_passes(repo: Path) -> None:  # HLF-AC17; AC 2
    root = threads(repo, "I-1")
    write_pass(root, "I-1", "2026-11-22T10:00:00.000Z", 0, FAIL)
    write_pass(root, "I-1", "2026-11-22T11:00:00.000Z", 0, {"hold_unavailable": 0})  # idle: zero counts
    write_pass(root, "I-1", "2026-11-22T12:00:00.000Z", 0, FAIL)
    write_pass(root, "I-1", "2026-11-22T13:00:00.000Z", 0, {"one_run": 0})  # idle
    write_pass(root, "I-1", "2026-11-22T14:00:00.000Z", 0, FAIL)
    write_pass(root, "I-1", "2026-11-22T15:00:00.000Z", 0)  # idle, newest
    (entry,) = cli(repo, None, "attention", "--json")[1]["loop"]
    assert entry["hold_unavailable"] == {"passes": 3, "since": "2026-11-22T10:00:00.000Z"}
    text = cli(repo, None, "attention")[1]
    assert hold_lines(text) == ["  hold  demo: unavailable for 3 consecutive passes since 2026-11-22T10:00:00.000Z"]
    assert "  loop  " not in text and "Nothing is waiting" not in text


def test_hlf_ac17_a_workflow_with_no_summary_has_no_line(repo: Path) -> None:  # HLF-AC17
    threads(repo, "N-1")
    code, doc, _ = cli(repo, None, "attention", "--json")
    assert code == 0 and doc["loop"] == []
