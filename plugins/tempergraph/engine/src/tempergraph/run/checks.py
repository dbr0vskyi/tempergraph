"""The check context and running a gate's check (CHK-B10, CHK-B14; OVR-B7).

`run_check` is the call itself; the engine makes it inside the check worker (`run.check_worker`, CHK-B16),
and the deadline is also enforced on every command the check runs.
"""

from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import json
import os
import re
import shutil
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from tempergraph import git as gitmod
from tempergraph.contracts import CheckFinding, CheckResult, GateSpec
from tempergraph.run import command_turn, outside, outside_layout, outside_origin, recorded
from tempergraph.run.commands import (
    REPO_FILE,
    BaseView,
    CommandRefusal,
    CommandRun,
    ResolvedCommand,
    declared_long,
    environment_loops,
    history_commands,
    history_commands_from_text,
    long_commands,
    named_revisions,
    names_a_path,
    names_only_files,
    python_path_outside,
    resolve_command,
    run_command,
    test_file_forms,
)
from tempergraph.security.scrub import DROPPED, MARKER_ROOM, REDACTED, clip, head_tail, scrub

ORDER = {"PASS": 0, "MAYBE": 1, "FAIL": 2}
FINDING_TO_RESULT = {"pass": "PASS", "n_a": "PASS", "maybe": "MAYBE", "fail": "FAIL"}
FACT_KEY = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")
MAX_FACTS = 20
ENVIRONMENT_REFUSAL = "not a base run: environment cannot be cleaned"  # CRO-B8


@dataclass(frozen=True, kw_only=True)
class GitFacts:
    branch: str = ""
    base: str = ""
    head: str = ""
    base_head: str = ""
    own_base: str = ""  # WSP-B23: the commit the run's own change is measured from; `base` when nothing was merged
    clean: bool = True
    pushed: bool = False
    changed_paths: tuple[str, ...] = ()
    commits_since_base: tuple[str, ...] = ()


def git_facts(workdir: Path, base: str = "", base_branch: str = "") -> GitFacts | None:
    """The workspace's git facts; None outside a git repository (WSP-B15 to WSP-B18). `base` is the run's base commit;
    `base_head` is the commit the run's base branch `base_branch` points to now (local branch, else `origin`'s
    remote-tracking branch, no fetch), empty for a run with no base branch or one that no ref names (CHK-B22)."""
    if gitmod.toplevel(workdir) is None:
        return None
    fp = gitmod.fingerprint(workdir)
    name = gitmod.branch(workdir)
    own = gitmod.own_base(workdir, base, base_branch)
    return GitFacts(branch=name, base=base, head=fp.head, base_head=gitmod.branch_commit(workdir, base_branch),
                    own_base=own, clean=not fp.status, pushed=gitmod.pushed(workdir, name),
                    changed_paths=tuple(gitmod.changed_paths(workdir, own or None)))


def changed_paths(workdir: Path, facts: GitFacts | None, baseline: Path | None) -> tuple[str, ...]:
    """What changed in the workspace: git's answer, or outside git the manifest against the thread's first one."""
    if facts is not None:
        return tuple(facts.changed_paths)
    import json

    from tempergraph.store import manifest

    try:
        files = json.loads(baseline.read_text(encoding="utf-8")).get("files") if baseline is not None else None
    except (OSError, ValueError, AttributeError):
        files = None
    return tuple(manifest.changed(workdir, files)) if isinstance(files, dict) else ()


