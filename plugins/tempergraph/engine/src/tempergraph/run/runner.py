"""Start and resume a run (DUR-B9, DUR-B11; CON-B12, CON-B13 exit codes; HUM-B2; RCT-B6, RCT-B7).

Everything that can refuse runs before anything is created: validation and preflight, the thread
state (DUR-B1), the workspace plan and the lock. A refusal is exit 2 with nothing written (OVR-B15).
"""

from __future__ import annotations

import contextlib
import dataclasses
import json
import shutil
import tempfile
import threading
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from tempergraph import provenance
from tempergraph import settings as rst
from tempergraph.compiler import compile_workflow
from tempergraph.constants import ENGINE_VERSION, ExitCode
from tempergraph.contracts import (
    Decision,
    ResolvedSettings,
    RunOptions,
    SessionResult,
    ThreadState,
    WorkflowSpec,
    thread_id,
)
from tempergraph.docs import read_json, write_json
from tempergraph.durability import alias as aliases
from tempergraph.durability import carry as carrymod
from tempergraph.durability import engine_file as enginefile
from tempergraph.durability.checkpoint import (
    classify_snapshot,
    open_saver,
    resume_input,
    snapshot,
    update_values,
)
from tempergraph.durability.control import StopWatcher, TakenStop, take_stop
from tempergraph.durability.lock import LockHeld, RunLock, is_held
from tempergraph.durability.status import breakpoint_at, classify
from tempergraph.executors import optin
from tempergraph.executors.launcher import StopRequest
from tempergraph.executors.preflight import (
    audit_executor_of,
    judge_reach_findings,
    observer_warnings,
    preflight,
)
from tempergraph.executors.registry import Registry
from tempergraph.git import main_checkout
from tempergraph.model import flow, subworkflow
from tempergraph.model.diagram import diagram_model
from tempergraph.model.validate import Finding
from tempergraph.package import held as held_content
from tempergraph.package.loader import PackageNotLoaded, load_package
from tempergraph.run import continuation, outcome_record, subrun, supervision
from tempergraph.run import gate as gatemod
from tempergraph.run.log import CostTotals, Ledger, RunLog, cost_so_far, last_record, legacy_dry_run
from tempergraph.run.nodes import Drain, EngineNodes, RunContext, TrialObserver
from tempergraph.run.outcome import with_outcome
from tempergraph.run.outside_layout import remove_run_layouts
from tempergraph.security.scrub import clip, scrub
from tempergraph.store import manifest as manifestmod
from tempergraph.store.layout import (
    NotInRepository,
    ensure_state_root,
    home_path,
    lock_path,
    run_dir,
    state_root_path,
)
from tempergraph.workspace import (
    WorkspaceRecord,
    WorkspaceRefused,
    attach_workspace,
    file_missing_at_base,
    prepare_workspace,
    refusal_of_prepare,
    release_workspace,
    resolve_workspace,
    take_pause_mark,
    write_pause_mark,
)

STOP_EXIT = {"infra": ExitCode.BUDGET_OR_INFRA, "budget": ExitCode.BUDGET_OR_INFRA, "person": ExitCode.STOPPED}


@dataclass(kw_only=True)
class RunOutcome:
    exit_code: ExitCode
    reason: str = ""
    message: str = ""
    payload: dict[str, Any] | None = None
    degraded: bool = False  # a gate's fallback target was taken (FLX-B9)
    thread_id: str = ""
    warnings: list[str] = field(default_factory=list)
    refusals: list[str] = field(default_factory=list)
    auto_reopen: int = 0  # `run.auto_reopen` of the segment that ended (BUD-B6)
    loop_after: dict[str, Any] | None = None  # SIL-B64: the loop files after this exit has printed, and where


@dataclass(kw_only=True)
class RunSettings:
    workspace: str | None = None
    alias: str | None = None
    label: str | None = None
    origin: str = "cli"
    enforce_tools: bool = False
    strict_permissions: bool = False
    judge_override: str | None = None
    caller: Mapping[str, Any] = field(default_factory=dict)
    sleep: Callable[[float], None] | None = None
    infra_tries: int | None = None
    flags: Mapping[str, Any] = field(default_factory=dict)  # `--set` and its named spellings (RST-B22, RST-B23 layer 1)
    profiles: tuple[str, ...] | None = None  # None keeps the thread's profiles on resume
    unset: tuple[str, ...] = ()
    reload_settings: bool = False
    ruling: bool = False  # `--ruling`: the feedback is a lasting ruling (RRN-B14, RRN-B15)
    ruling_for: tuple[str, ...] = ()
    revoke_rulings: tuple[str, ...] = ()
    accept_external: bool = False  # consent to rewind or rerun past external effects (RRN-B16)
    relayed: bool = False  # `--relayed`: the call carries a person's decision (PRV-B14)
    dry_run: bool = False  # `--dry-run`: self-improvement files nothing for this run (ROP-B1 to ROP-B13)
    home: Path | None = None  # the user config folder's parent; default `home_path()`
    escalate: bool = False  # `resume --escalate`: take the offered escalation (LAD-B12)
    escalation_record: Callable[[str], bool] | None = None  # a seam for LAD-B13's escalation record
    judge_state: Callable[[str], str] | None = None  # a seam for a gate's judge binding state (JCL-B17)
    carry: bool = False  # `--carry`: carry this thread's state on its own branch (CAR-B5)
    answers: Mapping[str, Any] = field(default_factory=dict)  # `answer:<name>=<value>` and `--answers` (ASK-B8)
    apply_deadline: bool = False  # `resume --apply-deadline` (FLX-B8)
    pause_before: tuple[str, ...] = ()  # `--pause-before <unit>`: operator breakpoints of this segment (FLX-B10)
    unit: str | None = None  # `resume --unit`: which of several pending gates the decision answers (HUM-B3)
    operator_reason: str | None = None  # `resume --reason`: one fixed word on the decision's ledger row (CLI-B24)
    schedule: Mapping[str, Any] | None = None  # a scheduled run's `{schedule_id, fire_id, slot}` (TCK-B24)
    use_registered: bool = False  # `resume --use-registered`: move the thread to the registered content (TPC-B4)
    continues: Mapping[str, Any] | None = None  # `run --continues`: the continued thread and the adjustment (CTN-B1)
    audit_seed: int | None = None  # a test hook: mixed into the audit judge's draw so a test's sampling is stable (JDG-B7)
    observer: TrialObserver | None = None  # what a step trial reads of its one unit (STC-B9, STC-B13)
    suite_trial: bool = False  # a trial of `evals run` or `evals bench run`: its exit is not final (EVS-B41)
    on_session: Callable[[str, str, SessionResult, float], None] | None = None  # `RunContext.on_session`

    def all_flags(self) -> dict[str, Any]:
        """The named run options are spellings of `--set` (ROP-B1 to ROP-B13)."""
        f = dict(self.flags)
        for key, val in (("run.workspace", self.workspace), ("judges.executor", self.judge_override),
                         ("run.infra_tries", self.infra_tries)):
            if val is not None:
                f.setdefault(key, val)
        for key, on in (("run.enforce_tools", self.enforce_tools), ("run.strict_permissions", self.strict_permissions)):
            if on:
                f.setdefault(key, True)
        return f


@dataclass(kw_only=True)
class Settled:
    """A resolution applied: the spec the run executes, its settings and the snapshot to keep (RST-B26)."""

    spec: WorkflowSpec
    resolved: ResolvedSettings
    options: RunOptions
    changed: list[str] = field(default_factory=list)
    before: ResolvedSettings | None = None

    def grant_changes(self) -> list[dict[str, Any]]:
        """Grants given or removed by this call, against the thread's previous snapshot (RST-B28, RST-B29, RST-B30)."""
        new = rst.grants(self.resolved)
        old = rst.grants(self.before) if self.before is not None else []
        return ([{**g, "action": "given"} for g in new if g not in old]
                + [{**g, "action": "removed"} for g in old if g not in new])

    @property
    def run(self) -> dict[str, Any]:
        return rst.run_values(self.resolved)

    def snapshot_json(self) -> dict[str, Any]:
        return {"settings": self.options.settings, "profiles": list(self.options.profiles)}


def decided(settings: RunSettings, *, deciding: bool, words: Sequence[str] = (), since: str | None = None
            ) -> RunSettings:
    """PRV-B14: fill the decider of a deciding call; `--relayed` on a call that decides nothing is refused."""
    if not deciding:
        if settings.relayed:
            raise SettingsRefused([Finding(code="relay_not_applicable", unit=None,
                                           message="--relayed on a call that decides nothing")])
        return settings
    block = provenance.decide(settings.caller, relayed=settings.relayed, words=words, since=since,
                              home=settings.home or home_path())
    return dataclasses.replace(settings, caller=block)


def _widen_kind(settings: RunSettings) -> str:
    """The caller kind the widening rule sees: `person` only for a person or a `turn_named` relay (PRV-B21, PRV-B22)."""
    if not settings.caller:  # `run --check` and `config show` read no signals (OVR-B15); the call itself checks
        return "person"
    return "person" if provenance.may_widen(settings.caller) else str(settings.caller.get("decided_by")
                                                                       or settings.caller.get("kind") or "unknown")


class SettingsRefused(Exception):
    def __init__(self, findings: list[Any]) -> None:
        super().__init__(findings[0].message)
        self.findings = findings


def settle_start(spec: WorkflowSpec, settings: RunSettings, root: Path | None) -> Settled:
    """Read both files once, resolve, validate before spend (RST-B26 Start)."""
    files = rst.load_files(root, settings.home or home_path())
    opts, findings = rst.options_snapshot(spec, settings.all_flags(), tuple(settings.profiles or ()), files,
                                          via=settings.origin, caller_kind=_widen_kind(settings))
    if findings:
        raise SettingsRefused(findings)
    res = rst.resolve(spec, opts)
    return Settled(spec=rst.effective_spec(spec, res), resolved=res, options=opts)


def settle_resume(spec: WorkflowSpec, settings: RunSettings, root: Path, values: Mapping[str, Any]) -> Settled:
    """Reapply the thread's snapshot, then this call's `--set`, `--unset`, `--profile`, `--reload-settings`."""
    snap = ((values.get("run") or {}).get("options") or {})
    old = RunOptions(settings={k: dict(v) for k, v in (snap.get("settings") or {}).items()},
                     profiles=tuple(snap.get("profiles") or ()))
    flags = {k: c["value"] for k, c in (old.settings.get("flag") or {}).items()}
    for k, v in settings.all_flags().items():  # a later grant adds to the thread's grants (RST-B28, RST-B29, RST-B30 Kept)
        if rst.is_widening(k) and k in flags:
            v = list(dict.fromkeys(rst.as_list(flags[k]) + rst.as_list(v)))
        flags[k] = v
    for k in settings.unset:
        flags.pop(k, None)
    profiles = tuple(settings.profiles) if settings.profiles is not None else old.profiles
    if settings.reload_settings or settings.profiles is not None:
        files = rst.load_files(root, settings.home or home_path())
        new, findings = rst.options_snapshot(spec, flags, profiles, files, via=settings.origin,
                                             caller_kind=_widen_kind(settings))
        if not settings.reload_settings:  # a new profile list reads profiles only; the file layers stay
            new = RunOptions(settings={**{k: v for k, v in old.settings.items()}, "profile": new.settings["profile"],
                                       "flag": new.settings["flag"]}, profiles=profiles)
            findings = [f for f in findings if f.code in ("unknown_profile", "widening_in_file")]
    else:
        new = RunOptions(settings={**old.settings, "flag": rst.snapshot(spec, flags, (), rst.ConfigFiles(),
                                                                        via=settings.origin)[0]["flag"]},
                         profiles=profiles)
        findings = []
    if not (settings.reload_settings or settings.profiles is not None):
        findings += rst.validate_layers(spec, new.settings, _widen_kind(settings))
    if findings:
        raise SettingsRefused(findings)
    res = rst.resolve(spec, new)
    before = rst.resolve(spec, old) if snap else None
    changed = rst.changed_keys(before, res)
    return Settled(spec=rst.effective_spec(spec, res), resolved=res, options=new, changed=changed, before=before)


def _refuse(reason: str, message: str, refusals: list[str] | None = None, tid: str = "") -> RunOutcome:
    return RunOutcome(exit_code=ExitCode.USAGE, reason=reason, message=message, refusals=refusals or [], thread_id=tid)


def _answers(log_path: Path, g: Mapping[str, Any]) -> dict[str, Any] | None:
    """The pause a grant answers: the refusal class it fixes and that pause's `seq` (EVT-B10 to EVT-B16 `grant`)."""
    pause = last_record(log_path, "pause", unit=g["unit"])
    for item in (pause or {}).get("tool_access") or []:
        if item.get("capability") == g.get("capability"):
            return {"class": item.get("class"), "seq": pause.get("seq") if pause else None}
    return None


