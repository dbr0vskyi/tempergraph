#!/usr/bin/env python3
"""The repository check of plugin versions (version-metadata spec: VER-B6, VER-B19 to VER-B27, VER-B29; release-content
spec: RLC-B4 to RLC-B9, RLC-B14).

    python .github/check-versions.py --base <revision> --head <revision>

For each folder under `plugins/` that has a `.claude-plugin/plugin.json` at the head, the check fails the plugin
when its shipped content differs between the two revisions and its version is not higher, when a higher version has
no change notes, or change notes that are empty, not valid JSON or without an entry (an object in `entries`; the
failure names the file), when its version is not `MAJOR.MINOR.PATCH` or falls, or when a version stated for it elsewhere
(the engine's constants, `pyproject.toml` and `release.json`, a package's `stamp.json`, the catalog) differs from its
manifest's.

For a raised version (and only then, RLC-B4) it also reads the readable parts of the notes: in each entry a `line`
(at most 25 words and 200 characters) and a `group`; a `release` with a summary (at most 80 words), a highlight, for the
engine a title (at most 12 words) and an intro (at most 60); a step with a text for each breaking note or note with a
migrate action; and no code span that the notes' texts do not hold. A fault names the notes file and the entry's `id`
or the span.

The change notes of a version released at the base stay as released (RLC-B14). A version is released at the base when
the plugin has a manifest at the base and the version is not higher than that manifest's version: the base the CI gives
is a commit of the main branch (VER-B25, VER-B26), and every plugin version that reaches the main branch is tagged
there (CONTRIBUTING.md, "Version tags"). For each notes file of such a version that the head changed since it forked
from the base, the check fails an entry added, removed or repeated (by `id`, naming the file and the id), entries
put in another order, a field of an entry
other than `line` and `group` changed, and a field of the file other than `entries` and `release` changed: the
release-content skill writes only `line`, `group` and `release` (RLC-B10), notes may be read without them (RLC-B3),
and the release body of a published version changes only by `rewrite-release.py`. Notes at the base that cannot be read fail too,
naming the file, as their change cannot be judged. Changes made on the base side after
the fork (notes of a version released on the main branch since) are not the head's and are not judged.

It reads the two revisions through git only, never the working tree, and needs nothing beyond the standard library.
Exit status: 0 every plugin passes, 1 at least one plugin fails, 2 a revision is missing or git cannot answer.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tomllib
from typing import Any

MAX_PATHS = 5
CONTENT_DIRS = ("prompts", "judges", "lessons", "skills", "agents")
CONTENT_FILES = ("outcome.json",)
SKIP_PARTS = frozenset({"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"})
ENGINE_RELEASE = "engine/src/tempergraph/data/release.json"
ENGINE_CONSTANTS = "engine/src/tempergraph/constants.py"
ENGINE_PYPROJECT = "engine/pyproject.toml"
ENGINE_NOTES = "engine/src/tempergraph/data/changelog/{version}.json"
PLUGIN_NOTES = "changes/{version}.json"
PACKAGE_PYPROJECT = "workflow/pyproject.toml"
MANIFEST = ".claude-plugin/plugin.json"
CATALOG = ".claude-plugin/marketplace.json"
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
CONSTANT = re.compile(r"^ENGINE_VERSION\s*=\s*[\"']([^\"']*)[\"']", re.MULTILINE)


MAX_LINE_WORDS, MAX_LINE_CHARS = 25, 200
MAX_SUMMARY_WORDS, MAX_TITLE_WORDS, MAX_INTRO_WORDS = 80, 12, 60
SPAN = re.compile(r"`([^`]+)`")
WORDING_FIELDS = ("line", "group")  # of an entry of released notes, the only fields that may change (RLC-B14)
WORDING_KEYS = ("entries", "release")  # of released notes, the keys left to their own rules (RLC-B14)
MISSING = object()


def strings(value: Any) -> list[str]:
    """Every string inside a JSON value."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for v in value.values() for s in strings(v)]
    if isinstance(value, list):
        return [s for v in value for s in strings(v)]
    return []


def entry_texts(entry: dict[str, Any]) -> str:
    """The `subject`, `note` and `migrate` strings of one entry (RLC-B9)."""
    return "\n".join([*strings(entry.get("subject")), *strings(entry.get("note")), *strings(entry.get("migrate"))])


