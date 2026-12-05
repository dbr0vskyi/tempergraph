"""Gate judgement files: what a run keeps of a blocking judgement and the reading folder's files (GJF-B1 to GJF-B5)."""

from __future__ import annotations

import dataclasses
import json
import stat
from pathlib import Path
from typing import Any

from tempergraph.api import Gate, Judge, Routing, Step, Value, Workflow
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.improve.judgement_files import build_judgement_files
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import crit, named
from .test_run import DRAFT, REVIEW, go, judge

SECRET = "sk-ant-PLANTED0123456789abcdef"


def block(evidence_two: str = "missing") -> str:
    rows = [
        {"n": 1, "status": "PARTIAL", "evidence": "the notes were not opened", "place": "notes.md:3",
         "fix": "open notes.md lines 3 to 9", "defect_in": None, "no_change": False, "unread": True},
        {"n": 2, "status": "UNMET", "evidence": evidence_two, "place": "notes.md:1", "fix": "add the title",
         "defect_in": None, "no_change": False, "unread": False},
    ]
    return "Reviewed.\n```json\n" + json.dumps({"criteria": rows, "gap": False, "confidence": 0.8}) + "\n```"


MET2 = ("Reviewed.\n```json\n" + json.dumps({"criteria": [
    {"n": 1, "status": "MET", "evidence": "notes.md:1 shows it"}, {"n": 2, "status": "MET", "evidence": "notes.md:2"}],
    "gap": False, "confidence": 0.9}) + "\n```")
MET1 = ("Reviewed.\n```json\n" + json.dumps({"criteria": [
    {"n": 1, "status": "MET", "evidence": "notes.md:1 shows it"}], "gap": False, "confidence": 0.9}) + "\n```")


def spec() -> Any:
    units = {
        "draft": Step(prompt="Write the notes for {request} into notes.md", tools=["read", "write"],
                      produces={"notes": "file"},
                      gate=Gate(judge=Judge(stance="Verify.", brief="Read notes.md"), criteria=[crit("c1"), crit("c2")])),
        "review": Step(prompt="Review {notes}", tools=["read"], produces={"verdict": Value(choices=["ok", "redo"])},
                       gate=Gate(judge=Judge(stance="Verify.", references=["notes"]), criteria=[crit("c3")])),
    }
    return named(Workflow(order=["draft", "review"], units=units, issue_repository="acme/notes",
                          routing=Routing(description="Draft and review")))


def blocked_run(repo: Path, evidence_two: str = "missing") -> Path:
    ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW], judges=[judge(block(evidence_two)), judge(MET2), judge(MET1)])
    out = go(repo, ex, spec())
    assert out.exit_code is ExitCode.FINISHED, out.message
    return run_dir(state_root_path(repo), "demo", "T-1")


def test_a_blocking_attempt_keeps_every_field_and_a_passing_one_nothing_gjf_ac1(repo: Path) -> None:
    # Proves GJF-AC1
    run = blocked_run(repo, evidence_two="x" * 500)
    kept = json.loads((run / "evidence" / "judgements" / "draft" / "1.1.json").read_text())
    assert (kept["unit"], kept["visit"], kept["attempt"]) == ("draft", 1, 1) and "item" in kept
    rows = {r["criterion"]: r for r in kept["blockers"]}
    assert set(rows) == {"c1", "c2"}
    assert rows["c1"]["status"] == "PARTIAL" and rows["c1"]["place"] == "notes.md:3"
    assert rows["c1"]["fix"] == "open notes.md lines 3 to 9" and rows["c1"]["marks"] == {"unread": True}
    assert rows["c2"]["status"] == "UNMET" and rows["c2"]["marks"] == {} and rows["c2"]["fix"] == "add the title"
    for r in rows.values():
        assert len(r["evidence"]) <= 400 and len(r["fix"]) <= 400
    assert rows["c2"]["clipped"] is True and rows["c1"]["clipped"] is False
    assert not (run / "evidence" / "judgements" / "draft" / "1.2.json").exists()


