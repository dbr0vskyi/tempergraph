"""What the guide must state and a test can decide: it names every cap the engine declares (AC 5), and the decision
index shows the replacing record and the replaced one (AC 7). Its sentence on the cost of one machine is reviewed, not
tested: a figure written by hand from the store's records has no value a test can check."""

from __future__ import annotations

from pathlib import Path

from tempergraph.settings import LOOP_LIMIT_KEYS

DOCS = Path(__file__).resolve().parents[2] / "docs"
GUIDE = DOCS / "guides" / "improving-workflows.guide.md"
INDEX = DOCS / "adr" / "README.md"
NEW = "the-loop-has-no-built-in-limit-on-its-work"
OLD = "the-loop-proposes-for-each-cause-it-finds-in-every-mode"


def test_ac_5_the_guide_names_every_cap_the_engine_declares() -> None:
    text = GUIDE.read_text(encoding="utf-8")
    assert len(LOOP_LIMIT_KEYS) == 9
    assert [key for key in LOOP_LIMIT_KEYS if key not in text] == []


def test_ac_7_the_index_lists_the_replacing_record_and_shows_the_replaced_one() -> None:
    rows = INDEX.read_text(encoding="utf-8").splitlines()
    new_rows = [r for r in rows if r.startswith(f"| [`{NEW}`]")]
    assert len(new_rows) == 1
    assert (DOCS / "adr" / f"{NEW}.adr.md").is_file()
    old_rows = [r for r in rows if r.startswith(f"| [`{OLD}`]")]
    assert len(old_rows) == 1
    assert f"replaced by `{NEW}`" in old_rows[0]
