"""The table of report fields and its types (spec loop-report-fields, LRF)."""

from __future__ import annotations

import math

import pytest

from tempergraph.improve import report_fields

# Criteria carried by this file: LRF-AC1 (the tests named test_lrf_ac1_*), LRF-AC2 (test_lrf_ac2_*),
# LRF-AC4 (test_lrf_ac4_*).
SECTIONS = ("title", "labels", "summary", "environment", "run", "steps", "run log", "evidence",
            "what was answered", "fingerprint", "remedy", "comment")


def test_lrf_ac1_the_types_are_the_closed_list_of_eleven() -> None:  # LRF-AC1
    assert report_fields.TYPES == ("id", "enum", "number", "flag", "time", "version", "digest", "model name",
                                   "tool name", "engine text", "package text")


def test_lrf_ac1_every_field_has_a_section_and_one_type_of_the_list() -> None:
    assert report_fields.FIELDS
    for (section, name), kind in report_fields.FIELDS.items():
        assert section in SECTIONS, (section, name)
        assert isinstance(name, str) and name
        assert kind in report_fields.TYPES, (section, name, kind)
    assert {s for s, _ in report_fields.FIELDS} == set(SECTIONS)


def test_lrf_ac1_the_named_fields_have_the_types_of_lrf_b2() -> None:
    fields = report_fields.FIELDS
    assert fields[("summary", "unit")] == "id"
    assert fields[("environment", "engine_version")] == "version"
    assert fields[("run", "run_cost_usd")] == "number"
    assert fields[("summary", "first_line")] == "engine text"
    assert fields[("labels", "declared_label")] == "package text"
    assert fields[("labels", "engine_label")] == "engine text"


def test_lrf_ac1_no_field_holds_the_free_text_of_a_run() -> None:
    free = ("request", "prompt", "output", "answer", "judge_answer", "remark", "review_remark", "note", "feedback_text")
    for _section, name in report_fields.FIELDS:
        assert name not in free
    # no type fits free text: every type refuses a sentence of a run
    for kind in report_fields.TYPES:
        assert report_fields.admit(kind, "the model said hello to k4w7 and left", frozenset({"k4w7"})) is None


@pytest.mark.parametrize(("kind", "value", "names"), [
    ("enum", "RETRY", ()),
    ("enum", "x86_64", ()),
    ("model name", "claude-opus-4-5", ()),
    ("tool name", "Read", ()),
    ("version", "0.11.0", ()),
    ("number", 1.25, ()),
    ("flag", "true", ()),
    ("time", "2026-11-25T04:00:00", ()),
    ("digest", "ab12cd34", ()),
    ("id", "a" * 64, ("a" * 64,)),
    ("id", "cites-sources", ("cites-sources",)),
    ("id", "wf/unit-1", ("wf/unit-1",)),
    ("engine text", "Suggested remedy", ("draft",)),
    ("package text", "triage", ("draft",)),
])
def test_lrf_ac2_a_value_its_type_admits_is_written(kind: str, value: object, names: tuple[str, ...]) -> None:
    assert report_fields.admit(kind, value, frozenset(names)) == value


@pytest.mark.parametrize(("kind", "value", "names"), [
    ("id", "k4w7", ()),
    ("id", "k4w7", ("other",)),
    ("id", "a" * 65, ("a" * 65,)),
    ("id", "a/b/c", ("a/b/c",)),
    ("enum", "two words", ()),
    ("enum", "a" * 65, ()),
    ("model name", "claude@opus", ()),
    ("model name", "m" * 65, ()),
    ("tool name", "t" * 65, ()),
    ("version", "1.0 beta", ()),
    ("version", "v1.0", ()),
    ("number", math.inf, ()),
    ("number", math.nan, ()),
    ("number", True, ()),
    ("flag", "yes", ()),
    ("time", "yesterday at noon", ()),
    ("digest", "ab12cdg", ()),
    ("engine text", "Cause draft failed", ("draft",)),
    ("package text", "label k4w7", ("k4w7",)),
])
def test_lrf_ac2_a_value_its_type_does_not_admit_is_refused(kind: str, value: object, names: tuple[str, ...]) -> None:
    assert report_fields.admit(kind, value, frozenset(names)) is None


def test_lrf_ac2_an_unknown_type_admits_nothing() -> None:  # LRF-AC2
    assert report_fields.admit("free text", "hello") is None


def test_lrf_ac4_a_report_of_declared_fields_has_no_undeclared_field() -> None:  # LRF-AC4
    report = {"summary": ["first_line", "cause_code", "unit"], "environment": ["engine_version"],
              "run": ["thread", "run_cost_usd"], "remedy": ["remedy"]}
    assert report_fields.first_undeclared(report) is None


def test_lrf_ac4_the_first_undeclared_field_is_named_with_its_section() -> None:
    report = {"summary": ["first_line", "judge_answer", "other"], "environment": ["engine_version"]}
    assert report_fields.first_undeclared(report) == ("judge_answer", "summary")


def test_lrf_ac4_a_declared_field_under_another_heading_is_undeclared_there() -> None:
    assert ("run", "thread") in report_fields.FIELDS
    assert ("environment", "thread") not in report_fields.FIELDS
    report = {"summary": ["unit"], "environment": ["engine_version", "thread"]}
    assert report_fields.first_undeclared(report) == ("thread", "environment")
