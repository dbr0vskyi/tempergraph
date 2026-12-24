"""`report --loop` names a hold unavailable for passes in a row under its workflow (HLF-B17)."""

from __future__ import annotations

from pathlib import Path

from .conftest import hash_tree
from .test_cli import cli
from .test_loop_hold_streak import FAIL, threads, write_pass


def hold_lines(text: str) -> list[str]:
    return [ln for ln in text.splitlines() if ln.startswith("  hold  ")]


def entry(repo: Path, window: str) -> dict[str, object]:
    doc = cli(repo, None, "report", "--loop", window, "--json")[1]
    (w,) = [w for w in doc["workflows"] if w["workflow"] == "demo"]
    return w


def test_hlf_ac18_the_line_and_member_appear_whatever_the_window(repo: Path) -> None:  # HLF-AC18; AC 3
    root = threads(repo, "P-1", "P-2")
    write_pass(root, "P-1", "2020-01-01T10:00:00.000Z", 0, FAIL)  # older than any window
    write_pass(root, "P-2", "2020-01-01T11:00:00.000Z", 0, FAIL)
    want = {"passes": 2, "since": "2020-01-01T10:00:00.000Z"}
    line = "  hold  demo: unavailable for 2 consecutive passes since 2020-01-01T10:00:00.000Z"
    for window in ("30d", "all"):
        assert entry(repo, window)["hold_unavailable"] == want
        text = cli(repo, None, "report", "--loop", window)[1]
        assert hold_lines(text) == [line]
        lines = text.splitlines()
        assert lines.index(line) > next(i for i, ln in enumerate(lines) if ln.startswith("  time to fix"))


def test_hlf_ac18_nothing_new_without_a_failing_streak(repo: Path) -> None:  # HLF-AC18
    root = threads(repo, "Q-1")
    assert "hold_unavailable" not in entry(repo, "all")
    assert hold_lines(cli(repo, None, "report", "--loop", "all")[1]) == []
    write_pass(root, "Q-1", "2026-11-22T10:00:00.000Z", 0, FAIL)  # a single failing pass
    write_pass(root, "Q-1", "2026-11-22T11:00:00.000Z", 1)
    assert "hold_unavailable" not in entry(repo, "all")
    assert hold_lines(cli(repo, None, "report", "--loop", "all")[1]) == []


def test_hlf_ac19_a_good_pass_removes_the_line_and_nothing_is_written(repo: Path) -> None:  # HLF-AC19; AC 4
    root = threads(repo, "G-1")
    write_pass(root, "G-1", "2026-11-22T10:00:00.000Z", 0, FAIL)
    write_pass(root, "G-1", "2026-11-22T11:00:00.000Z", 0, FAIL)
    before = hash_tree(root)
    assert "hold_unavailable" in entry(repo, "all")
    assert len(hold_lines(cli(repo, None, "report", "--loop", "all")[1])) == 1
    assert hash_tree(root) == before
    write_pass(root, "G-1", "2026-11-22T12:00:00.000Z", 1)
    assert "hold_unavailable" not in entry(repo, "all")
    assert hold_lines(cli(repo, None, "report", "--loop", "all")[1]) == []
