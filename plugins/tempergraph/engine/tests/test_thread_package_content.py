"""The held package content of a thread (TPC-B1 to TPC-B6): the store phase.

Fixture packages are built in a temporary folder; the engine's tests name no workflow.
"""

from __future__ import annotations

import dataclasses
import json
import os
import shutil
import tempfile
import textwrap
import time
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.durability import engine_file as ef
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import calibration as cal
from tempergraph.package import held
from tempergraph.package.loader import load_package
from tempergraph.run import outcome_trust
from tempergraph.run.rerun import rerun
from tempergraph.run.runner import resume, start
from tempergraph.store import logs
from tempergraph.store.layout import run_dir, state_root_path

from .conftest import hash_tree
from .fixtures.packages import minimal_package, write
from .fixtures.subworkflows import home_dir, register_workflow, remove_registry
from .fixtures.workflows import two_step
from .test_calibration import gold, spec_at
from .test_calibration import judge_ex as calibration_judge
from .test_run import DRAFT, NO_SLEEP, REVIEW, go, judge, registry, verdict_block
from .test_subworkflow_run import WORK, parent
from .test_subworkflow_run import records as parent_records

CODE = '''from tempergraph.api import Gate, Step, Workflow, text


def check(ctx):
    return None


def workflow():
    return Workflow(
        order=["draft"],
        units={"draft": Step(prompt=text("prompts/draft.md"), tools=["read", "write"], produces={"notes": "file"},
                             summary="Write", timeout_s=60, model="medium", gate=Gate(check=check))},
    )
'''


def write_package(base: Path, workflow: str = "held-fix", prompt: str = "Write notes.md.\n") -> Path:
    """A loadable fixture package: manifests, pyproject, one check module, one prompt and one file under `evals/`."""
    root = base / f"{workflow}-tgraph"
    module = workflow.replace("-", "_")
    (root / ".claude-plugin").mkdir(parents=True, exist_ok=True)
    (root / ".claude-plugin" / "plugin.json").write_text(json.dumps(
        {"name": f"{workflow}-tgraph", "version": "0.1.0", "description": "fixture", "dependencies": ["tempergraph"]}),
        encoding="utf-8")
    (root / "tempergraph.json").write_text(json.dumps(
        {"schema_version": 1, "name": workflow, "entry": f"{module}:workflow", "workflow_api": 1}), encoding="utf-8")
    (root / "prompts").mkdir(exist_ok=True)
    (root / "prompts" / "draft.md").write_text(prompt, encoding="utf-8")
    (root / "workflow" / module).mkdir(parents=True, exist_ok=True)
    (root / "workflow" / "pyproject.toml").write_text(
        f'[project]\nname = "tgwf-{workflow}"\nrequires-python = ">=3.11"\ndependencies = []\n', encoding="utf-8")
    (root / "workflow" / module / "__init__.py").write_text(CODE, encoding="utf-8")
    (root / "evals" / "checks" / "draft").mkdir(parents=True, exist_ok=True)
    (root / "evals" / "checks" / "draft" / "case.json").write_text("{}", encoding="utf-8")
    return root


def run_folder(tmp_path: Path, workflow: str = "held-fix", task: str = "T-1") -> Path:
    folder = tmp_path / "state" / "runs" / workflow / task
    folder.mkdir(parents=True)
    return folder


def test_hold_copies_the_content_and_loads_with_the_registered_version(tmp_path: Path) -> None:  # TPC-AC1, AC 1
    registered = write_package(tmp_path)
    folder = run_folder(tmp_path)
    kept = held.hold(registered, folder, "held-fix")
    assert kept == held.content_dir(folder, "held-fix") == folder / "content" / "held-fix"
    assert (kept / "tempergraph.json").is_file() and (kept / ".claude-plugin" / "plugin.json").is_file()
    assert (kept / "workflow" / "pyproject.toml").is_file()
    assert (kept / "prompts" / "draft.md").read_text(encoding="utf-8") == "Write notes.md.\n"
    assert (kept / "workflow" / "held_fix" / "__init__.py").is_file()
    assert not (kept / "evals").exists()
    side = [p for p in kept.iterdir() if p.is_file() and p.name not in ("tempergraph.json",)]
    assert side and any(str(registered.resolve()) in p.read_text(encoding="utf-8") for p in side)
    original = load_package(registered)
    got = held.load_held(folder, "held-fix")
    assert got is not None and got.workflow_version == original.workflow_version
    assert got.spec.package_root == kept.resolve()
    assert folder.resolve() in got.spec.package_root.parents  # type: ignore[union-attr]


def test_load_held_is_none_without_a_held_folder(tmp_path: Path) -> None:  # TPC-AC5 (TPC-B5), AC 4
    assert held.load_held(run_folder(tmp_path), "held-fix") is None


def test_replace_swaps_the_content_and_leaves_no_staging_folder(tmp_path: Path) -> None:  # TPC-AC4, AC 3
    registered = write_package(tmp_path)
    folder = run_folder(tmp_path)
    held.hold(registered, folder, "held-fix")
    first = held.load_held(folder, "held-fix")
    assert first is not None
    write_package(tmp_path, prompt="Write notes.md, then a summary.\n")
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    staged = held.stage(registered, scratch)
    assert (staged / "prompts" / "draft.md").read_text(encoding="utf-8").startswith("Write notes.md, then")
    held.replace(folder, "held-fix", staged)
    second = held.load_held(folder, "held-fix")
    assert second is not None and second.workflow_version != first.workflow_version
    assert second.workflow_version == load_package(registered).workflow_version
    assert not staged.exists()
    assert sorted(p.name for p in (folder / "content").iterdir()) == ["held-fix"]


def test_remove_leaves_the_other_files_of_the_run_folder(tmp_path: Path) -> None:  # TPC-AC6
    registered = write_package(tmp_path)
    folder = run_folder(tmp_path)
    (folder / "run.jsonl").write_text("{}\n", encoding="utf-8")
    held.hold(registered, folder, "held-fix")
    held.remove(folder)
    assert not (folder / "content").exists() and (folder / "run.jsonl").is_file()
    held.remove(folder)  # nothing held: no error


def test_registered_root_names_the_registered_folder_of_a_held_spec(tmp_path: Path) -> None:  # TPC-AC1, AC 4
    registered = write_package(tmp_path)
    folder = run_folder(tmp_path)
    held.hold(registered, folder, "held-fix")
    got = held.load_held(folder, "held-fix")
    assert got is not None
    assert held.registered_root(got.spec) == registered.resolve()
    plain = load_package(registered).spec
    assert held.registered_root(plain) == plain.package_root
    import dataclasses

    assert held.registered_root(dataclasses.replace(plain, package_root=None)) is None


# -- retention (TPC-B6, LOS-B15, LOS-B16) -----------------------------------------------------------------------


