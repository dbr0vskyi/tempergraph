"""The file-to-spec index (spec file-spec-index, FSI-B1 to FSI-B6): one function, `file_index`, and the entry it
returns for each file asked for, the contract every check that needs the specs of a file shares.

The index is computed when a check calls it, from the repository's specs, the plan's task rows and the ids the test
files carry (the same carrying `ts-traced` reads). It is never written to a file and writes nothing into a spec, and
it holds only the entries of the files the caller asks for: a check hands a judge the slice of the files the run
touches (FSI-B8). A dependent spec is context to read, never a spec to edit (FSI-B6)."""

from __future__ import annotations

import posixpath
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from . import specfmt as fmt

# A file pattern over spec files: a quoted pattern that ends `*.spec.md` (FSI-B5).
SPEC_GLOB = re.compile(r"[\"'][^\"'\n]*\*\.spec\.md[\"']")
# The folders a test file lives in; the folder above the nearest one is the test's project folder (FSI-B3).
TEST_FOLDERS = ("tests", "test", "__tests__", "spec", "specs_test", "e2e")


@dataclass
class Entry:
    """What the index holds for one file.

    `owners`: spec path -> how it owns the file, each `row <id>` (FSI-B2) or the path of a test (FSI-B4).
    `readers`: the test files that name the file by path or by module name (FSI-B3); `by_path` those that name its
    path (VFL-B3).
    `carriers`: for a spec file, the test files below its home folder that carry an id the spec defines.
    `form_tests`: for a spec file, the tests that hold a pattern over the spec files of its project (FSI-B5).
    `dependents`: the specs that name an owner under `## Depends on`, context only (FSI-B6)."""

    path: str
    owners: dict[str, list[str]] = field(default_factory=dict)
    readers: list[str] = field(default_factory=list)
    by_path: list[str] = field(default_factory=list)
    carriers: list[str] = field(default_factory=list)
    form_tests: list[str] = field(default_factory=list)
    dependents: list[str] = field(default_factory=list)

    def owners_through_tests(self) -> dict[str, list[str]]:
        """Spec -> the tests through which it owns the file (its owners through a plan row left out)."""
        out = {s: [w for w in how if not w.startswith("row ")] for s, how in self.owners.items()}
        return {s: how for s, how in out.items() if how}


def _project(path: str) -> str:
    """The folder that holds a test's own test folder ('' for the repository root)."""
    parts = path.split("/")[:-1]
    for i in range(len(parts) - 1, -1, -1):
        if parts[i] in TEST_FOLDERS:
            return "/".join(parts[:i])
    return posixpath.dirname(path)


def _spec_home(path: str) -> str:
    """The folder that holds the spec's `docs` folder, else the folder above the spec's own folder."""
    parts = path.split("/")[:-1]
    if "docs" in parts:
        return "/".join(parts[:len(parts) - 1 - parts[::-1].index("docs")])
    return posixpath.dirname(posixpath.dirname(path))


def _under(path: str, folder: str) -> bool:
    return not folder or path.startswith(folder + "/")


def _module(path: str, files: set[str]) -> str:
    """The dotted module name of a Python file from the folder above its package (`src/` layouts included)."""
    parts = path[:-3].split("/")
    if parts[-1] == "__init__":
        parts = parts[:-1]
    if "src" in parts[:-1]:
        return ".".join(parts[len(parts) - parts[::-1].index("src"):])
    start = len(parts) - 1
    while start > 0 and "/".join(parts[:start]) + "/__init__.py" in files:
        start -= 1
    return ".".join(parts[start:]) if start < len(parts) else ""


def _path_pattern(rel: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![\w./-]){re.escape(rel)}(?![\w/-])")


