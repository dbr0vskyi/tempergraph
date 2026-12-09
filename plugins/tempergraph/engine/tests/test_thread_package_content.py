"""The held package content of a thread (TPC-B1 to TPC-B6): the store phase.

Fixture packages are built in a temporary folder; the engine's tests name no workflow.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from tempergraph.package import held
from tempergraph.package.loader import load_package
from tempergraph.store import logs

from .conftest import hash_tree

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