def thread(root: Path, task: str, *, code: int | None, days: float, registered: Path) -> Path:
    folder = root / "runs" / "held-fix" / task
    folder.mkdir(parents=True)
    (folder / "run.jsonl").write_text("{}\n", encoding="utf-8")
    held.hold(registered, folder, "held-fix")
    if code is not None:
        ex = folder / "exit.json"
        ex.write_text(json.dumps({"exit_code": code}), encoding="utf-8")
        t = time.time() - days * 86_400
        os.utime(ex, (t, t))
    return folder


def test_prune_lists_the_content_of_a_finished_thread_past_the_rule_only(tmp_path: Path) -> None:  # TPC-AC6, AC 1
    registered = write_package(tmp_path)
    root = tmp_path / "state"
    old = thread(root, "T-old", code=0, days=40, registered=registered)
    young = thread(root, "T-young", code=0, days=1, registered=registered)
    paused = thread(root, "T-paused", code=3, days=40, registered=registered)
    plan = logs.plan_prune(root, older_than_days=30)
    assert old / "content" in plan.remove
    assert not [p for p in plan.remove if str(p).startswith((str(young), str(paused)))]
    before = hash_tree(paused / "content")
    assert logs.apply(plan) == []
    assert not (old / "content").exists() and (old / "run.jsonl").is_file()
    assert hash_tree(paused / "content") == before and (young / "content").is_dir()


def test_a_dry_run_removes_nothing_and_keep_failed_keeps_the_content(tmp_path: Path) -> None:  # TPC-AC6, AC 1
    registered = write_package(tmp_path)
    root = tmp_path / "state"
    old = thread(root, "T-old", code=0, days=40, registered=registered)
    failed = thread(root, "T-failed", code=5, days=40, registered=registered)
    before = hash_tree(root)
    plan = logs.plan_prune(root, older_than_days=30, keep_failed=True)
    assert old / "content" in plan.remove and failed / "content" not in plan.remove
    assert hash_tree(root) == before  # planning (the --dry-run listing) writes nothing
    assert failed / "content" in logs.plan_prune(root, older_than_days=30, keep_failed=False).remove


# -- threads run on their held content (TPC-B1 to TPC-B5; phase 2) ------------------------------------------------
# The fixture package has two units with a person's approval between them; its review check passes in the first
# registration and fails in the second (`v2-evidence`), so a gate result shows which content a process ran on.

NAME = "held-run"
DECLARATION = '''
from tempergraph.api import Gate, Judge, Routing, Step, Value, Workflow, text

from .checks import draft_check, review_check


def workflow():
    return Workflow(
        order=["@FIRST@", "review"],
        routing=Routing(description="Two units with a person's approval between them"),
        issue_repository="acme/held",
        units={
            "@FIRST@": Step(prompt="Draft {request} into notes.md", tools=["read", "write"], produces={"notes": "file"},
                            gate=Gate(check=draft_check, approval=True,
                                      judge=Judge(file="judges/draft.md", references=["notes"]))),
            "review": Step(prompt=text("prompts/review.md"), tools=["read"],
                           produces={"verdict": Value(choices=["ok", "redo"])},
                           gate=Gate(check=review_check, retry_budget=0,
                                     judge=Judge(file="judges/draft.md", references=["notes"]))),
        },
    )
'''
CHECKS = '''
from tempergraph.api import CheckFinding, CheckResult


def draft_check(ctx):
    return CheckResult(result="PASS", evidence="ok", findings=[CheckFinding(status="pass", criterion="rn-first",
                                                                           message="ok")])


def review_check(ctx):
    return CheckResult(result="@RESULT@", evidence="@TAG@-evidence",
                       findings=[CheckFinding(status="@STATUS@", criterion="rn-review", message="@TAG@-evidence")])
'''
DRAFT_STEP = answer("Wrote notes.md\nARTIFACT notes: notes.md", session_id="s-draft")


def outcome(first: str) -> dict[str, Any]:
    def crit(cid: str, check: str) -> dict[str, Any]:
        return {"id": cid, "severity": "blocker", "verified_by": "check", "serves": ["rn-complete"],
                "text": f"{cid} holds", "verifier": {"check": check}}

    return {"schema_version": 1, "revision": 1, "statement": "Notes are made and reviewed.",
            "deliverables": [{"key": "notes", "kind": "file", "where": "the run's branch"}],
            "final": [{"id": "rn-complete", "severity": "blocker", "verified_by": "judge", "text": "The notes are complete",
                       "check_method": "Read the notes",
                       "verifier": {"references": ["notes"], "scale": {
                           "met": "complete", "partial": "no partial: any gap is UNMET", "unmet": "a gap",
                           "evidence": "the gaps"}}}],
            "intermediate": {first: {"statement": "Notes drafted", "criteria": [crit("rn-first", "draft_check")]},
                             "review": {"statement": "Notes reviewed", "criteria": [crit("rn-review", "review_check")]}},
            "assumptions": [], "revisions": []}


def make_package(base: Path, tag: str = "v1", *, first: str = "draft") -> Path:
    """The fixture package at content `tag`: `v1` passes the review check, anything else fails it."""
    root = minimal_package(base, NAME, declaration=DECLARATION.replace("@FIRST@", first))
    write(root, "outcome.json", outcome(first))
    rewrite(root, tag)
    return root


def rewrite(root: Path, tag: str) -> None:
    """Register the package again with another check and prompt: the same folder, new content."""
    fail = tag != "v1"
    write(root / "workflow" / NAME.replace("-", "_"), "checks.py", textwrap.dedent(CHECKS).replace(
        "@RESULT@", "FAIL" if fail else "PASS").replace("@STATUS@", "fail" if fail else "pass").replace("@TAG@", tag))
    write(root, "prompts/review.md", f"Review {{notes}} ({tag}prompt)\n")


def work(req: SessionRequest) -> SessionResult:
    (req.workdir / "notes.md").write_text("# Added\n# Removed\n")
    return answer("Wrote notes.md\nARTIFACT notes: notes.md", session_id="s-draft")


