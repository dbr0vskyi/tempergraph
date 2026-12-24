"""The git reader: a sanctioned launch site (SEC-B7) for `git` with constant arguments.

Refs travel on stdin where git accepts them; callers pass only constants and refs checked by
:func:`is_safe_ref` (SEC-B4). The one exception is :func:`commits_named`: the words of a command travel on stdin as
names, never as arguments, and a word that starts `-` or holds a line break is not sent (CRR-B12).
"""

from __future__ import annotations

import os
import re
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_REF_RE = re.compile(r"^(?!.*\.\.)(?!/)(?!.*//)[A-Za-z0-9._/-]{1,200}(?<!\.lock)(?<!/)$")


class GitError(Exception):
    pass


def is_safe_ref(ref: str) -> bool:
    return bool(_REF_RE.match(ref)) and not ref.startswith("-")


def _env() -> dict[str, str]:
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env.pop("GIT_DIR", None)
    env.pop("GIT_WORK_TREE", None)
    return env


def git(args: list[str], cwd: Path, *, check: bool = True, stdin: str | None = None, timeout_s: float = 120) -> str:
    """Run git with list argv, no shell. Raises GitError when ``check`` and git fails, or on a timeout."""
    try:
        proc = subprocess.run(
            ["git", *args], cwd=cwd, input=stdin, capture_output=True, text=True, env=_env(), timeout=timeout_s
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GitError(f"git {args[0] if args else ''}: {type(exc).__name__}") from None
    if check and proc.returncode != 0:
        raise GitError(f"git {args[0] if args else ''} exited {proc.returncode}: {proc.stderr.strip()[:300]}")
    return proc.stdout


def git_bytes(args: list[str], cwd: Path) -> bytes:
    """Run git and return its raw output, for a blob that is not text. Raises GitError when git fails."""
    try:
        proc = subprocess.run(["git", *args], cwd=cwd, capture_output=True, env=_env(), timeout=120)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GitError(f"git {args[0] if args else ''}: {type(exc).__name__}") from None
    if proc.returncode != 0:
        raise GitError(f"git {args[0] if args else ''} exited {proc.returncode}")
    return proc.stdout


_PURE = ["--no-replace-objects"]  # OSO-B1: a replace ref a step wrote (`git replace`) never changes what a commit holds


def file_at_commit(workdir: Path, commit: str, path: str, *, limit: int = 1_048_576, timeout_s: float = 30) -> bytes | None:
    """OSO-B1, OSO-B4: the bytes of the regular file `path` (relative to `workdir`) in the full commit id `commit`, no
    conversion. None for an absent path or one that is no regular file (a link, a folder). Raises GitError for a commit
    git cannot read, any other git failure or a file over `limit` bytes."""
    if not is_commit_id(commit):
        raise GitError("git ls-tree: not a full commit id")
    if not path or path.startswith(("/", "-")) or ".." in path.split("/") or "\0" in path or "\n" in path:
        return None
    try:
        proc = subprocess.run(["git", *_PURE, "ls-tree", "-z", "-l", commit, "--", path], cwd=workdir, capture_output=True,
                              env=_env(), timeout=timeout_s)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GitError(f"git ls-tree: {type(exc).__name__}") from None
    if proc.returncode != 0:
        raise GitError(f"git ls-tree exited {proc.returncode}")
    rows = [r for r in proc.stdout.split(b"\0") if r]
    if len(rows) != 1:
        return None
    meta, _, _name = rows[0].partition(b"\t")
    fields = meta.split()
    if len(fields) != 4 or fields[1] != b"blob" or fields[0] not in (b"100644", b"100755"):
        return None
    sha = fields[2].decode("ascii", errors="replace")
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", sha) or not fields[3].isdigit():
        raise GitError("git ls-tree: unreadable row")
    if int(fields[3]) > limit:
        raise GitError("git cat-file: file over the limit")
    try:
        blob = subprocess.run(["git", *_PURE, "cat-file", "blob", sha], cwd=workdir, capture_output=True, env=_env(),
                              timeout=timeout_s)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GitError(f"git cat-file: {type(exc).__name__}") from None
    if blob.returncode != 0:
        raise GitError(f"git cat-file exited {blob.returncode}")
    return blob.stdout


def toplevel(start: Path) -> Path | None:
    try:
        return Path(git(["rev-parse", "--show-toplevel"], start).strip())
    except GitError:
        return None


def main_checkout(start: Path) -> Path | None:
    """The main checkout of the repository that holds ``start``, from git's common directory."""
    try:
        common = git(["rev-parse", "--path-format=absolute", "--git-common-dir"], start).strip()
    except GitError:
        return None
    common_path = Path(common)
    if common_path.name == ".git":
        return common_path.parent
    # A bare common dir or an unusual layout: fall back to the worktree list's first entry.
    try:
        out = git(["worktree", "list", "--porcelain"], start)
    except GitError:
        return None
    for line in out.splitlines():
        if line.startswith("worktree "):
            return Path(line[len("worktree "):])
    return None


@dataclass(frozen=True)
class Fingerprint:
    head: str
    status: str
    manifest: bool = False  # outside git: `status` is the workspace manifest's digest (WSP-B15 to WSP-B18)

    @property
    def dirty(self) -> bool | None:
        """Uncommitted changes; None outside git, where the word has no meaning."""
        return None if self.manifest else bool(self.status)


def fingerprint(workdir: Path) -> Fingerprint:
    if toplevel(workdir) is None:  # outside git the guard compares manifests of the files (WSP-B15 to WSP-B18)
        from tempergraph.store import manifest

        return Fingerprint("", manifest.status(workdir), manifest=True)
    try:
        head = git(["rev-parse", "HEAD"], workdir, check=False).strip()
        status = git(["status", "--porcelain=v1", "--untracked-files=all"], workdir, check=False)
    except GitError:
        return Fingerprint("", "")
    lines = [ln for ln in status.splitlines() if ".tempergraph/" not in ln]
    return Fingerprint(head, "\n".join(sorted(lines)))


def branch(workdir: Path) -> str:
    try:
        return git(["rev-parse", "--abbrev-ref", "HEAD"], workdir, check=False).strip()
    except GitError:
        return ""


def pushed(workdir: Path, name: str) -> bool:
    """CHK-B10: the branch exists on any configured remote, by its remote-tracking refs; no network."""
    if not name or not is_safe_ref(name):
        return False
    try:
        refs = git(["for-each-ref", "--format=%(refname)", "refs/remotes"], workdir, check=False)
    except Exception:  # noqa: BLE001 - not a repository, or git is missing: not pushed
        return False
    return any(r.split("/", 3)[-1] == name for r in refs.splitlines() if r.count("/") >= 3)


def branch_commit(workdir: Path, name: str) -> str:
    """CHK-B22: the commit the branch `name` points to now: the local branch, else `origin`'s remote-tracking branch;
    empty when no ref names it or the name is unsafe. No fetch and no network."""
    if not name or not is_safe_ref(name):
        return ""
    for ref in (f"refs/heads/{name}", f"refs/remotes/origin/{name}"):
        try:
            found = git(["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"], workdir, check=False).strip()
        except GitError:
            return ""
        if found:
            return found
    return ""


def own_base(workdir: Path, base: str, base_branch: str, *, head: str = "HEAD") -> str:
    """WSP-B23: the commit the run's own change is measured from. After the base branch's head was merged into the
    run's branch it is the merge base of `HEAD` and that head; otherwise `base`, the start commit. An empty `base`,
    no base branch head, an unsafe ref, a start commit that is not an ancestor of the merge base and any git failure
    give `base`, silently. So does a merge base that holds a commit of the run's own line (the first-parent line
    from `HEAD` back to `base`): the base branch then holds work of the run, by a merge of the run's branch into it,
    a rebase or a moved ref, and measuring from it would leave that work out."""
    if not base or not is_safe_ref(base):
        return base
    try:
        tip = branch_commit(workdir, base_branch)
        if not tip:
            return base
        merge_base = git(["merge-base", head, tip], workdir, check=False).strip()
        if not merge_base:
            return base
        common = git(["merge-base", base, merge_base], workdir, check=False).strip()
        if not common or common != _full(workdir, base):
            return base
        line = git(["rev-list", "--first-parent", "--reverse", f"{base}..{head}"], workdir, check=False).split()
        if line and git(["merge-base", line[0], merge_base], workdir, check=False).strip() == line[0]:
            return base  # the run's first commit is in the merge base's history: never measure from past it
    except GitError:
        return base
    return merge_base


def _full(workdir: Path, ref: str) -> str:
    return git(["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"], workdir, check=False).strip()


def head(workdir: Path) -> str:
    """The commit `HEAD` names in `workdir`; empty when there is none."""
    return git(["rev-parse", "--verify", "--quiet", "HEAD"], workdir, check=False).strip()


def _identity(workdir: Path) -> list[str]:
    """The engine's own commit identity, used only where the repository configures none."""
    if git(["config", "user.email"], workdir, check=False).strip():
        return ["-c", "commit.gpgsign=false"]
    return ["-c", "commit.gpgsign=false", "-c", "user.name=tempergraph", "-c", "user.email=tempergraph@localhost.invalid"]


def stage_all_args(workdir: Path) -> list[str]:
    """The `git add` words that stage every change in `workdir` outside the state root. The state root is left out by
    an exclude pathspec only when git does not already ignore it: git 2.39 refuses an exclude pathspec that names an
    ignored path (exit 1, "paths are ignored by one of your .gitignore files") after staging the rest."""
    ignored = git(["check-ignore", ".tempergraph/"], workdir, check=False).strip()
    return ["add", "-A", "--", ".", *([] if ignored else [":(exclude).tempergraph"])]


def commit_all(workdir: Path, message: str) -> str:
    """WSP-B19: commit every uncommitted change in `workdir`, new files included, outside the state root. Returns the
    new commit, or an empty string when there was nothing to commit (no commit is made)."""
    git(stage_all_args(workdir), workdir)
    if not git(["status", "--porcelain=v1", "--untracked-files=no"], workdir).strip():
        return ""
    git([*_identity(workdir), "commit", "--no-verify", "--quiet", "-m", message], workdir)
    return head(workdir)


def merge_no_ff(workdir: Path, ref: str, message: str) -> list[str]:
    """WSP-B11, WSP-B12: merge the branch `ref` into the branch checked out in `workdir` without fast-forward. Returns
    the conflicting paths, empty when the merge went through (a merge in progress is left for the caller to end)."""
    try:
        git([*_identity(workdir), "merge", "--no-ff", "--no-edit", "-m", message, "--end-of-options", ref], workdir)
    except GitError:
        paths = conflicted_paths(workdir)
        if not paths:
            raise
        return paths
    return []


def conflicted_paths(workdir: Path) -> list[str]:
    """The paths a merge in progress left unmerged, sorted."""
    return sorted(p for p in git(["diff", "--name-only", "--diff-filter=U"], workdir, check=False).splitlines() if p)


def merge_abort(workdir: Path) -> None:
    git(["merge", "--abort"], workdir, check=False)


def reset_hard(workdir: Path, commit: str) -> None:
    """Put the branch checked out in `workdir`, its index and its files back at `commit`, a full commit id (`reset`
    takes no `--end-of-options` before its commit, and a hex id cannot be read as an option)."""
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit):
        raise GitError("git reset: not a full commit id")
    git(["reset", "--hard", "--quiet", commit], workdir)