def consistency_problems(entries: list[Any], release: Any) -> list[str]:
    """The consistency of release content (release-content spec, Purpose): shapes, a summary, a highlight, one line of
    at most 200 characters for every note, no step naming an unknown id, every `breaking` or action note named by a
    step that has a text. Each fault is one line naming the entry's `id` where there is one."""
    out: list[str] = []
    notes = [e for e in entries if isinstance(e, dict)]
    ids = {str(e.get("id")) for e in notes}
    if not isinstance(release, dict):
        return ["holds no `release` object"]
    summary = release.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        out.append("`release` has no summary")
    highlights = release.get("highlights")
    if not isinstance(highlights, list) or not highlights or not all(isinstance(h, str) and h.strip() for h in highlights):
        out.append("`release` has no highlight (a list of texts)")
    for key in ("terms", "title", "intro"):
        if key in release and not isinstance(release[key], str):
            out.append(f"`release.{key}` is not a text")
    upgrade = release.get("upgrade", [])
    named: set[str] = set()
    if not isinstance(upgrade, list):
        out.append("`release.upgrade` is not a list of steps")
        upgrade = []
    for step in upgrade:
        step_ids = step.get("ids") if isinstance(step, dict) else None
        if not isinstance(step, dict) or not isinstance(step_ids, list) or not all(isinstance(i, str) for i in step_ids):
            out.append("a step in `release.upgrade` holds no list of `ids`")
            continue
        has_text = isinstance(step.get("text"), str) and bool(step["text"].strip())
        if not has_text:
            out.append(f"a step in `release.upgrade` has no `text` (ids: {', '.join(step_ids)})")
        for i in step_ids:
            if i not in ids:
                out.append(f"step names {i}, which no entry has")
            elif has_text:
                named.add(i)
    for e in notes:
        eid = str(e.get("id"))
        line = e.get("line")
        if not isinstance(line, str) or not line.strip():
            out.append(f"entry {eid} has no `line`")
        elif len(line) > MAX_LINE_CHARS:
            out.append(f"entry {eid} has a `line` of more than {MAX_LINE_CHARS} characters")
        migrate = e.get("migrate")
        action = migrate.get("action") if isinstance(migrate, dict) else None
        if (e.get("breaking") is True or action not in (None, "none")) and eid not in named:
            out.append(f"entry {eid} is breaking or has a migrate action and no step with a text names it")
    return out


def content_problems(doc: Any, engine: bool) -> list[str]:
    """What is wrong with the readable parts of a raised version's notes (RLC-B5 to RLC-B9), one line each."""
    entries = doc.get("entries") if isinstance(doc, dict) else None
    notes = [e for e in entries if isinstance(e, dict)] if isinstance(entries, list) else []
    release = doc.get("release") if isinstance(doc, dict) else None
    out = consistency_problems(notes, release)
    for e in notes:
        eid = str(e.get("id"))
        line = e.get("line")
        if isinstance(line, str) and len(line.split()) > MAX_LINE_WORDS:
            out.append(f"entry {eid} has a `line` of more than {MAX_LINE_WORDS} words")
        group = e.get("group")
        if not isinstance(group, str) or not group.strip():
            out.append(f"entry {eid} has no `group`")
    if not isinstance(release, dict):
        return out
    limits = [("summary", MAX_SUMMARY_WORDS)] + ([("title", MAX_TITLE_WORDS), ("intro", MAX_INTRO_WORDS)] if engine else [])
    for key, limit in limits:
        value = release.get(key)
        if engine and key != "summary" and (not isinstance(value, str) or not value.strip()):
            out.append(f"`release` has no {key}")
        elif isinstance(value, str) and len(value.split()) > limit:
            out.append(f"`release.{key}` has more than {limit} words")
    everything = "\n".join(entry_texts(e) for e in notes)
    for e in notes:
        line = e.get("line")
        own = entry_texts(e)
        for span in SPAN.findall(line) if isinstance(line, str) else []:
            if span not in own:
                out.append(f"entry {e.get('id')} has a `line` with the code span `{span}` that its texts do not hold")
    parts = [("summary", release.get("summary")), ("terms", release.get("terms")), ("title", release.get("title")),
             ("intro", release.get("intro"))]
    highlights = release.get("highlights")
    parts += [("highlight", h) for h in highlights] if isinstance(highlights, list) else []
    upgrade = release.get("upgrade")
    parts += [("step", s.get("text")) for s in upgrade if isinstance(s, dict)] if isinstance(upgrade, list) else []
    for label, text in parts:
        for span in SPAN.findall(text) if isinstance(text, str) else []:
            if span not in everything:
                out.append(f"the {label} has the code span `{span}` that no entry's texts hold")
    return out