def begin(repo: Path, spec: Any, task: str = "T-1", workflow: str = NAME) -> Path:
    ex = standin("claude", steps=[work], judges=[judge()] * 3)
    out = start(spec, task, {"request": "Release 1.2 notes"}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.PAUSED, out.message
    return run_dir(state_root_path(repo), workflow, task)


def proceed(repo: Path, spec: Any, task: str = "T-1") -> tuple[Any, Any]:
    ex = standin("claude", steps=[REVIEW], judges=[judge()] * 3)
    return resume(spec, task, repo, registry(ex), decision="proceed", settings=NO_SLEEP), ex


def kinds(folder: Path) -> list[str]:
    return [json.loads(ln)["kind"] for ln in (folder / "run.jsonl").read_text().splitlines()]


def everything(folder: Path) -> bytes:
    return b"".join(p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file() and "content" not in p.parts)


def test_a_thread_keeps_the_content_it_started_on_after_a_registration(repo: Path, tmp_path: Path) -> None:  # TPC-AC1, AC 1
    root = make_package(tmp_path / "pkgs")
    v1 = load_package(root)
    folder = begin(repo, v1.spec)
    assert held.load_held(folder, NAME).workflow_version == v1.workflow_version  # type: ignore[union-attr]
    assert ef.read(state_root_path(repo), NAME, "T-1")["history"][-1]["workflow_version"] == v1.workflow_version
    rewrite(root, "v2")
    v2 = load_package(root)
    assert v2.workflow_version != v1.workflow_version
    out, ex = proceed(repo, v2.spec)
    assert out.exit_code is ExitCode.FINISHED, (out.message, out.payload)  # version 1's check passes
    assert "workflow_changed" not in kinds(folder)
    assert not [r for r in map(json.loads, (folder / "run.jsonl").read_text().splitlines()) if r.get("moved_from")]
    assert any("v1prompt" in c.request.prompt for c in ex.calls)
    assert not any("v2prompt" in c.request.prompt for c in ex.calls)
    assert b"v2-evidence" not in everything(folder) and b"v1-evidence" in everything(folder)
    assert ef.read(state_root_path(repo), NAME, "T-1")["history"][-1]["workflow_version"] == v1.workflow_version


def overlay_check(ctx):  # type: ignore[no-untyped-def]
    from tempergraph.api import CheckFinding, CheckResult

    return CheckResult(result="PASS", evidence="overlay-evidence",
                       findings=[CheckFinding(status="pass", criterion="rn-review", message="overlay-evidence")])


def test_a_resume_on_equal_versions_keeps_the_spec_the_caller_gave(repo: Path, tmp_path: Path) -> None:  # AC 4, TPC-B2
    from tempergraph.contracts import CallableRef

    root = make_package(tmp_path / "pkgs")
    v1 = load_package(root)
    folder = begin(repo, v1.spec)
    review = v1.spec.units["review"]
    ref = CallableRef(module=__name__, qualname="overlay_check", func=overlay_check)
    given = dataclasses.replace(v1.spec, units={**v1.spec.units, "review": dataclasses.replace(
        review, gate=dataclasses.replace(review.gate, check=ref))})  # the registered content, with one check swapped
    out, _ = proceed(repo, given)
    assert out.exit_code is ExitCode.FINISHED, (out.message, out.payload)
    assert b"overlay-evidence" in everything(folder) and "workflow_changed" not in kinds(folder)


def test_a_thread_started_after_a_registration_holds_the_new_content(repo: Path, tmp_path: Path) -> None:  # TPC-AC1, AC 1, AC 4
    root = make_package(tmp_path / "pkgs")
    rewrite(root, "v2")
    v2 = load_package(root)
    folder = begin(repo, v2.spec)
    assert held.load_held(folder, NAME).workflow_version == v2.workflow_version  # type: ignore[union-attr]
    out, _ = proceed(repo, v2.spec)
    assert out.exit_code is ExitCode.PAUSED and out.payload is not None and out.payload["unit"] == "review"
    assert b"v2-evidence" in everything(folder)


def test_two_threads_on_two_versions_each_run_their_own_check(repo: Path, tmp_path: Path) -> None:  # TPC-AC1, AC 1
    root = make_package(tmp_path / "pkgs")
    first = begin(repo, load_package(root).spec, "T-1")
    rewrite(root, "v2")
    v2 = load_package(root)
    second = begin(repo, v2.spec, "T-2")
    out2, _ = proceed(repo, v2.spec, "T-2")
    out1, _ = proceed(repo, v2.spec, "T-1")
    assert out1.exit_code is ExitCode.FINISHED and out2.exit_code is ExitCode.PAUSED
    assert b"v2-evidence" not in everything(first) and b"v2-evidence" in everything(second)


# -- children (TPC-B2, SWF-B3, SWF-B8) -----------------------------------------------------------------------------


def child_ex(steps: list[Any]) -> Any:
    return standin("claude", steps=steps, judges=[judge()] * 5)


def test_a_parent_paused_inside_a_child_resumes_on_the_child_it_started_with(repo: Path, tmp_path: Path) -> None:  # TPC-AC2, AC 1
    pkgs = tmp_path / "pkgs"
    croot = register_workflow(home_dir(), pkgs, "child", produces=["overview"], approval=True)
    v1 = load_package(croot).workflow_version
    out = start(parent(), "T-1", {"request": "Release 1.2 notes"}, repo,
                registry(child_ex([DRAFT_STEP, WORK, REVIEW])), NO_SLEEP)
    assert out.exit_code is ExitCode.PAUSED, out.message
    folder = run_dir(state_root_path(repo), "deliver", "T-1")
    assert (folder / "content" / "child").is_dir()
    register_workflow(home_dir(), pkgs, "child", produces=["overview"])  # registered again: no approval pause
    assert load_package(croot).workflow_version != v1
    after = resume(parent(), "T-1", repo, registry(child_ex([REVIEW])), decision="proceed", settings=NO_SLEEP)
    assert after.exit_code is ExitCode.FINISHED, (after.message, after.payload)
    assert "workflow_changed" not in [r["kind"] for r in parent_records(repo)]
    assert held.load_held(folder, "child").workflow_version == v1  # type: ignore[union-attr]


def test_a_parent_that_has_not_reached_the_child_runs_the_child_registered_when_it_started(
        repo: Path, tmp_path: Path) -> None:  # TPC-AC2, AC 1
    pkgs = tmp_path / "pkgs"
    register_workflow(home_dir(), pkgs, "child", produces=["overview"])
    spec = parent()
    draft = spec.units["draft"]
    spec = dataclasses.replace(spec, units={**spec.units, "draft": dataclasses.replace(
        draft, gate=dataclasses.replace(draft.gate, approval=True))})
    out = start(spec, "T-1", {"request": "Release 1.2 notes"}, repo, registry(child_ex([DRAFT_STEP])), NO_SLEEP)
    assert out.exit_code is ExitCode.PAUSED, out.message
    register_workflow(home_dir(), pkgs, "child", produces=["overview"], approval=True)  # now it would pause for a person
    after = resume(spec, "T-1", repo, registry(child_ex([WORK, REVIEW])), decision="proceed", settings=NO_SLEEP)
    assert after.exit_code is ExitCode.FINISHED, (after.message, after.payload)
    assert (run_dir(state_root_path(repo), "deliver", "T-1") / "content" / "child").is_dir()


def test_a_child_removed_from_the_registry_is_still_refused(repo: Path, tmp_path: Path) -> None:  # TPC-AC2, AC 1, SWF-B8
    register_workflow(home_dir(), tmp_path / "pkgs", "child", produces=["overview"], approval=True)
    out = start(parent(), "T-1", {"request": "Release 1.2 notes"}, repo,
                registry(child_ex([DRAFT_STEP, WORK, REVIEW])), NO_SLEEP)
    assert out.exit_code is ExitCode.PAUSED, out.message
    remove_registry(home_dir())
    before = hash_tree(state_root_path(repo))
    after = resume(parent(), "T-1", repo, registry(child_ex([REVIEW])), decision="proceed", settings=NO_SLEEP)
    assert after.exit_code is ExitCode.USAGE and after.reason == "child_removed"
    assert hash_tree(state_root_path(repo)) == before


# -- a thread that holds none (TPC-B5, MIG-B15, MIG-B16) -------------------------------------------------------------


def test_a_thread_with_no_held_content_takes_the_registered_content(repo: Path, tmp_path: Path) -> None:  # TPC-AC5, AC 4
    root = make_package(tmp_path / "pkgs")
    v1 = load_package(root)
    folder = begin(repo, v1.spec)
    shutil.rmtree(folder / "content", ignore_errors=True)
    out, _ = proceed(repo, v1.spec)  # equal versions: no notice, and the content is held from here on
    assert out.exit_code is ExitCode.FINISHED, (out.message, out.payload)
    assert "workflow_changed" not in kinds(folder)
    assert held.load_held(folder, NAME).workflow_version == v1.workflow_version  # type: ignore[union-attr]


def test_a_thread_with_no_held_content_moves_under_the_migration_tests(repo: Path, tmp_path: Path) -> None:  # TPC-AC5, AC 4
    root = make_package(tmp_path / "pkgs")
    folder = begin(repo, load_package(root).spec)
    shutil.rmtree(folder / "content", ignore_errors=True)
    rewrite(root, "v2")
    v2 = load_package(root)
    out, _ = proceed(repo, v2.spec)
    assert out.exit_code is ExitCode.PAUSED  # the registered check fails: the thread runs on registered content
    assert kinds(folder).count("workflow_changed") == 1
    assert held.load_held(folder, NAME).workflow_version == v2.workflow_version  # type: ignore[union-attr]


def test_a_thread_with_no_held_content_is_refused_when_the_registered_content_breaks_its_path(
        repo: Path, tmp_path: Path) -> None:  # TPC-AC5, AC 4
    folder = begin(repo, load_package(make_package(tmp_path / "pkgs")).spec)
    shutil.rmtree(folder / "content", ignore_errors=True)
    other =load_package(make_package(tmp_path / "other", first="intake"))  # the paused unit `draft` is gone
    before = hash_tree(state_root_path(repo))
    out, _ = proceed(repo, other.spec)
    assert out.exit_code is ExitCode.USAGE and out.reason == "workflow_changed" and "draft" in out.message
    assert hash_tree(state_root_path(repo)) == before and not (folder / "content").exists()


def test_a_thread_of_a_workflow_with_no_package_holds_nothing(repo: Path) -> None:  # TPC-AC5, AC 4
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge(verdict_block("UNVERIFIABLE"))])
    assert go(repo, ex).exit_code is ExitCode.PAUSED
    ex2 = standin("claude", steps=[REVIEW], judges=[judge()])
    out = resume(two_step(), "T-1", repo, registry(ex2), decision="proceed", settings=NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED
    assert not (run_dir(state_root_path(repo), "demo", "T-1") / "content").exists()


# -- what lies outside the content (TPC-B1, ADR A1) ----------------------------------------------------------------


def held_spec_of(registered_spec: Any, tmp_path: Path) -> Any:
    """A spec whose package folder is a held folder that names `registered_spec`'s folder as its source."""
    kept = tmp_path / "state" / "runs" / "demo" / "T-1" / "content" / "pkg"
    kept.mkdir(parents=True)
    (kept / held.SIDECAR).write_text(str(registered_spec.package_root), encoding="utf-8")
    return dataclasses.replace(registered_spec, package_root=kept)


def test_check_fixtures_are_read_from_the_registered_folder(tmp_path: Path) -> None:  # AC 4, TPC-B1
    root = make_package(tmp_path / "pkgs")
    loaded = load_package(root)
    folder = run_folder(tmp_path, NAME)
    kept = held.hold(root, folder, NAME)
    spec = held.load_held(folder, NAME).spec  # type: ignore[union-attr]
    assert not (kept / "evals").exists() and spec.outcome is not None
    assert outcome_trust.profile(spec.outcome, spec) == outcome_trust.profile(loaded.spec.outcome, loaded.spec)
    assert any(c["trust"] == "deterministic" for cov in outcome_trust.coverage(spec.outcome, spec) for c in cov.serving)


def test_calibration_cases_and_scores_stay_in_the_registered_folder(tmp_path: Path) -> None:  # AC 4, TPC-B1
    registered = spec_at(tmp_path / "registered")
    gold(registered, bad=1, good=1)
    spec = held_spec_of(registered, tmp_path)
    assert len(cal.usable(spec, "review")[0]) == 2  # the cases are read from the registered folder
    cal.score(spec, "review", calibration_judge(), repeats=1, variants=())
    assert (cal.calibration_dir(registered.package_root, "review") / "scores.jsonl").is_file()
    assert not (spec.package_root / "evals").exists()
    assert cal.state(spec, "review").state == cal.state(registered, "review").state  # the scores are read there too


def test_a_package_root_that_is_no_package_is_held_as_no_content(tmp_path: Path) -> None:  # AC 4, TPC-B5
    bare = tmp_path / "bare"
    bare.mkdir()
    spec = dataclasses.replace(two_step(), package_root=bare)
    folder = run_folder(tmp_path)
    got, children = held.on_start(spec, {}, folder)
    assert got is spec and children == {} and not (folder / held.CONTENT).exists()
    assert held.on_resume(spec, folder) == (spec, {}, [])


def test_a_gate_judge_may_read_the_content_a_thread_holds_and_the_dependency_is_found_beside_its_source(
        tmp_path: Path) -> None:  # AC 4, TPC-B2, GRD-B11, GRD-B13, ECC-B16
    from tempergraph.executors.claude import plugin_dirs
    from tempergraph.run.nodes import _judge_plugin_dir

    root = write_package(tmp_path / "market")
    write(root, ".claude-plugin/plugin.json", {"name": "held-fix-tgraph", "version": "0.1.0", "dependencies": ["engine-plugin"]})
    write(root.parent / "engine-plugin", ".claude-plugin/plugin.json", {"name": "engine-plugin"})
    folder = run_folder(tmp_path)
    state = tmp_path / "state"
    kept = held.hold(root, folder, "held-fix")
    work = tmp_path / "work"
    work.mkdir()
    assert _judge_plugin_dir(kept, work, state) == kept  # a held folder lies in a run's folder and holds no record
    assert _judge_plugin_dir(folder, work, state) is None  # the run's folder itself is still never named
    assert [d.resolve() for d in plugin_dirs(kept)] == [kept.resolve(), (root.parent / "engine-plugin").resolve()]


def test_the_improvement_ticket_names_the_registered_folder(tmp_path: Path) -> None:  # AC 4, TPC-B1
    from tempergraph.improve import child as improve_child

    from .test_run import with_outcome_spec

    registered = dataclasses.replace(with_outcome_spec(), package_root=tmp_path / "registered")
    spec = held_spec_of(registered, tmp_path)
    path = improve_child.hand_off(tmp_path / ".tempergraph", spec, "T-1", "demo/T-1",
                                  {"lenses": {"friction": False}, "fingerprints": [], "fault_fingerprints": []},
                                  dry_run=False, judge_executor="claude", home=tmp_path / "home")
    assert path is not None
    assert json.loads(path.read_text())["package_root"] == str(registered.package_root)


def test_a_switchs_rules_file_is_read_from_the_registered_folder(tmp_path: Path) -> None:  # AC 4, TPC-B1
    from tempergraph.run import complexity

    from .test_complexity import RULES, package, wf

    (tmp_path / "registered").mkdir()
    registered = dataclasses.replace(wf(), package_root=package(tmp_path / "registered", RULES))
    spec = held_spec_of(registered, tmp_path)  # the held folder holds no `routing/` (it is outside the content)
    assert not (spec.package_root / "routing").exists()
    got = complexity.load_rules(spec, "size", None)
    assert got["error"] is None and got["source"] == "package" and got["rules"] == RULES


def test_a_package_registered_once_gives_equal_versions_and_the_same_records(repo: Path, tmp_path: Path) -> None:  # AC 4
    root = make_package(tmp_path / "pkgs")
    v1 = load_package(root)
    folder = begin(repo, v1.spec)
    held_version = held.load_held(folder, NAME).workflow_version  # type: ignore[union-attr]
    out, _ = proceed(repo, load_package(root).spec)
    assert out.exit_code is ExitCode.FINISHED
    assert held_version == load_package(root).workflow_version == v1.workflow_version
    assert "workflow_changed" not in kinds(folder)


def test_a_rerun_starts_a_thread_that_holds_the_content_registered_then(repo: Path, tmp_path: Path) -> None:  # AC 4, TPC-B1
    root = make_package(tmp_path / "pkgs")
    folder = begin(repo, load_package(root).spec)
    out, _ = proceed(repo, load_package(root).spec)
    assert out.exit_code is ExitCode.FINISHED
    rewrite(root, "v2")
    v2 = load_package(root)
    ex = standin("claude", steps=[work], judges=[judge()] * 3)
    again = rerun(v2.spec, "T-1", repo, registry(ex), start_at="start", settings=NO_SLEEP, task_id="T-2")
    assert again.exit_code is ExitCode.PAUSED, again.message  # type: ignore[union-attr]
    new = run_dir(state_root_path(repo), NAME, "T-2")
    assert held.load_held(new, NAME).workflow_version == v2.workflow_version  # type: ignore[union-attr]
    assert held.load_held(folder, NAME).workflow_version != v2.workflow_version  # type: ignore[union-attr]


# -- seeing the versions and moving a thread (TPC-B3, TPC-B4; phase 3) ---------------------------------------------------


def via_cli(repo: Path, spec: Any, ex: Any, *argv: str, agent: bool = False, name: str = NAME
            ) -> tuple[int, Any, str]:
    from tempergraph.catalog import Catalog

    from .test_cli import cli

    signals = ({"CLAUDECODE": "1"}, False) if agent else ({}, True)
    return cli(repo, ex, *argv, catalog=Catalog(specs={name: spec}), signals=signals)


def paused_on_v1_with_v2_registered(repo: Path, tmp_path: Path, tag: str = "v2") -> tuple[Path, Path, Any, Any]:
    root = make_package(tmp_path / "pkgs")
    v1 = load_package(root)
    folder = begin(repo, v1.spec)
    rewrite(root, tag)
    return root, folder, v1, load_package(root)


def test_status_and_why_show_the_thread_version_and_the_registered_version(repo: Path, tmp_path: Path) -> None:
    # TPC-AC3, AC 2
    _, folder, v1, v2 = paused_on_v1_with_v2_registered(repo, tmp_path)
    code, doc, err = via_cli(repo, v2.spec, None, "status", f"{NAME}/T-1", "--json")
    assert code == 0, err
    row = doc["threads"][0]
    assert row["workflow_version"] == v1.workflow_version and row["registered_version"] == v2.workflow_version
    code, text, err = via_cli(repo, v2.spec, None, "why", f"{NAME}/T-1")
    assert code == 0, err
    assert v1.workflow_version in text and v2.workflow_version in text
    code, why, err = via_cli(repo, v2.spec, None, "why", f"{NAME}/T-1", "--json")
    assert code == 0, err
    assert why["workflow_version"] == v1.workflow_version and why["registered_version"] == v2.workflow_version
    assert list(why).index("workflow_version") == list(why).index("state") + 1


def test_a_package_registered_once_gives_one_id(repo: Path, tmp_path: Path) -> None:  # TPC-AC3, AC 2, AC 4
    root = make_package(tmp_path / "pkgs")
    v1 = load_package(root)
    begin(repo, v1.spec)
    row = via_cli(repo, v1.spec, None, "status", f"{NAME}/T-1", "--json")[1]["threads"][0]
    assert row["workflow_version"] == row["registered_version"] == v1.workflow_version


def test_a_workflow_with_no_package_has_a_null_registered_version(repo: Path) -> None:  # TPC-AC3, AC 2
    from tempergraph.catalog import Catalog

    from .test_cli import cli

    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    assert go(repo, ex).exit_code is ExitCode.PAUSED
    code, doc, err = cli(repo, None, "status", "demo/T-1", "--json", catalog=Catalog(specs={"demo": two_step()}))
    assert code == 0, err
    assert "registered_version" in doc["threads"][0] and doc["threads"][0]["registered_version"] is None
    assert "workflow_version" in doc["threads"][0]


def test_a_running_threads_why_document_keeps_its_four_keys(repo: Path, tmp_path: Path) -> None:  # TPC-AC3, AC 2
    from tempergraph.durability.lock import RunLock
    from tempergraph.store.layout import lock_path

    _, _, _, v2 = paused_on_v1_with_v2_registered(repo, tmp_path)
    lock = RunLock(lock_path(state_root_path(repo), NAME, "T-1")).acquire()
    try:
        code, doc, _ = via_cli(repo, v2.spec, None, "why", f"{NAME}/T-1", "--json")
    finally:
        lock.release()
    assert code == 0 and list(doc) == ["schema_version", "thread_id", "workflow", "state"]


def test_resume_use_registered_moves_the_thread_and_records_the_move(repo: Path, tmp_path: Path) -> None:
    # TPC-AC4, AC 3
    _, folder, v1, v2 = paused_on_v1_with_v2_registered(repo, tmp_path)
    ex = standin("claude", steps=[REVIEW], judges=[judge()] * 3)
    code, _, err = via_cli(repo, v2.spec, ex, "resume", NAME, "T-1", "--decision", "proceed", "--use-registered",
                           "--as-agent", "--reason", "request", agent=True)
    assert code == ExitCode.PAUSED, err  # version 2's review check fails
    recs = [json.loads(ln) for ln in (folder / "run.jsonl").read_text().splitlines()]
    changed = [r for r in recs if r["kind"] == "workflow_changed"]
    assert len(changed) == 1 and changed[0]["to_version"] == v2.workflow_version
    assert changed[0]["from_version"] == v1.workflow_version and "units" in changed[0]
    moved = [r for r in recs if r["kind"] == "run_started" and r.get("moved_from")]
    assert len(moved) == 1 and moved[0]["moved_from"]["workflow_version"] == v1.workflow_version
    assert moved[0]["caller"]["kind"] == "agent"
    assert held.load_held(folder, NAME).workflow_version == v2.workflow_version  # type: ignore[union-attr]
    assert b"v2-evidence" in everything(folder) and any("v2prompt" in c.request.prompt for c in ex.calls)
    ex2 = standin("claude", steps=[REVIEW], judges=[judge()] * 3)  # a later plain resume stays on the moved content
    again = via_cli(repo, v2.spec, ex2, "resume", NAME, "T-1", "--decision", "retry", "--reason", "request")
    assert again[0] != ExitCode.USAGE, again[2]
    assert held.load_held(folder, NAME).workflow_version == v2.workflow_version  # type: ignore[union-attr]
    assert kinds(folder).count("workflow_changed") == 1


def test_a_plain_resume_runs_the_version_the_thread_holds(repo: Path, tmp_path: Path) -> None:  # TPC-AC4, AC 3
    _, folder, v1, v2 = paused_on_v1_with_v2_registered(repo, tmp_path)
    ex = standin("claude", steps=[REVIEW], judges=[judge()] * 3)
    code, _, err = via_cli(repo, v2.spec, ex, "resume", NAME, "T-1", "--decision", "proceed")
    assert code == ExitCode.FINISHED, err
    assert "workflow_changed" not in kinds(folder)
    assert held.load_held(folder, NAME).workflow_version == v1.workflow_version  # type: ignore[union-attr]


def test_use_registered_with_equal_versions_writes_no_workflow_changed(repo: Path, tmp_path: Path) -> None:
    # TPC-AC4, AC 3
    root = make_package(tmp_path / "pkgs")
    v1 = load_package(root)
    folder = begin(repo, v1.spec)
    ex = standin("claude", steps=[REVIEW], judges=[judge()] * 3)
    code, _, err = via_cli(repo, v1.spec, ex, "resume", NAME, "T-1", "--decision", "proceed", "--use-registered")
    assert code == ExitCode.FINISHED, err
    assert "workflow_changed" not in kinds(folder)
    assert held.load_held(folder, NAME).workflow_version == v1.workflow_version  # type: ignore[union-attr]


def test_use_registered_is_refused_with_nothing_written_when_the_path_breaks(repo: Path, tmp_path: Path) -> None:
    # TPC-AC4, AC 3
    folder = begin(repo, load_package(make_package(tmp_path / "pkgs")).spec)
    other = load_package(make_package(tmp_path / "other", first="intake"))  # the paused unit `draft` is gone
    before = hash_tree(state_root_path(repo))
    held_before = held.load_held(folder, NAME).workflow_version  # type: ignore[union-attr]
    ex = standin("claude", steps=[REVIEW], judges=[judge()] * 3)
    code, _, err = via_cli(repo, other.spec, ex, "resume", NAME, "T-1", "--decision", "proceed", "--use-registered")
    assert code == ExitCode.USAGE and "draft" in err and "start a new thread" in err
    assert hash_tree(state_root_path(repo)) == before
    assert held.load_held(folder, NAME).workflow_version == held_before  # type: ignore[union-attr]


def test_use_registered_on_a_thread_that_holds_none_behaves_as_a_missing_content(repo: Path, tmp_path: Path) -> None:
    # TPC-AC4, TPC-AC5, AC 3
    _, folder, _, v2 = paused_on_v1_with_v2_registered(repo, tmp_path)
    shutil.rmtree(folder / "content")
    ex = standin("claude", steps=[REVIEW], judges=[judge()] * 3)
    code, _, err = via_cli(repo, v2.spec, ex, "resume", NAME, "T-1", "--decision", "proceed", "--use-registered")
    assert code == ExitCode.PAUSED, err
    assert kinds(folder).count("workflow_changed") == 1
    assert held.load_held(folder, NAME).workflow_version == v2.workflow_version  # type: ignore[union-attr]


# -- a move reads the registered package whole (TPC-B7, TPC-B8; ur1 phase 1) ------------------------------------------
# The fixture package has a complexity switch whose rules file lies under `routing/`, outside the content a thread
# holds, and a check's fixtures under `evals/`. Version 1's rules pick the `quick` arm (the `quick` unit), version 2's
# the `deep` arm (the `deep` unit, then the `quick` unit that follows it in the order).

SW = "held-sw"
SW_DECLARATION = '''
from tempergraph.api import ComplexitySwitch, Gate, Judge, Measure, Routing, Step, Value, Workflow, stock, text

from .checks import deep_check, draft_check, finish_check, quick_check

JUDGE = Judge(file="judges/draft.md", references=["notes"])


def workflow():
    return Workflow(
        order=["draft", "size", "deep", "quick", "finish"],
        routing=Routing(description="A draft, a sized path and a finish"),
        issue_repository="acme/held",
        units={
            "draft": Step(prompt="Draft {request} into notes.md", tools=["read", "write"], produces={"notes": "file"},
                          gate=Gate(check=draft_check, approval=True, judge=JUDGE)),
            "size": ComplexitySwitch(arms={"quick": "quick", "deep": "deep"}, joins_at="finish",
                                     measures=[Measure("size", stock.fact("draft", "size"))]),
            "deep": Step(prompt=text("prompts/deep.md"), tools=["read"],
                         produces={"verdict": Value(choices=["ok", "redo"])}, gate=Gate(check=deep_check, judge=JUDGE)),
            "quick": Step(prompt=text("prompts/quick.md"), tools=["read"],
                          produces={"verdict": Value(choices=["ok", "redo"])}, gate=Gate(check=quick_check, judge=JUDGE)),
            "finish": Step(prompt=text("prompts/finish.md"), tools=["read"], gate=Gate(check=finish_check, judge=JUDGE)),
        },
    )
'''
SW_CHECKS = '''
from tempergraph.api import CheckFinding, CheckResult


def draft_check(ctx):
    return CheckResult(result="PASS", evidence="ok", facts={"size": "2"},
                       findings=[CheckFinding(status="pass", criterion="sw-draft", message="ok")])


def quick_check(ctx):
    return CheckResult(result="PASS", evidence="ok",
                       findings=[CheckFinding(status="pass", criterion="sw-quick", message="ok")])


def deep_check(ctx):
    return CheckResult(result="PASS", evidence="ok",
                       findings=[CheckFinding(status="pass", criterion="sw-deep", message="ok")])


def finish_check(ctx):
    return CheckResult(result="PASS", evidence="ok",
                       findings=[CheckFinding(status="pass", criterion="sw-finish", message="ok")])
'''
QUICK_RULES = {"schema_version": 1, "arms": {"quick": {"when": {"size": {"max": 3}}}}}
DEEP_RULES = {"schema_version": 1, "arms": {"quick": {"when": {"size": {"max": 1}}}}}
FINISH = answer("Finished.", session_id="s-finish")


def sw_outcome(*, check_final: bool) -> dict[str, Any]:
    def crit(cid: str, check: str) -> dict[str, Any]:
        return {"id": cid, "severity": "blocker", "verified_by": "check", "serves": ["sw-complete"],
                "text": f"{cid} holds", "verifier": {"check": check}}

    final: dict[str, Any] = {"id": "sw-complete", "severity": "blocker", "verified_by": "judge",
                             "text": "The work is complete", "check_method": "Read the notes",
                             "verifier": {"references": ["notes"], "scale": {
                                 "met": "complete", "partial": "no partial: any gap is UNMET", "unmet": "a gap",
                                 "evidence": "the gaps"}}}
    if check_final:
        final = {"id": "sw-complete", "severity": "blocker", "verified_by": "check", "text": "The work is complete",
                 "verifier": {"check": "draft_check"}}
    return {"schema_version": 1, "revision": 1, "statement": "The work is drafted and finished.",
            "deliverables": [{"key": "notes", "kind": "file", "where": "the run's branch"}], "final": [final],
            "intermediate": {"draft": {"statement": "Drafted", "criteria": [crit("sw-draft", "draft_check")]},
                             "quick": {"statement": "Quick path", "criteria": [crit("sw-quick", "quick_check")]},
                             "deep": {"statement": "Deep path", "criteria": [crit("sw-deep", "deep_check")]},
                             "finish": {"statement": "Finished", "criteria": [crit("sw-finish", "finish_check")]}},
            "assumptions": [], "revisions": []}


def make_switch_package(base: Path, tag: str = "v1", *, check_final: bool = False) -> Path:
    """The switch package at content `tag`; its rules file and fixtures lie outside the content."""
    root = minimal_package(base, SW, declaration=SW_DECLARATION, checks=SW_CHECKS)
    write(root, "outcome.json", sw_outcome(check_final=check_final))
    write(root, "evals/checks/outcome/must-pass/notes.md", "# Added\n# Removed\n")
    write(root, "evals/checks/outcome/must-fail/notes.md", "# Added\n")
    rewrite_switch(root, tag)
    return root


def rewrite_switch(root: Path, tag: str) -> None:
    """Register again with other prompts and, for any tag but `v1`, a rules file that picks the `deep` arm."""
    write(root, "prompts/quick.md", f"Quick {{notes}} ({tag}prompt)\n")
    write(root, "prompts/deep.md", f"Deep {{notes}} ({tag}prompt)\n")
    write(root, "prompts/finish.md", f"Finish {{verdict}} ({tag}prompt)\n")
    write(root, "routing/size.json", QUICK_RULES if tag == "v1" else DEEP_RULES)


def begin_switch(repo: Path, spec: Any, task: str = "T-1") -> Path:
    ex = standin("claude", steps=[work], judges=[judge()] * 8)
    out = start(spec, task, {"request": "Release 1.2 notes"}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.PAUSED, out.message
    return run_dir(state_root_path(repo), SW, task)


def sw_prompts(ex: Any) -> list[str]:
    return [c.request.prompt for c in ex.calls]


def outcome_trust_of(folder: Path) -> str:
    recs = [r for r in map(json.loads, (folder / "run.jsonl").read_text().splitlines()) if r["kind"] == "outcome"]
    assert recs, "the thread wrote no outcome record"
    return str(recs[-1]["criteria"][0]["trust"])


def test_a_move_reads_the_rules_file_from_the_registered_folder(repo: Path, tmp_path: Path) -> None:
    # TPC-AC7, AC 1, AC 2: the rules file lies outside the content, so validation and the run read the registered one
    root = make_switch_package(tmp_path / "pkgs")
    v1 = load_package(root)
    folder = begin_switch(repo, v1.spec)
    rewrite_switch(root, "v2")
    v2 = load_package(root)
    assert v2.workflow_version != v1.workflow_version
    ex = standin("claude", steps=[REVIEW, REVIEW, FINISH], judges=[judge()] * 8)
    code, _, err = via_cli(repo, v2.spec, ex, "resume", SW, "T-1", "--decision", "proceed", "--use-registered",
                           "--as-agent", "--reason", "request", agent=True, name=SW)
    assert code == ExitCode.FINISHED, err
    recs = [json.loads(ln) for ln in (folder / "run.jsonl").read_text().splitlines()]
    assert [r["to_version"] for r in recs if r["kind"] == "workflow_changed"] == [v2.workflow_version]
    moved = [r for r in recs if r["kind"] == "run_started" and r.get("moved_from")]
    assert len(moved) == 1 and moved[0]["moved_from"]["workflow_version"] == v1.workflow_version
    assert held.load_held(folder, SW).workflow_version == v2.workflow_version  # type: ignore[union-attr]
    code, doc, err = via_cli(repo, v2.spec, None, "status", f"{SW}/T-1", "--json", name=SW)
    assert code == 0, err
    assert doc["threads"][0]["workflow_version"] == v2.workflow_version
    prompts = sw_prompts(ex)  # version 2's rules file picked the deep arm, on version 2's prompt
    assert any("Deep" in p and "v2prompt" in p for p in prompts) and not any("v1prompt" in p for p in prompts)


def test_a_thread_that_is_not_moved_keeps_its_content_and_reads_the_registered_rules_file(
        repo: Path, tmp_path: Path) -> None:  # TPC-AC8, AC 2, AC 4
    root = make_switch_package(tmp_path / "pkgs")
    v1 = load_package(root)
    folder = begin_switch(repo, v1.spec)
    rewrite_switch(root, "v2")  # the prompts and the rules file are edited after the thread started
    v2 = load_package(root)
    kept = held.content_dir(folder, SW)
    assert held.is_held(kept) and held.registered_root(held.load_held(folder, SW).spec) == root.resolve()  # type: ignore[union-attr]
    ex = standin("claude", steps=[REVIEW, REVIEW, FINISH], judges=[judge()] * 8)
    code, _, err = via_cli(repo, v2.spec, ex, "resume", SW, "T-1", "--decision", "proceed", name=SW)
    assert code == ExitCode.FINISHED, err
    prompts = sw_prompts(ex)  # its own prompt, the edited rules file's arm
    assert any("Deep" in p and "v1prompt" in p for p in prompts) and not any("v2prompt" in p for p in prompts)
    assert "workflow_changed" not in kinds(folder)
    assert held.load_held(folder, SW).workflow_version == v1.workflow_version  # type: ignore[union-attr]


def test_a_started_and_a_moved_thread_read_a_checks_fixtures_from_the_registered_folder(
        repo: Path, tmp_path: Path) -> None:  # TPC-AC9, AC 2
    root = make_switch_package(tmp_path / "pkgs", check_final=True)
    v1 = load_package(root)
    first = begin_switch(repo, v1.spec, "T-1")
    ex = standin("claude", steps=[REVIEW, FINISH], judges=[judge()] * 8)
    code, _, err = via_cli(repo, v1.spec, ex, "resume", SW, "T-1", "--decision", "proceed", name=SW)
    assert code == ExitCode.FINISHED, err
    assert outcome_trust_of(first) == "deterministic"
    second = begin_switch(repo, v1.spec, "T-2")
    rewrite_switch(root, "v2")
    v2 = load_package(root)
    ex2 = standin("claude", steps=[REVIEW, REVIEW, FINISH], judges=[judge()] * 8)
    code, _, err = via_cli(repo, v2.spec, ex2, "resume", SW, "T-2", "--decision", "proceed", "--use-registered",
                           "--as-agent", "--reason", "request", agent=True, name=SW)
    assert code == ExitCode.FINISHED, err
    assert held.load_held(second, SW).workflow_version == v2.workflow_version  # type: ignore[union-attr]
    assert outcome_trust_of(second) == "deterministic"


def test_a_staged_copy_is_held_and_names_its_registered_folder(tmp_path: Path) -> None:  # TPC-AC7, AC 4
    registered = write_package(tmp_path)
    scratch = tmp_path / "scratch"
    staged = held.stage(registered, scratch)
    assert staged.parent == scratch / "content" and held.is_held(staged)
    assert held.source_of(staged) == registered.resolve()
    spec = load_package(staged).spec
    assert held.registered_root(spec) == registered.resolve()
    elsewhere = tmp_path / "elsewhere" / "pkg"  # a folder in no `content` folder is not held, sidecar or not
    shutil.copytree(staged, elsewhere)
    assert not held.is_held(elsewhere) and held.source_of(elsewhere) == elsewhere
    folder = run_folder(tmp_path)
    held.replace(folder, "held-fix", staged)
    assert not staged.exists() and sorted(p.name for p in (folder / "content").iterdir()) == ["held-fix"]
    assert held.is_held(held.content_dir(folder, "held-fix"))


def refused_move(repo: Path, tmp_path: Path, missing: str) -> tuple[Path, Path, str, str]:
    """A thread on version 1, version 2 registered with the file `missing` deleted from the registered folder, and a
    `resume --use-registered` of it; returns the registered folder, the thread's folder, the exit code's text and the
    refusal's text, after checking that the refusal wrote nothing."""
    root = make_switch_package(tmp_path / "pkgs")
    v1 = load_package(root)
    folder = begin_switch(repo, v1.spec)
    rewrite_switch(root, "v2")
    v2 = load_package(root)
    (root / missing).unlink()
    before = hash_tree(state_root_path(repo))
    ex = standin("claude", steps=[REVIEW, REVIEW, FINISH], judges=[judge()] * 8)
    code, _, err = via_cli(repo, v2.spec, ex, "resume", SW, "T-1", "--decision", "proceed", "--use-registered",
                           "--as-agent", "--reason", "request", agent=True, name=SW)
    assert code == ExitCode.USAGE, err
    assert hash_tree(state_root_path(repo)) == before
    assert held.load_held(folder, SW).workflow_version == v1.workflow_version  # type: ignore[union-attr]
    return root.resolve(), folder, str(code), err


def test_a_move_refused_for_a_missing_rules_file_names_it_in_the_registered_folder(
        repo: Path, tmp_path: Path) -> None:  # TPC-AC10, AC 3
    root, _, _, err = refused_move(repo, tmp_path, "routing/size.json")
    assert str(root) in err and "routing/size.json" in err
    assert err.index(str(root)) < err.index("routing/size.json")
    assert "tempergraph-move-" not in err  # not the scratch copy


def test_a_move_refused_for_a_missing_text_file_names_it_in_the_registered_folder(
        repo: Path, tmp_path: Path) -> None:  # TPC-AC10, AC 3
    root, _, _, err = refused_move(repo, tmp_path, "prompts/deep.md")
    assert str(root) in err and "prompts/deep.md" in err
    assert err.index(str(root)) < err.index("prompts/deep.md")
    assert "tempergraph-move-" not in err


def test_a_move_to_a_package_that_does_not_load_is_refused_naming_the_registered_folder(
        repo: Path, tmp_path: Path, monkeypatch: Any) -> None:  # TPC-AC11, AC 3
    root = make_switch_package(tmp_path / "pkgs")
    v1 = load_package(root)
    folder = begin_switch(repo, v1.spec)
    rewrite_switch(root, "v2")
    v2 = load_package(root)
    (root / "workflow" / "held_sw" / "__init__.py").unlink()  # the registered package no longer loads
    before = hash_tree(state_root_path(repo))
    (tmp_path / "tmp").mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "tmp"))  # only this test's scratch folders land here
    ex = standin("claude", steps=[REVIEW, REVIEW, FINISH], judges=[judge()] * 8)
    code, _, err = via_cli(repo, v2.spec, ex, "resume", SW, "T-1", "--decision", "proceed", "--use-registered",
                           "--as-agent", "--reason", "request", agent=True, name=SW)
    assert code == ExitCode.USAGE, err
    assert "does not load" in err
    assert str(root.resolve()) in err and "__init__.py is missing" in err
    assert "tempergraph-move-" not in err  # not the scratch copy
    assert hash_tree(state_root_path(repo)) == before
    assert held.load_held(folder, SW).workflow_version == v1.workflow_version  # type: ignore[union-attr]
    assert list((tmp_path / "tmp").glob("tempergraph-move-*")) == []  # the scratch folder is removed


def test_a_plain_resume_refused_for_a_missing_held_file_names_no_registered_folder(
        repo: Path, tmp_path: Path) -> None:  # TPC-B8: the folder is named only for a move
    root = make_switch_package(tmp_path / "pkgs")
    v1 = load_package(root)
    folder = begin_switch(repo, v1.spec)
    (held.load_held(folder, SW).spec.package_root / "prompts" / "quick.md").unlink()  # type: ignore[union-attr,operator]
    ex = standin("claude", steps=[REVIEW, REVIEW, FINISH], judges=[judge()] * 8)
    code, _, err = via_cli(repo, v1.spec, ex, "resume", SW, "T-1", "--decision", "proceed", name=SW)
    assert code == ExitCode.USAGE, err
    assert "quick.md" in err and str(root.resolve()) not in err
