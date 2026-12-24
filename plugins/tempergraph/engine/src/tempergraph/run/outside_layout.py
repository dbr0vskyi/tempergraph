"""The base layout an outside source starts in (OSO-B8, OSO-B9, OSO-B10, OSO-B11, OSO-B13).

A layout is the base commit's files with no `.git`, made once for a run and a base commit under the state root's
folder `outside`. A finished folder appears by a rename, so a folder under its final name is always whole. Nothing is
written in the workspace or the repository.
"""

from __future__ import annotations

import contextlib
import os
import re
import shutil
import uuid
from collections.abc import Mapping
from pathlib import Path

from tempergraph import git

FOLDER = "outside"


def run_folder(root: Path, workflow: str, task_id: str) -> Path:
    """OSO-B9: `outside/<workflow>/<task id>` in the state root `root`."""
    return root / FOLDER / workflow / task_id


def _private(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(folder, 0o700)


def _inside_workspace(folder: Path, workdir: Path) -> bool:
    """True when `folder`, links followed, lies in the workspace or in the repository's top folder: a step may write
    there, so a layout kept there is not a tree the base commit alone fills."""
    places = {workdir.resolve()}
    top = git.toplevel(workdir)
    if top is not None:
        places.add(top.resolve())
    here = folder.resolve()
    return any(here == p or here.is_relative_to(p) for p in places)


def lay_out(folder: Path, workdir: Path, commit: str, *, timeout_s: float = 120) -> Path | None:
    """OSO-B8, OSO-B9: the start folder in the layout of the full commit id `commit` of the repository that holds
    `workdir`, made in `folder` under the commit's id when no finished one is there. None when it cannot be made (no
    folder, a folder inside the workspace or its repository, a file where the folder belongs, git failing or taking
    longer than `timeout_s`)."""
    final = folder / commit
    partial = folder / f"{commit}.partial-{uuid.uuid4().hex[:12]}"
    try:
        inside = git.prefix(workdir)
        if _inside_workspace(folder, workdir):  # a step could write there: no tree outside the workspace (OSO-B8)
            return None
        for level in (folder.parent.parent, folder.parent, folder):
            _private(level)
        if final.is_symlink() or _inside_workspace(final, workdir):  # a link at the layout's place leads to a folder of its own choosing
            return None
        if not final.is_dir():
            try:
                git.base_checkout(workdir, commit, partial, timeout_s=timeout_s)
                shutil.rmtree(partial / ".git")  # no file of the layout names the workspace
                os.chmod(partial, 0o700)
                partial.rename(final)
            except (git.GitError, OSError):
                if not final.is_dir():  # a maker that lost the rename uses the winner's folder
                    return None
    except (git.GitError, OSError):
        return None
    finally:
        shutil.rmtree(partial, ignore_errors=True)
    return final / inside if inside else final


def remove_run_layouts(root: Path, workflow: str, task_id: str) -> None:
    """OSO-B11: remove every layout and partial of the run, and its workflow folder when that is empty."""
    folder = run_folder(root, workflow, task_id)
    shutil.rmtree(folder, ignore_errors=True)
    with contextlib.suppress(OSError):
        folder.parent.rmdir()


def _boundary(text: str, place: str) -> bool:
    return re.search(rf"(?<![\w.\-]){re.escape(place)}(?![\w.\-])", text) is not None


def clean_environment(env: Mapping[str, str], workdir: Path) -> dict[str, str]:
    """OSO-B13: `env` less each variable whose value is the workspace, lies inside it (links followed) or holds its
    path at a path boundary; a list value loses each such entry and goes when none is left."""
    places = {str(workdir), str(workdir.resolve())}
    resolved = workdir.resolve()

    def names(value: str) -> bool:
        if any(_boundary(value, p) for p in places):
            return True
        if os.path.isabs(value):
            try:
                return Path(value).resolve().is_relative_to(resolved)
            except (OSError, ValueError, RuntimeError):
                return False
        return False

    clean: dict[str, str] = {}
    for key, value in env.items():
        if os.pathsep in value:
            kept = [e for e in value.split(os.pathsep) if not names(e)]
            if kept:
                clean[key] = os.pathsep.join(kept)
        elif not names(value):
            clean[key] = value
    return clean
