"""A thread that continues an earlier thread from an adjusted request (CTN-B1 to CTN-B6).

The one rule of the start: an entry is `label=reason`, the adjustment is built from the entries, and every case that
cannot continue is refused before anything is written. The adjustment is part of the request given at the start.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tempergraph.contracts import ThreadState, WorkflowSpec, thread_id
from tempergraph.durability import alias as aliases
from tempergraph.durability import engine_file
from tempergraph.durability.checkpoint import thread_values
from tempergraph.durability.status import classify
from tempergraph.git import git, main_checkout
from tempergraph.improve.pause_facts import OPERATOR_REASONS
from tempergraph.run.outcome import with_outcome
from tempergraph.security.scrub import scrub

LABEL = re.compile(r"^[A-Za-z0-9._-]{1,40}$")
MAX_ENTRIES = 20
MAX_REASON = 200


class ContinueRefused(Exception):
    """A start that cannot continue: `code` is the cause word, the message says what to change."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code


@dataclass(frozen=True)
class Continuation:
    adjustment: dict[str, Any]
    branch: str
    base_commit: str

    @property
    def base(self) -> str:
        return f"ref:{self.branch}"


def parse_entry(text: str, option: str) -> dict[str, str]:
    label, sep, reason = text.partition("=")
    reason = scrub(reason.strip())
    if not sep or not LABEL.match(label) or not reason or "\n" in reason or len(reason) > MAX_REASON:
        raise ContinueRefused("entry_invalid", f"{option} {text[:60]!r}: an entry is <label>=<reason>, a label of 1 to "
                                               f"40 letters, digits, `.`, `_` or `-` and a one-line reason of 1 to "
                                               f"{MAX_REASON} characters")
    return {"label": label, "reason": reason}


def entries(changed: Sequence[str], left_out: Sequence[str]) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    parsed_changed = [parse_entry(t, "--changed") for t in changed]
    parsed_left = [parse_entry(t, "--left-out") for t in left_out]
    both = parsed_changed + parsed_left
    if not both:
        raise ContinueRefused("no_entry", "--continues needs at least one --changed or --left-out entry")
    if len(both) > MAX_ENTRIES:
        raise ContinueRefused("too_many_entries", f"an adjustment holds at most {MAX_ENTRIES} entries")
    seen: set[str] = set()
    for e in both:
        if e["label"] in seen:
            raise ContinueRefused("label_repeated", f"the label {e['label']!r} occurs twice in the adjustment")
        seen.add(e["label"])
    return parsed_changed, parsed_left


def _find(root: Path, specs: Mapping[str, WorkflowSpec], named: str) -> tuple[WorkflowSpec, str] | None:
    tid = named if "/" in named else aliases.resolve(root, named)
    if not tid or "/" not in tid:
        return None
    workflow, _, task = tid.partition("/")
    spec = specs.get(workflow)
    return (spec, task) if spec is not None and task else None


def prepare(root: Path, target: Path, specs: Mapping[str, WorkflowSpec], *, workflow: str, task_id: str, thread: str,
            changed: Sequence[str], left_out: Sequence[str], caller: Mapping[str, Any], reason: str | None,
            worktree_base: str | None) -> Continuation:
    """Every refusal of CTN-B2, CTN-B3, CTN-B4 and CTN-B6 that is known before the start; raises `ContinueRefused`."""
    parsed_changed, parsed_left = entries(changed, left_out)
    found = _find(root, specs, thread)
    own = thread_id(workflow, task_id)
    if thread == own or (found is not None and thread_id(found[0].name, found[1]) == own):
        raise ContinueRefused("continues_self", f"{own} cannot continue itself")
    state = classify(root, found[0], found[1]) if found else ThreadState.NONE
    if found is None or state is ThreadState.NONE:
        raise ContinueRefused("continues_none", f"{thread}: no such thread to continue")
    spec, task = found
    source = thread_id(spec.name, task)
    if state is ThreadState.RUNNING:
        raise ContinueRefused("continues_running", f"{source} is running; it cannot be continued")
    if str(caller.get("decided_by") or caller.get("kind") or "") == "agent" and not reason:
        raise ContinueRefused("reason_missing", f"an agent's continuation needs --reason <{'|'.join(OPERATOR_REASONS)}>")
    if worktree_base is not None:
        raise ContinueRefused("worktree_base_given", "--continues starts at the tip of the continued branch; "
                                                     "do not give --worktree-base")
    ws = (thread_values(engine_file.checkpoint_of(root, spec.name, task), with_outcome(spec), source)
          .get("workspace") or {})
    branch = str(ws.get("branch") or "")
    if ws.get("mode") != "worktree" or not branch:
        raise ContinueRefused("continues_no_branch", f"{source} recorded no branch to start from (it ran in place)")
    main = main_checkout(target)
    tip = git(["rev-parse", "--verify", "--quiet", f"refs/heads/{branch}^{{commit}}"], main, check=False).strip() \
        if main is not None else ""
    if not tip:
        raise ContinueRefused("continues_branch_missing", f"the branch {branch} of {source} is not found")
    adjustment: dict[str, Any] = {"thread": source, "changed": parsed_changed, "left_out": parsed_left}
    if reason:
        adjustment["operator_reason"] = reason
    return Continuation(adjustment=adjustment, branch=branch, base_commit=tip)


