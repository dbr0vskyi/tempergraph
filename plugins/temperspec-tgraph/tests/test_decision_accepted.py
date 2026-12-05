"""Task i325: the discovery check reads a changed decision record by the run's base commit. An accepted record (the base
holds it, no other base record says in its `Context` that it replaces it) gains only a pointer line (ts-dis-adrbody);
every other changed record is read for every section (ts-dis-adrform, ts-dis-adrlead). A preview gives the gate's
findings (ts-dis-previewed). `AC <n>` are the task's."""

from __future__ import annotations

import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
PASSING = ROOT / "evals" / "checks" / "discovery" / "must-pass" / "2-new-spec"
HAND = "docs/tasks/i1.handoff.md"
OLD = "docs/adr/the-older-choice.adr.md"
OTHER = "docs/adr/another-older-choice.adr.md"
NEW = "docs/adr/the-newer-choice.adr.md"
POINTER = "Rules now live in `docs/specs/overview.spec.md`."

OLD_TEXT = """# The older choice

## Context

Some history of the choice, in the older table form.

## Decision

Use the older way.

## Supersedes

| Record | Reason |
|---|---|
| none | none |
"""
OTHER_TEXT = OLD_TEXT.replace("The older choice", "Another older choice")


def _git(work: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=work, check=True,
                          capture_output=True, text=True).stdout.strip()


def _write(work: Path, path: str, text: str) -> None:
    (work / path).parent.mkdir(parents=True, exist_ok=True)
    (work / path).write_bytes(text.encode("utf-8"))


def _repo(work: Path, records: dict[str, str]) -> str:
    """A repository whose base commit holds `records`; the hand-off of a passing run is written after it."""
    work.mkdir(parents=True, exist_ok=True)
    _git(work, "init", "-q")
    _write(work, "README.md", "base\n")
    for path, text in records.items():
        _write(work, path, text)
    _git(work, "add", "-A")
    _git(work, "commit", "-q", "-m", "base")
    base = _git(work, "rev-parse", "HEAD")
    for f in sorted(p for p in PASSING.rglob("*") if p.is_file()):
        target = work / f.relative_to(PASSING)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(f.read_bytes())
    if (work / "handoff.md").exists():
        (work / HAND).parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(work / "handoff.md"), work / HAND)
    return base


def _run(work: Path, *changed: str, base: str = "", own: str = "", preview: bool = False,
         git: GitFacts | None = None) -> list[Any]:
    arts = {} if preview else {"handoff": HAND}
    facts = git or GitFacts(base=base, own_base=own, changed_paths=(HAND, *changed))
    ctx = CheckContext(unit="discovery", workdir=work, request={"task_id": "i1"}, artifacts={"discovery": arts},
                       git=facts, allow=SPEC.allow_commands, out_dir=work.parent / f"{work.name}.out",
                       deadline_at=time.monotonic() + 60, preview=preview)
    return list(run_check(SPEC.units["discovery"].gate, ctx)[0].findings)


def _named(found: list[Any], criterion: str) -> list[Any]:
    return [f for f in found if f.criterion == criterion]


def _under_title(text: str, line: str) -> str:
    title, rest = text.split("\n", 1)
    return f"{title}\n\n{line}\n{rest}"


def _body_fail(work: Path, text: str, path: str = OLD, base_text: str = OLD_TEXT, tmp: Path | None = None) -> list[Any]:
    _write(work, path, text)
    return [f for f in _named(_run(work, path, base=_git(work, "rev-parse", "HEAD")), "ts-dis-adrbody")
            if f.status == "fail"]


# -- AC 1: only the pointer line passes ---------------------------------------------------------------------------