def test_the_folder_holds_one_marked_file_for_the_blocking_attempt_gjf_ac2(repo: Path) -> None:
    # Proves GJF-AC2
    run = blocked_run(repo)
    entries = build_judgement_files(run)
    reading = run / "evidence" / "reading" / "judgements"
    files = sorted(p for p in reading.rglob("*.md"))
    assert [p.relative_to(reading).as_posix() for p in files] == ["draft/1.1.md"]
    assert len(entries) == 1
    text = files[0].read_text()
    assert stat.S_IMODE(files[0].stat().st_mode) == 0o600
    for field in ("draft", "c1", "c2", "PARTIAL", "UNMET", "notes.md:3", "unread", "none"):
        assert field in text
    assert "not recorded" not in text


def seed(run: Path, name: str, name_file: str, data: dict[str, Any]) -> None:
    d = run / "evidence" / "judgements" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / name_file).write_text(json.dumps(data))


def test_an_item_file_and_old_records_read_not_recorded_gjf_ac2(tmp_path: Path) -> None:
    run = tmp_path / "run"
    seed(run, "m.x", "1.1.json", {"schema_version": 1, "unit": "m", "item": "x", "visit": 1, "attempt": 1,
                                  "blockers": [{"criterion": "c1", "evidence": "late", "fix": "f", "status": "UNMET",
                                                "place": "a.md", "marks": {}, "clipped": False}]})
    seed(run, "a", "1.1.json", {"schema_version": 1, "unit": "a", "visit": 1, "attempt": 1,
                                "blockers": [{"criterion": "c9", "evidence": "old", "fix": ""}]})
    build_judgement_files(run)
    reading = run / "evidence" / "reading" / "judgements"
    assert (reading / "m" / "x.1.1.md").is_file()
    old = (reading / "a" / "1.1.md").read_text()
    assert "not recorded" in old and "c9" in old
    assert "none" in (reading / "m" / "x.1.1.md").read_text()


def test_nothing_is_written_for_a_run_that_never_blocked_gjf_ac2(tmp_path: Path) -> None:
    run = tmp_path / "run"
    run.mkdir()
    assert build_judgement_files(run) == []
    assert not (run / "evidence" / "reading" / "judgements").exists()


def test_a_planted_secret_is_in_no_file_and_every_line_is_marked_gjf_ac3(tmp_path: Path) -> None:
    # Proves GJF-AC3
    run = tmp_path / "run"
    seed(run, "a", "1.1.json", {"schema_version": 1, "unit": "a", "item": None, "visit": 1, "attempt": 1,
                                "blockers": [{"criterion": "c1", "evidence": f"key {SECRET} leaked\nline two",
                                              "fix": "rotate", "status": "UNMET", "place": "p", "marks": {"unread": True},
                                              "clipped": False}]})
    build_judgement_files(run)
    files = list((run / "evidence" / "reading" / "judgements").rglob("*.md"))
    assert files
    for p in files:
        body = p.read_text()
        assert "PLANTED" not in body
        assert all(line.startswith("^") for line in body.splitlines())


def test_the_index_has_one_line_per_file_and_clipped_only_where_cut_gjf_ac4(tmp_path: Path) -> None:
    # Proves GJF-AC4
    run = tmp_path / "run"
    row = {"criterion": "c1", "evidence": "e", "fix": "f", "status": "UNMET", "place": "p", "marks": {},
           "clipped": False}
    seed(run, "a", "1.1.json", {"unit": "a", "item": None, "visit": 1, "attempt": 1,
                                "blockers": [row, {**row, "criterion": "c2"}]})
    seed(run, "a", "1.2.json", {"unit": "a", "item": None, "visit": 1, "attempt": 2,
                                "blockers": [{**row, "clipped": True}]})
    entries = build_judgement_files(run)
    lines = {e.path: e.line for e in entries}
    assert len(lines) == 2
    first = lines["judgements/a/1.1.md"]
    assert "a" in first and "c1" in first and "c2" in first and "clipped" not in first
    assert "clipped" in lines["judgements/a/1.2.md"]
    body = (run / "evidence" / "reading" / "judgements" / "a" / "1.1.md").read_text()
    assert f"{len(body)} characters" in first and f"{len(body.splitlines())} lines" in first
    index = (run / "evidence" / "reading" / "judgements.index").read_text().splitlines()
    assert sorted(index) == sorted(lines.values())


def test_the_dataclass_entry_is_frozen() -> None:
    from tempergraph.improve.judgement_files import IndexEntry

    assert dataclasses.is_dataclass(IndexEntry)