class GitError(Exception):
    """A revision is missing or git cannot answer (exit status 2)."""


def git(*args: str) -> bytes:
    try:
        got = subprocess.run(["git", *args], capture_output=True, check=False)
    except OSError as exc:
        raise GitError(f"git cannot run: {exc}") from exc
    if got.returncode != 0:
        raise GitError(f"git {' '.join(args[:2])} failed: {got.stderr.decode('utf-8', 'replace').strip()}")
    return got.stdout


def resolve(rev: str) -> str:
    if rev.startswith("-"):
        raise GitError(f"revision not found: {rev}")
    try:
        got = subprocess.run(["git", "rev-parse", "--verify", "--quiet", rev + "^{commit}"], capture_output=True,
                             check=False)
    except OSError as exc:
        raise GitError(f"git cannot run: {exc}") from exc
    sha = got.stdout.decode("utf-8", "replace").strip()
    if got.returncode != 0 or not sha:
        raise GitError(f"revision not found: {rev}")
    return sha


def fork_point(base: str, head: str) -> str | None:
    """The merge base of the two revisions, or None when they share no history."""
    got = subprocess.run(["git", "merge-base", base, head], capture_output=True, check=False)
    sha = got.stdout.decode("utf-8", "replace").strip()
    return sha if got.returncode == 0 and sha else None


def entry_ids(doc: Any) -> list[str]:
    """The `id` of each entry, in the order of the file, duplicates kept."""
    entries = doc.get("entries") if isinstance(doc, dict) else None
    return [str(e.get("id")) for e in entries if isinstance(e, dict)] if isinstance(entries, list) else []


def entries_by_id(doc: Any) -> dict[str, Any]:
    entries = doc.get("entries") if isinstance(doc, dict) else None
    return {str(e.get("id")): e for e in entries if isinstance(e, dict)} if isinstance(entries, list) else {}


def released_notes_problems(before: Any, after: Any) -> list[str]:
    """What the head changed in the notes of a released version beyond their wording (RLC-B14), one line each."""
    old_ids, new_ids = entry_ids(before), entry_ids(after)
    old, new = entries_by_id(before), entries_by_id(after)
    out = [f"entry {i} is added; a new note goes in the notes of a raised version" for i in new if i not in old]
    out += [f"entry {i} is removed" for i in old if i not in new]
    out += [f"entry {i} appears {new_ids.count(i)} times" for i in new
            if new_ids.count(i) > 1 and new_ids.count(i) != old_ids.count(i)]
    if not out and old_ids != new_ids:
        out.append("the order of the entries changes")
    for i in (i for i in new if i in old):
        fields = sorted(k for k in set(old[i]) | set(new[i])
                        if k not in WORDING_FIELDS and old[i].get(k, MISSING) != new[i].get(k, MISSING))
        if fields:
            out.append(f"entry {i} changes {', '.join(f'`{k}`' for k in fields)}; only `line` and `group` may change")
    if isinstance(before, dict) and isinstance(after, dict):
        keys = sorted(k for k in set(before) | set(after)
                      if k not in WORDING_KEYS and before.get(k, MISSING) != after.get(k, MISSING))
        out += [f"`{k}` changes; of the file only `release` may change" for k in keys]
    return out


def names(output: bytes) -> list[str]:
    return sorted(p for p in output.decode("utf-8", "replace").split("\0") if p)


class Revision:
    """The files of one revision, read through git."""

    def __init__(self, sha: str) -> None:
        self.sha = sha
        self.files = set(names(git("ls-tree", "-r", "--full-tree", "--name-only", "-z", sha, "--", "plugins")))

    def read(self, path: str) -> str | None:
        if path not in self.files and not path.startswith(".claude-plugin/"):
            return None
        try:
            return git("show", f"{self.sha}:{path}").decode("utf-8", "replace")
        except GitError:
            return None

    def has(self, path: str) -> bool:
        try:
            git("cat-file", "-e", f"{self.sha}:{path}")
        except GitError:
            return False
        return True

    def json(self, path: str) -> tuple[Any, str | None]:
        """(document, problem): a missing file gives `(None, None)`, one that does not parse gives a problem."""
        text = self.read(path)
        if text is None:
            return None, None
        try:
            return json.loads(text), None
        except ValueError:
            return None, f"{path} does not parse"


