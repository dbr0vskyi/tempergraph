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
from tempergraph.improve.record import read_findings
from tempergraph.run.runner import start
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.subworkflows import home_dir, register_workflow
from .fixtures.workflows import crit, two_step
from .test_cli import cli
from .test_judge_grades_kept import CLEAN, block, drive, kept, met
from .test_map import FAIL, THREE, item_ok, mapped, planner, run
from .test_run import DRAFT, NO_SLEEP, REVIEW, go, judge, registry, verdict_block
from .test_subworkflow_run import WORK, parent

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
        {"status": "UNMET", "evidence": WHOLE + "-w", "place": "notes.md:2 " + WHOLE, "fix": "rewrite"},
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
    assert (grades["w1"]["severity"], grades["w1"]["fix"]) == ("warning", "rewrite")
    # RDD-B15: a place is clipped to 200 characters, an evidence to 400
    assert grades["w1"]["place"].startswith("notes.md:2 ") and len(grades["w1"]["place"]) <= 200
    # a place is cut at an entry of its list, never inside one, and the entries left out are counted
    assert grades["w1"]["place"] == "notes.md:2 (+1 left out)"
    assert grades["w1"]["evidence"] == WHOLE + "-w"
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


def test_gjf_ac7_a_childs_kept_grades_never_take_the_place_of_its_parents(
        repo: Path, tmp_path: Path) -> None:  # GJF-AC7, AC 1 (GJF-B1, GJF-B12)
    """A sub-workflow child's unit `work` beside a parent's unit of the same name: the parent's attempt keeps its own
    grades, the pause at the child's unit shows the child's, and the local report of the child's finding reads them."""
    register_workflow(home_dir(), tmp_path / "pkgs", "child", produces=["overview"])
    base = parent()
    units = {("work" if n == "draft" else n): u for n, u in base.units.items()}
    units["review"] = dataclasses.replace(units["review"], gate=dataclasses.replace(units["review"].gate,
                                                                                    back_targets=("work",)))
    spec = dataclasses.replace(base, units=units, order=("work", "setup", "review"))
    ex = standin("claude", steps=[DRAFT, DRAFT] + [WORK] * 6,
                 judges=[judge(verdict_block("UNMET")), judge()] + [judge(verdict_block("UNMET"))] * 6)
    out = start(spec, "T-1", {"request": "Release 1.2 notes"}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.PAUSED, out.message
    cat = Catalog(specs={"deliver": spec})
    code, doc, err = cli(repo, None, "status", "deliver/T-1", "--detail", "--json", catalog=cat)
    assert code == 0, err
    first = next(u for u in doc["units"] if u["name"] == "work")["visits"][0]["attempts"][0]
    assert [g["criterion"] for g in first["judge"]["grades"]] == ["c-file"]
    assert [g["criterion"] for g in doc["pause"]["grades"]] == ["c-work"]
    later = [a for u in doc["units"] if u["name"] == "work" for v in u["visits"] for a in v["attempts"][1:]]
    assert later and all(g["criterion"] == "c-work" for a in later if a["judge"] for g in a["judge"].get("grades", []))
    assert any(a["judge"].get("grades") for a in later if a["judge"])  # the child's later attempts show their own
    found = read_findings(state_root_path(repo), "deliver", "T-1")
    mine = next(f for f in found if f.get("child") == "setup" and f["unit"] == "work")
    code, shown, err = cli(repo, None, "improve", "reports", "show", "deliver/T-1", mine["fingerprint"], "--json",
                           catalog=cat)
    assert code == 0, err
    criteria = [c for row in shown["judge"] for c in row["criteria"]]
    assert criteria and all("missing" in c["evidence"] for c in criteria)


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
    assert not any("\n  replaced\n" in s for s in sections.values())
    # an attempt that blocks after a re-read: its file names the first grade the re-read replaced
    unread = {"status": "PARTIAL", "unread": True, "evidence": "not opened", "place": "notes.md", "fix": "open it"}
    again = block([{"status": "UNMET", "evidence": "absent"}, met(), met()])
    ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW],
                 judges=[judge(block([unread, met(), met()])), judge(again), judge(CLEAN), judge(block([met()]))])
    go(repo, ex, spec3(), task="T-2")
    build_judgement_files(run_dir(state_root_path(repo), "demo", "T-2"), tmp_path / "reread")
    text = (tmp_path / "reread" / "judgements" / "draft" / "1.1.md").read_text().replace("^ ", "")
    rows = [s for s in text.split("criterion: ")[1:] if s.startswith("c-file\n")]
    assert sorted(("\n  replaced\n" in s, "status: PARTIAL" in s) for s in rows) == [(False, False), (True, True)]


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


def test_gjf_b12_a_usage_limit_pause_after_a_blocked_attempt_shows_no_grades(repo: Path) -> None:  # GJF-AC7, SDF-B12
    from .test_usage_limit import refused

    ex = standin("claude", steps=[DRAFT, refused(None)], judges=[judge(verdict_block("UNMET"))])
    out = go(repo, ex)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "usage_limit", out.message
    assert "grades" not in detail(repo, two_step())["pause"]  # the pause is the limit's, not the judgement's


def test_gjf_b12_a_file_of_the_old_shared_folder_that_is_not_the_attempts_is_not_shown(
        repo: Path, tmp_path: Path) -> None:  # GJF-AC7: a thread stored before a child's files had a folder of their own
    """A parent's attempt whose file in the shared folder is a child's (other criteria) shows no grades."""
    register_workflow(home_dir(), tmp_path / "pkgs", "child", produces=["overview"])
    base = parent()
    units = {("work" if n == "draft" else n): u for n, u in base.units.items()}
    units["review"] = dataclasses.replace(units["review"], gate=dataclasses.replace(units["review"].gate,
                                                                                    back_targets=("work",)))
    spec = dataclasses.replace(base, units=units, order=("work", "setup", "review"))
    ex = standin("claude", steps=[DRAFT, DRAFT] + [WORK] * 6,
                 judges=[judge(verdict_block("UNMET")), judge()] + [judge(verdict_block("UNMET"))] * 6)
    start(spec, "T-1", {"request": "Release 1.2 notes"}, repo, registry(ex), NO_SLEEP)
    cat = Catalog(specs={"deliver": spec})
    root = run_dir(state_root_path(repo), "deliver", "T-1") / "evidence" / "judgements"
    mine = sorted((root / "work").glob("*.json"))
    theirs = sorted((root / "setup" / "work").glob("*.json"))
    assert mine and theirs
    mine[0].write_text(theirs[0].read_text(encoding="utf-8"), encoding="utf-8")  # the old layout: one folder, one name
    code, doc, err = cli(repo, None, "status", "deliver/T-1", "--detail", "--json", catalog=cat)
    assert code == 0, err
    first = next(u for u in doc["units"] if u["name"] == "work")["visits"][0]["attempts"][0]
    assert "grades" not in first["judge"]
