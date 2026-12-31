"""The package content a thread holds (TPC-B1 to TPC-B6): a copy of what a run runs, in the thread's run folder.

A package is registered as a path; a thread copies the content it starts on to `<run folder>/content/<name>/` and
loads the workflow from the copy, so a later registration never reaches it. The copy holds every content file and
Python source of the inventory plus the manifests, so loading it gives the registered version id. A sidecar in each
held folder names the registered folder it came from; what lies outside the content (check fixtures, calibration
cases and scores, the improvement target) is read through :func:`registered_root`.
"""

from __future__ import annotations

import dataclasses
import os
import shutil
import uuid
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from tempergraph.contracts import WorkflowSpec
from tempergraph.package.inventory import package_files
from tempergraph.package.loader import LoadedPackage, PackageNotLoaded, full_version, load_package
from tempergraph.package.manifest import ENGINE_JSON, PLUGIN_JSON, PYPROJECT

CONTENT = "content"
SIDECAR = ".registered-from"


def content_dir(run_folder: Path, name: str) -> Path:
    """Where a thread of `run_folder` holds the content of the package named `name`."""
    return run_folder / CONTENT / name


def _copy(registered_root: Path, target: Path) -> Path:
    root = registered_root.resolve()
    inventory = package_files(root)
    rels = {*inventory.content, *inventory.python, ENGINE_JSON.as_posix(), PLUGIN_JSON.as_posix(),
            PYPROJECT.as_posix()}
    if target.exists():
        shutil.rmtree(target)
    for rel in sorted(rels):
        src = root / rel
        if src.is_file():
            (target / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, target / rel)
    target.mkdir(parents=True, exist_ok=True)
    (target / SIDECAR).write_text(str(root), encoding="utf-8")
    return target


def hold(registered_root: Path, run_folder: Path, name: str) -> Path:
    """Copy the registered content into the run folder and return the held folder."""
    target = content_dir(run_folder, name)
    staging = target.with_name(f".{name}.{uuid.uuid4().hex[:8]}.part")
    staging.parent.mkdir(parents=True, exist_ok=True)
    try:
        _copy(registered_root, staging)
        if target.exists():
            shutil.rmtree(target)
        os.replace(staging, target)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return target


def load_held(run_folder: Path, name: str) -> LoadedPackage | None:
    """The package loaded from the held folder, or None when the thread holds none (TPC-B5)."""
    folder = content_dir(run_folder, name)
    if not folder.is_dir():
        return None
    return load_package(folder)


def stage(registered_root: Path, scratch_folder: Path) -> Path:
    """Copy the registered content to `<scratch_folder>/content/<folder name>`; the copy is what a move tests and then
    installs. It lies in a `content` folder as a held folder does, so `is_held`, `source_of` and `registered_root` read
    it as the registered package: files outside the content (TPC-B7) are found in the registered folder."""
    content = scratch_folder / CONTENT
    content.mkdir(parents=True, exist_ok=True)
    return _copy(registered_root, content / registered_root.resolve().name)


def replace(run_folder: Path, name: str, staged: Path) -> Path:
    """Swap the held folder for the staged copy; no half-written folder is ever the held one."""
    target = content_dir(run_folder, name)
    target.parent.mkdir(parents=True, exist_ok=True)
    tag = uuid.uuid4().hex[:8]
    incoming = target.with_name(f".{name}.{tag}.part")
    outgoing = target.with_name(f".{name}.{tag}.old")
    try:
        shutil.copytree(staged, incoming)
        if target.exists():
            os.replace(target, outgoing)
        os.replace(incoming, target)
    finally:
        shutil.rmtree(incoming, ignore_errors=True)
        shutil.rmtree(outgoing, ignore_errors=True)
    shutil.rmtree(staged, ignore_errors=True)
    return target


def remove(run_folder: Path) -> None:
    """Remove every held folder of the thread; the rest of the run folder stays."""
    shutil.rmtree(run_folder / CONTENT, ignore_errors=True)


# -- the steps a call takes (TPC-B1, TPC-B2, TPC-B5) ---------------------------------------------------------------------


def _is_package(root: Path | None) -> bool:
    """True when `root` is a package folder that can be copied and loaded (it holds the engine manifest); a spec
    whose `package_root` is no package, as a bare folder a caller names for its files, is held as no content."""
    return root is not None and (root / ENGINE_JSON).is_file()


