"""The improving-workflows guide shows the notice text and the verb that lists reports (task AC 4)."""

from __future__ import annotations

from pathlib import Path

from tempergraph.improve import reports

GUIDE = Path(__file__).resolve().parents[2] / "docs" / "guides" / "improving-workflows.guide.md"


def _text() -> str:
    return GUIDE.read_text(encoding="utf-8")


def test_sil_ac67_guide_quotes_the_notice_constant() -> None:  # SIL-AC67, AC 4
    shown = reports.NOTICE.format(repositories="<repositories>")
    assert shown in _text()


def test_sil_ac67_guide_names_each_switch_and_the_loop_off_effect() -> None:  # SIL-AC67, AC 4
    text = _text()
    for word in ("--dry-run", "loop_dry_run", "TEMPERGRAPH_AUTONOMY=record", "TEMPERGRAPH_LOOP=off"):
        assert word in text
    assert "no summary, notice or row" in text


def test_sil_ac75_guide_quotes_the_exit_line_and_says_where_the_reports_are_named_afterwards() -> None:
    # SIL-AC75, SIL-AC73 (AC 3): the default exit says the loop files after it; the reads name the reports later
    text = _text()
    assert reports.EXIT_LINE.format(repositories="<repositories>") in text
    assert "that output cannot name a report: none is sent yet" in text
    assert "`tempergraph attention`, `status <thread>`" in text and "`improve reports` name each report" in text
    assert "`TEMPERGRAPH_LOOP=inline`" in text and "names them itself" in text
    assert "on standard error after the outcome line and as `loop`" in text


def test_sil_ac70_guide_names_the_verb_its_states_and_reasons() -> None:  # SIL-AC70, AC 4
    text = _text()
    assert "improve reports [--json] [--all-roots]" in text
    for word in ("sent", "waiting", "withheld", "unit, thread and time", reports.RESULT, *reports.REASONS):
        assert word in text


def test_guide_names_the_local_report_verb_and_that_each_report_names_it() -> None:  # AC 1, AC 2 (LFR-B1, LFR-B9)
    text = _text()
    assert "improve reports show <thread> <finding> [--json]" in text
    paragraph = next(p for p in text.split("\n\n") if "improve reports show <thread> <finding> [--json]" in p)
    assert "## Steps to reproduce" in paragraph
    assert "ids, enums, numbers and versions only" in text
