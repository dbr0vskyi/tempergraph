"""Command resolution and the workflow command runner (CHK-B11, CHK-B12, CHK-B13; SEC-B7 "Workflow command runner").

A command reaches a process only as list argv resolved against the workflow's allow-list, with standard
input closed, output to a file, credentials removed from the environment and the process tree ended at
its limit.
"""

from __future__ import annotations

import contextlib
import errno
import json
import os
import re
import signal
import subprocess
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from tempergraph.security.launch import has_shell_metacharacter
from tempergraph.security.scrub import head_tail, scrub

CREDENTIAL_VARS = re.compile(r"(TOKEN|SECRET|PASSWORD|API_KEY|CREDENTIAL|_AUTH)", re.I)
TAIL_LINES = 40
TAIL_CHARS = 8000
_CD_RE = re.compile(r"^cd\s+([A-Za-z0-9_./-]+)\s*&&\s*(.+)$")


REPOSITORY = "@repository"  # in an allow-list or a step's commands: the commands the repository declares
REPO_FILE = "tempergraph.commands.json"
REPO_COMMANDS_MAX = 50


def _plain(text: str) -> bool:
    words = text.split()
    return bool(words) and not has_shell_metacharacter(text) and not any(
        w.startswith("/") or ".." in w.split("/") for w in words)