def parse_version(value: Any) -> tuple[int, int, int] | None:
    if not isinstance(value, str) or not VERSION.fullmatch(value):
        return None
    major, minor, patch = value.split(".")
    return int(major), int(minor), int(patch)


def glob_regex(pattern: str) -> re.Pattern[str]:
    """A pattern of `step_files` as a regular expression: `*` and `?` stay in a folder, `**` crosses folders."""
    parts = pattern.split("/")
    out: list[str] = []
    for n, part in enumerate(parts):
        last = n == len(parts) - 1
        if part == "**":
            out.append(".+" if last else "(?:[^/]+/)*")
            continue
        piece, i = "", 0
        while i < len(part):
            ch = part[i]
            if ch == "*":
                piece += "[^/]*"
            elif ch == "?":
                piece += "[^/]"
            elif ch == "[" and "]" in part[i + 2:]:
                end = part.index("]", i + 2)
                body = part[i + 1:end]
                piece += "[" + ("^" if body[:1] in ("!", "^") else "") + re.escape(body.lstrip("!^")) + "]"
                i = end
            else:
                piece += re.escape(ch)
            i += 1
        out.append(piece if last else piece + "/")
    return re.compile("".join(out))


def usable_pattern(pattern: Any) -> bool:
    return (isinstance(pattern, str) and bool(pattern.strip()) and not pattern.startswith(("/", "\\"))
            and ".." not in pattern.split("/"))


def package_set(rev: Revision, base: str, files: list[str]) -> set[str]:
    """The files of a package that its content digest covers (VER-B15), by path relative to the package."""
    doc, _ = rev.json(f"{base}/tempergraph.json")
    declared = doc.get("step_files") if isinstance(doc, dict) else None
    patterns = [glob_regex(p) for p in declared if usable_pattern(p)] if isinstance(declared, list) else []
    out: set[str] = set()
    for rel in files:
        parts = rel.split("/")
        if SKIP_PARTS & set(parts) or rel.endswith((".pyc", ".pyo")):
            continue
        if (parts[0] in CONTENT_DIRS and len(parts) > 1 or rel in CONTENT_FILES
                or parts[0] == "workflow" and len(parts) > 1 and rel.endswith(".py")
                or any(p.fullmatch(rel) for p in patterns)):
            out.add(rel)
    return out


def dependencies(rev: Revision, path: str) -> list[str] | str | None:
    """The `[project].dependencies` of a `pyproject.toml`, normalised; the raw text when it does not parse."""
    text = rev.read(path)
    if text is None:
        return None
    try:
        deps = tomllib.loads(text).get("project", {}).get("dependencies", [])
    except tomllib.TOMLDecodeError:
        return text
    return sorted(" ".join(str(d).split()) for d in deps) if isinstance(deps, list) else text