def _grants_used(spec: WorkflowSpec, registry: Registry, settled: Settled, values: Mapping[str, Any]
                 ) -> list[dict[str, Any]]:
    """The ledger row's `grants[]`: whether the unit's last attempt used each grant (RST-B28, RST-B29, RST-B30, IMD-B18)."""
    from tempergraph.executors.capabilities import tool_names

    out = []
    for g in rst.grants(settled.resolved):
        u = spec.units.get(g["unit"])
        att = ((values.get("attempts") or {}).get(g["unit"]) or {})
        used: bool | None = None
        if "capability" in g and u is not None and u.step is not None and att:
            ex = registry.get(u.step.executor or spec.default_executor)
            used = bool(set(tool_names(ex.capabilities(), g["capability"])) & set(att.get("tools") or []))
        out.append({**{k: v for k, v in g.items() if k != "key"}, "used": used,
                    "passed": att.get("ok") if att else None})
    return out


def _refuse_settings(exc: SettingsRefused, tid: str) -> RunOutcome:
    first = exc.findings[0]
    return _refuse(first.code, f"{first.code}: {first.message}", [f"{f.code}: {f.message}" for f in exc.findings],
                   tid)


def _root(target: Path) -> Path:
    return state_root_path(target)


def exit_file(state_root: Path, workflow: str, task_id: str) -> Path:
    return run_dir(state_root, workflow, task_id) / "exit.json"


def pause_mark_file(state_root: Path, workflow: str, task_id: str) -> Path:
    """The head and status of the worktree of a segment that ended to be resumed (WTR-B28)."""
    return run_dir(state_root, workflow, task_id) / "pause-workspace.json"


def _content_version(spec: WorkflowSpec) -> str:
    from tempergraph.package.loader import full_version

    return full_version(spec)


def children_of(spec: WorkflowSpec, above: str = "", depth: int = 0) -> dict[str, dict[str, Any]]:
    """SWF-B8: each sub-workflow unit's child as the registry gives it now, keyed by the unit's path (`<unit>`, or
    `<unit>/<unit>` for a child of a child): its name, version, content version, units and spec. A child that cannot be
    read is left out; validation and the resume check speak of it."""
    out: dict[str, dict[str, Any]] = {}
    if depth > subworkflow.MAX_DEPTH:
        return out
    for unit in subworkflow.units_of(spec):
        rec = spec.units[unit].subworkflow
        assert rec is not None
        got = subworkflow.read_child(rec.workflow)
        if not isinstance(got, subworkflow.Child):
            continue
        key = f"{above}{unit}"
        out[key] = {"workflow": got.name, "workflow_version": got.version, "content_version": _content_version(got.spec),
                    "units": enginefile.unit_digests(got.spec), "spec": got.spec}
        out.update(children_of(got.spec, f"{key}/", depth + 1))
    return out


def _stage(spec: WorkflowSpec, settings: RunSettings) -> tuple[str, bool]:
    from tempergraph.improve.promotion import stage_of

    return stage_of(spec, settings.caller)


def _context(spec: WorkflowSpec, task_id: str, root: Path, registry: Registry, settings: RunSettings,
             judges: Mapping[str, str], log: RunLog, stop: StopRequest, watcher_box: dict[str, Any],
             main: Path | None, settled: Settled) -> RunContext:
    lock = threading.Lock()  # the watcher thread (a `now` taken) and the boundary (a `drain`) both record (RCT-B7)

    def record(taken: TakenStop) -> None:
        with lock:
            if not watcher_box.get("logged"):  # one record for a taken request
                log.write("stop_requested", mode=taken.mode, caller=taken.caller)
                watcher_box["logged"] = True

    watcher_box["record"] = record

    def drain() -> str | None:
        w = watcher_box.get("w")
        taken = w.check() if w is not None else None
        if taken is not None:
            record(taken)
            return "stopped_by_request"
        return None

    rv = settled.run
    ctx = RunContext(spec=spec, task_id=task_id, state_root=root, registry=registry, log=log, judges=judges,
                     enforce_tools=bool(rv["enforce_tools"] or rv["strict_permissions"]), stop=stop,
                     drain_requested=drain, main_checkout=main, attempt_cap=int(rv["attempt_cap"]),
                     infra_tries=max(1, int(rv["infra_tries"])),
                     command_killed_retries=int(rv["command_killed_retries"]), backoff_max_s=int(rv["infra_backoff_max_s"]),
                     settings=rst.workflow_settings(settled.resolved), origin=settings.origin, judge_state=settings.judge_state,
                     escalation_record=settings.escalation_record,
                     stage=_stage(spec, settings)[0], self_check_limit=int(rv.get("self_check_limit") or 3),
                     self_check_defer_share=float(rv.get("self_check_defer_share") or 0.8),
                     command_turn_wait_s=int(rv.get("command_turn_wait_s") or 3600),
                     command_turn_short_share=float(rv.get("command_turn_short_share") or 0.25),
                     command_turn_short_files=int(rv.get("command_turn_short_files") or 40),
                     command_turn_short_slots=int(rv.get("command_turn_short_slots") or 2),
                     outside_results=bool(rv.get("outside_results", False)),
                     outside_program_folders=tuple(str(p) for p in rv.get("outside_program_folders") or ()),
                     check_timeout_ceiling=float(rv.get("check_timeout_ceiling") or 2.0),
                     audit_rate=float(rv.get("audit_rate") or 0.0), audit_executor=rv.get("audit_executor") or None,
                     audit_seed=settings.audit_seed, observer=settings.observer, on_session=settings.on_session,
                     read_worktreeinclude=bool(rv.get("worktree.read_worktreeinclude", True)))
    if settings.sleep is not None:
        ctx.sleep = settings.sleep
    return ctx


def _observers(cap: rst.Capture) -> tuple[Any, list[str]]:
    """The observers the operator config names (EVT-B22, EVT-B23, EVT-B24); none is enabled by default."""
    if not cap.observers:
        return None, []
    from tempergraph.run.events import ObserverHub, register_observers

    found, missing = register_observers(names=cap.observers)
    return (ObserverHub(found) if found else None), missing


FIXED_AT_START = frozenset({"run.workspace", "run.worktree.root", "run.worktree.base", "run.worktree.branch_prefix"})


def _observer_warnings(root: Path, settings: RunSettings) -> list[Finding]:
    """EVT-B23: the observers the operator config names that are not installed, as preflight warnings. Reads the
    entry-point names only; the observers themselves are loaded once, per segment, by `_observers`."""
    cap = rst.capture(rst.load_files(root, settings.home or home_path()))
    if not cap.observers:
        return []
    from tempergraph.run import events as evmod

    installed = {ep.name for ep in evmod.entry_points(group="tempergraph.observers")}
    return observer_warnings(sorted(set(cap.observers) - installed))


def _dry_segment(settings: RunSettings, meta: Mapping[str, Any], settled: Settled, log_path: Path) -> bool:
    """LFS-B1, LFS-B3, EVT-B10: is the value in force for this segment a dry run, from any source?

    The engine's own flag or a resolved `run.loop_dry_run` of `true` is one. A thread whose meta holds `dry_run` and
    that has never had a value of the setting (no row now, none in its log) stays dry: that is a thread the engine
    started dry or one written before the setting."""
    if settings.dry_run or settled.run.get("loop_dry_run") is True:
        return True
    if not meta.get("dry_run"):
        return False
    if any(r.key == "run.loop_dry_run" for r in settled.resolved.rows):
        return False
    try:
        with open(log_path, encoding="utf-8") as fh:
            for line in fh:
                if '"settings_resolved"' in line and '"run.loop_dry_run"' in line:
                    return False
    except OSError:
        pass
    return True


def _carry_continuation(first_input: dict[str, Any], root: Path, spec: WorkflowSpec, source: str) -> None:
    """CTN-B10: a rerun keeps the source's `continues` and request digest in the new thread's own meta."""
    from tempergraph.durability.checkpoint import thread_values

    meta = first_input.setdefault("run", {}).setdefault("meta", {})
    if "continues" in meta or "/" not in source:
        return
    try:
        held = (thread_values(enginefile.checkpoint_of(root, spec.name, source.partition("/")[2]),
                              with_outcome(spec), source).get("run") or {}).get("meta") or {}
    except Exception:  # noqa: BLE001 - a source that cannot be read adds nothing to the rerun
        return
    for key in ("continues", "request_file_digest"):
        if held.get(key) and key not in meta:
            meta[key] = held[key]


