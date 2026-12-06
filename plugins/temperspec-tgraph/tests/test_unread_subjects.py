"""Task q7b: the writing step accounts for each unread subject and the discovery check and the setup check fail one it
leaves out (URS-AC2 to URS-AC4); the criteria are in the outcome file. `AC <n>` are the task's."""

from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path
from typing import Any

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
EVALS = ROOT / "evals" / "checks"
HAND = "docs/tasks/i1.handoff.md"
EXISTING_SPEC = "docs/specs/config-file.spec.md"
OLD_WORDING = "G2: no finding. No attempt of its reading session left one, so read it yourself."
GAP_LINE = "G2: no finding. No attempt of its reading session left one, so read it yourself."
FOLDER_LINE = "tests: no finding. No attempt of its reading session left one, so read it yourself."


def _copy(src: Path, work: Path) -> None:
    for f in sorted(p for p in src.rglob("*") if p.is_file()):
        target = work / f.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(f.read_bytes())


def _discovery(work: Path, lines: list[str] | None, unread: dict[str, str] | None) -> list[Any]:
    """Run the discovery check on a hand-off that holds `lines` under `Unread subjects` (no section when `None`)."""
    _copy(EVALS / "discovery" / "must-pass" / "2-new-spec", work)
    (work / HAND).parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(work / "handoff.md"), work / HAND)
    if lines is not None:
        text = (work / HAND).read_text(encoding="utf-8")
        section = "## Unread subjects\n\n" + "\n".join(f"- {ln}" for ln in lines) + "\n\n"
        (work / HAND).write_text(text.replace("## Reading list", section + "## Reading list"), encoding="utf-8")
    ctx = CheckContext(unit="discovery", workdir=work, request={"task_id": "i1"},
                       artifacts={"discovery": {"handoff": HAND}}, values={} if unread is None else
                       {"owner_questions": unread}, git=GitFacts(changed_paths=(HAND,)), allow=SPEC.allow_commands,
                       out_dir=work.parent / f"{work.name}.out", deadline_at=time.monotonic() + 60)
    return list(run_check(SPEC.units["discovery"].gate, ctx)[0].findings)


def _setup(work: Path, lines: list[str] | None, unread: dict[str, str] | None) -> list[Any]:
    _copy(EVALS / "setup" / "must-pass" / "2-components", work)
    if lines is not None:
        text = (work / "setup_note.md").read_text(encoding="utf-8")
        section = "## Unread subjects\n\n" + "\n".join(f"- {ln}" for ln in lines) + "\n\n"
        (work / "setup_note.md").write_text(text.replace("## Not covered", section + "## Not covered"),
                                            encoding="utf-8")
    ctx = CheckContext(unit="setup", workdir=work, request={"task_id": "i1"},
                       artifacts={"setup": {"setup_note": "setup_note.md", "overview": "overview.md"}},
                       values={} if unread is None else {"unread_components": unread}, git=GitFacts(),
                       allow=SPEC.allow_commands, out_dir=work.parent / f"{work.name}.out",
                       deadline_at=time.monotonic() + 60)
    return list(run_check(SPEC.units["setup"].gate, ctx)[0].findings)


def _of(found: list[Any], criterion: str) -> list[Any]:
    return [f for f in found if f.criterion == criterion]


def _failed(found: list[Any], criterion: str) -> list[str]:
    return [f.place for f in _of(found, criterion) if f.status == "fail"]


def _gap(lines: list[str] | None, tmp_path: Path, unread: str = GAP_LINE) -> list[Any]:
    return _discovery(tmp_path / "w", lines, {"gap_unread": unread})


# -- the discovery check (URS-AC2) ------------------------------------------------------------------------------------


def test_a_hand_off_with_no_section_fails_the_unread_gap(tmp_path: Path) -> None:  # AC 3, URS-AC2 (URS-B2)
    assert _failed(_gap(None, tmp_path), "ts-dis-unread") == ["G2"]


def test_a_section_with_no_line_led_by_the_gap_fails(tmp_path: Path) -> None:  # AC 3, URS-AC2 (URS-B2)
    found = _gap([f"G1: read it in `{EXISTING_SPEC}`"], tmp_path)
    assert _failed(found, "ts-dis-unread") == ["G2"]


def test_a_path_of_no_file_and_no_reason_fails(tmp_path: Path) -> None:  # AC 3, URS-AC2 (URS-B2)
    assert _failed(_gap(["G2: read in `src/nothing.py`"], tmp_path), "ts-dis-unread") == ["G2"]