_COMMIT_ID = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")


def is_commit_id(text: str) -> bool:
    """Whether `text` is a full commit id (a hex id cannot be read as an option or a ref name)."""
    return bool(_COMMIT_ID.fullmatch(text))


def readable_commit(workdir: Path, commit: str) -> bool:
    """ALN-B31: whether `commit` is a full commit id that the repository of `workdir` holds as a commit. An empty or
    other word, an id the repository lacks, a folder that is not a repository and any git failure give False."""
    if not is_commit_id(commit):
        return False
    try:
        return bool(git(["rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}"], workdir, check=False).strip())
    except (GitError, OSError):
        return False


def head_commit(workdir: Path) -> str:
    """OCR-B5: the full id `HEAD` names in `workdir`. Raises GitError outside a repository or at no commit."""
    out = git(["rev-parse", "--verify", "--quiet", "HEAD"], workdir, check=False).strip()
    if not is_commit_id(out):
        raise GitError("git rev-parse: no commit")
    return out


def tree_id(workdir: Path, commit: str) -> str:
    """OCR-B8: the id of the tree of a full commit id. Raises GitError when git cannot read it."""
    if not is_commit_id(commit):
        raise GitError("git rev-parse: not a full commit id")
    out = git([*_PURE, "rev-parse", "--verify", "--quiet", f"{commit}^{{tree}}"], workdir, check=False).strip()
    if not out:
        raise GitError("git rev-parse: no tree")
    return out