@dataclass(kw_only=True)
class CheckContext:
    unit: str
    workdir: Path
    request: Mapping[str, Any]
    item: str | None = None
    visit: int = 1
    attempt: int = 1
    preview: bool = False
    main_checkout: Path | None = None
    artifacts: Mapping[str, Any] = field(default_factory=dict)
    values: Mapping[str, Any] = field(default_factory=dict)
    facts: Mapping[str, Any] = field(default_factory=dict)
    git: GitFacts | None = field(default_factory=GitFacts)  # None outside git (WSP-B15 to WSP-B18)
    changed_paths: tuple[str, ...] = ()  # git's outside the state root, or the manifest's outside git
    settings: Mapping[str, Any] = field(default_factory=dict)
    criteria: tuple[dict[str, Any], ...] = ()
    allow: tuple[str, ...] = ()
    adjustment: Mapping[str, Any] | None = None  # CTN-B14: the thread's adjustment, None for a thread that continues none
    # CHK-B24, CHK-B25: the calls the attempt's session made, in order, each `{name, capability, target, ok}`;
    # None where no record is trustworthy (a stand-in that reports tool names only, no call, a dropped tool line, the preview)
    session: tuple[Mapping[str, Any], ...] | None = None
    # VSR-B1, VSR-B2: the calls of the attempt and of each earlier attempt of the same visit and item that has a
    # record, in the order the attempts ran; None where the attempt's own record is None and in a preview
    visit_session: tuple[Mapping[str, Any], ...] | None = None
    out_dir: Path | None = None
    deadline_at: float = 0.0
    runs: list[CommandRun] = field(default_factory=list)
    reuse_store: Path | None = None  # the thread's stored command runs (CHK-B12, CHK-B13 Reuse)
    defer_share: float = 0.8  # LTG-B4: `run.self_check_defer_share`
    short_share: float = 0.25  # TRN-B26: `run.command_turn_short_share`
    short_files: int = 40  # TRS-B8: `run.command_turn_short_files`
    short_slots: int = 2  # TRS-B8: `run.command_turn_short_slots`
    outside_results: bool = False  # OCR-B2: `run.outside_results`
    outside_program_folders: tuple[str, ...] = ()  # OSO-B7: `run.outside_program_folders`
    ceiling: float = 2.0  # CLRD-B3: `run.check_timeout_ceiling`, the most a command's seconds pass its limit, times it
    # TRN-B1: the machine's turn for a long command; no turn when `turn_home` or `turn_lock` is None
    turn_wait_s: float = 3600.0  # TRN-B6: `run.command_turn_wait_s`
    turn_thread: str = ""
    turn_lock: Path | None = None  # the run lock of the thread, which says whether the holder is alive (TRN-B4)
    turn_home: Path | None = None
    turn_token: str = ""  # the token this context takes the turn by, so its owner releases that token and no other (TRN-B3)
    turn_record: Callable[[dict[str, Any]], None] | None = None  # TRN-B15: gets `{state, prefix, cwd, at_base, waited_s}`
    turn_clock: Callable[[], float] = time.monotonic
    turn_sleep: Callable[[float], None] = time.sleep
    turn_why: str = ""  # TRS-B6: the closed word of the command asked for last (`_turn_word`)
    turn_off: bool = False  # TRN-B8: a wait was spent; later long commands of the context are not started
    waited_s: float = 0.0  # TRN-B5: the seconds waited, left out of every limit
    no_reuse_exit_codes: Mapping[str, tuple[int, ...]] = field(default_factory=dict)  # per allow-list prefix
    # per allow-list prefix: the workflow's `command_summary_patterns` (CHK-B12, KIL-B20)
    summary_patterns: Mapping[str, str] = field(default_factory=dict)
    outside_dir: Path | None = None  # OSO-B9: the run's folder of base layouts in the state root; None: no layout can be made
    _layout_failed: bool = field(default=False, init=False, repr=False)  # a failed layout is not retried by this context
    base_dir: Path | None = None  # where a run at the base makes its checkout (CHK-B18); a temporary folder when None
    alone: list[CommandRun] = field(default_factory=list)  # KIL-B9, KIL-B10: the runs alone a `retry` made, answered from
    base_checkout: Path | None = field(default=None, init=False)  # the checkout this context made, until `cleanup`
    _base_workdir: Path | None = field(default=None, init=False, repr=False)
    _base_history: list[str] | None = field(default=None, init=False, repr=False)  # CRR-B14: the base copy's prefixes
    _own_dir: Path | None = field(default=None, init=False, repr=False)
    _overlay_dirs: list[Path] = field(default_factory=list, init=False, repr=False)  # CRO-B4: checkouts with files laid
    # CLRD-B2: the workflow's `runs/<workflow>` folder, whose threads' stores give a command's recorded duration
    runs_root: Path | None = None
    # CLRD-B1, CLRD-B4: the gate's limit the seconds are read against (None outside a gate's check), the recorder of
    # each move of the check's limit (the worker's line of it), and the seconds the check's limit has moved so far
    gate_limit_s: float | None = None
    limit_record: Callable[[dict[str, Any]], None] | None = None
    moved_s: float = 0.0
    # ORD-B1, ORD-B2: gets `{state: asked, source, prefix, bound_s}` before an outside source starts and
    # `{state: ended, outside_result}` after the call
    outside_record: Callable[[dict[str, Any]], None] | None = None

    def _outside(self, rec: dict[str, Any]) -> None:
        if self.outside_record is not None:
            with contextlib.suppress(Exception):  # observability never changes the run (OVR-B4)
                self.outside_record(rec)

    @property
    def deadline_s(self) -> float:
        return max(0.0, self.deadline_at - time.monotonic())

    def recorded_s(self, cmd: ResolvedCommand) -> float | None:
        """CLRD-B2: the recorded duration of the command (its scrubbed argument list and folder); None when none."""
        if self.runs_root is None:
            return None
        return recorded.recorded_duration(self.runs_root, [scrub(a) for a in cmd.argv], cmd.cwd)

    def usual_s(self, cmd: ResolvedCommand, source: str) -> float | None:
        """OSS-B1: the usual time of the source for the command; None when none is known."""
        if self.runs_root is None:
            return None
        return recorded.usual_time(self.runs_root, source, [scrub(a) for a in cmd.argv], cmd.cwd)

    def _given(self, cmd: ResolvedCommand, base_limit: float, timeout_s: float | None) -> tuple[float, float | None]:
        """CLRD-B1, CLRD-B3: the seconds a command is given, and the recorded duration they were read from (None when
        the seconds are `base_limit`). The smaller of 1.25 times the recorded duration and the ceiling times the gate's
        limit, cut to the command's own limit, counts only when it is above the gate's limit; a preview gives none
        beyond the gate's limit (LTG-B1), and a script's check has no gate limit."""
        if self.preview or self.gate_limit_s is None:
            return base_limit, None
        rec = self.recorded_s(cmd)
        if rec is None:
            return base_limit, None
        seconds = min(1.25 * rec, self.ceiling * self.gate_limit_s)
        if timeout_s:
            seconds = min(seconds, timeout_s)
        if seconds <= self.gate_limit_s:
            return base_limit, None
        return seconds, rec

    def _prepare(self, cmd: ResolvedCommand, timeout_s: float | None) -> tuple[float, float, float | None, float]:
        """CLRD-B4: the seconds of a command about to start, with the check's limit moved by the seconds beyond what
        remained (so the minimum start test meets the moved limit). Returns the base limit (heavy and long read it),
        the seconds given, the recorded duration they were read from, and the seconds moved."""
        base_left = self.deadline_s
        base = min(timeout_s, base_left) if timeout_s else base_left
        seconds, read_from = self._given(cmd, base, timeout_s)
        moved = max(0.0, seconds - base_left)
        if moved:
            self._move(moved)
        return base, seconds, read_from, moved

    def _move(self, extra: float) -> None:
        """CLRD-B4: the check's limit moves by `extra` seconds (negative: taken back); the worker is told each move."""
        self.deadline_at += extra
        self.moved_s += extra
        if self.limit_record is not None and extra:
            self.limit_record({"extra_s": round(extra, 3)})

    def _keep_move(self, r: CommandRun, moved: float) -> CommandRun:
        """CLRD-B4: a command that did not start (refused, left to the gate, a reuse hit, a spent wait) gives back the
        seconds it moved the limit by; a command that started keeps them."""
        if moved and (r.not_started or r.reused or r.left_to_gate or r.turn_spent):
            self._move(-moved)
        return r

    def read_text(self, path: str | Path, max_bytes: int = 1_000_000) -> str:
        p = (self.workdir / path).resolve()
        if not p.is_relative_to(self.workdir.resolve()):
            raise PermissionError(f"{path} is outside the workspace")
        with open(p, "rb") as fh:
            return fh.read(max_bytes).decode("utf-8", errors="replace")

    def resolve(self, text: str) -> ResolvedCommand | CommandRefusal:
        return resolve_command(self.allow, text, self.workdir)

    def run(self, cmd: ResolvedCommand | str, timeout_s: float | None = None, reuse: bool = False,
            min_start_s: float = 0, at_base: bool = False, python_path: Sequence[str] = (),
            leave_out: Sequence[str] = (), overlay: Sequence[str] = ()) -> CommandRun:
        if isinstance(cmd, str):
            got = self.resolve(cmd)
            if isinstance(got, CommandRefusal):
                return self._added(CommandRun(argv=(clip(scrub(cmd), 200),), not_started=True, at_base=at_base,
                                              reason="command refused", extra={"refused": got.reason}))
            cmd = got
        ov = sorted({overlay} if isinstance(overlay, str) else {str(p) for p in overlay})
        if ov:  # CRO-B2, CRO-B3: refused before any key, store, process or checkout; the run is listed (CRR-B8)
            why = "overlay needs at_base" if not at_base else self._overlay_refusal(ov)
            if why:
                return self._added(CommandRun(argv=cmd.argv, not_started=True, at_base=at_base, prefix=cmd.prefix,
                                              cwd=cmd.cwd or None, overlay=ov, reason=why, extra={"refused": why}))
        if python_path_outside(python_path, self.workdir, exists=not at_base):
            listed = [python_path] if isinstance(python_path, str) else [str(p) for p in python_path]
            return self._added(CommandRun(
                argv=cmd.argv, not_started=True, at_base=at_base, python_path=listed, prefix=cmd.prefix,
                cwd=cmd.cwd or None, reason="python path outside the workspace",
                extra={"refused": "python path outside the workspace"}))
        pp = list(python_path)
        if at_base and self.environment_loops_here():  # CRO-B8: before any key, stored result, checkout or process
            return self._added(CommandRun(argv=cmd.argv, not_started=True, at_base=True, python_path=pp,
                                          prefix=cmd.prefix, cwd=cmd.cwd or None, overlay=ov,
                                          reason=ENVIRONMENT_REFUSAL, extra={"refused": ENVIRONMENT_REFUSAL}))
        held = self._alone_hit(cmd, at_base, pp, ov)  # KIL-B10: before the key and the store, whatever the exit code
        if held is not None:
            return self._added(held)
        if at_base:
            r = self._run_at_base(cmd, timeout_s, reuse, min_start_s, pp, ov)
            r.overlay = ov
            return r
        base, seconds, read_from, moved = self._prepare(cmd, timeout_s)
        return self._keep_move(self._run_here(cmd, timeout_s, reuse, min_start_s, pp, base, seconds, read_from,
                                              leave_out), moved)

    def environment_loops_here(self) -> bool:
        """CRO-B8: the engine's own `PYTHONPATH` holds a symbolic link that loops, the one entry it cannot clean."""
        return environment_loops(os.environ.get("PYTHONPATH"))

    def _base_view(self, where: Path) -> BaseView:
        """CRO-B10: what a call at the base cleans its `PYTHONPATH` against; `where` is the checkout's folder of the
        workspace, whose top is `where` less the workspace's own prefix."""
        top = where
        for _ in Path(gitmod.prefix(self.workdir)).parts:
            top = top.parent
        return BaseView(workspace=self.workdir, main=self.main_checkout, where=where, top=top)

    def _overlay_refusal(self, paths: Sequence[str]) -> str | None:
        """CRO-B2: the reason the first failing path of `paths` (sorted) cannot be laid, None when all can."""
        root = self.workdir.resolve()
        paths = sorted(set(paths))
        if len(paths) > 500:  # CRO-B7: before any path is looked up
            return "overlay names too many files"
        total = 0
        for p in paths:
            if "\x00" in p:
                return "overlay path holds a NUL byte"
            parts = Path(p).parts
            try:
                too_long = any(len(c.encode("utf-8", errors="surrogateescape")) > 255 for c in parts)
            except UnicodeEncodeError:  # a name whose bytes cannot be counted names no file
                return "overlay path names no file"
            if too_long:
                return "overlay path name too long"
            if parts and parts[0].casefold() == ".git":  # a folder of any letter case: a file system may fold it
                return "overlay path in the git folder"
            if not p or Path(p).is_absolute() or ".." in parts:
                return "overlay path outside the workspace"
            try:
                target = (self.workdir / p).resolve()
                if not target.is_relative_to(root):
                    return "overlay path outside the workspace"
                if (parts and parts[0] == ".tempergraph") or target.is_relative_to(root / ".tempergraph"):
                    return "overlay path in the state root"
                if not target.is_file():
                    return "overlay path names no file"
                total += target.stat().st_size
            except (OSError, ValueError, RuntimeError):  # RuntimeError: a symbolic-link loop on Python 3.11 and 3.12
                return "overlay path names no file"
        if total > 33_554_432:
            return "overlay files too large"
        return None

    def _run_here(self, cmd: ResolvedCommand, timeout_s: float | None, reuse: bool, min_start_s: float, pp: list[str],
                  base: float, seconds: float, read_from: float | None, leave_out: Sequence[str] = ()) -> CommandRun:
        """The command in the workspace, under the seconds `_prepare` gave it (`seconds`, read from `read_from` when
        that is not None); `base` is the limit heavy and long are read against (CLRD-B9)."""
        left = self.deadline_s
        if left < min_start_s or left <= 0:
            if self.preview:  # LTG-B1: a preview leaves a command it has no time for to the gate
                return self._added(self._left(cmd, timeout_s, left, pp, False))
            r = CommandRun(argv=cmd.argv, not_started=True, python_path=pp, prefix=cmd.prefix, cwd=cmd.cwd or None,
                           reason="no time left")
            self.runs.append(r)
            return r
        asked = reuse and self.reuse_store is not None
        named = sorted(set(leave_out)) if asked else []  # CRR-B4: only a call that asked for reuse records its paths
        tied: list[str] = []  # CRR-B12 to CRR-B14: the commits of the key as last made

        def key_now() -> str | None:
            """The key of the call as it stands; None when git cannot say what the command reads (CRR-B17)."""
            nonlocal tied
            found = self._commits(cmd, False)
            tied = found or []
            return None if found is None else reuse_key(cmd, self.workdir, pp, named, found)

        key = key_now() if asked else None
        if self.preview and not asked:  # CRR-B19: a preview says it of a call that asked for no reuse too
            tied = self._commits(cmd, False) or []
        org: outside_origin.Origin | None = None
        if key is not None and self.outside_results:  # OSO-B1 to OSO-B4: the base commit's declaration, read once
            org = outside_origin.origin(self.workdir, self.git.base if self.git is not None else "", cmd.argv,
                                        self.outside_program_folders, self.main_checkout)
        differs = org is not None and org.declaration_differs
        if key is not None:
            hit = _stored(self.reuse_store, key, outside=org is not None and org.source is not None,
                          preview=self.preview)
            if hit is not None:
                hit.python_path = pp
                hit.left_out = named
                hit.commits = list(tied)
                hit.before_work = self._before_work(tied)
                hit.declaration_differs = False  # OCR-B4: a stored run carries no mark of this call
                self.runs.append(hit)
                return hit
        out_dir = self.out_dir or (self.workdir / ".tempergraph-check")
        source = org.source if (org is not None and not self.preview) else None
        marks: dict[str, Any] = {}
        if org is not None and not self.preview and org.word and org.declared is not None:
            marks = {"source": org.declared.name, "outside_result": org.word, "commit_asked": ""}  # OSO-B2, OSO-B4
        if self.preview and org is not None and org.source is not None:  # OSS-B6: the room `ask` would find, before any spend
            seen = self.usual_s(cmd, org.source.name)
            found = self.recorded_s(cmd)
            if outside._no_room(outside._bound(org.source, seen), left, min_start_s, found):
                marks = {"source": org.source.name, "outside_result": "not asked", "commit_asked": "",
                         "outside_reason": "no room", "room_s": outside.room_s(org.source, seen, min_start_s, found)}
        if source is not None:  # OCR-B4, OCR-B5: before any turn, so a source's call takes none (OCR-B14)
            try:
                out_dir.mkdir(parents=True, exist_ok=True)
            except OSError:  # a source never raises the check: the command runs on the machine
                source = None
        if source is not None and org is not None:
            announced = [False]

            def announce(given_s: float) -> None:
                """ORD-B1: `ask` says the seconds given just before it starts the source, after every `not asked`."""
                announced[0] = True
                self._outside({"state": "asked", "source": source.name, "prefix": cmd.prefix, "bound_s": given_s})

            usual = self.usual_s(cmd, source.name)
            got = outside.ask(source, cmd, self.workdir, leave_out=named, left_s=left, min_start_s=min_start_s,
                              recorded_s=self.recorded_s(cmd),
                              out_dir=out_dir, number=len(self.runs) + 1, resolve=org.resolve, python_path=pp,
                              lay_out=self._layout_for(self.git.base if self.git is not None else ""),
                              key_of=key_now, usual_s=usual, announce=announce)
            if announced[0]:
                self._outside({"state": "ended", "outside_result": got.word})
            if got.run is not None:
                answer = got.run
                answer.commits = list(tied)
                self.runs.append(answer)
                if answer.exit_code not in self.no_reuse_exit_codes.get(cmd.prefix, ()) and key is not None:
                    _store(self.reuse_store, got.key or key, answer, unit=self._unit())  # OCR-B10: the tied tree's key
                answer.declaration_differs = differs
                return answer
            marks = {"source": source.name, "outside_result": got.word, "commit_asked": got.commit_asked,
                     "isolation": got.isolation, "outside_reason": got.reason, "bound_s": got.bound_s,
                     "usual_s": got.usual_s, "used_s": got.used_s}
            if got.seconds_used:  # OCR-B13: the source's seconds count against the check's limit
                left = self.deadline_s
                if left < min_start_s or left <= 0:
                    r = CommandRun(argv=cmd.argv, not_started=True, python_path=pp, prefix=cmd.prefix,
                                   cwd=cmd.cwd or None, reason="no time left", declaration_differs=differs, **marks)
                    self.runs.append(r)
                    self._cut_row(r, marks)  # OSS-B5: the cut call leaves its row though the command does not start
                    return r
                seconds = min(seconds, left) if read_from is None else seconds
                base = min(base, left)
            key = key_now()  # the tree and commits the command runs on (OCR-B10)
        limit = seconds if read_from is not None else (min(timeout_s, left) if timeout_s else left)
        if self.preview and self.reuse_store is not None:  # LTG-B2, LTG-B3
            recorded = self._recorded_heavy(cmd, base)
            if recorded is not None:
                held = self._left(cmd, timeout_s, left, pp, False, recorded=recorded[0])
                if marks:  # OSS-B6: the preview's line comes beside its `not finished` line
                    self._mark(held, marks)
                return self._added(held)
        waited = 0.0
        if self.preview:  # TRN-B16
            token, spent = self._preview_take(cmd, base, pp, False, timeout_s, left)
        else:
            token, spent, taken, waited = self._take(cmd, base, timeout_s, pp, False)
            if read_from is None or waited:
                limit = taken
        if spent is not None:
            if marks:
                self._mark(spent, marks)
            spent.declaration_differs = differs
            self._cut_row(spent, marks)  # OSS-B5
            return spent
        moved = False
        if key is not None and waited and not self.preview:  # TRS-B7: the key names the tree at the start, after a wait
            try:
                fresh = key_now()
            except BaseException:
                self._free(token)
                raise
            moved, key = fresh != key, fresh
        over = self._other_holds()
        try:
            r = run_command(cmd, self.workdir, out_dir / f"{len(self.runs) + 1}.out", limit, main=self.main_checkout,
                            python_path=pp, summary_pattern=self.summary_patterns.get(cmd.prefix),
                            on_start=self._on_start(token))
            r.waited_s, r.overlapped = waited, over or self._other_holds()
        finally:
            self._free(token)
        r.turn, r.tree_moved = self.turn_why, moved
        self._stamp(r, read_from)
        r.left_out = named
        r.commits = list(tied)
        if marks:  # OCR-B17: the machine's run says what came of the source
            self._mark(r, marks)
        self.runs.append(r)
        if r.timed_out:  # KIL-B1: a kill leaves its row whether or not reuse was asked
            if self.reuse_store is not None:
                store_killed(self.reuse_store, key or reuse_key(cmd, self.workdir, pp), r, meta=self._preview_meta(),
                             unit=self._unit())
        elif r.finished:  # KIL-B22: every finished command leaves its duration row
            r.before_work = self._before_work(tied)
            self._row(key, cmd, r, False)
        elif r.not_started:
            self._cut_row(r, marks)  # OSS-B5: a command that did not start still leaves the cut call's row
        r.declaration_differs = differs  # after the row: a stored run carries no mark (OCR-B4)
        return r

    @staticmethod
    def _mark(r: CommandRun, marks: Mapping[str, Any]) -> None:
        """OCR-B17, OSS-B3, OSS-B7: what came of the source, set on the run the call returns."""
        r.source, r.outside_result, r.commit_asked = (
            str(marks["source"]), str(marks["outside_result"]), str(marks["commit_asked"]))
        r.isolation = str(marks.get("isolation") or "")
        r.outside_reason = str(marks.get("outside_reason") or "")
        r.bound_s, r.usual_s, r.used_s = marks.get("bound_s"), marks.get("usual_s"), marks.get("used_s")
        r.room_s = marks.get("room_s")

    def _cut_row(self, r: CommandRun, marks: Mapping[str, Any]) -> None:
        """OSS-B5: the row of a call ended at its bound whose command does not finish on the machine: an empty key and
        `no_reuse`, so no call is answered from it and no reader counts a duration from it (its `finished` is false)."""
        if marks.get("bound_s") is not None and not r.finished and not self.preview:
            _store(self.reuse_store, "", r, no_reuse=True, unit=self._unit())

    def _layout_for(self, base: str) -> Callable[[float], Path | None] | None:
        """OSO-B8, OSO-B12: the function that gives a source its start folder in the base layout, None when no layout can
        be made (no folder of the run, no base commit); a failed attempt is remembered so later calls do not retry."""
        folder = self.outside_dir
        if folder is None or not base:
            return None
        if self._layout_failed:
            return lambda _seconds: None

        def lay(seconds: float) -> Path | None:
            start = outside_layout.lay_out(folder, self.workdir, base, timeout_s=seconds)
            if start is None:
                self._layout_failed = True
            return start

        return lay

    def _unit(self) -> str | None:
        """CLRD-B6: the unit a row holds: the gate's, and None for a command with no gate (a script's)."""
        return self.unit if self.gate_limit_s is not None else None

    def _stamp(self, r: CommandRun, read_from: float | None) -> None:
        """CLRD-B6: the gate's limit the run was read against, and the recorded duration its seconds beyond the limit came
        from (None when they were no more than the limit)."""
        r.gate_limit_s, r.limit_read_from_s = self.gate_limit_s, read_from

    def _row(self, key: str | None, cmd: ResolvedCommand, r: CommandRun, at_base: bool) -> None:
        """KIL-B22, KIL-B23: the row of a finished command. A call that asked for reuse keeps its key, unless the exit
        code is listed for its prefix; any other call writes an empty key and `no_reuse`, so no tree is hashed."""
        if self.reuse_store is None:
            return
        reusable = key is not None and r.exit_code not in self.no_reuse_exit_codes.get(cmd.prefix, ())
        _store(self.reuse_store, key if reusable and key is not None else "", r, at_base=at_base, no_reuse=not reusable,
               meta={"preview_only": True} if r.before_work else None, unit=self._unit())

    def _before_work(self, tied: Sequence[str]) -> bool:
        """CRR-B18, CRR-B19: whether a preview judged a tied command while the workspace was not clean, or has no
        commit."""
        if not self.preview or not tied:
            return False
        now = gitmod.fingerprint(self.workdir)
        return not now.head or bool(now.status)

    def _run_at_base(self, cmd: ResolvedCommand, timeout_s: float | None, reuse: bool, min_start_s: float,
                     pp: list[str], ov: list[str] | None = None) -> CommandRun:
        """CHK-B18 to CHK-B20: the command in a clean checkout of `git.base`, reused within one visit."""
        at, seconds, read_from, moved = self._prepare(cmd, timeout_s)
        return self._keep_move(self._run_at_base_here(cmd, timeout_s, reuse, min_start_s, pp, at, seconds, read_from,
                                                      ov or []), moved)

    def _run_at_base_here(self, cmd: ResolvedCommand, timeout_s: float | None, reuse: bool, min_start_s: float,
                          pp: list[str], at: float, seconds: float, read_from: float | None,
                          ov: list[str] | None = None) -> CommandRun:
        """The command at the base under the seconds `_prepare` gave it; `at` is the base limit (CLRD-B9)."""
        base = self.git.base if self.git is not None else ""
        left = self.deadline_s
        if self.preview and (left < min_start_s or left <= 0):  # LTG-B1: only for lack of time at the base
            return self._added(self._left(cmd, timeout_s, left, pp, True))
        if left < min_start_s or left <= 0:
            return self._added(self._unstarted(cmd, pp, "no time left"))
        if not gitmod.is_commit_id(base):
            return self._added(self._unstarted(cmd, pp, "no base commit"))
        files: dict[str, tuple[bytes, bool]] = {}
        if ov:  # CRO-B5: each file is read once, for the key and for the copy
            try:
                files = self._read_overlay(ov)
            except OSError:
                return self._added(self._unstarted(cmd, pp, "checkout failed"))
        asked = reuse and self.reuse_store is not None
        found = self._commits(cmd, True) if asked else []  # CRR-B16: before the lookup
        tied = found or []

        def key_at_base() -> str:
            if ov:
                return overlay_reuse_key(cmd, self.workdir, base, pp, files, tied)
            return base_reuse_key(cmd, self.workdir, base, pp, tied)

        key = key_at_base() if asked and found is not None else None
        if key is not None:
            hit = _stored(self.reuse_store, key, at_base=True)
            if hit is not None:
                hit.python_path = pp
                hit.commits = list(tied)
                return self._added(hit)
        try:
            if cmd.cwd and not gitmod.folder_in_commit(self.workdir, base, cmd.cwd):
                return self._added(self._unstarted(cmd, pp, "folder not in base commit"))
            where = self._overlay_checkout(base, ov, files)[0] if ov else self._checkout(base)
        except (gitmod.GitError, OSError):
            return self._added(self._unstarted(cmd, pp, "checkout failed"))
        if key is not None:  # CRR-B16: the key holds what the checkout the command runs in reads
            read = self._commits(cmd, True, self._base_view(where).top)
            if not ov and read is not None and read != found:  # a ref moved since the context's checkout was made
                try:
                    where = self._checkout(base, again=True)
                except (gitmod.GitError, OSError):
                    return self._added(self._unstarted(cmd, pp, "checkout failed"))
                read = self._commits(cmd, True, self._base_view(where).top)
            if read != found:
                tied = read or []
                key = None if read is None else key_at_base()
        if python_path_outside(pp, where):  # CRE-B7: the folders are the base checkout's own, never the workspace's
            return self._added(self._unstarted(cmd, pp, "python path outside the workspace",
                                               extra={"refused": "python path outside the workspace"}))
        out_dir = self.out_dir or (self.workdir / ".tempergraph-check")
        limit = seconds if read_from is not None else (min(timeout_s, left) if timeout_s else left)
        waited = 0.0
        if self.preview:  # TRN-B16
            token, spent = self._preview_take(cmd, at, pp, True, timeout_s, left)
        else:
            token, spent, taken, waited = self._take(cmd, at, timeout_s, pp, True)
            if read_from is None or waited:
                limit = taken
        if spent is not None:
            return spent
        over = self._other_holds()
        try:
            r = run_command(cmd, where, out_dir / f"{len(self.runs) + 1}.out", limit, main=self.main_checkout,
                            python_path=pp, summary_pattern=self.summary_patterns.get(cmd.prefix),
                            on_start=self._on_start(token), clean_for=self._base_view(where))
            r.waited_s, r.overlapped = waited, over or self._other_holds()
        finally:
            self._free(token)
        r.at_base = True
        r.turn = self.turn_why
        r.overlay = list(ov or [])
        r.commits = list(tied)
        self._stamp(r, read_from)
        for path in {str(self.workdir), str(self.workdir.resolve())}:  # a command at the base can print either folder
            r.tail, r.program_path = r.tail.replace(path, "<workdir>"), r.program_path.replace(path, "<workdir>")
        self._added(r)
        if r.timed_out:  # KIL-B1: a kill leaves its row whether or not reuse was asked
            if self.reuse_store is not None:
                store_killed(self.reuse_store, key or key_at_base(), r, at_base=True, meta=self._preview_meta(),
                             unit=self._unit())
        elif r.finished:  # KIL-B22
            self._row(key, cmd, r, True)
        return r

    @staticmethod
    def _unstarted(cmd: ResolvedCommand, pp: list[str], reason: str,
                   extra: dict[str, Any] | None = None) -> CommandRun:
        """CRR-B7: the run of a command at the base that did not start, with the prefix and folder a run holds, so the
        digest of the check's commands is the same whatever their states."""
        return CommandRun(argv=cmd.argv, not_started=True, at_base=True, python_path=pp, prefix=cmd.prefix,
                          cwd=cmd.cwd or None, reason=reason, extra=extra or {})

    def _preview_meta(self) -> dict[str, Any] | None:
        """KIL-B1, LTG-B2: the fields a preview's killed row holds, so a later preview of the visit leaves the command."""
        if not self.preview:
            return None
        return {"preview": True, "unit": self.unit, "item": self.item, "visit": self.visit}

    def _left(self, cmd: ResolvedCommand, timeout_s: float | None, left: float, pp: list[str], at_base: bool,
              recorded: float | None = None) -> CommandRun:
        """LTG-B1: the run of a command the preview does not start; no process and no row."""
        limit = min(timeout_s, left) if timeout_s else left
        return CommandRun(argv=cmd.argv, not_started=True, at_base=at_base, python_path=pp, left_to_gate=True,
                          prefix=cmd.prefix, cwd=cmd.cwd or None, limit_s=limit, recorded_s=recorded,
                          reason="left to the gate")

    def _recorded_heavy(self, cmd: ResolvedCommand, limit: float) -> tuple[float] | None:
        """LTG-B2, LTG-B3: (seconds of the recorded run,) when the visit's kill or the latest record makes the command
        heavy for the preview (`defer_share`); "heavy" is the preview's word, "long" is the turn's (`_long`)."""
        rows = [row for row in store_rows(self.reuse_store) if not recorded.answered_by_source(row["run"])]  # OCR-B15
        argv = tuple(scrub(a) for a in cmd.argv)
        killed = visit_kill(rows, argv, cmd.cwd, self.unit, self.item, self.visit)
        if killed is not None:
            return (float(killed.get("duration_s") or 0),)
        seconds = is_long(rows, argv, cmd.cwd, limit, self.defer_share)
        return None if seconds is None else (seconds,)

    def _turn_word(self, cmd: ResolvedCommand, limit: float) -> str:
        """TRN-B25, TRN-B27, TRS-B1, TRS-B2: why the command does or does not take the machine's turn, a word of the closed
        set `declared`, `recorded_long`, `recorded_short`, `listed_files`, or "" for a command that nothing declares or
        records. The thread's records decide when it has a run of the command; with none, a declared command is long
        unless it names only declared test files. A command that is a declared prefix with options alone, which names no
        path, is always `declared`: it is the whole suite."""
        if self.turn_home is None or self.turn_lock is None:
            return ""
        prefixes = long_commands(self.workdir)
        declared = declared_long(prefixes, cmd.argv)
        argv = tuple(scrub(a) for a in cmd.argv)
        rows = [row for row in store_rows(self.reuse_store) if not recorded.answered_by_source(row["run"])]  # OCR-B15
        if declared and not names_a_path(prefixes, cmd.argv, cmd.cwd, self.workdir):
            return "declared"  # TRS-B1: a prefix alone or with options alone is the whole suite, whatever its records say
        if latest_record(rows, argv, cmd.cwd) is not None:
            if not is_short(rows, argv, cmd.cwd, limit, self.short_share):
                return "recorded_long"
            return "recorded_short" if declared else ""
        if not declared:
            return ""
        forms = test_file_forms(self.workdir)
        return "listed_files" if names_only_files(forms, cmd.argv, cmd.cwd, self.workdir, self.short_files) else "declared"

    def _long(self, cmd: ResolvedCommand, limit: float) -> bool:
        """TRN-B25, TRN-B27: whether the command is long for the machine's turn (`_turn_word`). ("Heavy" is the preview's
        own word, `_recorded_heavy`, decided by `defer_share`.)"""
        return self._turn_word(cmd, limit) in ("declared", "recorded_long")

    def _note(self, state: str, cmd: ResolvedCommand, at_base: bool, waited: float,
              where: tuple[int, int, str | None, str | None] | None = None, why: str = "") -> None:
        """TRN-B15, TRQ-B3: a wait record; `where` (place, ahead, holder, holder prefix) is given on `waiting` and
        `moved` only, and holds ids and numbers, never argument text."""
        if self.turn_record is not None:
            rec: dict[str, Any] = {"state": state, "prefix": cmd.prefix, "cwd": cmd.cwd or None, "at_base": at_base,
                                   "waited_s": round(waited, 3)}
            if why:
                rec["why"] = why  # TRS-B6: the closed word that says why the command asked for the turn or a slot
            if where is not None:
                rec["place"], rec["ahead"] = where[0], where[1]
                if where[2] is not None:
                    rec["holder"] = where[2]
                if where[3] is not None:
                    rec["holder_prefix"] = where[3]
            self.turn_record(rec)

    def _other_holds(self) -> bool:
        """KIL-B19: whether another run holds the machine's turn now (a read; False for a context with no turn)."""
        if self.turn_home is None or self.turn_lock is None:
            return False
        return command_turn.held_by_other(self.turn_home, self.turn_thread, self.turn_lock)

    def _take(self, cmd: ResolvedCommand, limit: float, timeout_s: float | None, pp: list[str], at_base: bool
              ) -> tuple[str | None, CommandRun | None, float, float]:
        """TRN-B1, TRN-B2, TRN-B7, TRN-B8: take the turn for a long command, waiting as long as `turn_wait_s` allows.
        Returns the token to release, the run to return when the wait was spent (nothing is started), and the limit
        the command has now; the seconds waited move the check's deadline, so the wait counts against no limit."""
        word = self.turn_why = self._turn_word(cmd, limit)
        if word in ("recorded_short", "listed_files"):
            return self._take_short(cmd, limit, timeout_s, pp, at_base, word)
        if word not in ("declared", "recorded_long"):
            return None, None, limit, 0.0
        assert self.turn_home is not None and self.turn_lock is not None
        if self.turn_off:
            return None, self._spent(cmd, limit, pp, at_base), limit, 0.0
        clock = self.turn_clock
        began = clock()
        here: list[tuple[int, int, str | None, str | None]] = []
        announced = [False]

        def on_place(place: int, ahead: int, holder: str | None, holder_prefix: str | None) -> None:
            here[:] = [(place, ahead, holder, holder_prefix)]
            if announced[0]:  # TRQ-B4: a change of place writes `moved`, which never ends the wait
                self._note("moved", cmd, at_base, clock() - began, here[0], why=word)

        def on_wait(state: str) -> None:
            announced[0] = True
            self._note(state, cmd, at_base, 0.0, here[0] if here else None, why=word)

        got = command_turn.acquire(self.turn_home, self.turn_thread, self.turn_lock, cmd.prefix, self.turn_wait_s,
                                   on_wait=on_wait, on_place=on_place, clock=clock,
                                   sleep=self.turn_sleep, token=self.turn_token or None)
        if got.waited_s > 0:
            self.waited_s += got.waited_s
            self.deadline_at += got.waited_s  # TRN-B5: the wait is left out of the command's and the check's seconds
            self._note(got.state, cmd, at_base, got.waited_s, why=word)
        if got.state == "spent":
            self.turn_off = True
            return None, self._spent(cmd, limit, pp, at_base), limit, got.waited_s
        if got.waited_s > 0:
            limit = min(timeout_s, self.deadline_s) if timeout_s else self.deadline_s
        return got.token, None, limit, got.waited_s

    def _take_short(self, cmd: ResolvedCommand, limit: float, timeout_s: float | None, pp: list[str], at_base: bool,
                    word: str) -> tuple[str | None, CommandRun | None, float, float]:
        """TRS-B3, TRS-B4: a short command takes a slot beside the turn, never the turn, and waits only while `short_slots`
        short commands of other runs run; a spent wait is a spent turn (TRN-B7, TRN-B8) for the same pause."""
        assert self.turn_home is not None and self.turn_lock is not None
        if self.turn_off:
            return None, self._spent(cmd, limit, pp, at_base), limit, 0.0
        clock = self.turn_clock
        got = command_turn.acquire_short(
            self.turn_home, self.turn_thread, self.turn_lock, self.short_slots, self.turn_wait_s,
            on_wait=lambda state: self._note(state, cmd, at_base, 0.0, why=word), clock=clock, sleep=self.turn_sleep,
            token=self.turn_token or None)
        if got.waited_s > 0:
            self.waited_s += got.waited_s
            self.deadline_at += got.waited_s  # TRN-B5: the wait is left out of the command's and the check's seconds
            self._note(got.state, cmd, at_base, got.waited_s, why=word)
        if got.state == "spent":
            self.turn_off = True
            return None, self._spent(cmd, limit, pp, at_base), limit, got.waited_s
        if got.waited_s > 0:
            limit = min(timeout_s, self.deadline_s) if timeout_s else self.deadline_s
        return got.token, None, limit, got.waited_s

    def _spent(self, cmd: ResolvedCommand, limit: float, pp: list[str], at_base: bool) -> CommandRun:
        return self._added(CommandRun(argv=cmd.argv, not_started=True, at_base=at_base, python_path=pp,
                                      prefix=cmd.prefix, cwd=cmd.cwd or None, limit_s=limit, turn_spent=True,
                                      reason="no turn", turn=self.turn_why))

    def _on_start(self, token: str | None) -> Callable[[int], None] | None:
        """TRH-B2: the callback that names the command's process in the hold of `token`; None with no token or turn."""
        home = self.turn_home
        if not token or home is None:
            return None
        return lambda pid: command_turn.attach(home, token, pid)

    def _free(self, token: str | None) -> None:
        if token and self.turn_home is not None:
            command_turn.release(self.turn_home, token)

    def _preview_take(self, cmd: ResolvedCommand, limit: float, pp: list[str], at_base: bool, timeout_s: float | None,
                      left: float) -> tuple[str | None, CommandRun | None]:
        """TRN-B16, TRS-B5: a preview takes the turn for a command that is long for the turn (`_long`, declared or recorded)
        only if it is free, and a slot for a short one only if one is free, else leaves it to the gate, never waiting;
        any other command starts."""
        word = self.turn_why = self._turn_word(cmd, limit)
        if word in ("recorded_short", "listed_files"):
            assert self.turn_home is not None and self.turn_lock is not None
            slot = command_turn.try_short(self.turn_home, self.turn_thread, self.turn_lock, self.short_slots,
                                          self.turn_token or None)
            if slot is None:
                return None, self._added(self._left(cmd, timeout_s, left, pp, at_base))
            return slot.token, None
        if word not in ("declared", "recorded_long"):
            return None, None
        assert self.turn_home is not None and self.turn_lock is not None
        got = command_turn.try_acquire(self.turn_home, self.turn_thread, self.turn_lock, cmd.prefix,
                                       self.turn_token or None)
        if got is None:
            return None, self._added(self._left(cmd, timeout_s, left, pp, at_base))
        return got.token, None

    def _alone_hit(self, cmd: ResolvedCommand, at_base: bool, pp: list[str],
                   ov: Sequence[str] = ()) -> CommandRun | None:
        """The latest run alone of this place, argument list, folder, Python path, overlay and commits, marked reused;
        None when none (CRO-B5: a call answers only a run alone with the same overlay; KIL-B10: and the same commits)."""
        argv = tuple(scrub(a) for a in cmd.argv)
        matches = [r for r in reversed(self.alone)
                   if r.at_base == at_base and tuple(r.argv) == argv and (r.cwd or None) == (cmd.cwd or None)
                   and list(r.python_path) == pp and list(r.overlay) == list(ov)]
        if not matches:
            return None
        found = self._commits(cmd, at_base)
        if found is None:
            return None
        return next((dataclasses.replace(r, reused=True) for r in matches if list(r.commits) == found), None)

    def _commits(self, cmd: ResolvedCommand, at_base: bool, checkout: Path | None = None) -> list[str] | None:
        """CRR-B12 to CRR-B17: the commits the command is tied to as they stand, in its folder or, `at_base`, in a
        checkout of the base commit (the one whose top folder is `checkout`, when given); empty when it is tied to none
        or its folder is in no repository, None when git cannot say. An entry is `<group number>:<id>` or `head:<id>`,
        never argument text."""
        folder = self.workdir / cmd.cwd if cmd.cwd else self.workdir
        try:
            if not gitmod.in_repository(folder):
                return []
            declared = self._declares_history(cmd)
            groups = named_revisions(cmd.argv)
            if not groups and not declared:
                return []
            names = [name for group in groups for name in group] + (["HEAD"] if declared else [])
            if checkout is not None:
                found = gitmod.commits_named(checkout, names)
            else:
                found = self._named_at_base(names) if at_base else gitmod.commits_named(folder, names)
        except (gitmod.GitError, OSError):
            return None
        tied: list[str] = []
        start = 0
        for number, group in enumerate(groups):
            ids = found[start:start + len(group)]
            start += len(group)
            if all(ids):
                tied += [f"{number}:{i}" for i in ids]
        if declared and found[-1]:
            tied.append(f"head:{found[-1]}")
        return tied

    def _declares_history(self, cmd: ResolvedCommand) -> bool:
        """CRR-B14: whether the workspace's copy of the commands file, or else the base commit's, lists a prefix of the
        command under `history_commands`. The base commit's copy is read once per context; a git failure to read it
        raises GitError, so that no stored run answers (CRR-B17)."""
        if declared_long(history_commands(self.workdir), cmd.argv):
            return True
        if self._base_history is None:
            base = self.git.base if self.git is not None else ""
            if not gitmod.is_commit_id(base) or gitmod.commits_named(self.workdir, [base])[0] is None:
                self._base_history = []
            else:
                blob = gitmod.file_at_commit(self.workdir, base, REPO_FILE)
                self._base_history = [] if blob is None else history_commands_from_text(
                    blob.decode("utf-8", errors="replace"))
        return declared_long(self._base_history, cmd.argv)

    def _named_at_base(self, names: list[str]) -> list[str | None]:
        """CRR-B16: `commits_named` as a checkout of the base commit reads the names, in one made for the question and
        removed before the answer. Raises GitError when there is no base commit to check out."""
        base = self.git.base if self.git is not None else ""
        dest = Path(tempfile.mkdtemp(prefix="names-", dir=self._checkout_root()))
        try:
            return gitmod.commits_named(gitmod.refs_checkout(self.workdir, base, dest), names)
        finally:
            shutil.rmtree(dest, ignore_errors=True)

    def _added(self, run: CommandRun) -> CommandRun:
        self.runs.append(run)
        return run

    def _checkout(self, base: str, again: bool = False) -> Path:
        """The folder of the workspace in the checkout of `base`, made once per context (CHK-B18), and `again` when its
        refs are no longer the repository's (CRR-B16)."""
        if again and self.base_checkout is not None:
            shutil.rmtree(self.base_checkout, ignore_errors=True)
            self.base_checkout = self._base_workdir = None
        if self._base_workdir is None:
            root = self._checkout_root()
            dest = root / "base"
            try:
                self._base_workdir = gitmod.base_checkout(self.workdir, base, dest)
            except gitmod.GitError:
                shutil.rmtree(dest, ignore_errors=True)
                raise
            self.base_checkout = dest
        return self._base_workdir

    def _checkout_root(self) -> Path:
        """The folder the context's checkouts are made in: `base_dir`, or a temporary folder of its own."""
        if self.base_dir is None and self._own_dir is None:
            self._own_dir = Path(tempfile.mkdtemp(prefix="tempergraph-base-"))
        root = self._own_dir or self.base_dir
        assert root is not None
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        return root

    def _read_overlay(self, overlay: Sequence[str]) -> dict[str, tuple[bytes, bool]]:
        """CRO-B5: each named workspace file read once, its bytes and executable bit; OSError when one cannot be read."""
        read: dict[str, tuple[bytes, bool]] = {}
        for p in sorted(overlay):
            f = self.workdir / p
            read[p] = (f.read_bytes(), bool(f.stat().st_mode & 0o111))
        return read

    def _overlay_checkout(self, base: str, overlay: Sequence[str],
                          files: Mapping[str, tuple[bytes, bool]] | None = None
                          ) -> tuple[Path, dict[str, tuple[bytes, bool]]]:
        """CRO-B1, CRO-B4: a checkout of `base` of its own with a copy of each named workspace file laid in it. Each
        file is read once (bytes and executable bit) unless `files` holds them; a copy replaces whatever the base holds
        at its place, never writing through a link, and a place that is a folder, or a parent that is a file or a link,
        raises OSError. Returns the folder of the workspace in the checkout and the files read; a checkout that fails
        is removed."""
        read = dict(files) if files is not None else {
            p: ((self.workdir / p).read_bytes(), bool((self.workdir / p).stat().st_mode & 0o111))
            for p in sorted(overlay)}
        root = self._checkout_root()
        dest = root / f"overlay-{len(self._overlay_dirs) + 1}"
        self._overlay_dirs.append(dest)
        try:
            folder = gitmod.base_checkout(self.workdir, base, dest)
            for rel, (data, executable) in sorted(read.items()):
                place = folder
                for part in Path(rel).parts[:-1]:
                    place = place / part
                    if place.is_symlink() or (place.exists() and not place.is_dir()):
                        raise NotADirectoryError(f"overlay parent is not a folder: {part}")
                    place.mkdir(exist_ok=True)
                target = place / Path(rel).name
                if target.is_symlink() or target.is_file():
                    target.unlink()
                elif target.exists():
                    raise IsADirectoryError(f"overlay place is a folder: {rel}")
                target.write_bytes(data)
                target.chmod(0o755 if executable else 0o644)
        except (gitmod.GitError, OSError):
            shutil.rmtree(dest, ignore_errors=True)
            raise
        return folder, read

    def cleanup(self) -> None:
        """CHK-B21: remove the base checkout this context made, and the folder it made for it."""
        for d in self._overlay_dirs:
            shutil.rmtree(d, ignore_errors=True)
        self._overlay_dirs = []
        if self.base_checkout is not None:
            shutil.rmtree(self.base_checkout, ignore_errors=True)
        if self._own_dir is not None:
            shutil.rmtree(self._own_dir, ignore_errors=True)
        self.base_checkout = self._base_workdir = self._own_dir = None