def test_an_accepted_record_that_gained_one_pointer_line_passes(tmp_path: Path) -> None:
    # AC 1, ts-dis-adrbody
    base = _repo(tmp_path, {OLD: OLD_TEXT})
    _write(tmp_path, OLD, _under_title(OLD_TEXT, POINTER))
    found = _run(tmp_path, OLD, base=base)
    assert [f.status for f in _named(found, "ts-dis-adrbody")] == ["pass"]
    assert [f.status for f in _named(found, "ts-dis-adrform")] == ["n_a"]
    assert [f.status for f in _named(found, "ts-dis-adrlead")] == ["n_a"]


def test_the_pointer_criterion_passes_only_a_record_changed_by_that_line(tmp_path: Path) -> None:
    # AC 1, ts-dis-adrpointer
    base = _repo(tmp_path, {OLD: OLD_TEXT, OTHER: OTHER_TEXT})
    _write(tmp_path, OLD, _under_title(OLD_TEXT, POINTER))
    found = _run(tmp_path, OLD, base=base)
    assert [f.status for f in _named(found, "ts-dis-adrpointer")] == ["pass"]
    _write(tmp_path, OLD, OLD_TEXT.replace("Use the older way.", "Use another way."))
    assert [f.status for f in _named(_run(tmp_path, OLD, base=base), "ts-dis-adrpointer")] == ["n_a"]
    assert [f.status for f in _named(_run(tmp_path, OLD, base=base), "ts-dis-adrbody")] == ["fail"]


def test_the_pointer_criterion_is_n_a_without_an_accepted_record(tmp_path: Path) -> None:
    # AC 1, ts-dis-adrpointer
    base = _repo(tmp_path, {})
    assert [f.status for f in _named(_run(tmp_path, base=base), "ts-dis-adrpointer")] == ["n_a"]


def test_a_pointer_to_a_decision_record_passes_too(tmp_path: Path) -> None:
    # AC 1, ts-dis-adrbody
    base = _repo(tmp_path, {OLD: OLD_TEXT})
    _write(tmp_path, OLD, _under_title(OLD_TEXT, "Replaced by `docs/adr/the-newer-choice.adr.md`."))
    assert [f.status for f in _named(_run(tmp_path, OLD, base=base), "ts-dis-adrbody")] == ["pass"]


def test_an_unchanged_accepted_record_passes(tmp_path: Path) -> None:
    # AC 1, ts-dis-adrbody
    base = _repo(tmp_path, {OLD: OLD_TEXT})
    found = _run(tmp_path, OLD, base=base)
    assert [f.status for f in _named(found, "ts-dis-adrbody")] == ["pass"]
    assert not [f for f in found if f.criterion in ("ts-dis-adrform", "ts-dis-adrbody") and f.status == "fail"]


def test_two_accepted_records_are_judged_each_alone(tmp_path: Path) -> None:
    # AC 1, AC 2, ts-dis-adrbody
    base = _repo(tmp_path, {OLD: OLD_TEXT, OTHER: OTHER_TEXT})
    _write(tmp_path, OLD, _under_title(OLD_TEXT, POINTER))
    _write(tmp_path, OTHER, OTHER_TEXT.replace("Use the older way.", "Use another way."))
    fails = [f for f in _named(_run(tmp_path, OLD, OTHER, base=base), "ts-dis-adrbody") if f.status == "fail"]
    assert [f.place.split(":")[0] for f in fails] == [OTHER]


def test_the_base_copy_is_read_at_the_own_base_of_a_retry(tmp_path: Path) -> None:
    # AC 1, ts-dis-adrbody
    first = _repo(tmp_path, {OLD: OLD_TEXT})
    _write(tmp_path, OLD, _under_title(OLD_TEXT, POINTER))
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "pointer")
    own = _git(tmp_path, "rev-parse", "HEAD")
    assert [f.status for f in _named(_run(tmp_path, OLD, base=first, own=own), "ts-dis-adrbody")] == ["pass"]
    # read at the engine's base instead, the same file is a pointer line against its base copy and still passes
    assert [f.status for f in _named(_run(tmp_path, OLD, base=first), "ts-dis-adrbody")] == ["pass"]


