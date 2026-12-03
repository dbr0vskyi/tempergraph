"""A step value over its `max_chars` is refused with a finding, or kept whole when declared so (VAL-B10, VAL-B11)."""

from __future__ import annotations

from tempergraph.api import Value
from tempergraph.render.output import parse_output


def _out(**values: str) -> str:
    return "Done.\n" + "\n".join(f"ARTIFACT {k}: {v}" for k, v in values.items())


def test_val_ac1_a_value_over_its_size_is_refused_with_key_size_written_and_allowed() -> None:
    """VAL-AC1 (VAL-B10), AC 1."""
    out = parse_output(_out(note="x" * 101), {"note": Value(max_chars=100)})
    assert "note" not in out.values
    assert out.issues == ["value_overflow:note:101:100"]
    assert out.overflows == [{"key": "note", "chars": 101, "max_chars": 100, "outcome": "failed"}]


def test_val_ac1_a_value_of_exactly_its_size_is_stored_whole() -> None:
    """VAL-AC1 (VAL-B10), AC 3."""
    out = parse_output(_out(note="x" * 100), {"note": Value(max_chars=100)})
    assert out.values["note"] == "x" * 100
    assert out.issues == []
    assert out.overflows == []


def test_val_ac1_an_optional_value_over_its_size_is_refused_alike() -> None:
    """VAL-AC1 (VAL-B10), AC 1."""
    out = parse_output(_out(note="x" * 101), {"note": Value(max_chars=100, optional=True)})
    assert "note" not in out.values
    assert out.issues == ["value_overflow:note:101:100"]


def test_val_ac1_the_size_is_counted_after_trim() -> None:
    """VAL-AC1 (VAL-B10), AC 1."""
    out = parse_output(_out(note="   " + "x" * 100 + "   "), {"note": Value(max_chars=100)})
    assert out.values["note"] == "x" * 100
    assert out.issues == []


def test_val_ac1_a_value_over_its_size_and_outside_choices_gives_both_findings() -> None:
    """VAL-AC1 (VAL-B10), AC 1."""
    out = parse_output(_out(route="z" * 20), {"route": Value(max_chars=10, choices=["a", "b"])})
    assert out.values == {}
    assert out.issues == ["value_overflow:route:20:10", "value_invalid:route"]


def test_val_ac1_two_over_size_keys_give_one_finding_each() -> None:
    """VAL-AC1 (VAL-B10), AC 1."""
    out = parse_output(_out(a="x" * 11, b="y" * 12), {"a": Value(max_chars=10), "b": Value(max_chars=10)})
    assert out.issues == ["value_overflow:a:11:10", "value_overflow:b:12:10"]
    assert [o["key"] for o in out.overflows] == ["a", "b"]


def test_val_ac7_a_value_declared_keep_is_stored_whole() -> None:
    """VAL-AC7 (VAL-B11), AC 1."""
    out = parse_output(_out(note="  " + "x" * 250 + "  "), {"note": Value(max_chars=100, overflow="keep")})
    assert out.values["note"] == "x" * 250
    assert out.issues == []
    assert out.overflows == [{"key": "note", "chars": 250, "max_chars": 100, "outcome": "kept"}]


def test_val_ac7_a_kept_value_still_meets_its_pattern() -> None:
    """VAL-AC7 (VAL-B11), AC 1."""
    out = parse_output(_out(note="x" * 250), {"note": Value(max_chars=100, overflow="keep", pattern=r"y+")})
    assert out.values == {}
    assert out.issues == ["value_invalid:note"]


def test_val_ac8_a_value_of_exactly_its_size_reports_no_overflow_even_when_kept() -> None:
    """VAL-AC8 (VAL-B12), AC 2."""
    out = parse_output(_out(note="x" * 100), {"note": Value(max_chars=100, overflow="keep")})
    assert out.overflows == []
