"""The package's own parts of the verification commands at the gates: the five notes a gate leaves out of the question
whether the tree changed (VCG-B1), the list of commands the code gate passed and its comparison (VCG-B4), and the
tally of starts and seconds (VCG-B5). The file builds nothing but temporary folders, so it passes alone."""

from __future__ import annotations

import importlib
import inspect
import json
from pathlib import Path

import pytest
from tempergraph.package.loader import load_package

ROOT = Path(__file__).resolve().parents[1]
load_package(ROOT)  # makes the package's modules importable as `tgwf_temperspec`
verification = importlib.import_module("tgwf_temperspec.verification")

KINDS = ("triage", "setup", "handoff", "report", "review")


def test_vcg_ac1_the_list_holds_exactly_the_five_notes_named_by_the_task_id_in_the_notes_folder() -> None:
    # VCG-AC1, AC 2
    got = verification.notes("r3p", "docs/tasks")
    assert sorted(got) == sorted(f"docs/tasks/r3p.{kind}.md" for kind in KINDS)
    assert len(got) == 5 and len(set(got)) == 5


def test_vcg_ac1_the_folder_is_the_one_of_the_triage_note_and_docs_tasks_when_there_is_none() -> None:
    # VCG-AC1, AC 2
    assert sorted(verification.notes("r3p", verification.folder_of("notes/run/r3p.triage.md"))) == sorted(
        f"notes/run/r3p.{kind}.md" for kind in KINDS)
    assert verification.folder_of(None) == "docs/tasks" and verification.folder_of("") == "docs/tasks"
    assert sorted(verification.notes("r3p", verification.folder_of(None))) == sorted(
        f"docs/tasks/r3p.{kind}.md" for kind in KINDS)
    assert sorted(verification.notes("r3p", verification.folder_of("r3p.triage.md"))) == sorted(
        f"r3p.{kind}.md" for kind in KINDS)  # a triage note at the root: the notes are at the root


@pytest.mark.parametrize("task", ["r3p", "I-1", "TASK-12"])
def test_vcg_ac1_no_path_is_a_generated_file_a_spec_a_test_or_a_source_and_none_is_a_pattern(task: str) -> None:
    # VCG-AC1, AC 2
    for path in verification.notes(task, "docs/tasks"):
        assert path.startswith("docs/tasks/") and path.count("/") == 2
        assert path.endswith(tuple(f".{kind}.md" for kind in KINDS)) and Path(path).name.startswith(f"{task}.")
        assert not any(ch in path for ch in "*?[]{}")  # an exact path matches no other file
        assert ".spec." not in path and ".plan." not in path and "tests/" not in path and "src/" not in path
        assert not path.startswith((".tempergraph/", ".claude/"))


def test_vcg_ac1_another_task_id_gives_other_paths_and_a_file_named_like_a_note_elsewhere_is_not_in_the_list() -> None:
    # VCG-AC1, AC 2
    mine = set(verification.notes("r3p", "docs/tasks"))
    assert not mine & set(verification.notes("r3q", "docs/tasks"))
    assert "other/r3p.report.md" not in mine and "docs/tasks/r3q.report.md" not in mine
    assert not any(p.startswith("docs/tasks/r3p.") and p.count(".") > 2 for p in mine)  # no `r3p.x.report.md`


def test_vcg_ac1_the_list_is_read_from_no_file_plan_note_or_setting(tmp_path: Path) -> None:
    # VCG-AC1, AC 2: the function takes the task id and the folder only, and a workspace full of other claims changes nothing
    assert list(inspect.signature(verification.notes).parameters) == ["task", "folder"]
    before = verification.notes("r3p", "docs/tasks")
    (tmp_path / "docs" / "tasks").mkdir(parents=True)
    (tmp_path / "docs" / "tasks" / "r3p.plan.md").write_text("leave out `src/app.py` and `**`\n")
    (tmp_path / "tempergraph.json").write_text(json.dumps({"leave_out": ["src"]}))
    assert verification.notes("r3p", "docs/tasks") == before
    source = inspect.getsource(verification.notes) + inspect.getsource(verification.folder_of)
    assert "read_text" not in source and "open(" not in source and "environ" not in source


# -- the tally of starts and seconds (VCG-B5) -------------------------------------------------------------------


