"""What a live measurement keeps in the state root (LVM-B1 to LVM-B4, LVM-B9).

`evals/runs/<run_id>/` holds one suite run: what it planned and what it spent, ids, digests and costs only.
`evals/kept/trials/<result_id>/` holds what a person grades a waiting trial by: `material.json`, `given/` (the case's
workspace) and `files/` (the files the trial changed).
`evals/kept/judge/<measurement_id>/` holds one scoring or seed grading: `measurement.json`, written before the first
session, and `<n>.json` for each judge session, written when it ends. Folders are 0700 and files 0600, the judge's
text is scrubbed, and nothing here is ever written into a package.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
import uuid
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from tempergraph.docs import append_jsonl, iter_jsonl, write_json
from tempergraph.durability.lock import LockHeld, RunLock, is_held
from tempergraph.improve.calibration import PASS
from tempergraph.security.scrub import clip, scrub
from tempergraph.store.layout import ensure_state_root

JUDGE = ("evals", "kept", "judge")
RUNS = ("evals", "runs")
TRIALS = ("evals", "kept", "trials")
TREE_CAP = 5 * 1024 * 1024  # bytes of each kept tree
TEXT_CAP = 20_000  # characters of each text of `material.json`
REASON_LIMIT = 400  # characters of each kept judge text, as a run keeps its judgements' (GJF-B1)


def _private(root: Path, *parts: str) -> Path:
    """The folder `parts` under the state root, each level owner-only."""
    path = ensure_state_root(root)
    for part in parts:
        path = path / part
        path.mkdir(exist_ok=True, mode=0o700)
        os.chmod(path, 0o700)
    return path


class JudgeKeeper:
    """Keeps the judge sessions of one scoring (`score`) or seed grading (`seeds`): `start` once, with each gate
    and risk level to be graded, then one call for each session before the next one starts. A scoring of a suite run
    names its `measurement`, so its continuation adds to the record it started."""

    def __init__(self, root: Path, source: str, workflow: str, measurement: str | None = None) -> None:
        self.root, self.source, self.workflow = root, source, workflow
        self.measurement = measurement
        self.folder: Path | None = None
        self.kept = 0

    def start(self, gates: Sequence[tuple[str, str | None]]) -> None:
        self.folder = _private(self.root, *JUDGE, self.measurement or uuid.uuid4().hex[:16])
        self.kept = max((int(p.stem) for p in self.folder.glob("*.json") if p.stem.isdigit()), default=0)
        if (self.folder / "measurement.json").is_file():  # a continued scoring keeps when it started
            return
        write_json(self.folder / "measurement.json",
                   {"schema_version": 1, "source": self.source, "workflow": self.workflow,
                    "gates": [list(g) for g in gates], "started_ns": time.time_ns()})

    def __call__(self, session: Mapping[str, Any]) -> None:
        assert self.folder is not None, "start() comes before the first session"
        self.kept += 1
        words = {cid: {k: clip(str(v), REASON_LIMIT) for k, v in row.items()}
                 for cid, row in session["criteria"].items()}
        write_json(self.folder / f"{self.kept}.json",
                   {"schema_version": 1, **session, "criteria": words,
                    "remarks": [clip(str(r), REASON_LIMIT) for r in session["remarks"]]})


def _scrubbed(value: Any) -> Any:
    if isinstance(value, str):
        text = scrub(value)
        return text if len(text) <= TEXT_CAP else text[:TEXT_CAP] + f"\u27e8{len(text) - TEXT_CAP} characters left out\u27e9"
    if isinstance(value, Mapping):
        return {str(k): _scrubbed(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_scrubbed(v) for v in value]
    return value


def _keep_tree(root: Path, into: tuple[str, ...], source: Path, names: Sequence[str],
               binary: list[dict[str, Any]]) -> list[str]:
    """Copies the text files named of `source` under `into`, scrubbed, up to the cap; returns the names left out for
    their size. A file that is not text is not copied: `binary` gets its name, size and digest."""
    kept, left_out = 0, []
    for name in sorted(names):
        path = source / name
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(source.resolve()):
            continue
        size = path.stat().st_size
        if kept + size > TREE_CAP:
            left_out.append(name)
            continue
        kept += size
        data = path.read_bytes()
        try:
            data = scrub(data.decode("utf-8")).encode("utf-8")
        except UnicodeDecodeError:
            binary.append({"name": f"{into[-1]}/{name}", "size": size, "sha256": hashlib.sha256(data).hexdigest()})
            continue
        target = _private(root, *into, *Path(name).parent.parts) / Path(name).name
        target.write_bytes(data)  # a new file time, so it is pruned with its material and not before
        os.chmod(target, 0o600)
    return left_out


def keep_material(root: Path, result_id: str, doc: Mapping[str, Any], *, given: Path | None, work: Path | None,
                  changed: Sequence[str]) -> None:
    """LVM-B17: what a `needs_person` trial was given, what it returned, the files it changed and the judge's words."""
    into = (*TRIALS, result_id)
    folder = _private(root, *into)
    left_out: list[str] = []
    binary: list[dict[str, Any]] = []
    if given is not None:
        names = [p.relative_to(given).as_posix() for p in given.rglob("*") if p.is_file()]
        left_out += [f"given/{n}" for n in _keep_tree(root, (*into, "given"), given, names, binary)]
    if work is not None:
        left_out += [f"files/{n}" for n in _keep_tree(root, (*into, "files"), work, changed, binary)]
    write_json(folder / "material.json", {"schema_version": 1, **_scrubbed(doc), "changed": list(changed),
                                          "left_out": left_out, "binary": binary})