def _drive(spec: WorkflowSpec, task_id: str, root: Path, registry: Registry, settings: RunSettings,
           judges: Mapping[str, str], first_input: Any, settled: Settled, *,
           before: Callable[[Any], None] | None = None, executors: Mapping[str, str] | None = None,
           ruling_records: Sequence[Mapping[str, Any]] = (), rerun_of: Mapping[str, Any] | None = None,
           workspace: Mapping[str, Any] | None = None, skip_breakpoint: str | None = None,
           lead_warnings: Sequence[str] = ()) -> RunOutcome:
    """Run the graph from `first_input` while holding the lock, then turn the thread state into an exit."""
    tid = thread_id(spec.name, task_id)
    stops = [flow.step_node(u) for u in settings.pause_before if u != skip_breakpoint]  # FLX-B10
    cap = rst.capture(rst.load_files(root, settings.home or home_path()))  # operator config, per segment
    hub, missing = _observers(cap)
    log = RunLog(run_dir(root, spec.name, task_id) / "run.jsonl", observers=hub)
    stop = StopRequest()
    box: dict[str, Any] = {}
    main = main_checkout(root.parent)
    ctx = _context(spec, task_id, root, registry, settings, judges, log, stop, box, main, settled)
    ctx.capture = cap
    saver = open_saver(enginefile.checkpoint_of(root, spec.name, task_id))
    paused = False
    live = None
    try:
        # TEL-B56: the `otlp` sinks alone start the segment's export; with none, no telemetry module is imported
        from tempergraph.observe import sinks as sinkmod

        sink_home = settings.home or home_path()
        try:
            wanted = bool(sinkmod.otlp_entries(sink_home, root))
        except sinkmod.SinkConfigError:
            wanted = True  # the export says that the file is refused, if it names an `otlp` sink
        except Exception:  # noqa: BLE001
            wanted = False
        if wanted:
            from tempergraph.observe.telemetry import export

            live = export.start(run_dir(root, spec.name, task_id), sink_home, root, log)
            log.export = live
        cw = compile_workflow(spec, EngineNodes(ctx), saver)
        cfg = cw.config(tid)
        if before is not None:
            before(cw)
        if callable(first_input):  # an answer to one of several pending gates is addressed after `before`
            first_input = first_input(cw)
        meta = (((cw.graph.get_state(cfg).values or {}).get("run") or {}).get("meta") or {})
        if rerun_of and isinstance(first_input, dict):  # a rerun from `start` forks the empty first checkpoint
            _carry_continuation(first_input, root, spec, str(rerun_of.get("thread") or ""))
        begun = (((first_input.get("run") or {}).get("meta") or {}) if isinstance(first_input, dict) else {})
        shape =diagram_model(spec)["digest"]
        was = enginefile.last(enginefile.read(root, spec.name, task_id))
        kids = children_of(spec)  # SWF-B8: each child as it is registered now
        try:  # MIG-B8: the thread's engine record; never changes the run (OVR-B4)
            moved = enginefile.record(root, spec, task_id, content_version=_content_version(spec),
                                      shape_digest=shape, resumed=bool(meta),
                                      children={u: {"workflow": c["workflow"], "workflow_version": c["content_version"],
                                                    "units": c["units"]} for u, c in kids.items()})
        except OSError:
            moved = None
        sched = settings.schedule or meta.get("schedule")  # TCK-B24: the fire this thread is, kept across resumes
        # EVS-B41: the thread keeps the mark, so a later resume of a suite trial is no more final than the trial
        marked = bool(settings.suite_trial or meta.get("suite_trial") or begun.get("suite_trial"))
        log.write("run_started", origin=("schedule" if sched else settings.origin), caller=dict(settings.caller),
                  **({"schedule": dict(sched)} if sched else {}),
                  alias=aliases.alias_of(root, tid), label=settings.label or meta.get("label"),
                  engine_version=ENGINE_VERSION, shape_digest=shape, **({"moved_from": moved} if moved else {}),
                  **({"children": {u: {k: c[k] for k in ("workflow", "workflow_version", "content_version")}
                                   for u, c in kids.items()}} if kids else {}),
                  workflow_version=_content_version(spec), content_version=_content_version(spec), plan_digest=shape,
                  executors={"steps": dict(executors or {}), "judges": dict(judges)},
                  settings_digest=settled.resolved.digest, profiles=list(settled.options.profiles),
                  **({"rerun_of": dict(rerun_of)} if rerun_of else {}),
                  **({"continues": dict(cont)}
                     if (cont := meta.get("continues") or begun.get("continues")) else {}),
                  **({"request_file_digest": digest}
                     if (digest := meta.get("request_file_digest") or begun.get("request_file_digest")) else {}),
                  **({"dry_run": True} if _dry_segment(settings, meta, settled, log.path) else {}),
                  **({"suite_trial": True} if marked else {}),
                  overridden_keys=rst.overridden_keys(settled.resolved),
                  **({"capture_lowered": cap.lowered()} if cap.lowered() else {}),
                  **({"observers": list(cap.observers), "observers_missing": missing} if cap.observers else {}))
        rec: dict[str, Any] = {"settings_digest": settled.resolved.digest, "rows": rst.rows_json(settled.resolved),
                               "changed_keys": settled.changed, "stage": ctx.stage}
        if _stage(spec, settings)[1]:
            rec["unpromoted_pipeline"] = True
        if settled.changed:
            rec["caller"] = dict(settings.caller)
        log.write("settings_resolved", **rec)
        if moved and moved.get("workflow_version") and moved["workflow_version"] != _content_version(spec):  # MIG-B15
            log.write("workflow_changed", from_version=moved.get("workflow_version"),
                      to_version=_content_version(spec), units=enginefile.changed_units(was, spec))
        for unit, now in kids.items():  # SWF-B3: one record per child whose version changed under a paused parent
            held = (was.get("children") or {}).get(unit) or {}
            if held.get("workflow_version") and held["workflow_version"] != now["content_version"]:
                log.write("workflow_changed", child=unit, from_version=held["workflow_version"],
                          to_version=now["content_version"], units=enginefile.changed_units(held, now["spec"]))
        if workspace:
            workspace_record(log, workspace)
        for r in ruling_records:
            log.write("ruling", **r)
        for g in settled.grant_changes():
            log.write("grant", unit=g["unit"], capability=g.get("capability"), prefix=g.get("prefix"),
                      action=g["action"], answers=_answers(log.path, g), by=dict(settings.caller), via=settings.origin)
        outcome: RunOutcome
        unbooked: CostTotals | None = None
        with StopWatcher(root, spec.name, task_id, stop, poll_s=1.0, on_take=box["record"]) as watcher:
            box["w"] = watcher
            try:
                cw.graph.invoke(first_input, cfg, **({"interrupt_before": stops} if stops else {}))
                outcome = _settle(cw, cfg, spec, task_id, root, stops, log,
                                  cleanup=str(settled.run.get("worktree.cleanup") or "never"))
            except Drain as d:
                code = ExitCode.BUDGET_OR_INFRA if d.reason == "cost_cap" else ExitCode.STOPPED
                outcome = RunOutcome(exit_code=code, reason=d.reason, thread_id=tid,
                                     message=f"{tid} stopped at a boundary ({d.reason}); resume continues it")
                if d.results:  # OBS-B20: sessions the stop ended are in no state update; book them before the cost is read
                    held = CostTotals.from_json(((cw.graph.get_state(cfg).values or {}).get("run") or {})
                                                .get("cost"))
                    base = dict(held.to_json()["counters"])
                    for ended in d.results:
                        held.add(ended.usage)
                    if not update_values(cw, cfg, {"run": {"cost": {**held.to_json(), "_base": base}}}):
                        unbooked = held  # several tasks pending: the run's own figures still hold the sessions
        final = cw.graph.get_state(cfg).values or {}
        if outcome.exit_code is ExitCode.FINISHED and (final.get("workspace") or {}).get("state") in (
                "released", "removed"):
            workspace_record(log, final["workspace"])
        cost = CostTotals.from_json((final.get("run") or {}).get("cost"))
        inside = subrun.pending_cost(cw, tid)  # SWF-B4: a child stopped or paused in has not handed its spend back
        if inside is not None and inside.sessions > cost.sessions:
            cost = inside
        if unbooked is not None and unbooked.sessions > cost.sessions:
            cost = unbooked
        orec = outcome_record.build(spec, final, log.path)
        if orec is not None and orec["verdict"] != "not_reached":
            log.write("outcome", **orec)  # OUT-B18, OUT-B19; a thread's latest `outcome` record is its record
        sup = supervision.build(root / "ledger.jsonl", log.path, tid, supervision.path_units(final))
        log.write("supervision", **sup)  # SUP-B10, before run_exit
        degraded = (final.get("run") or {}).get("degraded") or None  # FLX-B9: a fallback was taken
        deg = {"degraded": True, "degraded_unit": degraded.get("unit")} if degraded else {}
        outcome.degraded = bool(degraded)
        capped: dict[str, Any] = {}
        if outcome.reason == "attempt_cap":  # CMP-B20: the exit says what repeated
            capped = ctx.report()
            outcome.payload = {**(outcome.payload or {}), **capped}
        n_rulings = len(outcome_record.rulings_of(final))  # RCW-B9: written only when the thread holds a ruling
        log.write("run_exit", exit_code=int(outcome.exit_code), reason=outcome.reason, cost=cost.to_json(),
                  cost_so_far=cost_so_far(cost.to_json()), **deg, **capped,
                  **({"rulings_given": n_rulings} if n_rulings else {}))
        mark_ws = final.get("workspace") or {}
        if outcome.exit_code in (ExitCode.PAUSED, ExitCode.STOPPED) and mark_ws.get("mode") == "worktree" \
                and mark_ws.get("path") and Path(str(mark_ws["path"])).exists():
            try:  # WTR-B28: what the resume compares the worktree with
                write_pause_mark(pause_mark_file(root, spec.name, task_id), Path(str(mark_ws["path"])))
            except OSError:
                log.write("engine_error", scope="pause_workspace", error="OSError")
        try:
            write_json(exit_file(root, spec.name, task_id), {"schema_version": 1,
                                                              "exit_code": int(outcome.exit_code),
                                                              "reason": outcome.reason, **deg})
        except OSError as exc:  # OBS-B3: logging never changes the exit; one record of the failure is attempted
            log.write("engine_error", scope="exit_file", error=type(exc).__name__)
        ledger = Ledger(path=root / "ledger.jsonl")
        try:  # FIN-B11: a failure to build the record leaves the field out and never changes the exit
            from tempergraph.run.finalize import recorded_pull_request

            wpath = (final.get("workspace") or {}).get("path")
            pr = recorded_pull_request(final.get("finalized"), Path(wpath) if wpath else None)
        except Exception:  # noqa: BLE001
            pr = None
        ledger.append({"kind": "run_segment", "thread_id": tid, "workflow": spec.name,
                       "workflow_version": _content_version(spec), **join_keys(root, settings),
                       **({"pull_request": pr} if pr else {}), **({"suite_trial": True} if marked else {}),
                       "exit_code": int(outcome.exit_code), "reason": outcome.reason,
                       "cost": cost.to_json(), "origin": settings.origin, "stage": _stage(spec, settings)[0],
                       **({"schedule_id": settings.schedule["schedule_id"]} if settings.schedule else {}),
                       "settings_digest": settled.resolved.digest, **deg,
                       "overridden_keys": rst.overridden_keys(settled.resolved),
                       "grants": _grants_used(spec, registry, settled, final),
                       "supervision": sup, **({"outcome": orec} if orec is not None else {}),
                       **({"criteria_left_out": n_left} if (n_left := len(
                           (((final.get("run") or {}).get("meta") or {}).get("continues") or {}).get("left_out") or ())) else {})})
        for unit, kid in ((final.get("run") or {}).get("children") or {}).items():
            # SWF-B9: the outcome record of a child that ran inside this thread counts in the child's own measures. It is
            # no run segment of the child and no folder of its own: the thread, the log and the `run_segment` row are the parent's
            if isinstance(kid, Mapping) and kid.get("outcome"):
                ledger.append({"kind": "child_outcome", "thread_id": tid, "workflow": kid.get("workflow"),
                               "workflow_version": kid.get("version"), "parent": spec.name, "child": unit,
                               **join_keys(root, settings), "origin": f"{outcome_record.CHILD_ORIGIN}{spec.name}",
                               "outcome": kid["outcome"]})
        if ledger.failures:
            log.write("engine_error", scope="ledger", error="write_failed")
        try:  # SIL-B8: every exit is recorded, no model call; never changes the exit (OVR-B4)
            from tempergraph.improve.record import record_exit

            seg_row = next((r for r in reversed(ledger_rows(root)) if r.get("kind") == "run_segment"
                            and r.get("thread_id") == tid), None)
            if seg_row is not None:
                summary = record_exit(root, spec, task_id, log.path, final, seg_row)
                from tempergraph.improve.reliability import after_exit

                summary["labels"] = after_exit(root, spec.name, task_id, seg_row)  # FBK-B9, FBK-B14
                log.write("finding_recorded", **summary)
                outcome.loop_after = hand_to_loop(root, spec, task_id, tid, summary, settings, registry, judges,
                             operator_review=settled.run.get("session_review"),
                             run_cost_usd=cost.reported + cost.estimated_only,
                             daily_cap_usd=settled.run.get("daily_cap_usd"), loop_model=settled.run.get("loop_model"),
                             loop_effort=settled.run.get("loop_effort"), options=settled.options,
                             base_branch=str((final.get("workspace") or {}).get("base_branch") or ""))
        except Exception as exc:  # noqa: BLE001
            log.write("engine_error", scope="improve", error=type(exc).__name__)
        outcome.thread_id = tid
        outcome.auto_reopen = int(settled.run.get("auto_reopen") or 0)
        paused = outcome.exit_code is ExitCode.PAUSED
        outcome.warnings = [*(live.warnings if live is not None else ()), *lead_warnings, *outcome.warnings]
        return outcome
    finally:
        if not paused:  # OSO-B11: a pause keeps the base layout; every other end removes it
            with contextlib.suppress(Exception):  # a failure to remove never changes the exit
                remove_run_layouts(root, spec.name, task_id)
        saver.conn.close()
        if live is not None:  # its `export` records are run-log records and reach the observers (EVT-B23)
            live.close()
        if hub is not None:
            hub.close()


def loop_filing(root: Path, spec: WorkflowSpec, task_id: str, settings: RunSettings | None,
                options: RunOptions | None) -> dict[str, Any]:
    """What decides the filing of a pass of the loop for a thread, as arguments of its ticket: `dry_run` and
    `dry_source` (LFS-B1, LFS-B3), `lift` (LFS-B5), the operator's `loop_autonomy` (PRP-B31) and the `issue_cap`
    (ICAP-B2). `options` is the thread's snapshot."""
    held: str | None = None
    # ICAP-B2: the cap in force at this exit; the package's cap (else none) when the settings cannot be resolved
    issue_cap: int | None = rst.package_cap(spec)
    limits: dict[str, float] = dict(rst.package_limits(spec))  # LLIM-B6: only the keys that are given
    if options is not None:
        try:  # as `status` resolves a snapshot (RST-B27): a files error or any failure leaves the setting unread
            files = rst.load_files(root, (settings.home if settings else None) or home_path())
            if not files.errors:
                values = rst.run_values(rst.resolve(spec, options, files))
                got = values.get("loop_autonomy")
                held = str(got) if got else None
                cap = values.get("loop_issue_cap")
                issue_cap = cap if isinstance(cap, int) and not isinstance(cap, bool) and 0 <= cap <= 50 else None
                limits = {k: v for k in rst.LOOP_LIMIT_KEYS if (v := values.get(k)) is not None}
        except Exception:  # noqa: BLE001 - the hold is best effort; the loop never stops a run
            held = None
            issue_cap = rst.package_cap(spec)
            limits = dict(rst.package_limits(spec))
    # LFS-B1, LFS-B3, LFS-B5: the thread's value of `run.loop_dry_run` (its snapshot, no file read), else the legacy rule
    value, layer = False, ""
    if options is not None:
        try:
            res = rst.resolve(spec, options)
            value = res.values.get("run.loop_dry_run") is True
            layer = next((r.layer for r in res.rows if r.key == "run.loop_dry_run"), "")
        except Exception:  # noqa: BLE001 - best effort: an unreadable snapshot leaves the setting unread
            value, layer = False, ""
    legacy = (settings is not None and settings.dry_run) or legacy_dry_run(run_dir(root, spec.name, task_id) / "run.jsonl")
    dry = value or legacy
    source = ("argument" if layer in ("flag",) else "settings" if layer in rst.OPERATOR_LAYERS
              else "workflow" if layer.startswith("workflow:") else "default")
    if dry and not value:
        source = "argument"  # the engine's own flag or a log written before the setting
    return {"dry_run": dry, "dry_source": source, "lift": layer == "flag" and not value, "loop_autonomy": held,
            "issue_cap": issue_cap, "limits": limits}