# The pointer lines two runs wrote under the title of an accepted record, as they wrote them: a link in the middle of
# a sentence that goes on after it. `D1_TEXT` is the head of the older record of the first, in its table form.
D1 = "docs/adr/a-relayed-decision-counts-as-a-persons-only-with-host-turn-evidence.adr.md"
D1_TEXT = """# A relayed decision counts as a person's only with turn evidence from the host

| | |
|---|---|
| Status | proposed |
| Date | 2026-11-20 |
| Supersedes | — |

## Context

Only a person decides a pause, and a relayed answer would look like an agent's own decision.

## Decision

We will record a decider apart from the caller on every deciding call.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Relay backed by the host's person-turn event (chosen) | No extra step for the person | Needs the plugin's hook |
"""
D1_POINTER = (
    "Replaced by [`a-decision-given-through-an-interface-made-for-people-is-a-persons`]"
    "(a-decision-given-through-an-interface-made-for-people-is-a-persons.adr.md), which restates this record's rule "
    "for a relayed decision unchanged and adds the interface case. This record stays as it was accepted and holds "
    "the reasons.")
D2_POINTER = (
    "Replaced by [`loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate`]"
    "(loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md), which restates this record's "
    "rules on the cause key, the read from the label list and the body built from fixed record keys unchanged, and "
    "allows one scanned cause sentence beside them. This record stays as it was accepted and holds the reasons.")
SPEC_POINTER = "The rules of this record are now stated in [the overview](../specs/overview.spec.md) (OVR-B8)."


@pytest.mark.parametrize("pointer", [D1_POINTER, D2_POINTER, SPEC_POINTER])
def test_a_pointer_line_as_a_run_writes_it_passes_on_the_older_table_form(tmp_path: Path, pointer: str) -> None:
    # AC 1, AC 4, ts-dis-adrpointer, ts-dis-adrbody
    base = _repo(tmp_path, {D1: D1_TEXT})
    _write(tmp_path, D1, _under_title(D1_TEXT, pointer))
    found = _run(tmp_path, D1, base=base)
    assert [f.status for f in _named(found, "ts-dis-adrbody")] == ["pass"], _named(found, "ts-dis-adrbody")
    assert [f.status for f in _named(found, "ts-dis-adrpointer")] == ["pass"]
    assert [f.status for f in _named(found, "ts-dis-adrform")] == ["n_a"]


@pytest.mark.parametrize("line", [
    "## Superseded by `docs/adr/the-newer-choice.adr.md`",
    "| Replaced by | `docs/adr/the-newer-choice.adr.md` |",
])
def test_a_heading_or_a_table_row_that_names_a_record_is_not_a_pointer_line(tmp_path: Path, line: str) -> None:
    # AC 2, ts-dis-adrbody
    _repo(tmp_path, {OLD: OLD_TEXT})
    _assert_body_finding(_body_fail(tmp_path, _under_title(OLD_TEXT, line)))


# -- AC 2: any other change fails ---------------------------------------------------------------------------------


def _assert_body_finding(found: list[Any]) -> None:
    assert len(found) == 1, found
    f = found[0]
    assert f.place.startswith(f"{OLD}:") and f.place.split(":")[1].isdigit()
    assert OLD in f.message and "body is not edited" in f.message
    for part in ("restore", "pointer line", "replaces"):
        assert part in f.fix, f.fix


def test_a_changed_body_line_fails_with_the_body_finding(tmp_path: Path) -> None:
    # AC 2, ts-dis-adrbody
    _repo(tmp_path, {OLD: OLD_TEXT})
    found = _body_fail(tmp_path, OLD_TEXT.replace("Use the older way.", "Use the newer way."))
    _assert_body_finding(found)


def test_a_removed_line_fails(tmp_path: Path) -> None:
    # AC 2, ts-dis-adrbody
    _repo(tmp_path, {OLD: OLD_TEXT})
    _assert_body_finding(_body_fail(tmp_path, OLD_TEXT.replace("Use the older way.\n", "")))


