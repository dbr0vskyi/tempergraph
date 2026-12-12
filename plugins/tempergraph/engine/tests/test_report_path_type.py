"""The type `path`, a criterion's declared text and the fixed words of the new report lines reach the gate (specs
loop-report-fields LRF-B2, LRF-B7, LRF-B17, loop-report-gate LRG-B1 to LRG-B3, loop-report-requirement-and-place
LRRP-B2). The workflows of the fixtures are engine fixtures that name no real workflow.

Criteria carried by this file: LRG-AC1 (test_lrg_ac1_*), LRF-AC1 (test_lrf_ac1_*); AC 1, AC 2, AC 3 and AC 5 of the task
(the tests say which)."""

from __future__ import annotations

import pytest

from tempergraph.improve import child, issue_context, report_fields, report_gate, report_sets

from .fixtures.workflows import two_step

PATHS = frozenset({"src/a.py", "docs/b.md"})
TEXT = "The output is good"
CREDENTIALS = ["abc123def456ghi789jk", "sk-live-abcdef", "ghp_abcdef123", "xoxb-abcdef", "AKIAIOSFODNN7EXAMPLE",
               "eyJhbGciOiJIUzI1"]
WORDS = ("same", "different", "no_earlier_finding", "too_short", "withheld", "none", "not_recorded")


def test_lrf_ac1_path_is_in_the_closed_list_after_digest() -> None:  # LRF-AC1, AC 2
    types = report_fields.TYPES
    assert "path" in types and types.index("path") == types.index("digest") + 1
    assert len(types) == 12


def test_lrg_ac1_a_path_is_admitted_only_when_it_is_an_allowed_path_of_at_most_200_characters() -> None:  # LRG-AC1, AC 2
    assert report_fields.admit("path", "src/a.py", frozenset(), PATHS) == "src/a.py"
    assert report_fields.admit("path", "src/other.py", frozenset(), PATHS) is None  # not one of the places
    assert report_fields.admit("path", "src/a.py") is None  # no allowed paths: none admitted
    assert report_fields.admit("path", 7, frozenset(), PATHS) is None
    long = "d/" * 99 + "f.py"  # 202 characters
    assert len(long) > 200
    assert report_fields.admit("path", long, frozenset(), frozenset({long})) is None
    ok = "d/" * 98 + "f.py"
    assert len(ok) <= 200
    assert report_fields.admit("path", ok, frozenset(), frozenset({ok})) == ok


@pytest.mark.parametrize("value", CREDENTIALS)
def test_lrg_ac1_a_credential_shaped_path_is_refused_even_when_allowed(value: str) -> None:  # LRG-AC1, AC 5
    assert report_fields.admit("path", value, frozenset(), frozenset({value})) is None
    if report_fields.credential_shaped(f"src/{value}.py"):  # a run of 20 inside a segment (a prefix is a word's start)
        assert report_fields.admit("path", f"src/{value}.py", frozenset(), frozenset({f"src/{value}.py"})) is None
    assert report_fields.credential_shaped("src/abc123def456ghi789jk.py")
    assert report_fields.admit("path", "src/abc123def456ghi789jk.py", frozenset(),
                               frozenset({"src/abc123def456ghi789jk.py"})) is None


def test_lrg_ac1_a_package_text_with_a_declared_set_admits_only_a_declared_text() -> None:  # LRG-AC1, AC 1
    allowed = frozenset({TEXT})
    assert report_fields.admit("package text", TEXT, frozenset(), allowed) == TEXT
    assert report_fields.admit("package text", "A text no package declares", frozenset(), allowed) is None


def test_lrf_ac1_a_declared_text_has_no_twelve_word_or_run_name_rule() -> None:  # LRF-B7, AC 1
    long = "The output holds every section the brief names and states each one in a short sentence of its own"
    assert len(long.split()) > 12
    assert report_fields.admit("package text", long, frozenset(), frozenset({long})) == long
    named = "Reads draft and review"  # `draft` is a name of the run
    assert report_fields.admit("package text", named, frozenset({"draft"}), frozenset({named})) == named
    # without a declared set the fixed-words rules stay
    assert report_fields.admit("package text", long, frozenset()) is None
    assert report_fields.admit("package text", named, frozenset({"draft"})) is None


def test_lrg_ac1_a_declared_text_with_an_at_a_credential_or_over_500_characters_is_refused() -> None:  # LRG-AC1, AC 5
    for bad in ("Mail me@example.com", "x" * 501, *CREDENTIALS, "The key sk-live-abcdef is used"):
        assert report_fields.admit("package text", bad, frozenset(), frozenset({bad})) is None, bad
    ok = "x" * 500
    assert report_fields.admit("package text", ok, frozenset(), frozenset({ok})) == ok


def test_lrg_ac1_a_path_in_a_report_to_another_repository_is_refused_and_admitted_in_the_runs_own() -> None:  # AC 2
    own = report_gate.Collector(names=frozenset())
    own.emit("summary", "place_path", "src/a.py", allowed=PATHS)
    assert report_gate.check(own) is None
    other = report_gate.Collector(names=frozenset(), other_repository=True)
    other.emit("summary", "place_path", "src/a.py", allowed=PATHS)
    assert report_gate.check(other) == ("refused_value", "place_path", "summary")
    again = report_gate.Collector(names=frozenset(), other_repository=True)
    again.emit("comment", "place_path", "src/a.py", allowed=PATHS)
    assert report_gate.check(again) == ("refused_value", "place_path", "comment")