def hand_to_loop(root: Path, spec: WorkflowSpec, task_id: str, tid: str, summary: Mapping[str, Any],
                 settings: RunSettings | None, registry: Registry, judges: Mapping[str, str], *,
                 operator_review: str | None = None, run_cost_usd: float = 0.0, daily_cap_usd: float | None = None,
                 loop_model: str | None = None, loop_effort: str | None = None, trigger: str | None = None,
                 options: RunOptions | None = None, base_branch: str = "") -> dict[str, Any] | None:
    """SIL-B1: hand the judged lenses to the detached loop child; `TEMPERGRAPH_LOOP=inline|off` for tests.
    Returns, for a final exit whose ticket files (`filing` is `file`) and whose child ends after the command has
    printed, the repositories a report may go to (SIL-B64); None for any other exit.
    `settings` is None for an exit no run of this process made (SIL-B29): not a trial, `--dry-run` read from the log.
    `options` is the thread's snapshot: resolved again against the settings files now, it gives the operator's
    `loop_autonomy` (PRP-B31)."""
    from tempergraph.improve import child

    if child.mode() == "off" or spec.builtin:
        return None
    records = _log_records(run_dir(root, spec.name, task_id) / "run.jsonl")
    if any(r.get("kind") == "run_started" and r.get("suite_trial") for r in records):
        return None  # EVS-B41: a suite trial makes no ticket and starts no child, `settings` given or not
    filing_of = loop_filing(root, spec, task_id, settings, options)
    names = list(judges.values())
    executor = max(set(names), key=names.count) if names else spec.default_executor
    own_repository: str | None = None
    try:  # SIL-B57: the run's own repository; one that cannot be read counts as another
        from tempergraph.identity import repo_slug

        own_repository = repo_slug(main_checkout(root.parent))  # the state root's checkout, as `_drive` reads it
    except Exception:  # noqa: BLE001 - best effort; the loop never stops a run
        own_repository = None
    told: dict[str, Any] = {}
    ticket = child.hand_off(root, spec, task_id, tid, summary, judge_executor=executor, told=told,
                            operator_review=operator_review, run_cost_usd=run_cost_usd,
                            trial=settings is not None and settings.origin == "trial", daily_cap_usd=daily_cap_usd,
                            loop_model=loop_model, loop_effort=loop_effort, trigger=trigger,
                            base_branch=base_branch, own_repository=own_repository, **filing_of)
    if ticket is None:
        return None
    if child.mode() == "inline":
        child.drain(registry=registry)
        return None  # the child has ended: the exit names what it sent (SIL-B63)
    after: dict[str, Any] | None = None
    if "lenses" in summary and told.get("filing") == "file" and not told.get("watch_only"):  # SIL-B64
        from tempergraph.improve.filing import ENGINE_REPOSITORY

        after = {"repositories": sorted({r for r in (ENGINE_REPOSITORY, str(told.get("issue_repository") or "")) if r})}
    child.launch()
    return after


def _record_stop(root: Path, spec: WorkflowSpec, task_id: str, log: RunLog, values: Mapping[str, Any],
                 registry: Registry, settings: RunSettings, settled: Settled,
                 judges: Mapping[str, str]) -> dict[str, Any] | None:
    """SIL-B27: a person's stop before a unit is an exit with code 4 and reason `person`: its ledger row, the records of
    SIL-B8 and the hand-off to the loop. The stop has no segment of its own, so the records it covers are those written
    after the paused segment's `run_exit` (the paused segment's findings were derived when it paused). Never changes
    the stop's result (OVR-B4)."""
    tid = thread_id(spec.name, task_id)
    try:
        cost = CostTotals.from_json((values.get("run") or {}).get("cost"))
        ledger = Ledger(path=root / "ledger.jsonl")
        marked = ((values.get("run") or {}).get("meta") or {}).get("suite_trial")
        ledger.append({"kind": "run_segment", "thread_id": tid, "workflow": spec.name,
                       "workflow_version": _content_version(spec), **join_keys(root, settings),
                       **({"suite_trial": True} if marked else {}),
                       "exit_code": int(ExitCode.STOPPED), "reason": "person",
                       "cost": cost.to_json(), "origin": settings.origin, "stage": _stage(spec, settings)[0],
                       **({"schedule_id": settings.schedule["schedule_id"]} if settings.schedule else {}),
                       "settings_digest": settled.resolved.digest,
                       "overridden_keys": rst.overridden_keys(settled.resolved),
                       "grants": _grants_used(spec, registry, settled, values)})
        if ledger.failures:
            log.write("engine_error", scope="ledger", error="write_failed")
        from tempergraph.improve.record import record_exit

        records = _log_records(log.path)
        after = max((i for i, r in enumerate(records) if r.get("kind") == "run_exit"), default=-1) + 1
        seg_row = next((r for r in reversed(ledger_rows(root)) if r.get("kind") == "run_segment"
                        and r.get("thread_id") == tid), None)
        if seg_row is not None:
            summary = record_exit(root, spec, task_id, log.path, values, seg_row, seg=records[after:])
            from tempergraph.improve.reliability import after_exit

            summary["labels"] = after_exit(root, spec.name, task_id, seg_row)
            log.write("finding_recorded", **summary)
            return hand_to_loop(root, spec, task_id, tid, summary, settings, registry, judges,
                                operator_review=settled.run.get("session_review"),
                                run_cost_usd=cost.reported + cost.estimated_only,
                                daily_cap_usd=settled.run.get("daily_cap_usd"),
                                loop_model=settled.run.get("loop_model"),
                                loop_effort=settled.run.get("loop_effort"), options=settled.options,
                                base_branch=str((values.get("workspace") or {}).get("base_branch") or ""))
    except Exception as exc:  # noqa: BLE001
        log.write("engine_error", scope="improve", error=type(exc).__name__)
    return None


