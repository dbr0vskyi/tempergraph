"""The reading step's limit on the rows of a triage note: the triage check and its preview refuse a longer list
(specs `parallel-reading`, PRL-B16 to PRL-B19, and `triage`)."""

from __future__ import annotations

import dataclasses
import importlib
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from tempergraph.constants import ExitCode
from tempergraph.package.loader import load_package

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")
routing = importlib.import_module("tgwf_temperspec.routing")
intent = importlib.import_module("test_intent_and_uncertainties")
preview_tests = importlib.import_module("test_triage_preview")
reading = importlib.import_module("test_parallel_reading")


def _rows(count: int, *, covered: bool = False) -> str:
    end = "Covered by ABC-B1 and ABC-AC1" if covered else "Findable"
    return "".join(f"- G{n} spec gap: subject {n}. {end}\n" for n in range(1, count + 1))


def _run_check(tmp_path: Path, note: str, *, preview: bool = False) -> list[Any]:
    path = tmp_path / preview_tests.NOTE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(note, encoding="utf-8")
    return preview_tests._check(tmp_path, preview=preview)


def _form(found: list[Any], status: str = "fail") -> list[Any]:
    return [f for f in found if f.criterion == "ts-tri-form" and f.status == status]


def _items(tmp_path: Path, note: str) -> list[dict[str, str]]:
    path = tmp_path / "note.md"
    path.write_text(note, encoding="utf-8")
    return routing.gap_items(SimpleNamespace(artifact=path, workdir=tmp_path, values={}))


@pytest.mark.parametrize("covered", [False, True])
def test_one_row_over_the_limit_fails_with_both_numbers_and_the_remedy(tmp_path: Path, covered: bool) -> None:
    # AC 1, AC 6, PRL-AC18, PRL-AC21, PRL-AC23
    limit = checks.reading_limit()
    note = intent._note(gaps=_rows(limit + 1, covered=covered))
    (failed,) = _form(_run_check(tmp_path, note))
    assert len(_items(tmp_path, note)) == limit + 1
    assert failed.message == f"the note lists {limit + 1} rows to read and the reading step takes {limit}"
    fix = failed.fix.lower()
    for part in ("merge rows that one reading of the same place answers into one row with one number",
                 "a row already answered as covered with its place", "covered row still counts",
                 "never drop an open question"):
        assert part in fix, part
    assert len(failed.fix) <= 200  # the engine cuts a longer fix


def test_a_note_with_exactly_the_limit_passes_the_form(tmp_path: Path) -> None:
    # AC 5, AC 6, PRL-AC19
    limit = checks.reading_limit()
    found = _run_check(tmp_path, intent._note(uncertainties=intent.U_CODE, gaps=_rows(limit - 1)))
    assert _form(found) == [] and len(_form(found, "pass")) == 1


def test_the_check_follows_the_number_the_workflow_declares(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 2, AC 6, PRL-AC20
    package = importlib.import_module("tgwf_temperspec")  # the latest load: every load of the package imports afresh
    real = package.workflow()
    unit = real.units["read_gap"]
    units = {**real.units, "read_gap": dataclasses.replace(unit, map=dataclasses.replace(unit.map, max_items=3))}
    fixture = dataclasses.replace(real, units=units)
    monkeypatch.setattr(package, "workflow", lambda: fixture)
    (failed,) = _form(_run_check(tmp_path / "over", intent._note(gaps=_rows(4))))
    assert "lists 4 rows" in failed.message and failed.message.endswith("takes 3")
    at = _run_check(tmp_path / "at", intent._note(gaps=_rows(3)))
    assert _form(at) == [] and len(_form(at, "pass")) == 1


def test_the_preview_lists_the_same_finding_as_the_gate(tmp_path: Path) -> None:
    # AC 3, AC 6, PRL-AC22, ts-tri-previewed
    note = intent._note(gaps=_rows(checks.reading_limit() + 1))
    shown = _form(_run_check(tmp_path / "preview", note, preview=True))
    graded = _form(_run_check(tmp_path / "gate", note))
    assert [(f.message, f.fix) for f in shown] == [(f.message, f.fix) for f in graded] != []


def test_the_edited_specs_stay_within_budget_and_define_each_behaviour_once() -> None:
    # AC 7
    texts = [(ROOT / "docs" / "specs" / f"{n}.spec.md").read_text(encoding="utf-8")
             for n in ("parallel-reading", "triage")]
    for text in texts:
        assert len(text.splitlines()) <= 400 and len(text.encode("utf-8")) <= 30_720
    every = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "docs" / "specs").glob("*.spec.md"))
    named = " ".join(re.findall(r"^- PRL-AC\d+ \(([^)]*)\)", every, re.M))
    for number in range(16, 21):
        assert len(re.findall(rf"^### PRL-B{number} ", every, re.M)) == 1, number
        assert re.search(rf"\bPRL-B{number}\b", named), number


def test_the_triage_prompt_says_the_number_the_check_uses_and_how_to_stay_within_it(tmp_path: Path) -> None:
    # AC 4, AC 6, PRL-AC24, ts-tri-told
    prompt = (ROOT / "prompts" / "triage.md").read_text(encoding="utf-8")
    (told,) = [s for s in re.split(r"(?<=\.)\s+|\n", prompt) if "rows to read" in s]
    assert [int(n) for n in re.findall(r"\b\d+\b", told)] == [checks.reading_limit()]
    for part in ("merge rows that one reading of the same place answers into one row with one number",
                 "never drop an open question"):
        assert part in told, part
    ex = reading.Stand()
    reading._run(tmp_path, ex)
    (brief,) = ex.prompts("triage")
    assert told in brief  # the step that writes the note is given the sentence


# -- guards: what the reading step takes does not change --------------------------------------------------------------


def test_the_reading_step_takes_twenty_rows_and_refuses_a_longer_list_unread(tmp_path: Path) -> None:
    # AC 5, PRL-AC16
    unit = SPEC.units["read_gap"]
    assert unit.map is not None and unit.map.max_items == 20
    ex = reading.Stand(gaps=21)
    out = reading._run(tmp_path, ex)
    assert out is not None and out.exit_code is not ExitCode.FINISHED
    assert ex.count("step", "triage") == 1 and ex.count("step", "read_gap") == 0


def test_the_rows_to_read_are_every_gap_row_and_each_readable_question_once(tmp_path: Path) -> None:
    # AC 5, PRL-AC17
    gaps = ("- G1 spec gap: first. Covered by ABC-B1 and ABC-AC1\n- G2 spec gap: second. Findable\n"
            "- G1 spec gap: again. Findable\n")
    routed = ("- U1 limits: how long? Blocks the rule. Route: code\n"
              "- U2 names: which name? Shapes the rule. Route: docs\n"
              "- U3 terms: what is meant? Shapes the rule. Route: source\n"
              "- U4 names: which code? Blocks the rule. Route: owner\n"
              "- U5 failures: what is shown? Detail of the text. Route: plan\n"
              "- U1 limits: and then? Blocks the rule. Route: code\n")
    got = _items(tmp_path, intent._note(uncertainties=routed, gaps=gaps))
    assert [i["id"] for i in got] == ["G1", "G2", "U1", "U2", "U3"]
    assert got[0]["text"] == gaps.splitlines()[0] and "how long?" in got[2]["text"]