def test_a_moved_line_fails(tmp_path: Path) -> None:
    # AC 2, ts-dis-adrbody
    _repo(tmp_path, {OLD: OLD_TEXT})
    moved = OLD_TEXT.replace("## Decision\n\nUse the older way.\n\n", "").replace(
        "## Context\n", "## Decision\n\nUse the older way.\n\n## Context\n")
    _assert_body_finding(_body_fail(tmp_path, moved))


def test_a_second_added_line_fails(tmp_path: Path) -> None:
    # AC 2, ts-dis-adrbody
    _repo(tmp_path, {OLD: OLD_TEXT})
    _assert_body_finding(_body_fail(tmp_path, _under_title(OLD_TEXT, POINTER + "\nAnd a note."), ))


def test_a_pointer_line_not_directly_under_the_title_fails(tmp_path: Path) -> None:
    # AC 2, ts-dis-adrbody
    _repo(tmp_path, {OLD: OLD_TEXT})
    _assert_body_finding(_body_fail(tmp_path, OLD_TEXT.replace("## Decision\n", POINTER + "\n\n## Decision\n")))


def test_a_line_that_names_no_spec_or_record_is_not_a_pointer(tmp_path: Path) -> None:
    # AC 2, ts-dis-adrbody
    _repo(tmp_path, {OLD: OLD_TEXT})
    _assert_body_finding(_body_fail(tmp_path, _under_title(OLD_TEXT, "A remark about nothing.")))


def test_a_changed_final_newline_fails(tmp_path: Path) -> None:
    # AC 2, ts-dis-adrbody
    _repo(tmp_path, {OLD: OLD_TEXT})
    _assert_body_finding(_body_fail(tmp_path, OLD_TEXT.rstrip("\n")))


def test_a_rewrite_to_the_ten_section_form_fails_and_is_not_an_adrform_failure(tmp_path: Path) -> None:
    # AC 2, ts-dis-adrbody
    _repo(tmp_path, {OLD: OLD_TEXT})
    good = (PASSING.parents[1] / "must-pass" / "4-new-decision" / "docs" / "adr"
            / "config-errors-go-to-standard-error.adr.md").read_text(encoding="utf-8")
    _write(tmp_path, OLD, good)
    found = _run(tmp_path, OLD, base=_git(tmp_path, "rev-parse", "HEAD"))
    assert [f.status for f in _named(found, "ts-dis-adrbody")] == ["fail"]
    assert not [f for f in _named(found, "ts-dis-adrform") if f.status == "fail"]


# -- AC 3: every other record is read as before -------------------------------------------------------------------


def test_a_record_the_run_created_is_read_for_every_section(tmp_path: Path) -> None:
    # AC 3, ts-dis-adrform, ts-dis-adrlead
    base = _repo(tmp_path, {OLD: OLD_TEXT})
    _write(tmp_path, NEW, OLD_TEXT.replace("older", "newer"))
    found = _run(tmp_path, NEW, base=base)
    said = " ".join(f.message for f in _named(found, "ts-dis-adrform") if f.status == "fail")
    assert "`## Forces` is missing" in said or "`## Options considered` is missing" in said, said
    assert [f.status for f in _named(found, "ts-dis-adrbody")] == ["n_a"]


def test_a_created_record_that_says_it_replaces_leaves_the_older_one_accepted(tmp_path: Path) -> None:
    # AC 3, ts-dis-adrform
    base = _repo(tmp_path, {OLD: OLD_TEXT})
    _write(tmp_path, OLD, _under_title(OLD_TEXT, "Replaced by `docs/adr/the-newer-choice.adr.md`."))
    _write(tmp_path, NEW, OLD_TEXT.replace("Some history", f"This replaces `{OLD}`. Some history"))
    found = _run(tmp_path, OLD, NEW, base=base)
    assert [f.status for f in _named(found, "ts-dis-adrbody")] == ["pass"]
    assert any(f.status == "fail" and f.place.startswith(NEW) for f in _named(found, "ts-dis-adrform"))
    assert not any(f.place.startswith(OLD) for f in found if f.criterion == "ts-dis-adrform")