def _log_records(path: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for ln in lines:
        with contextlib.suppress(ValueError):
            r = json.loads(ln)
            if isinstance(r, dict):
                out.append(r)
    return out


def ledger_rows(root: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    try:
        lines = (root / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for ln in lines:
        with contextlib.suppress(ValueError):
            r = json.loads(ln)
            if isinstance(r, dict):
                out.append(r)
    return out


def join_keys(root: Path, settings: RunSettings) -> dict[str, Any]:
    """IMD-B5: the pseudonymous machine id and repository digest every ledger row carries."""
    from tempergraph import identity

    return {"machine": identity.machine_id(settings.home), "repo": identity.repo_id(main_checkout(root.parent))}


def workspace_record(log: RunLog, ws: Mapping[str, Any]) -> None:
    """EVT-B10 to EVT-B16 `workspace`: prepared, reused, attached, external_change or kept (WTR-B22, WTR-B26).

    The path goes to the local run log only; the ledger and exports never carry it.
    """
    boot = ws.get("bootstrap") or {}
    counts = {k: boot[k] for k in ("external_commits", "external_changed") if k in boot}
    if ws.get("cleanup"):  # WTR-B22: `released`, then `removed` or `kept` with the reason, one per worktree
        log.write("workspace", action="released", mode=ws.get("mode"), resolved_by=ws.get("resolved_by"),
                  branch=ws.get("branch") or None, base_commit=ws.get("base_commit") or None,
                  reason=ws.get("requested"), counts=counts, path=ws.get("path"))
        for c in ws["cleanup"]:
            log.write("workspace", action=c["result"], mode=ws.get("mode"), resolved_by=ws.get("resolved_by"),
                      branch=ws.get("branch") or None, base_commit=ws.get("base_commit") or None,
                      reason=c.get("reason") or None, counts=counts, path=c.get("path"))
        return
    log.write("workspace", action=ws.get("action") or "prepared", mode=ws.get("mode"),
              resolved_by=ws.get("resolved_by"), branch=ws.get("branch") or None,
              base_commit=ws.get("base_commit") or None, reason=ws.get("requested"), counts=counts,
              path=ws.get("path"))


def breakpoint_file(root: Path, workflow: str, task_id: str) -> Path:
    return run_dir(root, workflow, task_id) / "breakpoint.json"  # read by `durability.status.breakpoint_at`


def _settle(cw: Any, cfg: Mapping[str, Any], spec: WorkflowSpec, task_id: str, root: Path,
            stops: Sequence[str] = (), log: RunLog | None = None, cleanup: str = "never") -> RunOutcome:
    snap = snapshot(cw, cfg["configurable"]["thread_id"])
    state = classify_snapshot(snap, lock_held=False)
    tid = cfg["configurable"]["thread_id"]
    at = next((n for n in snap.next if n in stops), None) if state is ThreadState.UNFINISHED else None
    if at is not None:  # FLX-B10: nothing of the unit ran; no session and no attempt record
        unit = at.rsplit(".", 1)[0]
        u = spec.units.get(unit)
        prompt = u.step.prompt if u is not None and u.step is not None else None
        words = ["proceed", "stop"]
        payload: Any = {"kind": "breakpoint", "unit": unit, "item": None, "reason": "breakpoint", "decisions": words,
                   "prompt": str(getattr(prompt, "path", "") or "inline") if prompt is not None else None,
                   "resume": gatemod.resume_command(spec, task_id, words)}
        write_json(breakpoint_file(root, spec.name, task_id), {"schema_version": 1, **payload})
        if log is not None:
            log.write("pause", unit=unit, item=None, pause_kind="breakpoint", decisions=words,
                      resume=payload["resume"], reason="breakpoint",
                      cost_so_far=cost_so_far((snap.values.get("run") or {}).get("cost")))
        return RunOutcome(exit_code=ExitCode.PAUSED, reason="breakpoint", payload=payload,
                          message=f"{tid} is paused before {unit}")
    if state is ThreadState.PAUSED:
        payload = snap.interrupts[0][1] if snap.interrupts else None
        return RunOutcome(exit_code=ExitCode.PAUSED, reason=str((payload or {}).get("kind", "escalation")),
                          payload=payload, message=f"{tid} is waiting for a person")
    if state is ThreadState.FINISHED:
        ws = snap.values.get("workspace") or {}
        fin = snap.values.get("finalized") or {}
        if ws:  # WTR-B22, WTR-B23: unlock, and under `cleanup: on_finish` remove what is clean (never on `error`)
            rec = release_workspace(WorkspaceRecord.from_json(ws), cleanup, root, outcome=str(fin.get("outcome", "")))
            cw.graph.update_state(cfg, {"workspace": rec.to_json()}, as_node=flow.FINALIZER)
        return RunOutcome(exit_code=ExitCode.FINISHED, reason=str(fin.get("outcome", "finished")),
                          message=f"{tid} finished")
    stopped = (snap.values.get("run") or {}).get("stopped") or {}
    reason = str(stopped.get("reason", "stopped"))
    return RunOutcome(exit_code=STOP_EXIT.get(reason, ExitCode.STOPPED), reason=reason,
                      message=f"{tid} stopped at {stopped.get('unit')} ({reason})")


def start(spec: WorkflowSpec, task_id: str, inputs: Mapping[str, str], target: Path, registry: Registry,
          settings: RunSettings | None = None) -> RunOutcome:
    settings = settings or RunSettings()
    out = _start(spec, task_id, inputs, target, registry, settings)
    assert out is not None  # only a probe returns None
    return _reopening(out, spec, task_id, target, registry, settings)


def probe_start(spec: WorkflowSpec, task_id: str, inputs: Mapping[str, str], target: Path, registry: Registry,
                settings: RunSettings | None = None) -> RunOutcome | None:
    """The exit 2 refusal `start` would give for the same call, or None; writes nothing (DTR-B4)."""
    return _start(spec, task_id, inputs, target, registry, settings or RunSettings(), probe=True)


def _bad_breakpoint(spec: WorkflowSpec, settings: RunSettings) -> RunOutcome | None:
    """FLX-B11: `--pause-before` naming a unit the workflow does not have is refused before spend."""
    for name in settings.pause_before:
        if name in spec.units or name == flow.OUTCOME_UNIT and spec.outcome is not None:
            continue
        if name.split(".", 1)[0] in spec.units:
            return _refuse("not_in_release", f"--pause-before {name}: a breakpoint on one item of a map is not "
                                             "built in this release; name the unit")
        return _refuse("breakpoint_unknown", f"--pause-before {name}: the workflow has no such unit")
    return None


def needs_git(spec: WorkflowSpec, settings: RunSettings) -> list[str]:
    """WSP-B15 to WSP-B18: what a run outside a git repository cannot use; empty when it can start."""
    out: list[str] = []
    if settings.carry:
        out.append("--carry (run state on a branch)")
    out += subworkflow.unit_reasons(spec)  # the risk rule, the `changed_paths` measure and each writer branch (WSP-B18)
    out += subworkflow.needs_git(spec)  # SWF-B6: a child, or a child of a child, that needs git
    return out


def _start(spec: WorkflowSpec, task_id: str, inputs: Mapping[str, str], target: Path, registry: Registry,
           settings: RunSettings, probe: bool = False) -> RunOutcome | None:
    tid = thread_id(spec.name, task_id)
    bad = _bad_breakpoint(spec, settings)
    if bad is not None:
        return bad
    try:
        root = _root(target)
    except NotInRepository as exc:
        return _refuse("not_git", str(exc))
    if classify(root, spec, task_id) is not ThreadState.NONE:
        return _refuse("thread_exists", f"{tid} already exists; resume it with `tempergraph resume {spec.name} "
                                        f"{task_id}` or start a new thread with another task id", tid=tid)
    try:
        settings = decided(settings, deciding=any(rst.is_widening(k) for k in settings.all_flags()),
                           words=("grant",))
        settled = settle_start(spec, settings, root)
    except SettingsRefused as exc:
        return _refuse_settings(exc, tid)
    optin.register_chosen(registry, spec, settled.resolved)  # EXI-B33: the operator's choice, for this run only
    rv = settled.run
    spec = settled.spec
    rep = preflight(spec, registry, enforce_tools=bool(rv["enforce_tools"]),
                    strict_permissions=bool(rv["strict_permissions"]), workdir=target)
    rep.warnings.extend(_observer_warnings(root, settings))  # EVT-B23: a missing observer warns, the run starts
    if not rep.ok:
        first = rep.refusals[0]
        return _refuse(first.code, f"{first.unit or spec.name}: {first.message}",
                       [f"{f.code}: {f.unit}: {f.message}" for f in rep.refusals], tid)
    spec = with_outcome(spec)
    try:
        plan = resolve_workspace(spec, target, rv["workspace"], task_id=task_id,
                                 prefix=str(rv["worktree.branch_prefix"]), base=str(rv.get("worktree.base") or "head"),
                                 root=str(rv.get("worktree.root") or "sibling"))
    except WorkspaceRefused as exc:
        return _refuse(exc.word, str(exc), tid=tid)
    judge_reach_findings(rep, registry, in_place=plan.mode == "in_place", audit=audit_executor_of(rv))  # GRD-B17: before anything is created
    if not rep.ok:
        first = rep.refusals[0]
        return _refuse(first.code, f"{first.unit or spec.name}: {first.message}",
                       [f"{f.code}: {f.unit}: {f.message}" for f in rep.refusals], tid)
    if settings.continues is not None and plan.mode != "worktree":  # CTN-B6: a continuation needs its own worktree
        return _refuse("continues_in_place", "a continuation needs its own worktree at the tip of the continued "
                                             "branch, and this start would run in place", tid=tid)
    if spec.input.kind == "file" and plan.base_ref not in ("head", "") and plan.main is not None:
        err = file_missing_at_base(plan.main, plan.base_commit, plan.base_ref, inputs.get("file", ""))
        if err:
            return _refuse("request_missing_at_base", err, tid=tid)
    if plan.main is None:  # WSP-B15 to WSP-B18: what needs git is refused before anything is created
        needs = needs_git(spec, settings)
        if needs:
            return _refuse("needs_git", f"outside a git repository this run cannot use {needs[0]}",
                           [f"needs_git: {n}" for n in needs], tid)
        guarded = any(u.gate is not None and u.gate.judge is not None for u in spec.units.values())
        if guarded and manifestmod.count_over(plan.path):
            return _refuse("workspace_too_large", f"{plan.path} holds more than {manifestmod.MAX_FILES} files; "
                           "outside git the guard cannot watch it for a read-only session", tid=tid)
    carry_remote = None
    if settings.carry:  # CAR-B5, CAR-B8, CAR-B11, CAR-B6: refused at start without a remote, before anything is created
        try:
            carry_remote = carrymod.remote_of(root.parent)
        except carrymod.CarryRefused as exc:
            return _refuse(exc.code, str(exc), tid=tid)
    if probe:  # DTR-B4: the lock is only read, the alias and the workspace are checked and nothing is claimed or made
        if is_held(lock_path(root, spec.name, task_id)):
            return _refuse("running", f"{tid} is running", tid=tid)
        if settings.alias:
            try:
                aliases.check(root, settings.alias, tid, lambda t: _live(root, spec, t))
            except (aliases.AliasTaken, aliases.AliasInvalid) as exc:
                return _refuse("alias", str(exc), tid=tid)
        try:
            refusal_of_prepare(plan, spec.worktree)
        except WorkspaceRefused as exc:
            return _refuse(exc.word, str(exc), tid=tid)
        return None
    ensure_state_root(root)
    lock = RunLock(lock_path(root, spec.name, task_id))
    try:
        lock.acquire()
    except LockHeld:
        return _refuse("running", f"{tid} is running", tid=tid)
    ended = False
    try:
        if settings.alias:
            try:
                aliases.claim(root, settings.alias, tid, lambda t: _live(root, spec, t))
            except (aliases.AliasTaken, aliases.AliasInvalid) as exc:
                return _refuse("alias", str(exc), tid=tid)
        try:
            rec = prepare_workspace(tid, plan, spec.worktree, root,
                                    read_include=bool(rv["worktree.read_worktreeinclude"]))
        except WorkspaceRefused as exc:
            return _refuse(exc.word, str(exc), tid=tid)
        if carry_remote:
            carrymod.set_marker(root, spec.name, task_id, on=True, remote=carry_remote, state="on")
        if plan.main is None:  # the thread's first manifest: what `changed_paths` is measured against
            with contextlib.suppress(OSError, manifestmod.TooManyFiles):
                write_json(run_dir(root, spec.name, task_id) / "manifest.json",
                           {"schema_version": 1, "files": {k: list(v) for k, v in manifestmod.scan(plan.path).items()}})
        RunLog(run_dir(root, spec.name, task_id) / "run.jsonl").write(
            "task", chars=sum(len(v) for v in inputs.values()), request=clip(scrub(inputs.get("request", "")), 200))
        file_digest = None
        if spec.input.kind == "file" and inputs.get("file"):  # CTN-B12: the request file's bytes at the start
            given = Path(inputs["file"])
            file_digest = continuation.request_file_digest(given if given.is_absolute() else target / given)
        initial = {"request": {"task_id": task_id, "inputs": dict(inputs)}, "workspace": rec.to_json(),
                   "run": {"meta": {"origin": settings.origin, "label": clip(scrub(settings.label or ""), 80) or None,
                                    **({"schedule": dict(settings.schedule)} if settings.schedule else {}),
                                    **({"continues": dict(settings.continues)} if settings.continues else {}),
                                    **({"request_file_digest": file_digest} if file_digest else {}),
                                    **({"dry_run": True} if settings.dry_run else {}),
                                    **({"suite_trial": True} if settings.suite_trial else {})},
                           "options": settled.snapshot_json()}}
        spec, kept = held_content.on_start(spec, children_of(spec), run_dir(root, spec.name, task_id))  # TPC-B1, TPC-B2
        with subworkflow.holding(kept):
            out = _drive(spec, task_id, root, registry, settings, rep.judges, initial, settled,
                         executors=rep.step_executors, workspace=rec.to_json())
        ended = True
        fetch = ([f"base_fetch: failed; the worktree starts from the local copy of {rec.base_branch}"]
                 if rec.base_fetch == "failed" else [])  # WTR-B21, WTR-B7
        out.warnings = out.warnings + list(plan.warnings) + fetch + [f"{w.code}: {w.message}" for w in rep.warnings]
        return _carry_exit(root, spec, task_id, settings, out)
    finally:
        lock.release()
        if ended:
            _short_record(root, spec, task_id)


def _short_record(root: Path, spec: WorkflowSpec, task_id: str) -> None:
    """LOS-B23: the thread's short record, the last file of a process's end. It is written once the run lock is
    released, so the status row it records is the thread's own state; a failure is one `engine_error` record at most
    and never changes the exit."""
    from tempergraph.durability.status import row
    from tempergraph.store import short_record
    from tempergraph.store.layout import lock_path

    log = run_dir(root, spec.name, task_id) / "run.jsonl"
    try:
        size = log.stat().st_size if log.exists() else 0
        if is_held(lock_path(root, spec.name, task_id)):  # a process took the thread after this one ended: its end writes
            return
        written = short_record.write(root, spec.name, task_id, row(root, spec, thread_id(spec.name, task_id)), size)
    except Exception:  # noqa: BLE001
        written = False
    if not written:
        with contextlib.suppress(Exception):
            RunLog(run_dir(root, spec.name, task_id) / "run.jsonl").write("engine_error", scope="short_record",
                                                                         error="write_failed")


def _carry_exit(root: Path, spec: WorkflowSpec, task_id: str, settings: RunSettings, out: RunOutcome) -> RunOutcome:
    """CAR-B8, CAR-B3: push the new state at a pause or an unfinished exit, delete the branch at the finish. The
    exit never changes (OVR-B4); what is left to do is a warning and the thread's carry record."""
    try:
        warn = carrymod.after_exit(root, root.parent, spec.name, task_id, exit_code=int(out.exit_code),
                                   workflow_version=_content_version(spec),
                                   machine=join_keys(root, settings)["machine"])
    except Exception as exc:  # noqa: BLE001
        warn = f"carry: failed ({type(exc).__name__})"
    if warn:
        out.warnings.append(warn)
    return out


def _live(root: Path, spec: WorkflowSpec, tid: str) -> bool:
    w, _, task = tid.partition("/")
    if w != spec.name:
        return is_held(lock_path(root, w, task))
    return classify(root, spec, task) not in (ThreadState.FINISHED, ThreadState.NONE)


def resume(spec: WorkflowSpec, task_id: str, target: Path, registry: Registry, *, decision: str | None = None,
           feedback: str | None = None, settings: RunSettings | None = None) -> RunOutcome:
    settings = settings or RunSettings()
    out = _resume(spec, task_id, target, registry, decision=decision, feedback=feedback, settings=settings)
    assert out is not None  # only a probe returns None
    return _reopening(out, spec, task_id, target, registry, settings)


def probe_resume(spec: WorkflowSpec, task_id: str, target: Path, registry: Registry, *, decision: str | None = None,
                 feedback: str | None = None, settings: RunSettings | None = None) -> RunOutcome | None:
    """The exit 2 refusal `resume` would give for the same call, or None; writes nothing (DTR-B4)."""
    return _resume(spec, task_id, target, registry, decision=decision, feedback=feedback,
                   settings=settings or RunSettings(), probe=True)


# BUD-B6: the stop reasons an automatic re-open answers (spent retries, a step timeout or an infra failure).
REOPEN_REASONS = frozenset({"budget", "infra"})
ENGINE_CALLER: Mapping[str, Any] = {"kind": "engine", "confidence": "attested", "decided_by": "engine",
                                    "relay": "none", "host": "engine", "host_session": None, "caller_app": None,
                                    "parent": None, "schedule": None, "trace_id": None, "evidence": []}


def _reopens(root: Path, tid: str) -> int:
    path = root / "ledger.jsonl"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return 0
    n = 0
    for ln in lines:
        with contextlib.suppress(ValueError):
            r = json.loads(ln)
            n += isinstance(r, dict) and r.get("kind") == "intervention" and r.get("thread_id") == tid \
                and r.get("cause") == "auto_reopen"
    return n


def _reopening(out: RunOutcome, spec: WorkflowSpec, task_id: str, target: Path, registry: Registry,
               settings: RunSettings) -> RunOutcome:
    """BUD-B6: re-open a stopped run at most `run.auto_reopen` times on the thread, as a retry given in advance.

    Never answers a pause, never undoes a person's stop or a cost cap drain.
    """
    warnings = list(out.warnings)
    while (out.exit_code is ExitCode.BUDGET_OR_INFRA and out.reason in REOPEN_REASONS and out.auto_reopen > 0):
        try:
            root = _root(target)
        except NotInRepository:
            break
        if _reopens(root, thread_id(spec.name, task_id)) >= out.auto_reopen:
            break
        engine = dataclasses.replace(settings, caller=dict(ENGINE_CALLER, call_id=uuid.uuid4().hex), relayed=False,
                                     flags={}, profiles=None, unset=(), reload_settings=False, ruling=False,
                                     ruling_for=(), revoke_rulings=(), accept_external=False, use_registered=False)
        nxt = _resume(spec, task_id, target, registry, decision="retry", feedback=None, settings=engine)
        assert nxt is not None
        if nxt.exit_code is ExitCode.USAGE:
            warnings.append(f"auto_reopen_refused: {nxt.reason}")
            break
        warnings.append(f"auto_reopen: {out.reason}")
        out = nxt
        warnings.extend(out.warnings)
    out.warnings = warnings
    return out


def _resume(spec: WorkflowSpec, task_id: str, target: Path, registry: Registry, *, decision: str | None,
            feedback: str | None, settings: RunSettings, probe: bool = False) -> RunOutcome | None:
    tid = thread_id(spec.name, task_id)
    try:
        root = _root(target)
    except NotInRepository as exc:
        return _refuse("not_git", str(exc))
    action, detail = enginefile.at_resume(root, spec.name, task_id, write=False)  # MIG-B12, MIG-B13, MIG-B14; the CLI dispatches
    if action != "move":
        return _refuse("engine_pinned", str(detail) if action == "refuse" else
                       f"{tid} resumes on engine {detail}, not this one", tid=tid)
    bad = _bad_breakpoint(spec, settings)
    if bad is not None:
        return bad
    state = classify(root, spec, task_id)
    if state in (ThreadState.NONE, ThreadState.RUNNING, ThreadState.FINISHED):
        hint = {"none": "no such thread", "running": "it is running",
                "finished": f"it finished; `tempergraph rerun {spec.name} {task_id}` starts a linked thread"}
        return _refuse(str(state), f"{tid}: {hint[str(state)]}", tid=tid)
    try:
        d = Decision.parse(decision) if decision else None
    except ValueError as exc:
        return _refuse("decision_invalid", str(exc), tid=tid)
    if feedback and len(feedback) > gatemod.FEEDBACK_LIMIT:
        return _refuse("feedback_too_long", f"feedback is {len(feedback)} characters; at most "
                                            f"{gatemod.FEEDBACK_LIMIT}", tid=tid)
    if settings.ruling and not feedback:
        return _refuse("ruling_without_text", "--ruling needs --feedback or --feedback-file", tid=tid)
    unknown = [u for u in settings.ruling_for if u not in spec.units]
    if unknown:
        return _refuse("ruling_for_unknown", f"--ruling-for names no unit {', '.join(unknown)}", tid=tid)
    if settings.escalate:
        if d is not None and d.word != "retry":
            return _refuse("decision_invalid", "--escalate goes with a retry, not another decision", tid=tid)
        d = Decision.parse("retry")
    human_payload: dict[str, Any] = {"feedback": feedback, "caller": dict(settings.caller),
                                     "escalate": settings.escalate, "operator_reason": settings.operator_reason,
                                     "ruling": {"applies_to": list(settings.ruling_for)} if settings.ruling else None,
                                     "revoke": list(settings.revoke_rulings)}
    declared = spec
    lock = RunLock(lock_path(root, spec.name, task_id))
    if probe:  # the lock is only read, never taken; nothing below writes
        if is_held(lock.path):
            return _refuse("running", f"{tid} is running", tid=tid)
    else:
        ensure_state_root(root)  # MIG-B9, MIG-B10, MIG-B5: a resume is a writing verb, so an older layout moves forward
        try:
            lock.acquire()
        except LockHeld:
            return _refuse("running", f"{tid} is running", tid=tid)
    holds = contextlib.ExitStack()
    ended = False
    try:
        folder = run_dir(root, spec.name, task_id)
        declared, kept, unheld = held_content.on_resume(declared, folder)  # TPC-B2, TPC-B5: the content the thread holds
        moves: dict[str, Path] = {}
        if settings.use_registered:  # TPC-B4: the registered content is tested as the thread's content; nothing is written yet
            try:
                declared, kept, unheld, moves = _stage_move(spec, declared, kept, unheld)
            except _MoveNotLoaded as exc:  # TPC-B8: nothing was written; the scratch folder is already gone
                return _refuse("package_not_loaded", exc.message, tid=tid)
            if moves:
                holds.callback(shutil.rmtree, next(iter(moves.values())).parent.parent, True)  # the scratch folder
        holds.enter_context(subworkflow.holding(kept))
        holds_content = (not settings.use_registered and held_content.content_dir(folder, spec.name).is_dir()
                         and spec.name not in {n for _, n in unheld})
        stale = None if probe else take_stop(root, spec.name, task_id, stale=True)
        saver = open_saver(enginefile.checkpoint_of(root, spec.name, task_id))
        try:
            cw = compile_workflow(with_outcome(declared), _Inert(), saver)
            snap = snapshot(cw, tid)
            values = snap.values
            kids = subrun.child_states(cw, tid)  # SWF-B2, SWF-B3: the state of a child this thread is inside of
        finally:
            saver.conn.close()
        was = enginefile.last(enginefile.read(root, spec.name, task_id))
        gone = _child_gone(declared, snap, kids, tid)  # SWF-B8: a child removed while the parent was paused inside it
        if gone is not None:
            return gone
        changed = _child_changed(declared, was, snap, kids, tid,  # SWF-B3: the change rules, applied to the child's units
                                 " or resume without `--use-registered`" if holds_content else "")
        if changed is not None:
            return changed
        if was.get("units") and was.get("workflow_version") != _content_version(declared):  # MIG-B15
            pending = [n.rsplit(".", 1)[0] for n, _ in snap.interrupts] or \
                [n.rsplit(".", 1)[0] for n in snap.next if n.rsplit(".", 1)[0] in was["units"]]
            if not pending:  # the unit it waits at is gone from the new graph
                at = last_record(run_dir(root, spec.name, task_id) / "run.jsonl", "pause")
                pending = [str(at["unit"])] if at and at.get("unit") else []
            broken = enginefile.breaks(was, with_outcome(declared), values, list(dict.fromkeys(pending)))
            if broken:
                return _refuse("workflow_changed", f"{tid} cannot resume on workflow version "
                               f"{_content_version(declared)}: {'; '.join(broken)}. Reinstall the version it ran "
                               f"on ({was.get('workflow_version')}) and resume, or start a new thread"
                               + (" or resume without `--use-registered`" if holds_content else ""), broken,
                               tid=tid)
        try:
            pause = last_record(run_dir(root, spec.name, task_id) / "run.jsonl", "pause")
            deciding = bool(d is not None or feedback or settings.ruling or settings.revoke_rulings
                            or any(rst.is_widening(k) for k in settings.all_flags()))
            settings = decided(settings, deciding=deciding, words=(d.word,) if d else ("grant",),
                               since=(pause or {}).get("ts"))
            human_payload["caller"] = dict(settings.caller)
            if settings.escalate:
                if not (pause or {}).get("escalation"):
                    return _refuse("no_escalation_offered", f"{tid} offers no escalation", tid=tid)
                if settings.caller and not provenance.may_widen(settings.caller):  # LAD-B6, PRV-B21, PRV-B22
                    return _refuse("escalate_needs_person",
                                   "--escalate is a person's choice: run it at a terminal, or relay it", tid=tid)
            fixed = [k for k in settings.all_flags() if k in FIXED_AT_START]
            if fixed:  # WTR-B15, WTR-B17: the record already names a path and a branch; only the cleanup may change
                raise SettingsRefused([Finding(code="fixed_at_start", unit=None, message=(
                    f"{fixed[0]} is fixed at the start of a thread; only run.worktree.cleanup changes at resume"))])
            settled = settle_resume(declared, settings, root, values)
        except SettingsRefused as exc:
            return _refuse_settings(exc, tid)
        optin.register_chosen(registry, declared, settled.resolved)  # EXI-B34: resolved again from the snapshot
        rv = settled.run
        rep = preflight(settled.spec, registry, enforce_tools=bool(rv["enforce_tools"]),
                        strict_permissions=bool(rv["strict_permissions"]), workdir=target)
        rep.warnings.extend(_observer_warnings(root, settings))
        if rep.ok:  # GRD-B17: the stored workspace record says whether the thread works in place (WSP-B9)
            judge_reach_findings(rep, registry, in_place=(values.get("workspace") or {}).get("mode") == "in_place",
                                 audit=audit_executor_of(rv))
        if not rep.ok:
            first = rep.refusals[0]
            registered_at = held_content.registered_root(spec)  # TPC-B8: a missing file is named in the registered folder
            own = first.unit in spec.units  # a child's unit lies in the child's folder, which this is not
            where = (f"{registered_at}: " if settings.use_registered and own and registered_at is not None
                     and first.code in ("text-ref", "template-unreadable", "skill-not-installed") else "")
            return _refuse(first.code, f"{first.unit or spec.name}: {where}{first.message}", tid=tid)
        spec = with_outcome(settled.spec)
        human_cap = int(rv["human_cap"])
        if d is not None and d.word == "rewind" and d.unit and not settings.accept_external:
            from tempergraph.run.rerun import cleared_units, external_effects

            effects = external_effects(spec, cleared_units(spec, d.unit, values), values)
            if effects:
                return _refuse("external_effects", f"rewind:{d.unit} clears units with external effects: "
                                                   f"{'; '.join(effects)}; pass --accept-external", effects, tid=tid)
        try:
            gatemod.check_rulings(values, feedback if settings.ruling else None, settings.revoke_rulings)
        except gatemod.DecisionRefused as exc:
            return _refuse("ruling_refused", str(exc), tid=tid)
        skip_bp: str | None = None
        row_decision: str | None = None
        if state is ThreadState.PAUSED and not snap.interrupts:  # an operator's breakpoint (FLX-B10)
            bp = breakpoint_at(root, spec.name, task_id) or {}
            unit = str(bp.get("unit") or "")
            if d is None or d.word not in ("proceed", "stop"):
                return _refuse("decision_missing" if d is None else "decision_refused",
                               f"{tid} is paused before {unit}; pass --decision proceed or stop", tid=tid)
            if probe and d.word == "stop":  # a stop is given no further refusal
                return None
            touch = (unit, "breakpoint", "")
            if not probe:
                with contextlib.suppress(OSError):
                    breakpoint_file(root, spec.name, task_id).unlink()
            if d.word == "stop":  # the segment ends; the thread stays unfinished and a resume continues it
                intervention(root, spec, task_id, touch, d, feedback, settings, settled)
                stop_log = RunLog(run_dir(root, spec.name, task_id) / "run.jsonl")
                stop_log.write("human", unit=unit, decision="stop", caller=dict(settings.caller), feedback=False,
                               operator_reason=settings.operator_reason)
                write_json(exit_file(root, spec.name, task_id), {"schema_version": 1,
                                                                  "exit_code": int(ExitCode.STOPPED),
                                                                  "reason": "person"})
                after = _record_stop(root, spec, task_id, stop_log, values, registry, settings, settled,
                                     rep.judges)  # SIL-B27
                ended = True
                return RunOutcome(exit_code=ExitCode.STOPPED, reason="person", thread_id=tid, loop_after=after,
                                  message=f"{tid} stopped before {unit}; resume continues it")
            first_input, before, skip_bp = None, None, unit
        elif state is ThreadState.PAUSED:
            gates: dict[str, dict[str, Any]] = {n.rsplit(".", 1)[0]: (p if isinstance(p, dict) else {})
                                                for n, p in snap.interrupts}
            if len(gates) > 1 and settings.unit is None:  # HUM-B3: each gate is answered by unit
                from tempergraph.improve.pause_facts import OPERATOR_REASONS

                lines = [f"{u}: tempergraph resume {spec.name} {task_id} --unit {u} --decision "
                         f"<{'|'.join(p.get('decisions') or [])}> --reason <{'|'.join(OPERATOR_REASONS)}>"
                         for u, p in gates.items()]
                return _refuse("unit_missing", f"{tid} has {len(gates)} pending gates; name one with --unit",
                               lines, tid=tid)
            if settings.unit is not None and settings.unit not in gates:
                return _refuse("unit_unknown", f"{tid} is not paused at {settings.unit}", tid=tid)
            unit = settings.unit or next(iter(gates))
            pause = gates[unit]
            dspec, dunit, dvalues = spec, unit, values  # what the decision is checked against: the child's, inside a child
            if unit not in spec.units and pause.get("slot") == unit:  # MAP-B6: one item of a concurrent map, by its slot
                from tempergraph.run import mapping

                dunit, dvalues = str(pause["unit"]), mapping.item_view(values, str(pause["unit"]), str(pause["item"]))
            elif "/" in unit:  # SWF-B2: a child's pause is answered as any pause, against the child's gate and state
                found = subrun.locate(spec, unit, settled.snapshot_json())
                held = _child_values(kids, unit)
                if found is None or held is None:
                    return _refuse("child_unreadable", f"{tid}: the pause at {unit} belongs to a child that cannot be "
                                                       "read", tid=tid)
                (dspec, dunit), dvalues = found, held
            kind = str(pause.get("kind") or "escalation")
            touch = (unit, kind, str(pause.get("reason") or ""))
            by = str(settings.caller.get("decided_by") or settings.caller.get("kind") or "")
            if (by == "agent" and not settings.operator_reason and not settings.apply_deadline
                    and (d is not None or settings.answers)):  # CLI-B30, HUM-B20: an agent says why, before any change
                from tempergraph.improve.pause_facts import OPERATOR_REASONS

                return _refuse("reason_missing", f"{tid}: an agent's decision at a pause needs --reason "
                                                 f"<{'|'.join(OPERATOR_REASONS)}>", tid=tid)
            extra: dict[str, Any] = {}
            if settings.apply_deadline:  # FLX-B8
                if d is not None or settings.answers:
                    return _refuse("decision_refused", "--apply-deadline goes with no decision", tid=tid)
                if settings.caller.get("kind") == "orchestrator":
                    return _refuse("deadline_needs_person", "an orchestration supervisor never applies a deadline",
                                   tid=tid)
                due = str(pause.get("deadline_at") or "")
                if not due or datetime.fromisoformat(due) > datetime.now(datetime.fromisoformat(due).tzinfo):
                    return _refuse("deadline_not_passed", f"{tid} has no overdue pause at {unit}"
                                   + (f"; its deadline is {due}" if due else ""), tid=tid)
                row_decision = "deadline"
                d = Decision(word="proceed")  # only for the intervention row's shape; the node applies the deadline
                if (not probe and kind == "input"
                        and (flow.deadline_of(spec, unit) or (0, ""))[1] == "defaults"):  # ASK-B10; it writes, so not in a probe
                    got = _deadline_answers(spec, task_id, root, unit, values, settings)
                    if isinstance(got, RunOutcome):  # the check refused the defaults: the ask stays open
                        intervention(root, spec, task_id, touch, d, feedback, settings, settled, decision="deadline")
                        got.thread_id = tid
                        return got
                    extra = got
                first_input = resume_input({"decision": "deadline", **human_payload, **extra})
            elif kind == "input":
                got = _answers_step(dspec, task_id, root, dunit, dvalues, d, settings, probe=probe)
                if probe and isinstance(got, RunOutcome):  # a refusal is given; still asking (exit 3) is accepted
                    return None if got.exit_code is ExitCode.PAUSED else got
                if isinstance(got, RunOutcome):
                    if got.exit_code is ExitCode.PAUSED:  # accepted, still asking: the graph does not move
                        intervention(root, spec, task_id, touch, Decision(word="answer", name="", value=""),
                                     feedback, settings, settled)
                    got.thread_id = tid
                    return got
                extra = got
                d = d or Decision(word="proceed")
            elif settings.answers and dspec.units[dunit].kind == "council":  # CNL-B13: `answer:decision=<option>`
                if d is not None and d.word != "proceed":
                    return _refuse("decision_refused", "a council's pause takes answer:decision=<option> alone", tid=tid)
                try:
                    extra = {"council_decision": gatemod.check_council_answer(dspec, dunit, dvalues, settings.answers)}
                except gatemod.DecisionRefused as exc:
                    return _refuse("decision_refused", str(exc), tid=tid)
                d = Decision(word="proceed")
            elif (d is None and str(pause.get("reason") or "") == "usage_limit" and kind == "escalation"
                  and not feedback and not settings.answers and not settings.revoke_rulings):
                # DUR-B12: a plain resume reruns the session the usage limit ended; no check against the reset instant
                row_decision = ""
                d = Decision(word="proceed")  # only for the intervention row's shape; the human node reruns the session
                limit_in = {"decision": "usage_limit", **human_payload}
                if len(gates) == 1:
                    first_input = resume_input(limit_in)
                else:
                    def first_input(cw2: Any, payload_in: dict[str, Any] = limit_in, unit: str = unit) -> Any:
                        ids = snapshot(cw2, tid).interrupt_ids
                        return resume_input({i: payload_in for i, u in ids.items() if u == unit})
            elif d is None:
                return _refuse("decision_missing", f"{tid} is paused at {', '.join(gates)}; pass --decision",
                               tid=tid)
            if row_decision is None:
                try:
                    gatemod.check_decision(dspec, dunit, dvalues, d, human_cap=human_cap,
                                           command_killed_cap=int(rv["command_killed_retries"]))
                except gatemod.DecisionRefused as exc:
                    return _refuse("decision_refused", str(exc), tid=tid)
                payload_in = {"decision": str(d), **human_payload, **extra}
                if len(gates) == 1:
                    first_input = resume_input(payload_in)
                else:
                    def first_input(cw2: Any, payload_in: dict[str, Any] = payload_in, unit: str = unit) -> Any:
                        ids = snapshot(cw2, tid).interrupt_ids
                        return resume_input({i: payload_in for i, u in ids.items() if u == unit})
            before = None
        elif state is ThreadState.UNFINISHED:
            if d is not None and d.word != "rewind":
                return _refuse("decision_refused", "an unfinished thread accepts only `rewind:<unit>`", tid=tid)
            first_input, before = None, None
            touch = None
            if d is not None:
                unit = _last_unit(values)
                before = _human_update(spec, unit, values, d, human_payload)
                touch = (unit, "unfinished", "rewind")
            elif feedback or settings.revoke_rulings:  # RRN-B4: the pending unit's next attempt and its judge
                waiting = next((n.rsplit(".", 1)[0] for n in snap.next if n.endswith(".step")), _last_unit(values))
                before = _pending_update(spec, waiting, values, human_payload)
        else:  # stopped
            stop_at = (values.get("run") or {}).get("stopped") or {}
            unit = str(stop_at.get("unit") or _last_unit(values))
            if d is None or d.word not in ("retry", "back", "rewind"):
                return _refuse("decision_refused", "a stopped thread re-opens with retry, back:<unit> or rewind:<unit>; "
                               f"it stopped at {unit} ({stop_at.get('reason') or 'stopped'})", tid=tid)
            try:
                gatemod.check_decision(spec, unit, values, d, human_cap=human_cap,
                                       command_killed_cap=int(rv["command_killed_retries"]))
            except gatemod.DecisionRefused as exc:
                return _refuse("decision_refused", str(exc), tid=tid)
            first_input, before = None, _human_update(spec, unit, values, d, human_payload)
            reason = str(((values.get("run") or {}).get("stopped") or {}).get("reason") or "")
            touch = (unit, "stopped", reason)
        carry_warnings: list[str] = []
        carry_new = bool(settings.carry) and not carrymod.is_on(root, spec.name, task_id)
        if carry_new:
            try:
                remote = carrymod.remote_of(root.parent)  # the refusal; the marker is written only outside a probe
                if not probe:
                    carrymod.set_marker(root, spec.name, task_id, on=True, remote=remote, state="on")
            except carrymod.CarryRefused as exc:
                return _refuse(exc.code, str(exc), tid=tid)
        ws = values.get("workspace") or {}
        if carrymod.is_on(root, spec.name, task_id) or (probe and carry_new):  # CAR-B9, CAR-B4: the lease
            try:
                carry_warnings = carrymod.before_resume(
                    root, root.parent, spec.name, task_id, workflow_version=_content_version(declared),
                    machine=join_keys(root, settings)["machine"], probe=probe)
            except carrymod.CarryRefused as exc:
                return _refuse(exc.code, str(exc), tid=tid)
            if not probe:
                ws = carrymod.relocate(root, root.parent, spec.name, task_id, ws) if ws else ws
        if ws:
            try:
                rec = attach_workspace(WorkspaceRecord.from_json(ws), tid, spec.worktree, root, probe=True) if probe \
                    else attach_workspace(WorkspaceRecord.from_json(ws), tid, spec.worktree, root,
                                          marked=take_pause_mark(pause_mark_file(root, spec.name, task_id)))
            except WorkspaceRefused as exc:
                return _refuse(exc.word, str(exc), tid=tid)
            ws_update = rec.to_json()
        else:
            ws_update = None
        if probe:  # every refusal is behind us; nothing was written
            return None
        if moves:  # TPC-B4: every refusal has passed; the held folders take the staged copies
            spec, moved = _commit_move(spec, folder, moves)
            holds.enter_context(subworkflow.holding({**kept, **moved}))
            kept = {**kept, **moved}
        spec, more = held_content.hold_missing(spec, folder, unheld)  # TPC-B5: the content the thread did not hold
        if more:
            holds.enter_context(subworkflow.holding({**kept, **more}))
        prior = before
        if touch is not None and d is not None:
            intervention(root, spec, task_id, touch, d, feedback, settings, settled, decision=row_decision)

        def before_all(cw2: Any) -> None:
            cfg = cw2.config(tid)
            for update in ({"run": {"options": settled.snapshot_json()}},
                           *([{"workspace": ws_update}] if ws_update is not None else [])):
                if not update_values(cw2, cfg, update):  # several nodes pending: the first to run carries it
                    cw2.engine.defer(update)
            if prior is not None:
                prior(cw2)

        out = _drive(spec, task_id, root, registry, settings, rep.judges, first_input, settled, before=before_all,
                     executors=rep.step_executors, workspace=ws_update, skip_breakpoint=skip_bp, ruling_records=_ruling_records(spec, values, d, touch, settings,
                                                                                  feedback, snap.next))
        ended = not probe
        if stale is not None:
            out.warnings.append("stale_stop_request_removed")
        out.warnings.extend(carry_warnings)
        return _carry_exit(root, spec, task_id, settings, out)
    finally:
        holds.close()
        lock.release()
        if ended:
            _short_record(root, spec, task_id)


class _MoveNotLoaded(Exception):
    """The registered package of a move does not load; `message` names its registered folder, never the scratch copy."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def _stage_move(spec: WorkflowSpec, declared: WorkflowSpec, kept: dict[str, Path], unheld: list[tuple[Path, str]],
                ) -> tuple[WorkflowSpec, dict[str, Path], list[tuple[Path, str]], dict[str, Path]]:
    """TPC-B4: copy the registered content of the workflow and of each child it runs to a scratch folder and load the
    workflow from the copy, so the migration tests (MIG-B15, SWF-B3) run on it. Writes nothing in the thread's folders.
    Returns the spec to test, the child folders to read, the contents still to be held as they were, and the staged
    folder of each name."""
    scratch = Path(tempfile.mkdtemp(prefix="tempergraph-move-"))
    moves: dict[str, Path] = {}
    try:
        root = held_content.registered_root(spec)
        if root is not None:
            moves[spec.name] = held_content.stage(root, scratch)
            try:
                declared = load_package(moves[spec.name]).spec
            except PackageNotLoaded as exc:  # TPC-B8: the reason is the registered package's, in its folder's name
                why = "; ".join([str(exc), *(f.message for f in exc.findings)])
                for staged in {str(moves[spec.name]), str(moves[spec.name].resolve()), str(scratch), str(scratch.resolve())}:
                    why = why.replace(staged, str(root))
                raise _MoveNotLoaded(scrub(f"{spec.name}: {root}: the registered package does not load: {why}"
                                           f"; the thread keeps the content it holds")) from exc

        def walk(parent: WorkflowSpec, depth: int) -> None:
            if depth > subworkflow.MAX_DEPTH:
                return
            for unit in subworkflow.units_of(parent):
                rec = parent.units[unit].subworkflow
                assert rec is not None
                if rec.workflow in moves:
                    continue
                got = subworkflow.read_child(rec.workflow)  # the registry's entry, never a held folder
                child_root = held_content.registered_root(got.spec) if isinstance(got, subworkflow.Child) else None
                if not isinstance(got, subworkflow.Child) or got.builtin or child_root is None:
                    continue
                moves[rec.workflow] = held_content.stage(child_root, scratch)
                walk(got.spec, depth + 1)

        with subworkflow.holding({}):
            walk(declared, 0)
    except BaseException:
        shutil.rmtree(scratch, ignore_errors=True)
        raise
    if not moves:
        shutil.rmtree(scratch, ignore_errors=True)
    children = {n: p for n, p in moves.items() if n != spec.name}
    return declared, {**kept, **children}, [(r, n) for r, n in unheld if n not in moves], moves


def _commit_move(spec: WorkflowSpec, folder: Path, moves: Mapping[str, Path]) -> tuple[WorkflowSpec, dict[str, Path]]:
    """TPC-B4: swap each held folder for its staged copy when the versions differ (or none was held), and point the
    spec at the held folder of the workflow. Returns the spec to run and the held folder of each child."""
    paths: dict[str, Path] = {}
    for name, staged in moves.items():
        try:
            now = held_content.load_held(folder, name)
        except PackageNotLoaded:
            now = None
        if now is None or now.workflow_version != load_package(staged).workflow_version:
            held_content.replace(folder, name, staged)
        if name == spec.name:
            loaded = held_content.load_held(folder, name)
            assert loaded is not None
            spec = dataclasses.replace(spec, package_root=loaded.spec.package_root)
        else:
            paths[name] = held_content.content_dir(folder, name).resolve()
    return spec, paths


def _inside(spec: WorkflowSpec, snap: Any, kids: Mapping[str, Any]) -> list[str]:
    """The sub-workflow units a thread is inside of: paused at a gate of their child (`<unit>/<child unit>`), or waiting at
    their step with the child's state kept."""
    out = [n.split("/", 1)[0] for n, _ in snap.interrupts if "/" in n]
    out += [n.rsplit(".", 1)[0] for n in snap.next if n.endswith(".step") and kids
            and n.rsplit(".", 1)[0] in subworkflow.units_of(spec)]
    return list(dict.fromkeys(out))


def _child_values(kids: Mapping[str, Mapping[str, Any]], path: str) -> dict[str, Any] | None:
    """The kept state of the child a pause at `path` (`<unit>/<child unit>`) is in."""
    for values in kids.values():
        if any(isinstance(p, Mapping) and p.get("unit") == path for p in (values.get("pause") or {}).values()):
            return dict(values)
    return None


def _child_gone(spec: WorkflowSpec, snap: Any, kids: Mapping[str, Any], tid: str) -> RunOutcome | None:
    """SWF-B8: a resume whose child was removed while the parent was paused inside it is refused with exit 2 naming the
    child; `workflows register` restores it."""
    for unit in _inside(spec, snap, kids):
        rec = spec.units[unit].subworkflow if unit in spec.units else None
        if rec is not None and not isinstance(subworkflow.read_child(rec.workflow), subworkflow.Child):
            return _refuse("child_removed", f"{tid} is paused inside the child {rec.workflow!r} (unit {unit!r}), which is "
                                            f"no longer registered; run `tempergraph workflows register` for {rec.workflow!r} "
                                            "to restore it, then resume", tid=tid)
    return None


def _child_changed(spec: WorkflowSpec, was: Mapping[str, Any], snap: Any, kids: Mapping[str, Any], tid: str,
                   hint: str = "") -> RunOutcome | None:
    """SWF-B3: the change-under-a-thread rules (MIG-B15) applied, per child, to the units of a child whose version
    changed while the parent was paused inside it."""
    options = ((snap.values.get("run") or {}).get("options") or {})
    for unit in _inside(spec, snap, kids):
        rec = spec.units[unit].subworkflow if unit in spec.units else None
        held = (was.get("children") or {}).get(unit) or {}
        got = subworkflow.read_child(rec.workflow) if rec is not None else None
        if not isinstance(got, subworkflow.Child) or not held.get("units"):
            continue
        if held.get("workflow_version") == _content_version(got.spec):
            continue
        cspec, _ = subrun.applied(spec, got, subrun.child_options(unit, options))
        pending = [n.split("/", 1)[1].rsplit(".", 1)[0] for n, _ in snap.interrupts if n.startswith(f"{unit}/")]
        cvalues = next((dict(v) for v in kids.values()), {})
        broken = enginefile.breaks(held, cspec, cvalues, pending)
        if broken:
            return _refuse("workflow_changed", f"{tid} cannot resume: the child {rec.workflow if rec else unit!r} changed "
                           f"to {_content_version(got.spec)}: {'; '.join(broken)}. Reinstall the version it ran on "
                           f"({held.get('workflow_version')}) and resume, or start a new thread{hint}", broken, tid=tid)
    return None


RESCUE_PAUSES = frozenset({"escalation", "budget", "tool_access"})


def touches(pause_kind: str, stop_reason: str, d: Decision) -> list[dict[str, str]]:
    """SUP-B9 touch classes of one accepted resume."""
    out: list[dict[str, str]] = []
    if pause_kind == "approval":
        out.append({"class": "designed", "action": "approve"})
    elif pause_kind == "input" and d.word != "stop":
        out.append({"class": "designed", "action": "answer"})
    elif pause_kind == "event_wait" and d.word != "stop":
        out.append({"class": "designed", "action": "event"})
    elif pause_kind == "breakpoint" and d.word != "stop":
        out.append({"class": "steer", "action": "breakpoint"})
    elif pause_kind in RESCUE_PAUSES or pause_kind == "stopped" and stop_reason in ("budget", "infra"):
        out.append({"class": "rescue", "action": "decide"})
    if d.word == "rewind":
        out.append({"class": "steer", "action": "rewind"})
    elif d.word == "stop":
        out.append({"class": "steer", "action": "stop"})
    elif pause_kind == "stopped" and stop_reason not in ("budget", "infra") and not out:
        out.append({"class": "steer", "action": "decide"})
    return out


def _answers_step(spec: WorkflowSpec, task_id: str, root: Path, unit: str, values: Mapping[str, Any],
                  d: Decision | None, settings: RunSettings, probe: bool = False) -> dict[str, Any] | RunOutcome:
    """ASK-B8: validate and keep this resume's answers. Returns the human node's extra payload when the set
    is complete and the check passes, else the outcome of this call: a refusal, or `still asking` (exit 3).
    With `probe` it returns only a refusal, or an empty payload, and writes nothing."""
    from tempergraph.improve.pause_facts import OPERATOR_REASONS
    from tempergraph.run import asking

    tid = thread_id(spec.name, task_id)
    u = spec.units[unit]
    assert u.ask is not None
    if d is not None and d.word == "stop":
        return {}
    if d is not None and d.word != "proceed":
        return _refuse("decision_refused", "an ask accepts answer:<name>=<value>, proceed and stop", tid=tid)
    if d is None and not settings.answers:
        return _refuse("decision_missing", f"{tid} is asking at {unit}; pass --decision answer:<name>=<value>",
                       tid=tid)
    qs = [asking.of_json(q) for q in ((values.get("attempts") or {}).get(unit) or {}).get("questions") or []]
    ws = values.get("workspace") or {}
    workdir = Path(str(ws.get("path"))) if ws.get("path") else root.parent
    try:
        new = asking.accept(qs, settings.answers, workdir)
    except asking.AnswerRefused as exc:
        return _refuse("answer_refused", str(exc), tid=tid)
    path = asking.answers_path(run_dir(root, spec.name, task_id), unit)
    merged = {**asking.load(path), **new}
    if d is not None and asking.unanswered(qs, merged, defaults=True):  # `proceed` needs the set complete
        return _refuse("answers_missing", f"{unit} still needs "
                       f"{', '.join(asking.unanswered(qs, merged, defaults=True))}", tid=tid)
    missing = asking.unanswered(qs, merged, defaults=False) if d is None else []
    final = asking.complete(qs, merged)
    problems = [] if missing else asking.check_problems(u.ask, final)
    if probe:  # every refusal of the step is behind us; the rest writes the answers and the ledger
        if missing or problems:  # still asking: exit 3, not a refusal
            return RunOutcome(exit_code=ExitCode.PAUSED, reason="input", message=f"{tid}: still asking at {unit}")
        return {}
    log = RunLog(run_dir(root, spec.name, task_id) / "run.jsonl")
    log.write("answers", unit=unit, answered=sorted(new), missing=missing, check_passed=not problems and not missing,
              caller=dict(settings.caller))
    if missing or problems:
        asking.store(path, unit, merged, done=False)
        payload = {"kind": "input", "unit": unit, "questions": asking.shown(qs, merged), "missing": missing,
                   "check_problems": problems,
                   "resume": f"tempergraph resume {spec.name} {task_id} --decision answer:<name>=<value> "
                             f"--reason <{'|'.join(OPERATOR_REASONS)}>"}
        why = f"still needs {', '.join(missing)}" if missing else f"the answers check: {'; '.join(problems)}"
        return RunOutcome(exit_code=ExitCode.PAUSED, reason="input", payload=payload,
                          message=f"{tid}: answers kept; {unit} {why}")
    asking.store(path, unit, final, done=True)
    return {"answers": final, "answers_path": str(path)}


def _deadline_answers(spec: WorkflowSpec, task_id: str, root: Path, unit: str, values: Mapping[str, Any],
                      settings: RunSettings) -> dict[str, Any] | RunOutcome:
    """ASK-B10, ASK-B11: complete an overdue ask from its defaults and run the author's check as for a person's
    answers. A pass returns the human node's extra payload; a refusal keeps only the given answers (exit 3)."""
    from tempergraph.improve.pause_facts import OPERATOR_REASONS
    from tempergraph.run import asking

    tid = thread_id(spec.name, task_id)
    u = spec.units[unit]
    assert u.ask is not None
    qs = [asking.of_json(q) for q in ((values.get("attempts") or {}).get(unit) or {}).get("questions") or []]
    path = asking.answers_path(run_dir(root, spec.name, task_id), unit)
    given = asking.load(path)
    took = asking.defaulted(qs, given)
    final = asking.complete(qs, given)
    problems = asking.check_problems(u.ask, final)
    RunLog(run_dir(root, spec.name, task_id) / "run.jsonl").write(
        "answers", unit=unit, answered=[], missing=[], check_passed=not problems, caller=dict(settings.caller))
    if problems:
        asking.store(path, unit, given, done=False)
        payload = {"kind": "input", "unit": unit, "questions": asking.shown(qs, given), "missing": [],
                   "check_problems": problems,
                   "resume": f"tempergraph resume {spec.name} {task_id} --decision answer:<name>=<value> "
                             f"--reason <{'|'.join(OPERATOR_REASONS)}>"}
        return RunOutcome(exit_code=ExitCode.PAUSED, reason="input", payload=payload,
                          message=f"{tid}: the deadline's defaults were refused; {unit} the answers check: "
                                  f"{'; '.join(problems)}")
    asking.store(path, unit, final, done=True, defaulted=took)
    return {"answers": final, "answers_path": str(path)}


def intervention(root: Path, spec: WorkflowSpec, task_id: str, touch: tuple[str, str, str], d: Decision,
                 feedback: str | None, settings: RunSettings, settled: Settled | None = None, *,
                 decision: str | None = None) -> dict[str, Any]:
    """HUM-B6: one metadata-only ledger row per accepted resume, appended before the graph runs."""
    unit, kind, reason = touch
    owner, _, inner = unit.rpartition("/")  # a child's pause reads `<unit>/<child unit>` (SWF-B2)
    pause = last_record(run_dir(root, spec.name, task_id) / "run.jsonl", "pause", unit=inner,
                        **({"child": owner} if owner else {}))
    wait_s = None
    engine = settings.caller.get("kind") == "engine"  # an automatic re-open waits on no one (SUP-B9)
    if pause and pause.get("ts") and not engine:
        with contextlib.suppress(ValueError, TypeError):
            wait_s = round((datetime.now(datetime.fromisoformat(pause["ts"]).tzinfo)
                            - datetime.fromisoformat(pause["ts"])).total_seconds(), 1)
    row = {"kind": "intervention", "id": uuid.uuid4().hex, "thread_id": thread_id(spec.name, task_id),
           "workflow": spec.name, "workflow_version": _content_version(spec), **join_keys(root, settings), "unit": unit, "caller": dict(settings.caller),
           "touches": [{"class": "engine", "action": "reopen"}] if engine
           else [{"class": "designed", "action": "deadline"}] if decision == "deadline"
           else touches(kind, reason if kind == "stopped" else "", d), "pause_kind": kind,
           "decision": decision if decision is not None else d.word + (f":{d.unit}" if d.unit else ""), "wait_s": wait_s, "feedback": bool(feedback) and not settings.ruling,
           "ruling": settings.ruling, "settings_changed": list(settled.changed) if settled else [],
           "grants": [{k: v for k, v in g.items() if k != "key"} for g in (settled.grant_changes() if settled else [])],
           "cause": "auto_reopen" if engine else reason or kind}
    if settings.operator_reason:
        row["operator_reason"] = settings.operator_reason
    if decision is None and not engine:  # HUM-B19: a decision at a pause holds what it answered
        item = pause.get("item") if pause and kind != "breakpoint" else None
        row["item"] = str(item) if item else "none"
        row["answered"] = _answered(run_dir(root, spec.name, task_id) / "run.jsonl", owner, inner, item,
                                    lookup=kind != "breakpoint")
    Ledger(path=root / "ledger.jsonl").append(row)
    return row


ANSWERED_FACTS = ("check", "failed", "environmental", "blockers", "gap", "guard", "claim")


def _answered(log: Path, child: str, unit: str, item: Any, *, lookup: bool = True) -> dict[str, Any]:
    """HUM-B19: the last `check` and `judgement` records of the unit, child and item after the unit's last
    `unit_entered`, as ids, enums, booleans and numbers; `not recorded` for each fact the log does not hold."""
    out: dict[str, Any] = {k: "not recorded" for k in ANSWERED_FACTS}
    if not lookup:
        return out
    from tempergraph.run.events import records as log_records

    def mine(r: Mapping[str, Any]) -> bool:
        return r.get("unit") == unit and (r.get("child") or "") == child

    recs = [r for r in log_records(log) if mine(r)]
    entered = [i for i, r in enumerate(recs) if r.get("kind") == "unit_entered"]
    visit = recs[entered[-1] + 1:] if entered else recs
    same = [r for r in visit if (r.get("item") or None) == (item or None)]
    check = next((r for r in reversed(same) if r.get("kind") == "check"), None)
    judged = next((r for r in reversed(same) if r.get("kind") == "judgement"), None)
    if check is not None:
        out["check"] = str(check.get("result") or "not recorded")
        if isinstance(check.get("failed"), list):
            out["failed"] = [str(x) for x in check["failed"]]
        if isinstance(check.get("environmental"), bool):
            out["environmental"] = check["environmental"]
    if judged is not None:
        if isinstance(judged.get("blockers"), list):
            out["blockers"] = [str(x) for x in judged["blockers"]]
        if isinstance(judged.get("gap"), bool):
            out["gap"] = judged["gap"]
        if judged.get("guard") is not None:
            out["guard"] = str(judged["guard"])
        out["claim"] = str(judged.get("claim") or "none")
    return out


def _last_unit(values: Mapping[str, Any]) -> str:
    units = ((values.get("run") or {}).get("path") or {}).get("units") or []
    return str(units[-1]) if units else ""


def _ruling_records(spec: WorkflowSpec, values: Mapping[str, Any], d: Decision | None,
                    touch: tuple[str, str, str] | None, settings: RunSettings, feedback: str | None,
                    pending: Sequence[str]) -> list[dict[str, Any]]:
    """EVT `ruling`: given and revoked rulings of this resume, ids and lengths only, never the text."""
    out: list[dict[str, Any]] = [{"id": rid, "action": "revoked", "by": dict(settings.caller)}
                                 for rid in settings.revoke_rulings]
    if settings.ruling and feedback:
        if d is not None and touch is not None:
            at = gatemod.decision_target(spec, touch[0], d)
        else:
            at = next((n.rsplit(".", 1)[0] for n in pending if n.endswith(".step")), _last_unit(values))
        out.append({"id": f"r{len(values.get('rulings') or {}) + 1}", "action": "given", "given_at": at,
                    "applies_to": list(settings.ruling_for), "by": dict(settings.caller), "chars": len(feedback)})
    return out


def _pending_update(spec: WorkflowSpec, unit: str, values: Mapping[str, Any], payload: Mapping[str, Any]
                    ) -> Callable[[Any], None]:
    """Feedback, a ruling or a revocation on an unfinished thread, with no decision (RRN-B14, RRN-B15, RRN-B4)."""

    def apply(cw: Any) -> None:
        w: dict[str, Any] = {}
        rulings = gatemod.ruling_writes(values, payload, unit)
        if rulings:
            w["rulings"] = rulings
        if payload.get("feedback") and not payload.get("ruling"):
            w["feedback"] = {unit: {"text": payload["feedback"], "as": "feedback"}}
        if w:
            cw.graph.update_state(cw.config(thread_id(spec.name, str((values.get("request") or {}).get("task_id")))),
                                  w)

    return apply


def _human_update(spec: WorkflowSpec, unit: str, values: Mapping[str, Any], d: Decision,
                  payload: Mapping[str, Any]) -> Callable[[Any], None]:
    """Re-open a stopped thread, or rewind an unfinished one, through the human node's own update."""

    def apply(cw: Any) -> None:
        w = gatemod.apply_decision(spec, unit, values, {"decision": str(d), **payload})
        w.setdefault("run", {})["stopped"] = None
        cw.graph.update_state(cw.config(f"{spec.name}/{values.get('request', {}).get('task_id', '')}"), w,
                              as_node=flow.node_names(unit)[3])

    return apply


class _Inert:
    def _never(self, *_: Any) -> dict[str, Any]:
        raise RuntimeError("inert")

    step = judge = gate = human = _never

    def finalizer(self, state: Any) -> dict[str, Any]:
        return self._never(state)


def read_exit(state_root: Path, workflow: str, task_id: str) -> dict[str, Any] | None:
    p = exit_file(state_root, workflow, task_id)
    with contextlib.suppress(OSError, ValueError):
        return read_json(p, "status") if p.exists() else None
    return None