def reading(state: Mapping[str, Any]) -> dict[str, Any] | None:
    """CTN-B14: what a check, a script's callable and the finalizer read of the thread's adjustment, built from the
    recorded `run.meta.continues` (a child's first state holds a reading-only copy at `run.adjustment_read`); a deep
    copy of the thread and each entry's `label` and `reason`, None for a thread that continues none."""
    run = state.get("run") or {}
    held = (run.get("meta") or {}).get("continues") or run.get("adjustment_read")
    if not isinstance(held, Mapping) or not held:
        return None

    def kind(name: str) -> list[dict[str, str]]:
        return [{"label": str(e.get("label", "")), "reason": str(e.get("reason", ""))}
                for e in held.get(name) or [] if isinstance(e, Mapping)]

    return {"thread": str(held.get("thread", "")), "changed": kind("changed"), "left_out": kind("left_out")}


def adjustment_lines(held: Mapping[str, Any] | None) -> str:
    """VAL-B15: one line `<kind> <label>: <reason>` per entry, `changed` first, each kind in the order of the start,
    any line break of a reason folded into one space; the empty text for None. A reason is inserted as it is."""
    if not held:
        return ""
    return "\n".join(f"{kind} {e['label']}: {' '.join(str(e['reason']).split())}"
                     for kind in ("changed", "left_out") for e in held.get(kind) or [])


CHANGED_TASK = ("a task changes only on a new thread started with `run --continues`; `resume`, a rewind and `rerun` "
                "take no request, `--input`, `--continues`, `--changed` or `--left-out`")


def refuse_changed_task(args: Any) -> None:
    """CTN-B11: raises `ContinueRefused` when a verb on an existing thread is given a changed task."""
    given = (getattr(args, "request", None) or getattr(args, "input", None) or getattr(args, "continues", None)
             or getattr(args, "changed", None) or getattr(args, "left_out", None))
    if given:
        raise ContinueRefused("task_changed", CHANGED_TASK)


def request_file_changed(root: Path, spec: WorkflowSpec, task: str, cwd: Path) -> str | None:
    """CTN-B13: the refusal message when the thread's request file now holds other bytes than at the start; None when
    it is unchanged, gone, or no digest was recorded."""
    try:
        values = thread_values(engine_file.checkpoint_of(root, spec.name, task), with_outcome(spec),
                               thread_id(spec.name, task))
    except Exception:  # noqa: BLE001 - a thread that cannot be read has no recorded digest
        return None
    recorded = ((values.get("run") or {}).get("meta") or {}).get("request_file_digest")
    named = ((values.get("request") or {}).get("inputs") or {}).get("file")
    if not recorded or not named:
        return None
    path = Path(named)
    now = request_file_digest(path if path.is_absolute() else cwd / path)
    if now is None or now == recorded:
        return None
    return ("task_file_changed: the request file changed since the start; a changed task is continued with "
            "`run --continues`")


def request_file_digest(path: str | Path) -> str | None:
    """CTN-B12: the SHA-256 of the request file's bytes; None when the file cannot be read."""
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None