def test_a_base_record_that_another_base_record_replaces_is_read_for_every_section(tmp_path: Path) -> None:
    # AC 3, ts-dis-adrform, ts-dis-adrlead
    newer = OLD_TEXT.replace("older", "newer").replace("Some history", f"This supersedes `{OLD}`. Some history")
    base = _repo(tmp_path, {OLD: OLD_TEXT, NEW: newer})
    _write(tmp_path, OLD, _under_title(OLD_TEXT, POINTER))
    found = _run(tmp_path, OLD, base=base)
    assert [f.status for f in _named(found, "ts-dis-adrbody")] == ["n_a"]
    assert any(f.status == "fail" and f.place.startswith(OLD) for f in _named(found, "ts-dis-adrform"))


def test_a_supersedes_row_outside_the_context_replaces_nothing(tmp_path: Path) -> None:
    # AC 3, ts-dis-adrform
    newer = OLD_TEXT.replace("older", "newer").replace("| none | none |", f"| `{OLD}` | replaced |")
    base = _repo(tmp_path, {OLD: OLD_TEXT, NEW: newer})
    _write(tmp_path, OLD, _under_title(OLD_TEXT, POINTER))
    found = _run(tmp_path, OLD, base=base)
    assert [f.status for f in _named(found, "ts-dis-adrbody")] == ["pass"]


def _body_status(work: Path, path: str, text: str, base: str) -> list[str]:
    _write(work, path, text)
    return [f.status for f in _named(_run(work, path, base=base), "ts-dis-adrbody")]


A_TO_B = "Stands beside `docs/adr/the-newer-choice.adr.md`, which draws the other boundary."
B_TO_A = "Stands beside `docs/adr/the-older-choice.adr.md`, which draws the other boundary."


def _newer(context: str) -> str:
    """The newer record, whose `Context` is `context`."""
    return OLD_TEXT.replace("# The older choice", "# The newer choice").replace(
        "Some history of the choice, in the older table form.", context)


def _beside_pair(context: str) -> dict[str, str]:
    newer = _newer(context)
    return {OLD: _under_title(OLD_TEXT, A_TO_B), NEW: _under_title(newer, B_TO_A)}


@pytest.mark.parametrize("context", [
    "This does not replace `docs/adr/the-older-choice.adr.md`; it draws a boundary beside it.",
    "This replaces [the older record](the-older-choice.adr.md) in no part.",
    "This replaces `docs/adr/the-older-choice.adr.md` in no part.",
])
def test_two_records_whose_pointer_lines_name_each_other_are_both_accepted(tmp_path: Path, context: str) -> None:
    # ABH-AC10, AC 2
    records = _beside_pair(context)
    base = _repo(tmp_path, records)
    assert _body_status(tmp_path, OLD, _under_title(records[OLD], POINTER), base) == ["pass"]
    assert _body_status(tmp_path, NEW, _under_title(records[NEW], POINTER), base) == ["pass"]


def test_a_pointer_to_a_record_with_no_pointer_back_leaves_it_replaced(tmp_path: Path) -> None:
    # ABH-AC10, AC 2
    records = _beside_pair("This replaces [the older record](the-older-choice.adr.md) whole.")
    records[OLD] = OLD_TEXT
    base = _repo(tmp_path, records)
    assert _body_status(tmp_path, OLD, _under_title(OLD_TEXT, POINTER), base) == ["n_a"]


