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
                  crit("cd", "Reads `ghost`"), crit("ce", "Reads `notes` and checks `verdict`")]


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
    # two reference keys, none, and a key the references lack give none; one reference key beside a key that is
    # no reference (`verdict` is the subject's) gives that reference key
    assert doc["reach"] == {"ca": "notes", "ce": "notes"}
    assert set(json.loads((folder / "fixture" / "references.json").read_text())) == {"notes", "tag"}
    none, none_folder = drafted(spec, repo, judged(repo, "draft")[0]["attempt"], "draft")
    assert none["reach"] == {} and json.loads((none_folder / "fixture" / "references.json").read_text()) == {}


def given_of(spec: Any, state: dict[str, Any]) -> dict[str, Any]:
    from tempergraph.improve import intake

    return intake._given(spec, "review", state)


def kind_of(spec: Any, **unit: Any) -> Any:
    """The visit spec with the `review` unit changed (its kind, contest) and the other units added or replaced."""
    others = {k: v for k, v in unit.items() if k != "review"}
    review = dataclasses.replace(spec.units["review"], **unit.get("review", {}))
    return dataclasses.replace(spec, units={**spec.units, "review": review, **others})


def judged_state(**over: Any) -> dict[str, Any]:
    state: dict[str, Any] = {
        "request": {"inputs": {"request": "Release notes"}}, "attempts": {"review": {"attempt": 1, "text": "acct"}},
        "artifacts": {"draft": {"notes": "n.md"}, "review": {"verdict": "ok"}}, "values": {"draft": {"tag": "x"}}}
    return {**state, **over}


def test_a_council_gate_is_rebuilt_as_the_judge_node_gave_it(tmp_path: Path) -> None:  # CCI-AC1
    spec = kind_of(visit_spec(), review={"kind": "council"})  # `_given` reads the unit's kind only
    state = judged_state(values={"draft": {"tag": "x"}, "review": {"decision": "Pick A", "positions": "A: x", "k": "v"}})
    given = given_of(spec, state)
    assert given["subject"] == {"decision": "Pick A"}  # the judge grades `decision` alone (CNL-B4)
    assert given["references"] == {"notes": "n.md", "tag": "x", "positions": "A: x"}
    plain = given_of(visit_spec(), state)
    assert plain["subject"] == {"verdict": "ok", "decision": "Pick A", "positions": "A: x", "k": "v"}


def test_a_contest_slot_is_rebuilt_with_its_own_keys_only(tmp_path: Path) -> None:  # CCI-AC1
    from tempergraph.contracts import ContestSpec

    spec = kind_of(visit_spec(), review={"contest": ContestSpec()})
    arts = {"draft": {"notes": "n.md"}, "review": {"verdict[s1]": "one", "verdict[s2]": "two"}}
    vals = {"draft": {"tag": "x"}, "review": {"mark[s1]": "m1", "mark[s2]": "m2"}}
    slot = judged_state(artifacts=arts, values=vals, attempts={"review": {"attempt": 1, "text": "a", "item": "s1"}})
    assert given_of(spec, slot)["subject"] == {"verdict": "one", "mark": "m1"}  # CTS-B3: no other slot's key
    whole = judged_state(artifacts=arts, values=vals, attempts={"review": {"attempt": 1, "text": "a"}})
    assert given_of(spec, whole)["subject"] == {"verdict[s1]": "one", "verdict[s2]": "two", "mark[s1]": "m1",
                                                "mark[s2]": "m2"}