def base_reuse_key(cmd: ResolvedCommand, workdir: Path, base: str, python_path: Sequence[str] = (),
                   commits: Sequence[str] = ()) -> str:
    """CHK-B20: argv, resolved program, the command's folder, the base commit, the python path (CRE-B6) and the commits
    the command is tied to when there are any (CRR-B16); no unit and no visit, so the units of a thread share a result;
    never the workspace's head, status or files."""
    prog = shutil.which(cmd.argv[0]) if cmd.argv else None
    parts: list[Any] = ["at_base", list(cmd.argv), cmd.cwd, prog, base]
    if python_path:
        parts.append(list(python_path))
    if commits:
        parts.append(["commits", list(commits)])
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def overlay_reuse_key(cmd: ResolvedCommand, workdir: Path, base: str, python_path: Sequence[str],
                      files: Mapping[str, tuple[bytes, bool]], commits: Sequence[str] = ()) -> str:
    """CRO-B5: the key of a command at the base with named workspace files laid over it: a marker of its own, the
    argument list, folder, resolved program, base commit, Python path and each named path (sorted) with the digest of
    its bytes and executable bit. Never equal to `base_reuse_key` or `reuse_key`."""
    prog = shutil.which(cmd.argv[0]) if cmd.argv else None
    parts: list[Any] = ["at_base_overlay", list(cmd.argv), cmd.cwd, prog, base, list(python_path),
                        [[p, hashlib.sha256(data).hexdigest(), executable] for p, (data, executable) in sorted(files.items())]]
    if commits:
        parts.append(["commits", list(commits)])
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def _left_out_of(path: str, leave_out: Sequence[str]) -> bool:
    """CRR-B3: whether `path` equals a named path or lies under it, by whole components. A malformed path (empty,
    absolute, holding `..`) names no file of the workspace and leaves none out."""
    parts = path.split("/")
    for named in leave_out:
        want = named.rstrip("/").split("/")
        if not named or named.startswith("/") or ".." in want or "" in want:
            continue
        if parts[:len(want)] == want:
            return True
    return False