def test_because_and_two_more_words_fails(tmp_path: Path) -> None:  # AC 3, URS-AC2 (URS-B2)
    assert _failed(_gap(["G2: stays unread because it dates"], tmp_path), "ts-dis-unread") == ["G2"]


def test_an_existing_file_in_a_code_span_passes(tmp_path: Path) -> None:  # AC 3, URS-AC2 (URS-B2)
    found = _gap([f"G2: an answer let the run go on without an accepted finding; read in `{EXISTING_SPEC}`"], tmp_path)
    assert _failed(found, "ts-dis-unread") == [] and [f.status for f in _of(found, "ts-dis-unread")] == ["pass"]


def test_because_and_three_more_words_passes(tmp_path: Path) -> None:  # AC 3, URS-AC2 (URS-B2)
    found = _gap(["G2: stays unread because nothing in the code depends on it"], tmp_path)
    assert _failed(found, "ts-dis-unread") == [] and [f.status for f in _of(found, "ts-dis-unread")] == ["pass"]


def test_two_unread_gaps_with_one_line_missing_fail_naming_only_the_missing_one(tmp_path: Path) -> None:
    # AC 3, URS-AC2 (URS-B2)
    both = f"{GAP_LINE}\nG3: no finding. No attempt of its reading session left one, so read it yourself."
    found = _gap([f"G2: read in `{EXISTING_SPEC}`"], tmp_path, both)
    assert _failed(found, "ts-dis-unread") == ["G3"]


def test_a_line_led_by_a_longer_id_does_not_account_for_the_gap(tmp_path: Path) -> None:  # AC 3, URS-AC2 (URS-B2)
    found = _gap([f"G20: read in `{EXISTING_SPEC}`"], tmp_path)
    assert _failed(found, "ts-dis-unread") == ["G2"]


# -- the setup check (URS-AC3) ----------------------------------------------------------------------------------------


def _folder(lines: list[str] | None, tmp_path: Path, unread: str = FOLDER_LINE) -> list[Any]:
    return _setup(tmp_path / "w", lines, {"component_unread": unread})


def test_a_setup_note_with_no_line_for_the_folder_fails_naming_it(tmp_path: Path) -> None:
    # AC 3, URS-AC3 (URS-B2)
    assert _failed(_folder(None, tmp_path), "ts-set-unread") == ["tests"]
    assert _failed(_folder(["src: read in `src/tool/main.py`"], tmp_path / "b"), "ts-set-unread") == ["tests"]


def test_a_setup_line_with_an_existing_path_passes(tmp_path: Path) -> None:  # AC 3, URS-AC3 (URS-B2)
    found = _folder(["tests: read in `tests/config_cases.py`"], tmp_path)
    assert [f.status for f in _of(found, "ts-set-unread")] == ["pass"]


def test_a_setup_line_with_because_and_three_more_words_passes(tmp_path: Path) -> None:  # AC 3, URS-AC3 (URS-B2)
    found = _folder(["tests: stays unread because the folder only holds fixtures"], tmp_path)
    assert [f.status for f in _of(found, "ts-set-unread")] == ["pass"]


def test_a_setup_line_with_a_path_of_no_file_and_no_reason_fails(tmp_path: Path) -> None:
    # AC 3, URS-AC3 (URS-B2)
    assert _failed(_folder(["tests: read in `tests/gone.py`"], tmp_path), "ts-set-unread") == ["tests"]


def test_a_folder_whose_id_differs_from_its_name_is_accounted_for_by_its_id(tmp_path: Path) -> None:
    # AC 3, URS-AC3 (URS-B2)
    unread = "my-dir: no finding (the folder is named `my.dir`), so read it yourself."
    ok = _folder(["my-dir: read in `src/tool/main.py`"], tmp_path, unread)
    assert [f.status for f in _of(ok, "ts-set-unread")] == ["pass"]
    assert _failed(_folder(["my.dir: read in `src/tool/main.py`"], tmp_path / "b", unread), "ts-set-unread") == ["my-dir"]


# -- a run with no unread subject (URS-AC4) ---------------------------------------------------------------------------


@pytest.mark.parametrize("value", ["none", None, "no line here leads with an id"])
def test_the_discovery_check_asks_for_nothing_when_no_gap_is_unread(tmp_path: Path, value: str | None) -> None:
    # AC 3, URS-AC4 (URS-B3)
    found = _discovery(tmp_path / "w", None, None if value is None else {"gap_unread": value})
    assert _failed(found, "ts-dis-unread") == [] and all(f.status != "fail" for f in _of(found, "ts-dis-unread"))


