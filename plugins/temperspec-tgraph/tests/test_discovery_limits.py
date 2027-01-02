"""The limits and literal forms the discovery prompts state against the values and words the discovery checks apply
(DIS-B14), the placeholders the prompts render with, and the change note of the package."""

from __future__ import annotations

import importlib
import json
import re
from pathlib import Path
from typing import Any

import pytest
from tempergraph.package.loader import load_package

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts"
PACKAGE = load_package(ROOT)  # loading the package makes its modules importable as `tgwf_temperspec`
checks = importlib.import_module("tgwf_temperspec.checks")
fmt = importlib.import_module("tgwf_temperspec.specfmt")

CHANGE_WORDS = ("no longer", "any more", "anymore", "known limit", "this change", "used to", "as before", "is now",
                "are now")
VAGUE_WORDS = ("fast", "quickly", "robust", "robustly", "secure", "securely", "intuitive", "intuitively",
               "appropriate", "appropriately", "reasonable", "reasonably", "user-friendly", "scalable", "seamless",
               "seamlessly", "correctly", "properly", "as expected")
PLACEHOLDERS = ("TODO", "TBD", "TKTK", "FIXME", "???", "<…>", "<...>")
WORK_VERBS = ("add", "adds", "adding", "fix", "fixes", "support", "supports", "remove", "update", "implement",
              "change")
ISSUE_NAMES = ("issue-12", "gh-12", "#12")

# The source text of each pattern the prompt lists the words of: a change of a pattern fails the test below.
PATTERN_SOURCE = {
    "CHANGE_WORDS": r"\b(no longer|any ?more|known limit|this change|used to|as before|is now|are now)\b",
    "VAGUE": (r"\b(fast|quickly|robust(ly)?|secure(ly)?|intuitive(ly)?|appropriate(ly)?|reasonabl[ey]|"
              r"user-friendly|scalable|seamless(ly)?|correctly|properly|as expected)\b"),
    "PLACEHOLDER": r"\b(TODO|TBD|TKTK|FIXME)\b|\?\?\?|<(…|\.\.\.)>",
    "WORK_VERB": (r"^(?:\d+-)?(add|adds|adding|fix|fixes|support|supports|remove|update|implement|change)"
                  r"(?:-|$)"),
}


def _text(name: str) -> str:
    """A prompt with spacing collapsed and letter case lowered, commas of numbers kept."""
    return " ".join((PROMPTS / name).read_text(encoding="utf-8").split()).lower()


def _joined(words: tuple[str, ...]) -> str:
    return ", ".join(words[:-1]) + " and " + words[-1]


def stated(discovery: str, short: str) -> dict[str, int]:
    """The numbers the two prompts state as a size or a count of their gate's check, each found exactly once."""
    found: dict[str, int] = {}
    one = {
        "spec lines": (discovery, r"a spec has at most ([\d,]+) lines and at most [\d,]+ bytes"),
        "spec bytes": (discovery, r"a spec has at most [\d,]+ lines and at most ([\d,]+) bytes"),
        "statement characters": (discovery, r"a behaviour sentence has at most (\d+) characters"),
        "decision bytes": (discovery, r"a decision record at most ([\d,]+) bytes"),
        "reading items": (short, r"a reading list holds at most (\d+) items"),
    }
    for key, (text, pattern) in one.items():
        matches = re.findall(pattern, text)
        assert len(matches) == 1, (key, matches)
        found[key] = int(matches[0].replace(",", ""))
    return found


def actual() -> dict[str, int]:
    """The values the checks apply now."""
    return {
        "spec lines": fmt.SPEC_CAP_LINES,
        "spec bytes": fmt.SPEC_CAP_BYTES,
        "statement characters": checks.STATEMENT_MAX,
        "decision bytes": fmt.DECISION_CAP_BYTES,
        "reading items": checks.SHORT_READING_MAX,
    }


def test_dis_ac18_each_number_a_prompt_states_equals_the_value_its_check_applies(monkeypatch: pytest.MonkeyPatch) -> None:
    # DIS-AC18, AC 3, AC 6
    discovery, short = _text("discovery.md"), _text("discovery_short.md")
    assert stated(discovery, short) == actual()
    # a change of a number in the prompt is caught
    for old, new in (("400 lines", "401 lines"), ("30,720 bytes; over", "30,721 bytes; over"),
                     ("at most 500 characters", "at most 501 characters"),
                     ("at most 10,240 bytes", "at most 10,241 bytes")):
        assert old in discovery, old
        assert stated(discovery.replace(old, new, 1), short) != actual(), old
    assert "at most 10 items" in short
    assert stated(discovery, short.replace("at most 10 items", "at most 11 items")) != actual()
    # a change of a value in the check is caught
    for module, name in ((fmt, "SPEC_CAP_LINES"), (fmt, "SPEC_CAP_BYTES"), (checks, "STATEMENT_MAX"),
                         (fmt, "DECISION_CAP_BYTES"), (checks, "SHORT_READING_MAX")):
        with monkeypatch.context() as patch:
            patch.setattr(module, name, getattr(module, name) + 1)
            assert stated(discovery, short) != actual(), name


