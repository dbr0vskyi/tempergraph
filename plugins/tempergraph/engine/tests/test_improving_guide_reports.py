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


def test_sil_ac70_guide_names_the_verb_its_states_and_reasons() -> None:  # SIL-AC70, AC 4
    text = _text()
    assert "improve reports [--json] [--all-roots]" in text
    for word in ("sent", "waiting", "withheld", *reports.REASONS):
        assert word in text