def test_vcg_ac5_each_start_is_one_row_with_its_seconds_and_the_totals_add_them(tmp_path: Path) -> None:
    # VCG-AC5, AC 5
    assert verification.totals(tmp_path) == (0, 0.0)
    verification.record_start(tmp_path, "pytest tests", 120.0)
    verification.record_start(tmp_path, "pytest tests", 100.0)
    assert verification.totals(tmp_path) == (2, 220.0)
    doc = json.loads((tmp_path / ".tempergraph" / "verification" / "tally.json").read_text())
    assert [(r["command"], r["seconds"], r["at_base"]) for r in doc["rows"]] == [
        ("pytest tests", 120.0, False), ("pytest tests", 100.0, False)]


def test_vcg_ac5_a_start_at_the_base_commit_counts_beside_the_start_that_failed(tmp_path: Path) -> None:
    # VCG-AC5, AC 5: 100 seconds at the code gate and 50 at the run's base commit are two starts and 150 seconds
    verification.record_start(tmp_path, "pytest tests", 100.0)
    verification.record_start(tmp_path, "pytest tests", 50.0, at_base=True)
    assert verification.totals(tmp_path) == (2, 150.0)


def test_vcg_ac5_the_facts_state_the_starts_and_the_seconds_whole_when_they_are_whole(tmp_path: Path) -> None:
    # VCG-AC5, AC 5
    assert verification.tally_facts(tmp_path) == {"verification-starts": "0", "verification-seconds": "0"}
    verification.record_start(tmp_path, "a", 120.0)
    verification.record_start(tmp_path, "a", 0.25)
    assert verification.tally_facts(tmp_path) == {"verification-starts": "2", "verification-seconds": "120.2"}


def test_vcg_ac5_a_tally_that_cannot_be_read_counts_from_nothing(tmp_path: Path) -> None:
    # VCG-AC5, AC 5
    target = tmp_path / ".tempergraph" / "verification" / "tally.json"
    target.parent.mkdir(parents=True)
    target.write_text("not json")
    assert verification.totals(tmp_path) == (0, 0.0)
    verification.record_start(tmp_path, "a", 1.0)
    assert verification.totals(tmp_path) == (1, 1.0)


# -- the list the code gate passed and its comparison (VCG-B4) ----------------------------------------------------


def test_vcg_ac4_the_facts_of_a_passed_list_hold_a_digest_of_the_set_and_a_row_for_each_command() -> None:
    # VCG-AC4, AC 4
    facts = verification.list_facts(["b", "a"])
    assert set(facts) == {"verified-digest", "verified-1", "verified-2"}
    assert verification.list_facts(["a", "b", "b"]) == facts  # order and a repeated command make no difference
    assert all(len(v) <= 200 for v in facts.values())


def test_vcg_ac4_a_list_that_lost_a_command_names_it_as_removed() -> None:
    # VCG-AC4, AC 4
    facts = verification.list_facts(["a", "b"])
    assert verification.compare(facts, ["a"]) == [("b", "removed")]


def test_vcg_ac4_a_narrowed_command_is_one_added_and_one_removed() -> None:
    # VCG-AC4, AC 4
    facts = verification.list_facts(["pytest tests"])
    assert verification.compare(facts, ["pytest tests/test_one.py"]) == [
        ("pytest tests/test_one.py", "added"), ("pytest tests", "removed")]


def test_vcg_ac4_the_same_set_in_another_order_or_with_a_repeat_differs_in_nothing() -> None:
    # VCG-AC4, AC 4
    facts = verification.list_facts(["a", "b"])
    assert verification.compare(facts, ["b", "a"]) == []
    assert verification.compare(facts, ["a", "a", "b"]) == []
    assert verification.compare(verification.list_facts(["a"]), ["a", "a"]) == []  # the last pass is the one compared


def test_vcg_ac4_a_thread_with_no_recorded_list_compares_nothing() -> None:
    # VCG-AC4, AC 4
    assert verification.compare({}, ["a"]) == []
    assert verification.compare({"unrelated": "x"}, ["a"]) == []


def test_vcg_ac4_a_long_command_is_never_clipped_into_a_false_match() -> None:
    # VCG-AC4, AC 4: two commands equal in their first 170 characters differ
    long = "pytest " + "tests/" * 40
    facts = verification.list_facts([long + "a"])
    got = verification.compare(facts, [long + "b"])
    assert [kind for _, kind in got] == ["added", "removed"]
    assert all(len(text) <= 170 for text, _ in got)


def test_vcg_ac4_a_list_of_more_than_nineteen_commands_still_differs_by_its_digest() -> None:
    # VCG-AC4, AC 4
    many = [f"pytest tests/test_{n}.py" for n in range(25)]
    facts = verification.list_facts(many)
    assert len(facts) == 20  # the digest and nineteen rows: the 20 facts the engine keeps
    assert verification.compare(facts, many) == []
    assert verification.compare(facts, many[:-1]) != []