def test_dis_ac17_the_prompts_state_the_words_and_forms_their_checks_apply() -> None:  # DIS-AC17, AC 3, AC 6
    discovery, short = _text("discovery.md"), _text("discovery_short.md")
    raw = (PROMPTS / "discovery.md").read_text(encoding="utf-8")
    # the words the check flags in a line of a spec
    for word in CHANGE_WORDS:
        assert checks.CHANGE_WORDS.search(word), word
    for word in VAGUE_WORDS:
        assert checks.VAGUE.search(word), word
    for word in PLACEHOLDERS:
        assert checks.PLACEHOLDER.search(word), word
    assert checks.ISSUE_REF.search("#12")
    assert ", ".join(CHANGE_WORDS) in discovery
    # the vague words are listed in the spec rule file the prompt names (DIS-B14 allows it), never in the prompt,
    # whose own lint flags them
    assert "`spec.rule.md` lists under behaviours as flagged by the check" in discovery
    rule = " ".join((ROOT / "rules" / "spec.rule.md").read_text(encoding="utf-8").split()).lower()
    assert ", ".join(VAGUE_WORDS[:-1]) + " and " + VAGUE_WORDS[-1] in rule
    assert ", ".join(PLACEHOLDERS[:-1]) + " or " + PLACEHOLDERS[-1] in raw
    # the words the check refuses in the name of a new spec
    for verb in WORK_VERBS:
        assert checks.WORK_VERB.match(f"{verb}-x"), verb
    for name in ISSUE_NAMES:
        assert checks.ISSUE_NAME.search(name), name
    assert ", ".join(WORK_VERBS) in discovery
    assert ", ".join(ISSUE_NAMES[:-1]) + " or " + ISSUE_NAMES[-1] in discovery
    # a change of a pattern fails the test, so the prompt's list is read against the pattern it lists
    for name, source in PATTERN_SOURCE.items():
        assert getattr(checks, name).pattern == source, name
    for pattern in (checks.CHANGE_WORDS, checks.VAGUE, checks.WORK_VERB):
        assert pattern.flags & re.IGNORECASE
    # the headings of the hand-off, the words that end an uncertainty and the form of a reading-list item
    headings = _joined(tuple(h.lower() for h in fmt.HANDOFF_HEADINGS))
    assert headings == "problem, gaps closed, changed documents, decisions, open questions and reading list"
    assert headings in discovery and headings in short
    for word in ("answered:", "owner:", "assumed:"):
        assert word in discovery, word
        assert checks.CLOSED_ROW.search(word), word
    item = "an existing file in a code span, the line ranges or ids in brackets, a colon and one line on why"
    assert item in discovery and item in short


def _placeholders(name: str) -> set[str]:
    return set(re.findall(r"\{([\w.]+)\}", (PROMPTS / name).read_text(encoding="utf-8")))


def test_the_prompts_render_with_the_placeholders_they_had() -> None:  # AC 7
    assert load_package(ROOT).spec is not None
    assert _placeholders("discovery.md") == {"task_id", "triage_note", "settings.conversation", "request",
                                             "adjustment_note", "gap_finding", "answers"}
    assert _placeholders("discovery_short.md") == {"task_id", "triage_note", "request", "adjustment_note"}


def _entries(node: Any, proof: str) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(node, dict):
        if proof in (node.get("proof") or []):
            found.append(node)
        for child in node.values():
            found += _entries(child, proof)
    elif isinstance(node, list):
        for child in node:
            found += _entries(child, proof)
    return found


def test_the_change_notes_hold_one_short_note_for_the_discovery_prompts() -> None:  # AC 7, DIS-AC10
    notes = json.loads((ROOT / "changes" / "0.11.0.json").read_text(encoding="utf-8"))
    entries = _entries(notes, "DIS-AC10")
    assert len(entries) == 1
    entry = entries[0]
    assert len(entry["line"].split()) <= 25
    assert set(entry["proof"]) >= {f"DIS-AC{n}" for n in range(10, 19)}
    assert entry["id"] == "E0.11.0-21"
    assert entry["group"] == "Discovery"
    assert entry["kind"] == "behaviour" and entry["audience"] == "operator"