def test_the_answers_a_gate_lists_among_its_references_are_read(tmp_path: Path) -> None:  # CCI-AC1
    from tempergraph.run import asking

    judge_spec = dataclasses.replace(visit_spec().units["review"].gate.judge, references=["notes", "answers"])
    review = visit_spec().units["review"]
    spec = kind_of(visit_spec(), review={"gate": dataclasses.replace(review.gate, judge=judge_spec)},
                   details=dataclasses.replace(visit_spec().units["draft"], kind="ask"))
    path = tmp_path / "answers.json"
    asking.store(path, "details", {"ticket": "T-9", "scope": ["a", "b"]}, done=True, defaulted=["scope"])
    held = judged_state(artifacts={"draft": {"notes": "n.md"}, "review": {"verdict": "ok"},
                                   "details": {"answers": str(path)}})
    given = given_of(spec, held)
    assert given["references"]["answers"] == "ticket: T-9\nscope: a, b\nNames that took their default: scope"
    assert set(given["references"]) == {"notes", "answers"}
    path.write_text("not json")  # the judge ran on a file it could read: one it cannot read now is no rebuild
    with pytest.raises(cal.CalibrationError):
        given_of(spec, held)
    none = judged_state()  # no ask unit holds answers: the reference is left out, as the judge node leaves it
    assert "answers" not in given_of(spec, none)["references"]


# -- a rewritten case enters a package (CCI-B6 to CCI-B9, CCI-B13) --------------------------------------------------

REQUEST_CANARY = "CANARY-REQUEST please prepare the release notes for version one point two"
ACCOUNT_CANARY = "CANARY-ACCOUNT I wrote the notes into the file called notes dot md"
REVIEW_CANARY = "CANARY-REVIEW the reviewer said the second section reads far too long"
FEEDBACK_CANARY = "CANARY-FEEDBACK the person asked to shorten the opening paragraph"
ANSWER_CANARY = "CANARY-ANSWER the person said the notes are for the internal audience only"
SOURCE_LINE = "def compute_the_release_total(items): return sum(items)"
SHORT_OK, SHORT_REFUSED = "abcdefghijklmnopqrs", "abcdefghijklmnopqrst"
PUNCT = "-" * 30


def commit_files(repo: Path, files: dict[str, str]) -> None:
    import subprocess

    for name, text in files.items():
        (repo / name).write_text(text)
    subprocess.run(["git", "add", *files], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.email=t@example.invalid", "-c", "user.name=t", "commit", "-q", "-m", "files"],
                   cwd=repo, check=True)


def run_with_canaries(repo: Path, tmp_path: Path, criteria: list[Any] | None = None) -> Any:
    """A finished thread whose request and account carry canaries, in a workspace holding known lines."""
    commit_files(repo, {"src.py": SOURCE_LINE + "\n"})
    request = "\n".join([REQUEST_CANARY, SHORT_OK, SHORT_REFUSED, PUNCT, "short"])
    spec = dataclasses.replace(visit_spec(criteria), package_root=tmp_path / "pkg")
    (tmp_path / "pkg").mkdir()
    ex = standin("claude", steps=[
        answer("Wrote\nARTIFACT notes: notes.md\nARTIFACT tag: x", session_id="s-d1"),
        answer(f"{ACCOUNT_CANARY}\nARTIFACT verdict: ok", session_id="s-r1")],
        judges=[judge(verdict_block("MET")), judge(verdict_block(*(["MET"] * len(spec.units["review"].gate.criteria))))])
    out = start(spec, "T-1", {"request": request}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED, out.message
    evidence = run_dir(state_root_path(repo), "demo", "T-1") / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / "pull_request.jsonl").write_text(json.dumps({"review": REVIEW_CANARY}) + "\n")
    plant_feedback(spec, repo)
    plant_answers(repo)
    return spec


def plant_answers(repo: Path) -> None:
    """A person's answer to an `ask` unit is kept in the run folder's `answers/<unit>.json` (`asking.answers_path`);
    the checkpoint holds only that path, so the canary is in no snapshot and in no evidence file."""
    from tempergraph.run import asking

    run = run_dir(state_root_path(repo), "demo", "T-1")
    asking.store(asking.answers_path(run, "details"), "details", {"ticket": ANSWER_CANARY}, done=True)
    assert ANSWER_CANARY in (run / "answers" / "details.json").read_text()
    assert ANSWER_CANARY not in "".join(p.read_text(errors="ignore") for p in (run / "evidence").rglob("*")
                                        if p.is_file())