def commit_exists(workdir: Path, commit: str) -> bool:
    """OCR-B10: whether the repository of `workdir` holds `commit`, a full commit id, as a commit."""
    return readable_commit(workdir, commit)


def paths_differing(workdir: Path, commit: str) -> list[str]:
    """OCR-B10: the paths, relative to `workdir`, that differ between `commit` and `HEAD`, with no rename detection.
    Raises GitError when git fails."""
    if not is_commit_id(commit):
        raise GitError("git diff-tree: not a full commit id")
    raw = git([*_PURE, "diff-tree", "-r", "-z", "--name-only", "--no-renames", "--relative", commit, "HEAD"], workdir)
    return [p for p in raw.split("\0") if p]


def workspace_clean(workdir: Path) -> bool:
    """OCR-B6: whether `workdir` holds no tracked change, no staged file, no tracked file marked assume-unchanged or
    skip-worktree and no untracked file git does not ignore, outside the state root. Raises GitError when git fails."""
    raw = git([*_PURE, "status", "--porcelain=v1", "--untracked-files=all", "-z", "--", "."], workdir)
    here = prefix(workdir)
    skip = False
    for entry in raw.split("\0"):
        if skip:  # the old path of a rename or copy: a tracked file that left its place is not clean
            skip = False
            old = entry[len(here) + 1:] if here and entry.startswith(here + "/") else entry
            if not old.startswith(".tempergraph"):
                return False
            continue
        if len(entry) < 4:
            continue
        if entry[0] in "RC" or entry[1] in "RC":
            skip = True
        path = entry[3:]
        if here and path.startswith(here + "/"):
            path = path[len(here) + 1:]
        if not path.startswith(".tempergraph"):
            return False
    # a file marked assume-unchanged or skip-worktree hides an edit from `status`: never a clean workspace
    for entry in git(["ls-files", "-v", "-z", "--", "."], workdir).split("\0"):
        if len(entry) > 2 and entry[0] != "H" and not entry[2:].startswith(".tempergraph"):
            return False
    return True