def is_held(root: Path | None) -> bool:
    """True when `root` is a held folder of a thread (it lies in a `content` folder and names its source)."""
    return root is not None and root.parent.name == CONTENT and (root / SIDECAR).is_file()


def _held_child(run_folder: Path, name: str) -> LoadedPackage | None:
    try:
        return load_held(run_folder, name)
    except PackageNotLoaded:  # a held folder that no longer loads is read as holding none (TPC-B5)
        return None


def on_start(spec: WorkflowSpec, children: Mapping[str, Mapping[str, Any]], run_folder: Path
             ) -> tuple[WorkflowSpec, dict[str, Path]]:
    """Hold the registered content of the workflow and of each child (`children` as `runner.children_of` gives
    them), load the workflow from its held folder so the importer and the check worker read it, and return the spec
    to run (its `package_root` the held folder) with the held folder of each child by name. A workflow with no
    package root is returned as it is."""
    paths: dict[str, Path] = {}
    for entry in children.values():
        child = entry["spec"]
        root = registered_root(child)
        if root is None or not _is_package(root) or child.builtin or entry["workflow"] in paths:
            continue
        paths[entry["workflow"]] = hold(root, run_folder, entry["workflow"])
    root = registered_root(spec)
    if root is None or not _is_package(root):
        return spec, paths
    hold(root, run_folder, spec.name)
    loaded = load_held(run_folder, spec.name)
    assert loaded is not None
    return dataclasses.replace(spec, package_root=loaded.spec.package_root), paths


def on_resume(spec: WorkflowSpec, run_folder: Path) -> tuple[WorkflowSpec, dict[str, Path], list[tuple[Path, str]]]:
    """The spec a resume runs, the held folder of each child the thread holds, and the contents the thread holds
    none of yet: the workflow and each child it does not hold take the registered content (TPC-B5)."""
    from tempergraph.model import subworkflow

    paths: dict[str, Path] = {}
    pending: list[tuple[Path, str]] = []
    if _is_package(spec.package_root):
        registered = full_version(spec)  # read before the held folder is loaded: a load points the importer at its folder
        loaded = _held_child(run_folder, spec.name)
        if loaded is None:
            root = registered_root(spec)
            if root is not None:
                pending.append((root, spec.name))
        elif loaded.workflow_version == registered:  # the same content: the spec the caller gave runs on the held folder
            spec = dataclasses.replace(spec, package_root=loaded.spec.package_root)
        else:
            spec = loaded.spec

    def walk(parent: WorkflowSpec, depth: int) -> None:
        if depth > subworkflow.MAX_DEPTH:
            return
        for unit in subworkflow.units_of(parent):
            rec = parent.units[unit].subworkflow
            assert rec is not None
            name = rec.workflow
            if name in paths or name in {n for _, n in pending}:
                continue
            kept = _held_child(run_folder, name)
            if kept is not None:
                paths[name] = kept.root
                walk(kept.spec, depth + 1)
                continue
            got = subworkflow.read_child(name)
            if isinstance(got, subworkflow.Child) and not got.builtin and _is_package(registered_root(got.spec)):
                pending.append((registered_root(got.spec), name))  # type: ignore[arg-type]
                walk(got.spec, depth + 1)

    walk(spec, 0)
    return spec, paths, pending


def hold_missing(spec: WorkflowSpec, run_folder: Path, pending: list[tuple[Path, str]]
                 ) -> tuple[WorkflowSpec, dict[str, Path]]:
    """Write the contents `on_resume` found missing, after every refusal has passed. The workflow's own content,
    when it was missing, is loaded from its held folder so the importer reads it; the spec returned runs on it."""
    paths: dict[str, Path] = {}
    for root, name in pending:
        kept = hold(root, run_folder, name)
        if name == spec.name:
            loaded = load_held(run_folder, name)
            assert loaded is not None
            spec = dataclasses.replace(spec, package_root=loaded.spec.package_root)
        else:
            paths[name] = kept.resolve()
    return spec, paths


def source_of(root: Path) -> Path:
    """The registered folder a package folder came from: a held folder names its source, any other folder is its own."""
    if is_held(root):
        try:
            return Path((root / SIDECAR).read_text(encoding="utf-8").strip())
        except OSError:
            return root
    return root


def registered_root(spec: WorkflowSpec) -> Path | None:
    """The registered folder a spec's files outside the content are read from: a held spec names its source."""
    root = spec.package_root
    return None if root is None else source_of(root)
