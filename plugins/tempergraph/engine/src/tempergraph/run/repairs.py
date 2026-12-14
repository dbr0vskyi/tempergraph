"""The normalising step of a gate: kinds of form-only repair run before the check (NRM-B1 to NRM-B6, NRM-B9, NRM-B16).

The engine sends the kinds and the files they name as one JSON document on standard input of a worker process
(`python -m tempergraph.run.repairs`), started through the session launcher as the check worker is, so that the
limit (the check limit plus WORKER_GRACE_S) ends the worker and its whole process tree. The worker imports each
kind's functions by reference, applies them as the rules say and writes one JSON document on standard output.
A file is written only after every kind and the second pass have run. No field of the result holds text of an
artifact; an error is named by its type only.
"""

from __future__ import annotations

import contextlib
import difflib
import json
import os
import sys
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from tempergraph.contracts import NormaliseKind
from tempergraph.package import importer

if TYPE_CHECKING:
    from tempergraph.executors.launcher import StopRequest


@dataclass
class KindOutcome:
    """What one kind did to one artifact (the content of one `repair` record, NRM-B8)."""

    kind: str
    outcome: str  # "repaired" | "refused"
    reason: str | None = None  # "meaning" | "unstable" | "failed"
    error: str | None = None
    place: int | None = None
    count: int = 0

    def to_json(self) -> dict[str, Any]:
        return {"kind": self.kind, "outcome": self.outcome, "reason": self.reason, "error": self.error,
                "place": self.place, "count": self.count}


@dataclass
class ArtifactResult:
    text: str | None = None  # the repaired text, or None when the step leaves the file as it was
    outcomes: list[KindOutcome] = field(default_factory=list)


@dataclass
class StepResult:
    artifacts: dict[str, ArtifactResult] = field(default_factory=dict)
    timed_out: bool = False
    error: str | None = None  # the worker itself failed (the type of the failure)

    def to_json(self) -> dict[str, Any]:
        return {"artifacts": {k: {"text": v.text, "outcomes": [o.to_json() for o in v.outcomes]}
                              for k, v in self.artifacts.items()}}


# ---- the pure part: used by the worker ----

def _json_value(fn: Callable[[str], Any], text: str) -> tuple[bool, str]:
    """(ok, canonical JSON) of `fn(text)`; not ok when it raises or returns no JSON value."""
    try:
        value = fn(text)
        if value is None:
            return False, ""
        return True, json.dumps(value, sort_keys=True)
    except Exception:  # noqa: BLE001 - a kind's own function; its message is never kept
        return False, ""


def lines_changed(before: str, after: str) -> tuple[int, int]:
    """`place` (the first line that differs, from 1) and `count` (the larger of the removed and the added lines)."""
    a, b = before.split("\n"), after.split("\n")
    prefix = 0
    while prefix < len(a) and prefix < len(b) and a[prefix] == b[prefix]:
        prefix += 1
    removed = added = 0
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag != "equal":
            removed += i2 - i1
            added += j2 - j1
    return prefix + 1, max(removed, added)


def _pass(kinds: Sequence[tuple[str, Callable[[str], Any], Callable[[str], Any]]], text: str,
          ) -> tuple[str, list[KindOutcome]]:
    """One pass of the kinds over `text`, each on the text the earlier kinds left (NRM-B2, NRM-B3, NRM-B5, NRM-B6)."""
    out: list[KindOutcome] = []
    for name, repair, extract in kinds:
        ok, before = _json_value(extract, text)
        if not ok:
            continue  # NRM-B6: the meaning of the text cannot be read; no change, no record
        try:
            new = repair(text)
        except Exception as exc:  # noqa: BLE001 - the type only (NRM-B5)
            out.append(KindOutcome(name, "refused", "failed", type(exc).__name__, None, 0))
            continue
        if not isinstance(new, str):
            out.append(KindOutcome(name, "refused", "failed", None, None, 0))
            continue
        if new == text:
            continue
        place, count = lines_changed(text, new)
        ok2, after = _json_value(extract, new)
        if not ok2 or after != before:
            out.append(KindOutcome(name, "refused", "meaning", None, place, count))
            continue
        out.append(KindOutcome(name, "repaired", None, None, place, count))
        text = new
    return text, out


def _inside(workdir: Path, raw: str) -> Path | None:
    root = workdir.resolve()
    p = Path(raw)
    p = (p if p.is_absolute() else root / p).resolve()
    return p if p.is_relative_to(root) and p.is_file() else None