def reuse_key(cmd: ResolvedCommand, workdir: Path, python_path: Sequence[str] = (),
              leave_out: Sequence[str] = (), commits: Sequence[str] = ()) -> str:
    """CHK-B12, CHK-B13: argv, working folder, resolved program, the content of the tree and, for a command tied to
    any, the commits it reads (CRR-B1); no other history.

    `leave_out` names workspace paths (a folder stands for every file under it) that are part of the key as a sorted
    list and whose files are not read (CRR-B1 to CRR-B3); none named adds nothing to the digest.

    The tree is every file git tracks and every untracked file git does not ignore (every file outside a git
    repository), outside the state root, each by path, bytes and executable bit, read once. A commit of unchanged
    content leaves the key as it was; a tracked file removed from the tree is left out.
    """
    h = hashlib.sha256()
    prog = shutil.which(cmd.argv[0]) if cmd.argv else None
    h.update(json.dumps([list(cmd.argv), cmd.cwd, prog]).encode())
    if python_path:
        h.update(json.dumps(["python_path", list(python_path)]).encode())
    named = sorted(set(leave_out))
    if named:
        h.update(json.dumps(["left_out", named]).encode())
    if commits:
        h.update(json.dumps(["commits", list(commits)]).encode())
    for path in sorted(_tree_files(workdir)):
        if named and _left_out_of(path, named):
            continue
        f = workdir / path
        try:
            if not f.is_file():
                continue
            mode = f.stat().st_mode
            body = hashlib.sha256(f.read_bytes()).digest()
        except OSError:
            continue  # gone or unreadable while the key is made: not part of the tree
        h.update(path.encode() + b"\0" + (b"x" if mode & 0o111 else b"-") + body)
    return h.hexdigest()