def prefix(workdir: Path) -> str:
    """The folder of `workdir` inside its repository, `""` at the top, with no trailing slash."""
    return git(["rev-parse", "--show-prefix"], workdir, check=False).strip().rstrip("/")


_PLACE = re.compile(r"^(?P<path>[^\s:]+):(?P<first>\d+)(?:-(?P<last>\d+))?$")


def tracked_place(workdir: Path, place: str) -> tuple[str, int] | None:
    """JBP-B6: `place` read whole as `<path>:<line>` or `<path>:<first>-<last>` is the repository path, relative to the
    top folder, and the first line when the repository tracks that file and it exists in `workdir`. An absolute path,
    a `..`, a place with no line, an untracked or missing file, a folder that is no repository and any git failure
    give None."""
    m = _PLACE.match(place.strip())
    if m is None:
        return None
    rel = m.group("path")
    parts = rel.split("/")
    if rel.startswith("/") or ".." in parts or "" in parts or int(m.group("first")) < 1:
        return None
    if not (workdir / rel).is_file():
        return None
    try:
        listed = git(["ls-files", "--full-name", "-z", "--", rel], workdir, check=False)
    except GitError:
        return None
    full = [p for p in listed.split("\0") if p]
    if len(full) != 1:
        return None
    return full[0], int(m.group("first"))


