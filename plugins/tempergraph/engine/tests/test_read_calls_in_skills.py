"""The operate and run skills name the read calls, forbid hand reads and ask for a finding (SHL-B22 to SHL-B24)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tempergraph.cli.main import COMMANDS, _parser

SKILLS = Path(__file__).resolve().parents[2] / "skills"
NAMES = ("operate", "run")


def text_of(name: str) -> str:
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


def flat(name: str) -> str:
    return re.sub(r"\s+", " ", text_of(name))


def spans(name: str) -> list[str]:
    return [s for s in re.findall(r"`([^`]+)`", text_of(name)) if s.startswith("tempergraph ")]


def options_of(verb: str) -> set[str]:
    parser = _parser()
    sub = next(a for a in parser._actions if isinstance(getattr(a, "choices", None), dict))
    return {o for a in sub.choices[verb]._actions for o in a.option_strings}  # type: ignore[attr-defined]


@pytest.mark.parametrize("name", NAMES)
def test_the_four_read_calls_are_named_as_built_calls(name: str) -> None:  # SHL-AC11
    found = spans(name)
    for call in found:
        verb = call.split()[1]
        assert verb in COMMANDS, call
        if verb in ("status", "why", "events", "logs"):
            for opt in re.findall(r"(--[a-z-]+)", call):
                assert opt in options_of(verb), call

    def has(verb: str, *opts: str, minimum_threads: int = 0) -> bool:
        for call in found:
            parts = call.split()
            if parts[1] != verb or not all(o in call for o in opts):
                continue
            threads = [p for p in parts[2:] if not p.startswith("-") and p.startswith("<")]
            if len(threads) >= minimum_threads:
                return True
        return False

    assert has("status", minimum_threads=2)
    assert has("why", "--decisions")
    assert has("status", "--turn")
    for verb in ("events", "logs"):
        assert has(verb, "--record", "--unit", "--last") or all(
            has(verb, o) for o in ("--record", "--unit", "--last")), verb


@pytest.mark.parametrize("name", NAMES)
def test_engine_files_are_never_read_by_hand(name: str) -> None:  # SHL-AC12
    text = flat(name).lower()
    assert "never read by hand" in text
    assert "last resort" not in text


@pytest.mark.parametrize("name", NAMES)
def test_a_missing_read_is_asked_for_as_a_finding(name: str) -> None:  # SHL-AC13
    text = flat(name).lower()
    assert "finding" in text
    assert "names the file" in text
    assert "answer a verb would give" in text