def _tree_files(workdir: Path) -> list[str]:
    """The paths of the tree under `workdir`, relative to it and outside the state root (CHK-B13)."""
    if gitmod.toplevel(workdir) is not None:
        raw = gitmod.git(["ls-files", "-z", "--cached", "--others", "--exclude-standard"], workdir, check=False)
        paths = {p for p in raw.split("\0") if p}
    else:
        paths = set()
        for folder, dirs, files in os.walk(workdir):
            dirs[:] = [d for d in dirs if d != ".git"]
            rel = Path(folder).relative_to(workdir)
            paths.update(str(rel / name) if rel.parts else name for name in files)
    return [p for p in paths if not p.startswith(".tempergraph")]  # not the state root


def _stored(store: Path | None, key: str, at_base: bool = False, outside: bool = False,
            preview: bool = False) -> CommandRun | None:
    """The stored run of the key; a row that names an outside source is returned only when `outside` (OCR-B3), and a row
    a preview made of uncommitted work only to a preview (CRR-B18)."""
    if store is None:
        return None
    try:
        lines = store.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for ln in reversed(lines):
        try:
            row = json.loads(ln)
        except ValueError:
            continue
        if row.get("key") == key and bool(row.get("at_base")) == at_base:  # a base key never matches a workspace run
            if row.get("no_reuse"):  # CHK-B13: a run alone whose exit code its prefix never reuses is kept, not returned
                continue
            if row.get("preview_only") and not preview:
                continue
            r = row["run"]
            if r.get("outcome") == "killed":  # KIL-B3: a killed row is never returned as reused
                continue
            if r.get("finished") is False:  # CHK-B13: a run that did not finish is never returned
                continue
            answered = recorded.answered_by_source(r)
            if answered and not outside:  # OCR-B3, OCR-B19: only a stored answer needs the setting and a source
                continue
            limit = r.get("limit_s")  # a row with no `outcome` is a finished run (KIL-B3)
            answer: dict[str, Any] = {}
            if answered:  # OCR-B17: only an answered row carries them
                answer = {"source": str(r["source"]), "outside_result": "answered",
                          "commit_asked": str(r.get("commit_asked") or ""),
                          "isolation": str(r.get("isolation") or ""),
                          "reported_s": float(r["reported_s"]) if r.get("reported_s") is not None else None}
            return CommandRun(**answer,argv=tuple(r.get("argv") or ()), program_path=str(r.get("program_path") or ""),
                              exit_code=r.get("exit_code"), finished=True, reused=True, at_base=at_base,
                              duration_s=float(r.get("duration_s") or 0), output_path=str(r.get("output_path") or ""),
                              tail=str(r.get("tail") or ""), python_path=list(r.get("python_path") or []),
                              outcome="finished", limit_s=float(limit) if limit is not None else None,
                              prefix=str(r.get("prefix") or ""), cwd=r.get("cwd") or None)
    return None