def repository_commands(workdir: Path) -> list[str]:
    """CHK-B11: the command prefixes a repository declares in `tempergraph.commands.json` at its root, as a
    list or as a map of names to commands. An entry that is not plain words is dropped, never run."""
    try:
        doc = json.loads((workdir / REPO_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    got = doc.get("commands") if isinstance(doc, dict) and doc.get("schema_version") == 1 else None
    items = list(got.values()) if isinstance(got, dict) else got if isinstance(got, list) else []
    out = [" ".join(c.split()) for c in items if isinstance(c, str) and _plain(c)]
    return list(dict.fromkeys(out))[:REPO_COMMANDS_MAX]


def long_commands(workdir: Path) -> list[str]:
    """TRN-B27: the command prefixes a repository lists under `long_commands` in `tempergraph.commands.json` at its
    root (list form only). It adds nothing to the allow-list; an entry that is not plain words is dropped."""
    try:
        doc = json.loads((workdir / REPO_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    got = doc.get("long_commands") if isinstance(doc, dict) and doc.get("schema_version") == 1 else None
    items = got if isinstance(got, list) else []
    out = [" ".join(c.split()) for c in items if isinstance(c, str) and _plain(c)]
    return list(dict.fromkeys(out))[:REPO_COMMANDS_MAX]


def history_commands(workdir: Path) -> list[str]:
    """CRR-B14: the command prefixes a repository lists under `history_commands` in `tempergraph.commands.json` at its
    root (list form only); an entry that is not plain words is dropped, a file the engine cannot use gives none."""
    try:
        text = (workdir / REPO_FILE).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return []
    return history_commands_from_text(text)


def history_commands_from_text(text: str) -> list[str]:
    """CRR-B14: `history_commands` on the text of a `tempergraph.commands.json` read from anywhere."""
    try:
        doc = json.loads(text)
    except ValueError:
        return []
    got = doc.get("history_commands") if isinstance(doc, dict) and doc.get("schema_version") == 1 else None
    items = got if isinstance(got, list) else []
    return list(dict.fromkeys(" ".join(c.split()) for c in items if isinstance(c, str) and _plain(c)))


_REVISION_SUFFIX = re.compile(r"(\^!|\^@|\^-\d*|\^\{[^}]*\})$")


def named_revisions(argv: Sequence[str]) -> list[list[str]]:
    """CRR-B12, CRR-B13: the groups of names git is asked about for the words after the program. A group ties the
    command only when each of its names is a commit: a word or the text after its first `=`; the revision a
    `:<path>`, `^!`, `^@`, `^-`, `^{type}` or leading `^` form is written on; the two ends of a range, `HEAD` for an end
    that is not written."""
    groups: list[list[str]] = []
    for word in argv[1:]:
        texts = [word, word.split("=", 1)[1]] if "=" in word else [word]
        for text in texts:
            groups.append([text])
            revision = _REVISION_SUFFIX.sub("", text.split(":", 1)[0]).removeprefix("^")
            if revision != text:
                groups.append([revision])
            dots = "..." if "..." in text else ".."
            if dots in text:
                first, last = text.split(dots, 1)
                if first or last:
                    groups.append([first or "HEAD", last or "HEAD"])
    return groups


def long_commands_notice(workdir: Path) -> str | None:
    """TRN-B27: one line saying what of `tempergraph.commands.json` protects nothing, or None when all is used.
    It names a count and a position, never an entry's text; a missing file is not a fault."""
    try:
        text = (workdir / REPO_FILE).read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        return f"{REPO_FILE} cannot be read; its `long_commands` protect nothing"
    try:
        doc = json.loads(text)
    except ValueError:
        return f"{REPO_FILE} is not JSON; its `long_commands` protect nothing"
    if not isinstance(doc, dict):
        return f"{REPO_FILE} is not an object; its `long_commands` protect nothing"
    if doc.get("schema_version") != 1:
        return f"{REPO_FILE} has a `schema_version` other than 1; its `long_commands` protect nothing"
    notes: list[str] = []
    unknown = sorted(k for k in doc if k not in ("schema_version", "commands", "long_commands")
                     and "long" in str(k).lower())
    if unknown:
        notes.append(f"unknown key `{unknown[0]}` (did you mean `long_commands`?)")
    got = doc.get("long_commands")
    if got is None:
        pass
    elif not isinstance(got, list):
        notes.append("`long_commands` is not a list")
    else:
        bad = [i for i, c in enumerate(got) if not (isinstance(c, str) and _plain(c))]
        extra = max(0, len(dict.fromkeys(" ".join(c.split()) for i, c in enumerate(got) if i not in bad))
                    - REPO_COMMANDS_MAX)
        if bad:
            notes.append(f"{len(bad)} `long_commands` entries dropped (first at position {bad[0] + 1})")
        if extra:
            notes.append(f"{extra} `long_commands` entries past the {REPO_COMMANDS_MAX}th ignored")
    return f"{REPO_FILE}: " + "; ".join(notes) if notes else None


def test_file_forms(workdir: Path) -> list[tuple[str | None, tuple[str, ...]]]:
    """TRS-B2: the `(folder, words)` of each entry of `test_file_commands` in `tempergraph.commands.json` at the root of
    the workspace, a leading `cd <folder> &&` read off; an entry that is not plain words is dropped, a file the engine
    cannot use gives none."""
    try:
        doc = json.loads((workdir / REPO_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    got = doc.get("test_file_commands") if isinstance(doc, dict) and doc.get("schema_version") == 1 else None
    out: list[tuple[str | None, tuple[str, ...]]] = []
    for c in got if isinstance(got, list) else []:
        if not isinstance(c, str):
            continue
        m = _CD_RE.match(" ".join(c.split()))
        folder, text = (m.group(1), m.group(2)) if m else (None, c)
        if _plain(text) and (folder is None or _plain(folder)):
            out.append((folder, tuple(text.split())))
    return out[:REPO_COMMANDS_MAX]


def names_only_files(forms: Sequence[tuple[str | None, tuple[str, ...]]], argv: Sequence[str], cwd: str | None,
                     workdir: Path, most: int) -> bool:
    """TRS-B2: whether the command is a declared test-file form followed by one to `most` words that each name a file
    of the workspace (a `::` suffix cut off), and nothing else: no option, no folder, no word that is not a plain
    relative path to a file that exists."""
    for folder, words in forms:
        if (folder or None) != (cwd or None) or tuple(argv[:len(words)]) != words:
            continue
        rest = list(argv[len(words):])
        if not rest or len(rest) > most:
            return False
        base = workdir / cwd if cwd else workdir
        for w in rest:
            name = w.split("::", 1)[0]
            if not name or name.startswith(("-", "/")) or ".." in name.split("/") or not _plain(name):
                return False
            try:
                if not (base / name).resolve().is_relative_to(workdir.resolve()) or not (base / name).is_file():
                    return False
            except OSError:
                return False
        return True
    return False


def names_a_path(prefixes: Sequence[str], argv: Sequence[str], cwd: str | None, workdir: Path) -> bool:
    """TRS-B1: whether the words after the longest declared prefix that begins the command name at least one existing
    path of the workspace (a `::` suffix cut off). A word that starts with `-` is an option and the word after it is
    taken as its value, so neither names a path; a command of options alone is the whole suite."""
    matched = [p.split() for p in prefixes if p and tuple(argv[:len(p.split())]) == tuple(p.split())]
    if not matched:
        return False
    rest = list(argv[len(max(matched, key=len)):])
    base = workdir / cwd if cwd else workdir
    value = False
    for w in rest:
        if w.startswith("-"):
            value = True
            continue
        if value:
            value = False
            continue
        name = w.split("::", 1)[0]
        try:
            if name and not name.startswith("/") and ".." not in name.split("/") and _plain(name) \
                    and (base / name).exists():
                return True
        except OSError:
            continue
    return False


def declared_long(prefixes: Sequence[str], argv: Sequence[str]) -> bool:
    """TRN-B27: whether a prefix is whole words at the start of the command's words."""
    return any(p and tuple(argv[:len(p.split())]) == tuple(p.split()) for p in prefixes)


@dataclass(frozen=True)
class OutsideSource:
    """OCR-B1: a repository's declaration of an outside source for a command prefix."""
    prefix: str
    command: str
    name: str
    bound_s: float


_SOURCE_NAME = re.compile(r"^[a-z0-9_-]{1,40}$")
OUTSIDE_BOUND_MAX = 86_400


def _command_plain(text: str) -> bool:
    """OSO-B5: plain words, except that the first word may be an absolute path (never with a `..` segment)."""
    words = text.split()
    return bool(words) and not has_shell_metacharacter(text) and ".." not in words[0].split("/") \
        and not any(w.startswith("/") or ".." in w.split("/") for w in words[1:])


def _source_entry(item: object) -> OutsideSource | None:
    if not isinstance(item, dict):
        return None
    prefix, command, name, bound = item.get("prefix"), item.get("command"), item.get("name"), item.get("bound_s")
    if not (isinstance(prefix, str) and _plain(prefix) and isinstance(command, str) and _command_plain(command)):
        return None
    if not (isinstance(name, str) and _SOURCE_NAME.match(name)):
        return None
    if isinstance(bound, bool) or not isinstance(bound, int | float) or not 0 < bound <= OUTSIDE_BOUND_MAX:
        return None
    return OutsideSource(prefix=" ".join(prefix.split()), command=" ".join(command.split()), name=name, bound_s=bound)


def outside_source(workdir: Path, argv: Sequence[str]) -> OutsideSource | None:
    """OCR-B1: the entry of `outside_sources` in `tempergraph.commands.json` with the longest prefix that begins the
    command's words as `declared_long` matches; None when the file, the list or a matching valid entry is missing."""
    try:
        text = (workdir / REPO_FILE).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return None
    return outside_source_from_text(text, argv)


def outside_source_from_text(text: str, argv: Sequence[str]) -> OutsideSource | None:
    """OCR-B1: `outside_source` on the text of a `tempergraph.commands.json` read from anywhere (OSO-B1)."""
    try:
        doc = json.loads(text)
    except ValueError:
        return None
    got = doc.get("outside_sources") if isinstance(doc, dict) and doc.get("schema_version") == 1 else None
    if not isinstance(got, list):
        return None
    best: OutsideSource | None = None
    for item in got[:REPO_COMMANDS_MAX]:
        entry = _source_entry(item)
        if entry is None or not declared_long([entry.prefix], argv):
            continue
        if best is None or len(entry.prefix.split()) > len(best.prefix.split()):
            best = entry
    return best


def expand(commands: Sequence[str], workdir: Path) -> tuple[str, ...]:
    """A step's commands with `@repository` replaced by what the repository declares."""
    out: list[str] = []
    for c in commands:
        out.extend(repository_commands(workdir) if c == REPOSITORY else [c])
    return tuple(dict.fromkeys(out))


@dataclass(frozen=True, kw_only=True)
class ResolvedCommand:
    argv: tuple[str, ...]
    prefix: str
    cwd: str | None = None
    documented: bool = False
    resolver: str = "allow_list"


@dataclass(frozen=True, kw_only=True)
class CommandRefusal:
    reason: str


@dataclass(kw_only=True)
class CommandRun:
    argv: tuple[str, ...]
    program_path: str = ""
    exit_code: int | None = None
    finished: bool = False
    timed_out: bool = False
    not_started: bool = False
    reused: bool = False
    at_base: bool = False  # CHK-B18: run in a checkout of the run's base commit
    duration_s: float = 0.0
    output_path: str = ""
    tail: str = ""
    extra: dict[str, object] = field(default_factory=dict)
    python_path: list[str] = field(default_factory=list)  # CRE-B5: the workspace folders first on PYTHONPATH
    outcome: str = ""  # KIL-B2: `killed` at the limit, `finished` otherwise, empty for a run that did not start
    limit_s: float | None = None  # KIL-B2: the seconds the command was given
    prefix: str = ""  # KIL-B2: the declared prefix the command was resolved under
    cwd: str | None = None  # KIL-B2: the command's folder, None for none
    turn: str = ""  # TRS-B6: why the command took or did not take the machine's turn, a word of a closed set; empty if none
    tree_moved: bool = False  # TRS-B7: the tree changed while the command waited; its row names the tree it ran on
    left_to_gate: bool = False  # LTG-B1: a preview did not start it; the gate runs it
    recorded_s: float | None = None  # LTG-B5: the seconds of the recorded run that left the command
    turn_spent: bool = False  # TRN-B7: the wait for the machine's turn reached its bound; nothing was started
    waited_s: float = 0.0  # KIL-B18: the seconds this command waited for the machine's turn
    overlapped: bool = False  # KIL-B19: another run held the turn when the command started or when it ended
    reported_failure: bool = False  # KIL-B20: a line of its output matches the `summary_pattern` of its prefix
    gate_limit_s: float | None = None  # CLRD-B6: the gate's limit the command's seconds were read against, None: no gate
    limit_read_from_s: float | None = None  # CLRD-B6: the recorded duration the seconds beyond the gate's limit came from
    left_out: list[str] = field(default_factory=list)  # CRR-B4: the paths the call left out of the reuse key, sorted, once
    overlay: list[str] = field(default_factory=list)  # CRO-B1: the workspace paths laid over the base checkout, sorted, once
    reason: str = ""  # CRR-B10: why a run did not run to its end (a word of the closed set), empty for a run that did
    source: str | None = None  # OCR-B17: the declared outside source a call was left to, None for any other call
    outside_result: str = ""  # OCR-B16: the word of the closed list for the source's answer
    commit_asked: str = ""  # OCR-B17: the commit the source was asked about, empty when it was not started
    reported_s: float | None = None  # OCR-B17: the seconds an answer used reports
    outside_reason: str = ""  # OSS-B2: why a call was left `not asked` (`no room`), empty for any other call
    bound_s: float | None = None  # OSS-B3: the seconds a source was given, set only for a call that ended at its bound
    usual_s: float | None = None  # OSS-B3: the source's usual time (OSS-B1), None when none was known
    used_s: float | None = None  # OSS-B3: the seconds from the start of the call to its end
    room_s: float | None = None  # OSS-B7: a preview's seconds the check's limit has to leave for the source to be asked
    declaration_differs: bool = False  # OSO-B3: the workspace's entry for the command is not the base commit's
    isolation: str = ""  # OSO-B15: `base layout` when the source's process was started in a base layout, else empty
    commits: list[str] = field(default_factory=list)  # CRR-B12 to CRR-B14: the commits the command is tied to
    before_work: bool = False  # CRR-B18, CRR-B19: a preview ran or reused it while the workspace was not clean

    @property
    def ran_and_failed(self) -> bool:
        """CRR-B11: True only for a run that finished with an exit code other than 0."""
        return self.finished and self.exit_code is not None and self.exit_code != 0

    def to_json(self) -> dict[str, object]:
        return {"argv": list(self.argv), "program_path": self.program_path, "exit_code": self.exit_code,
                "finished": self.finished, "timed_out": self.timed_out, "not_started": self.not_started,
                "reused": self.reused, "at_base": self.at_base, "duration_s": round(self.duration_s, 3), "output_path": self.output_path,
                "tail": self.tail, "python_path": list(self.python_path), "outcome": self.outcome,
                "limit_s": self.limit_s, "prefix": self.prefix, "cwd": self.cwd,
                "left_to_gate": self.left_to_gate, "recorded_s": self.recorded_s,
                "waited_s": round(self.waited_s, 3), "overlapped": self.overlapped,
                "reported_failure": self.reported_failure,
                "gate_limit_s": self.gate_limit_s, "limit_read_from_s": self.limit_read_from_s,
                **({"left_out": list(self.left_out)} if self.left_out else {}),
                **({"overlay": list(self.overlay)} if self.overlay else {}),
                **({"reason": self.reason} if self.reason else {}),
                **({"source": self.source} if self.source else {}),
                **({"outside_result": self.outside_result} if self.outside_result else {}),
                **({"commit_asked": self.commit_asked} if self.commit_asked else {}),
                **({"outside_reason": self.outside_reason} if self.outside_reason else {}),
                **({"isolation": self.isolation} if self.isolation else {}),
                **({"reported_s": self.reported_s} if self.reported_s is not None else {}),
                **({"bound_s": self.bound_s, "usual_s": self.usual_s, "used_s": self.used_s}
                   if self.bound_s is not None else {}),  # OSS-B3: all three, `usual_s` null when none was known
                **({"room_s": self.room_s} if self.room_s is not None else {}),
                **({"declaration_differs": True} if self.declaration_differs else {}),
                **({"turn_spent": True} if self.turn_spent else {}),
                **({"turn": self.turn} if self.turn else {}),
                **({"tree_moved": True} if self.tree_moved else {}),  # TRN-B7: no key for a run that had its turn
                **({"commits": list(self.commits)} if self.commits else {}),
                **({"before_work": True} if self.before_work else {})}


def python_path_outside(python_path: object, workdir: Path, exists: bool = True) -> bool:
    """CRE-B4: True unless `python_path` is a list of relative folders that exist inside `workdir`; with `exists`
    False a folder need not exist, for a run at the base, whose folders are checked in the base checkout."""
    if not isinstance(python_path, (list, tuple)):
        return True
    root = workdir.resolve()
    for p in python_path:
        if not isinstance(p, str) or not p or p.startswith("/") or Path(p).is_absolute() \
                or ".." in Path(p).parts:
            return True
        target = (workdir / p).resolve()
        if (exists and not target.is_dir()) or not target.is_relative_to(root):
            return True
    return False


@dataclass(frozen=True, kw_only=True)
class BaseView:
    """CRO-B10: the places a call at the base cleans its `PYTHONPATH` against: the live workspace, the main checkout
    (None for none), the base checkout's folder of the workspace and the top of that checkout."""
    workspace: Path
    main: Path | None
    where: Path
    top: Path


def environment_loops(value: str | None) -> bool:
    """CRO-B8: True when an absolute entry of a `PYTHONPATH` value is a symbolic link that loops, which the operating
    system tells by its too-many-links error on the entry, the same on every supported Python."""
    for entry in (value or "").split(os.pathsep):
        if not entry or entry.startswith("~") or not os.path.isabs(entry):
            continue
        try:
            os.stat(entry)
        except OSError as exc:
            if exc.errno == errno.ELOOP:
                return True
        except ValueError:
            continue
    return False


def clean_python_path(value: str | None, view: BaseView) -> str | None:
    """CRO-B10: the `PYTHONPATH` value of a call at the base. An absolute entry that names a place inside the workspace
    or the main checkout, links followed, is replaced by the same place of the base checkout when the checkout holds it
    inside itself and left out otherwise; every other entry stays, in its order. None when no entry is left."""
    if value is None:
        return None
    base_top = view.top.resolve()
    roots = [(view.workspace.resolve(), view.where), *(((view.main.resolve(), view.top),) if view.main else ())]
    kept: list[str] = []
    for entry in value.split(os.pathsep):
        if not entry or entry.startswith("~") or not os.path.isabs(entry):
            kept.append(entry)
            continue
        try:
            target = Path(entry).resolve(strict=False)
        except (OSError, RuntimeError, ValueError):
            kept.append(entry)
            continue
        for root, mapped in roots:
            if target == root or target.is_relative_to(root):
                place = mapped / target.relative_to(root)
                if place.exists() and place.resolve().is_relative_to(base_top):
                    kept.append(str(place))
                break
        else:
            kept.append(entry)
    return os.pathsep.join(kept) if kept else None


def python_path_value(python_path: Sequence[str], workdir: Path, existing: str | None) -> str:
    """CRE-B3: the absolute folders in order, then the engine environment's own `PYTHONPATH` entries."""
    parts = [str(workdir.resolve() / p) for p in python_path]
    if existing:
        parts.append(existing)
    return os.pathsep.join(parts)


def resolve_command(allow: Sequence[str], text: str, workdir: Path) -> ResolvedCommand | CommandRefusal:
    """CHK-B11 without a custom resolver: a declared prefix with plain-word arguments."""
    text = text.strip()
    cwd = None
    m = _CD_RE.match(text)
    if m:
        folder, text = m.group(1), m.group(2).strip()
        target = (workdir / folder).resolve()
        if folder.startswith("/") or ".." in Path(folder).parts or not target.is_relative_to(workdir.resolve()):
            return CommandRefusal(reason="change of directory outside the repository")
        cwd = folder
    if has_shell_metacharacter(text):
        return CommandRefusal(reason="shell metacharacter")
    words = text.split()
    if not words:
        return CommandRefusal(reason="empty")
    if any(w.startswith("/") or ".." in w.split("/") for w in words):
        return CommandRefusal(reason="absolute or parent path")
    for prefix in sorted((a for a in allow if a != REPOSITORY), key=len, reverse=True):
        if text == prefix or text.startswith(prefix + " "):
            return ResolvedCommand(argv=tuple(words), prefix=prefix, cwd=cwd)
    if REPOSITORY in allow:  # documented by the repository itself (CHK-B11)
        for prefix in sorted(repository_commands(workdir), key=len, reverse=True):
            if text == prefix or text.startswith(prefix + " "):
                return ResolvedCommand(argv=tuple(words), prefix=prefix, cwd=cwd, documented=True,
                                       resolver="repository")
    return CommandRefusal(reason="not declared")


def command_env(base: dict[str, str] | None = None) -> dict[str, str]:
    env = {k: v for k, v in (os.environ if base is None else base).items() if not CREDENTIAL_VARS.search(k)}
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GH_PROMPT_DISABLED"] = "1"
    return env


def _placeholders(text: str, workdir: Path, main: Path | None) -> str:
    for path, word in ((workdir, "<workdir>"), (main, "<main>"), (Path.home(), "<home>")):
        if path is not None:
            text = text.replace(str(path), word)
    return text


def run_command(cmd: ResolvedCommand, workdir: Path, out_path: Path, timeout_s: float, *,
                main: Path | None = None, finished_codes: Sequence[int] | None = None,
                env_extra: Mapping[str, str] | None = None, python_path: Sequence[str] = (),
                summary_pattern: str | None = None, on_start: Callable[[int], None] | None = None,
                clean_for: BaseView | None = None, confine: Path | None = None) -> CommandRun:
    out_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    cwd = workdir / cmd.cwd if cmd.cwd else workdir
    t0 = time.monotonic()
    run = CommandRun(argv=tuple(scrub(a) for a in cmd.argv), output_path=str(out_path),
                     python_path=list(python_path), limit_s=max(0.1, timeout_s), prefix=cmd.prefix, cwd=cmd.cwd)
    if confine is not None:  # OSO-B13: nothing of the engine's environment names the workspace `confine`
        from tempergraph.run.outside_layout import clean_environment

        env = {**clean_environment(command_env(), confine), **(env_extra or {})}
    else:
        env = {**command_env(), **(env_extra or {})}
    if clean_for is not None and "PYTHONPATH" in env:  # CRO-B10: a call at the base, after `env_extra` is merged
        cleaned = clean_python_path(env["PYTHONPATH"], clean_for)
        if cleaned is None:
            del env["PYTHONPATH"]
        else:
            env["PYTHONPATH"] = cleaned
    if python_path:
        env["PYTHONPATH"] = python_path_value(python_path, workdir, env.get("PYTHONPATH"))
    with open(out_path, "wb") as fh:
        try:
            proc = subprocess.Popen(  # noqa: S603 - resolved list argv (CHK-B12, CHK-B13)
                list(cmd.argv), cwd=cwd, stdin=subprocess.DEVNULL, stdout=fh, stderr=subprocess.STDOUT,
                env=env, start_new_session=(os.name == "posix"))
        except OSError as exc:
            run.extra["error"] = type(exc).__name__
            run.not_started, run.reason = True, "runner missing"  # CRR-B9: no process was created
            run.duration_s = time.monotonic() - t0
            return run
        if on_start is not None:  # TRH-B2: the command's process is named as soon as it exists
            with contextlib.suppress(Exception):  # observability never changes the command
                on_start(proc.pid)
        try:
            proc.wait(timeout=max(0.1, timeout_s))
        except subprocess.TimeoutExpired:
            run.timed_out = True
            if os.name == "posix":
                with contextlib.suppress(ProcessLookupError, PermissionError):
                    os.killpg(proc.pid, signal.SIGKILL)
            else:
                proc.kill()
            proc.wait()
    os.chmod(out_path, 0o600)
    run.duration_s = time.monotonic() - t0
    run.exit_code = proc.returncode
    run.outcome = "killed" if run.timed_out else "finished"
    normal = proc.returncode is not None and proc.returncode >= 0 and not run.timed_out
    run.finished = normal and (finished_codes is None or proc.returncode in finished_codes)
    text = out_path.read_text(encoding="utf-8", errors="replace")
    if summary_pattern:  # KIL-B20: the whole output, not the tail
        try:
            pat = re.compile(summary_pattern)
            run.reported_failure = any(pat.search(ln) for ln in text.splitlines())
        except re.error:
            run.reported_failure = False
    tail = "\n".join(text.splitlines()[-TAIL_LINES:])
    run.tail = head_tail(_placeholders(scrub(tail), workdir, main), TAIL_CHARS)
    return run
