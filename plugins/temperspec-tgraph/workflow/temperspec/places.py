"""What a program can decide about the places the code judge grades from (specs file-spec-index FSI-B11, FSI-B12).

The module reads no repository: the check hands it texts and numbers and takes lines back (and the one document of the
places is written here). It holds the statement of each related
spec (which behaviours name a file, module or identifier the run touched, or that none does, with what was searched)
and the cap of the related-specs list with the count of specs left out."""

from __future__ import annotations

import ast
import difflib
import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

from . import specfmt as fmt

RELATED_CAP = 60
STATEMENT_CHARS = 4000
PARSED_SUFFIXES = (".py",)  # the files whose definitions the check can parse; any other changed source is undecided
DATA_SUFFIXES = (".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".txt", ".csv", ".lock", ".svg", ".xml")  # no definitions
MAX_DIFF_LINES = 20000  # a file longer than this is not compared line by line: undecided
CODE_SPAN = re.compile(r"`([^`\n]+)`")
HEADING_LINE = re.compile(r"^#{1,3}\s")


@dataclass(frozen=True)
class Touched:
    """What the run touched: changed source files, the module names of the Python ones and the identifiers of every
    function, method or class that has a line the run added or removed inside its range. `undecided` lists the changed
    files whose identifiers the program could not decide (a language it does not parse, a file that does not parse,
    a file it could not compare): a spec that names none of the touched is not settled by that."""

    files: tuple[str, ...] = ()
    modules: tuple[str, ...] = ()
    names: tuple[str, ...] = field(default=())
    undecided: tuple[str, ...] = field(default=())


def module_names(path: str) -> list[str]:
    """The dotted names a Python file is imported by: each suffix of its path of at least two parts."""
    if not path.endswith(".py"):
        return []
    parts = list(PurePosixPath(path[:-3]).parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return [".".join(parts[i:]) for i in range(len(parts) - 1)]


def can_parse(path: str) -> bool:
    """Whether the program decides the identifiers of this changed file: a Python file, or a data file with none."""
    return path.endswith(PARSED_SUFFIXES + DATA_SUFFIXES)


def definitions(text: str) -> list[tuple[str, int, int]] | None:
    """(name, first line, last line) of every function, method and class of a Python text, a decorator's line the
    first, nested ones too; None when the text does not parse."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None
    out: list[tuple[str, int, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            first = min([node.lineno] + [d.lineno for d in node.decorator_list])
            out.append((node.name, first, node.end_lineno or node.lineno))
    return out


def changed_lines(now: str, base: str) -> tuple[set[int], set[int]]:
    """The 1-based lines of the new text the run added and of the old text it removed."""
    new, old = now.splitlines(), base.splitlines()
    added: set[int] = set()
    removed: set[int] = set()
    for tag, a1, a2, b1, b2 in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag != "equal":
            removed.update(range(a1 + 1, a2 + 1))
            added.update(range(b1 + 1, b2 + 1))
    return added, removed


def touched_identifiers(now: str | None, base: str | None) -> list[str] | None:
    """The identifiers of one changed Python file that the run touched: each function, method or class with an added
    line inside its range in the new text or a removed line inside its range in the old text, so a body-only edit, an
    edit inside a method (the method and its class), a removed body line and a new definition all count; every
    definition of a removed file. None when the program cannot decide: a text that does not parse or is too long."""
    old = definitions(base) if base is not None else []
    new = definitions(now) if now is not None else []
    if old is None or new is None:
        return None
    if now is None:
        return sorted({n for n, _, _ in old})
    if base is None:
        return sorted({n for n, _, _ in new})
    if max(len(now.splitlines()), len(base.splitlines())) > MAX_DIFF_LINES:
        return None
    added, removed = changed_lines(now, base)
    hit = {n for n, a, b in new if any(a <= x <= b for x in added)}
    hit |= {n for n, a, b in old if any(a <= x <= b for x in removed)}
    return sorted(hit)


def touched(files: Iterable[str], names: Iterable[str], undecided: Iterable[str] = ()) -> Touched:
    files = list(dict.fromkeys(files))
    modules = list(dict.fromkeys(m for f in files for m in module_names(f)))
    return Touched(tuple(files), tuple(modules), tuple(dict.fromkeys(names)), tuple(dict.fromkeys(undecided)))


def _blocks(text: str) -> list[tuple[str, list[tuple[int, str]]]]:
    """(behaviour id, its lines as (number, text)) for each behaviour heading of a spec, with its scenarios."""
    out: list[tuple[str, list[tuple[int, str]]]] = []
    for number, line in enumerate(text.splitlines(), 1):
        head = fmt.BEHAVIOUR_HEAD.match(line)
        if head:
            out.append((head.group(1), [(number, line)]))
        elif HEADING_LINE.match(line):
            out.append(("", []))  # another heading ends the behaviour
        elif out and out[-1][0]:
            out[-1][1].append((number, line))
    return [(bid, lines) for bid, lines in out if bid]


def _matches(spec_path: str, line: str, touch: Touched) -> list[str]:
    """The touched names a line of a spec holds."""
    root = spec_path.split("/docs/", 1)[0] + "/" if "/docs/" in spec_path else ""
    found: list[str] = []
    for path in touch.files:
        rel = path[len(root):] if root and path.startswith(root) else path
        if path in line or (rel != path and rel in line):
            found.append(path)
    for module in touch.modules:
        if re.search(rf"(?<![\w.]){re.escape(module)}(?![\w])", line):
            found.append(module)
    wanted = set(touch.names)
    for span in CODE_SPAN.findall(line):
        found += [t for t in dict.fromkeys(re.findall(r"\w+", span)) if t in wanted]
    return list(dict.fromkeys(found))


def _hits(spec_path: str, text: str,
          touch: Touched) -> list[tuple[str, tuple[int, int], list[tuple[int, list[str]]]]]:
    """For each behaviour of a spec that names something the run touched: its id, its span of lines and the lines
    that name something with the touched names they hold."""
    out: list[tuple[str, tuple[int, int], list[tuple[int, list[str]]]]] = []
    for bid, lines in _blocks(text):
        got = [(n, m) for n, line in lines if (m := _matches(spec_path, line, touch))]
        if got:
            filled = [n for n, line in lines if line.strip()]
            out.append((bid, (lines[0][0], filled[-1] if filled else lines[0][0]), got))
    return out


def _undecided_note(touch: Touched) -> str:
    shown = ", ".join(touch.undecided[:5]) + (f" and {len(touch.undecided) - 5} more" if len(touch.undecided) > 5 else "")
    return f"the identifiers of {len(touch.undecided)} changed files were not decided ({shown})"


def statement(spec_path: str, text: str | None, touch: Touched) -> str:
    """The statement of one related spec: the ids and lines of the behaviours that name something the run touched,
    or that it names none with the numbers searched, or that the program could not decide (a spec it could not read,
    or changed files whose identifiers it did not decide, FSI-B11): never "names none" then. A statement over 4,000
    characters keeps the ids and the lines and says how many names it found instead of listing them."""
    if text is None:
        return f"Statement of {spec_path}: could not decide, the spec could not be read"
    hits = [(bid, got) for bid, _, got in _hits(spec_path, text, touch)]
    if not hits:
        if touch.undecided:
            return (f"Statement of {spec_path}: could not decide, {_undecided_note(touch)}; it names no touched file, "
                    f"module or decided identifier (searched {len(touch.files)} files, {len(touch.modules)} modules, "
                    f"{len(touch.names)} identifiers; {len(_blocks(text))} behaviours)")
        return (f"Statement of {spec_path}: names none (searched {len(touch.files)} files, {len(touch.modules)} "
                f"modules, {len(touch.names)} identifiers; {len(_blocks(text))} behaviours)")
    full = "; ".join(f"{bid} ({_lines(got)}: {', '.join(dict.fromkeys(x for _, m in got for x in m))})"
                     for bid, got in hits)
    line = f"Statement of {spec_path}: names touched code in {full}"
    if len(line) > STATEMENT_CHARS:
        count = len({x for _, got in hits for _, m in got for x in m})
        short = "; ".join(f"{bid} ({_lines(got)})" for bid, got in hits)
        line = f"Statement of {spec_path}: names touched code in {short}; {count} names"
    return line + (f"; could not decide further, {_undecided_note(touch)}" if touch.undecided else "")


def _lines(got: list[tuple[int, list[str]]]) -> str:
    numbers = [str(n) for n, _ in got]
    return ("line " if len(numbers) == 1 else "lines ") + ", ".join(numbers)


def cap_related(specs: list[str]) -> tuple[list[str], int]:
    """The related specs the evidence lists and how many it leaves out beyond the cap."""
    return specs[:RELATED_CAP], max(0, len(specs) - RELATED_CAP)


def left_out_line(left: int, total: int) -> str:
    return f"Related specs left out: {left} of {total} (the list is cut at {RELATED_CAP})"


def statements(specs: list[str], read: Callable[[str], str | None], touch: Touched) -> list[str]:
    """One statement line for each spec; a spec that cannot be read is stated as undecided."""
    return [statement(p, read(p), touch) for p in specs]


# -- the places of the code judge (judge-places JPL-B1 to JPL-B3) ---------------------------------------------------

UNIT_LINES = 100  # one place of each kind for every 100 changed source lines, rounded up
FLOOR = 8
CEILING = 30
MAX_READERS = 20  # the places the gate's readers take
NAME_CHARS = 40
DIRECTORY = ".tempergraph/places"
DOCUMENT = f"{DIRECTORY}/code.md"
SPECS, ROWS, TESTS = "related specs", "files of rows", "tests"
KINDS = (SPECS, ROWS, TESTS)
ORDERS = {SPECS: "the spec with the most behaviours that name touched code first",
          ROWS: "most changed lines first, files with no count after them in plan order",
          TESTS: "the only proof of a criterion first, then leads, then the rest in the order of the `Criterion tests` line"}
JUDGE, READER, NOBODY = "the judge", "a reader", "nobody"


@dataclass
class Place:
    """One place the judge's grade can rest on: its name, path and lines to open, what a reader compares there, and who
    reads it."""

    name: str
    kind: str
    path: str
    lines: str
    compare: str = ""
    mark: str = JUDGE
    reason: str = ""


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def named(base: str, used: set[str]) -> str:
    """A slug of at most 40 characters that no place of the change has yet."""
    stem = slug(base)[:NAME_CHARS].strip("-") or "place"
    name, n = stem, 1
    while name in used:
        n += 1
        tail = f"-{n}"
        name = stem[:NAME_CHARS - len(tail)].rstrip("-") + tail
    used.add(name)
    return name


def span(start: int, end: int) -> str:
    return str(start) if start == end else f"{start}-{end}"


def budget(total: int | None) -> tuple[int, str]:
    """The budget of each kind and the rule with its reason: one place per 100 changed source lines, rounded up, within
    the floor and the ceiling; the floor when the lines are not counted."""
    if total is None:
        return FLOOR, ("the floor; changed source lines not counted: no base commit to compare with, or git diff "
                       "failed")
    raw = -(-total // UNIT_LINES)
    note = f", raised to the floor {FLOOR}" if raw < FLOOR else f", cut to the ceiling {CEILING}" if raw > CEILING else ""
    return min(CEILING, max(FLOOR, raw)), (f"one per {UNIT_LINES} changed source lines, rounded up, floor {FLOOR}, "
                                           f"ceiling {CEILING}; {total} changed source lines give {raw}{note}")


def related_places(specs: list[str], read: Callable[[str], str | None], touch: Touched, used: set[str]) -> list[Place]:
    """A place for each related spec that names touched code or that the program could not settle (a spec it could not
    read, changed files whose identifiers it did not decide), the spec with the most naming behaviours first."""
    found: list[tuple[int, int, Place]] = []
    for index, path in enumerate(specs):
        text = read(path)
        hits = _hits(path, text or "", touch)
        if not hits:
            if text is None or touch.undecided:
                why = "the spec could not be read" if text is None else _undecided_note(touch)
                found.append((0, index, Place(named(f"spec-{path.rsplit('/', 1)[-1].removesuffix('.md').removesuffix('.spec')}", used),
                                              SPECS, path, "1-" + str(max(1, len((text or "").splitlines()))),
                                              f"the whole spec, not decided by the check: {why}")))
            continue
        compare = "; ".join(f"{bid} (line{'s' if len(got) > 1 else ''} {', '.join(str(n) for n, _ in got)}): "
                            f"{', '.join(dict.fromkeys(x for _, m in got for x in m))}" for bid, _, got in hits)
        stem = path.rsplit("/", 1)[-1].removesuffix(".md").removesuffix(".spec")
        found.append((-len(hits), index, Place(named(f"spec-{stem}", used), SPECS, path,
                                               ", ".join(span(a, b) for _, (a, b), _ in hits), compare)))
    return [p for _, _, p in sorted(found, key=lambda f: f[:2])]


def mark(found: list[Place], size: int) -> None:
    """Mark each place (JPL-B3): for a reader each related spec and each place beyond the budget of its kind, in the
    order of the evidence, up to the places the readers take; for nobody each other place beyond the budget; for the
    judge every other place."""
    taken = 0
    seen: dict[str, int] = {}
    for place in found:
        seen[place.kind] = seen.get(place.kind, 0) + 1
        beyond = seen[place.kind] > size
        if not (beyond or place.kind == SPECS):
            place.mark, place.reason = JUDGE, ""
        elif taken < MAX_READERS:
            taken += 1
            place.mark, place.reason = READER, ""
        elif beyond:
            place.mark = NOBODY
            place.reason = f"beyond the budget of {place.kind} ({size}) and the {MAX_READERS} places of the readers are taken"
        else:
            place.mark, place.reason = JUDGE, ""  # a related spec within the budget with no reader left: every other place


def _line(place: Place) -> str:
    single = re.fullmatch(r"\d+", place.lines) is not None
    where = f"{place.path} line{'' if single else 's'} {place.lines}"
    return f"- {place.name}: {where}; for {place.mark}" + (f": {place.reason}" if place.reason else "")


def evidence_lines(found: list[Place], size: int, why: str) -> list[str]:
    """The lines the judge reads: the budget, the readers' share, the places by kind with their marks and the document
    that holds the full list."""
    out = [f"Places budget: {size} places of each kind ({why})"]
    if not found:
        return out + ["Places: none, the change has no place"]
    out.append(f"Places read by a reader: at most {MAX_READERS}, each related spec that names touched code and each "
               "place beyond the budget of its kind, in the order below")
    for kind in KINDS:
        mine = [p for p in found if p.kind == kind]
        if not mine:
            out.append(f"Places, {kind}: none")
            continue
        out.append(f"Places, {kind} ({len(mine)} place{'' if len(mine) == 1 else 's'}, {ORDERS[kind]}; budget {size}):")
        out += [_line(p) for p in mine]
    out.append(f"Places document (the full list): {DOCUMENT}")
    return out


def document(found: list[Place], size: int, why: str, statement_lines: list[str]) -> str:
    """The full list: every place with what a reader compares there, and the statement of each related spec."""
    out = ["# Places of the code judge", "", f"Budget: {size} places of each kind ({why})", ""]
    for kind in KINDS:
        out += [f"## {kind[0].upper() + kind[1:]}", ""]
        mine = [p for p in found if p.kind == kind]
        for p in mine:
            out += [_line(p), f"  - compare: {p.compare or 'the place as a whole'}"]
        out += ["- none"] if not mine else []
        out.append("")
    if statement_lines:
        out += ["## Statements of the related specs", "", *[f"- {s}" for s in statement_lines], ""]
    return "\n".join(out)


MAX_ITEMS = MAX_READERS  # the readers' list: the declaration, the marking and the callable all read this number
READERS_FILE = f"{DIRECTORY}/readers.json"
ITEM_CHARS = 4000
FILE_BYTES = 400_000
READER_INSTRUCTION = (
    "Open the file named in the item at the lines given and report briefly what you read there: what the code or the "
    "text says at those lines, with the line numbers of what you read, and what to compare, as the item says. For a "
    "test, report the call it starts at and the code that call reaches. Give no grade and no verdict: the "
    "report is evidence for a judge, which decides.")


def reader_text(place: Place) -> str:
    """The item of one reader: the place's path and lines and what to compare there (JPL-B5), cut to 4,000 characters."""
    text = f"Kind: {place.kind}\nPath: {place.path}\nLines: {place.lines}\nCompare: {place.compare or 'the place as a whole'}"
    return text[:ITEM_CHARS]


def write_readers(workdir: Path, found: list[Place]) -> None:
    """Write the places marked for a reader as the readers' list; remove the file when the check lists no place."""
    target = workdir / READERS_FILE
    if not found:
        target.unlink(missing_ok=True)
        return
    items = [{"id": p.name, "text": reader_text(p)} for p in found if p.mark == READER]
    target.parent.mkdir(parents=True, exist_ok=True)
    (target.parent / ".gitignore").write_text("*\n", encoding="utf-8")
    target.write_text(json.dumps(items), encoding="utf-8")


def reader_items(ctx: Any) -> list[dict[str, str]]:
    """The gate's list of readers (a callable of the package): the places the check marked for a reader. It returns
    `[]` and never raises when the file is missing, unreadable, not a list of items or longer than `MAX_ITEMS`."""
    try:
        path = Path(ctx.workdir) / READERS_FILE
        if not path.is_file() or path.stat().st_size > FILE_BYTES:
            return []
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, list) or len(raw) > MAX_ITEMS:
            return []
        return [{"id": str(x["id"]), "text": str(x["text"])[:ITEM_CHARS]} for x in raw]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []


def write_document(workdir: Path, text: str | None) -> None:
    """Write the full list beside the check's other state, with a `.gitignore` of its own; remove it when `text` is None."""
    target = workdir / DOCUMENT
    if text is None:
        target.unlink(missing_ok=True)
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    (target.parent / ".gitignore").write_text("*\n", encoding="utf-8")
    target.write_text(text, encoding="utf-8")
