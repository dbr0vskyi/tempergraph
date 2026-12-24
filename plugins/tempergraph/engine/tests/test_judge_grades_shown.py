"""The grades a judge gave are shown with their reason or with the words for their absence (GJF-AC7, GJF-AC8,
SDF-AC13; task jm1 AC 1)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.catalog import Catalog
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.improve.judgement_files import build_judgement_files
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import crit, two_step
from .test_cli import cli
from .test_judge_grades_kept import CLEAN, block, drive, kept, met
from .test_map import FAIL, THREE, item_ok, mapped, planner, run
from .test_run import DRAFT, REVIEW, go, judge, verdict_block

WHOLE = "w" * 350  # longer than the clip of the default documents


def spec3() -> Any:
    spec = two_step()
    units = dict(spec.units)
    gate = units["draft"].gate
    units["draft"] = dataclasses.replace(units["draft"], gate=dataclasses.replace(
        gate, criteria=(gate.criteria[0], crit("w1", severity="warning"), crit("w2", severity="warning"))))
    return dataclasses.replace(spec, units=units)


def paused(repo: Path) -> Any:
    """A real run paused at the draft gate: a blocker UNVERIFIABLE, a warning UNMET with all three texts and one with no evidence."""
    first = block([
        {"status": "UNVERIFIABLE", "evidence": WHOLE + "-c", "place": "notes.md:1", "fix": "open it"},
        {"status": "UNMET", "evidence": WHOLE + "-w", "place": "notes.md:2", "fix": "rewrite"},
        {"status": "UNMET", "place": "notes.md:3", "fix": "add a heading"}])
    out = go(repo, standin("claude", steps=[DRAFT], judges=[judge(first)]), spec3())
    assert out.exit_code is ExitCode.PAUSED, out.message
    return spec3()


def detail(repo: Path, spec: Any, *argv: str) -> Any:
    code, doc, err = cli(repo, None, "status", "demo/T-1", "--detail", "--json", *argv, catalog=Catalog(specs={"demo": spec}))
    assert code == 0, err
    return doc


def test_gjf_ac7_a_paused_thread_shows_each_grade_not_met(repo: Path) -> None:  # GJF-AC7, AC 1
    doc = detail(repo, paused(repo))
    grades = {g["criterion"]: g for g in doc["pause"]["grades"]}
    assert set(grades) == {"c-file", "w1", "w2"}
    assert (grades["c-file"]["severity"], grades["c-file"]["status"]) == ("blocker", "UNVERIFIABLE")
    assert (grades["w1"]["severity"], grades["w1"]["fix"], grades["w1"]["place"]) == ("warning", "rewrite", "notes.md:2")
    assert grades["w2"]["evidence"] == "the judge gave none" and grades["w2"]["fix"] == "add a heading"


def test_gjf_ac7_an_attempt_shows_the_first_grade_a_reread_replaced(repo: Path) -> None:  # GJF-AC7
    unread = {"status": "PARTIAL", "unread": True, "evidence": "not opened", "place": "notes.md", "fix": "open it"}
    spec = spec3()
    ex = standin("claude", steps=[DRAFT, REVIEW],
                 judges=[judge(block([unread, met(), met()])), judge(block([met(), met(), met()])),
                         judge(block([met()]))])
    go(repo, ex, spec)
    doc = detail(repo, spec, "--unit", "draft")
    attempt = doc["units"][0]["visits"][0]["attempts"][0]
    rows = attempt["judge"]["grades"]
    assert [(g["criterion"], g["status"], g.get("replaced")) for g in rows] == [("c-file", "PARTIAL", True)]
    assert rows[0]["evidence"] == "not opened"


def test_sdf_ac13_why_full_holds_the_whole_grades_in_both_forms(repo: Path) -> None:  # SDF-AC13
    spec = paused(repo)
    cat = Catalog(specs={"demo": spec})
    code, js, err = cli(repo, None, "why", "demo/T-1", "--full", "--json", catalog=cat)
    assert code == 0, err
    assert len(js["pause"]["grades"]) == 3 and any(WHOLE in g for g in js["pause"]["grades"])
    code, text, err = cli(repo, None, "why", "demo/T-1", "--full", catalog=cat)
    assert code == 0, err
    assert WHOLE + "-c" in text and WHOLE + "-w" in text and "the judge gave none" in text


def test_sdf_ac13_a_pause_at_an_approval_has_no_grades() -> None:  # SDF-AC13
    from datetime import UTC, datetime

    from tempergraph.durability.checkpoint import Snapshot
    from tempergraph.observe.detail import _pause

    from .test_detail_pause_block import payload, row

    snap = Snapshot(exists=True, interrupts=(("review.human", payload(kind="approval", reason="approval")),))
    got = _pause(two_step(), row({"unit": "review", "kind": "approval"}), snap, None,
                 datetime(2026, 11, 29, 12, 0, tzinfo=UTC))
    assert got is not None and "grades" not in got


def test_sdf_ac13_an_approval_after_a_failed_then_a_passing_attempt_has_no_grades(repo: Path) -> None:  # SDF-AC13
    spec = two_step()
    units = dict(spec.units)
    units["draft"] = dataclasses.replace(units["draft"], gate=dataclasses.replace(units["draft"].gate, approval=True))
    spec = dataclasses.replace(spec, units=units)
    out = go(repo, standin("claude", steps=[DRAFT, DRAFT], judges=[judge(verdict_block("UNMET")), judge()]), spec)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "approval", out.message
    assert "grades" not in detail(repo, spec)["pause"]
    code, js, err = cli(repo, None, "why", "demo/T-1", "--full", "--json", catalog=Catalog(specs={"demo": spec}))
    assert code == 0, err
    assert "grades" not in js["pause"]


def test_gjf_ac7_an_attempt_of_a_mapped_item_shows_its_grades(repo: Path) -> None:  # GJF-AC7, AC 1
    spec = mapped(check=None)
    out, _ = run(repo, spec, [planner(THREE[:2]), item_ok(), item_ok()], [judge(), judge(FAIL), judge(FAIL)])
    assert out.exit_code is ExitCode.PAUSED, out.message
    code, doc, err = cli(repo, None, "status", "demo/M-1", "--detail", "--json", "--unit", "phase",
                         catalog=Catalog(specs={"demo": spec}))
    assert code == 0, err
    attempts = [a for v in doc["units"][0]["visits"] for a in v["attempts"] if a["item"] == "p1"]
    assert [[g["criterion"] for g in a["judge"]["grades"]] for a in attempts] == [["c-item"], ["c-item"]]
    assert [g["criterion"] for g in doc["pause"]["grades"]] == ["c-item"]


def test_gjf_ac7_a_pause_says_the_judge_gave_no_evidence_for_a_blocker(repo: Path) -> None:  # AC 1 (GJF-B11)
    first = block([{"status": "UNVERIFIABLE", "place": "notes.md:1"}])
    out = go(repo, standin("claude", steps=[DRAFT], judges=[judge(first)]))
    assert out.exit_code is ExitCode.PAUSED, out.message
    words = "UNVERIFIABLE: the judge gave none"
    assert words in detail(repo, two_step())["pause"]["lines"][0]
    code, text, err = cli(repo, None, "why", "demo/T-1")
    assert code == 0, err
    assert words in text


def test_gjf_ac2_an_attempt_that_passed_after_a_reread_gets_no_judgement_file(
        repo: Path, tmp_path: Path) -> None:  # GJF-AC2 (GJF-B2)
    unread = {"status": "PARTIAL", "unread": True, "evidence": "not opened", "place": "notes.md", "fix": "open it"}
    out, _ = drive(repo, [block([unread, met(), met()]), CLEAN], steps=2)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert kept(repo) is not None  # the replaced first grade is kept
    assert build_judgement_files(run_dir(state_root_path(repo), "demo", "T-1"), tmp_path / "reading") == []


def test_gjf_ac8_a_judgement_file_names_severity_and_the_words_for_absence(repo: Path, tmp_path: Path) -> None:  # GJF-AC8
    paused(repo)
    p = run_dir(state_root_path(repo), "demo", "T-1") / "evidence" / "judgements" / "draft" / "1.1.json"
    doc = json.loads(p.read_text())
    for g in doc["grades"]:
        if g["criterion"] == "w1":
            g.pop("fix")  # a field this run did not keep
            g["given"].pop("fix")
        if g["criterion"] == "w2":
            g["place"] = ""
            g["given"]["place"] = False
    p.write_text(json.dumps(doc))
    build_judgement_files(run_dir(state_root_path(repo), "demo", "T-1"), tmp_path / "reading")
    text = (tmp_path / "reading" / "judgements" / "draft" / "1.1.md").read_text()
    assert text and all(line.startswith("^ ") for line in text.splitlines())
    sections = {s.split("\n", 1)[0]: s for s in text.replace("^ ", "").split("criterion: ")[1:]}
    assert set(sections) == {"c-file", "w1", "w2"}
    assert "severity: blocker" in sections["c-file"] and "severity: warning" in sections["w1"]
    assert "fix: not recorded" in sections["w1"]
    assert "place: the judge gave none" in sections["w2"]


def test_gjf_ac8_an_old_file_shows_its_blockers_with_not_recorded_for_empty_fields(repo: Path) -> None:  # GJF-AC8
    spec = paused(repo)
    p = run_dir(state_root_path(repo), "demo", "T-1") / "evidence" / "judgements" / "draft" / "1.1.json"
    old = json.loads(p.read_text())
    old.pop("grades")
    old["schema_version"] = 1
    old["blockers"] = [{"criterion": "c-file", "evidence": "", "fix": "", "status": None, "place": None,
                        "marks": {}, "clipped": False}]
    p.write_text(json.dumps(old))
    doc = detail(repo, spec)
    got = doc["pause"]["grades"]
    assert [g["criterion"] for g in got] == ["c-file"]  # no entry for a warning the old file never kept
    assert got[0]["severity"] == "blocker"
    assert (got[0]["evidence"], got[0]["place"], got[0]["fix"]) == ("not recorded",) * 3
    assert kept(repo) is not None