def _write(path: Path, text: str) -> None:
    mode = path.stat().st_mode & 0o7777
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".repair-")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(text.encode("utf-8"))
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def apply_kinds(doc: dict[str, Any]) -> dict[str, Any]:
    """The worker's work on one document; also callable in-process by a test of the rules."""
    by_artifact: dict[str, list[tuple[str, Callable[[str], Any], Callable[[str], Any]]]] = {}
    for k in doc["kinds"]:
        from tempergraph.contracts import CallableRef

        rep = CallableRef(module=k["repair"]["module"], qualname=k["repair"]["qualname"]).resolve()
        ext = CallableRef(module=k["extract"]["module"], qualname=k["extract"]["qualname"]).resolve()
        by_artifact.setdefault(k["artifact"], []).append((k["name"], rep, ext))
    workdir = Path(doc["workdir"])
    result: dict[str, Any] = {}
    for key, raw in doc["artifacts"].items():
        kinds = by_artifact.get(key)
        if not kinds or not isinstance(raw, str):
            continue
        path = _inside(workdir, raw)
        if path is None:
            continue
        try:
            original = path.read_bytes().decode("utf-8")  # strict; no line-ending change
        except (UnicodeDecodeError, OSError):
            continue
        text, outcomes = _pass(kinds, original)
        _, second = _pass(kinds, text)
        changed = [o for o in second if o.outcome == "repaired"]
        if changed:  # NRM-B4: a second pass would still change something; write nothing
            outcomes = [o for o in outcomes if o.outcome == "refused"]
            outcomes += [KindOutcome(o.kind, "refused", "unstable", None, o.place, o.count) for o in changed]
            text = original
        repaired = text if text != original else None
        if repaired is not None and doc.get("write", True):
            try:
                _write(path, repaired)
            except OSError:  # the file is as it was (the write is a rename); the refusal is recorded, no change is unrecorded
                outcomes = [KindOutcome(o.kind, "refused", "failed", "OSError", o.place, o.count)
                            if o.outcome == "repaired" else o for o in outcomes]
                repaired = None
        result[key] = {"text": repaired, "outcomes": [o.to_json() for o in outcomes]}
    return {"artifacts": result}


def main() -> int:
    out = sys.stdout
    sys.stdout = sys.stderr  # a kind's own prints never mix with the result
    try:
        doc = json.loads(sys.stdin.read())
        for p in reversed(doc.get("sys_path") or []):
            if p not in sys.path:
                sys.path.insert(0, p)
        importer.install(doc.get("packages"))
        payload = apply_kinds(doc)
    except Exception as exc:  # noqa: BLE001 - the worker itself failed; the engine reads it as environmental
        payload = {"worker_error": type(exc).__name__}
    out.write(json.dumps(payload, default=str))
    out.flush()
    return 0


# ---- the engine's side ----

def _doc(kinds: Sequence[NormaliseKind], artifacts: dict[str, str], workdir: Path, write: bool) -> dict[str, Any]:
    usable = [k for k in kinds if k.repair is not None and k.extract is not None]
    return {
        "sys_path": [p for p in sys.path if p],
        "packages": importer.mapping(),
        "workdir": str(workdir), "write": write,
        "artifacts": {k: v for k, v in artifacts.items() if isinstance(v, str)},
        "kinds": [{"name": k.name, "artifact": k.artifact,
                   "repair": {"module": k.repair.module, "qualname": k.repair.qualname},
                   "extract": {"module": k.extract.module, "qualname": k.extract.qualname}}
                  for k in usable if k.repair is not None and k.extract is not None],
    }


def _from_json(out: dict[str, Any]) -> StepResult:
    res = StepResult()
    for key, v in (out.get("artifacts") or {}).items():
        res.artifacts[key] = ArtifactResult(
            text=v.get("text"),
            outcomes=[KindOutcome(kind=o["kind"], outcome=o["outcome"], reason=o.get("reason"), error=o.get("error"),
                                  place=o.get("place"), count=int(o.get("count") or 0))
                      for o in v.get("outcomes") or []])
    return res


def _run(kinds: Sequence[NormaliseKind], artifacts: dict[str, str], workdir: Path, timeout_s: int,
         stop: StopRequest | None, write: bool, python: str | None, key: str) -> StepResult:
    from tempergraph.contracts import EventSink
    from tempergraph.executors.launcher import LaunchSpec, launch
    from tempergraph.run import check_worker

    payload = json.dumps(_doc(kinds, artifacts, workdir, write), default=str).encode()
    spec = LaunchSpec(argv=[python or sys.executable, "-m", "tempergraph.run.repairs"], stdin_payload=payload,
                      workdir=workdir, timeout_s=timeout_s + check_worker.WORKER_GRACE_S,
                      session_key=key, prompt_window_s=float(timeout_s))
    got: list[bytes] = []

    def keep(line: bytes) -> list[Any]:
        got.append(line)
        return []

    raw = launch(spec, keep, EventSink(), stop=stop)
    if (raw.stop_reason is not None or raw.killed) and stop is not None and stop.is_set():
        raise check_worker.WorkerStopped(key)
    if raw.stop_reason is not None or raw.killed:
        return StepResult(timed_out=True)
    text = b"".join(got).decode("utf-8", errors="replace").strip()
    try:
        out = json.loads(text) if text else {}
    except ValueError:
        out = {}
    if raw.spawn_error is not None or "artifacts" not in out:
        why = out.get("worker_error") or (type(raw.spawn_error).__name__ if raw.spawn_error else "no result")
        return StepResult(error=str(why))
    return _from_json(out)


def run_step(kinds: Sequence[NormaliseKind], artifacts: dict[str, str], workdir: Path, timeout_s: int,
             stop: StopRequest | None, *, python: str | None = None, key: str = "repair") -> StepResult:
    """Run the kinds on the files the artifacts name; the repaired files are written, and each artifact's result
    holds the repaired text or None and the outcome of each kind. A step past `timeout_s` plus the check worker's
    grace is ended with its process tree and leaves the files as they were (`timed_out`)."""
    return _run(kinds, artifacts, workdir, timeout_s, stop, True, python, key)


def preview(kinds: Sequence[NormaliseKind], artifacts: dict[str, str], workdir: Path, *,
            timeout_s: int = 1800, python: str | None = None) -> StepResult:
    """The same outcomes as `run_step`, with no file written (NRM-B12)."""
    return _run(kinds, artifacts, workdir, timeout_s, None, False, python, "repair-preview")


if __name__ == "__main__":
    raise SystemExit(main())