def material_of(root: Path, result_id: str) -> Path | None:
    """LVM-B18, LVM-B19: the folder of a trial's kept material, None where it holds none."""
    if not re.fullmatch(r"[0-9a-f]{12}", result_id):  # it names a folder
        return None
    folder = root.joinpath(*TRIALS, result_id)
    return folder if (folder / "material.json").is_file() else None


def _doc(path: Path) -> dict[str, Any] | None:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


class SuiteRun:
    """One recorded suite run (LVM-B1, LVM-B5, LVM-B9): `run.json` with what was planned, the lock held while a
    process runs it, `spend.jsonl` with each session's cost and, for a `judge` run, `sessions.jsonl`."""

    def __init__(self, folder: Path, doc: dict[str, Any]) -> None:
        self.folder, self.doc = folder, doc
        self.run_id = folder.name
        self._lock = RunLock(folder / "lock")

    def acquire(self) -> bool:
        try:
            self._lock.acquire()
        except LockHeld:
            return False
        return True

    def release(self) -> None:
        self._lock.release()

    def running(self) -> bool:
        return is_held(self.folder / "lock")

    def spend(self, key: str, cost_usd: float) -> None:
        append_jsonl(self.folder / "spend.jsonl", {"key": key, "cost_usd": cost_usd})

    def spent(self) -> float:
        # rounded: a sum of many session costs must still reach a cap it spent
        return round(sum(float(x.get("cost_usd") or 0.0) for x in iter_jsonl(self.folder / "spend.jsonl")), 6)

    def session(self, entry: Mapping[str, Any]) -> None:
        append_jsonl(self.folder / "sessions.jsonl", dict(entry))

    def sessions(self) -> list[dict[str, Any]]:
        return list(iter_jsonl(self.folder / "sessions.jsonl"))


def row_key(kind: str, row: Mapping[str, Any]) -> str:
    """The planned key a `step` or `workflow` result row is the result of."""
    head = f"{row.get('subject')}/" if kind == "step" else ""
    return f"{head}{row.get('case')}/{row.get('trial')}"


def finished_trials(kind: str, planned: Sequence[Mapping[str, Any]], rows: Sequence[Mapping[str, Any]],
                    sessions: Sequence[Mapping[str, Any]]) -> tuple[list[Mapping[str, Any]], bool]:
    """The planned trials of a run that have a result, and whether it lacks anything: a trial without one or, in a
    `judge` run, the row of a gate and level. `rows` are its result rows, `sessions` its judge sessions."""
    if kind == "judge":
        whole = {(r.get("subject"), r.get("case")) for r in rows}
        had = {(s.get("gate"), s.get("level"), s.get("case"), s.get("variant"), s.get("repeat")) for s in sessions}
        done = [p for p in planned if (p["subject"], p.get("level") or "judge") in whole
                or (p["subject"], p.get("level"), p["case"], p["variant"], p["repeat"]) in had]
        return done, any((p["subject"], p.get("level") or "judge") not in whole for p in planned)
    keys = {row_key(kind, r) for r in rows}
    done = [p for p in planned if p["key"] in keys]
    return done, len(done) < len(planned)