def plant_feedback(spec: Any, repo: Path) -> None:
    """A person's feedback is kept in the checkpoint state (`feedback`, gate.py): write it there, as a state write
    outside any node does, so that the canary is in a snapshot of the thread's history and in no evidence file."""
    from tempergraph.durability.checkpoint import observer_graph, open_saver, update_values
    from tempergraph.run.outcome import with_outcome

    root = state_root_path(repo)
    saver = open_saver(engine_file.checkpoint_of(root, "demo", "T-1"))
    try:
        cw = observer_graph(with_outcome(spec), saver)
        config = cw.config(THREAD)
        assert update_values(cw, config, {"feedback": {"draft": {"text": FEEDBACK_CANARY, "as": "feedback"}}})
        held = cw.graph.get_state(config).values["feedback"]
        assert FEEDBACK_CANARY in json.dumps(held)
    finally:
        saver.conn.close()
    assert FEEDBACK_CANARY not in "".join(p.read_text(errors="ignore") for p in (
        run_dir(root, "demo", "T-1") / "evidence").rglob("*") if p.is_file())


def rewrite(tmp_path: Path, name: str = "fx", **lines: str) -> Path:
    """A rewritten fixture: neutral text of its own, a workspace of its own."""
    fx = tmp_path / name
    (fx / "workspace").mkdir(parents=True)
    (fx / "request.md").write_text(lines.get("request", "Prepare notes about the first release.\n"))
    (fx / "account.md").write_text(lines.get("account", "The notes were written to a file.\n"))
    (fx / "references.json").write_text(json.dumps({"notes": "notes.md", "tag": "x"}))
    (fx / "subject.json").write_text(json.dumps({"verdict": "ok"}))
    (fx / "workspace" / "main.txt").write_text(lines.get("workspace", "Nothing like the project.\n"))
    return fx


def first_draft(spec: Any, repo: Path, gate: str = "review") -> str:
    doc, _ = drafted(spec, repo, judged(repo, gate)[0]["attempt"], gate)
    return str(doc["draft_id"])


def add(spec: Any, repo: Path, draft_id: str, fixture: Path, case: str = "real-0") -> dict[str, Any]:
    from tempergraph.improve import intake

    return intake.add(state_root_path(repo), spec, "review", case, draft_id, fixture)


def test_a_rewritten_fixture_is_added_as_a_candidate_holdout_case(repo: Path, tmp_path: Path) -> None:  # CCI-AC5
    spec = run_with_canaries(repo, tmp_path, [crit("c-review", "Reads `notes`")])
    doc, _ = drafted(spec, repo, judged(repo)[0]["attempt"])
    assert doc["reach"] == {"c-review": "notes"}
    fx = rewrite(tmp_path)
    out = add(spec, repo, str(doc["draft_id"]), fx)
    folder = cal.calibration_dir(tmp_path / "pkg", "review") / "real-0"
    case = cal.load_case(folder, "review")
    assert out["case_id"] == "real-0"
    assert (case.provenance, case.state, case.split, case.labels) == ("harvested", "candidate", "holdout", [])
    assert (folder / "fixture" / "request.md").read_text() == (fx / "request.md").read_text()
    for key in ("thread", "run_id", "gate", "attempt", "judgement", "head_commit", "dirty", "criteria_digest"):
        assert case.doc["origin"][key] == doc[key]
    assert case.reach == {"c-review": "notes"}
    assert not list((tmp_path / "pkg").rglob("scores.jsonl"))
    # a key the offered references lack drops its reach
    (fx / "references.json").write_text(json.dumps({"tag": "x"}))
    add(spec, repo, str(doc["draft_id"]), fx, "real-1")
    assert cal.load_case(cal.calibration_dir(tmp_path / "pkg", "review") / "real-1", "review").reach == {}