@pytest.mark.parametrize("target", [
    "[the older record](docs/adr/the-older-choice.adr.md)",
    "[the older record](the-older-choice.adr.md)",
    "[the older record](the-older-choice.adr.md#decision)",
    "`docs/adr/the-older-choice.adr.md`",
    "`the-older-choice.adr.md`",
    "`docs/adr/the-older-choice.adr.md#decision`",
])
def test_a_context_replaces_only_the_record_named_after_replaces(tmp_path: Path, target: str) -> None:
    # ABH-AC11, AC 2
    context = f"This replaces {target}. It builds on `docs/adr/another-older-choice.adr.md` and keeps it."
    newer = _newer(context)
    base = _repo(tmp_path, {OLD: OLD_TEXT, OTHER: OTHER_TEXT, NEW: newer})
    assert _body_status(tmp_path, OLD, _under_title(OLD_TEXT, POINTER), base) == ["n_a"]
    assert _body_status(tmp_path, OTHER, _under_title(OTHER_TEXT, POINTER), base) == ["pass"]


@pytest.mark.parametrize("context", [
    "This replaces the record [the older record](the-older-choice.adr.md) whole.",
    "This replaces the decision record `docs/adr/the-older-choice.adr.md` whole.",
    "This supersedes the record `the-older-choice.adr.md`.",
    "This replaces [the older record](<the-older-choice.adr.md>) whole.",
    "This replaces [the older record](<docs/adr/the-older-choice.adr.md#decision>) whole.",
    "This supersedes [the older record]( <the-older-choice.adr.md> \"The older choice\").",
    "It neither changes `docs/adr/another-older-choice.adr.md` nor keeps it apart; it replaces `the-older-choice.adr.md`.",
])
def test_a_replacement_written_with_the_record_or_an_angle_link_is_read_as_one(tmp_path: Path, context: str) -> None:
    # ABH-AC11, AC 2: the forms a writer uses for a replacement, each read from the link or the code span
    base = _repo(tmp_path, {OLD: OLD_TEXT, OTHER: OTHER_TEXT, NEW: _newer(context)})
    assert _body_status(tmp_path, OLD, _under_title(OLD_TEXT, POINTER), base) == ["n_a"]
    assert _body_status(tmp_path, OTHER, _under_title(OTHER_TEXT, POINTER), base) == ["pass"]


@pytest.mark.parametrize("context", [
    "This record neither replaces [the older record](the-older-choice.adr.md) nor changes it.",
    "This record neither replaces `docs/adr/the-older-choice.adr.md` nor supersedes `docs/adr/another-older-choice.adr.md`.",
    "It never supersedes [the older record](the-older-choice.adr.md).",
    "It never replaces the record `docs/adr/the-older-choice.adr.md`.",
    "It NEVER  supersedes [the older record](<the-older-choice.adr.md>).",
    "It limits one case and neither\nreplaces `the-older-choice.adr.md` nor restates it.",
])
def test_neither_replaces_and_never_supersedes_leave_the_named_record_accepted(tmp_path: Path, context: str) -> None:
    # ABH-AC11, AC 2: with no pointer lines in either record, the named record stays accepted
    base = _repo(tmp_path, {OLD: OLD_TEXT, OTHER: OTHER_TEXT, NEW: _newer(context)})
    assert _body_status(tmp_path, OLD, _under_title(OLD_TEXT, POINTER), base) == ["pass"]
    assert _body_status(tmp_path, OTHER, _under_title(OTHER_TEXT, POINTER), base) == ["pass"]


def test_a_record_that_denies_one_replacement_and_states_another_replaces_only_the_second(tmp_path: Path) -> None:
    # ABH-AC11, AC 2: the negation holds for the verb it stands before, not for the sentence
    context = ("This never replaces `docs/adr/another-older-choice.adr.md`. "
               "It replaces [the older record](the-older-choice.adr.md) whole.")
    base = _repo(tmp_path, {OLD: OLD_TEXT, OTHER: OTHER_TEXT, NEW: _newer(context)})
    assert _body_status(tmp_path, OLD, _under_title(OLD_TEXT, POINTER), base) == ["n_a"]
    assert _body_status(tmp_path, OTHER, _under_title(OTHER_TEXT, POINTER), base) == ["pass"]


