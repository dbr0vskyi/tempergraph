#!/usr/bin/env python3
"""The repository check of plugin versions (version-metadata spec: VER-B6, VER-B19 to VER-B27, VER-B29).

    python .github/check-versions.py --base <revision> --head <revision>

For each folder under `plugins/` that has a `.claude-plugin/plugin.json` at the head, the check fails the plugin
when its shipped content differs between the two revisions and its version is not higher, when a higher version has
no change notes, or change notes that are empty, not valid JSON or without an entry (an object in `entries`; the
failure names the file), when its version is not `MAJOR.MINOR.PATCH` or falls, or when a version stated for it elsewhere
(the engine's constants, `pyproject.toml` and `release.json`, a package's `stamp.json`, the catalog) differs from its
manifest's.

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
    def __init__(self, folder: str, base: Revision | None, head: Revision, changed: set[str]) -> None:
        self.folder = folder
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
            paths = self.shipped()
            if paths:
                out.append(f"shipped content changed and the version is not higher: {version} at the base and at "
                           f"the head")
                out += [f"  changed: {self.root}/{p}" for p in paths[:MAX_PATHS]]
                if len(paths) > MAX_PATHS:
                    out.append(f"  and {len(paths) - MAX_PATHS} more")
        out += self.facts(version, catalog)
        return out


def run(base_rev: str, head_rev: str) -> int:
    base_sha, head_sha = resolve(base_rev), resolve(head_rev)
    base, head = Revision(base_sha), Revision(head_sha)
    changed = set(names(git("diff", "--name-only", "--no-renames", "-z", base_sha, head_sha, "--", "plugins")))
    catalog = head.json(CATALOG)
    folders = sorted({p.split("/")[1] for p in head.files if re.fullmatch(r"plugins/[^/]+/\.claude-plugin/plugin\.json", p)})
    failed = 0
    for folder in folders:
        plugin = Plugin(folder, base if f"plugins/{folder}/{MANIFEST}" in base.files else None, head, changed)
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
