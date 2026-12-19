"""What a program can decide about the places the code judge grades from (specs file-spec-index FSI-B11, FSI-B12).

The module is pure: the check hands it texts and numbers and takes lines back. It holds the statement of each related
spec (which behaviours name a file, module or identifier the run touched, or that none does, with what was searched)
and the cap of the related-specs list with the count of specs left out."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from . import specfmt as fmt

RELATED_CAP = 60
STATEMENT_CHARS = 4000
IDENTIFIER_SUFFIXES = (".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs")
DEF_HEAD = re.compile(r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:def|class|function)\s+(\w+)")
CODE_SPAN = re.compile(r"`([^`\n]+)`")
HEADING_LINE = re.compile(r"^#{1,3}\s")


@dataclass(frozen=True)
class Touched:
    """What the run touched: changed source files, the module names of the Python ones and the identifiers whose
    definition a changed source file has on a line the run added or removed."""

    files: tuple[str, ...] = ()
    modules: tuple[str, ...] = ()
    names: tuple[str, ...] = field(default=())


def module_names(path: str) -> list[str]:
    """The dotted names a Python file is imported by: each suffix of its path of at least two parts."""
    if not path.endswith(".py"):
        return []
    parts = list(PurePosixPath(path[:-3]).parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return [".".join(parts[i:]) for i in range(len(parts) - 1)]


def defined_names(text: str) -> dict[str, int]:
    """Name -> the line (1-based) where a function or class of that name is defined."""
    out: dict[str, int] = {}
    for number, line in enumerate(text.splitlines(), 1):
        m = DEF_HEAD.match(line)
        if m:
            out.setdefault(m.group(1), number)
    return out


def touched_identifiers(now: str | None, base: str | None, added: Iterable[int]) -> list[str]:
    """Identifiers of one changed source file that the run touched: a definition on an added line, a definition the
    file no longer has, and every definition of a removed file (each of its lines counts as removed, FSI-B11)."""
    old = defined_names(base) if base else {}
    if now is None:
        return sorted(old)
    new = defined_names(now)
    added_lines = set(added)
    return sorted({n for n, line in new.items() if line in added_lines} | {n for n in old if n not in new})


def touched(files: Iterable[str], names: Iterable[str]) -> Touched:
    files = list(dict.fromkeys(files))
    modules = list(dict.fromkeys(m for f in files for m in module_names(f)))
    return Touched(tuple(files), tuple(modules), tuple(dict.fromkeys(names)))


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


def statement(spec_path: str, text: str, touch: Touched) -> str:
    """The statement of one related spec: the ids and lines of the behaviours that name something the run touched,
    or that it names none with the numbers searched. A statement over 4,000 characters keeps the ids and the lines
    and says how many names it found instead of listing them."""
    blocks = _blocks(text)
    hits: list[tuple[str, list[tuple[int, list[str]]]]] = []
    for bid, lines in blocks:
        got = [(n, m) for n, line in lines if (m := _matches(spec_path, line, touch))]
        if got:
            hits.append((bid, got))
    if not hits:
        return (f"Statement of {spec_path}: names none (searched {len(touch.files)} files, {len(touch.modules)} "
                f"modules, {len(touch.names)} identifiers; {len(blocks)} behaviours)")
    full = "; ".join(f"{bid} ({_lines(got)}: {', '.join(dict.fromkeys(x for _, m in got for x in m))})"
                     for bid, got in hits)
    line = f"Statement of {spec_path}: names touched code in {full}"
    if len(line) <= STATEMENT_CHARS:
        return line
    count = len({x for _, got in hits for _, m in got for x in m})
    short = "; ".join(f"{bid} ({_lines(got)})" for bid, got in hits)
    return f"Statement of {spec_path}: names touched code in {short}; {count} names"


def _lines(got: list[tuple[int, list[str]]]) -> str:
    numbers = [str(n) for n, _ in got]
    return ("line " if len(numbers) == 1 else "lines ") + ", ".join(numbers)


def cap_related(specs: list[str]) -> tuple[list[str], int]:
    """The related specs the evidence lists and how many it leaves out beyond the cap."""
    return specs[:RELATED_CAP], max(0, len(specs) - RELATED_CAP)


def left_out_line(left: int, total: int) -> str:
    return f"Related specs left out: {left} of {total} (the list is cut at {RELATED_CAP})"


def statements(specs: list[str], read: Callable[[str], str | None], touch: Touched) -> list[str]:
    """One statement line for each spec; a spec that cannot be read is stated as naming none with 0 behaviours."""
    return [statement(p, read(p) or "", touch) for p in specs]
