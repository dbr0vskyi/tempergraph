"""The model-free checks of every gate and of the outcome gate. Each finding names one criterion of
`outcome.json`; the formats come from `specfmt`, which the rule files under `rules/` describe in words.

A check reads the workspace and the engine's git facts; it writes nothing and trusts nothing a step said."""

from __future__ import annotations

import contextlib
import fnmatch
import hashlib
import json
import os
import posixpath
import re
import shlex
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, NamedTuple

from tempergraph.api import CheckFinding, checks

from . import (
    continued,
    fileindex,
    places,
    regeneration,
    removal,
    review,
    routing,
    summary,
    traceability,
    verification,
)
from . import specfmt as fmt

SKIP_DIRS = {".git", ".tempergraph", ".claude", "node_modules", ".venv", "venv", "__pycache__", "evals", "fixtures", "dist",
             "build", ".tox", ".mypy_cache", ".ruff_cache", ".pytest_cache"}
TEST_DIRS = {"tests", "test", "__tests__", "spec", "specs_test", "e2e"}
TEST_FILE = re.compile(r"(^test_.*|.*_test\.[a-z]+|.*\.test\.[a-z]+|.*Tests?\.[a-z]+|.*\.spec\.(?:ts|tsx|js|jsx))$")
# Commands the last stage alone may run; a plan may not list them as verification.
FINAL_ONLY = ("git push", "git add", "git commit", "git -c ", "gh ")
IN_FOLDER = re.compile(r"^cd\s+\S+\s*&&\s*")
MAX_FILES = 4000


def _find(status: str, criterion: str, place: str = "", message: str = "", fix: str = "") -> CheckFinding:
    return CheckFinding(status=status, criterion=criterion, place=place, message=message, fix=fix)  # type: ignore[arg-type]


def _ok(criterion: str, place: str = "") -> CheckFinding:
    return _find("pass", criterion, place)


def _value(ctx: Any, key: str) -> str | None:
    for vals in (ctx.values or {}).values():
        if isinstance(vals, dict) and key in vals:
            return str(vals[key])
    return None


def _read(ctx: Any, key: str) -> tuple[str | None, str]:
    """(text, path) of artifact `key`; text is None when the artifact is missing or unreadable."""
    path = checks.artifact_path(ctx, key)
    if path is None:
        return None, key
    try:
        return ctx.read_text(path), path
    except (OSError, PermissionError):
        return None, path


def _read_path(ctx: Any, path: str) -> str | None:
    try:
        return str(ctx.read_text(path))
    except (OSError, PermissionError, ValueError):
        return None


def _committed(ctx: Any, criterion: str) -> CheckFinding:
    return checks.git_clean(ctx, criterion)


# The prompt files the package gives its steps. What a prompt tells its session is a package fact, proven by the
# package's tests (`tests/test_package_facts.py`), never a finding of a gate.
PROMPTS = Path(__file__).resolve().parents[2] / "prompts"


# What the session record shows (the engine's session record; package SRC-B1 to SRC-B9). `ctx.session` is the calls the
# attempt's session made: `{name, capability, target, ok}` each, in order, or None where there is no record. A finding
# built from it names a rule file, a row, a path or a phase taken from the prompt and the plan, never a call's target.
# `ctx.visit_session` is the calls of every session of the step's visit (VSR-B1): `ts-exp-opened` reads it, one finding
# for all unopened rows, a row with a kept mark excepted (SRC-B5, SRC-B11, SRC-B12), and the `ruleread` checks read it
# for the opening of a rule file (SRC-B1). Every other check, and the CLI's attachment of a rule by its `paths`
# (SRC-B13), read the attempt's own session.
RULE_FOLDER = ".claude/rules/temperspec"
RULE_NAME = re.compile(r"[\w-]+\.rule\.md")
NO_RECORD = "there is no session record to read (a stand-in executor, the check preview or hidden tool inputs)"
WRITES = ("edit", "write")


def _record(ctx: Any) -> list[dict[str, Any]] | None:
    """The calls of the attempt's session, or None when there is no record to trust: no `session` on the context, or
    a read, edit or write call with no target (`observe.tool_inputs = off`) (SRC-B8)."""
    session = getattr(ctx, "session", None)
    if session is None:
        return None
    calls = [dict(c) for c in session if isinstance(c, dict) or hasattr(c, "keys")]
    if any(c.get("capability") in ("read", *WRITES) and not c.get("target") for c in calls):
        return None
    return calls


def _visit_record(ctx: Any) -> list[dict[str, Any]] | None:
    """The calls of every session of the step's visit (`ctx.visit_session`, VSR-B1), under the rule of `_record`:
    None when there is none, or a read, edit or write call has no target (SRC-B5, SRC-B8)."""
    session = getattr(ctx, "visit_session", None)
    if session is None:
        return None
    calls = [dict(c) for c in session if isinstance(c, dict) or hasattr(c, "keys")]
    if any(c.get("capability") in ("read", *WRITES) and not c.get("target") for c in calls):
        return None
    return calls


def _rule_names(unit: str) -> list[str]:
    """The distinct rule files the unit's prompt names, in order of appearance (exact prompt file, so `discovery`
    never reads `discovery_short.md`)."""
    try:
        text = (PROMPTS / f"{unit}.md").read_text(encoding="utf-8")
    except OSError:
        return []
    return list(dict.fromkeys(RULE_NAME.findall(text)))


def _target_is(call: dict[str, Any], name: str) -> bool:
    return str(call.get("target") or "").replace("\\", "/").rstrip("/").rsplit("/", 1)[-1] == name


def _opened(calls: list[dict[str, Any]], name: str) -> bool:
    """A read call without an error whose target ends in the file's name; a search or a failed read is no opening."""
    return any(c.get("capability") == "read" and c.get("ok") is True and _target_is(c, name) for c in calls)


def rule_paths(text: str) -> list[str] | None:
    """The `paths` globs of a rule file's front matter; None for a rule with no `paths`, which the CLI attaches to
    every session (SRC-B13)."""
    if not text.startswith("---") or (end := text.find("\n---", 3)) < 0:
        return None
    head = text[3:end]
    if not re.search(r"^paths\s*:", head, re.M):
        return None
    return [ln.strip()[2:].strip().strip("\"'") for ln in head.splitlines() if ln.strip().startswith("- ")]


def _matches(target: str, globs: list[str]) -> bool:
    path = _norm(target)
    return any(fnmatch.fnmatch(path, g) or fnmatch.fnmatch(path.rsplit("/", 1)[-1], g.rsplit("/", 1)[-1])
               for g in globs)


def _arrived(calls: list[dict[str, Any]], globs: list[str] | None) -> tuple[bool, str | None]:
    """SRC-B13: (the CLI attached the rule before the session wrote a file it governs, the first such file written
    before the rule arrived). A rule with no `paths` is attached from the start; a path-scoped one arrives with the
    first read of an existing file it governs, and only after the first write of a new one."""
    if globs is None:
        return True, None
    for c in calls:
        if not _matches(str(c.get("target") or ""), globs) or c.get("ok") is not True:
            continue
        if c.get("capability") == "read":
            return True, None
        if c.get("capability") in WRITES:
            return False, _norm(str(c.get("target") or ""))
    return False, None