def base_checkout(workdir: Path, commit: str, dest: Path, *, timeout_s: float = 120) -> Path:
    """CHK-B18: a clean checkout of `commit` of the repository that holds `workdir`, in the new folder `dest` outside
    both that repository and its main checkout. It shares the repository's objects and records nothing in it: no
    worktree entry, branch or ref. Returns the folder of `workdir` inside the checkout. Raises GitError when `commit`
    is not a full commit id or cannot be checked out."""
    if not is_commit_id(commit):
        raise GitError("git checkout: not a full commit id")
    top = toplevel(workdir)
    if top is None:
        raise GitError("git clone: not a repository")
    git(["clone", "--shared", "--no-checkout", "--quiet", "--", str(top), str(dest)], dest.parent, timeout_s=timeout_s)
    git(["checkout", "--quiet", "--detach", commit, "--"], dest, timeout_s=timeout_s)
    return dest / prefix(workdir)


def commits_named(folder: Path, names: Sequence[str]) -> list[str | None]:
    """CRR-B12: for each of `names`, the commit git, asked once in `folder`, reads from it, or None when it is none. A
    name that is empty, starts `-` or holds a newline, CR or NUL is not asked. No `--no-replace-objects`: a command
    reads names as git does. Raises GitError when git fails, answers another number of lines or cannot be asked."""
    found: list[str | None] = [None] * len(names)
    sent = [(i, n if n.startswith(":/") else f"{n}^{{commit}}") for i, n in enumerate(names)
            if n and not n.startswith("-") and not any(c in n for c in "\n\r\0")]
    if not sent:
        return found
    try:
        out = git(["cat-file", "--batch-check"], folder, stdin="".join(f"{line}\n" for _, line in sent))
    except UnicodeError:
        raise GitError("git cat-file: a name git cannot be asked about") from None
    lines = out.removesuffix("\n").split("\n")
    if len(lines) != len(sent):
        raise GitError("git cat-file: unreadable answer")
    for (i, _), line in zip(sent, lines, strict=True):
        parts = line.split(" ")
        if len(parts) == 3 and parts[1] == "commit" and is_commit_id(parts[0]) and parts[2].isdigit():
            found[i] = parts[0]
    return found


def in_repository(folder: Path) -> bool:
    """Whether `folder` or a parent holds a `.git` entry, read from the file system, so that a git that fails is never
    taken for no repository."""
    start = folder.resolve()
    return any((place / ".git").exists() for place in (start, *start.parents))


def refs_checkout(workdir: Path, commit: str, dest: Path) -> Path:
    """CRR-B16: the refs a checkout of `commit` reads, with no file of the tree: a shared clone of the repository that
    holds `workdir`, in the new or empty folder `dest`, with `HEAD` detached at `commit`. Returns `dest`. Raises
    GitError when the repository lacks the commit."""
    if not is_commit_id(commit):
        raise GitError("git update-ref: not a full commit id")
    top = toplevel(workdir)
    if top is None:
        raise GitError("git clone: not a repository")
    git(["clone", "--shared", "--no-checkout", "--quiet", "--", str(top), str(dest)], dest.parent)
    git(["update-ref", "--no-deref", "HEAD", commit], dest)
    return dest