def test_a_record_it_says_it_does_not_replace_and_a_table_row_stay_accepted(tmp_path: Path) -> None:
    # ABH-AC11, AC 2
    context = f"This does not replace `{OLD}`. Some history."
    newer = _newer(context)
    newer = newer.replace("| none | none |", f"| `{OLD}` | replaced |")
    base = _repo(tmp_path, {OLD: OLD_TEXT, NEW: newer})
    assert _body_status(tmp_path, OLD, _under_title(OLD_TEXT, POINTER), base) == ["pass"]


SECOND = "Also read `docs/specs/overview.spec.md` for the rules."


def _held() -> str:
    return _under_title(OLD_TEXT, POINTER)


def test_a_second_pointer_line_directly_under_the_first_passes(tmp_path: Path) -> None:
    # ts-dis-adrpointer, ts-dis-adrbody, AC 2
    base = _repo(tmp_path, {OLD: _held()})
    title, rest = _held().split("\n", 1)
    text = f"{title}\n\n{SECOND}\n{rest}"
    assert _body_status(tmp_path, OLD, text, base) == ["pass"]
    found = _run(tmp_path, OLD, base=base)
    assert [f.status for f in _named(found, "ts-dis-adrpointer")] == ["pass"]
    text = _held().replace(POINTER + "\n", POINTER + "\n\n" + SECOND + "\n", 1)
    assert _body_status(tmp_path, OLD, text, base) == ["pass"]


@pytest.mark.parametrize("edit", ["no blank line", "under a section", "names no path"])
def test_a_second_line_that_is_not_a_set_apart_pointer_line_still_fails(tmp_path: Path, edit: str) -> None:
    # ts-dis-adrpointer, ts-dis-adrbody, AC 2
    base = _repo(tmp_path, {OLD: _held()})
    if edit == "no blank line":
        text = _held().replace(POINTER + "\n", POINTER + "\n" + SECOND + "\n", 1)
    elif edit == "under a section":
        text = _held().replace("## Context\n\n", "## Context\n\n" + SECOND + "\n\n", 1)
    else:
        text = _held().replace(POINTER + "\n", POINTER + "\n\nA remark about nothing.\n", 1)
    assert _body_status(tmp_path, OLD, text, base) == ["fail"]


@pytest.mark.parametrize("form", ["two blank lines around", "no blank line under the base title",
                                  "two blank lines under the base title", "second line, extra blank lines"])
def test_a_pointer_line_passes_whatever_blank_lines_surround_it(tmp_path: Path, form: str) -> None:
    # ts-dis-adrpointer, ts-dis-adrbody, AC 2: a difference in blank lines carries no meaning
    if form == "no blank line under the base title":
        held = OLD_TEXT.replace("# The older choice\n\n", "# The older choice\n", 1)
        text = _under_title(OLD_TEXT, POINTER)
    elif form == "two blank lines under the base title":
        held = OLD_TEXT.replace("# The older choice\n\n", "# The older choice\n\n\n", 1)
        text = held.replace("# The older choice\n\n\n", f"# The older choice\n\n\n{POINTER}\n\n", 1)
    elif form == "second line, extra blank lines":
        held = _held()
        text = held.replace(POINTER + "\n", POINTER + "\n\n\n" + SECOND + "\n\n", 1)
    else:
        held = OLD_TEXT
        text = held.replace("# The older choice\n\n", f"# The older choice\n\n\n{POINTER}\n\n\n", 1)
    base = _repo(tmp_path, {OLD: held})
    assert _body_status(tmp_path, OLD, text, base) == ["pass"]
    assert [f.status for f in _named(_run(tmp_path, OLD, base=base), "ts-dis-adrpointer")] == ["pass"]