def _module_patterns(module: str) -> list[re.Pattern[str]]:
    """The ways a test names a module: its dotted name (also behind a loader's `<prefix>_`), or `from <parent> import
    <name>`. A one-part name counts only after `import` or `from`."""
    if not module:
        return []
    if "." not in module:
        return [re.compile(rf"^\s*(?:import|from)\s+{re.escape(module)}\b", re.M)]
    parent, _, name = module.rpartition(".")
    return [re.compile(rf"(?:(?<![\w.])|(?<=_)){re.escape(module)}(?![\w])"),
            re.compile(rf"from\s+(?:\w+_)?{re.escape(parent)}\s+import\s+[^\n]*\b{re.escape(name)}\b")]


def _reads(test: str, text: str, path: str, files: set[str]) -> str:
    """FSI-B3: `path` when the test names the file by its path from the root or from the test's project folder,
    `module` when it names a Python file's module, else ''."""
    if _path_pattern(path).search(text):
        return "path"
    project = _project(test)
    if project and _under(path, project) and _path_pattern(path[len(project) + 1:]).search(text):
        return "path"
    if path.endswith(".py") and any(p.search(text) for p in _module_patterns(_module(path, files))):
        return "module"
    return ""


def file_index(read: Callable[[str], str | None], specs: Sequence[str], tests: Sequence[str],
               files: Sequence[str], plan: fmt.Plan | None = None) -> dict[str, Entry]:
    """The entries of the file-to-spec index for `files`, and for no other file.

    `read` gives a repository file's text (None when it cannot be read); `specs` are the repository's spec files and
    `tests` its test files, both as repository paths; `plan` is the plan whose task rows name files, if any."""
    spec_text = {p: read(p) or "" for p in dict.fromkeys(specs)}
    defines: dict[str, str] = {}
    for path, text in spec_text.items():
        for ident in fmt.defined_ids(text):
            defines.setdefault(ident, path)
    test_text = {p: read(p) or "" for p in dict.fromkeys(tests)}
    # A test carries an id for the spec that defines it when the test lies below that spec's home folder (FSI-B4): the
    # tests of one component pin that component's specs, and an id a test uses as fixture text pins nothing elsewhere.
    homes = {s: _spec_home(s) for s in spec_text}
    carried = {p: {i for i in fmt.linked_ids(t) if i in defines and _under(p, homes[defines[i]])}
               for p, t in test_text.items()}
    repo = set(spec_text) | set(test_text) | set(files)
    used_by = fmt.users(list(spec_text.items()))
    rows = plan.rows if plan is not None else []
    req_ids = plan.requirement_ids if plan is not None else {}
    out: dict[str, Entry] = {}
    for path in dict.fromkeys(files):
        entry = Entry(path=path)

        def own(spec: str, how: str, entry: Entry = entry) -> None:
            if how not in entry.owners.setdefault(spec, []):
                entry.owners[spec].append(how)

        for row in rows:  # FSI-B2
            if row.file != path:
                continue
            ids = fmt.linked_ids(row.proves) | {i for r in row.req for i in req_ids.get(r, set())}
            for ident in sorted(ids):
                if ident in defines:
                    own(defines[ident], f"row {row.id}")
        if path in test_text:  # a test owns itself through the ids it carries
            for ident in sorted(carried[path]):
                own(defines[ident], path)
        for test, text in test_text.items():  # FSI-B3, FSI-B4
            how = _reads(test, text, path, repo) if test != path and text else ""
            if not how:
                continue
            entry.readers.append(test)
            if how == "path":
                entry.by_path.append(test)
            for ident in sorted(carried[test]):
                own(defines[ident], test)
        if path.endswith(".spec.md"):
            mine = set(fmt.defined_ids(spec_text.get(path) or read(path) or ""))
            entry.carriers = [t for t, ids in carried.items() if ids & mine]
            home = _spec_home(path)
            entry.form_tests = [t for t, text in test_text.items() if _under(t, home) and SPEC_GLOB.search(text)]
        entry.dependents = sorted({d for spec in entry.owners for d in used_by.get(spec, set())} - set(entry.owners))
        out[path] = entry
    return out
