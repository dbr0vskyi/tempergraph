"""The traceability matrix's collection (spec `traceability-matrix.spec.md`, RCM-B10, RCM-B11): the tests that the
repository's declared collection commands list, read through the check context."""

from __future__ import annotations

import json
import os
import posixpath
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, NamedTuple

COMMANDS_FILE = "tempergraph.commands.json"
_LINE = re.compile(r"^(?P<path>[^\s:][^\s]*?)::(?P<rest>\S.*)$")
_CD = re.compile(r"^cd\s+([A-Za-z0-9_./-]+)\s*&&\s*")


class Collected(NamedTuple):
    """One collected test: its file relative to the repository and its name."""
    file: str
    name: str


@dataclass
class Collection:
    """What the collection commands listed. `reason` is empty when the collection can be read (TRM-B7); `seconds` is
    the time the commands ran, a collection that could not be read included (TRM-B13)."""
    tests: list[Collected] = field(default_factory=list)
    seconds: float = 0.0
    reason: str = ""


def declared(workdir: Path) -> list[str]:
    """The `collect_commands` of the repository's commands file; a missing or invalid file declares none."""
    try:
        doc = json.loads((workdir / COMMANDS_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    got = doc.get("collect_commands") if isinstance(doc, dict) else None
    if not isinstance(got, list):
        return []
    return list(dict.fromkeys(" ".join(c.split()) for c in got if isinstance(c, str) and c.strip()))


class TestFileCommand(NamedTuple):
    """The command that runs one test file (RCM-B12) and the folder it runs in (empty: the repository's root)."""
    command: str
    folder: str


def _commands_doc(workdir: Path) -> dict[str, Any]:
    try:
        doc = json.loads((workdir / COMMANDS_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return doc if isinstance(doc, dict) else {}


def _texts(doc: dict[str, Any], key: str) -> list[str]:
    got = doc.get(key)
    return [" ".join(c.split()) for c in got if isinstance(c, str) and c.strip()] if isinstance(got, list) else []


def test_file_command(workdir: Path, file: str) -> TestFileCommand | None:
    """RCM-B12: the first `test_file_commands` command that starts with a declared `commands` command and holds
    `file`, with the file's path, written from the command's folder, as its last word; `None` when none does."""
    doc = _commands_doc(workdir)
    declared_commands = _texts(doc, "commands")
    for text in _texts(doc, "test_file_commands"):
        m = _CD.match(text)
        folder = m.group(1).strip("/") if m else ""
        rest = text[m.end():] if m else text
        if not any(rest == c or rest.startswith(c + " ") for c in declared_commands):
            continue
        if folder and not file.startswith(folder + "/"):
            continue
        return TestFileCommand(f"{text} {file[len(folder) + 1:] if folder else file}", folder)
    return None


class TestFileFailures(NamedTuple):
    """RCM-B15: how a test file's runner ends when a test failed: the exit codes (other than 0) and a pattern."""
    exit_codes: tuple[int, ...]
    pattern: str | None


def test_file_failures(workdir: Path, file: str) -> TestFileFailures | None:
    """RCM-B15: the `test_file_failures` entry for the `test_file_commands` command that runs `file`, or `None` when
    the key is absent, the entry is no object, it gives neither field or its pattern is no regular expression."""
    got = test_file_command(workdir, file)
    if got is None:
        return None
    prefix = got.command[:-len(file[len(got.folder) + 1:] if got.folder else file)].strip()
    return _ending(_entry(_commands_doc(workdir), prefix))


def _entry_command(doc: dict[str, Any], command: str) -> str | None:
    """RCM-B16: the first `test_file_commands` command, in that list's order, that is `command` or its prefix."""
    text = " ".join(command.split())
    return next((c for c in _texts(doc, "test_file_commands") if text == c or text.startswith(c + " ")), None)


def _entry(doc: dict[str, Any], key: str | None) -> dict[str, Any] | None:
    """The `test_file_failures` entry of the `test_file_commands` command `key`, or `None`."""
    failures = doc.get("test_file_failures")
    if key is None or not isinstance(failures, dict):
        return None
    entry = next((v for k, v in failures.items() if " ".join(str(k).split()) == key), None)
    return entry if isinstance(entry, dict) else None


def declared_end(workdir: Path, command: str) -> TestFileFailures | None:
    """RCM-B15: how a failed test ends a run of the verification command `command`, or `None`."""
    doc = _commands_doc(workdir)
    return _ending(_entry(doc, _entry_command(doc, command)))


def _ending(entry: dict[str, Any] | None) -> TestFileFailures | None:
    if entry is None:
        return None
    codes_raw = entry.get("exit_codes")
    codes = tuple(c for c in codes_raw if isinstance(c, int) and not isinstance(c, bool) and c != 0) \
        if isinstance(codes_raw, list) else ()
    pattern = entry.get("pattern")
    if not isinstance(pattern, str) or not pattern:
        pattern = None
    if pattern is not None:
        try:
            re.compile(pattern)
        except re.error:
            return None
    if not codes and pattern is None:
        return None
    return TestFileFailures(codes, pattern)


def names_pattern(workdir: Path, command: str) -> re.Pattern[str] | None:
    """RCM-B16, RCM-B17: the compiled (line-anchored: `^` and `$` match at each line) `names` pattern of the
    `test_file_failures` entry of the first `test_file_commands` command that is a prefix of `command`; `None` when
    there is none or the `names` is not text with exactly one capture group that compiles."""
    doc = _commands_doc(workdir)
    entry = _entry(doc, _entry_command(doc, command))
    names = entry.get("names") if entry else None
    if not isinstance(names, str) or not names:
        return None
    try:
        compiled = re.compile(names, re.MULTILINE)
    except re.error:
        return None
    return compiled if compiled.groups == 1 else None


def run_named(workdir: Path, command: str, names: list[str]) -> str | None:
    """RCM-B19, RCM-B20, RCM-B22: the command that runs the failing tests `names` of the verification command
    `command` by name, or `None` when its entry declares no run of named tests that can be used, or `command` holds
    after the listed command a word that is no existing file or folder."""
    doc = _commands_doc(workdir)
    key = _entry_command(doc, command)
    entry = _entry(doc, key)
    if key is None or entry is None or names_pattern(workdir, command) is None or _ending(entry) is None:
        return None
    root = os.path.join(workdir, folder_of(key))
    for word in " ".join(command.split())[len(key):].split():
        path = word.split("::", 1)[0]
        if not path or os.path.isabs(path) or not os.path.exists(os.path.join(root, path)):
            return None
    form = entry.get("run_named")
    if not isinstance(form, str) or form.count("{names}") != 1 or form.split().count("{names}") != 1:
        return None
    cd = _CD.match(key)
    base = key[cd.end():] if cd else key
    built = " ".join(form.split()).replace("{command}", base).replace("{names}", " ".join(names))
    if not _declared_command(doc, built):
        return None
    return f"cd {cd.group(1)} && {built}" if cd else built


def _declared_command(doc: dict[str, Any], text: str) -> bool:
    return any(text == c or text.startswith(c + " ") for c in _texts(doc, "commands"))


class RunFirst(NamedTuple):
    """RCM-B21: a run-first command and the folder of its `cd` (empty: the repository's root)."""
    command: str
    folder: str


def folder_of(command: str) -> str:
    """The folder a leading `cd <folder> &&` names, or the root (empty)."""
    cd = _CD.match(" ".join(command.split()))
    return cd.group(1).strip("/") if cd else ""


def run_first(workdir: Path) -> list[RunFirst]:
    """RCM-B21: the `run_first` commands that start with a declared command after their `cd`, each once."""
    doc = _commands_doc(workdir)
    return [RunFirst(c, folder_of(c)) for c in dict.fromkeys(_texts(doc, "run_first"))
            if _declared_command(doc, _CD.sub("", c))]


def is_long(workdir: Path, command: str) -> bool:
    """TRN-B27: a `long_commands` entry is the first whole words of `command` after its `cd`."""
    words = _CD.sub("", " ".join(command.split())).split()
    return any(words[:len(p.split())] == p.split() for p in _texts(_commands_doc(workdir), "long_commands"))


def failing_names(run: Any, pattern: re.Pattern[str]) -> list[str]:
    """RCM-B16: the failing names of a run read from its whole output file, each once in first-seen order, spaces
    stripped, empty captures dropped; no readable file names no test (the kept tail is never read)."""
    if not getattr(run, "output_path", None):
        return []
    try:
        text = Path(run.output_path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    found: dict[str, None] = {}
    for m in pattern.finditer(text):
        name = (m.group(1) or "").strip()
        if name:
            found.setdefault(name)
    return list(found)


def test_helpers(workdir: Path) -> list[str]:
    """RCM-B13: the `test_helpers` entries that are paths inside the repository; an absolute path, a path with a
    `..` part and an entry that is no text are dropped."""
    got = _commands_doc(workdir).get("test_helpers")
    out: list[str] = []
    for entry in got if isinstance(got, list) else []:
        if not isinstance(entry, str) or not entry.strip():
            continue
        path = posixpath.normpath(entry.strip())
        if path.startswith("/") or ".." in path.split("/") or path == ".":
            continue
        if path not in out:
            out.append(path)
    return out


def is_helper(helpers: list[str], path: str) -> bool:
    """RCM-B13: `path` is a listed helper file or lies inside a listed helper folder."""
    return any(path == h or path.startswith(h + "/") for h in helpers)


def tests_never_run(workdir: Path) -> list[str]:
    """RCM-B18: the `tests_never_run` entries that are paths inside the repository, normalised and each once; an
    absolute path, a path with a `..` part and an entry that is no text are dropped, and a value that is no list
    declares nothing."""
    got = _commands_doc(workdir).get("tests_never_run")
    out: list[str] = []
    for entry in got if isinstance(got, list) else []:
        if not isinstance(entry, str) or not entry.strip():
            continue
        path = posixpath.normpath(entry.strip())
        if path.startswith("/") or ".." in path.split("/") or path == ".":
            continue
        if path not in out:
            out.append(path)
    return out


def is_never_run(paths: list[str], test: str) -> bool:
    """RCM-B18: `test` is a declared never-run path or lies inside a declared never-run folder."""
    return any(test == p or test.startswith(p + "/") for p in paths)


def python_path(workdir: Path) -> list[str] | None:
    """RCM-B14: the `python_path` list of folders (an empty list included), or `None` when the key is absent or
    holds no list."""
    got = _commands_doc(workdir).get("python_path")
    if not isinstance(got, list):
        return None
    return [p for p in got if isinstance(p, str)]


def parse_lines(text: str, workdir: Path, folder: str = "") -> list[Collected]:
    """RCM-B11: each line `path::name` is a test; the file is relative to `folder`, the name has no bracketed tail and
    no part before a further `::`. An absolute path or a path that is no file of the repository is no test."""
    root = workdir.resolve()
    found: list[Collected] = []
    for raw in text.splitlines():
        m = _LINE.match(raw.strip())
        if m is None:
            continue
        path = m.group("path")
        if path.startswith("/") or ".." in path.split("/"):
            continue
        rel = posixpath.normpath(posixpath.join(folder, path)) if folder else posixpath.normpath(path)
        target = (workdir / rel).resolve()
        if not target.is_file() or not target.is_relative_to(root):
            continue
        name = m.group("rest").split("[", 1)[0].rsplit("::", 1)[-1].strip()
        if name:
            found.append(Collected(rel, name))
    return found


def _output(run: Any) -> str:
    try:
        return Path(run.output_path).read_text(encoding="utf-8", errors="replace") if run.output_path else run.tail
    except OSError:
        return str(run.tail or "")


def read_collection(ctx: Any, quick: bool = False) -> Collection:
    """Run each declared collection command through the check context under the check's own limit and read the
    tests its lines list. Runs nothing on the quick lane (TRM-B8)."""
    if quick:
        return Collection(reason="the run is on the quick lane")
    commands = declared(ctx.workdir)
    if not commands:
        return Collection(reason="no collection command is declared")
    out = Collection()
    seen: set[Collected] = set()
    for text in commands:
        run = ctx.run(text)
        out.seconds += float(run.duration_s or 0)
        why = _failure(text, run)
        if why:
            out.tests, out.reason = [], why
            return out
        m = _CD.match(text)
        for test in parse_lines(_output(run), ctx.workdir, m.group(1) if m else ""):
            if test not in seen:
                seen.add(test)
                out.tests.append(test)
    if not out.tests:
        out.reason = "the collection commands printed no line of the form path::name"
    return out


ENTRY_NONE = "no lead found"
ENTRY_AROUND = "around the entry"
DIRECTORY = ".tempergraph/traceability"
COLUMNS = ("Criterion", "Behaviours", "Test", "Entry")


@dataclass
class Row:
    """One pair of an asked criterion and a collected test that carries it (TRM-B1)."""
    criterion: str
    behaviours: list[str]
    file: str
    test: str
    skipped: bool
    entry: str


@dataclass
class Matrix:
    rows: list[Row] = field(default_factory=list)

    def proved(self, criterion: str) -> bool:
        """TRM-B6: a criterion is proved only by a row that is not skipped."""
        return any(r.criterion == criterion and not r.skipped for r in self.rows)

    def has_row(self, criterion: str) -> bool:
        return any(r.criterion == criterion for r in self.rows)


def behaviours_of(spec_text: str, criterion: str) -> list[str]:
    """TRM-B3: the ids in the brackets of a spec criterion's line; none for a criterion of the task."""
    m = re.search(rf"^\s*-\s+{re.escape(criterion)}\s*\(([^)]*)\)", spec_text, re.M)
    return re.findall(r"[A-Z][A-Z0-9]*-B\d+", m.group(1)) if m else []


def _name_pattern(criterion: str) -> re.Pattern[str]:
    slug = re.sub(r"[^a-z0-9]+", "_", criterion.lower()).strip("_")
    return re.compile(rf"(?<![a-z0-9]){re.escape(slug)}(?!\d)")


def entry_of(lead: tuple[str, str] | None) -> str:
    """TRM-B4, TRM-B5: `around the entry` naming what makes the test a lead, else `no lead found`."""
    if lead is None:
        return ENTRY_NONE
    kind, what = lead
    return f"{ENTRY_AROUND} (replaces `{what}`)" if kind == "function" else f"{ENTRY_AROUND} (writes `{what}` by hand)"


def build_matrix(asked: dict[str, list[str]], tests: list[Collected], read: Callable[[str], str | None],
                 spans: Callable[[str, str], list[tuple[str, bool, bool]]],
                 leads: dict[tuple[str, str], tuple[str, str]],
                 where: dict[str, set[str]] | None = None) -> Matrix:
    """TRM-B1 to TRM-B5: a row for each asked criterion (with its behaviours) and each collected test that carries
    it, in the criterion's files when `where` names them. `spans(text, criterion)` is the checks' reader of a test
    file; a test whose text is not found carries a criterion only by its name. Nothing is read from a file a step
    wrote."""
    matrix = Matrix()
    texts: dict[str, str | None] = {}
    for cid, behaviours in asked.items():
        pattern = _name_pattern(cid)
        for test in tests:
            if where is not None and cid in where and test.file not in where[cid]:
                continue
            if test.file not in texts:
                texts[test.file] = read(test.file)
            text = texts[test.file]
            named = bool(pattern.search(test.name.lower()))
            skipped = False
            if text is not None:
                mine = [s for s in spans(text, cid) if s[0] == test.name]
                named = named or any(s[1] for s in mine)
                skipped = any(s[2] for s in mine) or any(
                    s[2] for s in spans(text, test.name) if s[0] == test.name)
            if named:
                matrix.rows.append(Row(cid, list(behaviours), test.file, test.name, skipped,
                                       entry_of(leads.get((test.file, test.name)))))
    return matrix


def render(matrix: Matrix) -> str:
    """TRM-B10: a text table with the columns criterion, behaviours, test and entry."""
    def cell(x: str) -> str:
        return x.replace("|", "\\|").replace("\n", " ")
    out = ["| " + " | ".join(COLUMNS) + " |", "|" + "---|" * len(COLUMNS)]
    for r in matrix.rows:
        test = f"{r.file}::{r.test}" + (" (skipped)" if r.skipped else "")
        out.append("| " + " | ".join(cell(x) for x in (r.criterion, ", ".join(r.behaviours) or "-", test, r.entry)) + " |")
    return "\n".join(out) + "\n"


def write_document(workdir: Path, check: str, matrix: Matrix) -> str:
    """TRM-B10, TRM-B12: write the matrix to `.tempergraph/traceability/<check>.md`, rewriting what is there and
    reading none of it; returns the path relative to the workspace."""
    rel = f"{DIRECTORY}/{check}.md"
    target = workdir / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(f"# Traceability matrix: {check}\n\n" + render(matrix), encoding="utf-8")
    return rel


def record_time(workdir: Path, check: str, seconds: float, item: str | None = None) -> None:
    """TRM-B13: add the seconds of a check (and of a phase item) to `.tempergraph/traceability/time.json`, with the
    total of all entries. An entry of the same key adds up."""
    target = workdir / DIRECTORY / "time.json"
    try:
        doc = json.loads(target.read_text(encoding="utf-8"))
        entries = {str(k): float(v) for k, v in doc.get("entries", {}).items()}
    except (OSError, ValueError, AttributeError, TypeError):
        entries = {}
    key = f"{check}:{item}" if item else check
    entries[key] = round(entries.get(key, 0.0) + float(seconds), 3)
    target.parent.mkdir(parents=True, exist_ok=True)
    total = round(sum(entries.values()), 3)
    target.write_text(json.dumps({"entries": entries, "total_s": total}, indent=2) + "\n", encoding="utf-8")


def _failure(text: str, run: Any) -> str:
    if run.left_to_gate:
        return f"the collection command `{text}` is left to the gate"
    if run.not_started:
        refused = run.extra.get("refused")
        return f"the collection command `{text}` was refused ({refused})" if refused \
            else f"the collection command `{text}` did not start"
    if run.timed_out:
        return f"the collection command `{text}` timed out"
    if run.exit_code != 0:
        return f"the collection command `{text}` exited with code {run.exit_code}"
    return ""
