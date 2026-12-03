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


def test_sil_ac73_guide_says_which_exit_output_names_the_reports_and_why_the_default_names_none() -> None:
    # SIL-AC73 (AC 3): `run`, `resume` and `rerun` name them when the loop ends first; the default mode names none
    text = _text()
    assert "exit of `run`, `resume` and `rerun` names them" in text
    assert "on standard error after the outcome line and as `loop`" in text
    assert "`TEMPERGRAPH_LOOP=inline`" in text
    assert "default mode names none" in text and "no report is sent when" in text
    assert "`attention`, `status <thread> --detail` and `improve reports`" in text


def test_sil_ac70_guide_names_the_verb_its_states_and_reasons() -> None:  # SIL-AC70, AC 4
    text = _text()
    assert "improve reports [--json] [--all-roots]" in text
    for word in ("sent", "waiting", "withheld", *reports.REASONS):
        assert word in text