def folder_in_commit(workdir: Path, commit: str, folder: str) -> bool:
    """CHK-B19: whether `folder` (relative to `workdir`, as `cd` writes it) is a folder of `commit`."""
    if not is_commit_id(commit):
        return False
    path = "/".join(p for p in (prefix(workdir), folder.strip("/")) if p and p != ".")
    if not path:
        return True
    return git(["cat-file", "-t", f"{commit}:{path}"], workdir, check=False).strip() == "tree"


def changed_between(workdir: Path, base: str, end: str, limit: int = 500) -> list[str]:
    """OUT-B28: the paths that differ between the commits `base` and `end`, sorted, never one under `.tempergraph/`,
    at most `limit`. Empty when either is not a full commit id or git fails."""
    if not is_commit_id(base) or not is_commit_id(end):
        return []
    try:
        out = git(["diff", "--name-only", base, end, "--"], workdir, check=False)
    except GitError:
        return []
    return sorted(p for p in out.splitlines() if p and not p.startswith(".tempergraph/"))[:limit]


@dataclass(frozen=True)
class FileDiff:
    """One file of a diff: `status` is `added`, `modified`, `deleted` or `binary`; `added` holds `(line, text)` of the
    lines the end commit adds, with their new line numbers."""

    path: str
    status: str
    added: tuple[tuple[int, str], ...] = ()


_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def diff_added(workdir: Path, base: str, end: str, limit: int = 500) -> list[FileDiff] | None:
    """ALN-B3: the files that differ between the commits `base` and `end`, in path order, each with the lines `end`
    adds and their new line numbers. A rename is a deleted file and an added one; a deleted or binary file has no
    line; paths under `.tempergraph/` are dropped; at most `limit` files. `None` when either is not a full commit id
    or git fails, so a failed read is told from an empty list."""
    if not is_commit_id(base) or not is_commit_id(end):
        return None
    try:
        out = git(["-c", "core.quotepath=off", "diff", "--no-renames", "--unified=0", "--no-color", "--no-ext-diff",
                   "--src-prefix=a/", "--dst-prefix=b/", base, end, "--"], workdir)
    except GitError:
        return None
    files: dict[str, dict[str, Any]] = {}
    cur: dict[str, Any] | None = None
    in_hunk = False
    new_no = 0
    for ln in out.split("\n"):
        if ln.startswith("diff --git "):  # a line of a hunk starts with `+`, `-` or a space, never `diff`
            m = re.match(r"diff --git a/(.*) b/(.*)$", ln)
            if m is None or m.group(2).startswith(".tempergraph/"):
                cur = None
            else:
                cur = {"status": "modified", "added": []}
                files[m.group(2)] = cur
            in_hunk = False
        elif cur is None:
            continue
        elif ln.startswith("@@"):
            m2 = _HUNK.match(ln)
            new_no = int(m2.group(1)) if m2 else 0
            in_hunk = True
        elif in_hunk:
            if ln.startswith("+"):
                cur["added"].append((new_no, ln[1:]))
                new_no += 1
        elif ln.startswith("new file mode"):
            cur["status"] = "added"
        elif ln.startswith("deleted file mode"):
            cur["status"] = "deleted"
        elif ln.startswith("Binary files "):
            cur["status"] = "binary"
    return [FileDiff(p, str(f["status"]), tuple(f["added"])) for p, f in sorted(files.items())][:limit]