def store_rows(store: Path | None) -> list[Mapping[str, Any]]:
    """The parsed rows of the thread's `command_runs.jsonl` that hold a `run` document, in order; an unreadable file
    gives none (the one reader of the store, KIL-B7, LTG-B2, LTG-B3)."""
    if store is None:
        return []
    try:
        lines = store.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    rows: list[Mapping[str, Any]] = []
    for ln in lines:
        try:
            row = json.loads(ln)
        except ValueError:
            continue
        if isinstance(row, dict) and isinstance(row.get("run"), dict):
            rows.append(row)
    return rows


def _is_killed(run: Mapping[str, Any]) -> bool:
    return run.get("outcome") == "killed" or bool(run.get("timed_out"))


def _same_command(run: Mapping[str, Any], argv: Sequence[str], cwd: str | None) -> bool:
    return list(run.get("argv") or []) == list(argv) and (run.get("cwd") or None) == (cwd or None)


def latest_record(rows: Sequence[Mapping[str, Any]], argv: Sequence[str], cwd: str | None) -> Mapping[str, Any] | None:
    """LTG-B3: the `run` of the latest row of the same argument list and folder, in the workspace or at the base,
    killed or finished; None when none."""
    for row in reversed(rows):
        run = row["run"]
        if _same_command(run, argv, cwd) and (_is_killed(run) or run.get("finished", True)):
            return run
    return None


def is_long(rows: Sequence[Mapping[str, Any]], argv: Sequence[str], cwd: str | None, limit: float,
            share: float) -> float | None:
    """LTG-B8: the seconds of the latest record of the command when it is heavy for the preview (killed at its limit,
    or finished after more than `share` times the seconds it can be given, `limit`), None when it is not or has no
    record. The preview's word is "heavy"; "long" is the turn's (`CheckContext._long`)."""
    last = latest_record(rows, argv, cwd)
    if last is None:
        return None
    seconds = float(last.get("duration_s") or 0)
    return seconds if _is_killed(last) or seconds > share * limit else None


def is_short(rows: Sequence[Mapping[str, Any]], argv: Sequence[str], cwd: str | None, limit: float,
             share: float) -> bool:
    """TRN-B25: whether the thread's records show the command short: it has at least one run, none was killed, and the
    longest took at most `share` times the seconds it can be given, `limit`. No record means not short here; that
    does not make it long for the turn (`CheckContext._long` asks for a record too)."""
    seen = [row["run"] for row in rows if _same_command(row["run"], argv, cwd)
            and (_is_killed(row["run"]) or row["run"].get("finished", True))]
    if not seen or any(_is_killed(r) for r in seen):
        return False
    return max(float(r.get("duration_s") or 0) for r in seen) <= share * limit


def visit_kill(rows: Sequence[Mapping[str, Any]], argv: Sequence[str], cwd: str | None, unit: str, item: str | None,
               visit: int) -> Mapping[str, Any] | None:
    """LTG-B2: the `run` of a row a preview of this unit, item and visit left for a kill of the same command."""
    for row in reversed(rows):
        run = row["run"]
        if row.get("preview") is True and row.get("unit") == unit and row.get("item") == item \
                and row.get("visit") == visit and run.get("outcome") == "killed" and _same_command(run, argv, cwd):
            return run
    return None