def test_with_no_base_commit_a_record_is_read_as_before(tmp_path: Path) -> None:
    # AC 3, ts-dis-adrform, ts-dis-adrlead
    _repo(tmp_path, {OLD: OLD_TEXT})
    _write(tmp_path, OLD, _under_title(OLD_TEXT, POINTER))
    found = _run(tmp_path, git=GitFacts(changed_paths=(HAND, OLD)))
    assert any(f.status == "fail" for f in _named(found, "ts-dis-adrform"))
    assert [f.status for f in _named(found, "ts-dis-adrbody")] == ["n_a"]


def test_a_base_that_cannot_be_read_reads_the_record_as_before(tmp_path: Path) -> None:
    # AC 3, ts-dis-adrform
    _repo(tmp_path, {OLD: OLD_TEXT})
    _write(tmp_path, OLD, _under_title(OLD_TEXT, POINTER))
    found = _run(tmp_path, OLD, base="0" * 40)
    assert any(f.status == "fail" for f in _named(found, "ts-dis-adrform"))


# -- the preview gives the gate's findings, and the statuses where nothing applies --------------------------------


def _key(found: list[Any], *criteria: str) -> list[tuple[str, str, str, str]]:
    return sorted((f.status, f.criterion, f.place, f.fix) for f in found if f.criterion in criteria)


def test_a_preview_gives_the_gate_findings_for_an_accepted_and_a_created_record(tmp_path: Path) -> None:
    # AC 2, AC 3, ts-dis-previewed
    base = _repo(tmp_path, {OLD: OLD_TEXT})
    _write(tmp_path, OLD, OLD_TEXT.replace("Use the older way.", "Use the newer way."))
    _write(tmp_path, NEW, OLD_TEXT.replace("older", "newer"))
    crit = ("ts-dis-adrbody", "ts-dis-adrform", "ts-dis-adrlead")
    preview = _key(_run(tmp_path, OLD, NEW, base=base, preview=True), *crit)
    gate = _key(_run(tmp_path, OLD, NEW, base=base), *crit)
    assert preview == gate
    assert any(s == "fail" and c == "ts-dis-adrbody" for s, c, _, _ in gate)
    assert any(s == "fail" and c == "ts-dis-adrform" for s, c, _, _ in gate)


def test_a_preview_of_a_pointer_line_equals_the_gate(tmp_path: Path) -> None:
    # AC 1, ts-dis-previewed
    base = _repo(tmp_path, {OLD: OLD_TEXT})
    _write(tmp_path, OLD, _under_title(OLD_TEXT, POINTER))
    crit = ("ts-dis-adrbody", "ts-dis-adrform", "ts-dis-adrlead")
    assert _key(_run(tmp_path, OLD, base=base, preview=True), *crit) == _key(_run(tmp_path, OLD, base=base), *crit)


def test_a_run_with_no_changed_record_gets_n_a(tmp_path: Path) -> None:
    # AC 3, ts-dis-previewed
    base = _repo(tmp_path, {OLD: OLD_TEXT})
    found = _run(tmp_path, base=base)
    for c in ("ts-dis-adrform", "ts-dis-adrlead", "ts-dis-adrbody"):
        assert [f.status for f in _named(found, c)] == ["n_a"], c


def test_a_run_that_changed_only_accepted_records_gets_pass_and_n_a(tmp_path: Path) -> None:
    # AC 1, ts-dis-previewed
    base = _repo(tmp_path, {OLD: OLD_TEXT, OTHER: OTHER_TEXT})
    _write(tmp_path, OLD, _under_title(OLD_TEXT, POINTER))
    _write(tmp_path, OTHER, _under_title(OTHER_TEXT, POINTER))
    found = _run(tmp_path, OLD, OTHER, base=base, preview=True)
    assert [f.status for f in _named(found, "ts-dis-adrbody")] == ["pass"]
    assert [f.status for f in _named(found, "ts-dis-adrform")] == ["n_a"]
    assert [f.status for f in _named(found, "ts-dis-adrlead")] == ["n_a"]