def test_the_drafts_own_fixture_and_a_held_case_id_are_refused(repo: Path, tmp_path: Path) -> None:  # CCI-AC5
    spec = run_with_canaries(repo, tmp_path)
    did = first_draft(spec, repo)
    own = state_root_path(repo) / "evals" / "drafts" / "review" / did / "fixture"
    before = tree(tmp_path / "pkg")
    with pytest.raises(cal.CalibrationError):
        add(spec, repo, did, own)
    assert tree(tmp_path / "pkg") == before
    add(spec, repo, did, rewrite(tmp_path))
    held = tree(tmp_path / "pkg")
    with pytest.raises(cal.CalibrationError):
        add(spec, repo, did, rewrite(tmp_path, "fx2", request="Another neutral request about notes.\n"))
    assert tree(tmp_path / "pkg") == held


def test_a_line_of_the_threads_text_is_refused_by_file_and_line_only(repo: Path, tmp_path: Path) -> None:  # CCI-AC6
    spec = run_with_canaries(repo, tmp_path)
    did = first_draft(spec, repo)
    root = state_root_path(repo)
    state_before = tree(root)
    canaries = (REQUEST_CANARY, ACCOUNT_CANARY, REVIEW_CANARY, FEEDBACK_CANARY, ANSWER_CANARY)
    offered = (REQUEST_CANARY, f"{ACCOUNT_CANARY} ARTIFACT verdict: ok", REVIEW_CANARY, FEEDBACK_CANARY,
               ANSWER_CANARY, f"ticket: {ANSWER_CANARY}")  # an answer, as typed and as the judge was given it (ASK-B3)
    for i, canary in enumerate(offered):
        fx = rewrite(tmp_path, f"bad{i}", request=f"Neutral first line here.\n{canary}\n")
        with pytest.raises(cal.CalibrationError) as exc:
            add(spec, repo, did, fx, f"bad-{i}")
        message = str(exc.value)
        assert "request.md" in message and "2" in message and "CANARY" not in message
        assert not (tmp_path / "pkg" / "evals").exists() and tree(root) == state_before
    ok = add(spec, repo, did, rewrite(tmp_path))
    assert "CANARY" not in json.dumps(ok)
    for p in (tmp_path / "pkg").rglob("*"):
        if p.is_file():
            assert not any(c in p.read_text(errors="ignore") for c in canaries)


def test_a_source_the_verb_cannot_read_refuses_with_nothing_written(repo: Path, tmp_path: Path) -> None:  # CCI-AC6
    import shutil

    spec = run_with_canaries(repo, tmp_path)
    did = first_draft(spec, repo)
    root = state_root_path(repo)
    fx = rewrite(tmp_path)
    run = run_dir(root, "demo", "T-1")
    evidence = run / "evidence"
    moved = tmp_path / "evidence.moved"
    shutil.move(str(evidence), moved)
    evidence.write_text("not a folder")  # evidence that cannot be read
    with pytest.raises(cal.CalibrationError):
        add(spec, repo, did, fx)
    evidence.unlink()
    shutil.move(str(moved), evidence)
    answers = run / "answers"
    shutil.move(str(answers), tmp_path / "answers.moved")
    answers.write_text("not a folder")  # answers that cannot be read
    with pytest.raises(cal.CalibrationError):
        add(spec, repo, did, fx)
    answers.unlink()
    shutil.move(str(tmp_path / "answers.moved"), answers)
    checkpoint =engine_file.checkpoint_of(root, "demo", "T-1")
    saved = checkpoint.read_bytes()
    checkpoint.unlink()
    with pytest.raises(cal.CalibrationError):
        add(spec, repo, did, fx)
    checkpoint.write_bytes(saved)
    assert not (tmp_path / "pkg" / "evals").exists()