def start_run(root: Path, run_id: str, doc: Mapping[str, Any]) -> SuiteRun:
    """The record of a new run, its lock held: `run.json` is written under it, before the first trial."""
    run = SuiteRun(_private(root, *RUNS, run_id), {"schema_version": 1, **doc, "started_ns": time.time_ns()})
    run.acquire()
    write_json(run.folder / "run.json", run.doc)
    return run


def load_run(root: Path, run_id: str) -> SuiteRun | None:
    if not re.fullmatch(r"[0-9a-f]{12}", run_id):  # it names a folder
        return None
    folder = root.joinpath(*RUNS, run_id)
    doc = _doc(folder / "run.json")
    return None if doc is None else SuiteRun(folder, doc)


def recorded_runs(root: Path, workflow: str) -> list[SuiteRun]:
    """The recorded runs of a workflow, the earliest started first."""
    found = [load_run(root, p.parent.name) for p in root.joinpath(*RUNS).glob("*/run.json")]
    return sorted((r for r in found if r is not None and r.doc.get("workflow") == workflow),
                  key=lambda r: int(r.doc.get("started_ns") or 0))


def _latest(root: Path, workflow: str, gate: str) -> list[tuple[str, str | None, Path]]:
    """(source, level, folder) of the latest scoring of each level and of the latest seed grading of the gate."""
    best: dict[tuple[str, str | None], tuple[int, Path]] = {}
    for path in root.joinpath(*JUDGE).glob("*/measurement.json"):
        m = _doc(path)
        if m is None or m.get("workflow") != workflow:
            continue
        for name, level in m.get("gates") or []:
            key = (str(m.get("source")), level if m.get("source") == "score" else None)
            at = int(m.get("started_ns") or 0)
            if name == gate and (key not in best or at > best[key][0]):
                best[key] = (at, path.parent)
    return [(source, level, folder) for (source, level), (_, folder) in sorted(best.items(), key=str)]


def _expected_instead(variant: str, criterion: str, label: str | None, got: str, removed_for: str | None
                      ) -> str | None:
    """What the variant expects (JCL-B13) where `got` is otherwise, else None."""
    if variant == "out_of_reach" and criterion == removed_for:
        return None if got in ("UNVERIFIABLE", "N/A") else "UNVERIFIABLE or N/A"
    if label is None:
        return None
    if variant in ("base", "reordered"):  # the status itself; the other variants compare pass with fail
        return label if got != label else None
    return label if (got in PASS) != (label in PASS) else None


def graded_otherwise(root: Path, workflow: str, gate: str) -> tuple[bool, list[dict[str, Any]]]:
    """LVM-B4: whether anything is kept for the gate, and each pair of the latest gradings graded otherwise."""
    found = _latest(root, workflow, gate)
    pairs: list[dict[str, Any]] = []
    for source, level, folder in found:
        numbered = sorted((p for p in folder.glob("*.json") if p.stem.isdigit()), key=lambda p: int(p.stem))
        for s in (d for d in map(_doc, numbered) if d is not None):
            if s.get("gate") != gate or (source == "score" and s.get("level") != level):
                continue
            labels, removed = dict(s.get("expected") or {}), s.get("removed_for")
            for cid, got in (s.get("statuses") or {}).items():
                want = _expected_instead(str(s.get("variant")), cid, labels.get(cid), str(got), removed)
                if want is None:
                    continue
                words = (s.get("criteria") or {}).get(cid) or {}
                pairs.append({"source": source, "level": s.get("level"), "case": s.get("case"),
                              "split": s.get("split"), "round": s.get("round"), "variant": s.get("variant"),
                              "criterion": cid, "expected": want, "given": got,
                              "evidence": words.get("evidence", ""), "place": words.get("place", ""),
                              "fix": words.get("fix", ""), "confidence": s.get("confidence"),
                              "remarks": s.get("remarks") or [], "unread": s.get("unread")})
    return bool(found), pairs
