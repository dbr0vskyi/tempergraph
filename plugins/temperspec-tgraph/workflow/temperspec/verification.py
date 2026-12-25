"""The package's parts of the verification commands at the gates (spec `verification-commands`, VCG).

- `notes`: the run's five notes, the paths a gate leaves out of the question whether the tree changed (VCG-B1). A
  constant of the package: it takes the task id and the folder of the triage note and reads no file, plan, note or
  setting.
- `list_facts` and `compare`: the list of commands the code gate passed, kept as facts of the code check, and its
  comparison with the list the outcome gate is given (VCG-B4).
- `record_start`, `totals` and `tally_facts`: the starts and the seconds of the run's verification commands, kept in
  `.tempergraph/verification/tally.json` of the workspace (VCG-B5).
- `record_flaky` and `read_flaky`: the tests the gates counted as failed once and passed once, kept in
  `.tempergraph/verification/flaky.json` under the task id (FTC-B14).
- `record_second` and `read_second`: what the second run of a failed command read, kept in
  `.tempergraph/verification/second.json` by the identity of the run it settled, so that a later gate answered with
  that run starts no second run (VCG-B2)."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from pathlib import Path, PurePosixPath
from typing import Any, NamedTuple

NOTE_KINDS = ("triage", "setup", "handoff", "report", "review")
DEFAULT_FOLDER = "docs/tasks"
DIRECTORY = ".tempergraph/verification"
MAX_LISTED = 19  # the engine keeps 20 facts: the digest and one row for each of at most 19 commands
CLIP = 170
BEYOND = f"a command of the list beyond the {MAX_LISTED} recorded"


def folder_of(triage_note: str | None) -> str:
    """The folder that holds the run's triage note; `docs/tasks` when the run has none."""
    if not triage_note:
        return DEFAULT_FOLDER
    parent = PurePosixPath(triage_note.replace("\\", "/")).parent.as_posix()
    return "" if parent == "." else parent


def notes(task: str, folder: str) -> list[str]:
    """The exact paths of the run's five notes: the files named by the task id in `folder` that end `.triage.md`,
    `.setup.md`, `.handoff.md`, `.report.md` or `.review.md`."""
    base = folder.strip("/")
    return [f"{base}/{task}.{kind}.md" if base else f"{task}.{kind}.md" for kind in NOTE_KINDS]


# -- the list the code gate passed ---------------------------------------------------------------------------


def digest(text: str) -> str:
    """A digest of the whole text of one command."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _unique(commands: Sequence[str]) -> list[str]:
    return sorted(set(commands))


def digest_list(commands: Sequence[str]) -> str:
    """A digest of the set of whole command texts: order and a repeated command make no difference."""
    return hashlib.sha256(json.dumps(_unique(commands)).encode("utf-8")).hexdigest()[:16]


def list_facts(commands: Sequence[str]) -> dict[str, str]:
    """The facts of a passed list: `verified-digest` (the digest of the set and the number of commands) and
    `verified-<n>` (the digest of the whole command and the command clipped) for at most 19 commands."""
    unique = _unique(commands)
    facts = {"verified-digest": f"{digest_list(commands)} {len(unique)}"}
    for n, cmd in enumerate(unique[:MAX_LISTED], start=1):
        facts[f"verified-{n}"] = f"{digest(cmd)} {cmd[:CLIP]}"
    return facts


def compare(facts: Mapping[str, object], commands: Sequence[str]) -> list[tuple[str, str]]:
    """Each command that is in one list and not in the other, as `(command, "added" | "removed")`, added first, the
    commands clipped to 170 characters. Empty when `facts` hold no list (nothing to differ from) or the two sets of
    whole command texts are the same."""
    head = facts.get("verified-digest")
    if not isinstance(head, str) or len(head.split()) != 2:
        return []
    want, count = head.split()
    if want == digest_list(commands):
        return []
    old: dict[str, str] = {}
    for n in range(1, min(int(count) if count.isdigit() else 0, MAX_LISTED) + 1):
        row = facts.get(f"verified-{n}")
        if isinstance(row, str) and " " in row:
            key, text = row.split(" ", 1)
            old[key] = text
    new = {digest(c): c for c in _unique(commands)}
    complete = len(old) >= (int(count) if count.isdigit() else 0)  # every command of the old list is named
    found = [(c[:CLIP], "added") for k, c in new.items() if k not in old] if complete else []
    found += [(text, "removed") for k, text in old.items() if k not in new]
    return found or [(BEYOND, "removed")]


# -- the tests that failed once and passed once ----------------------------------------------------------------


def _flaky_doc(workdir: Path) -> dict[str, list[str]]:
    try:
        doc = json.loads((workdir / DIRECTORY / "flaky.json").read_text(encoding="utf-8"))
        return {str(k): [str(n) for n in v] for k, v in doc.items() if isinstance(v, list)}
    except (OSError, ValueError, AttributeError):
        return {}


def record_flaky(workdir: Path, task: str, names: Sequence[str]) -> None:
    """Add the names to the task's list, each once, in the order first seen (FTC-B14)."""
    doc = _flaky_doc(workdir)
    doc[task] = list(dict.fromkeys([*doc.get(task, []), *names]))
    target = workdir / DIRECTORY / "flaky.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    (target.parent / ".gitignore").write_text("*\n", encoding="utf-8")
    target.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")