class Plugin:
    def __init__(self, folder: str, base: Revision | None, head: Revision, changed: set[str],
                 fork: Revision | None = None, forked: set[str] | None = None) -> None:
        self.folder = folder
        self.fork = fork or base
        self.forked = sorted(p for p in (changed if forked is None else forked) if p.startswith(f"plugins/{folder}/"))
        self.root = f"plugins/{folder}"
        self.base, self.head = base, head
        self.changed = sorted(p[len(self.root) + 1:] for p in changed if p.startswith(self.root + "/"))
        if f"{self.root}/{ENGINE_RELEASE}" in head.files:
            self.kind = "engine"
        elif f"{self.root}/tempergraph.json" in head.files:
            self.kind = "package"
        else:
            self.kind = "other"

    def tree(self, rev: Revision) -> list[str]:
        return sorted(p[len(self.root) + 1:] for p in rev.files if p.startswith(self.root + "/"))

    def shipped(self) -> list[str]:
        """The changed paths that count as shipped content, relative to the plugin, sorted."""
        if self.kind == "engine":
            return [p for p in self.changed if p.split("/")[0] != "docs" and not p.startswith("engine/tests/")]
        if self.kind == "other":
            return [p for p in self.changed if p.split("/")[0] not in ("docs", "tests")]
        head_set = package_set(self.head, self.root, self.tree(self.head))
        base_set = package_set(self.base, self.root, self.tree(self.base)) if self.base else set()
        counted = (set(self.changed) & (head_set | base_set)) | (head_set ^ base_set)
        path = PACKAGE_PYPROJECT
        if path in self.changed:
            before = dependencies(self.base, f"{self.root}/{path}") if self.base else None
            if before != dependencies(self.head, f"{self.root}/{path}"):
                counted.add(path)
        return sorted(counted)

    def notes_path(self, version: str) -> str:
        template = ENGINE_NOTES if self.kind == "engine" else PLUGIN_NOTES
        return template.format(version=version)

    def facts(self, version: str, catalog: tuple[Any, str | None]) -> list[str]:
        """Failures of the versions stated elsewhere for this plugin at the head (VER-B24)."""
        out: list[str] = []

        def differs(where: str, stated: Any) -> None:
            if stated != version:
                out.append(f"manifest version {version} differs from {where} version {stated}")

        head = self.head
        if self.kind == "engine":
            text = head.read(f"{self.root}/{ENGINE_CONSTANTS}")
            found = CONSTANT.search(text) if text is not None else None
            if found:
                differs(ENGINE_CONSTANTS, found.group(1))
            else:
                out.append(f"{ENGINE_CONSTANTS} states no ENGINE_VERSION")
            text = head.read(f"{self.root}/{ENGINE_PYPROJECT}")
            try:
                project = tomllib.loads(text).get("project", {}) if text is not None else None
            except tomllib.TOMLDecodeError:
                project = None
            if isinstance(project, dict) and "version" in project:
                differs(ENGINE_PYPROJECT, project["version"])
            else:
                out.append(f"{ENGINE_PYPROJECT} states no project version or does not parse")
            doc, problem = head.json(f"{self.root}/{ENGINE_RELEASE}")
            if isinstance(doc, dict) and "engine_version" in doc:
                differs(ENGINE_RELEASE, doc["engine_version"])
            else:
                out.append(problem or f"{ENGINE_RELEASE} states no engine_version")
        if self.kind == "package":
            doc, problem = head.json(f"{self.root}/stamp.json")
            if problem:
                out.append(problem)
            elif isinstance(doc, dict) and isinstance(doc.get("workflow_version"), str):
                stated = doc["workflow_version"].split("+")[0]
                if stated:
                    differs("stamp.json", stated)
        entry = self.catalog_entry(catalog)
        if isinstance(entry, str):
            out.append(entry)
        elif isinstance(entry, dict) and "version" in entry:
            differs(CATALOG + " entry", entry["version"])
        return out

    def catalog_entry(self, catalog: tuple[Any, str | None]) -> dict[str, Any] | str | None:
        doc, problem = catalog
        if problem:
            return problem
        entries = doc.get("plugins") if isinstance(doc, dict) else None
        for entry in entries if isinstance(entries, list) else []:
            if not isinstance(entry, dict):
                continue
            source = entry.get("source")
            if isinstance(source, str) and source.rstrip("/").removeprefix("./") == self.root:
                return entry
            if entry.get("name") == self.name():
                return entry
        return None

    def name(self) -> str:
        doc, _ = self.head.json(f"{self.root}/{MANIFEST}")
        name = doc.get("name") if isinstance(doc, dict) else None
        return name if isinstance(name, str) else self.folder

    def notes_problem(self, path: str) -> str | None:
        """What is wrong with the content of a change-notes file (VER-B29), or None when it holds an entry."""
        text = self.head.read(path)
        if text is None or not text.strip():
            return "is empty"
        try:
            doc = json.loads(text)
        except ValueError:
            return "is not valid JSON"
        entries = doc.get("entries") if isinstance(doc, dict) else None
        if not isinstance(entries, list) or not any(isinstance(e, dict) for e in entries):
            return "holds no entry (an object in `entries`)"
        return None

    def released_notes(self, base_version: tuple[int, int, int] | None, base_label: str) -> list[str]:
        """The faults of the notes of the versions released at the base that the head changed (RLC-B14)."""
        if base_version is None or self.fork is None:
            return []
        folder = f"{self.root}/{self.notes_path('V').rsplit('/', 1)[0]}/"
        out: list[str] = []
        for path in self.forked:
            name = path[len(folder):] if path.startswith(folder) else ""
            version = parse_version(name.removesuffix(".json")) if name.endswith(".json") and "/" not in name else None
            if version is None or version > base_version:
                continue
            label = f"change notes {path} of version {name.removesuffix('.json')}, released at the base ({base_label})"
            text = self.head.read(path)
            before, problem = self.fork.json(path)
            if problem is not None or path in self.fork.files and not isinstance(before, dict):
                out.append(f"{label}: the notes at the base cannot be read ({problem or 'not a JSON object'}), so the "
                           f"head's change to them cannot be judged; mend the file at the base first")
                continue
            if text is None:
                gone = ", ".join(entries_by_id(before)) or "none"
                out.append(f"{label}: the file is removed (entries {gone})")
                continue
            try:
                after = json.loads(text)
            except ValueError:
                out.append(f"{label}: does not parse")
                continue
            out += [f"{label}: {fault}" for fault in released_notes_problems(before, after)]
        return out

    def check(self, catalog: tuple[Any, str | None]) -> list[str]:
        """The lines that say why the plugin fails; none when it passes."""
        doc, problem = self.head.json(f"{self.root}/{MANIFEST}")
        if problem:
            return [problem]
        head_version = doc.get("version") if isinstance(doc, dict) else None
        old_doc, _ = self.base.json(f"{self.root}/{MANIFEST}") if self.base else (None, None)
        old = old_doc.get("version") if isinstance(old_doc, dict) else None
        base_label = old if isinstance(old, str) else "none"
        if (before := parse_version(old)) is None:
            base_label = "none" if old is None else f"{old} (not MAJOR.MINOR.PATCH)"
        after = parse_version(head_version)
        if after is None:
            shown = "missing" if head_version is None else repr(head_version).strip("'\"")
            return [f"version {shown} is not MAJOR.MINOR.PATCH (version at base: {base_label})"]
        version = str(head_version)
        out: list[str] = []
        if before is not None and after < before:
            out.append(f"version {version} is lower than {base_label} at the base")
        elif before is None or after > before:
            notes = f"{self.root}/{self.notes_path(version)}"
            if not self.head.has(notes):
                out.append(f"version {version} (base: {base_label}) has no change notes: looked for {notes}")
            elif (why := self.notes_problem(notes)) is not None:
                out.append(f"version {version} (base: {base_label}) has change notes with no entry: {notes} {why}")
            else:
                doc_notes = json.loads(self.head.read(notes) or "{}")
                out += [f"change notes {notes}: {fault}" for fault in content_problems(doc_notes, self.kind == "engine")]
        else:
            paths = self.shipped()
            if paths:
                out.append(f"shipped content changed and the version is not higher: {version} at the base and at "
                           f"the head")
                out += [f"  changed: {self.root}/{p}" for p in paths[:MAX_PATHS]]
                if len(paths) > MAX_PATHS:
                    out.append(f"  and {len(paths) - MAX_PATHS} more")
        out += self.released_notes(before, base_label)
        out += self.facts(version, catalog)
        return out


