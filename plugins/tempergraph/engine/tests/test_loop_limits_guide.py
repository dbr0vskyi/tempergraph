"""The guide says the loop has no limit unless one is set (AC 5), and the decision index shows the replacement (AC 7)."""

from __future__ import annotations

import re
from pathlib import Path

DOCS = Path(__file__).resolve().parents[2] / "docs"
GUIDE = DOCS / "guides" / "improving-workflows.guide.md"
INDEX = DOCS / "adr" / "README.md"
TESTS = Path(__file__).resolve().parent

KEYS = (
    "daily_cap_usd", "loop_min_room_usd", "analysis_cap_usd", "trial_cap_usd",
    "monthly_trial_cap_usd", "review_run_cap_usd", "review_run_share",
    "review_max_sessions", "loop_related_max",
)
NEW = "the-loop-has-no-built-in-limit-on-its-work"
OLD = "the-loop-proposes-for-each-cause-it-finds-in-every-mode"


def _paragraph() -> str:
    paras = [p for p in GUIDE.read_text(encoding="utf-8").split("\n\n")
             if "no limit on its work unless you set one" in p]
    assert len(paras) == 1
    return paras[0]


def _figure(paragraph: str) -> str:
    found = re.search(r"on one machine[^.]*?(\$\s?\d[\d,.]*|\d[\d,.]* USD)", paragraph)
    assert found, "the paragraph holds no cost figure of one machine"
    return found.group(1)


def test_ac_5_one_paragraph_names_the_keys_the_ways_and_a_cost_figure() -> None:
    paragraph = _paragraph()
    for key in KEYS:
        assert key in paragraph, key
    for way in ("improvement", "--set"):
        assert way in paragraph, way
    _figure(paragraph)


def test_ac_5_no_line_names_a_removed_default_and_no_test_holds_the_figure() -> None:
    text = GUIDE.read_text(encoding="utf-8")
    assert "$50" not in text
    assert "analysis.cap_usd" not in text
    figure = _figure(_paragraph())
    own = Path(__file__).resolve()
    for path in TESTS.glob("test_*.py"):
        if path.resolve() != own:
            assert figure not in path.read_text(encoding="utf-8"), path.name


def test_ac_7_the_index_lists_the_replacing_record_and_shows_the_replaced_one() -> None:
    rows = INDEX.read_text(encoding="utf-8").splitlines()
    new_rows = [r for r in rows if r.startswith(f"| [`{NEW}`]")]
    assert len(new_rows) == 1
    assert (DOCS / "adr" / f"{NEW}.adr.md").is_file()
    old_rows = [r for r in rows if r.startswith(f"| [`{OLD}`]")]
    assert len(old_rows) == 1
    assert f"replaced by `{NEW}`" in old_rows[0]