def test_a_link_in_the_offered_folder_is_refused(repo: Path, tmp_path: Path) -> None:
    spec = run_with_canaries(repo, tmp_path)
    did = first_draft(spec, repo)
    linked = rewrite(tmp_path, "fx-link")
    (linked / "workspace" / "link.txt").symlink_to(tmp_path / "fx" / "request.md")
    with pytest.raises(cal.CalibrationError):
        add(spec, repo, did, linked)
    assert not (tmp_path / "pkg" / "evals").exists()


def test_a_fixture_keeping_the_graded_workspace_files_is_added(repo: Path, tmp_path: Path) -> None:  # CCI-AC7
    spec = run_with_canaries(repo, tmp_path)
    did = first_draft(spec, repo)
    # CCI-B7, CCI-B9: no line of a workspace is compared; the files of the graded commit are added as they are
    fx = rewrite(tmp_path, "fx-graded")
    (fx / "workspace" / "src.py").write_text(SOURCE_LINE + "\n")
    assert add(spec, repo, did, fx, "case-graded")["case_id"] == "case-graded"
    held = cal.calibration_dir(tmp_path / "pkg", "review") / "case-graded" / "fixture" / "workspace"
    assert (held / "src.py").read_text() == SOURCE_LINE + "\n"
    assert (held / "main.txt").read_bytes() == (fx / "workspace" / "main.txt").read_bytes()


def test_the_comparison_limits(repo: Path, tmp_path: Path) -> None:  # CCI-AC8
    spec = run_with_canaries(repo, tmp_path)
    did = first_draft(spec, repo)

    def refused(**lines: str) -> bool:
        fx = rewrite(tmp_path, f"fx-{len(list(tmp_path.glob('fx-*')))}", **lines)
        try:
            add(spec, repo, did, fx, f"case-{fx.name}")
        except cal.CalibrationError:
            return True
        return False

    assert not refused(request=SHORT_OK + "\n")
    assert refused(request=SHORT_REFUSED + "\n")
    assert not refused(request=PUNCT + "\n")


def test_no_filing_or_publishing_module_imports_the_intake_module() -> None:  # CCI-AC8, SEC-AC3
    from .conftest import SRC

    importers = []
    for p in sorted(Path(SRC).rglob("*.py")):
        text = p.read_text(encoding="utf-8")
        if p.name != "intake.py" and ("improve.intake" in text or "improve import intake" in text
                                      or "from . import intake" in text or "from .intake" in text):
            importers.append(p.name)
    assert set(importers) <= {"improve.py"}  # the CLI verb module only; no filing or publishing module


def test_add_and_reach_leave_a_reviewed_case_as_it_was(repo: Path, tmp_path: Path) -> None:  # CCI-AC10
    spec = run_with_canaries(repo, tmp_path)
    pkg = tmp_path / "pkg"
    make_case(spec, "old-0", True, label=False)
    cal.write_label(spec, "review", "old-0", "c-review", "UNMET", "Planted.", "dana", person=True)
    old = case_json(spec, "old-0").read_bytes()
    did = first_draft(spec, repo)
    add(spec, repo, did, rewrite(tmp_path))
    cal.set_reach(spec, "review", "real-0", "c-review", "notes")
    assert case_json(spec, "old-0").read_bytes() == old
    us, _ = cal.usable(spec, "review")
    assert [u.case.case_id for u in us] == ["old-0"] and us[0].stale_labels == []
    assert all(c.state != "tune" and c.split == "holdout" for c in cal.cases(pkg, "review"))
    assert not list(pkg.rglob("scores.jsonl"))
    held = tree(cal.calibration_dir(pkg, "review") / "real-0")
    with pytest.raises(cal.CalibrationError):
        add(spec, repo, did, rewrite(tmp_path, "fx2"))
    assert tree(cal.calibration_dir(pkg, "review") / "real-0") == held and case_json(spec, "old-0").read_bytes() == old