def read_flaky(workdir: Path, task: str) -> list[str]:
    """The task's names; none when there is no file or it cannot be read."""
    return _flaky_doc(workdir).get(task, [])


# -- what a second run read ------------------------------------------------------------------------------------


class SecondRun(NamedTuple):
    """What a second run by name read: the failing tests of the gate run it settled, those it names as failing, whether
    it counts anything (FTC-B8), and for each test then run alone at the base whether it fails there."""

    gate: list[str]
    named: list[str]
    counted: bool
    at_base: dict[str, bool]


def run_identity(command: str, run: Any) -> str:
    """A digest of what a stored run keeps as it was: the answer of a later gate to the same run has the same one."""
    kept = [command, run.exit_code, round(float(run.duration_s or 0.0), 3), str(run.output_path or ""),
            str(run.tail or "")]
    return hashlib.sha256(json.dumps(kept).encode("utf-8")).hexdigest()[:24]


def _second_doc(workdir: Path) -> dict[str, object]:
    try:
        doc = json.loads((workdir / DIRECTORY / "second.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return doc if isinstance(doc, dict) else {}


def record_second(workdir: Path, identity: str, reading: SecondRun) -> None:
    """Keep what the second run of the gate run `identity` read, so a later gate answered with that run asks for no
    second run of its own (VCG-B2)."""
    doc = _second_doc(workdir)
    doc[identity] = reading._asdict()
    target = workdir / DIRECTORY / "second.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    (target.parent / ".gitignore").write_text("*\n", encoding="utf-8")
    target.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")


def read_second(workdir: Path, identity: str) -> SecondRun | None:
    """The kept reading, or `None` when there is none or it cannot be read."""
    held = _second_doc(workdir).get(identity)
    if not isinstance(held, dict):
        return None
    gate, named, counted = held.get("gate"), held.get("named"), held.get("counted")
    at_base = held.get("at_base")
    if not (isinstance(gate, list) and isinstance(named, list) and isinstance(counted, bool)
            and isinstance(at_base, dict)):
        return None
    return SecondRun([str(n) for n in gate], [str(n) for n in named], counted,
                     {str(k): bool(v) for k, v in at_base.items()})


# -- the starts and the seconds ------------------------------------------------------------------------------


def _rows(workdir: Path) -> list[dict[str, object]]:
    try:
        doc = json.loads((workdir / DIRECTORY / "tally.json").read_text(encoding="utf-8"))
        rows = doc.get("rows", [])
        return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []
    except (OSError, ValueError, AttributeError):
        return []


def record_start(workdir: Path, command: str, seconds: float, at_base: bool = False) -> None:
    """Add one row for a process started for a verification command, a start at the run's base commit included."""
    rows = _rows(workdir)
    rows.append({"command": command[:200], "seconds": round(float(seconds), 3), "at_base": bool(at_base)})
    target = workdir / DIRECTORY / "tally.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    (target.parent / ".gitignore").write_text("*\n", encoding="utf-8")  # the tally is state: no git status lists it
    target.write_text(json.dumps({"rows": rows}, indent=2) + "\n", encoding="utf-8")


def write_base_proof(workdir: Path, line: str) -> None:
    """Keep the code check's `Base proof:` line beside the tally, for the review check (JRD-B16)."""
    target = workdir / DIRECTORY / "base-proof.txt"
    target.parent.mkdir(parents=True, exist_ok=True)
    (target.parent / ".gitignore").write_text("*\n", encoding="utf-8")
    target.write_text(line, encoding="utf-8")


def read_base_proof(workdir: Path) -> str | None:
    """The kept `Base proof:` line, or `None` when the code check kept none."""
    try:
        text = (workdir / DIRECTORY / "base-proof.txt").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return text or None


def clear_base_proof(workdir: Path) -> None:
    """Remove the kept line; nothing happens when there is none."""
    (workdir / DIRECTORY / "base-proof.txt").unlink(missing_ok=True)


def totals(workdir: Path) -> tuple[int, float]:
    """The number of processes started and the seconds they ran."""
    rows = _rows(workdir)
    seconds = 0.0
    for r in rows:
        value = r.get("seconds")
        seconds += float(value) if isinstance(value, (int, float)) else 0.0
    return len(rows), round(seconds, 3)


def tally_facts(workdir: Path) -> dict[str, str]:
    """The facts `verification-starts` and `verification-seconds` (one decimal, none when whole)."""
    starts, seconds = totals(workdir)
    shown = f"{seconds:.1f}".rstrip("0").rstrip(".") if seconds else "0"
    return {"verification-starts": str(starts), "verification-seconds": shown}