def run(base_rev: str, head_rev: str) -> int:
    base_sha, head_sha = resolve(base_rev), resolve(head_rev)
    base, head = Revision(base_sha), Revision(head_sha)
    changed = set(names(git("diff", "--name-only", "--no-renames", "-z", base_sha, head_sha, "--", "plugins")))
    fork_sha = fork_point(base_sha, head_sha) or base_sha
    fork = base if fork_sha == base_sha else Revision(fork_sha)
    forked = changed if fork is base else set(names(git("diff", "--name-only", "--no-renames", "-z", fork_sha, head_sha,
                                                         "--", "plugins")))
    catalog = head.json(CATALOG)
    folders = sorted({p.split("/")[1] for p in head.files if re.fullmatch(r"plugins/[^/]+/\.claude-plugin/plugin\.json", p)})
    failed = 0
    for folder in folders:
        in_base = f"plugins/{folder}/{MANIFEST}" in base.files
        plugin = Plugin(folder, base if in_base else None, head, changed, fork if in_base else None, forked)
        lines = plugin.check(catalog)
        if lines:
            failed += 1
            print(f"FAIL plugins/{folder}: {lines[0]}")
            for line in lines[1:]:
                print(line if line.startswith("  ") else f"  {line}")
    if failed:
        print(f"{failed} of {len(folders)} plugins fail the version check", file=sys.stderr)
        return 1
    print(f"version check passed for {len(folders)} plugins")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check that plugin versions move with their shipped content.")
    parser.add_argument("--base", required=True, help="the earlier revision")
    parser.add_argument("--head", required=True, help="the later revision")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")  # type: ignore[attr-defined]
    try:
        return run(args.base, args.head)
    except GitError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