@pytest.mark.parametrize("value", ["none", None])
def test_the_setup_check_asks_for_nothing_when_no_folder_is_unread(tmp_path: Path, value: str | None) -> None:
    # AC 3, URS-AC4 (URS-B3)
    found = _setup(tmp_path / "w", None, None if value is None else {"component_unread": value})
    assert _failed(found, "ts-set-unread") == [] and all(f.status != "fail" for f in _of(found, "ts-set-unread"))


def test_a_section_no_subject_needs_fails_nothing(tmp_path: Path) -> None:  # AC 3, URS-AC4 (URS-B3)
    found = _discovery(tmp_path / "w", ["G9: stays unread because nothing reads it"], {"gap_unread": "none"})
    assert _failed(found, "ts-dis-unread") == []


def test_an_earlier_wording_is_read_by_its_leading_id_only(tmp_path: Path) -> None:  # AC 3, URS-AC4 (URS-B3)
    assert _failed(_gap(None, tmp_path, OLD_WORDING), "ts-dis-unread") == ["G2"]
    found = _gap([f"G2: read in `{EXISTING_SPEC}`"], tmp_path / "b", OLD_WORDING)
    assert _failed(found, "ts-dis-unread") == []


# -- the criteria in the outcome file ---------------------------------------------------------------------------------


@pytest.mark.parametrize("step,criterion,spec,check", [
    ("discovery", "ts-dis-unread", "discovery.spec.md", "discovery_check"),
    ("setup", "ts-set-unread", "setup.spec.md", "setup_check")])
def test_the_outcome_file_holds_the_criterion_with_the_text_of_its_spec_row(step: str, criterion: str, spec: str,
                                                                          check: str) -> None:  # AC 3
    outcome = json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))
    crit = next(c for c in outcome["intermediate"][step]["criteria"] if c["id"] == criterion)
    assert crit["severity"] == "blocker" and crit["verified_by"] == "check" and crit["check_method"].strip()
    assert crit["source"] == "created" and crit["verifier"] == {"check": f"tgwf_temperspec.checks:{check}"}
    row = next(ln for ln in (ROOT / "docs" / "specs" / spec).read_text(encoding="utf-8").splitlines()
               if ln.startswith(f"- [ ] {criterion} "))
    assert crit["text"] == re.sub(r"^- \[ \] \S+ ", "", row).strip()


# -- the documents say what the reading pause is and what proceed costs -----------------------------------------------


def _words(path: str) -> str:
    return " ".join((ROOT / path).read_text(encoding="utf-8").lower().split())


def test_the_readme_names_the_reading_pause_the_answers_and_the_cost_of_proceed() -> None:
    # AC 5 (PRL-B16, PRL-B17, PRL-B18, URS-B1)
    text = _words("README.md")
    assert "one pause" in text and "owner's one pause" in text
    assert "reading session" in text and "retry budget" in text
    for answer in ("`proceed`", "`retry`", "`stop`"):
        assert answer in text
    assert "fresh budget" in text and "no writing session" in text
    assert "named unread" in text and "end of the run" in text
    assert "unread subjects" in text


def test_the_answer_skill_names_the_reading_pause_the_answers_and_the_cost_of_proceed() -> None:
    # AC 5 (PRL-B16, PRL-B17, PRL-B18, URS-B1)
    text = _words("skills/answer/SKILL.md")
    assert "reading item" in text and "reading pause" in text
    for answer in ("`proceed`", "`retry`", "`stop`"):
        assert answer in text
    assert "unread subjects" in text and "fresh budget" in text and "no writing session" in text
    assert "after triage and before discovery" not in text
    if "pauses once" in text:
        assert "owner" in text.split("pauses once")[0][-200:] + text.split("pauses once")[1][:200]


def test_the_task_skill_words_the_values_as_the_owner_pause() -> None:
    # AC 5 (PRL-B16, PRL-B18)
    text = _words("skills/task/SKILL.md")
    assert "owner pause" in text and "reading session" in text
    assert "`proceed`" in text and "`retry`" in text and "`stop`" in text
    assert "`never`: no pause" not in text


def test_the_stale_fixture_and_the_removed_unit_are_gone() -> None:  # AC 5 (PRL-B16, PRL-B17, PRL-B18, URS-B1)
    assert "list_components" not in (ROOT / "outcome.json").read_text(encoding="utf-8")
    # the removal deletes the fixture file; an empty folder left behind is not part of the repository
    folder = EVALS / "list_components"
    assert not folder.exists() or not any(p.is_file() for p in folder.rglob("*"))
