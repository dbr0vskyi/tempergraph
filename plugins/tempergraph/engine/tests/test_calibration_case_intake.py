"""Calibration cases from a judged visit: the reach setter and what the intake verbs leave alone (CCI)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Gate, Judge, Routing, Step, Value, Workflow
from tempergraph.constants import ExitCode
from tempergraph.durability import engine_file
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import calibration as cal
from tempergraph.run.runner import RunSettings, start
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import crit, draft_check, named, two_step
from .test_calibration import make_case
from .test_run import judge, records, registry, verdict_block


def intake_spec(root: Path) -> Any:
    """two_step whose `review` gate holds judged blockers c1 and c2, a check-verified blocker c3 and a warning w1."""
    spec = two_step()
    u = spec.units["review"]
    criteria = (crit("c1", "Reads `spec`"), crit("c2", "Covers point two"),
                dataclasses.replace(crit("c3", "A check holds"), verified_by="check"),
                crit("w1", "Tidy", severity="warning"))
    gate = dataclasses.replace(u.gate, criteria=criteria)
    return dataclasses.replace(spec, units={**spec.units, "review": dataclasses.replace(u, gate=gate)},
                               package_root=root)


def case_json(spec: Any, case_id: str) -> Path:
    return cal.calibration_dir(spec.package_root, "review") / case_id / "case.json"


def reach_of(spec: Any, case_id: str) -> dict[str, str]:
    return dict(json.loads(case_json(spec, case_id).read_text()).get("reach") or {})


def test_the_reach_setter_records_a_judged_blockers_reference(tmp_path: Path) -> None:  # CCI-AC9
    spec = intake_spec(tmp_path)
    make_case(spec, "new-0", True, label=False)
    _no_reach(spec, "new-0")
    cal.set_reach(spec, "review", "new-0", "c1", "spec")
    assert reach_of(spec, "new-0") == {"c1": "spec"}
    g, _, _ = cal.gate_spec(spec, "review")
    case = cal.load_case(case_json(spec, "new-0").parent, "review")
    base = cal.base_subject(case, g.criteria)
    one = cal.variant(base, "out_of_reach", g.criteria, case.reach)
    two = cal.variant(cal.base_subject(case, g.criteria), "out_of_reach", g.criteria, case.reach)
    assert one is not None and two is not None and one.digest() == two.digest() and "spec" not in one.references
    cal.set_reach(spec, "review", "new-0", "c1", "notes")
    assert reach_of(spec, "new-0") == {"c1": "notes"}  # the key named last is recorded


def _no_reach(spec: Any, case_id: str) -> None:
    p = case_json(spec, case_id)
    doc = json.loads(p.read_text())
    doc["reach"] = {}
    p.write_text(json.dumps(doc))


@pytest.mark.parametrize(("criterion", "key"), [("w1", "spec"), ("c3", "spec"), ("zz", "spec"), ("c1", "nokey")])
def test_the_reach_setter_refuses_and_leaves_the_case(tmp_path: Path, criterion: str, key: str) -> None:  # CCI-AC9
    spec = intake_spec(tmp_path)
    make_case(spec, "new-0", True, label=False)
    before = case_json(spec, "new-0").read_bytes()
    with pytest.raises(cal.CalibrationError):
        cal.set_reach(spec, "review", "new-0", criterion, key)
    assert case_json(spec, "new-0").read_bytes() == before
    with pytest.raises(cal.CalibrationError):
        cal.set_reach(spec, "review", "missing", "c1", "spec")


def test_a_new_case_and_its_reach_leave_a_reviewed_case_as_it_was(tmp_path: Path) -> None:  # CCI-AC10
    spec = intake_spec(tmp_path)
    make_case(spec, "old-0", True, label=False)
    for cid in ("c1", "c2", "c3", "w1"):
        cal.write_label(spec, "review", "old-0", cid, "UNMET", "Planted.", "dana", person=True)
    make_case(spec, "new-0", True, label=False)
    _no_reach(spec, "new-0")
    old = case_json(spec, "old-0").read_bytes()
    scores = cal.calibration_dir(tmp_path, "review") / "scores.jsonl"
    cal.set_reach(spec, "review", "new-0", "c2", "spec")
    assert case_json(spec, "old-0").read_bytes() == old
    us, _ = cal.usable(spec, "review")
    assert [u.case.case_id for u in us] == ["old-0"] and us[0].stale_labels == []
    assert all(c.split == "holdout" and c.state != "tune" for c in cal.cases(tmp_path, "review"))
    new = cal.load_case(case_json(spec, "new-0").parent, "review")
    assert new.state == "candidate" and new.labels == [] and not scores.exists()


# -- a draft of a judged visit (CCI-B1 to CCI-B5) ----------------------------------------------------------------

NO_SLEEP = RunSettings(sleep=lambda s: None, workspace="in_place")  # the judge works in the repository itself
THREAD = "demo/T-1"
REVIEW_CRITERIA = [crit("c-review")]
REACH_CRITERIA = [crit("ca", "Reads `notes`"), crit("cb", "Reads `notes` and `tag`"), crit("cc", "Plain words"),
                  crit("cd", "Reads `ghost`")]


def visit_spec(criteria: list[Any] | None = None, draft_text: str = "The output is good") -> Any:
    """two_step whose review judge reads the references `notes` and `tag`, both made by the draft step."""
    units = {
        "draft": Step(prompt="Write the notes for {request} into notes.md", tools=["read", "write", "shell"],
                      commands=["pytest"], produces={"notes": "file", "tag": Value(choices=["x", "y"])},
                      gate=Gate(check=draft_check, judge=Judge(stance="Verify.", brief="Read notes.md"),
                                criteria=[crit("c-file", draft_text)])),
        "review": Step(prompt="Review {notes} for {task_id}", tools=["read"],
                       produces={"verdict": Value(choices=["ok", "redo"])},
                       gate=Gate(judge=Judge(stance="Verify.", references=["notes", "tag"]),
                                 criteria=list(criteria or REVIEW_CRITERIA), back_targets=["draft"])),
    }
    return named(Workflow(order=["draft", "review"], units=units, issue_repository="acme/notes",
                          routing=Routing(description="Draft and review release notes"),
                          allow_commands=["pytest", "git status"]))


def run_two_visits(repo: Path, criteria: list[Any] | None = None, draft_text: str = "The output is good") -> Any:
    """A finished thread: the review gate judged twice, the first time sending the run back to the draft."""
    spec = visit_spec(criteria, draft_text)
    n = len(spec.units["review"].gate.criteria)
    first = verdict_block(*(["UNMET"] + ["MET"] * (n - 1)), defect_in="notes")
    ex = standin("claude", steps=[
        answer("Wrote it\nARTIFACT notes: notes.md\nARTIFACT tag: x", session_id="s-d1"),
        answer("First look\nARTIFACT verdict: ok", session_id="s-r1"),
        answer("Wrote it again\nARTIFACT notes: notes2.md\nARTIFACT tag: y", session_id="s-d2"),
        answer("Second look\nARTIFACT verdict: redo", session_id="s-r2")],
        judges=[judge(verdict_block("MET")), judge(first), judge(verdict_block("MET")),
                judge(verdict_block(*(["MET"] * n)))])
    out = start(spec, "T-1", {"request": "Release 1.2 notes"}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED, out.message
    return spec


def judged(repo: Path, gate: str = "review") -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == "judgement" and r["unit"] == gate]


def tree(folder: Path) -> dict[str, bytes]:
    return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


def drafted(spec: Any, repo: Path, attempt: int, gate: str = "review") -> tuple[dict[str, Any], Path]:
    from tempergraph.improve import intake

    root = state_root_path(repo)
    out = intake.draft(root, spec, THREAD, gate, attempt)
    folder = Path(out["path"])
    assert folder == root / "evals" / "drafts" / gate / out["draft_id"]
    return json.loads((folder / "case.json").read_text()), folder


def test_a_draft_holds_what_the_judge_was_given_at_its_visit(repo: Path) -> None:  # CCI-AC1
    spec = run_two_visits(repo)
    found = judged(repo)
    first, second = found[0], found[1]
    assert first["attempt"] != second["attempt"]
    cases = {}
    for rec in (first, second):
        doc, folder = drafted(spec, repo, rec["attempt"])
        assert (doc["head_commit"], doc["dirty"], doc["criteria_digest"]) == (
            rec["head_commit"], rec["dirty"], rec["criteria_digest"])
        assert doc["thread"] == THREAD and doc["gate"] == "review" and doc["attempt"] == rec["attempt"]
        assert (folder / "fixture" / "request.md").read_text() == "Release 1.2 notes"
        cases[rec["attempt"]] = cal.load_case(folder, "review")
        assert (folder / "fixture" / "workspace" / "README.md").read_text() == "scratch\n"
    g, _, _ = cal.gate_spec(spec, "review")
    one, two = (cal.base_subject(cases[r["attempt"]], g.criteria) for r in (first, second))
    assert one.subject == {"verdict": "ok"} and two.subject == {"verdict": "redo"}
    assert set(one.references) == set(two.references) == {"notes", "tag"}
    assert "notes2.md" not in one.references["notes"] and "notes2.md" in two.references["notes"]
    assert (one.references["tag"], two.references["tag"]) == ("x", "y")
    assert "First look" in one.account and "Second look" in two.account
    assert one.check is not None and one.digest() != two.digest()


def test_a_draft_of_an_attempt_no_label_disagreed_with_is_built_and_is_stable(repo: Path) -> None:  # CCI-AC1
    spec = run_two_visits(repo)
    attempt = judged(repo)[0]["attempt"]
    doc, folder = drafted(spec, repo, attempt)
    before = tree(folder)
    again, same = drafted(spec, repo, attempt)
    assert same == folder and again == doc and tree(folder) == before


def test_a_dirty_judge_workspace_sets_the_flag(repo: Path) -> None:  # CCI-AC1
    (repo / "scratch.txt").write_text("not committed\n")
    spec = run_two_visits(repo)
    doc, folder = drafted(spec, repo, judged(repo)[0]["attempt"])
    assert doc["dirty"] is True and not (folder / "fixture" / "workspace" / "scratch.txt").exists()


def test_a_draft_writes_only_its_folder_and_a_refusal_writes_nothing(tmp_path: Path, repo: Path) -> None:  # CCI-AC2
    from tempergraph.improve import intake

    spec = dataclasses.replace(run_two_visits(repo), package_root=tmp_path / "pkg")
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "workflow.py").write_text("print('package')\n")
    package, root = tree(tmp_path / "pkg"), state_root_path(repo)
    before = tree(root)
    doc, folder = drafted(spec, repo, judged(repo)[0]["attempt"])
    after = tree(root)
    changed = {k for k in after if before.get(k) != after[k]} | (set(before) - set(after))
    assert changed and all(Path(k).parts[:3] == ("evals", "drafts", "review") and Path(k).parts[3] == folder.name
                           for k in changed)
    assert tree(tmp_path / "pkg") == package and not list(root.rglob("scores.jsonl"))
    assert doc.get("labels", []) == [] and not (root / "evals" / "calibration").exists()
    before = tree(root)
    with pytest.raises(cal.CalibrationError):
        intake.draft(root, spec, THREAD, "review", 99)
    assert tree(root) == before and tree(tmp_path / "pkg") == package


def test_a_visit_the_engine_cannot_rebuild_is_refused_with_nothing_written(repo: Path) -> None:  # CCI-AC3
    from tempergraph.improve import intake

    spec = run_two_visits(repo)
    root = state_root_path(repo)
    log = run_dir(root, "demo", "T-1") / "run.jsonl"
    original = log.read_text()
    attempt = judged(repo)[0]["attempt"]

    def mutate(edit: Any) -> None:
        lines = []
        for ln in original.splitlines():
            rec = json.loads(ln)
            if rec.get("kind") == "judgement" and rec.get("unit") == "review" and rec.get("attempt") == attempt:
                lines += [json.dumps(r) for r in edit(rec)]
            else:
                lines.append(ln)
        log.write_text("\n".join(lines) + "\n")

    def without_commit(rec: dict[str, Any]) -> list[dict[str, Any]]:
        return [{k: v for k, v in rec.items() if k != "head_commit"}]

    def other_commit(rec: dict[str, Any]) -> list[dict[str, Any]]:
        return [{**rec, "head_commit": "0" * 40}]

    def twice(rec: dict[str, Any]) -> list[dict[str, Any]]:
        return [rec, {**rec, "seq": int(rec["seq"]) + 1000, "item": "i2"}]

    messages = []
    for edit in (without_commit, other_commit, twice):
        mutate(edit)
        before = tree(root)
        with pytest.raises(cal.CalibrationError) as exc:
            intake.draft(root, spec, THREAD, "review", attempt)
        messages.append(str(exc.value))
        assert tree(root) == before and not (root / "evals" / "drafts").exists()
    log.write_text(original)
    with pytest.raises(cal.CalibrationError) as none:
        intake.draft(root, spec, THREAD, "review", 99)
    messages.append(str(none.value))
    assert len(set(messages)) == 4
    assert "head_commit" in messages[0] and "ambiguous" in messages[2] and "judgement" in messages[3]
    engine_file.checkpoint_of(root, "demo", "T-1").unlink()
    before = tree(root)
    with pytest.raises(cal.CalibrationError):
        intake.draft(root, spec, THREAD, "review", attempt)
    assert tree(root) == before and not (root / "evals" / "drafts").exists()


def test_a_reach_is_drafted_for_a_blocker_that_names_one_held_reference(repo: Path) -> None:  # CCI-AC4
    spec = run_two_visits(repo, REACH_CRITERIA, draft_text="Reads `notes`")
    doc, folder = drafted(spec, repo, judged(repo)[0]["attempt"])
    assert doc["reach"] == {"ca": "notes"}  # two keys, none, and a key the references lack give none
    assert set(json.loads((folder / "fixture" / "references.json").read_text())) == {"notes", "tag"}
    none, none_folder = drafted(spec, repo, judged(repo, "draft")[0]["attempt"], "draft")
    assert none["reach"] == {} and json.loads((none_folder / "fixture" / "references.json").read_text()) == {}