def base_problem(workdir: Path, base: str) -> str | None:
    """SRV-B37: why no count can be made from `base`: `outside_repository`, `no_entry_commit` or `commit_unknown`, in
    that order of precedence; None when `base` is a commit of the repository that holds `workdir`."""
    if git(["rev-parse", "--is-inside-work-tree"], workdir, check=False).strip() != "true":
        return "outside_repository"
    if not base:
        return "no_entry_commit"
    if not is_safe_ref(base) or git(["cat-file", "-t", base], workdir, check=False).strip() != "commit":
        return "commit_unknown"
    return None


def judge_changed_paths(workdir: Path, base: str, limit: int) -> list[str]:
    """SRV-B39, SRV-B40: the paths a judge's count covers: those that differ from `base` and exist in the workspace,
    plus the modified and untracked ones, named as the workspace holds them (git's quoting undone), never one under
    `.tempergraph/` and never a deleted one; at most `limit`. `changed_paths` is not this list."""
    top = prefix(workdir)
    lead = f"{top}/" if top else ""
    found: list[str] = []
    try:
        diff = git(["diff", "--name-only", "-z", "--diff-filter=d", base, "--"], workdir, check=False)
        status = git(["status", "--porcelain=v1", "-z", "--untracked-files=all"], workdir, check=False)
    except GitError:
        return found
    names = [p for p in diff.split("\0") if p]
    parts = status.split("\0")
    i = 0
    while i < len(parts):
        entry = parts[i]
        i += 1
        if len(entry) < 4:
            continue
        code, name = entry[:2], entry[3:]
        if "R" in code or "C" in code:
            i += 1  # the origin of a rename or a copy follows as its own field
        if "D" not in code.replace(" ", ""):
            names.append(name)
    for p in names:
        if not p.startswith(lead):
            continue
        rel = p[len(lead):]
        if rel.startswith(".tempergraph/") or rel in found or not (workdir / rel).exists():
            continue
        found.append(rel)
    return found[:limit]


def changed_paths(workdir: Path, base: str | None = None, limit: int = 500) -> list[str]:
    paths: list[str] = []
    try:
        if base and is_safe_ref(base):
            out = git(["diff", "--name-only", base, "--"], workdir, check=False)
            paths.extend(p for p in out.splitlines() if p)
        status = git(["status", "--porcelain=v1", "--untracked-files=all"], workdir, check=False)
    except GitError:
        return paths[:limit]
    for line in status.splitlines():
        p = line[3:]
        if p and not p.startswith(".tempergraph/") and p not in paths:
            paths.append(p)
    return paths[:limit]


def remote_branch_holding(workdir: Path, commit: str, names: Sequence[str], remote: str = "origin",
                          timeout_s: float = 60) -> tuple[str, str]:
    """LOP-B14: the first of the branches `names` whose copy on the remote itself holds `commit`, read from the
    remote's own refs (`ls-remote`, then a fetch of that one ref when its commit is not here), never from a
    tracking ref that may be stale. Returns `(name, "")`, or `("", reason)` with `reason` one of `no_remote`,
    `remote_unreachable` and `start_not_at_remote`."""
    if not git(["config", "--get", f"remote.{remote}.url"], workdir, check=False).strip():
        return "", "no_remote"
    heads: dict[str, str] = {}
    try:
        for ln in git(["ls-remote", "--heads", remote], workdir, timeout_s=timeout_s).splitlines():
            sha, _, ref = ln.partition("\t")
            if ref.startswith("refs/heads/"):
                heads[ref[len("refs/heads/"):]] = sha
        for name in dict.fromkeys(n for n in names if n and is_safe_ref(n)):
            sha = heads.get(name, "")
            if not sha:
                continue
            if not commit_exists(workdir, sha):
                git(["fetch", "-q", remote, f"refs/heads/{name}"], workdir, timeout_s=timeout_s)
            if not git(["rev-list", "--max-count=1", commit, f"^{sha}"], workdir, timeout_s=timeout_s).strip():
                return name, ""
    except GitError:
        return "", "remote_unreachable"
    return "", "start_not_at_remote"
