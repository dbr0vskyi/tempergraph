"""The package content a thread holds (TPC-B1 to TPC-B6): a copy of what a run runs, in the thread's run folder.

A package is registered as a path; a thread copies the content it starts on to `<run folder>/content/<name>/` and
loads the workflow from the copy, so a later registration never reaches it. The copy holds every content file and
Python source of the inventory plus the manifests, so loading it gives the registered version id. A sidecar in each
held folder names the registered folder it came from; what lies outside the content (check fixtures, calibration
cases and scores, the improvement target) is read through :func:`registered_root`.
"""

from __future__ import annotations

import os
import shutil
import uuid
from pathlib import Path

from tempergraph.contracts import WorkflowSpec
from tempergraph.package.inventory import package_files
from tempergraph.package.loader import LoadedPackage, load_package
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
    """Copy the registered content to the scratch folder; the copy is what a move tests and then installs."""
    scratch_folder.mkdir(parents=True, exist_ok=True)
    return _copy(registered_root, scratch_folder / registered_root.resolve().name)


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


def registered_root(spec: WorkflowSpec) -> Path | None:
    """The registered folder a spec's files outside the content are read from: a held spec names its source."""
    root = spec.package_root
    if root is None:
        return None
    if root.parent.name == CONTENT and (root / SIDECAR).is_file():
        try:
            return Path((root / SIDECAR).read_text(encoding="utf-8").strip())
        except OSError:
            return root
    return root
