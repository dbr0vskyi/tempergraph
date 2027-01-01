"""The removal after the session (spec file-removal, FRM-B2 to FRM-B6, FRM-B10): a script of the `after` list of the
code step and of a phase removes the file of each marked removal row, before the step's commit and its gate. It starts
no session and no command of the repository, and trusts no row as the session left it: it removes only a file inside
the workspace, outside `.git/`, `.tempergraph/` and `.claude/`, that the run's base commit holds (FRM-B10). It passes a
file already gone, and records a path it refuses in `.tempergraph/removal/report.json` (never committed); the gates
turn that record into an environmental finding."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from . import review, specfmt

STATE = Path(".tempergraph") / "removal"
REPORT = STATE / "report.json"
PROTECTED = (".git", ".tempergraph", ".claude")
GIT_TIMEOUT = 60


def _plan_text(ctx: Any) -> str:
    """The expanded plan when the run has one, else the plan; empty when neither can be read."""
    artifacts = getattr(ctx, "artifacts", None) or {}
    for unit, key in (("expand", "phases"), ("plan", "plan")):
        got = artifacts.get(unit) if isinstance(artifacts, dict) else None
        rel = got.get(key) if isinstance(got, dict) else None
        if rel:
            try:
                return (Path(ctx.workdir) / str(rel)).read_text(encoding="utf-8")
            except OSError:
                continue
    return ""


def row_path(row: Any) -> str:
    """The path a row names, as the script reads it: no code marks, `/` between its parts and no leading `./`."""
    rel = str(row.file).strip().strip("`").strip().replace("\\", "/")
    while rel.startswith("./"):
        rel = rel[2:].lstrip("/")
    return rel


def held_at(root: Path, commit: str, rel: str) -> bool:
    """Whether `commit` holds a file (not a folder) at the path `rel` of the folder `root`."""
    try:
        done = subprocess.run(["git", "cat-file", "-t", f"{commit}:./{rel}"], cwd=root, capture_output=True, text=True,
                              timeout=GIT_TIMEOUT, stdin=subprocess.DEVNULL, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return done.returncode == 0 and done.stdout.strip() == "blob"


def _base(root: Path, ctx: Any) -> str:
    """The run's base commit: the one the engine recorded, else the parent of the run's oldest commit, else (a branch
    that holds no commit of the run) the newest commit."""
    git = getattr(ctx, "git", None)
    known = str(getattr(git, "base", "") or "")
    if known:
        return known
    task = str((getattr(ctx, "request", None) or {}).get("task_id") or "task")
    return review.run_base(root, task)[0] or "HEAD"


def _remove(root: Path, row: Any, base: str) -> str:
    """Remove one row's file; the reason it was refused, or an empty string. The row is checked here again, whatever
    the plan check said of it, because the session wrote the plan after that check (FRM-B10)."""
    rel = row_path(row)
    target = root / rel
    try:
        top = root.resolve()
        # the folders of the path are followed through their links; the last part is the thing that is removed
        real = target.parent.resolve() / target.name
        inside = bool(rel) and not Path(rel).is_absolute() and target.name not in ("", ".", "..") \
            and real.is_relative_to(top) and real != top
    except (OSError, RuntimeError, ValueError):
        inside = False
    if not inside:
        return "the path lies outside the workspace"
    parts = real.relative_to(top).parts
    if parts[0].lower() in PROTECTED:
        return f"the path lies under `{parts[0]}/`, where the workflow removes nothing"
    if target.is_dir() and not target.is_symlink():
        return "the path is a folder"
    if not (target.is_file() or target.is_symlink()):
        return ""
    if not held_at(root, base, "/".join(parts)):
        return "the path is no file of the run's base commit"
    try:
        target.unlink()
    except OSError as exc:
        return f"the file system refused: {exc}"
    return ""


def remove_marked(ctx: Any) -> dict[str, str]:
    """Remove the file of each marked removal row (FRM-B2); a file already gone passes (FRM-B5); a folder, a path
    outside the workspace or a refusal of the file system is left as it was and recorded (FRM-B6), and so is a path
    under `.git/`, `.tempergraph/` or `.claude/` and a file the run's base commit does not hold (FRM-B10)."""
    root = Path(ctx.workdir)
    refused: list[dict[str, str]] = []
    text = _plan_text(ctx)
    if text:
        base = _base(root, ctx)
        for row in specfmt.parse_plan(text).rows:
            if row.kind == "remove" and specfmt.DONE_MARK.match(row.completed):
                reason = _remove(root, row, base)
                if reason:
                    refused.append({"row": row.id, "path": str(row.file).strip().strip("`"), "reason": reason})
    (root / STATE).mkdir(parents=True, exist_ok=True)
    (root / STATE / ".gitignore").write_text("*\n", encoding="utf-8")
    (root / REPORT).write_text(json.dumps({"refused": refused}, indent=2) + "\n", encoding="utf-8")
    return {}


def refused(workdir: Path) -> list[dict[str, str]]:
    """The refused rows the last call recorded (row, path, reason); none when there is no report."""
    try:
        doc = json.loads((Path(workdir) / REPORT).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    got = doc.get("refused") if isinstance(doc, dict) else None
    return [r for r in got or [] if isinstance(r, dict)]