def _store(store: Path | None, key: str, run: CommandRun, at_base: bool = False, no_reuse: bool = False,
           meta: Mapping[str, Any] | None = None, unit: str | None = None) -> None:
    """Appends one row. The row of a call that asked for no reuse (empty key) or whose exit code is listed is a duration
    record: `no_reuse` is set and `_stored` never returns it (KIL-B22, KIL-B23). `unit` is the gate's unit, None for a
    command with no gate (CLRD-B6)."""
    if store is None:
        return
    try:
        store.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        row: dict[str, Any] = {"key": key, "at_base": at_base, "run": run.to_json(), "unit": unit}
        if meta:
            row.update(meta)
        if no_reuse:
            row["no_reuse"] = True  # the row is kept (KIL-B9) and `_stored` never returns it (CHK-B13, CHK-B20)
        with open(store, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
    except OSError:
        pass  # a lost store entry only costs a rerun of the command


def store_killed(store: Path | None, key: str, run: CommandRun, at_base: bool = False,
                 meta: Mapping[str, Any] | None = None, unit: str | None = None) -> None:
    """KIL-B1: the row of a command killed at its limit, written before the call that ran it returns."""
    _store(store, key, run, at_base=at_base, meta=meta, unit=unit)


def command_run_from(doc: Mapping[str, Any]) -> CommandRun:
    """A `CommandRun` read back from its `to_json` form."""
    limit = doc.get("limit_s")
    return CommandRun(
        argv=tuple(doc.get("argv") or ()), program_path=str(doc.get("program_path") or ""),
        exit_code=doc.get("exit_code"), finished=bool(doc.get("finished")), timed_out=bool(doc.get("timed_out")),
        not_started=bool(doc.get("not_started")), reused=bool(doc.get("reused")), at_base=bool(doc.get("at_base")),
        duration_s=float(doc.get("duration_s") or 0), output_path=str(doc.get("output_path") or ""),
        tail=str(doc.get("tail") or ""), python_path=list(doc.get("python_path") or []),
        outcome=str(doc.get("outcome") or ""), limit_s=float(limit) if limit is not None else None,
        prefix=str(doc.get("prefix") or ""), cwd=doc.get("cwd") or None,
        left_to_gate=bool(doc.get("left_to_gate")),
        recorded_s=float(doc["recorded_s"]) if doc.get("recorded_s") is not None else None,
        turn_spent=bool(doc.get("turn_spent")), waited_s=float(doc.get("waited_s") or 0),
        overlapped=bool(doc.get("overlapped")), reported_failure=bool(doc.get("reported_failure")),
        gate_limit_s=float(doc["gate_limit_s"]) if doc.get("gate_limit_s") is not None else None,
        limit_read_from_s=float(doc["limit_read_from_s"]) if doc.get("limit_read_from_s") is not None else None,
        left_out=[str(p) for p in doc.get("left_out") or []],
        overlay=[str(p) for p in doc.get("overlay") or []], reason=str(doc.get("reason") or ""),
        source=str(doc["source"]) if doc.get("source") else None, outside_result=str(doc.get("outside_result") or ""),
        commit_asked=str(doc.get("commit_asked") or ""), declaration_differs=bool(doc.get("declaration_differs")),
        isolation=str(doc.get("isolation") or ""), outside_reason=str(doc.get("outside_reason") or ""),
        reported_s=float(doc["reported_s"]) if doc.get("reported_s") is not None else None,
        bound_s=float(doc["bound_s"]) if doc.get("bound_s") is not None else None,
        usual_s=float(doc["usual_s"]) if doc.get("usual_s") is not None else None,
        used_s=float(doc["used_s"]) if doc.get("used_s") is not None else None,
        room_s=float(doc["room_s"]) if doc.get("room_s") is not None else None,
        turn=str(doc.get("turn") or ""), tree_moved=bool(doc.get("tree_moved")),
        commits=[str(c) for c in doc.get("commits") or []], before_work=bool(doc.get("before_work")))


def longer_limits(runs: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """CLRD-B7: the entries of the commands given more seconds than their gate's limit, in the order they ran, each
    `{prefix, cwd, at_base, limit_s, gate_limit_s, limit_read_from_s}` with no argument text."""
    return [{"prefix": str(r.get("prefix") or ""), "cwd": r.get("cwd") or None, "at_base": bool(r.get("at_base")),
             "limit_s": r.get("limit_s"), "gate_limit_s": r.get("gate_limit_s"),
             "limit_read_from_s": r.get("limit_read_from_s")}
            for r in runs if r.get("limit_read_from_s") is not None]


def run_alone(ctx: CheckContext, killed: Mapping[str, Any], out_path: Path, timeout_s: float) -> CommandRun | None:
    """KIL-B9: one killed command run by itself under `timeout_s`, in the workspace or, for a command that ran at the
    base, in the context's checkout of it (removed by `ctx.cleanup`). Its row is written whatever the exit code. The
    command is resolved again against the allow-list; one that no longer resolves, or does not start, gives None."""
    argv = [str(a) for a in killed.get("argv") or []]
    if any(REDACTED in a or a == DROPPED for a in argv):  # the recorded arguments were scrubbed: not the command killed
        return None
    folder = killed.get("cwd")
    cmd = ctx.resolve((f"cd {folder} && " if folder else "") + " ".join(argv))
    pp = [str(p) for p in killed.get("python_path") or []]
    at_base = bool(killed.get("at_base"))
    if isinstance(cmd, CommandRefusal) or python_path_outside(pp, ctx.workdir, exists=not at_base):
        return None
    if at_base and ctx.environment_loops_here():  # CRO-B8
        return None
    where = ctx.workdir
    base = ""
    ov = sorted({str(p) for p in killed.get("overlay") or []}) if at_base else []
    files: dict[str, tuple[bytes, bool]] = {}
    if at_base:
        base = ctx.git.base if ctx.git is not None else ""
        if not gitmod.is_commit_id(base):
            return None
        try:
            if cmd.cwd and not gitmod.folder_in_commit(ctx.workdir, base, cmd.cwd):
                return None
            if ov:  # CRO-B5: the same refusals as `run`, then the files laid again
                if ctx._overlay_refusal(ov):
                    return None
                files = ctx._read_overlay(ov)
            where = ctx._overlay_checkout(base, ov, files)[0] if ov else ctx._checkout(base)
        except (gitmod.GitError, OSError):
            return None
        if python_path_outside(pp, where):
            return None
    ctx.gate_limit_s = float(timeout_s)  # CLRD-B1: the seconds are read against the gate's limit, as the check's are
    seconds, read_from = ctx._given(cmd, timeout_s, None)  # a run alone moves no deadline (CLRD-B4)
    token, spent, _, waited = ctx._take(cmd, timeout_s, timeout_s, pp, at_base)  # a run alone keeps its own limit
    if spent is not None:
        return spent
    try:
        # CRR-B16: at the base, what the checkout it runs in reads; CRR-B17: `?` equals no tie, and no key returns it
        found = ctx._commits(cmd, at_base, ctx._base_view(where).top if at_base else None)
        tied = found if found is not None else ["?"]
        if ov:  # TRS-B7: the key names the tree the command starts on, after any wait
            key = overlay_reuse_key(cmd, ctx.workdir, base, pp, files, tied)
        elif at_base:
            key = base_reuse_key(cmd, ctx.workdir, base, pp, tied)
        else:
            key = reuse_key(cmd, ctx.workdir, pp, commits=tied)
        over = ctx._other_holds()
        r = run_command(cmd, where, out_path, seconds, main=ctx.main_checkout, python_path=pp,
                        summary_pattern=ctx.summary_patterns.get(cmd.prefix), on_start=ctx._on_start(token),
                        clean_for=ctx._base_view(where) if at_base else None)
        r.waited_s, r.overlapped = waited, over or ctx._other_holds()
    finally:
        ctx._free(token)
    if r.exit_code is None and not r.timed_out:
        return None  # it did not start
    ctx._stamp(r, read_from)
    r.at_base = at_base
    r.overlay = ov
    r.commits = tied
    if at_base:
        for path in {str(ctx.workdir), str(ctx.workdir.resolve())}:
            r.tail, r.program_path = r.tail.replace(path, "<workdir>"), r.program_path.replace(path, "<workdir>")
    r.turn = ctx.turn_why
    _store(ctx.reuse_store, key, r, at_base=at_base, unit=ctx._unit(),
           no_reuse=found is None
           or bool(r.finished and r.exit_code in ctx.no_reuse_exit_codes.get(cmd.prefix, ())))
    return r


def killed_commands(runs: Sequence[Mapping[str, Any]], store: Path | None
                    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """KIL-B4, KIL-B6, KIL-B7: from a check result's `runs`, the entries of the commands killed at their limit, in
    order, with no argument text, and the killed runs themselves (argument list, Python path, output path) for the
    judge node. `last_finished_s` is the `duration_s` of the latest finished row of the store with the same argument
    list and folder, in the workspace or at the base, None when no row has one. KIL-B6, CLRD-B11: each entry also holds
    `gate_limit_s` (the row's) and `limit_read_from`, `learned` when the row's `limit_read_from_s` is a number, else
    `configured`; `unfinished_commands` entries do not hold them."""
    killed = [r for r in runs if r.get("timed_out")]
    if not killed:
        return [], []
    keys = ("prefix", "cwd", "at_base", "limit_s", "elapsed_s", "last_finished_s", "output_path", "waited_s",
            "overlapped", "reported_failure")
    out = []
    for r, e in zip(killed, _entries(killed, store_rows(store)), strict=True):
        gate = r.get("gate_limit_s")
        entry = {k: e[k] for k in keys}
        entry["gate_limit_s"] = float(gate) if gate is not None else None
        entry["limit_read_from"] = "learned" if r.get("limit_read_from_s") is not None else "configured"
        out.append(entry)
    return out, [dict(r) for r in killed]


def turn_spent_commands(runs: Sequence[Mapping[str, Any]], wait_s: float | None = None
                        ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """TRN-B11, TRN-B14: from a check result's `runs`, the entries of the commands whose wait for the machine's turn was
    spent, in order, each `{prefix, cwd, at_base, wait_s}` with no argument text, and the runs themselves (argument
    list, folder, Python path, `at_base`) for the `retry`, which runs them alone."""
    spent = [r for r in runs if r.get("turn_spent")]
    entries = [{"prefix": str(r.get("prefix") or ""), "cwd": r.get("cwd") or None, "at_base": bool(r.get("at_base")),
                "wait_s": wait_s} for r in spent]
    return entries, [dict(r) for r in spent]


def _last_finished(rows: Sequence[Mapping[str, Any]], r: Mapping[str, Any]) -> float | None:
    """KIL-B7: the `duration_s` of the latest finished row with the argument list and folder of run `r`."""
    for row in reversed(rows):
        run = row["run"]
        if run.get("outcome") == "killed" or run.get("timed_out") or not run.get("finished", True):
            continue
        if _same_command(run, [str(a) for a in r.get("argv") or []], r.get("cwd") or None):
            return float(run.get("duration_s") or 0)
    return None


def _entries(runs: Sequence[Mapping[str, Any]], rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for r in runs:
        rec = r.get("recorded_s")
        entries.append({"prefix": str(r.get("prefix") or ""), "cwd": r.get("cwd") or None,
                        "at_base": bool(r.get("at_base")), "limit_s": r.get("limit_s"),
                        "elapsed_s": float(r.get("duration_s") or 0), "last_finished_s": _last_finished(rows, r),
                        "recorded_s": float(rec) if rec is not None else None,
                        "left": bool(r.get("left_to_gate")), "output_path": str(r.get("output_path") or ""),
                        "waited_s": float(r.get("waited_s") or 0), "overlapped": bool(r.get("overlapped")),
                        "reported_failure": bool(r.get("reported_failure"))})
    return entries


def unfinished_commands(runs: Sequence[Mapping[str, Any]], store: Path | None) -> list[dict[str, Any]]:
    """LTG-B5: the entries of every run killed at its limit or left to the gate, in order, with no argument text;
    `last_finished_s` is read through the same reader of the store as `killed_commands`."""
    hit = [r for r in runs if r.get("timed_out") or r.get("left_to_gate")]
    return _entries(hit, store_rows(store)) if hit else []


def command_counts(runs: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    """LTG-B7: the numbers of commands a call started and did not kill (`run`), answered from an earlier run
    (`reused`), killed at their limit and left to the gate."""
    out = {"run": 0, "reused": 0, "killed": 0, "left_to_gate": 0}
    for r in runs:
        if r.get("left_to_gate"):
            out["left_to_gate"] += 1
        elif r.get("timed_out"):
            out["killed"] += 1
        elif r.get("reused"):
            out["reused"] += 1
        elif not r.get("not_started"):
            out["run"] += 1
    return out


def command_entries(runs: Sequence[Mapping[str, Any]]) -> tuple[list[dict[str, Any]], int, str | None]:
    """CRR-B5, CRR-B6: one entry for each command a check asked for, in order, `(commands, count, digest)`. An entry
    holds `state` (`killed`, `reused`, `not_started` or `run`), `prefix`, `cwd`, `at_base` and `left_out` when the run
    holds it, and no argument text; the digest is the SHA-256 of the argument lists, folders, python paths and
    `at_base` flags in order, so it follows the list and not the states."""
    entries: list[dict[str, Any]] = []
    for r in runs:
        state = ("killed" if r.get("timed_out") else "reused" if r.get("reused")
                 else "not_started" if r.get("not_started") else "run")
        entry: dict[str, Any] = {"state": state, "prefix": str(r.get("prefix") or ""), "cwd": r.get("cwd") or None,
                                 "at_base": bool(r.get("at_base"))}
        if state in ("killed", "not_started"):  # CRR-B10: a word of the closed set, never argument text
            word = str(r.get("reason") or ("limit" if state == "killed" else ""))
            if word:
                entry["reason"] = word
        if r.get("left_out"):
            entry["left_out"] = [str(p) for p in r["left_out"]]
        if r.get("overlay"):
            entry["overlay"] = [str(p) for p in r["overlay"]]
        if r.get("turn"):  # TRS-B6: why the command took or did not take the turn, and what it waited
            entry["turn"] = str(r["turn"])
            if r.get("waited_s"):
                entry["waited_s"] = round(float(r["waited_s"]), 1)
        if r.get("tree_moved"):  # TRS-B7
            entry["tree_moved"] = True
        if r.get("source"):  # OCR-B17: a call left to a source; never a line of an answer
            entry["source"] = str(r["source"])
            entry["outside_result"] = str(r.get("outside_result") or "")
            if r.get("commit_asked"):
                entry["commit_asked"] = str(r["commit_asked"])
            if r.get("isolation"):  # OSO-B15: a closed word, no path
                entry["isolation"] = str(r["isolation"])
            if r.get("outside_reason"):  # OSS-B2
                entry["outside_reason"] = str(r["outside_reason"])
            if r.get("reported_s") is not None:
                entry["reported_s"] = r["reported_s"]
        if r.get("bound_s") is not None:  # OSS-B3: a call that ended at its bound; `usual_s` null when none was known
            entry["bound_s"], entry["usual_s"], entry["used_s"] = r["bound_s"], r.get("usual_s"), r.get("used_s")
        if r.get("declaration_differs"):  # OSO-B3: its own gate, a call with no source shows it too
            entry["declaration_differs"] = True
        entries.append(entry)
    if not runs:
        return [], 0, None
    parts = [[[str(a) for a in r.get("argv") or []], r.get("cwd") or None,
              [str(p) for p in r.get("python_path") or []], bool(r.get("at_base"))] for r in runs]
    digest = hashlib.sha256(json.dumps(parts, separators=(",", ":")).encode("utf-8")).hexdigest()
    return entries, len(entries), digest


def command_fields(runs: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """The keys a `check` record adds for its commands: all three, or none when the check asked for no command."""
    entries, count, digest = command_entries(runs)
    return {"commands": entries, "command_count": count, "command_digest": digest} if entries else {}


def worst_result(res: CheckResult) -> Literal["PASS", "MAYBE", "FAIL"]:
    """CHK-B14: the worse of `result` and the worst finding."""
    worst = res.result
    for f in res.findings:
        r = FINDING_TO_RESULT.get(f.status, "MAYBE")
        if ORDER[r] > ORDER[worst]:
            worst = r  # type: ignore[assignment]
    return worst


EVIDENCE_STORED_LIMIT = 8000  # CEV-B1


def cut_evidence(text: str) -> str:
    """CEV-B1: text within the limit unchanged; longer text as head and tail around one marker."""
    return head_tail(text, EVIDENCE_STORED_LIMIT)


def stored_count(value: Any) -> int:
    """CEV-B6: a stored count when it is a whole number of at least 0 (no boolean), otherwise 0: nothing left out."""
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else 0


def show_evidence(stored: str, limit: int, omitted: int = 0) -> str:
    """RDR-B20, CEV-B4: `stored` cut to `limit` for a reader, one marker naming what was left out of the whole evidence;
    `omitted` is the count the stored cut left out, read from the result and never from the text."""
    if omitted <= 0:
        return head_tail(stored, limit)
    return head_tail(stored, limit, total=omitted + EVIDENCE_STORED_LIMIT - MARKER_ROOM)  # the stored head and tail plus the rest


def normalise(res: CheckResult) -> tuple[CheckResult, list[str]]:
    """CHK-B14: the worse of `result` and the worst finding; bounded, scrubbed facts."""
    notes: list[str] = []
    worst = worst_result(res)
    if worst != res.result:
        notes.append(f"check_result_mismatch: {res.result} -> {worst}")
    facts = {}
    for k, v in list(res.facts.items())[:MAX_FACTS]:
        if FACT_KEY.match(str(k)):
            facts[str(k)] = clip(scrub(str(v)), 200)
        else:
            notes.append(f"fact_key_invalid: {clip(str(k), 40)}")
    findings = [CheckFinding(status=f.status, criterion=f.criterion, place=clip(scrub(f.place), 200),
                             fix=clip(scrub(f.fix), 200), message=clip(scrub(f.message), 200), kind=f.kind)
                for f in res.findings]
    scrubbed = scrub(res.evidence)
    omitted = len(scrubbed) - (EVIDENCE_STORED_LIMIT - MARKER_ROOM) if len(scrubbed) > EVIDENCE_STORED_LIMIT else 0  # CEV-B4
    out = CheckResult(result=worst, evidence=cut_evidence(scrubbed), evidence_omitted=omitted, environmental=res.environmental,
                      untracked_only=res.untracked_only, findings=findings, facts=facts, runs=list(res.runs),
                      reason=clip(scrub(res.reason), 200), back_to=res.back_to,
                      cannot_be_met=_statements(res.cannot_be_met))
    return out, notes


def _statements(stated: Any) -> dict[str, str]:
    """CNM-B8: each statement as one scrubbed line cut to 300 characters; a text of blanks states nothing."""
    out: dict[str, str] = {}
    if isinstance(stated, dict):
        for k, v in stated.items():
            text = _one_line(v, 300) if isinstance(v, str) else ""
            if text:
                out[str(k)] = text
    return out


MAX_NOT_DECIDED = 20


def _one_line(text: str, limit: int = 200) -> str:
    return clip(" ".join(scrub(str(text or "")).split()), limit)


def not_decided(res: CheckResult) -> list[dict[str, str]]:
    """NDC-B1: what a `MAYBE` result did not decide: one entry for each `maybe` finding (criterion, `check` when it
    names none, and the reason, `no reason given` when blank), plus one for the result when it has a reason or no
    finding has that status; at most 20; empty for any other result."""
    if res.result != "MAYBE":
        return []
    out: list[dict[str, str]] = []
    maybes = [f for f in res.findings if f.status == "maybe"]
    for f in maybes:
        out.append({"criterion": str(f.criterion or "check"), "reason": _one_line(f.message) or "no reason given"})
    if res.reason.strip() or not maybes:
        out.append({"criterion": "check", "reason": _one_line(res.reason) or "no reason given"})
    return out[:MAX_NOT_DECIDED]


def environmental_route(res: CheckResult) -> bool:
    """NDC-B3: a result marked environmental, or one with a command run that did not start or did not finish, takes
    the route of an environmental result."""
    return bool(res.environmental) or any(r.get("not_started") or not r.get("finished", True) for r in res.runs)


NOT_SELECTED_SENTENCE = "This criterion was not selected for this run, so no judge grades it."


def not_decided_blockers(res: CheckResult, not_selected: Any = ()) -> list[dict[str, Any]]:
    """NDC-B5, HUM-B21: a blocker row for each `maybe` finding (criterion, place, the reason as the problem, fix), or one
    row of criterion `check` with the result's reason when no finding has that status. CSL-B11: the problem of a row
    whose criterion is in `not_selected` ends with a fixed sentence that it was not selected."""
    def problem(f: Any) -> str:
        text = _one_line(f.message) or "no reason given"
        return f"{text} {NOT_SELECTED_SENTENCE}" if f.criterion and f.criterion in not_selected else text

    rows = [{"criterion": f.criterion or "check", "place": f.place, "problem": problem(f),
             "fix": f.fix} for f in res.findings if f.status == "maybe"]
    return rows[:MAX_NOT_DECIDED] or [{"criterion": "check", "problem": _one_line(res.reason) or "no reason given"}]


def _refusal(gate: GateSpec, res: CheckResult) -> tuple[str, str] | None:
    """CNM-B11, CBT-B2: the note word and the reason when the result's statement or back target cannot be read.
    Nothing reads `back_to` on a judged gate, on a gate whose policy is not `back`, on a result that does not fail
    with findings or on an environmental one, and nothing refuses it there."""
    stated = res.cannot_be_met
    if not isinstance(stated, dict):
        return "check_statement_invalid", "a statement that is not an object"
    declared = {str(c.id) if c.id else str(i + 1) for i, c in enumerate(gate.criteria)}
    for key, value in stated.items():
        if str(key) not in declared:
            return "check_statement_invalid", "a statement for a criterion the gate does not declare"
        if not isinstance(value, str):
            return "check_statement_invalid", "a statement that is not text"
    if gate.judge is None and gate.on_fail == "back":
        # CBT-B2: only a failed result with findings that is not environmental is read for its target; the result
        # is the one `normalise` will keep (CHK-B14), so a failing finding under a `PASS` or `MAYBE` counts. Only a
        # result marked environmental is exempt: a command run that did not finish does not exempt it, because the
        # node that applies the target does not treat it as environmental either (CBT-B1, CBT-B2).
        goes_back = (worst_result(res) == "FAIL" and any(f.status == "fail" for f in res.findings)
                     and not res.environmental)
        if goes_back and res.back_to is not None and res.back_to not in gate.back_targets:
            return "check_back_target_invalid", "a back target the gate does not list"
        if goes_back and res.back_to is None and len(gate.back_targets) > 1:
            return "check_back_target_invalid", "no back target among several"
    return None


def run_check(gate: GateSpec, ctx: CheckContext) -> tuple[CheckResult, list[str]]:
    """Call the gate's check; a raising check is an environmental FAIL, never a pass."""
    if gate.check is None:
        return CheckResult(result="PASS", evidence=""), []
    ctx.deadline_at = time.monotonic() + gate.check_timeout_s
    ctx.gate_limit_s = float(gate.check_timeout_s)  # CLRD-B1: the limit the commands' seconds are read against
    fn = gate.check.resolve()
    try:
        try:
            res = fn(ctx)
        except Exception as exc:  # noqa: BLE001 - a check's own failure is a result
            # CHK-B15, CHK-B14, CHK-B10, CHK-B17: a raising check is a workflow fault, not an environmental one; a retry is spent
            return CheckResult(result="FAIL", evidence=f"check raised {type(exc).__name__}"), [
                f"check_raised: {type(exc).__name__}"]
        if not isinstance(res, CheckResult):
            return CheckResult(result="FAIL", evidence="check returned no CheckResult"), ["check_result_invalid"]
        res.runs = [r.to_json() for r in ctx.runs]
        refused = _refusal(gate, res)
        if refused is not None:  # CNM-B11, CBT-B2: refused as a check that raises is (CHK-B15)
            word, why = refused
            # the command records stay, so a killed command or a spent wait still pauses the gate (CBT-B4, CBT-B5)
            return CheckResult(result="FAIL", evidence=f"check returned {why}", runs=res.runs), [f"{word}: {why}"]
        return normalise(res)
    finally:
        ctx.cleanup()  # CHK-B21: the base checkout is removed whether the check returned or raised


def failing(res: CheckResult) -> list[dict[str, str]]:
    """BUD-B16: the failing findings of a check result, as the rows a pause payload shows."""
    return [{"criterion": f.criterion or "", "place": f.place or "", "message": f.message or "", "fix": f.fix or ""}
            for f in res.findings if f.status == "fail"]


MAX_FAILED = 20


def failed_ids(res: CheckResult) -> list[str]:
    """CHK-B26: the criterion ids of the findings with status `fail`, each once, in the check's order, at most 20."""
    out: list[str] = []
    for f in res.findings:
        if f.status == "fail" and f.criterion and f.criterion not in out:
            out.append(str(f.criterion))
    return out[:MAX_FAILED]


def repeat_key(findings: Sequence[Mapping[str, Any]], evidence: str) -> tuple[Any, ...]:
    """BUD-B16: what two failures must share to be the same: the failing findings by criterion, place and message,
    or the scrubbed evidence text when the check returned no finding."""
    rows = sorted((str(f.get("criterion") or ""), str(f.get("place") or ""), str(f.get("message") or ""))
                  for f in findings)
    return ("findings", tuple(rows)) if rows else ("evidence", str(evidence or "").strip())


def to_json(res: CheckResult) -> dict[str, Any]:
    return {"result": res.result, "evidence": res.evidence, "environmental": res.environmental,
            "untracked_only": res.untracked_only,
            "findings": [{"status": f.status, "criterion": f.criterion, "place": f.place, "fix": f.fix,
                          "message": f.message, "kind": f.kind} for f in res.findings],
            "facts": res.facts, "runs": res.runs, "reason": res.reason, "back_to": res.back_to,
            "cannot_be_met": res.cannot_be_met,
            **({"evidence_omitted": res.evidence_omitted} if res.evidence_omitted > 0 else {})}