def test_lrg_ac1_a_path_the_places_do_not_hold_or_shaped_like_a_credential_is_refused_in_the_own_repository() -> None:
    # LRG-AC1, AC 2, AC 5
    c = report_gate.Collector(names=frozenset())
    c.emit("summary", "place_path", "src/not-a-place.py", allowed=PATHS)
    assert report_gate.check(c) == ("refused_value", "place_path", "summary")
    c = report_gate.Collector(names=frozenset())
    c.emit("summary", "place_path", "src/abc123def456ghi789jk.py", allowed=frozenset({"src/abc123def456ghi789jk.py"}))
    assert report_gate.check(c) == ("refused_value", "place_path", "summary")


def test_lrg_ac1_a_declared_text_is_read_by_the_gate_against_the_declared_texts() -> None:  # LRG-AC1, AC 1
    ok = report_gate.Collector(names=frozenset())
    ok.emit("summary", "criterion_text", TEXT, allowed=frozenset({TEXT}))
    assert report_gate.check(ok) is None
    bad = report_gate.Collector(names=frozenset())
    bad.emit("summary", "criterion_text", "Some other words", allowed=frozenset({TEXT}))
    assert report_gate.check(bad) == ("refused_value", "criterion_text", "summary")


def test_lrf_ac1_the_new_answer_fields_are_declared_in_the_summary_and_the_comment() -> None:  # LRF-B8, AC 1, AC 2
    for section in ("summary", "comment"):
        assert report_fields.FIELDS[(section, "criterion_text")] == "package text"
        assert report_fields.FIELDS[(section, "place_path")] == "path"
        assert report_fields.FIELDS[(section, "place_line")] == "number"
        assert report_fields.FIELDS[(section, "path_digest")] == "digest"
        assert report_fields.FIELDS[(section, "chars")] == "number"


def test_lrf_ac1_the_fixed_words_of_the_new_lines_are_one_closed_set() -> None:  # LRF-B4, AC 3
    assert frozenset(WORDS) == report_sets.FIXED_WORDS
    for key in ("text_word", "path_word", "digest_word"):
        assert report_sets.closed(key) == report_sets.FIXED_WORDS
        for word in WORDS:
            assert report_fields.admit("enum", word, frozenset(), report_sets.closed(key)) == word
        assert report_fields.admit("enum", "two words", frozenset(), report_sets.closed(key)) is None
        assert report_fields.admit("enum", "elsewhere", frozenset(), report_sets.closed(key)) is None


def test_lrf_ac1_a_unit_named_none_does_not_withhold_the_fixed_word_none() -> None:  # LRF-B7, AC 3
    names = frozenset({"none", "same"})  # an enum word is read against its list, never against the run's names
    assert report_fields.admit("enum", "none", names, report_sets.closed("text_word")) == "none"
    assert report_fields.admit("enum", "same", names, report_sets.closed("path_word")) == "same"
    assert report_fields.admit("engine text", "none", names) is None  # why `engine text` is no fit (LRF-B7)


def test_lrf_ac2_the_ticket_declares_the_criterion_texts_and_the_outputs() -> None:  # LRF-B3, AC 1
    spec = two_step()
    declared = child.declared_names(spec)
    assert declared["texts"] == {"c-file": TEXT, "c-review": TEXT}
    assert set(declared["outputs"]) == {"notes", "verdict"}


def test_lrf_ac2_a_criterion_with_no_text_is_not_in_the_declared_texts() -> None:  # LRF-B3, AC 1
    from dataclasses import replace

    from .fixtures.workflows import crit

    spec = two_step()
    draft = spec.units["draft"]
    assert draft.gate.criteria
    empty = replace(draft, gate=replace(draft.gate, criteria=[crit("c-empty", text="")]))
    declared = child.declared_names(replace(spec, units={**spec.units, "draft": empty}))
    assert "c-empty" not in declared["texts"]


def test_lrf_ac2_the_declared_set_counts_the_outputs_as_ids_and_the_texts_as_none() -> None:  # LRF-B3, AC 1, AC 3
    declared = child.declared_names(two_step())
    names = issue_context.declared_set(declared)
    assert {"notes", "verdict"} <= names
    assert TEXT not in names
    assert "outputs" in issue_context.DECLARED_ID_KEYS and "texts" not in issue_context.DECLARED_ID_KEYS
    assert report_fields.admit("id", "notes", names) == "notes"


def test_lrf_ac2_the_reader_gives_the_texts_of_the_ticket_and_none_for_an_earlier_one() -> None:  # LRF-B17, AC 1
    declared = child.declared_names(two_step())
    assert issue_context.declared_texts(declared) == {"c-file": TEXT, "c-review": TEXT}
    assert issue_context.declared_texts({"workflow": "demo", "criteria": ["c1"]}) == {}
    assert issue_context.declared_texts(None) == {}
    assert issue_context.declared_texts({"texts": "not a map"}) == {}
    assert issue_context.declared_texts({"texts": {"c1": 5, "c2": "", "c3": "Text"}}) == {"c3": "Text"}
