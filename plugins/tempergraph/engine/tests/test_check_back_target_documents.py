"""The documents of the back target a check names: the record that replaces the one-target record, the pointer line of
the replaced record and the specs that name the new rule (CBT-AC1, task AC 4)."""

from __future__ import annotations

from .conftest import DOCS

ADR = DOCS / "adr"
NEW = "a-gate-with-no-judge-sends-the-run-back-to-the-target-its-check-names"
OLD = "a-gate-with-no-judge-may-send-the-run-back-with-its-findings"


def read(path) -> str:  # type: ignore[no-untyped-def]
    return path.read_text(encoding="utf-8")


def test_cbt_ac1_the_new_record_restates_what_still_holds() -> None:
    text = read(ADR / f"{NEW}.adr.md").lower()
    context = text.split("## context", 1)[1].split("\n## ", 1)[0]
    assert f"replaces [`{OLD}`]" in context
    decision = text.split("## decision\n", 1)[1].split("\n## ", 1)[0]
    for part in ("no retry", "no model session", "numbered", "loop budget", "environmental", "map's gate"):
        assert part in decision


def test_cbt_ac1_the_replaced_record_holds_its_title_and_one_pointer_line() -> None:  # task AC 4
    lines = [ln for ln in read(ADR / f"{OLD}.adr.md").splitlines() if ln.strip()]
    assert lines[0].startswith("# ")
    assert f"{NEW}.adr.md" in lines[1]
    assert lines[1].startswith("Replaced by")


def test_cbt_ac1_the_specs_name_the_new_rule_and_none_names_the_replaced_record_as_current() -> None:
    specs = DOCS / "specs"
    assert "check-chosen-back-target.spec.md" in read(specs / "gate-and-human.spec.md")
    assert NEW in read(specs / "check-chosen-back-target.spec.md")
    for path in specs.glob("*.spec.md"):
        assert f"{OLD}.adr.md" not in read(path), path.name