def _ruleread(ctx: Any, unit: str, criterion: str) -> list[CheckFinding]:
    """The rule files the unit's prompt names and the repository holds are each opened with the read tool, or
    attached by the CLI through their `paths` before the session writes a file they govern (SRC-B1, SRC-B13)."""
    held = [n for n in _rule_names(unit) if (Path(ctx.workdir) / RULE_FOLDER / n).is_file()]
    if not held:
        return [_find("n_a", criterion, message=f"the rule files are not in the repository (`{RULE_FOLDER}/`)")]
    calls = _record(ctx)
    visit = _visit_record(ctx)
    if calls is None or visit is None:
        return [_find("n_a", criterion, message=NO_RECORD)]
    found: list[CheckFinding] = []
    attached: list[str] = []
    for n in held:
        if _opened(visit, n):
            continue
        try:
            globs = rule_paths((Path(ctx.workdir) / RULE_FOLDER / n).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            globs = []
        came, early = _arrived(calls, globs)
        if came:
            attached.append(n)
            continue
        if early:
            found.append(_find("fail", criterion, f"{RULE_FOLDER}/{n}",
                               f"the session wrote `{early}` before `{n}` had arrived, and never opened the rule",
                               f"open `{RULE_FOLDER}/{n}` with the read tool before writing a new document it "
                               "governs, so the file is written once"))
            continue
        found.append(_find("fail", criterion, f"{RULE_FOLDER}/{n}", f"the session never opened `{n}` with the read tool",
                           f"open `{RULE_FOLDER}/{n}` with the read tool, then follow it"))
    if found:
        return found
    note = f"; attached by path: {', '.join(attached)}" if attached else ""
    return [_ok(criterion, ", ".join(held) + note)]


def _norm(path: str) -> str:
    """A path as the record writes it: posix, no leading `./`."""
    text = path.replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    return text


def _phase_label(heading: str) -> str:
    found = re.match(r"\s*Phase\s+(\d+)", heading, re.I)
    return f"phase {found.group(1)}" if found else heading[:40]


def _test_first(ctx: Any, plan: fmt.Plan, criterion: str) -> list[CheckFinding]:
    """ts-code-order: a phase's source files are not changed before its test files are first written (SRC-B6). A file
    counts for the first phase that names it; a phase is measured only when the record writes a test file of the
    phase; `docs` and `chore` rows count for no phase; a call that ended with an error is not a change. A failing
    finding names the phase and the first source file changed before the phase's first test write."""
    if _quick(ctx) is not None:
        return [_find("n_a", criterion, message="the quick lane has no phases")]
    calls = _record(ctx)
    if calls is None:
        return [_find("n_a", criterion, message=NO_RECORD)]
    owner: dict[str, str] = {}
    for row in plan.rows:
        if row.kind in ("test", "code") and row.file:
            owner.setdefault(_norm(row.file), row.phase)
    changes = [(i, _norm(str(c.get("target") or ""))) for i, c in enumerate(calls)
               if c.get("capability") in WRITES and c.get("ok") is True]
    found: list[CheckFinding] = []
    for phase in dict.fromkeys(r.phase for r in plan.rows):
        tests = {_norm(r.file) for r in plan.rows if r.phase == phase and r.kind == "test" and r.file
                 and owner.get(_norm(r.file)) == phase}
        source = {_norm(r.file) for r in plan.rows if r.phase == phase and r.kind == "code" and r.file
                  and owner.get(_norm(r.file)) == phase} - tests
        written = [i for i, path in changes if path in tests]
        early = [path for i, path in changes if written and path in source and i < min(written)]
        if early:
            found.append(_find("fail", criterion, _phase_label(phase),
                               f"{_phase_label(phase)}: the source file `{early[0]}` was changed before the phase's "
                               "test file was first written", f"write the phase's tests first, see them fail, then "
                               f"change the source; `{early[0]}` was the first source file changed"))
    return found or [_ok(criterion)]


def _unopened(ctx: Any, plan: fmt.Plan, path: str) -> list[tuple[str, str]] | None:
    """(row id, file) of each row that names an existing file that no session of the visit opened with the read tool,
    in the order of the plan, or None when there is no record of the visit. A row whose mark is kept from an earlier
    visit asks for no opening (SRC-B5, SRC-B12, KMK-B1)."""
    calls = _visit_record(ctx)
    if calls is None:
        return None
    seen = {_norm(str(c.get("target") or "")) for c in calls if c.get("capability") == "read" and c.get("ok") is True}
    kept = _kept_marks(ctx, plan, path)
    root = Path(ctx.workdir).resolve()
    out: list[tuple[str, str]] = []
    for row in plan.rows:
        if not row.file or kept.get(row.id) == "":
            continue
        try:
            target = (root / row.file).resolve()
            exists = target.is_relative_to(root) and target.is_file()
        except (OSError, ValueError):
            exists = False
        if exists and _norm(row.file) not in seen:
            out.append((row.id, row.file))
    return out


def _opened_rows(ctx: Any, plan: fmt.Plan, criterion: str, path: str = "") -> list[CheckFinding]:
    """ts-exp-opened: each task row that names a file that exists in the repository, unless its mark is kept, has that
    file opened with the read tool in a session of the step's visit (SRC-B5, SRC-B12). One finding names every
    unopened row and path, two rows that name one file both being named (SRC-B11); the message is clipped by the
    engine, so `expand_check` lists the rows in full in the evidence."""
    rows = _unopened(ctx, plan, path)
    if rows is None:
        return [_find("n_a", criterion, message=NO_RECORD)]
    if not rows:
        return [_ok(criterion)]
    listed: list[str] = []
    for rid, file in rows:
        if len(", ".join([*listed, f"{rid} `{file}`"])) > 150:
            listed.append("...")
            break
        listed.append(f"{rid} `{file}`")
    return [_find("fail", criterion, rows[0][1], "no session of the visit opened with the read tool: "
                  + ", ".join(listed), "open each of these files with the read tool before you write its row")]


def _walk(ctx: Any) -> list[str]:
    """Repository files as posix paths, without the folders no document or test of the task lives in."""
    out: list[str] = []
    root = Path(ctx.workdir)
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            out.append((Path(folder) / name).relative_to(root).as_posix())
            if len(out) >= MAX_FILES:
                return out
    return out


def _spec_index(ctx: Any, files: list[str]) -> dict[str, list[str]]:
    """Id -> the spec files that define it (a file is listed twice when it defines the id twice)."""
    index: dict[str, list[str]] = {}
    for path in files:
        if path.endswith(".spec.md"):
            for found in fmt.defined_ids(_read_path(ctx, path) or ""):
                index.setdefault(found, []).append(path)
    return index


def _definitions(ctx: Any, docs: list[str]) -> dict[str, list[str]]:
    """Id -> the spec files that define it, over every spec of the repository, the overview wherever it is, and
    the specs among `docs` even inside a skipped folder."""
    index = _spec_index(ctx, _walk(ctx))
    overview = checks.artifact_path(ctx, "overview")
    if overview and not overview.endswith(".spec.md"):  # the overview is a spec wherever it is
        for own in fmt.defined_ids(_read_path(ctx, overview) or ""):
            index.setdefault(own, []).append(overview)
    for path in docs:
        if path.endswith(".spec.md"):
            for own in fmt.defined_ids(_read_path(ctx, path) or ""):  # a changed spec inside a skipped folder counts
                if path not in index.get(own, []):
                    index.setdefault(own, []).append(path)
    return index


def _changed_docs(ctx: Any) -> list[str]:
    """Documents the run changed: the git facts, plus the hand-off's own list (the only source in a fixture). A
    preview reads the hand-off the session has written and not handed over yet, so its list counts as at the gate."""
    paths = [p for p in ctx.git.changed_paths if p.endswith(".md") and not (set(Path(p).parts) & SKIP_DIRS)
             and not p.startswith(fmt.TEMPLATE_DIR + "/")]  # templates hold example ids, not links
    text, own = _preview_handoff(ctx) if getattr(ctx, "preview", False) else _read(ctx, "handoff")
    if text is not None:
        paths += [own] if own not in paths else []
        low = {k.lower(): v for k, v in fmt.sections(text).items()}
        paths += [p for p in fmt.listed_paths(low.get("changed documents", [])) if p not in paths]
    return paths


def _edited_specs(ctx: Any) -> tuple[list[str], list[str]]:
    """(spec files that exist, listed spec files that do not exist)."""
    have: list[str] = []
    gone: list[str] = []
    for p in _changed_docs(ctx):
        if p.endswith(".spec.md"):
            (have if _read_path(ctx, p) is not None else gone).append(p)
    return have, [p for p in gone if p not in ctx.git.changed_paths]  # a deleted spec is in the git facts only


def _over_budget(ctx: Any, path: str, lines: int) -> list[str]:
    """What of the spec budget the file is over: its lines, its bytes on disk (not its characters)."""
    out: list[str] = []
    if lines > fmt.SPEC_CAP_LINES:
        out.append(f"{lines:,} lines, over the budget of {fmt.SPEC_CAP_LINES:,}")
    try:
        size = (Path(ctx.workdir) / path).stat().st_size
    except OSError:
        size = 0
    if size > fmt.SPEC_CAP_BYTES:
        out.append(f"{size:,} bytes, over the budget of {fmt.SPEC_CAP_BYTES:,}")
    return out


def _spec_form(ctx: Any, criterion: str, cap_criterion: str | None = None,
               budget_criterion: str | None = None) -> list[CheckFinding]:
    """The spec rule's structure check on every edited spec; the line cap under `cap_criterion` if given.

    With `budget_criterion` the size is measured instead against the spec budget (lines and bytes), and an
    overrun is one failing finding per spec under `budget_criterion`, never under `criterion`."""
    have, gone = _edited_specs(ctx)
    found = [_find("fail", criterion, p, "the hand-off lists this spec but the file does not exist",
                   "write the spec or drop it from the list") for p in gone]
    over: list[CheckFinding] = []
    within: list[CheckFinding] = []
    index = _definitions(ctx, have) if have else {}
    for path in have:
        # An id a split moved is defined in another file; the parser reads it there, whatever the run's history.
        elsewhere = {i: [f for f in files if f != path] for i, files in index.items() if any(f != path for f in files)}
        spec = fmt.parse_spec(_read_path(ctx, path) or "", elsewhere)
        if budget_criterion:
            try:
                size = (Path(ctx.workdir) / path).stat().st_size
            except OSError:
                size = 0
            said = (f"{fmt.size_line(spec.lines, 'lines', fmt.SPEC_CAP_LINES)}; "
                    f"{fmt.size_line(size, 'bytes', fmt.SPEC_CAP_BYTES)}")
            if spec.lines > fmt.SPEC_CAP_LINES or size > fmt.SPEC_CAP_BYTES:
                over.append(_find("fail", budget_criterion, path, said, "split the spec by capability"))
            else:
                within.append(_find("pass", budget_criterion, path, said))
        elif spec.lines > fmt.SPEC_CAP_LINES:
            over.append(_find("fail", cap_criterion or criterion, path,
                              f"{spec.lines} lines, over the cap of {fmt.SPEC_CAP_LINES}",
                              "split the spec by capability, or compress it"))
        if spec.legacy:
            found.append(_find("n_a", criterion, path, "a spec in the earlier layout is not checked for form"))
            continue
        found += [_find("fail", criterion, f"{path}:{line}", message, fix) for line, message, fix in spec.problems[:8]]
    if not any(f.status == "fail" for f in found):
        found.append(_ok(criterion) if have else _find("n_a", criterion, message="the run edited no spec"))
    if budget_criterion:
        found += (over + within) or [_find("n_a", budget_criterion, message="the run edited no spec")]
    elif cap_criterion:
        found += over or [_ok(cap_criterion)]
    else:
        found += over
    return found


def _passes_after_failures(found: list[CheckFinding], criterion: str) -> list[CheckFinding]:
    """The findings without the pass of `criterion` when a later part of the check failed it."""
    if any(f.criterion == criterion and f.status == "fail" for f in found):
        return [f for f in found if not (f.criterion == criterion and f.status == "pass")]
    return found


def _ownership(ctx: Any, specs: list[str], criterion: str, lead: str | None = None) -> list[CheckFinding]:
    """The spec rule's `Depends on` and `Does not own`, on each edited spec in the current layout. A failure under
    `criterion`: a behaviour or criterion the run added or changed links another spec (by its path, or by an id
    only that spec defines) that `## Depends on` does not name; a `Depends on` row that names no existing spec and
    is not `Outside:`; a `Does not own` row that names no existing spec other than this one. A lead under `lead`: a
    listed spec that no behaviour or criterion links. Behaviours the run left alone are not read, so an old spec
    gains the list as tasks change it."""
    texts = {p: _read_path(ctx, p) for p in specs}
    current = [p for p, t in texts.items() if t is not None and not fmt.LEGACY.search(t)]
    if not current:
        return [] if lead is None else [_find("n_a", lead, message="the run edited no spec in the current layout")]
    index = _definitions(ctx, current)
    known = {f for files in index.values() for f in files} | {p for p in _walk(ctx) if p.endswith(".spec.md")}
    found: list[CheckFinding] = []
    leads: list[CheckFinding] = []
    for path in current:
        text = texts[path] or ""
        own = set(fmt.defined_ids(text))
        prefixes = {i.rsplit("-", 1)[0] for i in own}
        base = _at_base(ctx, path) if routing.own_base(ctx.git) else None
        before = fmt.linking_blocks(base) if base is not None else {}
        listed: dict[str, int] = {}
        for row in fmt.spec_rows(text, fmt.DEPENDS):
            hits = [h for t in row.paths if (h := fmt.resolve_spec(path, t, known))]
            if not hits and not row.outside:
                found.append(_find("fail", criterion, f"{path}:{row.line}", "a `Depends on` row names no existing "
                                   "spec and is not `Outside:`", "name the spec by its path, or write `- Outside: …`"))
            for h in hits:
                listed.setdefault(h, row.line)
        for row in fmt.spec_rows(text, fmt.NOT_OWNED):
            hits = [h for t in row.paths if (h := fmt.resolve_spec(path, t, known)) and h != path]
            if not hits:
                found.append(_find("fail", criterion, f"{path}:{row.line}", "a `Does not own` row names no other "
                                   "existing spec as the owner", "name the spec that owns the rule, or drop the row "
                                   "(work nobody has built is an issue, not a spec line)"))
        linked: set[str] = set()
        lines = text.splitlines()
        for key, block in fmt.linking_blocks(text).items():
            targets = {h for t in fmt.spec_paths(block) if (h := fmt.resolve_spec(path, t, known))}
            for ref in fmt.linked_ids(block) - own:
                homes = set(index.get(ref, []))
                if len(homes) == 1 and ref.rsplit("-", 1)[0] not in prefixes:
                    targets |= homes
            targets.discard(path)
            linked |= targets
            if before.get(key) == block:
                continue
            line = next((n for n, ln in enumerate(lines, 1) if ln.lstrip("#- ").startswith(key)), 1)
            found += [_find("fail", criterion, f"{path}:{line}", f"{key} links `{t}`, which `## Depends on` does "
                            "not name", f"add `- `{t}`: what this capability uses of it` under `## Depends on`")
                      for t in sorted(targets) if t not in listed]
        if lead is not None:
            leads += [_find("maybe", lead, f"{path}:{n}", f"`{t}` is listed under `Depends on` but no behaviour or "
                            "criterion links it", "link it where a behaviour uses it, or drop the row")
                      for t, n in sorted(listed.items()) if t not in linked and t != path]
    return found[:12] + ([] if lead is None else (leads[:8] or [_ok(lead)]))


def _related(ctx: Any, specs: list[str], index: dict[str, list[str]], plan: fmt.Plan | None) -> list[str]:
    """Specs the run did not edit that an edited spec links by id, the specs the plan references, and the specs that
    name an edited spec under `Depends on` (FSI-B7), which are context to read, never to edit."""
    out: list[str] = []
    for path in specs:
        text = _read_path(ctx, path) or ""
        own = set(fmt.defined_ids(text))
        for ref in sorted(fmt.linked_ids(text) - own):
            out += [h for h in index.get(ref, []) if h not in specs and h not in out]
    out += [p for p in (plan.specs if plan else []) if p not in specs and p not in out]
    pairs = [(p, _read_path(ctx, p) or "") for p in dict.fromkeys([*(f for fs in index.values() for f in fs), *specs])]
    users = fmt.users(pairs)
    out += sorted({u for s in specs for u in users.get(s, set()) if u not in specs and u not in out})
    return out


CONTEXT_FILES = ("CLAUDE.md", "AGENTS.md")
_BLOCK = re.compile(re.escape(fmt.CONTEXT_START) + r".*?" + re.escape(fmt.CONTEXT_END), re.S)


def _block_only(ctx: Any, path: str) -> bool:
    """Whether the project-context file differs from the run's base only in the temperspec block, which the
    workflow's prepare script writes before any step (so no plan row names it)."""
    now = _read_path(ctx, path)
    if now is None:
        return False
    before = _at_base(ctx, path) if routing.own_base(ctx.git) else None
    def bare(text: str) -> str:
        return " ".join(_BLOCK.sub("", text).split())
    return bare(before or "") == bare(now)


def _prepared_commands(ctx: Any) -> bool:
    """Whether the commands file is the one prepare wrote and no step touched: the run's base commit has no such
    file and it now holds exactly the text prepare writes (RCM-B9). A step's later edit makes it a changed path."""
    if not routing.own_base(ctx.git) or routing.COMMANDS_FILE not in ctx.git.changed_paths:
        return False
    return _at_base(ctx, routing.COMMANDS_FILE) is None and _read_path(
        ctx, routing.COMMANDS_FILE) == routing.commands_file_text()


# The code judge's reading budget (judge-reading spec, JRD-B2): one source file to read for every 50 changed source
# lines, rounded up, within a floor and a ceiling. First values with no run behind them (outcome.json, assumptions).
LINES_PER_FILE = 50
READING_FLOOR = 10
READING_CEILING = 50


def reading_budget(lines: int) -> int:
    """Files the code judge reads for `lines` changed source lines."""
    return min(READING_CEILING, max(READING_FLOOR, -(-lines // LINES_PER_FILE)))


def _source_lines(ctx: Any, sources: list[str]) -> dict[str, int] | None:
    """Lines added plus removed since the run's base, per changed source file; None with no base or when git fails."""
    if not ctx.git.base:
        return None
    run = getattr(ctx, "_ts_numstat", None)  # one diff for the check, so the gate's own runs hold it once
    if run is None:
        run = ctx.run(f"git diff --numstat --no-renames {ctx.git.base}", reuse=True)
        with contextlib.suppress(AttributeError):
            ctx._ts_numstat = run
    if run.not_started or run.exit_code != 0:
        return None
    try:
        text = Path(run.output_path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    counts: dict[str, int] = {}
    for row in text.splitlines():
        added, _, rest = row.partition("\t")
        removed, _, path = rest.partition("\t")
        if path in sources:
            counts[path] = (int(added) if added.isdigit() else 0) + (int(removed) if removed.isdigit() else 0)
    return counts


def _regenerated(ctx: Any) -> list[str]:
    """RGN-B13: the changed paths the repository declares as outputs of a regeneration that only the regeneration
    unit's commits changed. A path a later step edited stays a changed path; with no readable history there is none."""
    if not ctx.git.base or not ctx.git.changed_paths:
        return []
    declared = [p for p in regeneration.declared_outputs(Path(ctx.workdir)) if p in ctx.git.changed_paths]
    history = _history(ctx) if declared else None
    if not history:
        return []
    return [p for p in dict.fromkeys(declared)
            if all(_step_of(subject) == "regeneration" for _, subject, paths in history if p in paths)]


def _changed_sources(ctx: Any) -> list[str]:
    """The changed source files of the run (JRD-B1)."""
    sources = [p for p in ctx.git.changed_paths
               if not p.startswith((".claude/rules/", traceability.DIRECTORY)) and not p.endswith(".md")]
    if _prepared_commands(ctx):
        sources = [p for p in sources if p != routing.COMMANDS_FILE]
    written = _regenerated(ctx)
    return [p for p in sources if p not in written]


MAX_PARSED_SOURCES = 200  # the changed Python files whose definitions are compared; the rest are undecided


def _touched(ctx: Any) -> places.Touched:
    """What the run touched, for the statement of each related spec (FSI-B11): the changed source files, their module
    names and the identifiers whose definition the run added or removed (a removed file's, read at the base). Computed
    once for a check and kept on the context."""
    held = getattr(ctx, "_ts_touched", None)
    if held is not None:
        return held  # type: ignore[no-any-return]
    result = _touched_now(ctx)
    with contextlib.suppress(AttributeError):  # a context that takes no attribute computes again
        ctx._ts_touched = result
    return result


def _changed_line_numbers(ctx: Any, path: str) -> tuple[set[int], set[int]] | None:
    """The line numbers the run added (of the new file) and removed (of the old) in one tracked file, from the hunks
    of one `git diff --unified=0` against the run's base; None when git did not give them."""
    base = routing.own_base(ctx.git)
    got = ctx.resolve("git diff --unified=0 HEAD")  # the path is one argument, whatever it holds
    run = ctx.run(replace(got, argv=("git", "diff", "--unified=0", base, "--", path))
                  if hasattr(got, "argv") else f"git diff --unified=0 {base} -- {path}", reuse=True)
    if run.not_started or run.exit_code != 0:
        return None
    try:
        diff = Path(run.output_path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    added: set[int] = set()
    removed: set[int] = set()
    for ln in diff.splitlines():
        hunk = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", ln)
        if hunk:
            old_at, old_n, new_at, new_n = (int(hunk.group(1)), int(hunk.group(2) or 1),
                                            int(hunk.group(3)), int(hunk.group(4) or 1))
            removed.update(range(old_at, old_at + old_n))
            added.update(range(new_at, new_at + new_n))
    return added, removed


def _touched_now(ctx: Any) -> places.Touched:
    sources = _changed_sources(ctx)
    names: list[str] = []
    undecided: list[str] = []
    own = routing.own_base(ctx.git)
    created: set[str] = set()
    if own and sources:  # one listing, so a file the run created is not asked of the base (a failed read)
        listed = _git_lines(ctx, f"git diff --name-only --diff-filter=A {own}", reuse=True)
        created = set(listed or [])
    for index, p in enumerate(sources):
        if places.can_parse(p) and not p.endswith(places.PARSED_SUFFIXES):
            continue  # a data file defines no identifier
        if not p.endswith(places.PARSED_SUFFIXES) or index >= MAX_PARSED_SOURCES:
            undecided.append(p)  # a language the program does not parse, or a file beyond the number it parses
            continue
        now = _read_path(ctx, p)
        fresh = not own or p in created or _untracked(ctx, p, True)
        base = None if fresh else _at_base(ctx, p)
        if not fresh and base is None:
            undecided.append(p)  # tracked at the base but not readable there: nothing to compare with
            continue
        lines = _changed_line_numbers(ctx, p) if now is not None and base is not None else (set(), set())
        got = places.touched_identifiers(now, base, *lines) if lines is not None else None
        if got is None:
            undecided.append(p)  # a file that does not parse or is too long to compare
        else:
            names += got
    return places.touched(sources, names, undecided)


def _reading_lines(ctx: Any) -> list[str]:
    """The evidence lines the code judge reads from: the changed source lines, the reading budget and the changed
    source files, the file with the most changed lines first (JRD-B1, JRD-B2)."""
    sources = _changed_sources(ctx)
    counts = _source_lines(ctx, sources)
    rule = f"one per {LINES_PER_FILE} lines, floor {READING_FLOOR}, ceiling {READING_CEILING}"
    if counts is None:
        why = "no base commit to compare with, or git diff failed"
        return [f"Changed source lines: not counted ({why}). Reading budget: {READING_FLOOR} files (the floor).",
                f"{SOURCE_FILES} (no counts): " + ("; ".join(sources) if sources else "none, the change has no source file")]
    total = sum(counts.values())
    ordered = sorted(sources, key=lambda p: (-counts.get(p, 0), p))
    listed = "; ".join(f"{p} {counts.get(p, 0)}" for p in ordered) or "none, the change has no source file"
    return [f"Changed source lines: {total}. Reading budget: {reading_budget(total)} files ({rule}).",
            f"{SOURCE_FILES} (path lines), most lines first: {listed}"]


SOURCE_FILES = "Changed source files"


def _related_lines(ctx: Any, related: list[str], step: str | None) -> list[str]:
    """The `Related specs:` line (up to the cap), the count of specs left out beyond it (FSI-B12) and, at the code
    check, the statement of each listed spec (FSI-B11)."""
    kept, left = places.cap_related(related)
    out = ["Related specs: " + (", ".join(kept) or "none")]
    if left:
        out.append(places.left_out_line(left, len(related)))
    if step == "code" and kept and ctx.git is not None:
        out += places.statements(kept, lambda p: _read_path(ctx, p), _touched(ctx))
    return out


def _related_list(ctx: Any, plan: fmt.Plan | None) -> list[str]:
    """The related specs of the change: those of the edited specs, or the plan's specs when none was edited."""
    specs, _ = _edited_specs(ctx)
    if specs:
        return _related(ctx, specs, _spec_index(ctx, _walk(ctx)), plan)
    return list(plan.specs) if plan is not None and plan.specs else []


TEST_LINK = re.compile(r"^(.+?) -> (.+?)::(.*?)( \(only proof\))?( \(lead: .*\))?$")


def _test_range(text: str | None, name: str) -> str:
    """The lines of one test: from the comment and decorator lines above its head to the line before the next test's."""
    lines = (text or "").splitlines()
    heads = [(i, m.group(1) or m.group(3)) for i, ln in enumerate(lines) if (m := TEST_HEAD.match(ln))]
    starts = []
    for i, _ in heads:
        s = i
        while s > 0 and ABOVE_TEST.match(lines[s - 1]):
            s -= 1
        starts.append(s)
    for k, (_, head) in enumerate(heads):
        if head == name:
            end = starts[k + 1] if k + 1 < len(heads) else len(lines)
            while end > starts[k] + 1 and not lines[end - 1].strip():
                end -= 1
            return places.span(starts[k] + 1, end)
    return places.span(1, max(1, len(lines)))


def _place_rows(ctx: Any, plan: fmt.Plan) -> list[tuple[str, str]]:
    """(file, what the rows say about it) for each existing file a task row names, once; a removal row's file is absent
    and a test row's file is a place of the tests. The quick lane's rows are the note's `Files:` line."""
    note = _quick(ctx)
    if note is not None:
        raw = [(f, "the file the triage note's Change section names") for f in note.change_files]
    else:
        raw = [(r.file.strip("`"), r.change) for r in plan.rows if r.kind not in ("test", "remove") and r.file]
    said: dict[str, list[str]] = {}
    for file, change in raw:
        if _read_path(ctx, file) is not None:
            said.setdefault(file, [])
            if change and change not in said[file]:
                said[file].append(change)
    return [(f, "; ".join(c)[:600]) for f, c in said.items()]


def _place_lines(ctx: Any, plan: fmt.Plan, links: list[str]) -> list[str]:
    """The evidence lines of the places the judge's grades rest on (JPL-B1 to JPL-B3): related specs that name touched
    code, files of rows and tests, each with name, path and lines, the budget of each kind and the mark of each place.
    The full list goes to a document the lines name; a change with no place has none."""
    used: set[str] = set()
    related, _ = places.cap_related(_related_list(ctx, plan))
    spec_places = places.related_places(related, lambda p: _read_path(ctx, p), _touched(ctx), used)
    wanted = _place_rows(ctx, plan)
    sources = _changed_sources(ctx)
    counts = _source_lines(ctx, list(dict.fromkeys(sources + [f for f, _ in wanted])))
    size, why = places.budget(None if counts is None else sum(counts.get(p, 0) for p in sources))
    order = sorted(range(len(wanted)), key=lambda i: (
        (0, -counts[wanted[i][0]], i) if counts is not None and wanted[i][0] in counts else (1, 0, i)))
    row_places: list[places.Place] = []
    for i in order:
        file, said = wanted[i]
        numbers = [n for n, _ in _added_lines(ctx, file, reuse=True)]
        total = len((_read_path(ctx, file) or "").splitlines())
        lines = places.span(min(numbers), max(numbers)) if numbers else places.span(1, max(1, total))
        row_places.append(places.Place(places.named(f"file-{file.rsplit('/', 1)[-1]}", used), places.ROWS, file, lines,
                                      said or "the file as a whole"))
    tests: dict[tuple[str, str], list[Any]] = {}
    for link in links:
        m = TEST_LINK.match(link)
        if m:
            entry = tests.setdefault((m.group(2), m.group(3)), [[], False, False])
            entry[0].append(m.group(1))
            entry[1] = entry[1] or bool(m.group(4))
            entry[2] = entry[2] or bool(m.group(5))
    ranked = sorted(enumerate(tests.items()), key=lambda e: (0 if e[1][1][1] else 1 if e[1][1][2] else 2, e[0]))
    test_places = [places.Place(places.named(f"test-{name.replace('test_', '', 1)}", used), places.TESTS, file,
                                _test_range(_read_path(ctx, file), name),
                                "the test's call and the code it calls, for " + ", ".join(entry[0]))
                   for _, ((file, name), entry) in ranked]
    found = spec_places + row_places + test_places
    places.mark(found, size)
    statements = [ln for ln in _related_lines(ctx, related, "code") if ln.startswith("Statement of ")]
    places.write_document(Path(ctx.workdir), places.document(found, size, why, statements) if found else None)
    places.write_readers(Path(ctx.workdir), found)  # the list of the gate's readers, written at each attempt
    return places.evidence_lines(found, size, why)


def _result(ctx: Any, found: list[CheckFinding], plan: fmt.Plan | None = None,
            links: list[str] | None = None, reading: list[str] | None = None,
            facts: list[str] | None = None, *, commands: list[str] | None = None, step: str | None = None,
            pause: bool = False, matrix: list[str] | None = None, placed: list[str] | None = None) -> Any:
    """The result, with the facts a read-only judge cannot get by itself as its evidence. A command judged
    environmental leads the evidence, and the result is marked environmental when no other finding fails, or with
    `pause` (the outcome check) when any environmental finding fails, beside others. `reading` is the lines a
    judge that reads the changed code needs (`_reading_lines`): the changed source lines, its budget and the files.
    `facts` is lines of plain evidence that follow the first line, never a finding (the outcome check's push line).
    `commands` are the lines that say how each verification command was answered: first, because a preview prints
    only the start. `step` is the step whose entry the changed paths count from (PHC-B16, PHC-B17, PHC-B19): the phase
    check and, in a run that has a commit naming the step `phase`, the code gate hand two lists, the paths changed since
    that step was entered and the paths only earlier steps changed with their steps; otherwise one line from the base."""
    lead = [f"{f.criterion}: {f.message}" for f in found if isinstance(f, _Environmental)]
    bad = "; ".join(lead + [f"{f.criterion}: {f.message}" for f in found
                            if f.status == "fail" and not isinstance(f, _Environmental)])
    environmental = any(isinstance(f, _Environmental) and f.status == "fail" for f in found) and (
        pause or not any(f.status == "fail" and not isinstance(f, _Environmental) for f in found))
    specs, _ = _edited_specs(ctx)
    stood = [f"{f.criterion}: {f.message}" for f in found if isinstance(f, _Answered)]  # ts-code-answered
    compared = [f.detail for f in found if isinstance(f, (_Environmental, _Named)) and f.detail]  # FTC-B3 to FTC-B5
    again = [str(line) for f in found if (line := getattr(f, "again", ""))]  # FTC-B9
    head = [bad or f"{len(found)} checked"] + stood + compared + again + (facts or [])
    # an environmental command leads (it escalates to a person); otherwise the command lines lead for a preview, except
    # at the outcome check (`pause`), whose first line and push line keep their place and the command lines follow
    lines = (head + [*(commands or [])] if lead or pause else [*(commands or []), *head]) + (reading or [])
    changed = [p for p in ctx.git.changed_paths if not p.startswith((".claude/rules/", traceability.DIRECTORY))]
    prepared = [p for p in changed if p in CONTEXT_FILES and _block_only(ctx, p)]
    commands_file = [routing.COMMANDS_FILE] if _prepared_commands(ctx) else []
    regenerated = _regenerated(ctx)
    changed = [p for p in changed if p not in prepared and p not in commands_file and p not in regenerated]
    sorted_lists = step == "phase"
    if step is not None and not sorted_lists:
        sorted_lists = any(_step_of(s) == "phase" for _, s, _ in _history(ctx) or [])
    if sorted_lists and step is not None:
        mine, earlier = _sorted_paths(ctx, step, changed)
        lines.append(f"Changed since the {step} step was entered: " + (", ".join(mine[:120]) or "none"))
        lines.append("Changed only by earlier steps: " + (", ".join(
            p + (f" ({', '.join(earlier[p])})" if earlier[p] else "") for p in sorted(earlier)[:120]) or "none"))
    elif changed:
        lines.append("Changed paths since the run's base: " + ", ".join(changed[:120]))
    if prepared:
        lines.append("Written by prepare (the temperspec block only, no step's change): " + ", ".join(prepared))
    if commands_file:
        lines.append("Written by prepare (the repository's commands file, as prepare wrote it, no step's change): "
                     + routing.COMMANDS_FILE)
    if regenerated:
        lines.append("Written by the regeneration (no step's change): " + ", ".join(regenerated[:120]))
    if specs:
        lines.append("Edited specs: " + ", ".join(specs))
        related = _related(ctx, specs, _spec_index(ctx, _walk(ctx)), plan)
        lines += _related_lines(ctx, related, step)
    elif plan is not None and plan.specs:
        lines += _related_lines(ctx, list(plan.specs), step)
    lines += matrix or []
    lines += placed or []
    if links:
        lines.append("Criterion tests: " + "; ".join(links[:40]))
    res = checks.result(found, evidence="\n".join(lines))
    res.environmental = environmental
    return res


def _setup_specs(ctx: Any) -> list[str]:
    """The specs the setup step wrote: its overview and every spec its note lists. Empty when setup did not run."""
    out = [p for p in [checks.artifact_path(ctx, "overview")] if p]
    text, _ = _read(ctx, "setup_note")
    if text is not None:
        low = {k.lower(): v for k, v in fmt.sections(text).items()}
        out += [p for p in fmt.listed_paths(low.get("components", [])) if p.endswith(".md") and p not in out]
    return out


def _links(ctx: Any, criterion: str, docs: list[str] | None = None) -> list[CheckFinding]:
    """Every id a changed document mentions has exactly one definition among the repository's specs."""
    docs = [p for p in (_changed_docs(ctx) if docs is None else docs) if _read_path(ctx, p) is not None]
    if not docs:
        return [_find("n_a", criterion, message="the run changed no document")]
    index = _definitions(ctx, docs)
    found: list[CheckFinding] = []
    for path in docs:
        text = _read_path(ctx, path) or ""
        for ref in sorted(fmt.linked_ids(text)):
            homes = index.get(ref, [])
            if not homes:
                found.append(_find("fail", criterion, path, f"{ref} is defined by no spec",
                                   "link an id that exists, or define the behaviour"))
            elif len(homes) > 1:
                found.append(_find("fail", criterion, path, f"{ref} is defined {len(homes)} times: "
                                   + ", ".join(sorted(set(homes))[:3]), "keep one definition; link the others to it"))
    return found[:12] or [_ok(criterion)]


# ---------------------------------------------------------------------------------------------
# setup


def setup_check(ctx: Any) -> Any:
    """ts-set-form, ts-set-listed, ts-set-links, ts-set-named, ts-set-literal, ts-set-wording, ts-set-evidence,
    ts-set-scope, ts-set-fallback, ts-set-later, ts-set-ruleread, ts-set-commit."""
    note, note_path = _read(ctx, "setup_note")
    overview, overview_path = _read(ctx, "overview")
    if note is None or overview is None:
        return checks.result([_find("fail", "ts-set-form", note_path if note is None else overview_path,
                                    "the setup note or the overview spec cannot be read",
                                    "write both and name their paths")])
    found = [_find("fail", "ts-set-form", note_path, f"setup note section `## {h}` is missing or out of order",
                   f"add `## {h}`") for h in fmt.headings_missing(note, fmt.SETUP_HEADINGS)]
    specs = _setup_specs(ctx)
    listed: list[CheckFinding] = []
    for path in specs:
        text = _read_path(ctx, path)
        if text is None:
            listed.append(_find("fail", "ts-set-listed", path, "the setup note lists this spec but the file does "
                                "not exist", "write the spec or drop it from the list"))
            continue
        spec = fmt.parse_spec(text)
        if spec.legacy:
            found.append(_find("fail", "ts-set-form", path, "a new spec is written in the earlier layout",
                               "use Purpose, Behaviours and Acceptance criteria"))
        if spec.lines > fmt.SPEC_CAP_LINES:
            found.append(_find("fail", "ts-set-form", path, f"{spec.lines} lines, over the cap of "
                               f"{fmt.SPEC_CAP_LINES}", "split the spec by capability"))
        found += [_find("fail", "ts-set-form", f"{path}:{line}", message, fix) for line, message, fix in
                  spec.problems[:6]]
        if path != overview_path and path not in overview:
            listed.append(_find("fail", "ts-set-listed", overview_path, f"the overview does not name `{path}`",
                                "name each component spec by its path in the overview's Purpose"))
    found += _ownership(ctx, [p for p in specs if _read_path(ctx, p) is not None], "ts-set-form")
    if not any(f.status == "fail" for f in found):
        found.append(_ok("ts-set-form", overview_path))
    found += listed or [_ok("ts-set-listed", note_path)]
    found += _links(ctx, "ts-set-links", specs)
    written = [p for p in specs if _read_path(ctx, p) is not None]
    found += _general(ctx, written, "ts-set-named", "ts-set-literal", "ts-set-wording")
    found += _setup_evidence(ctx, note, note_path, written)
    found += _setup_scope(ctx, note, note_path, overview, overview_path, specs)
    found += _ruleread(ctx, "setup", "ts-set-ruleread")
    found.append(_committed(ctx, "ts-set-commit"))
    return checks.result(found)


def _setup_scope(ctx: Any, note: str, note_path: str, overview: str, overview_path: str,
                 specs: list[str]) -> list[CheckFinding]:
    """ts-set-scope, ts-set-fallback, ts-set-later, read against the scope `list_components` wrote: the overview's
    `no spec yet` line of each folder out of scope, the reason in the setup note when the request named no folder,
    and on a later run no `no spec yet` line left for a folder specified and no other spec changed. Each criterion
    of another mode is not applicable."""
    try:
        scope = json.loads((Path(ctx.workdir) / routing.COMPONENT_SCOPE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        scope = None
    if not isinstance(scope, dict):
        return [_find("n_a", c, message="no component scope was written (the run did not list components)")
                for c in ("ts-set-scope", "ts-set-fallback", "ts-set-later")]
    mode = scope.get("mode")
    listed = {f for _, f in routing.unspecified(overview)}
    other = "the scope of this run is another mode"
    found: list[CheckFinding] = []
    if mode == "some":
        missing = [f for f in scope.get("unspecified", []) if f not in listed]
        found += [_find("fail", "ts-set-scope", overview_path, f"the overview has no `no spec yet` line for `{f}/`",
                        f"add the line `- {f} (`{f}/`): no spec yet` to the overview's Purpose") for f in missing] or [
            _ok("ts-set-scope", overview_path)]
    else:
        found.append(_find("n_a", "ts-set-scope", message=other))
    if mode == "all" and scope.get("reason"):
        covered = {k.lower(): v for k, v in fmt.sections(note).items()}.get("not covered", [])
        under = " ".join(" ".join(covered).split()).casefold()
        found.append(_ok("ts-set-fallback", note_path) if str(scope["reason"]).casefold() in under else _find(
            "fail", "ts-set-fallback", note_path, "the setup note does not say that the request named no component "
            "folder", f"under the Not covered section write a sentence that starts with the words "
            f"`{scope['reason']}`"))
    else:
        found.append(_find("n_a", "ts-set-fallback", message=other))
    if mode == "later":
        bad = [_find("fail", "ts-set-later", overview_path, f"the overview still lists `{f}/` with no spec yet",
                     "replace its line with the path of the spec written for it")
               for f in scope.get("specify", []) if f in listed]
        own = set(specs) | {overview_path}
        bad += [_find("fail", "ts-set-later", p, "a spec the setup note does not list changed on a later run's setup",
                      "change only the overview and the specs of the folders in scope") for p in ctx.git.changed_paths
                if p.endswith(".spec.md") and p not in own][:10]
        found += bad or [_ok("ts-set-later", overview_path)]
    else:
        found.append(_find("n_a", "ts-set-later", message=other))
    return found


EVIDENCE_BASES = ("tested", "read")
CODE_RANGE = re.compile(r"`([^`:]+):(\d+)(?:-(\d+))?`")


def _setup_evidence(ctx: Any, note: str, note_path: str, specs: list[str]) -> list[CheckFinding]:
    """ts-set-evidence: every behaviour of a spec the setup step wrote has a row in the setup note's `Evidence`,
    with the basis `tested` or `read`, code that exists named with lines inside the file, and a test file that
    exists when the basis is `tested` (`extraction.rule.md`)."""
    rows: dict[str, list[str]] = {}
    for line in {k.lower(): v for k, v in fmt.sections(note).items()}.get("evidence", []):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 3 and re.fullmatch(rf"{fmt.ID}-B\d+", cells[0].strip("` ")):
            rows[cells[0].strip("` ")] = cells
    found: list[CheckFinding] = []
    for path in specs:
        for bid in fmt.parse_spec(_read_path(ctx, path) or "").behaviours:
            cells = rows.get(bid)
            if cells is None:
                found.append(_find("fail", "ts-set-evidence", note_path, f"{bid} of `{path}` has no Evidence row",
                                   "add a row with its basis, the code and lines, and the test"))
                continue
            basis = cells[1].strip("` ").lower()
            if basis not in EVIDENCE_BASES:
                found.append(_find("fail", "ts-set-evidence", note_path, f"{bid}: basis `{cells[1]}` is not "
                                   "`tested` or `read`", "a rule only stated somewhere goes under Anomalies"))
            ranges = CODE_RANGE.findall(cells[2])
            if not ranges:
                found.append(_find("fail", "ts-set-evidence", note_path, f"{bid}: no code with lines, "
                                   "`<path>:<from>-<to>`", "name the code the rule was read in"))
            for file, start, stop in ranges:
                text = _read_path(ctx, file)
                if text is None:
                    found.append(_find("fail", "ts-set-evidence", note_path, f"{bid}: `{file}` does not exist",
                                       "name a file of the repository"))
                elif max(int(start), int(stop or start)) > len(text.splitlines()):
                    found.append(_find("fail", "ts-set-evidence", note_path, f"{bid}: `{file}` has "
                                       f"{len(text.splitlines())} lines, the row names line {stop or start}",
                                       "name lines inside the file"))
            if basis == "tested":
                tests = [t.split("::")[0] for t in fmt.CODE_SPAN.findall(cells[3] if len(cells) > 3 else "")]
                if not tests or any(_read_path(ctx, t) is None for t in tests):
                    found.append(_find("fail", "ts-set-evidence", note_path, f"{bid}: basis `tested` names no "
                                       "test file that exists", "name the test, or set the basis to `read`"))
    return found[:12] or [_ok("ts-set-evidence", note_path)]


# ---------------------------------------------------------------------------------------------
# triage


def reading_limit() -> int:
    """How many rows to read the reading step takes: the number declared for the list of `read_gap`, or the engine's
    default when its declaration gives none."""
    from . import workflow  # the package imports this module

    return workflow().units["read_gap"].map.max_items


def triage_check(ctx: Any) -> Any:
    """ts-tri-form, ts-tri-route, ts-tri-covered, ts-tri-ruleread, ts-tri-owner, ts-tri-commit.

    ts-tri-form fails a note with more rows to read than `reading_limit()`, on every route.

    In a preview (the session's own call, before it hands the note over and before the commit that follows it) the
    note is read from `<task id>.triage.md` in the tasks folder and the commit is left out."""
    text, path = _preview_note(ctx) if getattr(ctx, "preview", False) else _read(ctx, "triage_note")
    if text is None:
        return checks.result([_find("fail", "ts-tri-form", path, "the triage note cannot be read",
                                    "write the note and name its path")])
    note = fmt.parse_triage(text)
    found = [_find("fail", "ts-tri-form", path, f"section `## {h}` is missing or out of order", f"add `## {h}`")
             for h in note.missing]
    if not note.criteria:
        found.append(_find("fail", "ts-tri-form", path, "no numbered acceptance criterion",
                           "number each criterion the task states"))
    if not note.gaps:
        found.append(_find("fail", "ts-tri-form", path, "the Gaps section is neither `None` nor rows `G1`, `G2`, …",
                           "write `None`, or one row per gap"))
    if note.deliver not in fmt.DELIVER:
        found.append(_find("fail", "ts-tri-form", path, "the Route section has no `Deliver: code` or `Deliver: docs`",
                           "state what the run delivers"))
    found += [_find("fail", "ts-tri-form", place, message, fix) for place, message, fix in fmt.intent_problems(note)]
    rows, limit = len(routing.gap_item_texts(text)), reading_limit()
    if rows > limit:
        found.append(_find("fail", "ts-tri-form", path,
                           f"the note lists {rows} rows to read and the reading step takes {limit}",
                           "merge rows that one reading of the same place answers into one row with one number; mark "
                           "a row already answered as covered with its place (a covered row still counts); never drop "
                           "an open question"))
    if not any(f.status == "fail" for f in found):
        found.append(_ok("ts-tri-form", path))

    # An open question that blocks or shapes the change is answered before the plan, so it keeps the run out of
    # `plan` as a gap does.
    settled = note.gaps == "none" and not note.working
    want = "plan" if settled else ("discovery-only" if note.deliver == "docs" else "discovery")
    route, gaps = _value(ctx, "route"), _value(ctx, "gaps")
    bad = []
    if note.route not in fmt.ROUTES:
        bad.append(f"the note's route is `{note.route}`, not one of {', '.join(fmt.ROUTES)}")
    elif note.route == "quick":
        work = Path(ctx.workdir)
        bad += fmt.quick_problems(note, spec_exists=lambda p: (work / p).is_file(),
                                  bookkeeping=regeneration.declared_bookkeeping(work))
        if ctx.visit > 1:
            bad.append("a run that came back to triage takes `plan` or `discovery`, never `quick` again")
        bad += [f.message for f in _commands(ctx, fmt.Plan(commands=note.change_commands), "ts-tri-route")
                if note.change_commands]
    elif note.gaps and note.route != want:
        bad.append(f"the note's route is `{note.route}` but its gaps, open questions and delivery give `{want}`")
    if settled and note.deliver == "docs":
        bad.append("a docs delivery with no gap has nothing to write")
    if route is not None and route != note.route:
        bad.append(f"the route value `{route}` differs from the note's `{note.route}`")
    if gaps is not None and note.gaps and gaps != note.gaps:
        bad.append(f"the gaps value `{gaps}` differs from the note's gap list (`{note.gaps}`)")
    found += [_find("fail", "ts-tri-route", path, b, "make the route follow the gaps and the open questions")
              for b in bad] or [
        _ok("ts-tri-route", path)]
    found += _covered(ctx, note, path)
    found += _architectural(ctx, note, path)
    found += _ruleread(ctx, "triage", "ts-tri-ruleread")
    found += _owner(ctx, note, path)
    if not getattr(ctx, "preview", False):
        found.append(_committed(ctx, "ts-tri-commit"))
    return checks.result(found)


def _preview_note(ctx: Any) -> tuple[str | None, str]:
    """(text, path) of the triage note in a preview: the path the state holds, else `<task id>.triage.md` in
    `docs/tasks/`, else in the first `docs/tasks/` folder one or two levels down that holds it."""
    text, path = _read(ctx, "triage_note")
    if path != "triage_note" or text is not None:
        return text, path
    name = f"{(ctx.request or {}).get('task_id') or 'task'}.triage.md"
    own = f"docs/tasks/{name}"
    work = Path(ctx.workdir)
    if not (work / own).is_file():
        found = sorted(p for pattern in (f"*/docs/tasks/{name}", f"*/*/docs/tasks/{name}") for p in work.glob(pattern))
        if found:
            own = found[0].relative_to(work).as_posix()
    return _read_path(ctx, own), own


def _preview_report(ctx: Any) -> tuple[str | None, str]:
    """(text, path) of the code report in a preview (ts-code-previewnamed): the file `<task id>.report.md` that the
    triage note's folder holds, whether or not the state holds a report path; the note is found as `_preview_note`
    finds it (so a nested `docs/tasks/` folder serves), and None when that folder holds no report."""
    _, note = _preview_note(ctx)
    task = str((ctx.request or {}).get("task_id") or "task")
    own = (Path(note).parent / f"{task}.report.md").as_posix()
    return _read_path(ctx, own), own


def _owner(ctx: Any, note: fmt.Triage, path: str) -> list[CheckFinding]:
    """ts-tri-owner: with the conversation value `never`, `blocking` or `always`, each gap row ends with its sort and
    the `Owner decisions` section holds one complete entry for each owner-decision row and none for any other (spec
    `conversation`, CONV-B4). With no value given to the check, the note is not read for it."""
    crit = "ts-tri-owner"
    if (getattr(ctx, "settings", None) or {}).get("conversation") not in ("never", "blocking", "always"):
        return [_find("n_a", crit, path, "the check is given no conversation value")]
    bad: list[tuple[str, str, str]] = []  # (place, message, fix)
    for gap, sort in note.sorts.items():
        if not sort:
            bad.append((gap, f"gap row {gap} ends neither `Findable` nor `Owner decision`",
                        f"end row {gap} with `Findable` or `Owner decision`"))
    if not note.owner_section:
        bad.append((fmt.OWNER_HEADING, f"the section `## {fmt.OWNER_HEADING}` is missing",
                    f"add `## {fmt.OWNER_HEADING}` between Gaps and Route, with an entry for each owner decision or `None`"))
    else:
        entered = {e.gap for e in note.owners}
        for gap, sort in note.sorts.items():
            if sort == "owner decision" and gap not in entered:
                bad.append((gap, f"row {gap} goes to the owner but `{fmt.OWNER_HEADING}` has no entry for it",
                            f"add `- {gap}: <question>` with its options, default and cost"))
        low, high = fmt.OWNER_OPTIONS
        for e in note.owners:
            gap, fix = e.gap, f"complete the entry for {e.gap}"
            if e.gap not in note.sorts:
                bad.append((gap, f"entry {gap} answers no row", f"drop the entry or add the row {gap}"))
                continue
            if note.sorts[e.gap] == "findable":
                bad.append((gap, f"entry {gap} is for a row that does not go to the owner", "drop the entry"))
                continue
            n = len(e.options)
            if not e.question:
                bad.append((gap, f"entry {gap} has no question", fix))
            if not low <= n <= high:
                bad.append((gap, f"entry {gap} has {n} option{'s' if n != 1 else ''}, not two to four",
                            f"give {gap} two to four options under `Options:`"))
            if not e.default:
                bad.append((gap, f"entry {gap} has no default", f"add `Default:` with the label of one option of {gap}"))
            elif n and not e.default_text:
                bad.append((gap, f"the default of entry {gap} (`{e.default}`) is not one of its options",
                            f"name the label of one option of {gap}"))
            if not e.cost:
                bad.append((gap, f"entry {gap} has no cost", "add `If wrong:` with what a wrong default costs"))
    if bad:
        return [_find("fail", crit, place, message, fix) for place, message, fix in bad]
    return [_ok(crit, path)]


def _covered(ctx: Any, note: fmt.Triage, path: str) -> list[CheckFinding]:
    """ts-tri-covered: each `Covered by <behaviour id> and <criterion id>` names two ids that one spec defines
    once each, the criterion naming the behaviour; a `covered` value says `yes` exactly when every gap row is
    covered and there is at least one."""
    crit, fix = "ts-tri-covered", "cite a behaviour and a criterion that one spec defines, or drop the mark"
    bad: list[tuple[str, str]] = []
    if note.covered_claimed != note.covered_rows:
        bad.append((path, "a gap row says `Covered by` without a behaviour id and a criterion id"))
    index = _spec_index(ctx, _walk(ctx)) if note.covered else {}
    for behaviour, criterion in note.covered:
        place, where = f"{behaviour} and {criterion}", {i: index.get(i, []) for i in (behaviour, criterion)}
        wrong = next((f"`{i}` is defined {len(w)} times in the specs, not once" for i, w in where.items()
                      if len(w) != 1), None)
        if wrong is None and where[behaviour][0] != where[criterion][0]:
            wrong = f"`{behaviour}` and `{criterion}` are defined in two different specs"
        if wrong is None:
            spec = fmt.parse_spec(_read_path(ctx, where[behaviour][0]) or "")
            if not spec.legacy and behaviour not in getattr(spec.criteria.get(criterion), "proves", []):
                wrong = f"`{criterion}` does not name `{behaviour}`"
        if wrong is not None:
            bad.append((place, wrong))
    value = _value(ctx, "covered")
    if value is not None:
        every = note.gap_rows > 0 and note.covered_rows == note.gap_rows and not note.working
        if value != ("yes" if every else "no"):
            bad.append((path, f"the covered value `{value}` differs from the note ({note.covered_rows} of "
                              f"{note.gap_rows} gap rows say `Covered by`, {len(note.working)} open question(s) "
                              "block or shape the change)"))
    if bad:
        return [_find("fail", crit, place, message, fix) for place, message in bad]
    if note.covered or value is not None:
        return [_ok(crit, path)]
    return [_find("n_a", crit, path, "no gap row says `Covered by`")]


CRITERION_NUMBERS = re.compile(r"criteri(?:on|a)\s+(\d+(?:\s*(?:,|and)\s*\d+)*)", re.I)


def _architectural(ctx: Any, note: fmt.Triage, path: str) -> list[CheckFinding]:
    """ts-tri-architectural, ts-tri-conflict: on a repository with a marked spec the note lists the architectural
    behaviours the task touches, each list item in the row form and each id one a marked spec defines, or says
    `None`; each `conflicts` row names criteria of the note and is paired with a gap row sorted `Owner decision` that
    cites its id and each of those numbers."""
    listing, pairing = "ts-tri-architectural", "ts-tri-conflict"
    pairs = [(p, _read_path(ctx, p) or "") for p in _walk(ctx) if p.endswith(".spec.md")]
    ids = fmt.architectural_ids(pairs)
    if not ids:
        return [_find("n_a", listing, path, "no spec of the repository is marked architectural"),
                _find("n_a", pairing, path, "no spec of the repository is marked architectural")]
    mark = (f"a spec is marked by the exact line `{fmt.ARCH_MARK}` as the first non-blank line after its title, "
            "and a retired or moved id is not one")
    form = "`- <id>: meets|conflicts[ criterion <n>[, <n>]]. <why>`"
    bad: list[tuple[str, str, str]] = []
    if not note.arch_section:
        bad.append((fmt.ARCH_SECTION, f"the section `## {fmt.ARCH_SECTION}` is missing; a spec of the repository is marked",
                    f"add `## {fmt.ARCH_SECTION}` after `## Existing documents` with a row for each behaviour the task "
                    "touches, or `None`"))
    elif not note.arch_rows and not note.arch_unread and not note.arch_none:
        bad.append((fmt.ARCH_SECTION, f"the section `## {fmt.ARCH_SECTION}` holds neither a row nor `None`",
                    f"write one row {form} for each behaviour the task touches, or the single word `None`"))
    for line in note.arch_unread:
        bad.append((fmt.ARCH_SECTION, f"a row of `## {fmt.ARCH_SECTION}` is not in the form {form}: `{line[:80]}`",
                    "write the id, a colon, `meets` or `conflicts criterion <n>`, a full stop and one line of why"))
    for row in note.arch_rows:
        if row.id not in ids:
            bad.append((row.id, f"`{row.id}` is no behaviour of a marked spec; {mark}",
                        f"name a behaviour of a marked spec ({', '.join(sorted(ids)[:6])}) or drop the row"))
    found = [_find("fail", listing, place, message, fix) for place, message, fix in bad]
    problems: list[tuple[str, str, str]] = []
    conflicts = [r for r in note.arch_rows if r.word == "conflicts"]
    for row in conflicts:
        missing = [n for n in row.criteria if n not in note.criteria]
        if not row.criteria:
            problems.append((row.id, f"the `conflicts` row of `{row.id}` names no criterion by its number",
                             "write `conflicts criterion <n>` with the number of each criterion that conflicts"))
        elif missing:
            problems.append((row.id, f"the `conflicts` row of `{row.id}` names criterion {missing[0]}, which the "
                             "note does not have", "name a criterion number of the note"))
        token = re.compile(rf"(?<![A-Za-z0-9-]){re.escape(row.id)}(?!\d)")
        cited: set[int] = set()
        for gap, sort in note.sorts.items():
            text = note.gap_text.get(gap, "")
            if sort == "owner decision" and token.search(text):
                for m in CRITERION_NUMBERS.finditer(text):
                    cited |= {int(n) for n in re.findall(r"\d+", m.group(1))}
        if not any(note.sorts.get(g) == "owner decision" and token.search(t) for g, t in note.gap_text.items()):
            problems.append((row.id, f"the `conflicts` row of `{row.id}` has no gap row sorted `Owner decision` "
                             "that names its id", f"add a `decision needed` gap row ending `Owner decision` that names "
                             f"`{row.id}` and the criterion number, with its entry"))
        elif row.criteria and not set(row.criteria) <= cited:
            left = sorted(set(row.criteria) - cited)
            problems.append((row.id, f"no owner decision names `{row.id}` with criterion {left[0]}",
                             "name each criterion of the row in a decision that cites the id"))
    found += [_find("fail", pairing, place, message, fix) for place, message, fix in problems]
    if not bad:
        found.append(_ok(listing, path))
    if not problems:
        found.append(_ok(pairing, path) if conflicts else _find("n_a", pairing, path, "no `conflicts` row"))
    return found


# ---------------------------------------------------------------------------------------------
# discovery


def _names(ctx: Any, criterion: str) -> list[CheckFinding]:
    found = []
    for p in _changed_docs(ctx):
        parts = Path(p).parts
        folder = next((d for d in reversed(parts[:-1]) if d in fmt.SUFFIX_BY_FOLDER), None)
        name = parts[-1]
        if folder is None or name.lower() in ("readme.md", "index.md"):
            continue
        suffix = fmt.SUFFIX_BY_FOLDER[folder]
        if not name.endswith(suffix):
            found.append(_find("fail", criterion, p, f"a document under `{folder}/` ends with `{suffix}`",
                               f"rename it to end with `{suffix}`"))
    return found or [_ok(criterion)]


def discovery_check(ctx: Any) -> Any:
    """ts-dis-form, ts-dis-budget, ts-dis-names, ts-dis-links, ts-dis-named, ts-dis-literal,
    ts-dis-wording, ts-dis-specname, ts-dis-depends, ts-dis-adrform, ts-dis-adrbody, ts-dis-adrlead, ts-dis-adrspecs,
    ts-dis-adrpair, ts-dis-adrunread, ts-dis-reading, ts-dis-uncertain, ts-dis-answered, ts-dis-ruleread, ts-dis-commit.

    In a preview (the session's own call, before it hands anything over and before the commit that follows it) the
    hand-off is read from the path the state holds, else `<task id>.handoff.md` beside the triage note (or in
    `docs/tasks/`); and the commit is left out. A statement about what the package does (its prompts, its preview)
    is no finding of this check: the package's tests prove it."""
    text, path = _preview_handoff(ctx) if ctx.preview else _read(ctx, "handoff")
    if text is None:
        return checks.result([_find("fail", "ts-dis-form", path, "the hand-off cannot be read",
                                    "write the hand-off and name its path")])
    found = [_find("fail", "ts-dis-form", path, f"hand-off section `## {h}` is missing or out of order",
                   f"add `## {h}`") for h in fmt.headings_missing(text, fmt.HANDOFF_HEADINGS) if h != READING]
    found += _spec_form(ctx, "ts-dis-form", budget_criterion="ts-dis-budget")
    found += _names(ctx, "ts-dis-names")
    found += _links(ctx, "ts-dis-links")
    specs, _ = _edited_specs(ctx)
    found = _passes_after_failures(found + _ownership(ctx, specs, "ts-dis-form", "ts-dis-depends"), "ts-dis-form")
    found += _general(ctx, specs, "ts-dis-named", "ts-dis-literal", "ts-dis-wording", sizes=True)
    found += _spec_names(ctx, specs, "ts-dis-specname")
    found += _decisions(ctx, "ts-dis-adrform", "ts-dis-adrlead", "ts-dis-adrbody")
    found += _decision_pairs(ctx, "ts-dis-adrspecs", "ts-dis-adrpair", "ts-dis-adrunread")
    found += _reading(ctx, text, path)
    found += _uncertain(ctx, text, path)
    found += _answered(ctx, text, path)
    found += _architectural_handoff(ctx, text, path)
    found += _ruleread(ctx, "discovery", "ts-dis-ruleread")
    if not ctx.preview:
        found.append(_committed(ctx, "ts-dis-commit"))
    return _result(ctx, found)


def _preview_handoff(ctx: Any) -> tuple[str | None, str]:
    """(text, path) of the hand-off in a preview: the path the state holds, else `<task id>.handoff.md` beside the
    triage note, or in `docs/tasks/` when the state holds no triage note."""
    text, path = _read(ctx, "handoff")
    if path != "handoff" or text is not None:
        return text, path
    note = checks.artifact_path(ctx, "triage_note")
    folder = str(Path(note).parent) if note else "docs/tasks"
    task = str((ctx.request or {}).get("task_id") or "task")
    own = (Path(folder) / f"{task}.handoff.md").as_posix()
    return _read_path(ctx, own), own


# The pointer line of the decision rule: one line of text that names a spec or a decision record by its path, anywhere
# in it (a run writes a sentence with a link, and the sentence goes on after the link). A heading or a table row is
# a section or a row added to the body, not a pointer line.
POINTER_LINE = re.compile(r"^(?![\s#|]).*[\w./-]+\.(?:spec|adr)\.md\b")
FIX_BODY = ("restore the base copy of the record, add at most one pointer line directly under its title that names "
            "the spec or the record by path, and write a new record that replaces it for a changed decision")


def _empty_tree(commit: str) -> str | None:
    """The id of the empty tree in the object format of the repository that holds `commit`: git names an object by the
    digest of its header and body, an empty tree is the header `tree 0` and no body, and a full commit id is 40 hex
    digits in a repository of the short object format and 64 in one of the long format. None for an id of another
    length."""
    algorithm = {40: "sha1", 64: "sha256"}.get(len(commit))
    return hashlib.new(algorithm, b"tree 0\x00").hexdigest() if algorithm else None


def _split_diff(out: str) -> dict[str, str]:
    """path -> text of each file a `git diff` from the empty tree printed: every line of a file is an added line
    under the file's own header (CMR-B1)."""
    docs: dict[str, str] = {}
    path: str | None = None
    lines: list[str] = []
    no_newline = False
    in_hunk = False

    def close() -> None:
        if path is not None:
            text = "\n".join(lines) + ("" if no_newline or not lines else "\n")
            docs[path] = text.replace("\r\n", "\n").replace("\r", "\n")  # what `read_text` gives

    for ln in out.split("\n"):
        if ln.startswith("diff --git "):
            close()
            path, lines, no_newline, in_hunk = None, [], False, False
            if ln.startswith("diff --git a/"):  # git quotes a header whose path holds a quote, a backslash or a control character: skipped
                rest = ln[len("diff --git a/"):]
                n = (len(rest) - 3) // 2
                path = rest[:n] if rest[n:n + 3] == " b/" and rest[n + 3:] == rest[:n] else None
        elif in_hunk and ln.startswith("+"):
            lines.append(ln[1:])
        elif in_hunk and ln.startswith("\\"):
            no_newline = True
        elif ln.startswith("@@"):
            in_hunk = True
    close()
    return docs


def _base_documents(ctx: Any, base: str, suffix: str) -> dict[str, str] | None:
    """path -> text of every file ending in `suffix` that the commit `base` holds, read by one `git diff` from the
    empty tree and kept on the context for the rest of the check (CMR-B1). None when the command did not run."""
    held = getattr(ctx, "_ts_base_docs", None)
    if not isinstance(held, dict):
        held = {}
        with contextlib.suppress(AttributeError):  # a context that takes no attribute asks again
            ctx._ts_base_docs = held
    key = (base, suffix)
    if key in held:
        return held[key]  # type: ignore[no-any-return]
    docs: dict[str, str] | None = None
    got = ctx.resolve("git diff HEAD")
    empty = _empty_tree(base)
    if hasattr(got, "argv") and empty:
        cmd = replace(got, argv=(
            "git", "-c", "core.quotepath=off", "diff", "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames",
            "--text", "--src-prefix=a/", "--dst-prefix=b/", empty, base, "--", f"*{suffix}"))
        run = _run_read(ctx, cmd, base)
        if not run.not_started and run.exit_code == 0:
            try:
                docs = _split_diff(Path(run.output_path).read_bytes().decode("utf-8", errors="replace"))
            except OSError:
                docs = None
    held[key] = docs
    return docs


def _accepted_records(ctx: Any, records: list[str]) -> dict[str, str]:
    """path -> base copy, for each of `records` that the run's base commit holds and that no other record of that
    commit replaces (decision rule: what makes a record accepted). A record replaces only the record a link target
    or code span names directly after `replaces` or `supersedes` in its `Context`; two records whose pointer lines
    name each other stand beside each other and replace neither. Empty with no base commit or when the base's
    records cannot be listed."""
    base = routing.own_base(ctx.git)
    if not base:
        return {}
    others = _base_documents(ctx, base, ".adr.md")
    if not others:
        return {}
    held = {p: others[p] for p in records if p in others}
    if not held:
        return {}
    known = set(others) | set(held)
    pointed = {p: _pointer_targets(p, t, known) for p, t in {**others, **held}.items()}
    replaced_by: dict[str, set[str]] = {}
    for p, t in {**others, **held}.items():
        for target in _replaced_targets(p, t, known):
            if target != p and not (p in pointed.get(target, set()) and target in pointed.get(p, set())):
                replaced_by.setdefault(target, set()).add(p)
    return {path: text for path, text in held.items() if path not in replaced_by}


_PATH_IN_LINE = re.compile(r"[\w./-]+\.adr\.md(?:#[\w.-]*)?")
# `replaces` or `supersedes`, then a link (its target plain or in angle brackets) or a code span, with nothing between
# but spaces and, if written, `the record` or `the decision record`. The verb after `neither`, `nor` or `never` says
# that the record does not replace: the first group then holds that word and the match is not a replacement. No other
# word of the sentence is read.
_AFTER_REPLACES = re.compile(
    r"(?:\b(neither|nor|never)\s+)?\b(?:replaces|supersedes)\s+(?:the\s+(?:decision\s+)?record\s+)?"
    r"(?:\[[^\]]*\]\(\s*<?([^)\s>]*)>?[^)]*\)|`([^`]+)`)", re.I)


def _resolve_record(owner: str, target: str, known: set[str]) -> str | None:
    """The record of `known` that `target` names, from the repository root or relative to `owner`'s folder; an
    anchor after `#` is cut off."""
    target = target.split("#", 1)[0].strip()
    if not target.endswith(".adr.md"):
        return None
    for cand in (posixpath.normpath(target), posixpath.normpath(posixpath.join(posixpath.dirname(owner), target))):
        if cand in known:
            return cand
    return None


def _pointer_targets(path: str, text: str, known: set[str]) -> set[str]:
    """The records named by the pointer lines of a record: the pointer lines directly under its title, each set
    apart by blank lines."""
    lines = text.split("\n")
    title = next((i for i, ln in enumerate(lines) if ln.startswith("# ")), None)
    out: set[str] = set()
    if title is None:
        return out
    for ln in lines[title + 1:]:
        if not ln.strip():
            continue
        if not POINTER_LINE.match(ln):
            break
        for m in _PATH_IN_LINE.finditer(ln):
            if (r := _resolve_record(path, m.group(0), known)) is not None:
                out.add(r)
    return out


def _replaced_targets(path: str, text: str, known: set[str]) -> set[str]:
    """The records a record replaces: the link target or code span that follows `replaces` or `supersedes` in its
    `Context` (`_AFTER_REPLACES`), unless the verb follows `neither`, `nor` or `never`."""
    out: set[str] = set()
    for ln in _context_lines(text):
        for m in _AFTER_REPLACES.finditer(ln):
            if m.group(1):
                continue
            if (r := _resolve_record(path, m.group(2) or m.group(3) or "", known)) is not None:
                out.add(r)
    return out


def _context_lines(text: str) -> list[str]:
    """The lines of the `Context` section of a record, with the section's whole text joined to each so that a
    sentence over several lines is read together."""
    body = " ".join(fmt.sections(text).get("Context", []))
    return [body] if body.strip() else []


def _body_edit(base: str, text: str) -> int:
    """0 when `text` is the base copy or the base copy with one pointer line added directly under the title or
    directly under a pointer line the record already holds (set apart by blank lines); else the 1-based line of the
    first difference."""
    if base == text:
        return 0
    old, new = base.split("\n"), text.split("\n")
    title = next((i for i, ln in enumerate(old) if ln.startswith("# ")), None)
    first = next((i + 1 for i, (a, b) in enumerate(zip(old, new)) if a != b), min(len(old), len(new)) + 1)
    if title is None or new[:title + 1] != old[:title + 1]:
        return first
    for k in range(title + 2, len(new) - 1):
        if not new[k - 1].strip() and POINTER_LINE.match(new[k]) and not new[k + 1].strip():
            # blank lines at the place of the added line carry no meaning: compare what stays on each side of it
            left, right = new[:k], new[k + 1:]
            while left and not left[-1].strip():
                left.pop()
            while right and not right[0].strip():
                right.pop(0)
            rest = old[len(left):]
            while rest and not rest[0].strip():
                rest.pop(0)
            if old[:len(left)] == left and rest == right:
                return 0
        if new[k].strip() and not POINTER_LINE.match(new[k]):
            break  # only the head block (pointer lines set apart by blank lines) may take the added line
    return first


def _decisions(ctx: Any, form_id: str, lead_id: str, body_id: str) -> list[CheckFinding]:
    """The decision rule's form on every decision record the run created or changed (`form_id`, failures) and its
    leads for the judge (`lead_id`): a record over about 10 KB, a `Revisit when` that names nothing observable. A
    record the run's base commit holds as accepted is read by `body_id` alone: unchanged, or with one pointer line
    directly under its title or under a pointer line it holds, and any other change fails, its removal included. Records the run did not touch are
    not read."""
    records = [p for p in _changed_docs(ctx) if p.endswith(".adr.md")]
    texts: list[tuple[str, str]] = []
    for p in records:
        t = _read_path(ctx, p)
        if t is not None:
            texts.append((p, t))
    accepted = _accepted_records(ctx, records) if records else {}
    have = {p for p, _ in texts}
    # A record the workspace no longer holds (removed, or renamed: its old path) is the largest edit of its body.
    body: list[CheckFinding] = [
        _find("fail", body_id, p, f"`{p}` is an accepted record and its body is not edited: the run removed or "
              "renamed it", FIX_BODY) for p in records if p not in have and p in accepted]
    form: list[CheckFinding] = []
    leads: list[CheckFinding] = []
    sizes: list[CheckFinding] = []
    read = 0
    for path, text in texts:
        if path in accepted:
            line = _body_edit(accepted[path], text)
            if line:
                body.append(_find("fail", body_id, f"{path}:{line}",
                                  f"`{path}` is an accepted record and its body is not edited: it changed beyond "
                                  "one pointer line under its title", FIX_BODY))
            continue
        read += 1
        fails, said = fmt.decision_problems(text)
        form += [_find("fail", form_id, f"{path}:{n}", msg, fix) for n, msg, fix in fails[:LITERAL_MAX]]
        leads += [_find("maybe", lead_id, f"{path}:{n}", msg, fix) for n, msg, fix in said[:LITERAL_MAX]]
        size = len(text.encode("utf-8"))
        if size <= fmt.DECISION_CAP_BYTES:  # an over-size record's size is the lead `decision_problems` gave
            sizes.append(_find("pass", lead_id, path, fmt.size_line(size, "bytes", fmt.DECISION_CAP_BYTES)))
    out: list[CheckFinding] = []
    out += (body or [_ok(body_id)]) if accepted else [
        _find("n_a", body_id, message="the step changed no decision record the base commit holds as accepted")]
    if read:
        out += (form or [_ok(form_id)]) + leads + sizes
    else:
        out += [_find("n_a", c, message="the step created or changed no decision record") for c in (form_id, lead_id)]
    return out


_LINK_TARGET = re.compile(r"\]\(\s*<?([^)\s>]+)")
_CODE_SPAN = re.compile(r"`([^`\n]+)`")
# The engine clips a finding's place, message and fix at 200 characters each, and a record's path can be over 100. So
# each field holds one path at most, the path comes first, and the words after it are few: nothing a reader needs
# stands behind a path where the clip would take it.
SPECS_STILL = "is replaced and this spec still names it"
SPECS_BASE = "is replaced: this spec named it on the base and now names neither record"
FIX_SPECS = "replaces it: state its decision and name it, not the replaced record"
PAIR_SAYS = "is named by this record or names it, with no pointer line each way"
PAIR_HARM = "two records that may disagree, each read without the other"
FIX_PAIR = (f"{PAIR_HARM}: add a pointer line under the title of each that names the other by path, or replace one "
            "whole with the other")


def _workspace_docs(ctx: Any) -> tuple[list[str], list[str]]:
    """(decision records, specs) of the workspace: every `.adr.md` and `.spec.md` file, with the changed ones that
    sit in a folder the walk skips."""
    files = _walk(ctx)
    for p in _changed_docs(ctx):
        if p not in files and (Path(ctx.workdir) / p).is_file():
            files.append(p)
    return ([p for p in files if p.endswith(".adr.md")], [p for p in files if p.endswith(".spec.md")])


def _named_records(path: str, text: str, known: set[str], plain: bool = False) -> set[str]:
    """The records of `known` that a document names by path: a link target or a code span, and, when `plain`, any
    path written in a pointer line (`_pointer_targets`). The link's text is not read."""
    out: set[str] = set()
    for pattern in (_LINK_TARGET, _CODE_SPAN):
        for m in pattern.finditer(text):
            if (r := _resolve_record(path, m.group(1), known)) is not None:
                out.add(r)
    if plain:
        out |= _pointer_targets(path, text, known)
    out.discard(path)
    return out


def _decision_pairs(ctx: Any, specs_id: str, pair_id: str, unread_id: str) -> list[CheckFinding]:
    """The checks over every decision record and spec of the workspace. `specs_id`: a record the run wrote that
    replaces another record (its base copy, if it has one, did not already replace that record) is not named by any
    spec, and a spec that named the replaced record on the base commit
    names the replacing one. `pair_id` (leads): each pair of records, neither replaced by another record, in which one
    names the other and the two do not stand beside each other, when the run bears on the pair: it added or changed
    one of the two records, or a spec it added or changed names one of them. A pair among records the run left
    alone is not reported in that run. `unread_id` (leads): a record that cannot be read, which is in no pair."""
    records, specs = _workspace_docs(ctx)
    if not records:
        why = "the workspace holds no decision record"
        return [_find("n_a", c, message=why) for c in (specs_id, pair_id, unread_id)]
    known = set(records)
    # The engine decodes with replacement, so a record that is not text shows as U+FFFD or NUL.
    texts = {p: t for p in records if (t := _read_path(ctx, p)) is not None and "�" not in t and "\0" not in t}
    unread = [p for p in records if p not in texts]
    pointed = {p: _pointer_targets(p, t, known) for p, t in texts.items()}
    replaced_by: dict[str, set[str]] = {}
    for p, t in texts.items():
        for target in _replaced_targets(p, t, known):
            if target != p and not (p in pointed.get(target, set()) and target in pointed.get(p, set())):
                replaced_by.setdefault(target, set()).add(p)
    out: list[CheckFinding] = []
    # the spec side
    base = routing.own_base(ctx.git)
    changed = set(_changed_docs(ctx))
    wrote = {p for p in changed if p.endswith(".adr.md")}

    base_records = (_base_documents(ctx, base, ".adr.md") or {}) if base and wrote else {}

    def _already(new: str, old: str) -> bool:
        """Whether the base copy of `new` already replaced `old`: the run then wrote no replacement of it."""
        held = base_records.get(new) if base else None
        return held is not None and old in _replaced_targets(new, held, known)

    replacements = sorted((new, old) for old, news in replaced_by.items() for new in news
                          if new in wrote and (not base or old in base_records) and not _already(new, old))
    if not replacements:
        out.append(_find("n_a", specs_id, message="the run wrote no decision record that replaces another record"))
    else:
        spec_texts = {s: _read_path(ctx, s) or "" for s in specs}
        now = {s: _named_records(s, t, known) for s, t in spec_texts.items()}
        before: dict[str, set[str]] = {}
        if base:
            base_specs = _base_documents(ctx, base, ".spec.md") or {}
            for s in specs:
                if s in base_specs:
                    before[s] = _named_records(s, base_specs[s], known)
        for new, old in replacements:
            for s in specs:
                if old in now[s]:
                    why = SPECS_STILL
                elif old in before.get(s, set()) and new not in now[s]:
                    why = SPECS_BASE
                else:
                    continue
                out.append(_find("fail", specs_id, s, f"`{old}` {why}", f"`{new}` {FIX_SPECS}"))
        out += [] if any(f.criterion == specs_id for f in out) else [_ok(specs_id)]
    # the pair check
    names = {p: _named_records(p, t, known, plain=True) for p, t in texts.items()}
    pairs: set[tuple[str, str]] = set()
    for a, named in names.items():
        for b in named:
            if b in texts and a not in replaced_by and b not in replaced_by and b != a \
                    and not (b in pointed[a] and a in pointed[b]):
                pairs.add((min(a, b), max(a, b)))
    # What the run bears on: the records it wrote and the records a spec it wrote names. The run's own notes (the
    # hand-off lists what the plan will read) are not counted, or every record read would bring its pairs in.
    touched = wrote & known
    for s in specs:
        if s in changed and (t := _read_path(ctx, s)) is not None:
            touched |= _named_records(s, t, known)
    if not touched:
        out.append(_find("n_a", pair_id, message="the run added or changed no decision record, and no spec it added "
                         "or changed names one"))
    else:
        leads = [_find("maybe", pair_id, a, f"`{b}` {PAIR_SAYS}", FIX_PAIR) for a, b in sorted(pairs)
                 if a in touched or b in touched]
        out += leads or [_ok(pair_id)]
    out += [_find("maybe", unread_id, p, f"`{p}` is not read: the check cannot read it as text, so it is in no pair",
                  "make the record readable text") for p in unread] or [_ok(unread_id)]
    return out


CLOSED_HEADING = "Uncertainties closed"
# How a row of `Uncertainties closed` ends its question: what was found, the owner's answer, or an assumption taken.
CLOSED_ROW = re.compile(r"\b(Answered|Owner|Assumed)\b\s*:", re.I)


def _uncertain(ctx: Any, text: str, path: str) -> list[CheckFinding]:
    """ts-dis-uncertain: every open question of the triage note that blocks or shapes the change has one line under
    the hand-off's `Uncertainties closed` that names its id and says how it ended: `Answered:` with where it was
    read, `Owner:` with the answer, or `Assumed:` with the assumption taken and `If wrong:`."""
    crit = "ts-dis-uncertain"
    note_text, note_path = _read(ctx, "triage_note")
    working = fmt.parse_triage(note_text or "").working
    if not working:
        return [_find("n_a", crit, path, "the triage note has no open question that blocks or shapes the change")]
    lines = {k.lower(): v for k, v in fmt.sections(text).items()}.get(CLOSED_HEADING.lower())
    if lines is None:
        return [_find("fail", crit, path, f"hand-off section `## {CLOSED_HEADING}` is missing",
                      f"add `## {CLOSED_HEADING}` with one line for each of {', '.join(u.id for u in working)}")]
    found: list[CheckFinding] = []
    for u in working:
        mine = [ln for ln in lines if re.search(rf"(?<![\w-]){u.id}(?![\w-])", ln)]
        if not mine:
            found.append(_find("fail", crit, u.id, f"`## {CLOSED_HEADING}` has no line for {u.id}",
                               f"add `- {u.id}: Answered: …`, `Owner: …` or `Assumed: …`"))
            continue
        end = CLOSED_ROW.search(mine[0])
        if end is None:
            found.append(_find("fail", crit, u.id, f"the line for {u.id} says neither `Answered:`, `Owner:` nor "
                               "`Assumed:`", "say how the question ended"))
        elif end.group(1).lower() == "assumed" and not fmt.IF_WRONG.search(mine[0]):
            found.append(_find("fail", crit, u.id, f"the assumption taken for {u.id} does not say what it costs if it "
                               "is wrong", "end the line with `If wrong: <what it costs>`"))
    return found or [_ok(crit, path)]


ASSUMED_LINE = re.compile(r"\bAssumed\s*:|\bdefault\s+taken\b", re.I)
ANSWERED_OPTION = re.compile(r"\b(?:answered\b\s*:?|owner\s*:)\s*[`'\"(]?([A-Za-z0-9]+)\b(?=\s*(?:$|[`'\").,;:(—–-]))", re.I)
LINE_LEAD = re.compile(r":|\bdefault\s+taken\b|\banswered\b", re.I)


def _line_is_about(line: str, name: str) -> bool:
    """Whether the line is about the question `name`: the question ids stand in its lead, the words before its first
    colon or its `default taken` or `answered`; a line with no id there is about every id it holds. A line that
    leads with one question and only mentions another (`G3: default taken a, as G2 settles`) is about the first."""
    pattern = rf"(?<![\w-]){re.escape(name)}(?![\w-])"
    lead = LINE_LEAD.split(line, maxsplit=1)[0]
    return bool(re.search(pattern, lead if re.search(r"(?<![\w-])[A-Za-z]\d+(?![\w-])", lead) else line, re.I))


def _answered(ctx: Any, text: str, path: str) -> list[CheckFinding]:
    """ts-dis-answered: a line under `Decisions` or `Uncertainties closed` that says `Assumed:` or `default taken` for a
    question the owner answered, or `answered <option>` or `Owner: <option>` with an option other than the owner's, fails and names the
    question. The answers are read from the file the artifact `answers` names, by its path (it lies under the state
    root, outside the workspace); a name under `defaulted` is no answer. With no answers there is nothing to compare."""
    crit = "ts-dis-answered"
    where = checks.artifact_path(ctx, "answers")
    if where is None:
        return [_find("n_a", crit, path, "the run made no pause, so no question has an answer of the owner")]
    answers = summary._answers(ctx)
    if answers is None:
        return [_find("n_a", crit, where, f"the answers file `{where}` is missing, unreadable or malformed, so "
                      "nothing is compared")]
    note_text, _ = _read(ctx, "triage_note")
    entries = {e.gap.lower(): e for e in fmt.parse_triage(note_text or "").owners}
    low = {k.lower(): v for k, v in fmt.sections(text).items()}
    lines = [ln for h in ("decisions", CLOSED_HEADING.lower()) for ln in low.get(h, [])]
    found: list[CheckFinding] = []
    for name, value in answers.items():
        qid = name.upper()
        mine = [ln for ln in lines if _line_is_about(ln, name)]
        entry = entries.get(name.lower())
        labels = {lab.lower() for lab, _ in entry.options if lab} if entry else set()
        chosen = str(value).strip().lower()
        for ln in mine:
            if ASSUMED_LINE.search(ln):
                why = "says `Assumed:` or `default taken`"
            else:
                bad = [m.group(1) for m in ANSWERED_OPTION.finditer(ln)
                       if m.group(1).lower() in labels and chosen in labels and m.group(1).lower() != chosen]
                if not bad:
                    continue
                why = f"says `answered {bad[0]}`"
            found.append(_find("fail", crit, qid, f"the owner answered {qid} and the hand-off line for it {why} "
                               f"(`{ln.strip()[:120]}`)", f"say that {qid} was answered with the owner's answer"))
            break
    return found or [_ok(crit, path)]


def _architectural_handoff(ctx: Any, text: str, path: str) -> list[CheckFinding]:
    """ts-dis-architectural, ts-dis-conflict: each behaviour the triage note lists has one line under the hand-off's
    `Architectural behaviours` with the state `met`, `changed` or `kept`; a `conflicts` row is never `met`, and a
    `kept` row leaves every spec, record and research note unchanged."""
    listing, closing = "ts-dis-architectural", "ts-dis-conflict"
    note_text, _ = _read(ctx, "triage_note")
    rows = fmt.parse_triage(note_text or "").arch_rows
    if not rows:
        why = "the triage note lists no architectural behaviour"
        return [_find("n_a", listing, path, why), _find("n_a", closing, path, why)]
    states = fmt.parse_architectural_handoff(text)
    section = fmt.ARCH_SECTION
    found: list[CheckFinding] = []
    ids = list(dict.fromkeys(r.id for r in rows))
    if not any(h.lower() == section.lower() for h in fmt.sections(text)):
        found.append(_find("fail", listing, path, f"hand-off section `## {section}` is missing; the note lists "
                           f"{', '.join(ids)}", f"add `## {section}` after `## Decisions` with one line for each id"))
    else:
        for bid in ids:
            if bid not in states:
                found.append(_find("fail", listing, bid, f"`## {section}` has no line for {bid}",
                                   f"add `- {bid}: met|changed|kept. <why>`"))
            elif states[bid] not in fmt.ARCH_STATES:
                found.append(_find("fail", listing, bid, f"the line for {bid} says `{states[bid]}`, not `met`, "
                                   "`changed` or `kept`", "write one of the three states"))
    changed = [p for p in _changed_docs(ctx) if p.endswith((".spec.md", ".adr.md", ".rsrch.md"))]
    problems: list[CheckFinding] = []
    for row in rows:
        if row.word != "conflicts":
            continue
        state = states.get(row.id)
        if state == "met":
            problems.append(_find("fail", closing, row.id, f"the row of `{row.id}` says `conflicts` and its hand-off "
                                  "line says `met`", "write `changed` or `kept`"))
        elif state == "kept" and changed:
            problems.append(_find("fail", closing, changed[0], f"`{row.id}` is `kept` and the step changed "
                                  f"`{changed[0]}`", "write no spec, record or research note when keeping"))
    found += problems
    if not any(f.criterion == listing for f in found):
        found.append(_ok(listing, path))
    if not problems:
        found.append(_ok(closing, path) if any(r.word == "conflicts" for r in rows)
                     else _find("n_a", closing, path, "no `conflicts` row"))
    return found


# The spec rule's `General rules, not cases`: words that narrate a change, and an issue reference. Leads for the
# judge (ts-dis-literal, a warning), never a failure: a rule may say "instead of" or name a ticket field on purpose.
CHANGE_WORDS = re.compile(r"\b(no longer|any ?more|known limit|this change|used to|"
                          r"as before|is now|are now)\b", re.I)
ISSUE_REF = re.compile(r"(?<![\w&/#])#\d+\b")
LITERAL_MAX = 8


def _packages(ctx: Any) -> list[tuple[str, list[str]]]:
    """(package folder, the names it goes by) for each workflow package of the repository: a folder holding a
    `tempergraph.json`, at the top or one folder down. The names are its folder name and its workflow name."""
    root = Path(ctx.workdir)
    out: list[tuple[str, list[str]]] = []
    for manifest in sorted([*root.glob("*/tempergraph.json"), *root.glob("*/*/tempergraph.json")]):
        folder = manifest.parent.relative_to(root).as_posix()
        names = {manifest.parent.name}
        try:
            name = json.loads(manifest.read_text(encoding="utf-8")).get("name")
        except (OSError, ValueError, AttributeError):
            name = None
        if isinstance(name, str) and len(name) >= 3:
            names.add(name)
        out.append((folder, sorted(names, key=len, reverse=True)))
    return out


def _untracked(ctx: Any, path: str, reuse: bool = False) -> bool:
    """True for a file the session created and git does not track yet: the workspace holds it and no commit does.
    Git is asked once for a check, for every untracked file, and the command carries no path: a path with a space or
    another character a shell reads is compared as text."""
    return path in _untracked_paths(ctx, reuse) and _read_path(ctx, path) is not None


def _untracked_paths(ctx: Any, reuse: bool = False) -> frozenset[str]:
    held = getattr(ctx, "_ts_untracked", None)
    if isinstance(held, frozenset):
        return held
    paths: frozenset[str] = frozenset()
    run = ctx.run("git status --porcelain --untracked-files=all -z", reuse=reuse)
    if not run.not_started and run.exit_code == 0:
        try:
            out = Path(run.output_path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            out = ""
        paths = frozenset(e[3:] for e in out.split("\0") if e.startswith("?? "))
    with contextlib.suppress(AttributeError):  # a context that takes no attribute asks again
        ctx._ts_untracked = paths
    return paths


def _tracked_paths(ctx: Any) -> tuple[str, ...]:
    """Every path `git ls-files` lists in the workspace, sorted; asked once for a check, empty when the run fails."""
    held = getattr(ctx, "_ts_tracked", None)
    if isinstance(held, tuple):
        return held
    paths: tuple[str, ...] = ()
    run = ctx.run("git ls-files -z")
    if not run.not_started and run.exit_code == 0:
        try:
            out = Path(run.output_path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            out = ""
        paths = tuple(sorted(p for p in out.split("\0") if p))
    with contextlib.suppress(AttributeError):
        ctx._ts_tracked = paths
    return paths


def _added_lines(ctx: Any, path: str, reuse: bool = False) -> list[tuple[int, str]]:
    """(line number, text) of the lines the run added to a spec; every line when there is no base to compare.
    With `reuse` the diff is asked for with reuse, so a second gate run on the same tree starts nothing (CHK-B13)."""
    held = getattr(ctx, "_ts_added", None) if reuse else None
    if isinstance(held, dict) and path in held:
        return list(held[path])  # one diff of the file for the check, so the gate's own runs hold no repeated command
    got_lines = _added_lines_read(ctx, path, reuse)
    if reuse:
        if not isinstance(held, dict):
            held = {}
            with contextlib.suppress(AttributeError):
                ctx._ts_added = held
        held[path] = got_lines
    return list(got_lines)


def _added_lines_read(ctx: Any, path: str, reuse: bool) -> list[tuple[int, str]]:
    base = getattr(ctx.git, "base", None) if ctx.git is not None else None
    if base and not _untracked(ctx, path, reuse):
        got = ctx.resolve("git diff --unified=0 HEAD")  # the path is one argument, whatever it holds
        run = ctx.run(replace(got, argv=("git", "diff", "--unified=0", base, "--", path))
                      if hasattr(got, "argv") else f"git diff --unified=0 {base} -- {path}", reuse=reuse)
        if not run.not_started and run.exit_code == 0:
            try:
                diff = Path(run.output_path).read_text(encoding="utf-8", errors="replace")
            except OSError:
                diff = None
            if diff is not None:
                out: list[tuple[int, str]] = []
                line = 0
                for ln in diff.splitlines():
                    hunk = re.match(r"@@ -\S+ \+(\d+)", ln)
                    if hunk:
                        line = int(hunk.group(1))
                    elif ln.startswith("+") and not ln.startswith("+++"):
                        out.append((line, ln[1:]))
                        line += 1
                return out
    return list(enumerate((_read_path(ctx, path) or "").splitlines(), start=1))


def _general(ctx: Any, specs: list[str], named_id: str, literal_id: str, wording_id: str,
             sizes: bool = False) -> list[CheckFinding]:
    """The spec rule's `General rules, not cases` and the wording of a behaviour, on the lines a step added to
    `specs`. `named_id`: no line names a workflow package or its workflow outside that package (a failure).
    `literal_id`: lines that narrate a change or cite an issue or the task (leads). `wording_id`: a behaviour sentence
    over the length limit, a word two readers could measure differently, a placeholder left from drafting (leads)."""
    ids = (named_id, literal_id, wording_id)
    if not specs:
        return [_find("n_a", c, message="the step edited no spec") for c in ids]
    packages = _packages(ctx)
    task = str((ctx.request or {}).get("task_id") or "")
    task_word = re.compile(rf"(?<![\w-]){re.escape(task)}(?![\w-])") if len(task) >= 3 else None
    named: list[CheckFinding] = []
    literal: list[CheckFinding] = []
    wording: list[CheckFinding] = []
    measured: list[CheckFinding] = []
    oversize = 0  # size leads in `wording`, which `LITERAL_MAX` does not count
    for path in specs:
        denied = [n for folder, names in packages if not (path + "/").startswith(folder + "/") for n in names]
        pattern = re.compile(r"(?<![\w-])(" + "|".join(map(re.escape, denied)) + r")(?![\w])", re.I) if denied else None
        for number, text in _added_lines(ctx, path):
            hit = pattern.search(text) if pattern else None
            if hit and len(named) < LITERAL_MAX:
                named.append(_find("fail", named_id, f"{path}:{number}",
                                   f"names the workflow `{hit.group(1)}`, whose package does not hold this spec",
                                   "state the capability without the workflow: a placeholder for its units, "
                                   "its need as a general rule"))
            lead = CHANGE_WORDS.search(text) or ISSUE_REF.search(text) or (task_word.search(text) if task_word else None)
            if lead and len(literal) < LITERAL_MAX:
                literal.append(_find("maybe", literal_id, f"{path}:{number}",
                                     f"`{lead.group(0)}` may tie the line to the task or to a change",
                                     "state the rule as if it always held; keep the task's case in the task notes"))
            if sizes and fmt.BEHAVIOUR_LINE.match(text.strip()):
                count = len(text.strip())
                line = fmt.size_line(count, "characters", STATEMENT_MAX)
                if count > STATEMENT_MAX:
                    oversize += 1
                    wording.append(_find("maybe", wording_id, f"{path}:{number}", f"the behaviour sentence is {line}",
                                         "keep the event and the one result in the sentence; move detail to "
                                         "scenarios, split several results"))
                else:
                    measured.append(_find("pass", wording_id, f"{path}:{number}", f"the behaviour sentence is {line}"))
            said = _wording(text, length=not sizes)
            if said and (len(wording) - oversize) < LITERAL_MAX:
                wording.append(_find("maybe", wording_id, f"{path}:{number}", said[0], said[1]))
    return (named or [_ok(named_id)]) + (literal or [_ok(literal_id)]) + (wording + measured or [_ok(wording_id)])


# The spec rule's Behaviours: the sentence's length limit, words two readers could measure differently, and
# placeholders left from drafting. Leads for the judge, never failures.
STATEMENT_MAX = 500
VAGUE = re.compile(r"\b(fast|quickly|robust(ly)?|secure(ly)?|intuitive(ly)?|appropriate(ly)?|reasonabl[ey]|"
                   r"user-friendly|scalable|seamless(ly)?|correctly|properly|as expected)\b", re.I)
PLACEHOLDER = re.compile(r"\b(TODO|TBD|TKTK|FIXME)\b|\?\?\?|<(…|\.\.\.)>")


def _wording(text: str, length: bool = True) -> tuple[str, str] | None:
    """(message, fix) for an added spec line whose wording the spec rule warns about, or None. With `length` False
    a long sentence is no lead here: its size is a finding of its own."""
    line = text.strip()
    held = PLACEHOLDER.search(line)
    if held:
        return f"`{held.group(0)}` is a placeholder left from drafting", "write the rule, or leave it out"
    statement = fmt.BEHAVIOUR_LINE.match(line)
    if length and statement and len(line) > STATEMENT_MAX:
        return (f"the behaviour sentence has {len(line)} characters, over {STATEMENT_MAX}",
                "keep the event and the one result in the sentence; move detail to scenarios, split several results")
    if statement or line.startswith("- GIVEN"):
        vague = VAGUE.search(line)
        if vague:
            return (f"`{vague.group(0)}` can be measured two ways", "state what an observer sees, with a value")
    return None


# The spec rule's `Naming a spec`: a new spec's file name and title name its capability, never the task.
WORK_VERB = re.compile(r"^(?:\d+-)?(add|adds|adding|fix|fixes|support|supports|remove|update|implement|change)(?:-|$)",
                       re.I)
ISSUE_NAME = re.compile(r"(?<![a-z0-9])(?:issue-?\d+|gh-?\d+)(?![0-9])|#\d+", re.I)


def _new_files(ctx: Any, paths: list[str]) -> list[str]:
    """The paths the run created, against its base; every path when there is no base to compare."""
    base = getattr(ctx.git, "base", None) if ctx.git is not None else None
    if not base or not paths:
        return list(paths)
    run = ctx.run(f"git diff --name-only --diff-filter=A {base}")
    if run.not_started or run.exit_code != 0:
        return list(paths)
    try:
        added = set(Path(run.output_path).read_text(encoding="utf-8", errors="replace").split())
    except OSError:
        return list(paths)
    return [p for p in paths if p in added or _untracked(ctx, p)]


def _spec_names(ctx: Any, specs: list[str], criterion: str) -> list[CheckFinding]:
    """A spec the step created is named for its capability: no task id, issue number or leading work verb in its
    file name or its title."""
    new = _new_files(ctx, specs)
    if not new:
        return [_find("n_a", criterion, message="the step created no spec")]
    task = str((ctx.request or {}).get("task_id") or "")
    task_word = re.compile(rf"(?<![a-z0-9]){re.escape(task)}(?![a-z0-9])", re.I) if len(task) >= 3 else None
    found: list[CheckFinding] = []
    for path in new:
        stem = Path(path).name.removesuffix(".spec.md")
        title = next((ln[2:].strip() for ln in (_read_path(ctx, path) or "").splitlines() if ln.startswith("# ")), "")
        for where, words in (("file name", stem), ("title", title)):
            hit = (task_word.search(words) if task_word else None) or ISSUE_NAME.search(words) or (
                WORK_VERB.search(words.replace(" ", "-")) if where == "file name" else None)
            if hit:
                found.append(_find("fail", criterion, path, f"its {where} names the task, not the capability: "
                                   f"`{hit.group(0)}`", "name the spec for the capability it owns"))
    return found or [_ok(criterion)]


READING = "Reading list"
SHORT_READING_MAX = 10  # the short visit's reading limit (decision record `short-discovery-visit`); its reading list holds at most this
NOT_COVERED = re.compile(r"\bnot covered\b", re.I)


def discovery_short_check(ctx: Any) -> Any:
    """ts-dsh-form, ts-dsh-cited, ts-dsh-only, ts-dsh-settled, ts-dsh-reading, ts-dsh-ruleread,
    ts-dsh-commit.

    The short visit confirms what triage cited and designs nothing: its hand-off names every cited behaviour,
    lists no changed document, says `Not covered` for a gap the citation does not answer, and its `settled` value
    follows those lines. A settled visit's reading list is the plan's start, at most 10 files."""
    text, path = _read(ctx, "handoff")
    if text is None:
        return checks.result([_find("fail", "ts-dsh-form", path, "the hand-off cannot be read",
                                    "write the hand-off and name its path")])
    found = [_find("fail", "ts-dsh-form", path, f"hand-off section `## {h}` is missing or out of order",
                   f"add `## {h}`") for h in fmt.headings_missing(text, fmt.HANDOFF_HEADINGS) if h != READING]
    found += [] if any(f.status == "fail" for f in found) else [_ok("ts-dsh-form", path)]
    low = {k.lower(): v for k, v in fmt.sections(text).items()}
    closed = [ln for ln in low.get("gaps closed", []) if ln.strip()]
    open_lines = [ln for ln in closed if NOT_COVERED.search(ln)]
    note_text, note_path = _read(ctx, "triage_note")
    note = fmt.parse_triage(note_text or "")
    if note_text is None:
        found.append(_find("fail", "ts-dsh-cited", note_path, "the triage note cannot be read"))
    else:
        said = " ".join(closed)
        missing = [b for b, _ in note.covered if not re.search(rf"(?<![\w-]){re.escape(b)}(?![\w-])", said)]
        found += [_find("fail", "ts-dsh-cited", path, f"`## Gaps closed` does not name {b}, which triage cited",
                        "name each cited behaviour on its gap's line, or say `Not covered` and why")
                  for b in missing] or [_ok("ts-dsh-cited", path)]
    changed = [p for p in fmt.listed_paths(low.get("changed documents", [])) if p != path]
    found += [_find("fail", "ts-dsh-only", p, "the short visit lists a changed document; it writes the hand-off only",
                    "write no spec, record or note: say `Not covered` and let the full discovery write it")
              for p in changed[:6]] or [_ok("ts-dsh-only", path)]
    value = _value(ctx, "settled")
    if value is None:
        found.append(_find("n_a", "ts-dsh-settled", path, "no `settled` value to compare"))
    elif (value == "yes") == bool(open_lines):
        found.append(_find("fail", "ts-dsh-settled", "settled", f"`settled` is `{value}` but {len(open_lines)} "
                           "gap line(s) say `Not covered`", "say `yes` only when every cited behaviour answers "
                           "its gap, `no` when a line says `Not covered`"))
    else:
        found.append(_ok("ts-dsh-settled", path))
    if open_lines or value == "no":
        found.append(_find("n_a", "ts-dsh-reading", path, "the full discovery writes the reading list"))
    else:
        reading = [f if f.criterion != "ts-dis-reading" else _find(f.status, "ts-dsh-reading", f.place, f.message,
                                                                    f.fix) for f in _reading(ctx, text, path)]
        items = fmt.parse_reading_list(text)
        if len(items) > SHORT_READING_MAX:
            reading = [f for f in reading if f.status != "pass"] + [_find(
                "fail", "ts-dsh-reading", path, f"{len(items)} reading-list items, over the short visit's limit "
                f"of {SHORT_READING_MAX}", "keep the files the plan needs; a task that needs more is not short")]
        found += reading
    found += _ruleread(ctx, "discovery_short", "ts-dsh-ruleread")
    found.append(_committed(ctx, "ts-dsh-commit"))
    return _result(ctx, found)


def _reading(ctx: Any, text: str, path: str) -> list[CheckFinding]:
    """ts-dis-reading: a hand-off that goes on to a plan lists each file the plan will need, an existing file with
    the ranges or ids that matter and one line on why. A run that ends after discovery has no plan to read for."""
    crit = "ts-dis-reading"
    if _docs_only(ctx):
        return [_find("n_a", crit, path, "the run ends after discovery, so no plan reads a list")]
    if READING in fmt.headings_missing(text, fmt.HANDOFF_HEADINGS):
        return [_find("fail", crit, path, f"hand-off section `## {READING}` is missing or out of order",
                      f"add `## {READING}` with one item per file the plan will need")]
    items = fmt.parse_reading_list(text)
    if not items:
        return [_find("fail", crit, path, "the reading list has no item",
                      "list each file the plan will need as `path` (ranges or ids): why")]
    found: list[CheckFinding] = []
    for item in items:
        if _read_path(ctx, item.path) is None:
            found.append(_find("fail", crit, item.path[:80], "the reading list names a file that does not exist",
                               "name an existing file, or drop the item"))
        elif not item.locator or not item.reason:
            found.append(_find("fail", crit, item.path[:80],
                               "the item lacks " + ("the line ranges or ids" if not item.locator else "its reason"),
                               "write `path` (ranges or ids): one line on why"))
    return found or [_ok(crit, path)]


# ---------------------------------------------------------------------------------------------
# plan and expand


def _rows(ctx: Any, plan: fmt.Plan, criterion: str, rows_criterion: str | None = None) -> list[CheckFinding]:
    empty, bad = fmt.row_problems(plan)
    found = [_find("fail", rows_criterion or criterion, f"phase {p}", "the phase has no task row",
                   f"add a table `{ROW_TABLE}`") for p in empty]
    found += [_find("fail", criterion, "2. Phases", b, "put the test row first and name its criterion") for b in bad[:8]]
    return found + _removal_refusals(ctx, plan, criterion)


def _removal_refusals(ctx: Any, plan: fmt.Plan, criterion: str) -> list[CheckFinding]:
    """PRW-B3 to PRW-B5: rows for a file under `.claude/`, and removal rows whose path is unusable, is no file of the
    run's base commit (the files of the workspace when the run has no base commit) or is shared with another row.
    Every refusal is its own finding, so the limit of eight shown order problems does not cut them."""
    found = [_find("fail", criterion, "2. Phases", msg, fix) for msg, fix in fmt.removal_problems(plan)]
    base = ctx.git.base if getattr(ctx, "git", None) is not None else ""
    for r in plan.rows:
        path = r.file.replace("\\", "/")
        if r.kind != "remove" or not r.file or path.startswith("/") or ".." in path.split("/"):
            continue
        if base:
            lines = _base_object(ctx, base, path)
            if lines is None:
                state = "file"  # a failing show means no file of the base commit
                held = False
            else:
                held = not (lines and lines[0].startswith("tree "))
                state = "folder" if not held else "file"
        else:
            target = Path(ctx.workdir) / path
            held, state = target.is_file(), ("folder" if target.is_dir() else "file")
        if not held:
            what = "a folder" if state == "folder" else "no file of the run's base commit"
            found.append(_find("fail", criterion, "2. Phases", f"removal row `{r.id}` names `{r.file}`, which is {what}",
                               "name a file that the base commit holds; a folder is removed by one row for each file"))
    return found


ROW_TABLE = "| " + " | ".join(c.capitalize() for c in fmt.ROW_COLUMNS) + " |"


def _links_of(plan: fmt.Plan, criterion: str, place: str) -> list[CheckFinding]:
    fix = ("name the requirement in each row's Req cell, and either give each listed document a `docs` row or take "
           "the item out of the list when the document is not updated")
    return [_find("fail", criterion, place, b, fix) for b in fmt.link_problems(plan)[:10]] or [_ok(criterion, place)]


PLANNING_COMMIT = re.compile(r"^\w+(?:\([^)]*\))?!?:\s*(?:plan|expand) for\b")


def _base_object(ctx: Any, base: str, path: str) -> list[str] | None:
    """What `git show <base>:<path>` printed; None when the commit holds nothing there. The path is one argument of
    the command whatever it holds, so a file name with a space is read like any other."""
    got = ctx.resolve("git show HEAD")
    if not hasattr(got, "argv"):
        return None
    return _git_lines(ctx, replace(got, argv=("git", "show", f"{base}:{path}")), ref=base)


def _removed(ctx: Any, row: fmt.Row) -> bool:
    """Whether a removal row's change is made: its file is absent from the workspace and the run's base commit holds
    it. The list of changed paths names a moved file by its new path only, so the old path is read here."""
    if row.kind != "remove" or not row.file:
        return False
    path = removal.row_path(row)
    base = ctx.git.base if getattr(ctx, "git", None) is not None else ""
    target = Path(ctx.workdir) / path
    if not path or not base or target.exists() or target.is_symlink():
        return False
    lines = _base_object(ctx, base, path)
    return lines is not None and not (lines and lines[0].startswith("tree "))


FULL_COMMIT = re.compile(r"^[0-9a-f]{40}$|^[0-9a-f]{64}$")


def _keep_plan_path(ctx: Any, path: str) -> None:
    """The plan check and the expand check mark their context as one that asks for reuse of a read of a commit
    (CMR-B3); every other check asks for none."""
    with contextlib.suppress(AttributeError):  # a context that takes no attribute asks for no reuse
        ctx._ts_plan_path = path


def _reads_fixed(ctx: Any, ref: str) -> bool:
    """Whether a read at `ref` is asked with reuse: `ref` is a full commit hash, which no retry can move, the check
    marked its context (`_keep_plan_path`) and the run has a base commit to read at. Such a read is asked as a run at
    the base: the engine keys it on the command and the base commit and never reads the workspace's files, so what it
    costs does not follow the size of the repository."""
    held = getattr(ctx, "_ts_plan_path", None)
    base = ctx.git.base if getattr(ctx, "git", None) is not None else ""
    return bool(isinstance(held, str) and held and FULL_COMMIT.match(ref or "") and FULL_COMMIT.match(base or ""))


def _run_read(ctx: Any, cmd: Any, ref: str) -> Any:
    """The run of a read of a file at `ref`: with reuse, at the base, when `_reads_fixed` says so. A run at the base that
    did not start (no base checkout can be made or used here: a symbolic link that loops in the engine's `PYTHONPATH`,
    the checkout failed) says nothing of the file, and a caller reads a read that did not start as a file the commit does not
    hold; the check then reads this and every later file of a commit as it did before, by a plain run."""
    if _reads_fixed(ctx, ref):
        run = ctx.run(cmd, reuse=True, at_base=True)
        if not run.not_started:
            return run
        with contextlib.suppress(AttributeError):
            ctx._ts_plan_path = None
    return ctx.run(cmd)


def _git_lines(ctx: Any, cmd: Any, *, reuse: bool = False, ref: str = "") -> list[str] | None:
    """The lines a read-only git command printed; None when it did not start or did not exit 0. A read at `ref` is
    asked as `_run_read` says."""
    if ref:
        run = _run_read(ctx, cmd, ref)
    else:
        run = ctx.run(cmd, reuse=True) if reuse else ctx.run(cmd)
    if run.not_started or run.exit_code != 0:
        return None
    try:
        return Path(run.output_path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None


def _kept_marks(ctx: Any, plan: fmt.Plan, path: str) -> dict[str, str]:
    """KMK-B1 to KMK-B4: for each marked row of the plan, `""` when the run's history backs its mark, else the
    reason it does not. A commit of the run is one after the base commit. The marking commit of a row is the
    earliest commit that is not a plan or expand step's own in which the row's id carries the mark the plan carries;
    the mark stands when the row reads the same there and no later commit of the run changed the row's file."""
    marked = [r for r in plan.rows if r.completed]
    if not marked:
        return {}
    base = ctx.git.base if ctx.git is not None else ""
    if not base:
        return {r.id: "the run has no base commit to count its commits from, so no commit is known to have "
                      "written the mark" for r in marked}
    log = _git_lines(ctx, f"git log --format=%H%x09%s {base}..HEAD --reverse")
    if log is None:
        return {r.id: "the history of the run cannot be read" for r in marked}
    commits = [c for line in log if (c := line.split("\t", 1)[0]) and not PLANNING_COMMIT.match(
        line.split("\t", 1)[1] if "\t" in line else "")]
    out: dict[str, str] = {}
    pending = {r.id: r for r in marked}
    touched: dict[str, set[str]] = {}
    for commit in commits:
        if not pending:
            break
        lines = _git_lines(ctx, f"git show {commit}:{path}", ref=commit)
        if lines is None:
            continue
        then = {r.id: r for r in fmt.parse_plan("\n".join(lines)).rows}
        for rid in [i for i in pending if i in then and then[i].completed == pending[i].completed]:
            row = pending.pop(rid)
            if fmt.row_text(then[rid]) != fmt.row_text(row):
                out[rid] = "the row differs from the row in its marking commit"
                continue
            if commit not in touched:
                names = _git_lines(ctx, f"git diff --name-only {commit}..HEAD")
                touched[commit] = set(names) if names is not None else {row.file}
            out[rid] = "the row's file changed after its marking commit" if row.file in touched[commit] else ""
    out.update({rid: f"no commit of the run wrote the mark `{r.completed}` on this row" for rid, r in pending.items()})
    return out


HISTORY_LOG = "git log --name-only --format=%x01%H%x09%s"
STEP_COMMIT = re.compile(r"^\w+\(temperspec\)!?:\s*(\w+) for\b")


def _step_of(subject: str) -> str:
    """The step a commit's subject names (the form `commit_step` writes), `""` for a subject of another form."""
    m = STEP_COMMIT.match(subject)
    return m.group(1) if m else ""


def _history(ctx: Any) -> list[tuple[str, str, list[str]]] | None:
    """PHC-B16: the commits of `base..HEAD`, oldest first, as (hash, subject, paths); None when the history cannot be
    read."""
    base = ctx.git.base if ctx.git is not None else ""
    if not base:
        return None
    lines = _git_lines(ctx, f"{HISTORY_LOG} {base}..HEAD --reverse", reuse=True)  # a read, like the line count
    if lines is None:
        return None
    out: list[tuple[str, str, list[str]]] = []
    for line in lines:
        if line.startswith("\x01"):
            commit, _, subject = line[1:].partition("\t")
            out.append((commit, subject, []))
        elif line.strip() and out:
            out[-1][2].append(line.strip())
    return out


def _sorted_paths(ctx: Any, step: str, changed: list[str]) -> tuple[list[str], dict[str, list[str]]]:
    """PHC-B16, PHC-B17: the changed paths sorted in two. The step's entry is the newest commit of the run whose subject
    does not name `step` (the base when there is none). The first list holds, in ascending order, the paths changed
    since the entry; the second maps each other path to the steps of the commits that changed it, in commit order (a
    commit naming no step adds none). When the history or the diff cannot be read the first list holds every path."""
    history = _history(ctx)
    if history is None:
        return sorted(changed), {}
    entry = max((i for i, (_, subject, _) in enumerate(history) if _step_of(subject) != step), default=-1)
    diff = _git_lines(ctx, f"git diff --name-only {history[entry][0] if entry >= 0 else ctx.git.base}")
    if diff is None:
        return sorted(changed), {}
    since = set(diff) | {p for _, _, paths in history[entry + 1:] for p in paths}
    earlier: dict[str, list[str]] = {}
    for _, subject, paths in history[:entry + 1]:
        for p in dict.fromkeys(paths):
            if p in changed and p not in since:
                named = _step_of(subject)
                steps = earlier.setdefault(p, [])
                if named:
                    steps.append(named)
    return sorted(p for p in changed if p not in earlier), earlier


def _marks(plan: fmt.Plan, criterion: str, place: str, done: bool, ctx: Any = None) -> list[CheckFinding]:
    fix = ("mark each row `✓ <date>` in its Completed cell when its change is in its file, and set `status: "
           "completed`") if done else ("keep the Completed mark of a row you leave exactly as it was, and empty the "
                                       "Completed cell of a row you change or add; the status stays `planned`")
    kept = None if done or ctx is None else _kept_marks(ctx, plan, place)
    return [_find("fail", criterion, place, b, fix) for b in fmt.mark_problems(plan, done, kept)[:10]]


def _scope(plan: fmt.Plan, criterion: str, place: str) -> list[CheckFinding]:
    return [_find("maybe", criterion, place, f"may do less than asked: {c}",
                  "do what the requirement asks, or say in the hand-off why the cut is part of the task")
            for c in fmt.scope_cuts(plan)[:6]] or [_ok(criterion, place)]


def _commands(ctx: Any, plan: fmt.Plan, criterion: str) -> list[CheckFinding]:
    found = []
    if not plan.commands:
        found.append(_find("fail", criterion, "3. Verification", "the plan lists no verification command",
                           "list each command as a bullet in a code span"))
    for cmd in plan.commands:
        bare = IN_FOLDER.sub("", cmd, count=1)  # `cd <folder> && git push` is still a push
        reason = "only the last stage pushes, commits or opens a pull request" if bare.startswith(FINAL_ONLY) else getattr(
            ctx.resolve(cmd), "reason", None)
        if reason:
            said = f"{reason} in {REPO_FILE}" if reason == "not declared" else reason
            found.append(_find("fail", criterion, "3. Verification", f"`{cmd[:80]}` is not allowed: {said}",
                               COMMAND_FIX.get(reason, COMMAND_FIX[""])))
    return found


# What to do about each refusal of the engine's resolver. `cd <folder> && <command>` is allowed as written: the
# engine runs the command in that folder (CHK-B11), so the fix never tells a session to drop the `cd`. The commands
# a plan may list come from the repository's `tempergraph.commands.json` and read-only git (RCM-B1 to RCM-B3).
REPO_FILE = "tempergraph.commands.json"
COMMAND_FIX = {
    "not declared": f"start the command with a command the repository declares in `{REPO_FILE}` (add one there for "
                    "another toolchain) or with read-only `git`; `cd <folder> && <command>` runs it in a folder of "
                    "the repository",
    "shell metacharacter": "write one command per bullet, with no pipe, `;`, redirect or second `&&`; "
                           "`cd <folder> && <command>` is the one chain allowed",
    "change of directory outside the repository": "`cd` only to a folder inside the repository, by a relative path",
    "": "use a plain command the workflow allows; `cd <folder> && <command>` runs it in a folder of the repository",
}


def _reading_bytes(ctx: Any, plan: fmt.Plan) -> int:
    total = 0
    for name in {r.file for r in plan.rows if r.file} | set(plan.specs):
        try:
            p = (Path(ctx.workdir) / name).resolve()
            if p.is_relative_to(Path(ctx.workdir).resolve()) and p.is_file():
                total += p.stat().st_size
        except (OSError, ValueError):
            continue
    return total


# ---------------------------------------------------------------------------------------------
# the file-to-spec index (spec file-spec-index) and what the plan, expand and code checks read from it


def _test_files(files: list[str]) -> list[str]:
    return [f for f in files if _is_test(f) and not f.endswith(".md")]


def _index(ctx: Any, files: list[str], plan: fmt.Plan | None) -> dict[str, fileindex.Entry]:
    """FSI-B1: the entries of the file-to-spec index for `files`, computed now from the workspace; nothing is written."""
    walk = _walk(ctx)
    specs = [p for p in walk if p.endswith(".spec.md")]
    specs += [p for p in files if p.endswith(".spec.md") and p not in specs and _read_path(ctx, p) is not None]
    return fileindex.file_index(lambda p: _read_path(ctx, p), specs, _test_files(walk), files, plan)


def _plan_specs(ctx: Any, plan: fmt.Plan) -> list[str]:
    """The specs a plan edits: those the run changed before the check and the spec files of its rows (VFL)."""
    have, _ = _edited_specs(ctx)
    return list(dict.fromkeys([*have, *(r.file for r in plan.rows if r.file.endswith(".spec.md") and r.kind != "remove")]))


# A verification command runs a test when one of its words is a test runner (verification-list spec, Purpose).
RUNNERS = {"pytest", "py.test", "unittest", "test", "jest", "vitest", "mocha"}
IN_FOLDER_PATH = re.compile(r"^cd\s+(\S+)\s*&&\s*")


def _runs(ctx: Any, commands: list[str], test: str) -> bool:
    """Whether a verification command runs `test`: a runner that names the file or a folder that holds it, from the
    root or from its `cd` folder, or that names no path and runs in a folder that holds it."""
    root = Path(ctx.workdir)
    for cmd in commands:
        folder = ""
        m = IN_FOLDER_PATH.match(cmd)
        if m:
            folder = posixpath.normpath(m.group(1))
            folder = "" if folder == "." else folder
            cmd = cmd[m.end():]
        try:
            words = shlex.split(cmd)
        except ValueError:
            words = cmd.split()
        if not any(posixpath.basename(w) in RUNNERS for w in words):
            continue
        named: list[str] = []
        for w in words[1:]:
            if w.startswith("-") or posixpath.basename(w) in RUNNERS:
                continue
            path = posixpath.normpath(posixpath.join(folder, w.split("::")[0]))
            if (root / path).exists():
                named.append("" if path == "." else path)
        if any(test == p or not p or test.startswith(p + "/") for p in named):
            return True
        if not named and (not folder or test.startswith(folder + "/")):
            return True
    return False


def _pins(ctx: Any, plan: fmt.Plan, text: str, criterion: str, place: str) -> tuple[list[CheckFinding], list[str]]:
    """VFL-B1 to VFL-B4: the findings of `criterion` and the evidence lines that list the tests pinning each spec."""
    specs = _plan_specs(ctx, plan)
    removed = {r.file for r in plan.rows if r.kind == "remove"}
    edited = list(dict.fromkeys([*specs, *(r.file for r in plan.rows if r.file and r.kind != "remove")]))
    if not edited:
        return [_find("n_a", criterion, place, "the plan edits no spec and its rows name no file")], []
    index = _index(ctx, edited, plan)
    found: list[CheckFinding] = []
    lines: list[str] = []
    asked: set[str] = set()
    never = traceability.tests_never_run(Path(ctx.workdir))
    listed: dict[tuple[str, str], str] = {}  # VFL-B8: (test, spec or file) -> its line

    def never_run(test: str, target: str, how: str) -> bool:
        if not traceability.is_never_run(never, test) or test in removed or _runs(ctx, plan.commands, test):
            return False
        listed.setdefault((test, target), f"Pinned by a test this run does not run: `{test}` {how} `{target}`"
                          if how.startswith("names") else
                          f"Pinned by a test this run does not run: `{test}` {how} of `{target}`")
        return True

    for spec in specs:
        e = index[spec]
        lines.append(f"Tests that pin `{spec}`: carry its ids: " + (", ".join(e.carriers[:20]) or "none")
                     + "; test its form: " + (", ".join(e.form_tests[:10]) or "none"))
        for test in dict.fromkeys([*e.carriers, *e.form_tests]):
            if never_run(test, spec, "carries an id" if test in e.carriers else "tests the form"):
                continue
            if test in removed or test in asked or _runs(ctx, plan.commands, test):
                continue
            asked.add(test)
            why = "carries an id it defines" if test in e.carriers else "tests the form of every spec of its folder"
            found.append(_find("fail", criterion, spec, f"`{test}` {why}, and no verification command runs it",
                               f"add a command that runs `{test}` under `## 3. Verification`"))
    for path in edited:
        for test in index[path].by_path:
            if never_run(test, path, "names"):
                continue
            if test in removed or test in asked or test in text or _runs(ctx, plan.commands, test):
                continue
            asked.add(test)
            found.append(_find("fail", criterion, path, f"`{test}` names `{path}`, which the plan edits, and the plan "
                               "neither runs it nor names it", f"run `{test}` under `## 3. Verification`, or name it in "
                               "`## 0. Hand-off` with one line on why it is not run"))
    if asked:  # a finding is clipped and the findings are capped: the evidence lists every test left out
        lines.insert(0, f"Tests the verification list leaves out ({criterion}): " + ", ".join(sorted(asked)))
    text_lines = "\n".join(lines)
    out = _clip(text_lines, PINS_CHARS).splitlines() if lines else []
    out += list(listed.values())[:10]
    if len(listed) > 10:
        out.append(f"... and {len(listed) - 10} more pinned by tests this run does not run")
    return found[:12] or [_ok(criterion, place)], out


def _budget(ctx: Any, plan: fmt.Plan, criterion: str, place: str) -> list[CheckFinding]:
    """VFL-B5: no spec the plan edits is over the spec budget now."""
    specs = [p for p in _plan_specs(ctx, plan) if _read_path(ctx, p) is not None]
    if not specs:
        return [_find("n_a", criterion, place, "the plan edits no spec that exists yet")]
    found = []
    for path in specs:
        lines = len((_read_path(ctx, path) or "").splitlines())
        figures = _over_budget(ctx, path, lines)
        if figures:
            found.append(_find("fail", criterion, path, "; ".join(figures),
                               "split the spec by capability, or compress it, before the code step"))
    return found or [_ok(criterion, place)]


# The judge reads the head and the tail of the check's evidence (about 2,000 characters each): the architecture lines
# come first, within the head; the index slice and the pinning tests follow, for the step's retry and the person.
ARCH_SPEC_CHARS = 600
ARCH_CHARS = 1500
SLICE_CHARS = 1200
PINS_CHARS = 1200


def _clip(line: str, size: int) -> str:
    return line if len(line) <= size else line[:size - 3].rstrip() + "..."


def _slice_lines(index: dict[str, fileindex.Entry], files: list[str]) -> list[str]:
    """FSI-B8: the index entries of `files`, one line each, dependent specs marked read only (FSI-B6)."""
    out: list[str] = []
    for path in files:
        e = index.get(path)
        if e is None or not (e.owners or e.readers):
            continue
        owners = "; ".join(f"`{s}` ({', '.join(how[:3])}{', ...' if len(how) > 3 else ''})"
                           for s, how in sorted(e.owners.items())[:6]) or "none"
        line = f"`{path}`: owners {owners}"
        if e.dependents:
            line += "; dependent specs, read only: " + ", ".join(f"`{d}`" for d in e.dependents[:6])
        out.append(_clip(line, 400))
    if not out:
        return []
    text = "\n".join(out)
    if len(text) > SLICE_CHARS:
        out = _clip(text, SLICE_CHARS).splitlines()
    return ["File-to-spec index of the files the plan's rows name (FSI-B8; dependent specs are context, never to edit):",
            *out]


def _architecture(ctx: Any, plan: fmt.Plan, index: dict[str, fileindex.Entry]) -> tuple[list[CheckFinding], list[str]]:
    """ABH-B23, ABH-B25: the evidence of `ts-plan-arch` for the plan judge, or its not applicable finding."""
    criterion = "ts-plan-arch"
    rows = [r for r in plan.rows if r.file]
    if not rows:
        why = ("a complex plan has no task rows at the plan step" if plan.complexity == "complex"
               else "the plan has no task row that names a file")
        return [_find("n_a", criterion, message=why)], []
    owned: dict[str, list[str]] = {}
    for r in rows:
        for spec in (index[r.file].owners if r.file in index else {}):
            owned.setdefault(spec, []).append(f"row {r.id} `{r.file}`")
    known = {p for p in _walk(ctx) if p.endswith(".adr.md")}
    lines: list[str] = []
    for spec in sorted(owned):
        text = _read_path(ctx, spec) or ""
        parts: list[str] = []
        records = sorted(_named_records(spec, text, known))
        accepted = _accepted_records(ctx, records) if records else {}
        if records:  # the records first, then the rows of `Does not own`, then the behaviours: the line is clipped
            parts.append("records: " + ", ".join(f"`{r}`" + (" (accepted)" if r in accepted else "") for r in records))
        not_owned = [r.text.lstrip("-* ") for r in fmt.spec_rows(text, fmt.NOT_OWNED)]
        if not_owned:
            parts.append("Does not own: " + "; ".join(not_owned))
        if fmt.is_architectural(text):
            heads = {m.group(1): m.group(2).strip() for m in map(fmt.BEHAVIOUR_HEAD.match, text.splitlines()) if m}
            parsed = fmt.parse_spec(text)
            parts.append("Kind: architecture: " + "; ".join(
                f"{bid} {heads.get(bid, '')}: {_clip(b.statement, 160)}" for bid, b in parsed.behaviours.items()))
        if parts:
            lines.append(_clip(f"- `{spec}` owns {', '.join(owned[spec][:6])}. " + ". ".join(parts), ARCH_SPEC_CHARS))
    if not lines:
        why = ("no spec owns a file of the plan's rows" if not owned else
               "no spec that owns a file of the plan's rows is marked architectural, has a `Does not own` row or "
               "names a decision record")
        return [_find("n_a", criterion, message=why)], []
    text = "\n".join(lines)
    head = "Architecture of the files the plan's rows change (ts-plan-arch; open each spec and record before you grade):"
    return [], [head, *_clip(text, ARCH_CHARS).splitlines()]


def _covered_lead(ctx: Any, plan: fmt.Plan | None, criterion: str) -> list[CheckFinding]:
    """FSI-B9: a lead for each changed file, not a test or a document, that a test of a spec the run did not touch
    reads; it fails nothing."""
    changed = [p for p in ctx.git.changed_paths if not _is_test(p) and not p.endswith(".md")
               and not p.startswith(".claude/") and not (set(Path(p).parts) & SKIP_DIRS)
               and _read_path(ctx, p) is not None]
    if not changed:
        return [_find("n_a", criterion, message="the run changed no file other than tests and documents")]
    edited, _ = _edited_specs(ctx)
    ids: set[str] = set()
    for r in (plan.rows if plan is not None else []):
        ids |= fmt.linked_ids(r.proves)
    for rid, found_ids in (plan.requirement_ids.items() if plan is not None else []):
        ids |= found_ids | fmt.linked_ids(plan.requirements.get(rid, "") if plan is not None else "")
    touched = set(edited) | set(plan.specs if plan is not None else [])
    index = _index(ctx, changed[:200], plan)
    definers = _spec_index(ctx, [p for p in _walk(ctx) if p.endswith(".spec.md")])
    touched |= {f for i in ids for f in definers.get(i, [])}
    leads: list[CheckFinding] = []
    for path in changed[:200]:
        for spec, tests in sorted(index[path].owners_through_tests().items()):
            if spec in touched:
                continue
            leads.append(_find("maybe", criterion, path, f"`{path}` is read by `{tests[0]}`, a test of `{spec}`, a "
                               "spec the run did not touch", f"read `{spec}`: if the change alters what it states, "
                               "change the spec in this run; else leave it"))
    return leads[:8] or [_ok(criterion)]


def plan_check(ctx: Any) -> Any:
    """ts-plan-form, ts-plan-trace, ts-plan-links, ts-plan-size, ts-plan-scope, ts-plan-ruleread,
    ts-plan-commit, ts-plan-pins, ts-plan-budget, and the evidence of the judged ts-plan-arch or its not applicable
    finding. It also records the seven facts of the plan rule's Complexity table (CDM-B2), which the switch
    `code_mode` reads.

    ts-plan-pins and ts-plan-budget (VFL-B1 to VFL-B5, VFL-B7): the verification list of a simple plan runs the tests
    that pin each spec and file it edits, and no spec it edits is over the spec budget. ts-plan-arch (ABH-B23,
    ABH-B25): the owners of the files its rows name, from the file-to-spec index, give the plan judge their
    architectural behaviours, `Does not own` rows and named decision records; with none, it is not applicable."""
    text, path = _read(ctx, "plan")
    if text is None:
        return checks.result([_find("fail", "ts-plan-form", path, "the plan cannot be read",
                                    "write the plan and name its path")])
    _keep_plan_path(ctx, path)
    plan = fmt.parse_plan(text)
    found = [_find("fail", "ts-plan-form", path, f"section `## {h}` is missing or out of order", f"add `## {h}`")
             for h in plan.missing]
    if not plan.handoff_lines:
        found.append(_find("fail", "ts-plan-form", path, "the hand-off section is empty",
                           "list the triage note, the hand-off and the specs the plan was written from"))
    if not plan.phases:
        found.append(_find("fail", "ts-plan-form", path, "no phase under `## 2. Phases`", "add `### Phase 1: …`"))
    if plan.complexity not in fmt.COMPLEXITY:
        found.append(_find("fail", "ts-plan-form", path, "the front matter has no `complexity: simple|complex`",
                           "state the complexity in the front matter"))
    if plan.complexity == "simple":  # a simple plan carries its task rows; a complex one gets them from expand
        found += _rows(ctx, plan, "ts-plan-form") + _commands(ctx, plan, "ts-plan-form")
    found += _marks(plan, "ts-plan-form", path, done=False, ctx=ctx)
    if not any(f.status == "fail" for f in found):
        found.append(_ok("ts-plan-form", path))
    if plan.complexity == "simple":
        found += _links_of(plan, "ts-plan-links", path)
    else:
        found.append(_find("n_a", "ts-plan-links", path, "a complex plan gets its task rows from the expand step"))

    left_lines: list[str] = []
    note_text, note_path = _read(ctx, "triage_note")
    if note_text is None:
        found.append(_find("fail", "ts-plan-trace", note_path, "the triage note cannot be read"))
    else:
        criteria = fmt.parse_triage(note_text).criteria
        skipped = continued.left_out(ctx, criteria)  # CTD-B10
        proved = {n for c, _, _ in plan.proof for n in fmt.task_criteria(c)}
        left_lines = continued.left_out_lines(skipped, set(plan.requirement_criteria) | proved)
        lost = [_find("fail", "ts-plan-trace", path, f"acceptance criterion {n} is named by no requirement",
                      f"add a requirement row whose Criteria cell holds `AC {n}`")
                for n in criteria if n not in plan.requirement_criteria and n not in skipped]
        if plan.complexity == "simple":  # a complex plan gets its proof table from expand
            lost += [_find("fail", "ts-plan-trace", "3. Verification", b,
                           "add a row `| AC <n> | <test file> | <command> |` for each criterion")
                     for b in fmt.proof_problems(plan, criteria, skipped)[:8]]
        found += lost or [_ok("ts-plan-trace", path)]

    value = _value(ctx, "complexity")
    reading = _reading_bytes(ctx, plan)
    over = fmt.simple_overruns(plan, reading)
    # A complex plan carries no task rows, so the gate measures only its phases and weights: a plan whose reading set
    # is too large for `simple` says so with a heavy phase (seen in run i16, where the plan flipped between the two).
    heavy_hint = "mark the phase with the large reading set `Weight: heavy (large-context)` (rows are not measured)"
    bad: list[tuple[str, str]] = []
    if value is not None and plan.complexity and value != plan.complexity:
        bad.append((f"the complexity value `{value}` differs from the plan's `{plan.complexity}`",
                    "state the complexity the signs give"))
    if plan.complexity == "simple" and over:
        reading_only = any(o.startswith("reading_bytes") for o in over) and not plan.heavy
        bad.append(("the plan says `simple` but measures over the limit: " + "; ".join(over[:4]),
                    "state `complex`" + ("; " + heavy_hint if reading_only else "")))
    if plan.complexity == "complex" and not over:
        bad.append(("the plan says `complex` but no measured sign is over the limit for `simple`",
                    "state `simple` and write the rows, or " + heavy_hint))
    for phase, sign in plan.heavy.items():
        if sign not in fmt.HEAVY_SIGNS:
            bad.append((f"phase `{phase}` is heavy with no sign of {', '.join(fmt.HEAVY_SIGNS)}",
                        "state the complexity the signs give"))
    found += [_find("fail", "ts-plan-size", path, b, fix) for b, fix in bad] or [
        _ok("ts-plan-size", path)]
    found += _scope(plan, "ts-plan-scope", path)
    found += _ruleread(ctx, "plan", "ts-plan-ruleread")
    found.append(_committed(ctx, "ts-plan-commit"))
    pins: list[str] = []
    if plan.complexity == "complex":  # VFL-B7: expand writes the list
        found.append(_find("n_a", "ts-plan-pins", path, "a complex plan gets its verification list from the expand step"))
    else:
        pinned, pins = _pins(ctx, plan, text, "ts-plan-pins", path)
        found += pinned
    found += _budget(ctx, plan, "ts-plan-budget", path)
    files = list(dict.fromkeys(r.file for r in plan.rows if r.file))
    index = _index(ctx, files, plan) if files else {}
    arch, arch_lines = _architecture(ctx, plan, index)
    found += arch
    res = _result(ctx, found, plan, facts=[*left_lines, *arch_lines, *_slice_lines(index, files), *pins])
    res.facts = {k: str(v) for k, v in fmt.plan_facts(plan, reading).items()}  # CDM-B2
    return res


def expand_check(ctx: Any) -> Any:
    """ts-exp-rows, ts-exp-tests, ts-exp-links, ts-exp-commands, ts-exp-scope, ts-exp-ruleread, ts-exp-opened,
    ts-exp-commit, ts-exp-pins (VFL-B6)."""
    text, path = _read(ctx, "phases")
    if text is None:
        return checks.result([_find("fail", "ts-exp-rows", path, "the expanded plan cannot be read",
                                    "write the task rows into the plan and name its path")])
    _keep_plan_path(ctx, path)
    plan = fmt.parse_plan(text)
    empty, bad = fmt.row_problems(plan)
    found: list[CheckFinding] = []
    if not plan.phases:
        empty = ["(none)"]
    rows = [_find("fail", "ts-exp-rows", f"{path}: {p}", "the phase has no task row", f"add a table `{ROW_TABLE}`")
            for p in empty] + _marks(plan, "ts-exp-rows", path, done=False, ctx=ctx)
    found += rows or [_ok("ts-exp-rows", path)]
    note_text, note_path = _read(ctx, "triage_note")
    left_lines: list[str] = []
    tests = [_find("fail", "ts-exp-tests", path, b, "put the test row first and name its criterion") for b in bad[:8]]
    tests += _removal_refusals(ctx, plan, "ts-exp-tests")
    if note_text is None:
        tests.append(_find("fail", "ts-exp-tests", note_path, "the triage note cannot be read"))
    else:
        criteria = fmt.parse_triage(note_text).criteria
        skipped = continued.left_out(ctx, criteria)  # CTD-B10
        proved = {n for c, _, _ in plan.proof for n in fmt.task_criteria(c)}
        left_lines = continued.left_out_lines(skipped, proved)
        tests += [_find("fail", "ts-exp-tests", "3. Verification", b,
                        "add a row `| AC <n> | <test file> | <command> |` for each criterion")
                  for b in fmt.proof_problems(plan, criteria, skipped)[:8]]
    found += tests or [_ok("ts-exp-tests", path)]
    found += _links_of(plan, "ts-exp-links", path)
    found += _commands(ctx, plan, "ts-exp-commands") or [_ok("ts-exp-commands", path)]
    found += _scope(plan, "ts-exp-scope", path)
    found += _ruleread(ctx, "expand", "ts-exp-ruleread")
    found += _opened_rows(ctx, plan, "ts-exp-opened", path)
    found.append(_committed(ctx, "ts-exp-commit"))
    pinned, pins = _pins(ctx, plan, text, "ts-exp-pins", path)
    found += pinned
    res = checks.result(found, evidence="\n".join([*left_lines, *pins]))
    unopened = _unopened(ctx, plan, path)
    if unopened:  # the message of a finding is clipped; the evidence lists every row and path
        res.evidence = "\n".join([res.evidence, "Unopened files named by task rows:", *(f"{r}: {f}" for r, f in unopened)])
    return res


# ---------------------------------------------------------------------------------------------
# code


def _quick(ctx: Any) -> fmt.Triage | None:
    """The triage note of a run in the quick lane, else None."""
    route = _value(ctx, "route")
    if route not in (None, "quick"):
        return None
    text, _ = _read(ctx, "triage_note")
    note = fmt.parse_triage(text) if text is not None else None
    if route is None:  # no value was handed over (a fixture): the note's own route, when no plan was written
        planned = any(checks.artifact_path(ctx, key) for key in ("plan", "phases"))
        return note if note is not None and note.route == "quick" and not planned else None
    return note


def _plan(ctx: Any) -> tuple[fmt.Plan | None, str]:
    """The plan the code step built from: the expanded one when expand ran. In the quick lane the triage
    note's Change section stands in: its commands, and one row per acceptance criterion."""
    note = _quick(ctx)
    if note is not None:
        rows = [fmt.Row(id=f"AC {n}", kind="test", file=(note.change_tests or [""])[0], proves=f"AC {n}",
                        phase="quick") for n in note.criteria]
        return fmt.Plan(rows=rows, commands=list(note.change_commands)), checks.artifact_path(ctx, "triage_note") or ""
    for key in ("phases", "plan"):
        text, path = _read(ctx, key)
        if text is not None:
            return fmt.parse_plan(text), path
    return None, "plan"


def _is_test(path: str) -> bool:
    return bool(set(Path(path).parts[:-1]) & TEST_DIRS or TEST_FILE.match(Path(path).name))


TEST_HEAD = re.compile(r"^\s*(?:async\s+)?def\s+(test_\w+)|^\s*(?:it|test)\(\s*(['\"`])(.+?)\2")
ABOVE_TEST = re.compile(r"^\s*(#|//|@|\*|/\*)")
NAMED_TEST = re.compile(r"`([^`\n]+?::[^`\n]+?)`")
CODE_SPAN = re.compile(r"`[^`\n]*`")


def _test_spans(text: str, criterion: str) -> list[tuple[str, bool, bool]]:
    """Each test of a test file (a `def test_`, `it(` or `test(` and the comment and decorator lines above it, up to
    the next test's own): its name, whether the span names the criterion, and whether a skip mark covers it."""
    lines = text.splitlines()
    heads = [(i, m.group(1) or m.group(3)) for i, ln in enumerate(lines) if (m := TEST_HEAD.match(ln))]
    starts = []
    for i, _ in heads:
        s = i
        while s > 0 and ABOVE_TEST.match(lines[s - 1]):
            s -= 1
        starts.append(s)
    out = []
    for k, (i, name) in enumerate(heads):
        end = starts[k + 1] if k + 1 < len(heads) else len(lines)
        named, skipped = fmt.carried("\n".join(lines[starts[k]:end]), criterion)
        skipped = named and (skipped or any(fmt.SKIP_MARK.search(x) for x in lines[starts[k]:i + 1]))
        out.append((name, named, skipped))
    return out


def _named_test(ctx: Any, note: str, criterion: str) -> str:
    """The condition of each `path::name` code span of the Note, as a test of a workspace file: "" when a span names a
    test that carries the criterion and is not skipped (the pass); else the condition of the last span that fails:
    `file` (file not found), `test` (test not found), `id` (test without the criterion's literal id), `skipped`;
    `span` when the Note has no `path::name` span. What the Note says of how the test enters is no part of this."""
    state = "span"
    for span in NAMED_TEST.findall(note):
        path, _, rest = span.partition("::")
        text = _read_path(ctx, path.strip())
        name = rest.split("::")[-1].split("[")[0].strip()
        if text is None:
            state = "file"
            continue
        held = [(carried, skipped) for n, carried, skipped in _test_spans(text, criterion) if n == name]
        if not held:
            state = "test"
        elif any(carried and not skipped for carried, skipped in held):
            return ""
        elif any(carried for carried, _ in held):
            state = "skipped"
        else:
            state = "id"
    return state


def _named(ctx: Any, plan: fmt.Plan, report: str, criterion: str) -> list[CheckFinding]:
    """ts-code-named: each acceptance criterion has a row of the report whose Note names a test that bears it out, or
    gives a reason (a sentence of three words or more outside the code spans). A criterion that has neither fails with
    the message of its own condition: no row, no code span, file or test not found, test without the literal
    criterion id, test skipped."""
    note = _quick(ctx)
    numbers = list(note.criteria) if note is not None else sorted(
        {n for cell, _, _ in plan.proof for n in fmt.task_criteria(cell)})
    notes = fmt.report_notes(report)
    found: list[CheckFinding] = []
    for n in numbers:
        cid = f"AC {n}"
        text = notes.get(cid, "")
        reason = CODE_SPAN.sub("", text).strip(" .;-")
        state = _named_test(ctx, text, cid)
        if state == "" or len(reason.split()) >= 3:
            continue
        if cid not in notes:  # no row at all; a row whose Note is empty or has no code span is the next case
            why = f"the report has no row for {cid}, and none gives a reason"
        elif state == "span":
            why = f"the Note of {cid} has no code span `path::name` of a test and gives no reason"
        elif state in ("file", "test"):
            why = f"the test named for {cid} is not found (its file or its name) and no reason is given"
        elif state == "id":
            why = f"the test named for {cid} does not carry the literal {cid} in its name or a comment on it"
        else:
            why = f"the test named for {cid} is skipped, and no reason is given"
        found.append(_find("fail", criterion, cid, why,
                           f"name a test as `path::name` in the row of {cid}, or give one sentence of why no test "
                           "enters through a public entry point"))
    return found


LEAD_SUFFIXES = (".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs")
LEAD_FILE_BYTES = 1_000_000
LEAD_PATHS = 500
PY_PATCH_STR = re.compile(r"""(?:\bpatch|monkeypatch\.setattr)\(\s*['"]([\w.]+)['"]""")
PY_PATCH_OBJ = re.compile(r"""(?:patch\.object|monkeypatch\.setattr)\(\s*[\w.]+\s*,\s*['"](\w+)['"]""")
JS_SPY = re.compile(r"""(?:jest|vi)\.spyOn\(\s*[\w.]+\s*,\s*['"`](\w+)['"`]""")
JS_MOCK = re.compile(r"""(?:jest|vi)\.mock\(\s*['"`]([^'"`]+)['"`]""")
DEFINED = re.compile(r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:def|class|function)\s+(\w+)", re.M)
DEF_HEAD = re.compile(r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:def|class|function)\s+(\w+)")
WRITE_CALL = re.compile(r"write_text|write_bytes|\.write\(|\bopen\(|writeFile|appendFile|json\.dump|\.dump\(")
FILE_LITERAL = re.compile(r"""['"]([\w./-]*\w\.(?:jsonl|ndjson|json|txt|csv|log|ya?ml|toml|ini|lock|db))['"]""")


@dataclass(frozen=True)
class Lead:
    """A test the change adds or edits that replaces a function a changed source file defines (kind `function`) or
    writes by hand a file that source writes (kind `file`); `what` is the name or the file."""
    file: str
    test: str
    kind: str
    what: str


def _test_ranges(text: str) -> list[tuple[str, int, int]]:
    """(name, first line, last line), 1-based, of each test with the comment and decorator lines above it."""
    lines = text.splitlines()
    heads = [(i, m.group(1) or m.group(3)) for i, ln in enumerate(lines) if (m := TEST_HEAD.match(ln))]
    starts = []
    for i, _ in heads:
        s = i
        while s > 0 and ABOVE_TEST.match(lines[s - 1]):
            s -= 1
        starts.append(s)
    return [(name, starts[k] + 1, (starts[k + 1] if k + 1 < len(heads) else len(lines)))
            for k, (_, name) in enumerate(heads)]


def _writers(text: str) -> set[str]:
    """Names of the functions of a source whose body holds a write call (every function when none does)."""
    lines = text.splitlines()
    heads = [(i, m.group(1)) for i, ln in enumerate(lines) if (m := DEF_HEAD.match(ln))]
    found = {name for k, (i, name) in enumerate(heads)
             if WRITE_CALL.search("\n".join(lines[i:heads[k + 1][0] if k + 1 < len(heads) else len(lines)]))}
    return found or {name for _, name in heads}


def _leads(ctx: Any) -> list[Lead]:
    """Each test that a changed test file adds or edits and that replaces a function a changed source file defines,
    or writes by hand a file a source file of the repository writes (changed or not) while calling none of that
    source file's writers. It reads the test files and the code alone, never the code report. No lead for another
    language, a file over 1,000,000 bytes or a change of over 500 paths."""
    paths = list(ctx.git.changed_paths) if ctx.git is not None else []
    if len(paths) > LEAD_PATHS:
        return []

    def _text(path: str) -> str | None:
        if not path.endswith(LEAD_SUFFIXES):
            return None
        try:
            if (Path(ctx.workdir) / path).stat().st_size > LEAD_FILE_BYTES:
                return None
        except OSError:
            return None
        return _read_path(ctx, path)

    sources = {p: t for p in paths if not _is_test(p) and not p.startswith(IGNORED_BY_LANE)
               and (t := _text(p)) is not None}
    defined: dict[str, str] = {}
    written: dict[str, tuple[str, set[str]]] = {}  # file name -> (source file, its writing functions)

    def _note_writes(p: str, t: str) -> None:
        if WRITE_CALL.search(t):
            for lit in FILE_LITERAL.findall(t):
                written.setdefault(Path(lit).name, (p, _writers(t)))

    for p, t in sources.items():
        for name in DEFINED.findall(t):
            defined.setdefault(name, p)
        defined.setdefault(Path(p).stem, p)
        _note_writes(p, t)
    if any(_is_test(tp) and tp.endswith(LEAD_SUFFIXES) for tp in paths):
        # a file a source file of the repository writes counts, whether or not the change touches that source file
        for p in _walk(ctx):
            if (p not in sources and p.endswith(LEAD_SUFFIXES) and not _is_test(p) and not p.startswith(IGNORED_BY_LANE)
                    and (t := _text(p)) is not None):
                _note_writes(p, t)
    found: list[Lead] = []
    for tp in paths:
        text = _text(tp) if _is_test(tp) else None
        if text is None or not (defined or written):
            continue
        added = {n for n, _ in _added_lines(ctx, tp, reuse=True)}
        lines = text.splitlines()
        js = not tp.endswith(".py")
        for name, first, last in _test_ranges(text):
            if not added & set(range(first, last + 1)):
                continue
            span = "\n".join(lines[first - 1:last])
            replaced = ([m.group(1) for m in JS_SPY.finditer(span)] + [Path(m.group(1)).stem for m in JS_MOCK.finditer(span)]
                        if js else [m.group(1).split(".")[-1] for m in PY_PATCH_STR.finditer(span)]
                        + [m.group(1) for m in PY_PATCH_OBJ.finditer(span)])
            hit = [n for n in dict.fromkeys(replaced) if n in defined]
            for n in hit:
                found.append(Lead(tp, name, "function", n))
            if hit or not WRITE_CALL.search(span):
                continue
            for lit in dict.fromkeys(Path(x).name for x in FILE_LITERAL.findall(span)):
                if lit in written and not any(re.search(rf"\b{re.escape(w)}\s*\(", span) for w in written[lit][1]):
                    found.append(Lead(tp, name, "file", lit))
    return found


def _lead_findings(leads: list[Lead], criterion: str) -> list[CheckFinding]:
    """One `maybe` finding for each lead (at most 12), or one pass: a lead fails nothing."""
    out = [_find("maybe", criterion, f"{lead.file}::{lead.test}"[:200],
                 (f"`{lead.test}` replaces `{lead.what}`, which the change defines" if lead.kind == "function" else
                  f"`{lead.test}` writes `{lead.what}` by hand, and a source file of the change writes it")[:200],
                 (f"does a test through a public entry point reach the code of `{lead.what}` without the stand-in?"
                  if lead.kind == "function" else
                  f"does a test through a public entry point write `{lead.what}` with the code that writes it?")[:200])
           for lead in leads[:12]]
    return out or [_ok(criterion)]


def _behaviours(ctx: Any, specs: list[str], cid: str) -> list[str]:
    """TRM-B3: the behaviours the first of the specs that states the criterion names; none for `AC <n>`."""
    for path in specs:
        found = traceability.behaviours_of(_read_path(ctx, path) or "", cid)
        if found:
            return found
    return []


def _matrix(ctx: Any, check: str, asked: dict[str, list[str]], where: dict[str, set[str]] | None = None,
            item: str | None = None, leads: list[Lead] | None = None
            ) -> tuple[traceability.Matrix | None, str]:
    """TRM-B6 to TRM-B13: the traceability matrix of a check, or none, with the line of the evidence that says whether
    one was built and where, or why not, and after it one line `around the entry: <file>::<test> for <criterion>
    (<what it replaces>)` for each row that is a lead (the list the code judge answers). Nothing is run on the quick
    lane or when no criterion asks a test."""
    if _quick(ctx) is not None:
        return None, "matrix not built: the run is on the quick lane"
    if not asked:
        return None, "matrix not built: no criterion asks a test"
    got = traceability.read_collection(ctx)
    work = Path(ctx.workdir)
    if got.reason:
        if got.seconds:  # TRM-B13: a collection that ran, read or not; none ran when no command is declared
            traceability.record_time(work, check, got.seconds, item)
        return None, f"matrix not built: {got.reason}"
    marked = {(lead.file, lead.test): (lead.kind, lead.what) for lead in (_leads(ctx) if leads is None else leads)}
    matrix = traceability.build_matrix(asked, got.tests, lambda f: _read_path(ctx, f), _test_spans, marked, where)
    path = traceability.write_document(work, check, matrix)
    traceability.record_time(work, check, got.seconds, item)
    around = [f"around the entry: {r.file}::{r.test} for {r.criterion} {r.entry[len(traceability.ENTRY_AROUND):].strip()}"
              for r in matrix.rows if r.entry.startswith(traceability.ENTRY_AROUND)]
    return matrix, "\n".join([f"matrix built: {path}", *around[:40]])


def _proof(ctx: Any, plan: fmt.Plan, criterion: str, leads: list[Lead] | None = None, *,
           check: str | None = None, specs: list[str] | None = None, lines: list[str] | None = None
           ) -> tuple[list[CheckFinding], list[str]]:
    """Each criterion a test row proves is carried by a test in the row's file, and that test is not skipped.
    In the quick lane any of the note's test files may carry it. Where the repository's collection can be read
    (`check` names the check; TRM-B6) a criterion is proved only by a collected test of the row's file that is not
    skipped; otherwise the files are read by id. Returns the findings and the lines of the evidence:
    `<id> -> <file>::<test>` for each test that proves a criterion, `(only proof)` on the one test of its criterion,
    `(lead: <name or file>)` on a test that is a lead; `lines` takes the line that says whether a matrix was built."""
    note = _quick(ctx)
    found: list[CheckFinding] = []
    proving: dict[str, list[tuple[str, str]]] = {}
    lacking: dict[str, tuple[str, list[str]]] = {}
    matrix: traceability.Matrix | None = None
    if check is not None:
        asked: dict[str, list[str]] = {}
        where: dict[str, set[str]] = {}
        for row in plan.rows:
            if row.kind == "test" and row.file:
                for cid in fmt.ANY_ID.findall(row.proves) or [f"AC {n}" for n in sorted(fmt.task_criteria(row.proves))]:
                    asked.setdefault(cid, _behaviours(ctx, plan.specs if specs is None else specs, cid))
                    where.setdefault(cid, set()).add(row.file)
        matrix, line = _matrix(ctx, check, asked, where, getattr(ctx, "item", None), leads)
        if lines is not None:
            lines.append(line)
    for row in plan.rows:
        if row.kind != "test":
            continue
        files = list(note.change_tests) if note is not None else [row.file]
        texts = {f: _read_path(ctx, f) for f in files if f}
        gone = [f for f, text in texts.items() if text is None]
        if gone or not texts:
            found.append(_find("fail", criterion, gone[0] if gone else row.id,
                               f"the test file of row `{row.id}` does not exist", "write the test in the named file"))
            continue
        ids = fmt.ANY_ID.findall(row.proves) or [f"AC {n}" for n in sorted(fmt.task_criteria(row.proves))]
        for cid in ids:
            if matrix is not None:
                mine_rows = [r for r in matrix.rows if r.criterion == cid and r.file == row.file]
                live_rows = [r for r in mine_rows if not r.skipped]
                if live_rows:
                    mine = proving.setdefault(cid, [])
                    mine += [(r.file, r.test) for r in live_rows if (r.file, r.test) not in mine]
                elif mine_rows:
                    found.append(_find("fail", criterion, row.file, f"the collected test that carries {cid} is skipped",
                                       "remove the skip; a criterion is proved by a test that runs"))
                    lacking.setdefault(row.id, (row.file, []))[1].append(cid)
                else:
                    found.append(_find("fail", criterion, row.file, f"no collected test in the file carries {cid}",
                                       f"write the test that proves {cid} in `{row.file}`, or leave the row unmarked; "
                                       "never name the id in a comment on a test that does not prove it"))
                    lacking.setdefault(row.id, (row.file, []))[1].append(cid)
                continue
            got = {f: fmt.carried(text or "", cid) for f, text in texts.items()}
            live = [f for f, (named, skipped) in got.items() if named and not skipped]
            if live:
                mine = proving.setdefault(cid, [])
                for f in live:
                    mine += [(f, n) for n, carried, skipped in _test_spans(texts[f] or "", cid)
                             if carried and not skipped and (f, n) not in mine]
            elif any(named for named, _ in got.values()):
                found.append(_find("fail", criterion, next(iter(texts)), f"the test that carries {cid} is skipped",
                                   "remove the skip; a criterion is proved by a test that runs"))
                lacking.setdefault(row.id, (row.file, []))[1].append(cid)
            else:
                found.append(_find("fail", criterion, next(iter(texts)), f"no test in the file carries {cid}",
                                   f"write the test that proves {cid} in `{row.file}`, or leave the row unmarked; "
                                   "never name the id in a comment on a test that does not prove it"))
                lacking.setdefault(row.id, (row.file, []))[1].append(cid)
    if lines is not None:
        lines += [f"row {rid} ({file}) lacks: {', '.join(cids)}" for rid, (file, cids) in lacking.items()]
    marked = {(lead.file, lead.test): lead.what for lead in leads or []}
    links = [f"{cid} -> {f}::{n}" + (" (only proof)" if len(tests) == 1 else "")
             + (f" (lead: {marked[(f, n)]})" if (f, n) in marked else "")
             for cid, tests in proving.items() for f, n in tests]
    return (found[:12] or [_ok(criterion)]), links


IGNORED_BY_LANE = (".claude/", "docs/tasks/", ".tempergraph/")
SHORTSTAT = re.compile(r"(\d+) insertion|(\d+) deletion")


OLD_CRITERION = re.compile(r"^\s*-\s+\[[ xX]\]\s+(ts-[\w-]+)")


def _spec_ids(line: str) -> tuple[set[str], set[str]]:
    """(behaviour ids, criterion ids) a spec line states: a behaviour heading, or a criterion line of either layout."""
    head = fmt.BEHAVIOUR_HEAD.match(line)
    if head:
        return {head.group(1)}, set()
    crit = fmt.CRITERION_LINE.match(line) or OLD_CRITERION.match(line)
    return (set(), {crit.group(1)}) if crit else (set(), set())


def _spec_measure(ctx: Any, criterion: str, note: fmt.Triage, specs: list[str], fix: str) -> list[CheckFinding]:
    """The spec edits of a quick run, counted from the diff: files, files added or removed, files the note's `Specs:`
    line does not name, behaviour and criterion ids added or reworded, an id removed, and changed lines."""
    found: list[CheckFinding] = []
    base = routing.own_base(ctx.git)
    mx = fmt.QUICK_MAX
    named = {p for p, _ in note.change_specs}
    found += [_find("fail", criterion, p, f"edited, but the triage note's `Specs:` line does not name it (limit "
                    f"{mx['spec_files']} spec files, named ones only)", fix) for p in specs if p not in named][:4]
    if len(specs) > mx["spec_files"]:
        found.append(_find("fail", criterion, "", f"{len(specs)} spec files changed, over {mx['spec_files']}", fix))
    if not base or not specs:
        return found
    status = _git_lines(ctx, f"git diff --name-status --no-renames {base} -- {' '.join(specs)}")
    for ln in status or []:
        kind, _, path = ln.partition("\t")
        if kind in ("A", "D"):
            found.append(_find("fail", criterion, path, f"a spec file {'added' if kind == 'A' else 'removed'}: 1 file, "
                               "over 0, the quick lane adds and removes none", fix))
    behaviours: set[str] = set()
    criteria: set[str] = set()
    gone: set[str] = set()
    for path in specs:
        diff = _git_lines(ctx, f"git diff --unified=0 --no-renames {base} -- {path}") or []
        old: set[str] = set()
        for ln in diff:
            if ln.startswith(("+++", "---")) or ln[:1] not in ("+", "-"):
                continue
            b, c = _spec_ids(ln[1:])
            if ln[0] == "+":
                behaviours |= b
                criteria |= c
            else:
                old |= b | c
        gone |= old
    gone -= behaviours | criteria
    if len(behaviours) > mx["behaviours"]:
        found.append(_find("fail", criterion, "", f"{len(behaviours)} behaviour ids added or reworded, over "
                           f"{mx['behaviours']}", fix))
    if len(criteria) > mx["criterion_ids"]:
        found.append(_find("fail", criterion, "", f"{len(criteria)} criterion ids added or reworded, over "
                           f"{mx['criterion_ids']}", fix))
    if gone:
        found.append(_find("fail", criterion, "", f"{len(gone)} ids removed ({', '.join(sorted(gone)[:3])}), over 0: "
                           "the quick lane removes no id", fix))
    count = _git_lines(ctx, f"git diff --numstat --no-renames {base} -- {' '.join(specs)}") or []
    lines = sum(int(a) + int(b) for a, b, *_ in (ln.split("\t") for ln in count) if a.isdigit() and b.isdigit())
    if lines > mx["spec_lines"]:
        found.append(_find("fail", criterion, "", f"{lines} spec lines changed, over {mx['spec_lines']}", fix))
    return found


def _lane(ctx: Any, criterion: str) -> list[CheckFinding]:
    """The guard of the quick lane, measured on what the run changed. A run in another lane is not measured."""
    note = _quick(ctx)
    if note is None:
        return [_find("n_a", criterion, message="the run is not in the quick lane")]
    fix = ("end the step with `UPSTREAM triage: the task is larger than the quick lane`, so triage plans it")
    described = set(_setup_specs(ctx))
    prepared = ({routing.COMMANDS_FILE} if _prepared_commands(ctx) else set()) | set(_regenerated(ctx))
    changed = [p for p in ctx.git.changed_paths if not p.startswith(IGNORED_BY_LANE)
               and p not in ("CLAUDE.md", "AGENTS.md") and p not in described and p not in prepared]
    listed = regeneration.declared_bookkeeping(Path(ctx.workdir))
    specs = [p for p in changed if p.endswith(".spec.md")]
    records = [p for p in changed if p.endswith(".adr.md")]
    found = [_find("fail", criterion, p, f"{len(records)} decision records changed, over 0: the quick lane changes none",
                   fix) for p in records][:4]
    found += _spec_measure(ctx, criterion, note, specs, fix)
    code = [p for p in changed if not p.endswith(".md") and not _is_test(p) and not regeneration.is_bookkeeping(p, listed)]
    named = set(note.change_files) | set(note.change_tests)
    found += [_find("fail", criterion, p, "changed, but the triage note's Change section does not name it", fix)
              for p in code if p not in named][:6]
    if len(code) > fmt.QUICK_MAX["code_files"]:
        found.append(_find("fail", criterion, "", f"{len(code)} code files changed, over "
                           f"{fmt.QUICK_MAX['code_files']}", fix))
    measured = [p for p in changed if not p.endswith(".md")][:20]
    if routing.own_base(ctx.git) and measured:
        run = ctx.run(f"git diff --shortstat {routing.own_base(ctx.git)} -- {' '.join(measured)}")
        lines = sum(int(a or b) for a, b in SHORTSTAT.findall(str(run.tail or ""))) if run.exit_code == 0 else 0
        if lines > fmt.QUICK_MAX["lines"]:
            found.append(_find("fail", criterion, "", f"{lines} changed lines, over {fmt.QUICK_MAX['lines']}", fix))
    return found or [_ok(criterion)]


@dataclass(frozen=True, kw_only=True)
class _Environmental(CheckFinding):
    """A command that fails at the gate for a reason the code step cannot fix: it fails the same at the run's base,
    or no file the run changed is named in its output (ts-code-base, ts-code-touch). `record` is the fact the code
    gate keeps for it (ts-code-signature)."""

    record: str = ""
    detail: str = ""  # an extra evidence line (FTC-B3, FTC-B4, FTC-B5)
    answered: str = ""  # the digests of the answered names, for a failure by names that fits the record (FTC-B6)
    again: str = ""  # the line of the tests that failed once and passed once (FTC-B9)
    passed: tuple[str, ...] = ()  # those tests, which the findings beside this one name (FTC-B9)
    counts: str = ""  # `failed/passed again/failing at the base` of a command with read names (FTC-B13)


@dataclass(frozen=True, kw_only=True)
class _Named(CheckFinding):
    """A command that failed with a declared names reading, judged by its failing tests and not environmental
    (FTC-B3, FTC-B4); `detail` is its extra evidence line."""

    detail: str = ""
    again: str = ""
    passed: tuple[str, ...] = ()
    counts: str = ""


@dataclass(frozen=True, kw_only=True)
class _Answered(CheckFinding):
    """A command judged environmental at a later gate that passes on the code gate's record of the same failure, which
    a person answered `proceed` (ts-code-answered); the evidence names it after its first line."""

    again: str = ""
    passed: tuple[str, ...] = ()
    counts: str = ""


@dataclass(frozen=True, kw_only=True)
class _Passed(CheckFinding):
    """A command whose failing tests all passed the second run (FTC-B10): its message names the first of them;
    `again` is its evidence line."""

    again: str = ""
    passed: tuple[str, ...] = ()
    counts: str = ""


FIX_COMMAND = "fix the code or the test until the command exits 0"
FIX_NO_TIME = ("no time was left, so the cause is not known: do not change code for it; retry, or give the check more "
               "time")
NO_TIME = "the cause is not known because no time was left"
FIX_HANG = ("the command did not finish within its time limit: find out whether the change makes it hang or run "
            "longer (a test that waits, a loop, a lock) and fix that; if it does not, the check needs more time, "
            "not a code change")
HANG = "it was killed at its time limit and did not finish"  # ts-code-hang
NAMED_RUN_MAX = 10  # FTC-B7: more failing tests than this are not run by name
FIX_EMPTY = ("make the command run the tests it names: its runner ran no test (read the collection error or the "
             "usage line, and fix what it stopped at)")
FIX_MISSING = ("the code step cannot repair a runner that did not start: install the program or module, or correct "
               "the command's program, then answer the pause")
FIX_STANDS = ("the change cannot fix this: `proceed` stands for this command and failure at the run's later gates; "
              "`--set settings.base_failures=each_gate` asks at each gate")

# ts-code-empty: the last lines of a command that ran no test, unless they also count passed or failed tests
RAN_NOTHING = re.compile(r"no tests? (?:ran|found|collected)|collected 0 items|errors? during collection|^usage:|"
                         r"unrecognized arguments|file or directory not found|no test files|"
                         r"^\S*python[\d.]*: No module named [^\s'\"]", re.I | re.M)
RAN_SOME = re.compile(r"\b[1-9]\d* (?:passed|failed)\b", re.I)
SKIPPED = re.compile(r"\b[1-9]\d* (?:skipped|deselected|xfailed|xpassed)\b", re.I)
RAN_COUNT = re.compile(r"\b([1-9]\d*) (?:passed|failed)\b", re.I)
# RNS-B2: the interpreter's own line for a module it cannot find
MODULE_MISSING = re.compile(r"^\S*python[\d.]*: No module named ([^\s'\"]+)", re.I | re.M)
# ts-code-signature: failing test ids (pytest's summary lines, go's), else the first error line, its numbers left out
FAILED_ID = re.compile(r"^(?:FAILED|ERROR) +(\S+)|^--- FAIL: (\S+)", re.M)
BASE_FAILURES = "base_failures"  # the setting: `answer_once` (the default) or `each_gate` (ts-code-eachgate)
BASE_FACT = "base-failure-"


def _ran_nothing(tail: Any) -> bool:
    text = str(tail or "")
    return RAN_NOTHING.search(text) is not None and RAN_SOME.search(text) is None


def _skipped_unproven(tail: Any, given: int) -> bool:
    """FTC-B8: an output that says tests were skipped, deselected or expected to fail and does not show that each of
    the `given` tests passed or failed (the counts of passed and failed tests do not reach `given`)."""
    text = str(tail or "")
    return SKIPPED.search(text) is not None and sum(int(n) for n in RAN_COUNT.findall(text)) < given


def _missing_module(tail: Any) -> str | None:
    """The module an interpreter names as not found in the last lines, when they show no count of tests."""
    text = str(tail or "")
    found = MODULE_MISSING.search(text)
    return found.group(1) if found is not None and RAN_SOME.search(text) is None else None


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _signature(tail: Any) -> str:
    """A digest of the failing test ids the last lines name, else of their first error line with its numbers left out,
    else of their last line so; never the text itself (ts-code-signature)."""
    text = str(tail or "")
    ids = sorted({a or b for a, b in FAILED_ID.findall(text)})
    if ids:
        return _digest("\n".join(ids))
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    line = next((ln for ln in lines if "error" in ln.lower()), lines[-1] if lines else "")
    return _digest(re.sub(r"\d+", "0", line))


def _base_record(cmd: str, exit_code: Any, signature: str) -> str:
    return f"{_digest(cmd)} {exit_code} {signature} {cmd[:150]}"


NAMES_FACT = "base-names-"
NAMES_KEPT = 25  # answered names a record holds: 25 digests of 6 hex digits fit the engine's 200 characters
RECORDS_KEPT = 10  # commands that get a record pair: the engine keeps 20 facts


def _name_digest(name: str) -> str:
    return hashlib.sha256(name.encode("utf-8")).hexdigest()[:6]


def _answered_names(names: list[str]) -> str:
    """FTC-B6: the digests of the answered names, space separated; empty when the set does not fit the record."""
    return " ".join(_name_digest(n) for n in names) if len(names) <= NAMES_KEPT else ""


def _base_answered(ctx: Any, record: str, names: list[str] | None = None) -> str | None:
    """The key of the code gate's fact that holds `record`, read at a later gate while `base_failures` is not
    `each_gate` (ts-code-answered, ts-code-eachgate). The code gate's own facts are from an earlier attempt of its
    visit, which a person answered with `retry`, so it reads none. For a failure by names (`names`), the command and
    exit code must match and every failing name must be in the companion fact of the answered names (FTC-B6)."""
    if ctx.unit == "code" or (getattr(ctx, "settings", None) or {}).get(BASE_FAILURES) == "each_gate":
        return None
    held = (getattr(ctx, "facts", None) or {}).get("code") or {}
    if names is None:
        key = record.split(" ", 3)[:3]
        return next((k for k, v in held.items() if k.startswith(BASE_FACT) and str(v).split(" ", 3)[:3] == key), None)
    key = record.split(" ", 2)[:2]
    for k, v in held.items():
        if not k.startswith(BASE_FACT) or str(v).split(" ", 2)[:2] != key:
            continue
        companion = str(held.get(NAMES_FACT + k[len(BASE_FACT):]) or "").split()
        if companion and all(_name_digest(n) in companion for n in names):
            return k
    return None


def _named_in(tail: str, path: str) -> bool:
    return re.search(r"(?<![\w.-])" + re.escape(path) + r"(?![\w-])", tail) is not None


def _touches(ctx: Any, cmd: str, tail: str) -> str | None:
    """The first path the run changed that the command's last lines name, written from the repository root or from
    the folder the command ran in (ts-code-touch)."""
    folder = re.match(r"^cd\s+(\S+)\s*&&", cmd)
    prefix = folder.group(1).strip("/") + "/" if folder else ""
    for path in ctx.git.changed_paths:
        if _named_in(tail, path) or (prefix and path.startswith(prefix) and _named_in(tail, path[len(prefix):])):
            return str(path)
    return None


RUNNER_MISSING = "runner missing"  # the engine's reason for a command whose program is not on the machine


def _program_of(cmd: str) -> str:
    """The first word of a command, after a leading `cd <folder> &&`."""
    rest = re.sub(r"^\s*cd\s+\S+\s*&&\s*", "", cmd)
    words = rest.split()
    return words[0] if words else ""


def _runner_missing(cmd: str, what: str, criterion: str) -> CheckFinding:
    """RNS-B3: the environmental finding of a command whose runner did not start; `what` names the program or the
    module. It holds no record, so no fact stands for it (RNS-B4)."""
    message = f"`{cmd[:60]}`: the runner did not start: {what}"[:MESSAGE_LIMIT]
    detail = (f"`{cmd}`: the runner did not start: {what}; install it or correct the command's program, then answer "
              f"the pause")
    return _Environmental(status="fail", criterion=criterion, place=cmd[:80], message=message, fix=FIX_MISSING,
                          detail=detail)


def _no_time(run: Any) -> bool:
    """A run not made, or not finished, because no time was left (ts-code-notime)."""
    return bool(getattr(run, "turn_spent", False) or getattr(run, "timed_out", False)
                or (run.not_started and getattr(run, "reason", "") == "no time left"))


def _preview_left(ctx: Any, run: Any) -> bool:
    """ts-code-previewed: a run a preview left to the gate, or killed at its limit."""
    return bool(getattr(ctx, "preview", False) and (getattr(run, "left_to_gate", False)
                                                    or getattr(run, "timed_out", False)))


def _left_to_gate(criterion: str, place: str) -> CheckFinding:
    return _find("maybe", criterion, place, "the comparison of this failed command was left to the gate, which runs it "
                 "after the session; it is not previewed again")


def _not_started_message(run: Any) -> str:
    return ("not started because no time was left" if _no_time(run)
            else "the command did not start (refused, or out of time)")


def _names_line(cmd: str, names: list[str], at_base: frozenset[str] | set[str] = frozenset()) -> str:
    """FTC-B3: the evidence line of the tests `names` that stay failing. At most 5 are named, each clipped, those in
    `at_base` (found failing at the base) chosen last; the named are in output order, one in `at_base` said to fail
    there, and the others are counted."""
    chosen = [n for n in names if n not in at_base][:NAMES_SHOWN]
    chosen += [n for n in names if n in at_base][:NAMES_SHOWN - len(chosen)]
    shown = ", ".join(n[:NAME_LIMIT] + (" (fails at the base commit)" if n in at_base else "")
                      for n in names if n in chosen)
    others = len(names) - len(chosen)
    return f"`{cmd[:60]}`: failing at the gate: {shown}" + (f" and {others} others" if others > 0 else "")


def _named_run(ctx: Any, cmd: str, run: Any, names: list[str]) -> str | None:
    """FTC-B7: the command that runs the failing tests `names` by name, or `None` when they are not run so."""
    work = Path(ctx.workdir)
    if not 1 <= len(names) <= NAMED_RUN_MAX or any(n.split() != [n] or n.startswith("-") for n in names):
        return None
    text = traceability.run_named(work, cmd, names)
    end = traceability.declared_end(work, cmd)
    if text is None or end is None or _ran_nothing(run.tail):
        return None
    if end.exit_codes and run.exit_code not in end.exit_codes:
        return None
    if end.pattern is not None:
        found = [m.group(0) for m in re.finditer(end.pattern, str(run.tail or ""))]
        if not found:
            return None
        counted = [int(n) for text in found for n in re.findall(r"\b\d+\b", text)]
        if counted and max(counted) > len(names):  # FTC-B7: a failing test whose line was not read
            return None
    return None if getattr(ctx.resolve(text), "reason", None) else text


def _fix_files(ctx: Any, cmd: str, names: list[str]) -> str:
    """ts-code-fixfiles: `FIX_COMMAND` with the file of each of the at most 5 failing tests `names` (FTC-B3) that begins
    with the path of a file of the workspace, read from the folder of a leading `cd <folder> &&` or from the repository
    root, and the plain command that runs that file alone where the repository declares one (RCM-B12) and it fits
    the bound of a fix, after the call of the check preview once more. A name that begins with no such path lists no file."""
    work = Path(ctx.workdir)
    folder = re.match(r"^\s*cd\s+(\S+)\s*&&", cmd)
    listed: list[tuple[str, str]] = []
    for name in names[:NAMES_SHOWN]:
        path = name.split("::", 1)[0]
        inside = bool(path) and not os.path.isabs(path) and (work / (folder.group(1) if folder else "") / path).is_file()
        at_root = bool(path) and not os.path.isabs(path) and (work / path).is_file()
        if not (inside or at_root) or any(bare == f"`{path}`" for bare, _ in listed):
            continue
        # RCM-B12: the declared command that runs one test file, the file written from the repository root
        rooted = f"{folder.group(1).strip('/')}/{path}" if inside and folder else path
        alone = traceability.test_file_command(work, rooted) if inside or at_root else None
        listed.append((f"`{path}`", f"`{path}` (`{alone.command}`)" if alone else f"`{path}`"))
    if not listed:
        return FIX_COMMAND
    # the engine clips a finding's fix to 200 characters (CHK-B14) and a clip would cut a command in the middle: the
    # call of the preview comes first, then each file with its command while the whole fits, else the file alone, and
    # a file that does not fit is left out
    text = f"{FIX_COMMAND}; run these alone, then call the check preview once more: "
    shown: list[str] = []
    for bare, full in listed:
        for item in (full, bare):
            if len(text) + len(", ".join([*shown, item])) <= FIX_LIMIT:
                shown.append(item)
                break
    return text + ", ".join(shown) if shown else FIX_COMMAND


def _kept_reading(ctx: Any, cmd: str, run: Any) -> verification.SecondRun | None:
    """VCG-B2: at a later gate, what the second run of the reused gate run `run` read; the code gate runs its own."""
    if ctx.unit == "code" or not run.reused:
        return None
    return verification.read_second(Path(ctx.workdir), verification.run_identity(cmd, run))


def _by_name(ctx: Any, cmd: str, run: Any, criterion: str, pattern: Any, gate: list[str],
             text: str, kept: verification.SecondRun | None) -> CheckFinding | None:
    """FTC-B7 to FTC-B11, FTC-B17: the failing tests run a second time, and each that fails again run alone at the
    base; `None` when the second run counts nothing, so the whole command is compared. What `kept` holds of the same
    gate run is taken from it and not run again."""
    place = cmd[:80]
    label = f"`{cmd[:60]}`"
    head = f"{label} exit {run.exit_code} at the gate"
    identity = verification.run_identity(cmd, run)
    keep = not getattr(ctx, "preview", False)
    if kept is None:
        second = ctx.run(text, min_start_s=0, leave_out=_left_out(ctx))
        _tally(ctx, cmd, second)
        if _preview_left(ctx, second):
            return _left_to_gate(criterion, place)
        if second.not_started or second.timed_out or not second.finished:
            how = "did not start" if second.not_started else "did not finish"
            cause = f"{NO_TIME}; " if _no_time(second) else ""
            return _Named(status="fail", criterion=criterion, place=place, detail=_names_line(cmd, gate),
                          counts=f"{len(gate)}/0/none",
                          fix=FIX_NO_TIME if _no_time(second) else _fix_files(ctx, cmd, gate),
                          message=f"{head}: {cause}not compared: the second run {how}")
        found = set(traceability.failing_names(second, pattern))
        counted_some = (not _ran_nothing(second.tail) and not _skipped_unproven(second.tail, len(gate))
                        and (second.exit_code == 0 or bool(found.intersection(gate))))
        kept = verification.SecondRun(gate, sorted(found), counted_some, {})
        if keep:
            verification.record_second(Path(ctx.workdir), identity, kept)
    if not kept.counted:
        return None
    named = set(kept.named)
    stays = [n for n in gate if n in named]
    passed = [n for n in gate if n not in named]
    again = f"{label} exit {run.exit_code}: failed once and passed once: {_new_names(passed)}" if passed else ""
    if passed and not getattr(ctx, "preview", False):
        verification.record_flaky(Path(ctx.workdir), _task_id(ctx), passed)
    counted = f"{len(gate)}/{len(passed)}"
    once = tuple(passed)
    if not stays:
        return _Passed(status="pass", criterion=criterion, place=place, again=again, passed=once,
                       counts=f"{counted}/none", message=_passed_messages(once)[0])
    if not ctx.git.base:
        return _Named(status="fail", criterion=criterion, place=place, fix=_fix_files(ctx, cmd, stays), again=again,
                      passed=once, counts=f"{counted}/none", detail=_names_line(cmd, stays),
                      message=f"{head}: not compared: the run has no base commit")
    at_base, fresh, unmade, left = [], [], [], False
    for name in stays:
        if name in kept.at_base:
            (at_base if kept.at_base[name] else fresh).append(name)
            continue
        alone = traceability.run_named(Path(ctx.workdir), cmd, [name])
        one = ctx.run(alone, at_base=True, reuse=True, min_start_s=0)
        _tally(ctx, cmd, one)
        if _preview_left(ctx, one):
            left = True
        elif one.not_started or one.timed_out or not one.finished:
            unmade.append(one)
        elif one.exit_code != 0 and name in traceability.failing_names(one, pattern):
            at_base.append(name)
        else:
            fresh.append(name)
    if keep:
        verdicts = {**{n: True for n in at_base}, **{n: False for n in fresh}}
        verification.record_second(Path(ctx.workdir), identity, kept._replace(at_base=verdicts))
    counts = f"{counted}/{len(at_base) if at_base or fresh else 'none'}"
    if fresh:
        return _Named(status="fail", criterion=criterion, place=place, fix=_fix_files(ctx, cmd, fresh), again=again,
                      passed=once, counts=counts, detail=_names_line(cmd, stays, set(at_base)),
                      message=f"{head}: caused by the change: a failing test does not fail at the base commit")
    if left:
        return _left_to_gate(criterion, place)
    if unmade:
        how = "did not start" if unmade[0].not_started else "did not finish"
        cause = f"{NO_TIME}; " if any(map(_no_time, unmade)) else ""
        return _Named(status="fail", criterion=criterion, place=place, again=again, passed=once, counts=counts,
                      fix=FIX_NO_TIME if cause else _fix_files(ctx, cmd, stays),
                      detail=_names_line(cmd, stays, set(at_base)),
                      message=f"{head}: {cause}not compared: a run alone at the base commit {how}")
    return _environmental(
        ctx, cmd, run, criterion, stays,
        f"{head}: environmental: every test that stays failing fails alone at the base commit",
        f"{_names_line(cmd, stays)}; each fails at the base commit", again, counts, once)


def _environmental(ctx: Any, cmd: str, run: Any, criterion: str, gate_names: list[str] | None, message: str,
                   detail: str, again: str = "", counts: str = "", passed: tuple[str, ...] = ()) -> CheckFinding:
    """A failure that no step can change, or the code gate's answered record of it (ts-code-answered)."""
    place = cmd[:80]
    signature = _digest("\n".join(sorted(gate_names))) if gate_names is not None else _signature(run.tail)
    record = _base_record(cmd, run.exit_code, signature)
    held = _base_answered(ctx, record, gate_names)
    if held is not None:
        return _Answered(status="pass", criterion=criterion, place=place, again=again, passed=passed, counts=counts,
                         message=(
                             f"`{cmd[:60]}` exit {run.exit_code} at the gate and the base, as the code gate recorded "
                             f"(`{held}`, signature {record.split()[2]}): its `proceed` answer stands for the run"))
    return _Environmental(status="fail", criterion=criterion, place=place, message=message[:MESSAGE_LIMIT],
                          fix=FIX_STANDS, record=record, detail=detail, again=again, passed=passed, counts=counts,
                          answered=_answered_names(gate_names) if gate_names is not None else "")


def _compared(ctx: Any, cmd: str, run: Any, criterion: str) -> CheckFinding:
    """A command that finished with a non-zero exit at the gate. Where its failing tests can be run by name they are
    run a second time and, if they fail again, alone at the run's base commit; otherwise the whole command is compared
    with the base. A base run is asked for with reuse, so it is made once per visit (ts-code-spend, CHK-B20)."""
    place = cmd[:80]
    if run.not_started:  # RNS-B1: only a program the machine does not hold is compared
        if getattr(run, "reason", "") != RUNNER_MISSING:
            return _find("fail", criterion, place, _not_started_message(run),
                         FIX_NO_TIME if _no_time(run) else "")
        if not ctx.git.base:
            return _find("fail", criterion, place, f"`{cmd[:60]}`: not compared: the run has no base commit", FIX_COMMAND)
        base = ctx.run(cmd, reuse=True, at_base=True, min_start_s=run.duration_s)
        _tally(ctx, cmd, base)
        if _preview_left(ctx, base):
            return _left_to_gate(criterion, place)
        if base.not_started and getattr(base, "reason", "") == RUNNER_MISSING:
            return _runner_missing(cmd, f"program `{_program_of(cmd)}` is not on the machine", criterion)
        why = ("it did not start at the base commit for another reason" if base.not_started
               else "it started at the base commit")
        cause = f"{NO_TIME}; " if base.not_started and _no_time(base) else ""
        return _find("fail", criterion, place, f"`{cmd[:60]}`: {cause}not compared: its program is missing at the gate "
                     f"and {why}", FIX_NO_TIME if cause else FIX_COMMAND)
    pattern = traceability.names_pattern(Path(ctx.workdir), cmd)
    gate = traceability.failing_names(run, pattern) if pattern is not None else []
    kept = _kept_reading(ctx, cmd, run) if pattern is not None else None
    if kept is not None:  # the reused run may have no output file left, so its names are the kept ones
        gate = kept.gate
    if pattern is not None and (text := _named_run(ctx, cmd, run, gate)) is not None:
        settled = _by_name(ctx, cmd, run, criterion, pattern, gate, text, kept)
        if settled is not None:
            return settled
    there = "none"
    why = "not compared: the run has no base commit"
    verdict = "fail"
    detail = ""
    by_names = empty = False
    no_time = False
    old = "none"  # of the gate's failing tests, how many fail at the base; `none` when no base run judged
    if ctx.git.base:
        base = ctx.run(cmd, reuse=True, at_base=True, min_start_s=run.duration_s)
        _tally(ctx, cmd, base)
        if _preview_left(ctx, base):
            return _left_to_gate(criterion, place)
        there = "none" if base.exit_code is None else str(base.exit_code)
        only_codes = f"`{cmd[:60]}`: only exit codes were compared (no failing names are declared for this command)"
        no_time = (base.not_started or base.timed_out or not base.finished) and _no_time(base)
        cause = f"{NO_TIME}; " if no_time else ""
        if gate and not base.not_started and not base.timed_out and base.finished:
            old = str(len(set(gate) & set(traceability.failing_names(base, pattern))))
        if base.not_started:
            why = f"{cause}not compared: the command could not start at the base commit"
        elif base.timed_out or not base.finished:
            why = f"{cause}not compared: the command did not finish at the base commit"
        elif base.exit_code == 0:
            why = "caused by the change: the command exits 0 at the base commit"
        elif (base.exit_code == run.exit_code and (module := _missing_module(run.tail)) is not None
              and _missing_module(base.tail) == module):  # the base lacks it too: else the change removed it
            return _runner_missing(cmd, f"module `{module}` cannot be found by its interpreter", criterion)
        elif base.exit_code == run.exit_code and _ran_nothing(run.tail):
            at_base = ", nor at the base commit" if _ran_nothing(base.tail) else ""
            why = f"verified nothing: its last lines show that it ran no test{at_base}"
            empty = True
        elif pattern is not None:
            why, verdict, detail = _by_names(cmd, pattern, run, base)
            by_names = True
        elif base.exit_code == run.exit_code:
            why, verdict, detail = "environmental: it fails the same at the base commit", "environmental", only_codes
        elif (named := _touches(ctx, cmd, str(run.tail or ""))) is not None:
            why, detail = f"caused by the change: its output names the changed file {named}", only_codes
        else:
            why, verdict, detail = ("environmental: its output names no file the run changed", "environmental",
                                    only_codes)
    if not by_names and pattern is not None:  # FTC-B3, FTC-B4: the names whatever the base did
        if gate:
            detail = _names_line(cmd, gate)
        elif not empty:
            detail = f"`{cmd[:60]}`: no failing test was read at the gate"
    message = f"`{cmd[:60]}` exit {run.exit_code} at the gate, {there} at the base: {why}"
    if by_names:
        message = message[:MESSAGE_LIMIT]
    elif not gate:  # no output text beside the names
        message = f"{message}: {' '.join(str(run.tail or '').split())[-120:]}"
    counts = f"{len(gate)}/0/{old}" if gate else ""
    if verdict == "environmental":
        return _environmental(ctx, cmd, run, criterion, gate if by_names else None, message, detail, counts=counts)
    fix = FIX_NO_TIME if no_time else FIX_EMPTY if empty else _fix_files(ctx, cmd, gate) if gate else FIX_COMMAND
    return _Named(status="fail", criterion=criterion, place=place, message=message, fix=fix, detail=detail,
                  counts=counts)


MESSAGE_LIMIT = 200  # the engine clips a finding's message to 200 characters
NAME_LIMIT = 120  # a failing name in the evidence (FTC-B3)
NAMES_SHOWN = 5
FIX_LIMIT = 200  # the engine's bound on a finding's fix text (CHK-B14)


def _new_names(names: list[str], total: int | None = None) -> str:
    """FTC-B3: at most 5 names in the order the output first gave them, each clipped, then the count of the others
    of the `total` (the names given, when no total is)."""
    shown = ", ".join(n[:NAME_LIMIT] for n in names[:NAMES_SHOWN])
    others = (len(names) if total is None else total) - min(len(names), NAMES_SHOWN)
    return shown + (f" and {others} others" if others > 0 else "")


def _passed_messages(names: tuple[str, ...]) -> list[str]:
    """FTC-B9: the messages of the findings that name the tests passed on the second run: the names of FTC-B3 in their
    order, as many to a message as the engine keeps whole, then the count of the others. The command is their place."""
    out: list[str] = []
    room = MESSAGE_LIMIT - 20  # for the count of the others
    for name in (n[:NAME_LIMIT] for n in names[:NAMES_SHOWN]):
        if out and len(out[-1]) + len(name) + 2 <= room:
            out[-1] += f", {name}"
        else:
            out.append(f"failed once and passed once: {name}")
    if len(names) > NAMES_SHOWN:
        out[-1] += f" and {len(names) - NAMES_SHOWN} others"
    return out


def _by_names(cmd: str, pattern: Any, run: Any, base: Any) -> tuple[str, str, str]:
    """FTC-B1 to FTC-B5: `(why, verdict, detail)` of a failing command with a declared reading, decided by the sets of
    names whatever the two exit codes are. `detail` is the command's extra evidence line."""
    gate = traceability.failing_names(run, pattern)
    there = traceability.failing_names(base, pattern)
    label = f"`{cmd[:60]}`"
    if not gate:
        return ("no failing test was read: its output at the gate holds no name the declared reading finds", "fail",
                f"{label}: no failing test was read at the gate")
    if not there:
        return ("no failing test was read: its output at the base commit holds no name the declared reading finds",
                "fail", f"{_names_line(cmd, gate)}; no failing test was read at the base commit")
    old = set(there)
    fresh = [n for n in gate if n not in old]
    if fresh:  # the message names them too: a log that cuts the evidence short still says which test (OGT-AC31)
        return (f"caused by the change: {len(fresh)} failing at the gate and not at the base: "
                f"{_new_names(fresh, len(gate))}", "fail", _names_line(cmd, gate, old))
    only = len(old - set(gate))
    return ("environmental: every failing test at the gate also fails at the base commit", "environmental",
            f"{label}: {len(gate)} failing at the gate, {len(there)} at the base; every one at the gate also fails at "
            f"the base: {_new_names(gate)}; {only} fail at the base only")


def _task_id(ctx: Any) -> str:
    return str((ctx.request or {}).get("task_id") or "task")


def _left_out(ctx: Any) -> list[str]:
    """VCG-B1: the run's five notes, named by the task id in the folder of the triage note; read from nothing else."""
    task = _task_id(ctx)
    return verification.notes(task, verification.folder_of(checks.artifact_path(ctx, "triage_note")))


def _tally(ctx: Any, cmd: str, run: Any) -> None:
    """VCG-B5: one row for a process the command started (the run's base commit included); an answer from an earlier
    run, a command left to the gate and one that did not start count none."""
    if run.not_started or run.reused or getattr(run, "left_to_gate", False):
        return
    verification.record_start(Path(ctx.workdir), cmd, float(run.duration_s or 0.0), at_base=bool(run.at_base))


def _run_first(ctx: Any, commands: list[str]) -> list[str]:
    """VCG-B13: the run-first commands a gate runs, in the declared order: those the plan lists, and every one of a
    folder that has a long command in the plan."""
    work = Path(ctx.workdir)
    long_folders = {traceability.folder_of(c) for c in commands if traceability.is_long(work, c)}
    return [r.command for r in traceability.run_first(work) if r.command in commands or r.folder in long_folders]


def _run_commands(ctx: Any, plan: fmt.Plan, criterion: str, compare: bool = False, held: list[str] | None = None
                  ) -> tuple[list[CheckFinding], list[str]]:
    """The findings of the plan's verification commands and one evidence line per command: `reused` for a stored
    result, `run` for a started command, `not run` for one that did not start. Every command is asked for with the
    run's five notes left out of the question whether the tree changed (VCG-B1) and each start is added to the tally
    (VCG-B5). With `compare` (the code gate), a command that fails is judged by `_compared`: its failing tests are run
    a second time and each that fails again is run alone at the run's base commit, or the whole command is run at the
    base, and a failure that was there before the change is environmental. The run-first commands run first; one that fails keeps
    the long commands of its folder from starting (VCG-B14), which are added to `held` when it is given."""
    found = _commands(ctx, plan, criterion)
    if found:
        return found, [f"`{cmd}`: not run" for cmd in plan.commands]
    lines: list[str] = []
    leave_out = _left_out(ctx)
    first = _run_first(ctx, plan.commands)
    failed: dict[str, list[str]] = {}  # folder: its run-first commands that failed
    held_back: set[str] = set()  # the folders with a long command not started
    for cmd in first + [c for c in plan.commands if c not in first]:
        folder = traceability.folder_of(cmd)
        if cmd not in first and folder in failed and traceability.is_long(Path(ctx.workdir), cmd):
            lines.append(f"`{cmd}`: not run")
            held_back.add(folder)
            if held is not None:
                held.append(cmd)
            continue
        before = len(found)
        _run_one(ctx, cmd, criterion, compare, leave_out, found, lines)
        if cmd in first and any(f.status == "fail" for f in found[before:]):
            failed.setdefault(folder, []).append(cmd)
    for folder in (f for f in failed if f in held_back):  # VCG-B15
        named = ", ".join(f"`{c}`" for c in failed[folder])
        lines.append(f"The long commands of {f'`{folder}`' if folder else 'the root'} were not started because a "
                     f"run-first command of their folder failed: {named}")
    return found or [_ok(criterion)], lines


def _run_one(ctx: Any, cmd: str, criterion: str, compare: bool, leave_out: list[str], found: list[CheckFinding],
             lines: list[str]) -> None:
    """One command of `_run_commands`: its findings and its evidence line are added to `found` and `lines`."""
    run = ctx.run(cmd, reuse=True, leave_out=leave_out)
    _tally(ctx, cmd, run)
    if ctx.preview and getattr(run, "left_to_gate", False):  # the engine leaves it to the gate, so no failure here
        lines.append(f"`{cmd}`: not run")
        found.append(_find("maybe", criterion, cmd[:80], "the engine left this command to the gate, which runs it "
                           "after the session; it is not previewed again"))
        return
    if ctx.preview and run.timed_out:  # killed at its limit, not a failure of the change
        lines.append(f"`{cmd}`: run")
        found.append(_find("maybe", criterion, cmd[:80], "the command was killed at its limit in the preview; "
                           "the gate runs it after the session"))
        return
    if run.not_started:
        lines.append(f"`{cmd}`: not run")
        if compare and getattr(run, "reason", "") == RUNNER_MISSING:  # RNS-B1
            found.append(_compared(ctx, cmd, run, criterion))
        else:
            found.append(_find("fail", criterion, cmd[:80], _not_started_message(run),
                               FIX_NO_TIME if _no_time(run) else ""))
        return
    lines.append(f"`{cmd}`: {'reused' if run.reused else 'run'}")
    if compare and run.finished and run.exit_code not in (0, None):
        verdict = _compared(ctx, cmd, run, criterion)
        found.append(verdict)
        named = _passed_messages(getattr(verdict, "passed", ()))  # FTC-B9: named apart from the failing ones
        for message in named[1:] if isinstance(verdict, _Passed) else named:  # a passed verdict holds the first
            found.append(_find("pass", criterion, cmd[:80], message))
    elif run.timed_out or not run.finished or run.exit_code != 0:
        found.append(_unfinished_at_gate(ctx, cmd, run, criterion, compare))


def _unfinished_at_gate(ctx: Any, cmd: str, run: Any, criterion: str, compare: bool) -> CheckFinding:
    """A command that did not finish at the gate, or one that failed where nothing is compared (ts-code-evidence)."""
    pattern = traceability.names_pattern(Path(ctx.workdir), cmd)
    names = traceability.failing_names(run, pattern) if pattern is not None else []
    note = "not compared with the base commit: it did not finish at the gate; " if compare else ""
    if run.timed_out:  # ts-code-hang: the gate's own run was killed; no run was left unmade for lack of time
        note = f"{'not compared with the base commit: ' if compare else ''}{HANG} at the gate; "
    detail = ""
    if pattern is not None:
        detail = (_names_line(cmd, names) if names
                  else f"`{cmd[:60]}`: no failing test was read at the gate")
    tail = "" if names else ": " + " ".join(str(run.tail or "").split())[-120:]
    return _Named(status="fail", criterion=criterion, place=cmd[:80], message=f"{note}exit {run.exit_code}{tail}",
                  fix=FIX_HANG if run.timed_out else FIX_COMMAND, detail=detail,
                  counts=f"{len(names)}/0/none" if names else "")


def _verify(ctx: Any, plan: fmt.Plan, criterion: str, compare: bool = False) -> list[CheckFinding]:
    return _run_commands(ctx, plan, criterion, compare)[0]


def _refused_removals(ctx: Any, criterion: str) -> tuple[list[CheckFinding], set[str]]:
    """One environmental finding for each removal row the script refused (FRM-B6), naming the path and the reason,
    and the ids of those rows, which the changed-file finding leaves out."""
    refused = removal.refused(Path(ctx.workdir))
    found: list[CheckFinding] = [
        _Environmental(status="fail", criterion=criterion, place=str(r.get("path", "")),
                       message=f"row `{r.get('row', '')}`: the file `{r.get('path', '')}` cannot be removed: "
                               f"{r.get('reason', '')}") for r in refused]
    return found, {str(r.get("row", "")) for r in refused}


WITHOUT = "ts-code-without"
FIX_WITHOUT = ("make the test fail without the change: assert what the change does; a test that guards behaviour the "
               "change must not alter is marked in the `Guard` column of its plan row")
STATE_ROOT = ".tempergraph/"


def _test_side(ctx: Any) -> list[str]:
    """PTB-B2: the files of the run's change that the workspace holds and that are test files or declared helpers."""
    work = Path(ctx.workdir)
    helpers = traceability.test_helpers(work)
    out: set[str] = set()
    for path in ctx.git.changed_paths:
        parts = str(path).split("/")
        if str(path).startswith(STATE_ROOT) or not (work / str(path)).is_file():
            continue
        if any(d in TEST_DIRS for d in parts[:-1]) or TEST_FILE.match(parts[-1]) or traceability.is_helper(helpers, str(path)):
            out.add(str(path))
    return sorted(out)


def _names_file(cmd: str, file: str) -> bool:
    """A command names a file when one of its words is the file's path from the root or, after a leading
    `cd <folder> &&`, from that folder."""
    folder = IN_FOLDER_PATH.match(cmd)
    words = (cmd[folder.end():] if folder else cmd).split()
    prefix = folder.group(1).strip("/") + "/" if folder else ""
    return file in words or bool(prefix and file.startswith(prefix) and file[len(prefix):] in words)


ARGUMENT_REFUSAL = "the plan's command carries an argument that is not the file"


class _Refusal(NamedTuple):
    """PTB-B15: the plan's command for a file that no base run may use, and why."""
    reason: str


def _plan_command(work: Path, cmd: str, file: str) -> str | _Refusal | None:
    """PTB-B15: a proof-table command that names `file`, when every word after the declared runner it starts with is
    the file's path (a lone `--` before it allowed); a refusal when not; `None` when it does not name the file."""
    if not _names_file(cmd, file):
        return None
    folder = IN_FOLDER_PATH.match(cmd)
    rest = cmd[folder.end():] if folder else cmd
    where = posixpath.normpath(folder.group(1)) if folder else "."
    prefix = "" if where == "." else where + "/"
    runners = traceability._texts(traceability._commands_doc(work), "commands")
    fits = [c for c in runners if rest == c or rest.startswith(c + " ")]
    if not fits or (prefix and not file.startswith(prefix)):  # a folder that does not hold the file runs another file
        return _Refusal(ARGUMENT_REFUSAL)
    after = rest[len(max(fits, key=len)):].split()
    if after[:1] == ["--"]:
        after = after[1:]
    return cmd if len(after) == 1 and after[0] == file[len(prefix):] else _Refusal(ARGUMENT_REFUSAL)


def _file_command(ctx: Any, plan: fmt.Plan, file: str) -> str | _Refusal | None:
    """PTB-B3, PTB-B15: the declared command that runs `file`, else the command of a proof-table row that has it as
    its test and names it, when its words after the runner are the file alone."""
    got = traceability.test_file_command(Path(ctx.workdir), file)
    if got is not None:
        return got.command
    for _, test, cmd in plan.proof:
        if test == file and (found := _plan_command(Path(ctx.workdir), cmd, file)) is not None:
            return found
    return None


def _row_ids(row: fmt.Row) -> list[str]:
    return fmt.ANY_ID.findall(row.proves) or [f"AC {n}" for n in sorted(fmt.task_criteria(row.proves))]


def _unfinished(run: Any) -> str | None:
    """The reason a base run did not run to its end, read before any exit code (PTB-B7); None when it did."""
    if getattr(run, "left_to_gate", False):
        return "the engine leaves the run to the gate"
    if run.turn_spent:
        return "the run was given no turn"
    if run.not_started:
        return str((run.extra or {}).get("refused") or "the run could not start (refused, no base commit or no program)")
    if run.timed_out:
        return "the run was killed at its limit"
    if not run.finished:
        return "the run did not finish (ended by a signal)"
    if run.exit_code is None:
        return "the run holds no exit code"
    return None


# PTB-B13, PTB-B14, PTB-B19, PTB-B20: the readings of a base run that ran to its end (its own, so that
# `RAN_NOTHING`, `RAN_SOME` and `_ran_nothing` stay as the gate's other checks read them)
BASE_NO_TEST = re.compile(RAN_NOTHING.pattern, RAN_NOTHING.flags)
BASE_COUNTED = re.compile(r"\b[1-9]\d* (?:passed|failed)\b", re.I)
BASE_FAILED = re.compile(r"\b[1-9]\d* failed\b", re.I)
BASE_IMPORT = re.compile(r"ImportError|ModuleNotFoundError|Cannot find module")
FAILS, PASSES, UNVERIFIED = "fails without the change", "passes without the change", "not verified"
NO_PYTHON_PATH = "the base run may have used the changed source: no `python_path` is declared"
BASE_PROOF = "Base proof:"
BASE_PROOF_LEFT = "The proof that each of them fails without the change is made at the landing review."
SOURCE_SENTENCE = "A base run sees whatever source its command's environment gives it."


def _base_verdict(ctx: Any, file: str, run: Any) -> tuple[str, str, str]:
    """The verdict of a base run, its reason (for `not verified`) and whether tests ran (`yes`, `no`, `not shown`):
    PTB-B13 (ran no test), PTB-B14 (an import error), PTB-B19 (a test failed) and PTB-B20 (a failing run that shows
    no failed test), where a declared reading of the runner (RCM-B15) decides what a failed test is."""
    why = _unfinished(run)
    if why is not None:
        return UNVERIFIED, why, "not shown"
    tail = str(run.tail or "")
    if run.exit_code != 0 and BASE_IMPORT.search(tail) is not None:  # PTB-B13 leaves the runs PTB-B14 reads
        return UNVERIFIED, "it ended at an import error", "not shown"
    if BASE_NO_TEST.search(tail) is not None and BASE_COUNTED.search(tail) is None:
        return UNVERIFIED, "it ran no test", "no"
    if run.exit_code == 0:
        return PASSES, "", "yes" if BASE_COUNTED.search(tail) is not None else "not shown"
    reading = traceability.test_file_failures(Path(ctx.workdir), file)
    if reading is None:
        failed = BASE_FAILED.search(tail) is not None
    else:
        failed = ((not reading.exit_codes or run.exit_code in reading.exit_codes)
                  and (reading.pattern is None or re.search(reading.pattern, tail) is not None))
    if failed:
        return FAILS, "", "yes"
    return UNVERIFIED, "nothing shows a test ran", "not shown"


def _shown_command(work: Path, cmd: str, file: str) -> str:
    """The command of a base run as the evidence shows it: the declared command up to the file, else the proof
    table's command up to its runner; never an argument."""
    got = traceability.test_file_command(work, file)
    if got is not None:
        arg = file[len(got.folder) + 1:] if got.folder else file
        return got.command[:-len(arg)].strip() if got.command.endswith(arg) else got.command
    doc = traceability._commands_doc(work)
    runners = traceability._texts(doc, "commands")
    folder = IN_FOLDER_PATH.match(cmd)
    head, rest = (cmd[:folder.end()], cmd[folder.end():]) if folder else ("", cmd)
    fits = [c for c in runners if rest == c or rest.startswith(c + " ")]
    return " ".join((head + (max(fits, key=len) if fits else rest.split(" ", 1)[0])).split())


def _base_runs(ctx: Any, plan: fmt.Plan, quick: bool, verify_failed: bool = False
               ) -> tuple[list[CheckFinding], list[str]]:
    """ts-code-without (PTB-B1 to PTB-B12, PTB-B15, PTB-B18, PTB-B21): the base run of each proving test file, its
    findings and evidence lines, the `Base proof:` line first among them. After a failed verification command no
    command is run."""
    def na(why: str) -> tuple[list[CheckFinding], list[str]]:
        return [_find("n_a", WITHOUT, message=why)], []

    if quick:
        return na("the run is on the quick lane")
    rows = [r for r in plan.rows if r.kind == "test" and r.file]
    if not any(r.kind == "test" for r in plan.rows):
        return na("the plan has no row of kind `test`")
    if verify_failed:
        return na("a verification command failed")
    work = Path(ctx.workdir)
    files = list(dict.fromkeys(r.file for r in rows))
    commands = {f: c for f in files if (work / f).is_file() and (c := _file_command(ctx, plan, f))}
    if not commands:
        return na("no command that runs one test file")
    found: list[CheckFinding] = []
    lines = [f"Exemption (guard): `{r.file}` proves {', '.join(_row_ids(r))}: {r.guard}" for r in rows if r.guard]
    overlay, declared = _test_side(ctx), traceability.python_path(work)
    counted: dict[str, tuple[str, str]] = {}  # PTB-B21: the verdict and reason of each file a row without a guard proves
    for f in files:
        asked = [r for r in rows if r.file == f and not r.guard]
        refused = commands.get(f)
        if refused is None or isinstance(refused, _Refusal):
            why = refused.reason if refused is not None else (
                "no command runs it" if (work / f).is_file() else "the file is missing")
            if refused is not None:
                lines.append(f"`{f}` at the base: not run: {UNVERIFIED}: {why}")
            else:
                lines.append(f"`{f}` at the base: not run ({why})")
            if asked:
                counted[f] = (UNVERIFIED, why)
            continue
        command: str = refused
        run = ctx.run(command, at_base=True, overlay=overlay, python_path=declared or [], reuse=True, min_start_s=0)
        _tally(ctx, command, run)
        state = "reused" if run.reused else "not run" if run.not_started or getattr(run, "left_to_gate", False) else "run"
        verdict, why, ran = _base_verdict(ctx, f, run)
        if verdict == PASSES:
            if declared is None:
                verdict, why = UNVERIFIED, NO_PYTHON_PATH
            else:
                found += [_find("fail", WITHOUT, f, f"`{f}` proves {', '.join(_row_ids(r))} and passes without the change",
                                FIX_WITHOUT) for r in asked]
        if asked:
            counted[f] = (verdict, why)
        code = "none" if run.exit_code is None else str(run.exit_code)
        lines.append(f"`{f}` at the base: {state}: command `{_shown_command(work, command, f)}`, {len(overlay)} "
                     f"files laid, exit {code}, tests ran {ran}, " + (f"{UNVERIFIED}: {why}" if verdict == UNVERIFIED else verdict))
    if declared is None:
        lines.append(SOURCE_SENTENCE)
    tally = [v for v, _ in counted.values()]
    proof = (f"{BASE_PROOF} {tally.count(FAILS)} fail without the change, {tally.count(PASSES)} pass, "
             f"{tally.count(UNVERIFIED)} not verified")
    named = "; ".join(f"`{f}` ({why})" for f, (v, why) in counted.items() if v == UNVERIFIED)
    lines.insert(0, f"{proof}: {named} {BASE_PROOF_LEFT}" if named else proof)
    return found or [_ok(WITHOUT)], lines


def _with_adjustment(evidence: str, ctx: Any, gate: str) -> str:
    """CTD-B2, CTD-B4 to CTD-B7: the evidence of a gate with the block that tells its judge of the thread's adjustment
    after it; the evidence as it is for a thread that continues none."""
    block = continued.evidence_block(ctx, gate)
    return f"{evidence}\n{block}" if block and evidence else (block or evidence)


# VCG-B6: the criteria of `code_check` that read only the plan, the report, the session's record, the git state and
# files, and start no process but read-only git, so they are decided before any verification command starts.
# `ts-code-rows` and `ts-code-changed` come first in `code_check`, then the rest in the block before `_run_commands`.
# `ts-code-proof` (the collection command), `ts-code-without` (the base runs) and `ts-code-covered` (kept after the
# commands) are decided after them.
NEEDS_NO_COMMAND = ("ts-code-rows", "ts-code-changed", "ts-code-named", "ts-code-order", "ts-code-lane",
                    "ts-code-ruleread", "ts-code-commit", "ts-code-leads")
# VCG-B7: the criteria of `outcome_check` decided before `ts-verify`; a failure of one keeps every command from starting.
OUTCOME_NEEDS_NO_COMMAND = ("ts-committed", "ts-spec-form", "ts-spec-cap", "ts-spec-links", "ts-spec-fresh",
                            "ts-traced")
NOT_STARTED = ("The verification commands were not started because a criterion that needs no verification command "
               "failed: ")


def _withheld(ctx: Any, plan: fmt.Plan, head: list[CheckFinding], lead_found: list[CheckFinding],
              order_found: list[CheckFinding], named_found: list[CheckFinding], lane_found: list[CheckFinding],
              ruleread_found: list[CheckFinding], commit_found: list[CheckFinding], *, read: bool = True) -> Any:
    """VCG-B6 to VCG-B11: the result of a code check that started no verification command because a criterion that
    needs none failed: each command `not run`, one line naming the failing criteria, the verification criterion and
    the three decided after the commands left undecided, no list of passed commands and no `Base proof:` line."""
    decided = head + lead_found + order_found + named_found + lane_found + ruleread_found + commit_found
    failing = list(dict.fromkeys(str(f.criterion) for f in decided if f.status == "fail"))
    lines = [f"`{cmd}`: not run" for cmd in plan.commands] + [NOT_STARTED + ", ".join(failing)]
    left = "not decided on this attempt: no verification command was started"
    found = (head + [_find("maybe", "ts-code-verify", message="the verification commands were not run on this attempt")]
             + lead_found + order_found + named_found + [_find("n_a", "ts-code-proof", message=left)] + lane_found
             + [_find("n_a", "ts-code-without", message=left), _find("n_a", "ts-code-covered", message=left)]
             + ruleread_found + commit_found)
    verification.clear_base_proof(Path(ctx.workdir))
    if any(f.status == "fail" and not isinstance(f, _Environmental) for f in found):
        found = [replace(f, status="maybe") if isinstance(f, _Environmental) else f for f in found]
    # an unfinished plan reads nothing and runs nothing (PHC-B13): its early return passes `read=False`
    res = _result(ctx, found, plan, reading=_reading_lines(ctx) if read else None, commands=lines,
                  step="code" if read else None)
    res.evidence = _with_adjustment(res.evidence, ctx, "code")
    res.facts = _base_facts(ctx, res, found)
    return res


def code_check(ctx: Any) -> Any:
    """ts-code-rows, ts-code-changed, ts-code-verify, ts-code-proof, ts-code-lane, ts-code-commit,
    ts-code-ruleread, ts-code-order, ts-code-named, ts-code-leads, ts-code-covered, ts-code-without.

    ts-code-without (PTB-B1 to PTB-B12): after the marks pass, each proving test file that has a command (declared, or
    the proof table's that names it) is run once at the run's base commit with the change's test-side files laid
    over it, the declared `python_path` and reuse; a file that passes there fails the criterion unless its row has
    `Guard` text (listed as an exemption). A run that did not run to its end, and a pass with no `python_path`
    declared, is `not verified`: it draws no finding and its proof is left to the landing review. The quick lane, a
    plan with no test row and a repository with no command for any proving file grade the criterion not applicable.
    Each start is added to the tally.

    ts-code-covered (FSI-B9): a `maybe` finding, which fails nothing, for each changed file that a test of a spec the
    run did not touch reads, naming the spec, the file and the test.

    ts-code-proof: where the repository's declared collection can be read, a criterion a test row proves is proved
    only by a collected test of the row's file that is not skipped (TRM-B6); otherwise the file is read by id. The
    evidence says whether a matrix was built.

    ts-code-leads: a `maybe` finding, which fails nothing, for each test the change adds or edits that replaces a
    function a changed source file defines or writes by hand a file that source writes and calls none of its
    writers; read from the test files and the code alone, never from the report. The evidence's `Criterion tests:`
    line lists each test that proves each criterion, marks the only proof and marks a lead.

    ts-code-named: the report's Rows table (every lane) has a row for each acceptance criterion whose Note names a
    test (`path::name`) that a test file of the workspace holds, carrying the criterion and not skipped, or gives a
    reason of three words or more outside the code spans; what the Note says of how the test enters decides
    nothing. A criterion that has neither fails with the message of its own condition: no row, no code span, file or
    test not found, test without the literal criterion id, test skipped.

    After the phases (a commit of the run names the step `phase`) the evidence holds the changed paths as two
    lists counted from the code step's entry (PHC-B19); any other run keeps the one line counted from the base.

    The marks come first: a plan with a row not marked completed goes back to the code step at once, with no
    command run. Marks are claims, so a marked plan is then verified as before, and each marked row's file must
    be among the paths the run changed. Every verification command is run here whatever the step reported; one that
    fails has its failing tests run again by name and each that fails again run alone at the run's base commit (the
    whole command is run there only where the names cannot be used), and a failure that was there before the change
    escalates.

    In a preview (the session's own call of the check, before its report is handed over and before the commit
    that follows it) the marks still come first, and the commands run; the report's headings and the quick lane's
    `done` rows are not read for failures, but ts-code-named is decided from the file `<task id>.report.md` that
    the triage note's folder holds, whether or not the state holds a report path (ts-code-previewnamed), and gives
    no failure while the folder holds none; the uncommitted tree is no failure. What the package does with the session's own run is no finding of this
    check: the package's tests prove it. A marked removal row whose file is still in the
    workspace is no failure of ts-code-changed in a preview, because the workflow removes the file after the session
    (FRM-B7); the gate fails it. A removal the script refused is an environmental finding (FRM-B6)."""
    plan, path = _plan(ctx)
    if plan is None:
        return checks.result([_find("fail", "ts-code-rows", path, "the plan cannot be read")])
    report, report_path = _read(ctx, "code_report")
    quick = _quick(ctx) is not None
    found: list[CheckFinding] = []
    if report is None:
        if not ctx.preview:
            found.append(_find("fail", "ts-code-rows", report_path, "the code report cannot be read",
                               "write the report and name its path"))
    else:
        found += [_find("fail", "ts-code-rows", report_path, f"section `## {h}` is missing or out of order",
                        f"add `## {h}`") for h in fmt.headings_missing(report, fmt.REPORT_HEADINGS) if not ctx.preview]
    if not plan.rows:
        found.append(_find("fail", "ts-code-rows", path, "the plan has no task row"))
    elif quick:  # no plan to mark: the report's rows, one per acceptance criterion
        status = fmt.parse_report(report or "")
        found += [_find("fail", "ts-code-rows", report_path, f"row `{r.id}` is not marked `done` in the report",
                        "finish the row, or say which earlier output makes it impossible")
                  for r in plan.rows if status.get(r.id) != "done" and not ctx.preview][:10]
    else:
        found += _marks(plan, "ts-code-rows", path, done=True)
    if any(f.status == "fail" for f in found):  # an unfinished plan: nothing is run on it (VCG-B6)
        tail = [] if ctx.preview else [_committed(ctx, "ts-code-commit")]
        if _commands(ctx, plan, "ts-code-verify"):  # a refused list stays first (VCG-B3, VCG-B12)
            return _result(ctx, found + tail, plan)
        return _withheld(ctx, plan, found, [], [], [], [], [], tail, read=False)
    found.append(_ok("ts-code-rows", report_path if quick else path))
    if quick or not routing.own_base(ctx.git):
        found.append(_find("n_a", "ts-code-changed", message="the quick lane has no plan to mark" if quick else
                           "no base commit to compare with"))
    else:
        changed = set(ctx.git.changed_paths)
        env, skip = _refused_removals(ctx, "ts-code-changed")

        def _pending(r: fmt.Row) -> bool:  # FRM-B7: removed after the session, so still there in a preview
            return ctx.preview and r.kind == "remove" and (Path(ctx.workdir) / r.file.strip("`")).exists()

        found += env + [_find("fail", "ts-code-changed", r.file, f"row `{r.id}` is marked completed but its file is "
                              "not in the run's own change","make the row's change, or clear its mark and say why")
                        for r in plan.rows if r.file and r.file not in changed and r.id not in skip
                        and not _pending(r) and not _removed(ctx, r)][:10] or [_ok("ts-code-changed", path)]
    # VCG-B6: the criteria that need no verification command are decided before any command starts (NEEDS_NO_COMMAND)
    leads = _leads(ctx)  # its git runs are asked for with reuse
    lead_found = _lead_findings(leads, "ts-code-leads")
    order_found = _test_first(ctx, plan, "ts-code-order")
    named_text, named_path = _preview_report(ctx) if ctx.preview else (report, report_path)
    named_found = (_named(ctx, plan, named_text, "ts-code-named")[:12] or [_ok("ts-code-named", named_path)]
                   if named_text is not None else [])
    lane_found = _lane(ctx, "ts-code-lane")
    ruleread_found = _ruleread(ctx, "code", "ts-code-ruleread")
    commit_found = [] if ctx.preview else [_committed(ctx, "ts-code-commit")]
    decided = found + lead_found + order_found + named_found + lane_found + ruleread_found + commit_found
    if any(f.status == "fail" for f in decided) and not _commands(ctx, plan, "ts-code-verify"):
        return _withheld(ctx, plan, found, lead_found, order_found, named_found, lane_found, ruleread_found,
                         commit_found)
    held: list[str] = []  # VCG-B14: the long commands a failed run-first command kept from starting
    verified, lines = _run_commands(ctx, plan, "ts-code-verify", compare=True, held=held)
    found += verified
    base_found, base_lines = _base_runs(ctx, plan, quick, any(f.status == "fail" for f in verified))
    left = "not decided on this attempt: a run-first command failed and a long command was held back"
    if held:  # VCG-B10: not decided, save that PTB-B18 may grade the base runs not applicable
        base_found = [_find("n_a", WITHOUT, message=left)]
    found += base_found
    lines += base_lines
    proof_line = next((ln for ln in base_lines if ln.startswith(BASE_PROOF)), None)
    if proof_line is not None:  # JRD-B16: kept for the review check; never outlives its check
        verification.write_base_proof(Path(ctx.workdir), proof_line)
    else:
        verification.clear_base_proof(Path(ctx.workdir))
    reading = _reading_lines(ctx)  # its git run is reused on an unchanged tree
    matrix_lines: list[str] = []
    proof, links = (([_find("n_a", "ts-code-proof", message=left)], []) if held else
                    _proof(ctx, plan, "ts-code-proof", leads, check="code", lines=matrix_lines))
    found += lead_found + order_found + named_found
    found += proof + lane_found
    found += ([_find("n_a", "ts-code-covered", message=left)] if held else
              _covered_lead(ctx, plan, "ts-code-covered"))
    found += ruleread_found + commit_found
    if any(f.status == "fail" and not isinstance(f, _Environmental) for f in found):
        # ts-code-mixed: the step retries, so the retry lists only what it can fix; the environmental command stays
        # in the evidence
        found = [replace(f, status="maybe") if isinstance(f, _Environmental) else f for f in found]
    res = _result(ctx, found, plan, links, reading=reading, commands=lines, step="code", matrix=matrix_lines,
                  placed=_place_lines(ctx, plan, links))
    res.evidence = _with_adjustment(res.evidence, ctx, "code")
    res.facts = {**_base_facts(ctx, res, found), **_count_facts(ctx, res, found)}  # the records first (20 facts)
    if not ctx.preview and not any(f.status == "fail" for f in verified):  # VCG-B4: the list this pass passed
        res.facts = {**res.facts, **verification.list_facts(plan.commands)}
    return res


def _base_facts(ctx: Any, res: Any, found: list[CheckFinding]) -> dict[str, str]:
    """ts-code-signature: the facts of an environmental result of the code gate, one for each command judged
    environmental, which a `proceed` answer to its pause stands for at the later gates of the run (ts-code-answered)."""
    if not res.environmental or ctx.preview:
        return {}
    facts: dict[str, str] = {}
    for n, f in enumerate(_recorded(found), start=1):
        facts[f"{BASE_FACT}{n}"] = f.record
        # the answered digests, then the command's counts: that token is no digest, so `_base_answered` skips it
        held = " ".join(x for x in (f.answered, f"counts={f.counts}" if f.counts else "") if x)
        if held:
            facts[f"{NAMES_FACT}{n}"] = held
    return facts


def _recorded(found: list[CheckFinding]) -> list[_Environmental]:
    """The environmental commands that get a record."""
    return [f for f in found if isinstance(f, _Environmental) and f.record][:RECORDS_KEPT]


def _count_facts(ctx: Any, res: Any, found: list[CheckFinding]) -> dict[str, str]:
    """FTC-B13: the counts of each failed command with read names that has no record to hold them, as facts
    `failing-tests-<n>` of whole entries within 200 characters. `res` is None at a gate that records nothing."""
    if ctx.preview:
        return {}
    recorded = {id(f) for f in _recorded(found)} if res is not None and res.environmental else set()
    lines: list[str] = []
    for f in found:
        counts = getattr(f, "counts", "")
        if not counts or id(f) in recorded:
            continue
        failed, again, base = counts.split("/")
        entry = f"failed={failed} passed_again={again} base={base} {f.place[:60]}"
        if lines and len(lines[-1]) + 2 + len(entry) <= 200:
            lines[-1] = f"{lines[-1]}; {entry}"
        else:
            lines.append(entry)
    return {f"failing-tests-{n}": line for n, line in enumerate(lines, start=1)}


# ---------------------------------------------------------------------------------------------
# phase


def phase_check(ctx: Any) -> Any:
    """ts-phs-rows, ts-phs-changed, ts-phs-proof, ts-phs-order, ts-phs-commit: one attempt of one phase item, read on
    the rows of that phase only (PHC-B6 to PHC-B8). No finding names a row of another phase, and none names a step to go
    back to: the gate's lines back to the expand and plan steps are the judge's and the session's (PHC-B14, PHC-B20),
    and the checks of the whole change stay with the code gate (PHC-B13). Its evidence
    sorts the changed paths in two lists for the judge: those changed since the phase step was entered and those only
    earlier steps changed, each with its steps (PHC-B16, PHC-B17)."""
    text, path = _read(ctx, "phases")
    if text is None:
        return checks.result([_find("fail", "ts-phs-rows", path, "the expanded plan cannot be read",
                                    "keep the plan at its path")])
    whole = fmt.parse_plan(text)
    if ctx.item is None:  # no item (a fixture run of the check): the rows of the whole plan stand as one phase
        phase, label = fmt.Plan(rows=list(whole.rows), phases=list(whole.phases)), "the plan"
    else:
        block = next((b for b in routing.phase_blocks(text) if b.id == ctx.item), None)
        if block is None:
            return checks.result([_find("fail", "ts-phs-rows", path, f"the plan has no phase for the item `{ctx.item}`",
                                        "keep the phase headings of the plan as they are")])
        phase = fmt.Plan(rows=[r for r in whole.rows if r.phase == block.heading], phases=[block.heading])
        label = _phase_label(block.heading)
    found: list[CheckFinding] = []
    if not phase.rows:
        found.append(_find("fail", "ts-phs-rows", label, f"{label} has no task row", "do not change the plan's rows"))
    bad = [(r, fmt.DONE_MARK.match(r.completed)) for r in phase.rows]
    found += [_find("fail", "ts-phs-rows", r.id, f"row `{r.id}` of {label} is not marked completed" if not r.completed
                    else f"row `{r.id}` is marked `{r.completed}`; a mark is `✓ YYYY-MM-DD`",
                    "build the row, then mark it `✓ <date>` in its Completed cell") for r, m in bad if m is None]
    found += [] if any(f.status == "fail" for f in found) else [_ok("ts-phs-rows", label)]
    base = routing.own_base(ctx.git)
    if not base:
        found.append(_find("n_a", "ts-phs-changed", message="no base commit to compare with"))
    else:
        changed = set(ctx.git.changed_paths)
        marked = [r for r, m in bad if m is not None]
        # KMK-B8: the paths count from the run's base commit, so a mark kept from an earlier visit stands by its file
        env, skip = _refused_removals(ctx, "ts-phs-changed")
        found += env + [_find("fail", "ts-phs-changed", r.file, f"row `{r.id}` is marked completed but its file is "
                              "not in the run's own change","make the row's change, or clear its mark and say why")
                        for r in marked if r.file and r.file not in changed and r.id not in skip
                        and not _removed(ctx, r)] or [_ok("ts-phs-changed", label)]
    matrix_lines: list[str] = []
    found += _proof(ctx, phase, "ts-phs-proof", check="phase", specs=whole.specs, lines=matrix_lines)[0]
    found += _test_first(ctx, phase, "ts-phs-order")
    found.append(_committed(ctx, "ts-phs-commit"))
    return _result(ctx, found, phase, step="phase", matrix=matrix_lines)


# ---------------------------------------------------------------------------------------------
# the outcome gate


def _docs_only(ctx: Any) -> bool:
    return _value(ctx, "route") == "discovery-only"


def _at_ref(ctx: Any, ref: str, path: str) -> str | None:
    """The file as it is at a commit; None when the commit has no such file or it cannot be read."""
    if not ref:
        return None
    run = _run_read(ctx, f"git show {ref}:{path}", ref)
    if run.not_started or run.exit_code != 0:
        return None
    try:
        return Path(run.output_path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def _at_base(ctx: Any, path: str) -> str | None:
    """The file as it was at the run's base commit; None with no base, or when the run created the file."""
    return _at_ref(ctx, routing.own_base(ctx.git), path)


def _unseen(ctx: Any, head: str, path: str) -> bool:
    """True when the base branch's head holds a commit that changed the file and the run's branch lacks it; a run
    that merged the base branch has seen every change up to the commit it merged (SBS-B2)."""
    run = ctx.run(f"git log --oneline -1 HEAD..{head} -- {path}")
    if run.not_started or run.exit_code != 0:
        return True
    try:
        return bool(Path(run.output_path).read_text(encoding="utf-8", errors="replace").strip())
    except OSError:
        return True


FIX_FRESH = "bring the head of the base branch into the run's branch, then answer retry"


def _fresh(ctx: Any, specs: list[str]) -> list[CheckFinding]:
    """ts-spec-fresh (SBS-B1 to SBS-B3): no spec the run edited reads differently at the base branch's head than at
    the run's base commit, when the head holds a commit that changed it and the run's branch lacks."""
    base, head = ctx.git.base, ctx.git.base_head
    if not base or not head:
        return [_find("n_a", "ts-spec-fresh", message="the run has no base branch to compare with")]
    if not specs:
        return [_find("n_a", "ts-spec-fresh", message="the run edited no spec")]
    run = ctx.run(f"git log --oneline -1 {base}..{head}")
    if run.not_started or run.exit_code != 0:
        return [_find("n_a", "ts-spec-fresh", message="the base branch's head could not be compared with the run's "
                                                      "base commit")]
    try:
        moved = bool(Path(run.output_path).read_text(encoding="utf-8", errors="replace").strip())
    except OSError:
        moved = False
    if not moved:
        return [_ok("ts-spec-fresh")]
    found: list[CheckFinding] = [
        _Environmental(status="fail", criterion="ts-spec-fresh", place=path, fix=FIX_FRESH,
                       message=f"{path} changed on the base branch since the run started (run base {base[:10]}, "
                               f"base head {head[:10]})")
        for path in specs
             if _at_ref(ctx, base, path) != _at_ref(ctx, head, path) and _unseen(ctx, head, path)]
    return found or [_ok("ts-spec-fresh")]


def _traced(ctx: Any, specs: list[str], files: list[str], lines: list[str] | None = None) -> list[CheckFinding]:
    """ts-traced: each criterion the run added or reworded in an edited spec, and each old one that proves a
    behaviour the run added or changed, is named by a test that runs. A spec edited only to add a link or a line
    elsewhere asks nothing of its old criteria (B22); with no base to compare, every criterion counts. Where the
    repository's test collection can be read, a criterion is named only by a collected test that is not skipped
    (TRM-B6); otherwise, and on the quick lane, the test files are read by id. `lines` takes the line that says
    whether a matrix was built."""
    wanted: dict[str, str] = {}
    alone: set[str] = set()  # asked only for a behaviour the run changed: the line itself is the run's no more
    described = set(_setup_specs(ctx))  # specs of existing behaviour: their tests get ids as tasks touch them
    for path in specs:
        if path in described:
            continue
        now = _read_path(ctx, path) or ""
        before = _at_base(ctx, path)
        ids = set(fmt.parse_spec(now).criteria) if before is None else fmt.changed_criteria(before, now)
        wanted.update({cid: path for cid in sorted(ids)})
        if before is not None:
            old, new = fmt.parse_spec(before).criteria, fmt.parse_spec(now).criteria
            alone |= {c for c in ids if c in old and (old[c].text, old[c].proves) == (new[c].text, new[c].proves)}
    if not wanted:
        return [_find("n_a", "ts-traced", message="the run added or changed no acceptance criterion and no "
                      "behaviour an old criterion proves")]
    tests = [f for f in files if _is_test(f) and not f.endswith(".md")]
    seen: set[str] = set()
    skipped: set[str] = set()
    matrix, line = _matrix(ctx, "outcome", {c: _behaviours(ctx, [p], c) for c, p in wanted.items()})
    if lines is not None:
        lines.append(line)
    if matrix is not None:
        seen = {c for c in wanted if matrix.proved(c)}
        skipped = {c for c in wanted if not matrix.proved(c) and matrix.has_row(c)}
    else:
        for f in tests:
            text = _read_path(ctx, f) or ""
            for cid in fmt.linked_ids(text) & set(wanted):
                (skipped if fmt.carried(text, cid)[1] else seen).add(cid)
            if len(seen) == len(wanted):
                break
    unnamed = set(wanted) - seen
    # SBS-B7: a criterion on a line the run left alone that no test that runs names at the own base or at the head is
    # an existing gap; one a test named at the own base fails, the run having taken its test away.
    gap: list[str] = []
    candidates = unnamed & alone
    if candidates:
        was: set[str] = set()
        own = routing.own_base(ctx.git)
        # without rename detection, so a test file the run renamed is read under the name it had at the own base
        named = _git_lines(ctx, f"git diff --name-only --no-renames {own}") or []
        for f in dict.fromkeys([*ctx.git.changed_paths, *named]):
            if not (_is_test(f) and not f.endswith(".md")) or set(Path(f).parts) & SKIP_DIRS:
                continue
            text = _at_ref(ctx, own, f) or ""
            was |= {c for c in fmt.linked_ids(text) & candidates if not fmt.carried(text, c)[1]}
        gap = sorted(c for c in candidates if c not in was)
    lost = sorted(unnamed - set(gap))[:12]
    fails = [_find("fail", "ts-traced", wanted[c], f"{c} is named only by a skipped test" if c in skipped else
                   f"{c} is named by no test", f"name {c} in a test that runs and proves it") for c in lost]
    gaps = [_find("maybe", "ts-traced", wanted[c], f"{c} is an existing gap: no test that runs names it at the run's "
                  "own base or at the head", "name it in a test that runs, or leave it: the run did not change its line")
            for c in gap]
    return fails + gaps or [_ok("ts-traced")]


def _collateral(ctx: Any, specs: list[str]) -> list[CheckFinding]:
    """A warning: a spec file changed with no change to a behaviour block or a criterion row."""
    base = routing.own_base(ctx.git)
    if not base:
        return [_find("n_a", "ts-collateral", message="no base commit to compare with")]
    found = []
    for path in specs:
        run = ctx.run(f"git diff --unified=0 {base} -- {path}")
        if run.not_started or run.exit_code != 0:
            continue
        try:
            diff = Path(run.output_path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        changed = [ln[1:] for ln in diff.splitlines() if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]
        if not changed:
            continue
        now = fmt.parse_spec(_read_path(ctx, path) or "")
        if now.legacy:
            continue
        meaningful = any(fmt.BEHAVIOUR_HEAD.match(ln) or fmt.BEHAVIOUR_LINE.match(ln.strip())
                         or fmt.SCENARIO_LINE.match(ln) or fmt.CRITERION_LINE.match(ln) for ln in changed)
        if not meaningful:
            found.append(_find("maybe", "ts-collateral", path,
                               "edited with no change to a behaviour or an acceptance criterion",
                               "revert the edit unless the task needs it"))
    return found or [_ok("ts-collateral")]


def outcome_check(ctx: Any) -> Any:
    """ts-committed, ts-spec-form, ts-spec-cap, ts-spec-links, ts-spec-fresh, ts-traced, ts-verify, ts-collateral."""
    found = [_committed(ctx, "ts-committed")]
    matrix_lines: list[str] = []
    command_lines: list[str] = []  # VCG-B3: how each verification command was answered
    found += _spec_form(ctx, "ts-spec-form", "ts-spec-cap")
    specs, _ = _edited_specs(ctx)
    # Only the edited specs: a task note or a plan names ids the task retired on purpose, and is history.
    found += _links(ctx, "ts-spec-links", specs) if specs else [
        _find("n_a", "ts-spec-links", message="the run edited no spec")]
    found = _passes_after_failures(found + _ownership(ctx, specs, "ts-spec-form"), "ts-spec-form")
    found += _fresh(ctx, specs)
    if _docs_only(ctx):
        found += [_find("n_a", c, message="the run delivers documents only") for c in ("ts-traced", "ts-verify")]
    else:
        found += _traced(ctx, specs, _walk(ctx), matrix_lines)
        plan, path = _plan(ctx)
        if plan is None:
            found.append(_find("fail", "ts-verify", path, "the plan cannot be read"))
        elif differing := _list_findings(ctx, plan, "ts-verify"):
            found += differing  # a fact no step can change: the run pauses and no command starts for the refused list
        elif failing := list(dict.fromkeys(str(f.criterion) for f in found
                                           if f.status == "fail" and f.criterion in OUTCOME_NEEDS_NO_COMMAND)):
            # VCG-B7: a criterion that needs no verification command failed; start none
            command_lines += [f"`{cmd}`: not run" for cmd in plan.commands] + [NOT_STARTED + ", ".join(failing)]
            found.append(_find("maybe", "ts-verify", message="the verification commands were not run on this attempt"))
        else:
            verified, got_lines = _run_commands(ctx, plan, "ts-verify", compare=True)
            found += verified
            command_lines += got_lines
    found += _collateral(ctx, specs)
    push = "The run's branch is pushed." if ctx.git.pushed else "The run's branch is not pushed."
    action = [f"To clear ts-spec-fresh: {FIX_FRESH}."] if any(
        f.criterion == "ts-spec-fresh" and f.status == "fail" for f in found) else []
    # evidence only: a push never decides the result; a fact no step can change pauses the run (`pause`)
    gaps = [f.message.split()[0] for f in found if f.criterion == "ts-traced" and f.status == "maybe"]
    found = [f for f in found if not (f.criterion == "ts-traced" and f.status == "maybe")] + [
        f for f in found if f.criterion == "ts-traced" and f.status == "maybe"][:12]
    passed_again = verification.read_flaky(Path(ctx.workdir), _task_id(ctx))  # FTC-B14
    flaky = [f"The gates counted these tests as failed once and passed once: {_new_names(passed_again)}"
             ] if passed_again else []
    res = _result(ctx, found, _plan(ctx)[0], facts=[*action, *flaky, push], pause=True, matrix=matrix_lines,
                  commands=command_lines)
    res.evidence = _with_adjustment(res.evidence, ctx, "outcome")
    collateral = sum(1 for f in found if f.criterion == "ts-collateral" and f.status == "maybe")
    # the starts and the seconds first (VCG-B5), then the count of collateral edits (FSI-B10), the counts of the failed
    # commands (FTC-B13), then the gaps: the engine keeps 20 facts of 200 characters
    counts = _count_facts(ctx, None, found)
    res.facts = {**verification.tally_facts(Path(ctx.workdir)), "collateral-edits": str(collateral), **counts,
                 **dict(list(_gap_facts(gaps).items())[:max(0, 17 - len(counts))])}
    return res


def _list_findings(ctx: Any, plan: fmt.Plan, criterion: str) -> list[CheckFinding]:
    """VCG-B4, OGT-B13: one environmental finding for each command that is in the plan's list and not in the list the
    code gate last passed, or the other way round, saying `added` or `removed`; none when the code gate recorded no
    list."""
    passed = (ctx.facts or {}).get("code")
    if not isinstance(passed, dict):
        return []
    return [_Environmental(status="fail", criterion=criterion, place=cmd[:80],
                           message=f"the list of verification commands is not the one the code gate passed: "
                                   f"`{cmd}` {kind}")
            for cmd, kind in verification.compare(passed, plan.commands)]


def _gap_facts(ids: list[str]) -> dict[str, str]:
    """The existing gaps as facts `existing-gaps-1`, `existing-gaps-2`, ...: whole sorted ids, each key within 190
    characters, at most 18 keys (the engine keeps 20 facts of 200 characters; the starts and the seconds take two, and the outcome
    check keeps 17 of these for the count of collateral edits)."""
    out: dict[str, str] = {}
    line = ""
    for cid in sorted(set(ids)):
        if line and len(line) + 1 + len(cid) > 190:
            out[f"existing-gaps-{len(out) + 1}"], line = line, ""
        line = f"{line} {cid}".strip()
    if line:
        out[f"existing-gaps-{len(out) + 1}"] = line
    return dict(list(out.items())[:18])


# ---------------------------------------------------------------------------------------------
# the independent review (IRV-B6, IRV-B7, IRV-B9, IRV-B10; RVF-B2 to RVF-B5)

HAND_OVER_KIND = {"triage": "triage note", "setup": "setup note", "handoff": "hand-off", "report": "code report",
                  "review": "findings document", "plan": "plan"}


def _first_trip(ctx: Any) -> str:
    """The step the first trip back of the run went to: the first step of the run's commits after the first review's
    commit, `plan` or `code`; empty when the history shows none."""
    steps = [_step_of(subject) for _, subject, _ in _history(ctx) or []]
    if "independent_review" not in steps:
        return ""
    after = [s for s in steps[steps.index("independent_review") + 1:] if s not in ("", "independent_review")]
    return after[0] if after and after[0] in ("plan", "code") else ""


def _review_session(ctx: Any, criterion: str) -> list[CheckFinding]:
    """IRV-B6, IRV-B7: no hand-over document was opened and nothing but the draft was written; no record, no verdict."""
    calls = _record(ctx)
    if calls is None:
        return [_find("n_a", criterion, message=NO_RECORD)]
    found: list[CheckFinding] = []
    for c in calls:
        target = _norm(str(c.get("target") or ""))
        if not target or c.get("ok") is False:
            continue
        m = review.HAND_OVER.search(target)
        if c.get("capability") == "read" and m:
            kind = HAND_OVER_KIND[m.group(0).split(".")[1]]
            found.append(_find("fail", criterion, target, f"the reader opened the {kind}",
                               f"do not open the {kind}; read the change, the criteria and the repository only"))
        elif c.get("capability") in WRITES and not (target == review.DRAFT or target.endswith("/" + review.DRAFT)):
            found.append(_find("fail", criterion, target, f"the reader wrote `{target}`, not its findings document",
                               f"change no file but `{review.DRAFT}`"))
    seen: set[tuple[str, str]] = set()
    unique = [f for f in found if (f.place, f.message) not in seen and not seen.add((f.place, f.message))]
    return unique or [_ok(criterion)]


def _read_input(ctx: Any, rel: str) -> str | None:
    try:
        return (Path(ctx.workdir) / rel).read_text(encoding="utf-8")
    except OSError:
        return None


def _review_inputs(ctx: Any, changed: list[str]) -> list[CheckFinding]:
    """IRV-B15 to IRV-B18: `ts-rev-form` fails when the reader was not given the change of the run: a recorded git
    failure, no base commit, inputs built from another base, or an empty change over a changed file; and, for a run in
    the quick lane, when `scope.md` is missing (IRV-B2)."""
    fix = "the inputs are rebuilt at the start of the reader's attempt; retry the review"
    found = _change_inputs(ctx, changed)
    if _value(ctx, "route") == "quick" and _read_input(ctx, review.SCOPE) is None:
        found.append(_find("fail", "ts-rev-form", review.SCOPE, "the reader of a quick run was given no scope", fix))
    return found


def _change_inputs(ctx: Any, changed: list[str]) -> list[CheckFinding]:
    fix = "the inputs are rebuilt at the start of the reader's attempt; retry the review"
    failed = _read_input(ctx, review.FAILED)
    if failed is not None:
        return [_find("fail", "ts-rev-form", review.FAILED, f"the reader's inputs could not be built: {failed.strip()}", fix)]
    base = routing.own_base(ctx.git) if ctx.git is not None else ""
    if not base:
        return [_find("fail", "ts-rev-form", review.BASE, "the run has no base commit, so the reader was given no change",
                      "run the review in a worktree of a branch, where the engine records the base commit")]
    found: list[CheckFinding] = []
    built = (_read_input(ctx, review.BASE) or "").strip()
    if not built:
        found.append(_find("fail", "ts-rev-form", review.BASE,
                           f"the inputs record no base commit; the check's commit is {base} and none was recorded", fix))
    elif built != base:
        found.append(_find("fail", "ts-rev-form", review.BASE,
                           f"the inputs were built from {built}, the check's base commit is {base}", fix))
    if changed and not (_read_input(ctx, review.CHANGE) or "").strip():
        found.append(_find("fail", "ts-rev-form", review.CHANGE,
                           "the reader was given no change although the run changed " + ", ".join(changed[:3]), fix))
    return found


def _review_changed(ctx: Any) -> list[str]:
    """The files the run changed, less the hand-over documents, the reader's prepared inputs and the engine's own files."""
    base = routing.own_base(ctx.git) if ctx.git is not None else ""
    task = str((ctx.request or {}).get("task_id") or "task")
    try:
        prepared = set(review.prepared_files(Path(ctx.workdir), base, task)) if base else set()
    except review.GitFailed:
        prepared = set()
    return [p for p in (ctx.git.changed_paths if ctx.git is not None else ())
            if not review.HAND_OVER.search(p) and p not in prepared and not p.startswith(".tempergraph/")]


_FORM_FIX = ("write each finding as ``N. `file:line` mark: text`` with a file of the branch, a line inside it and the "
             "mark `blocking`, `not blocking` or `cannot be met`")


def review_check(ctx: Any) -> Any:
    """ts-rev-form, ts-rev-session, ts-rev-commit: the form of the findings document, the session record and the
    commit state. It decides nothing about blocking findings, the step or a statement: the verdict check does
    (RBV-B6, RBV-B10). Its evidence ends with the thread's adjustment for the judge of `ts-rev-examined` (CTD-B2,
    CTD-B14)."""
    found = _review_inputs(ctx, _review_changed(ctx))
    text, path = _read(ctx, "findings")
    if text is None:
        found.append(_find("fail", "ts-rev-form", path, "the findings document cannot be read",
                           "write the findings document at its path"))
    else:
        found += [_find("fail", "ts-rev-form", place, message, _FORM_FIX)
                  for place, message in review.form_problems(text, Path(ctx.workdir))] or [_ok("ts-rev-form", path)]
    found += _review_session(ctx, "ts-rev-session")
    found.append(_committed(ctx, "ts-rev-commit"))
    res = checks.result(found)
    res.evidence = _with_adjustment(res.evidence, ctx, "review")
    return res


def review_verdict_check(ctx: Any) -> Any:
    """ts-rev-blockers: one failing finding for each blocking finding of the findings document, in order; the step
    the run goes back to (IRV-B9 to IRV-B12, IRV-B27); the statement of each finding marked `cannot be met` (IRV-B28,
    RBV-B12). A document that is missing, empty or unparseable is never "no blocker" (RBV-B3): it fails the criterion
    and names no step, so the engine does not send the run back for it."""
    text, path = _read(ctx, "findings")
    problems = [("", "the findings document cannot be read")] if text is None else \
        review.form_problems(text, Path(ctx.workdir))
    if text is None or problems:
        why = problems[0][1] if text is None else "the findings document fails the form check, so its blocking " \
                                                  "findings cannot be read"
        out = checks.result([_find("maybe", "ts-rev-blockers", path, why, "fix the findings document")])
        out.result = "FAIL"
        out.reason = f"ts-rev-blockers: {why}"[:200]
        out.evidence = out.reason
        return out
    doc = review.parse_document(text)
    all_changed = _review_changed(ctx)
    step = review.choose_step(doc.findings, all_changed, quick=_value(ctx, "route") == "quick")
    if step and doc.earlier:
        step = _first_trip(ctx) or step
    blocking = [f for f in doc.findings if f.blocking]
    found = [_find("fail", "ts-rev-blockers", f"{f.file}:{f.line}", f"finding {f.number}: {f.text}",
                   "resolve the finding") for f in blocking] or [_ok("ts-rev-blockers", path)]
    stated = [f for f in doc.findings if f.mark == "cannot be met"]
    evidence: list[str] = []
    if blocking:
        evidence = [f"Blocking findings, go back to the `{step}` step:", review.reason_text(doc.findings)]
    out = checks.result(found)
    if stated:
        fact = "\n".join(f"{f.number}. `{f.file}:{f.line}` {f.text}" for f in stated)
        out.cannot_be_met = {"ts-rev-blockers": fact}
        evidence = ["Findings marked `cannot be met`, statements that a criterion cannot be met as written:", fact,
                    *(evidence[:1] and ["Blocking findings, listed beside the statements:"] + evidence[1:])]
    out.evidence = "\n".join(evidence)
    if blocking and step:
        out.back_to = step
    return out


# ---------------------------------------------------------------------------------------------
# read_component


_PATH_IN_FINDING = re.compile(r"`([^`]+/[^`]+\.[a-z]{1,6})`|(?<!\w)([\w./][\w./-]{2,}/\S+\.[a-z]{1,6})(?!\w)")


def read_component_check(ctx: Any) -> Any:
    """ts-rdc-paths, ts-rdc-ruleread."""
    text, path = _value(ctx, "component_finding"), "component_finding"  # a value of the step, in a run
    if text is None:  # an artifact file, as the check's eval fixtures hold it
        text, path = _read(ctx, "component_finding")
    if text is None:
        return checks.result([_find("fail", "ts-rdc-paths", path, "the component finding cannot be read",
                                    "write the component_finding artifact")])
    root = Path(ctx.workdir)
    named = [m.group(1) or m.group(2) for m in _PATH_IN_FINDING.finditer(text)]
    missing = [p for p in named if not (root / p).exists()]
    found: list[CheckFinding] = []
    if missing:
        found += [_find("fail", "ts-rdc-paths", p, "the finding names this path but it does not exist in the workspace",
                        "name only paths that exist in the folder you were given") for p in missing[:6]]
    else:
        found.append(_ok("ts-rdc-paths", path))
    found += _ruleread(ctx, "read_component", "ts-rdc-ruleread")
    return checks.result(found)


# ---------------------------------------------------------------------------------------------
# read_gap (spec gap-finding-check)

_SPAN = re.compile(r"`([^`\s:]+/[^`\s:]*\.[A-Za-z0-9]{1,6})(?::([^`]*))?`(?:\s*\(([^)]*)\))?")
_WORKFLOW_ID = re.compile(r"(?<![\w-])ts-[a-z]+-[a-z0-9]+(?![\w-])")
_NUMBERS = r"\d+(?:\s*[-–]\s*\d+)?(?:\s*(?:,|and)\s*\d+(?:\s*[-–]\s*\d+)?)*"
_LINES_AFTER_WORD = re.compile(rf"\blines?\s+({_NUMBERS})", re.IGNORECASE)
_PATTERN_CHARS = frozenset("*?{}<>[]$")  # a glob or a placeholder names no one file
_NOT_READ = re.compile(r"Not read:")
_REACH = re.compile(r"Reach:")
GAP_PLACES = 6
NEAR_ID = 10
MAX_CANDIDATES = 5
_PATHISH = re.compile(r"[^\s`'\"(),]*/[^\s`'\"(),]*")
_CLAUSE_END = re.compile(r"(?<=[.;!?])\s+|\s\|\s|\n")
_TO_BE_MADE = re.compile(r"\b(?:creat(?:e|es|ed|ing)|writ(?:e|es|ten|ing)|add(?:s|ed|ing)?|new)\b", re.IGNORECASE)


def _cited_ids(text: str) -> list[str]:
    """The ids written in `text`, in order: an id of a spec as `specfmt.ANY_ID` reads it, and a criterion id of the
    workflow. In a slash list such as `PRL-AC13/14` the first id is read."""
    found = [(m.start(), m.group(1)) for m in fmt.ANY_ID.finditer(text)]
    found += [(m.start(), m.group(0)) for m in _WORKFLOW_ID.finditer(text)]
    return list(dict.fromkeys(i for _, i in sorted(found)))


def _line_ranges(text: str, *, bare: bool) -> list[tuple[str, int, int]]:
    """(as written, first, last) of each line range in `text`: after a colon the whole text is the list (`bare`), in
    round brackets the numbers after the word `line` or `lines`."""
    without_ids = re.sub(r"(?:" + fmt.ANY_ID.pattern + r"|" + _WORKFLOW_ID.pattern + r")(?:/\d+)*", " ", text)
    lists = [without_ids.strip()] if bare else [m.group(1) for m in _LINES_AFTER_WORD.finditer(without_ids)]
    out: list[tuple[str, int, int]] = []
    for item in lists:
        for part in re.split(r"\s*(?:,|\band\b)\s*", item):
            nums = re.fullmatch(r"(\d+)(?:\s*[-–]\s*(\d+))?", part.strip())
            if nums:
                first = int(nums.group(1))
                out.append((part.strip(), first, int(nums.group(2) or first)))
    return out


def _held_at(text: str, ident: str) -> list[int]:
    """The line numbers of `text` that hold `ident` as a whole, not as the start or end of a longer id."""
    pattern = re.compile(r"(?<![\w-])" + re.escape(ident) + r"(?![\w-])")
    return [n for n, line in enumerate(text.splitlines(), 1) if pattern.search(line)]


def _unread_region(text: str) -> list[tuple[int, int]]:
    """The spans of the lists of places not read: each `Not read:` anywhere in the finding except inside a code span
    or inside double quotes, up to the next `Reach:` (GFC-B19); a marker glued after a word is a list."""
    spans: list[tuple[int, int]] = []
    for m in _NOT_READ.finditer(text):
        if spans and m.start() < spans[-1][1]:
            continue  # inside the list before it
        before = text[:m.start()]
        if before.count("`") % 2 or before.count('"') % 2:
            continue
        reach = _REACH.search(text, m.end())
        spans.append((m.end(), reach.start() if reach else len(text)))
    return spans


def _named_to_be_made(ctx: Any, rel: str) -> bool:
    """GFC-B12: the text of the gap's item (its row of the triage note) names `rel` in a clause that says the task
    creates, writes or adds it or calls it new. False when the item or the note cannot be read: nothing is guessed."""
    if getattr(ctx, "item", None) is None:
        return False
    note, _ = _read(ctx, "triage_note")
    item = routing.gap_item_texts(note).get(str(ctx.item)) if note else None
    if not item:
        return False
    return any(rel in clause and _TO_BE_MADE.search(_PATHISH.sub(" ", clause))  # a word of a path says nothing
               for clause in _CLAUSE_END.split(item))


def read_gap_check(ctx: Any) -> Any:
    """ts-rdg-cited: each file a finding cites is in the workspace (one the gap's own text says the task creates
    is not checked), each cited range ends inside its file and each cited id occurs in its file, near the lines
    cited with it."""
    text, path = _value(ctx, "gap_finding"), "gap_finding"  # a value of the step, in a run
    if text is None:  # an artifact file, as the check's eval fixtures hold it
        text, path = _read(ctx, "gap_finding")
    if text is None:
        return checks.result([_find("fail", "ts-rdg-cited", path, "the gap finding cannot be read",
                                    "write the gap_finding artifact")])
    root = Path(ctx.workdir).resolve()
    unread = _unread_region(text)
    failed: list[CheckFinding] = []
    to_make: list[str] = []
    read_as: list[str] = []

    def refuse(place: str, message: str, fix: str) -> None:
        if not any(f.place == place and f.message == message for f in failed):
            failed.append(_find("fail", "ts-rdg-cited", place, message, fix))

    for m in _SPAN.finditer(text):
        if "://" in m.group(1) or _PATTERN_CHARS & set(m.group(1)) or any(a <= m.start() < b for a, b in unread):
            continue
        rel = m.group(1)
        target = (root / rel).resolve()
        if root != target and root not in target.parents:
            refuse(rel, "the finding cites this file but its path leads outside the workspace",
                   "name only files that exist in the workspace, as a path from its root; write a place you searched and did not find as plain text, not in a code span")
            continue
        if not target.exists():
            if _named_to_be_made(ctx, rel):  # GFC-B12: a file the task creates is not yet there
                if rel not in to_make:
                    to_make.append(rel)
                continue
            ends = ([] if ".." in rel.split("/") or "/" not in rel.strip("/") else
                    [p for p in _tracked_paths(ctx) if p.endswith("/" + rel) and (root / p).is_file()])
            if len(ends) == 1:  # GFC-B15: the ending of the path of one tracked file is that file
                found = (root / ends[0]).resolve()
                if root != found and root not in found.parents:  # GFC-B18: a link out of the workspace is no file in it
                    refuse(rel, "the finding cites this path but it ends a file whose path leads outside the workspace",
                           "name only files that exist in the workspace, as a path from its root")
                    continue
                read_as.append(f"{rel} as {ends[0]}")
                rel, target = ends[0], found
            elif len(ends) > 1:  # GFC-B17
                refuse(rel, f"the finding cites this path but it ends the paths of {len(ends)} tracked files: "
                            f"{', '.join(ends[:MAX_CANDIDATES])}",
                       "cite the full path from the root of the workspace of the file you read")
                continue
            else:
                refuse(rel, "the finding cites this file but it does not exist in the workspace",
                       "name only files that exist in the workspace, as a path from its root; write a place you searched and did not find as plain text, not in a code span; write a file the task will create as plain text too")
                continue
        try:  # the whole file: `ctx.read_text` keeps only its first megabyte, and a cited line may lie beyond it
            body: str | None = target.read_bytes().decode("utf-8")
        except (OSError, ValueError):
            body = None
        if body is None:
            continue  # lines and ids of a file that cannot be read as text cannot be decided
        count = len(body.splitlines())
        ranges = [*_line_ranges(m.group(2) or "", bare=True), *_line_ranges(m.group(3) or "", bare=False)]
        for written, first, last in ranges:
            if first < 1 or first > last:
                refuse(rel, f"the finding cites lines {written}, which is no range of lines of the file",
                       "cite lines inside the file, from the first line to a later one")
            elif last > count:
                refuse(rel, f"the finding cites lines {written} but the file has {count} lines",
                       f"cite lines inside the file ({count} lines)")
        for ident in _cited_ids(m.group(3) or ""):
            at = _held_at(body, ident)
            if not at:
                refuse(rel, f"the finding cites {ident} but the file does not hold it",
                       "cite an id the file holds, or cite its lines without an id")
                continue
            valid = [(f, last) for _, f, last in ranges if 1 <= f <= last]
            if valid and not any(f - NEAR_ID <= n <= last + NEAR_ID for n in at for f, last in valid):
                shown = ", ".join(w for w, f, last in ranges if 1 <= f <= last)
                refuse(rel, f"the finding cites {ident} with lines {shown} but the file holds it only on lines "
                            f"{', '.join(map(str, at[:5]))}",
                       "cite an id the file holds, or cite its lines without an id")
    for a, b in unread:  # a place listed after `Not read:` that exists in the workspace was readable
        for m in _SPAN.finditer(text, a, b):
            rel = m.group(1)
            if "://" in rel or _PATTERN_CHARS & set(rel):
                continue
            target = (root / rel).resolve()
            if (root == target or root in target.parents) and target.exists():
                refuse(rel, "the finding lists this file as not read but it exists in the workspace",
                       "read it and answer from it, or say what stops you from reading it")
    parts = [f"named as to be created: not checked: {', '.join(to_make)}"] if to_make else []
    if read_as:
        parts.append(f"short path read as the full path: {', '.join(read_as)}")
    note = "; ".join(parts)
    if failed:
        shown = failed[:GAP_PLACES]
        evidence = "; ".join(f"{f.criterion}: {f.message}" for f in shown)
        return checks.result(shown, evidence=f"{evidence}; {note}" if note else "")
    return checks.result([_ok("ts-rdg-cited", path)], evidence=f"1 checked; {note}" if note else "")


def owner_answers_check(answers: dict[str, Any]) -> list[str]:
    """The answers check of the pause `ask_owner` (OWQ-B5): a pure function of the answers. One problem for
    each reading of a gap answered `wrong`, naming the gap and saying that the run can be stopped to correct the task
    or the answer changed to `right`; an owner decision is never refused, and no `wrong` gives an empty list."""
    return [f"the reading of {name.upper()} is called wrong: stop the run to correct the task, or answer `{name}` "
            f"with `right`" for name, value in answers.items() if value == "wrong"]
