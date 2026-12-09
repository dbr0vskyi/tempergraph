"""A `BLOCKED:` line whose only text is `none` is no blocker (PRM-B16, PRM-AC12)."""

from __future__ import annotations

import pytest

from tempergraph.render.output import parse_output

NONE_LINES = ["BLOCKED: none", "BLOCKED: None", "BLOCKED: NONE.", "`BLOCKED: none`", "BLOCKED: `none`"]


@pytest.mark.parametrize("line", NONE_LINES)
def test_a_none_line_is_no_blocker_and_the_other_lines_are_read(line: str) -> None:
    """PRM-AC12"""
    below = parse_output(f"Done.\nARTIFACT a: one.md\n{line}", {"a": "file"})
    assert below.blocked is None
    assert below.artifacts == {"a": "one.md"}
    above = parse_output(f"Done.\n{line}\nARTIFACT a: two.md", {"a": "file"})
    assert above.blocked is None
    assert above.artifacts == {"a": "two.md"}
    assert below.blocked_dropped == 1 and above.blocked_dropped == 1


def test_a_none_line_after_a_text_line_ends_the_tail_as_before() -> None:
    """PRM-AC12"""
    out = parse_output("ARTIFACT a: early.md\nBLOCKED: none\nmore text", {"a": "file"})
    assert out.artifacts == {} and out.blocked is None and out.blocked_dropped == 0


@pytest.mark.parametrize("line,text", [
    ("BLOCKED: none needed", "none needed"),
    ("BLOCKED: n/a", "n/a"),
    ("BLOCKED:", "blocked"),
])
def test_any_other_text_stays_a_blocker(line: str, text: str) -> None:
    """PRM-AC12"""
    out = parse_output(f"x\n{line}", {})
    assert out.blocked == text and out.blocked_dropped == 0


@pytest.mark.parametrize("order", ["real_first", "none_first"])
def test_a_none_line_beside_a_real_blocker_changes_nothing(order: str) -> None:
    """PRM-AC12"""
    lines = ["BLOCKED: need the key", "BLOCKED: none"]
    if order == "none_first":
        lines.reverse()
    out = parse_output("x\n" + "\n".join(lines), {})
    assert out.blocked == "need the key"


def test_a_none_line_beside_an_upstream_claim() -> None:
    """PRM-AC12"""
    ok = parse_output("x\nUPSTREAM draft: wrong file\nBLOCKED: none", {}, upstream_allowed=("draft",))
    assert ok.upstream == ("draft", "wrong file") and ok.blocked is None
    ok2 = parse_output("x\nBLOCKED: none\nUPSTREAM draft: wrong file", {}, upstream_allowed=("draft",))
    assert ok2.upstream == ("draft", "wrong file") and ok2.blocked is None
    bad = parse_output("x\nBLOCKED: none\nUPSTREAM plan: wrong", {}, upstream_allowed=("draft",))
    assert bad.upstream is None and bad.blocked == "upstream claim on plan: wrong"
