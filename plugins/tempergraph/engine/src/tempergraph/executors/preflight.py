"""Refuse before spend (EXI-B1, EXI-B26, EXI-B27, OVR-B17).

Runs with no model call. Validation already refuses unknown executors, unbound tier aliases, unmapped
tools and unsupported options against the registered capability sets; the preflight adds what needs the
registry and the machine: each executor's probe, executor-qualified aliases against the binding table,
judge executor selection (EXI-B24), tool enforcement (EXI-B12) and deferred judge MCP views.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from tempergraph import executor_compat
from tempergraph.contracts import Deferred, JudgeSpec, ProbeReport, UnitSpec, WorkflowSpec
from tempergraph.executors.registry import NoJudgeExecutor, Registry, UnknownExecutor
from tempergraph.model.validate import Finding, validate


@dataclass(kw_only=True)
class PreflightReport:
    refusals: list[Finding] = field(default_factory=list)
    warnings: list[Finding] = field(default_factory=list)
    authoring_warnings: list[Finding] = field(default_factory=list)
    judges: dict[str, str] = field(default_factory=dict)  # unit -> judge executor
    step_executors: dict[str, str] = field(default_factory=dict)
    probes: dict[str, ProbeReport] = field(default_factory=dict)
    deferred: dict[str, list[Deferred]] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.refusals

    def first(self) -> Finding | None:
        return self.refusals[0] if self.refusals else None


def observer_warnings(missing: Sequence[str]) -> list[Finding]:
    """EVT-B23: an observer the operator config names that is not installed is a warning, never a refusal."""
    return [Finding("observer-missing", None,
                    f"observer {name!r} is named in the operator config but not installed under the "
                    "`tempergraph.observers` entry-point group; the run starts without it", "warning")
            for name in missing]


def audit_executor_of(values: Mapping[str, object]) -> str | None:
    """GRD-B17: the executor a run's audit judge is set to when the run audits at all, from the run's settings."""
    try:
        audits = float(values.get("audit_rate") or 0.0) > 0  # type: ignore[arg-type]
    except (TypeError, ValueError):
        audits = False
    return str(values.get("audit_executor") or "") or None if audits else None


def judge_reach_findings(rep: PreflightReport, registry: Registry, *, in_place: bool,
                         audit: str | None = None) -> None:
    """GRD-B17, SSN-B18: once the working folder is known, a run in place whose gate's judge executor, or whose audit
    judge's executor `audit`, cannot deny paths is refused, because its judge's working folder holds the state root.
    No model call is made."""
    if not in_place:
        return
    if audit is not None:
        try:
            if not registry.get(audit).capabilities().denies_judge_paths:
                rep.refusals.append(Finding("judge-executor-reaches-state-root", "audit",
                                            f"audit judge executor {audit!r} does not declare the capability "
                                            "`denies_judge_paths`, so a judge in the repository itself could read "
                                            "the state root; run in a worktree or use an executor that declares it"))
        except UnknownExecutor:
            pass  # an executor that is not registered is refused where the audit judge is chosen
    for name in dict.fromkeys(rep.judges.values()):  # a CLI version the reach was not recorded on
        p = rep.probes.get(name)
        flag = executor_compat.reach_finding(name, p.version) if p is not None and p.ok else None
        if flag is not None and flag not in rep.warnings:
            rep.warnings.append(flag)
    for unit, name in rep.judges.items():
        if not registry.get(name).capabilities().denies_judge_paths:
            rep.refusals.append(Finding("judge-executor-reaches-state-root", unit,
                                        f"judge executor {name!r} of {unit!r} does not declare the capability "
                                        "`denies_judge_paths`, so a judge in the repository itself could read the "
                                        "state root; run in a worktree or use an executor that declares it"))


def _aliases(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    return [str(v) for v in value]  # type: ignore[attr-defined]


def _slot_overrides(rep: PreflightReport, caps: dict, probe: Callable[[str, str], bool], unit: str, u: UnitSpec,
                    base: str, offered: Callable[[str, str, str], bool], admission: Callable[..., None]) -> None:
    """CTS-B10: a slot override whose executor cannot bind its model alias or map the step's tools is refused, each with a
    code of its own; an executor that is not registered is refused as well. A slot that names an executor of its own is
    workflow data (EXI-B34) and is admitted as a step is (EAD-B1)."""
    assert u.contest is not None and u.step is not None and not isinstance(u.contest.slots, int)
    for slot in u.contest.slots:
        name = slot.executor or base
        if name not in caps:
            rep.refusals.append(Finding("contest-slot-executor-unknown", unit,
                                        f"slot {slot.name!r} of {unit!r} names executor {name!r}, which is not registered"))
            continue
        if slot.executor is not None and (not offered(name, f"{unit}.slot:{slot.name}", unit)
                                          or not probe(name, unit)):
            continue
        c = caps[name]
        if slot.executor is not None:
            admission(unit, f"slot {slot.name!r} of unit {unit!r}", name, tuple(u.step.tools), tuple(u.step.commands),
                      (slot.model,) if slot.model else (), None, None)
        if slot.model and slot.model != "inherit":
            alias = slot.model
            if alias not in c.binds_aliases:
                rep.refusals.append(Finding("contest-slot-alias-unbound", unit,
                                            f"slot {slot.name!r} of {unit!r}: executor {name!r} binds no {alias!r}"))
        for tool in u.step.tools:
            if not c.maps(tool):
                rep.refusals.append(Finding("contest-slot-tool-unmapped", unit,
                                            f"slot {slot.name!r} of {unit!r}: executor {name!r} maps no tool for {tool!r}"))


def preflight(spec: WorkflowSpec, registry: Registry, *, judge_override: str | None = None,
              enforce_tools: bool = False, strict_permissions: bool = False,
              workdir: Path | None = None) -> PreflightReport:
    """`workdir` is the repository the run starts in, when the caller knows it: an executor that declares a
    `workspace_warning(workdir)` hook (WTR-B25) is asked about it, once for each unit that runs on it."""
    rep = PreflightReport()
    caps = {n: registry.get(n).capabilities() for n in registry.available()}
    for f in validate(spec, caps):
        if f.severity == "error":
            rep.refusals.append(f)
        else:
            rep.authoring_warnings.append(f)

    def probe(name: str, unit: str) -> bool:
        if name not in rep.probes:
            try:
                rep.probes[name] = registry.get(name).probe()
            except UnknownExecutor:
                return False
            caps[name] = registry.get(name).capabilities()  # now carries the probed version
        p = rep.probes[name]
        untested = executor_compat.finding(name, p.version) if p.ok else None  # LIF-AC4
        if untested is not None and untested not in rep.warnings:
            rep.warnings.append(untested)
        closed = getattr(registry.get(name), "probe_refusal", None)  # optional: an executor with closed words
        said = closed(p) if closed is not None and not p.ok else None
        if said is not None:
            rep.refusals.append(Finding(said.word, unit, f"unit {unit!r} on executor {name!r}: {said.word}: "
                                                         f"{said.detail}; {said.line}"))
        elif not p.ok:
            msg = f"executor {name!r}: {p.reason}"
            missing = p.facts.get("missing_flags") if isinstance(p.facts, dict) else None
            if missing:
                msg += "; this CLI lists no " + ", ".join(missing)
            rep.refusals.append(Finding("executor-probe-failed", unit, msg))
        return p.ok

    def offered(name: str, key: str, unit: str) -> bool:
        """EXI-B34: an executor offered only to the sessions an operator's setting named (`offered_to`) is an unknown
        executor for any other session, whatever another session's setting chose."""
        only = getattr(registry.get(name), "offered_to", None) if name in caps else None
        if only is None or only(key):
            return True
        rep.refusals.append(Finding("executor-unknown", unit, f"{key}: unknown executor {name!r}; only an operator's "
                                                              "setting can choose it"))
        return False

    def admission(unit: str, who: str, ex: str, tools: tuple[str, ...], commands: tuple[str, ...],
                  aliases: tuple[str, ...], effort: str | None, fallback: str | None) -> None:
        """EAD-B1 to EAD-B6 for one session of a unit on an executor that admits only some steps: the first refusal, or
        the weaker line once for the unit."""
        admit = getattr(registry.get(ex), "admit", None)  # optional: an executor that admits only some steps
        if admit is None:
            return
        got = admit(tools=tools, commands=commands, requires_confinement=enforce_tools or strict_permissions,
                    aliases=aliases, effort=effort, fallback=fallback)
        if got.refusal is not None:
            r = got.refusal
            rep.refusals.append(Finding(r.word, unit, f"{who} on executor {ex!r}: {r.word}: {r.detail}; {r.line}"))
        elif got.weaker:
            line = Finding("executor-weaker", unit, got.weaker, "warning")
            if line not in rep.warnings:
                rep.warnings.append(line)

    def judge_of(unit: str, ex: str, j: JudgeSpec, tools: Sequence[str]) -> None:
        """The judge of a unit's gate on its own layer: its executor, its alias and the MCP views it cannot reach."""
        try:
            judge_ex = registry.judge_executor(ex, j.executor, judge_override)
        except (NoJudgeExecutor, UnknownExecutor) as exc:
            rep.refusals.append(Finding("judge-executor-none", unit, str(exc)))
            return
        if not offered(judge_ex, f"judge:{unit}", unit) or not probe(judge_ex, unit):
            return
        jc = caps[judge_ex]
        if not (jc.restricts_judge_tools and jc.prompt_off_argv):
            closed = getattr(registry.get(judge_ex), "judge_refusal", None)  # optional: an executor with closed words
            if closed is not None:
                rep.refusals.append(Finding(closed.word, unit, f"unit {unit!r} on executor {judge_ex!r}: "
                                                               f"{closed.word}: {closed.detail}; {closed.line}"))
            rep.refusals.append(Finding("judge-executor-unrestricted", unit,
                                        f"judge executor {judge_ex!r} does not declare the capability `restricts_judge_tools`"))
            return
        rep.judges[unit] = judge_ex
        if j.model and j.model not in jc.binds_aliases:
            rep.refusals.append(Finding("alias-unbound", unit, f"judge executor {judge_ex!r} binds no {j.model!r}"))
        mcp = [t for t in tools if t.startswith("mcp:")]
        if mcp and not jc.judge_mcp:
            rep.deferred[unit] = [Deferred(capability=t, reason="judge_mcp") for t in mcp]
            rep.warnings.append(Finding("judge-view-deferred", unit,
                                        f"judge views of {', '.join(mcp)} are out of reach on {judge_ex!r}",
                                        "warning"))

    def council(unit: str, u: UnitSpec) -> None:
        """CNL-B6: each member's alias and tools are checked against its own executor (validation reports a tool the
        executor maps no name for, this adds the probe, the binding table and enforcement), the chair on its own layer
        and the judge on the gate's; a gap is a refusal, and the run starts nothing."""
        c = u.council
        assert c is not None
        sessions = [(f"member {m.name!r}", f"{unit}.member:{m.name}", m.executor, m.model, m.tools) for m in c.members]
        if c.chair is not None:
            sessions.append(("the chair", f"{unit}.chair", c.chair.executor, c.chair.model, ()))
        for who, key, named, alias, tools in sessions:
            ex = named or spec.default_executor
            rep.step_executors[key] = ex
            if ex not in caps or not offered(ex, key, unit) or not probe(ex, unit):
                continue
            cap = caps[ex]
            if alias and alias.startswith(ex + ":") and alias not in cap.binds_aliases:
                rep.refusals.append(Finding("alias-unbound", unit, f"{who}: the binding table has no {alias!r}"))
            admission(unit, f"{who} of unit {unit!r}", ex, tuple(tools), (), (alias,) if alias else (), None, None)
            if tools and (enforce_tools or strict_permissions) and not cap.enforces_step_tools:
                rep.refusals.append(Finding("enforcement-unsupported", unit,
                                            f"{who}: executor {ex!r} cannot enforce the member's declared tools"))
        if u.gate.judge is not None:
            judge_of(unit, spec.default_executor, u.gate.judge, ())

    for unit in spec.order:
        u = spec.units[unit]
        st = u.step
        if u.kind == "council" and u.council is not None:
            council(unit, u)
            continue
        if u.kind not in ("step", "map", "contest") or st is None:
            continue
        ex = st.executor or spec.default_executor
        rep.step_executors[unit] = ex
        if u.contest is not None and not isinstance(u.contest.slots, int):
            _slot_overrides(rep, caps, probe, unit, u, ex, offered, admission)  # CTS-B10: each slot's own executor
        if ex not in caps or not offered(ex, unit, unit) or not probe(ex, unit):
            continue
        c = caps[ex]
        for alias in _aliases(st.model) + _aliases(spec.model_profile.get(unit)):
            if alias.startswith(ex + ":") and alias not in c.binds_aliases:
                rep.refusals.append(Finding("alias-unbound", unit, f"the binding table has no {alias!r}"))
        if (enforce_tools or strict_permissions) and not c.enforces_step_tools:
            rep.refusals.append(Finding("enforcement-unsupported", unit,
                                        f"executor {ex!r} cannot enforce the step's declared tools"))
        opts = st.session_options
        admission(unit, f"unit {unit!r}", ex, tuple(st.tools), tuple(st.commands),
                  tuple(_aliases(st.model) + _aliases(spec.model_profile.get(unit))),
                  opts.effort if opts is not None else None, opts.fallback_alias if opts is not None else None)
        about = getattr(registry.get(ex), "workspace_warning", None)  # optional: a warning about the repository itself
        said = about(workdir) if about is not None and workdir is not None else None
        if said:
            rep.warnings.append(Finding("executor-worktree-config", unit, said, "warning"))
        if any(t.startswith("skill:") for t in st.tools) and not c.hosts_authoring_surface:
            rep.warnings.append(Finding("authoring-surface-missing", unit,
                                        f"executor {ex!r} loads no skills", "warning"))
        undefined_of = getattr(registry.get(ex), "undefined_mcp_servers", None)  # optional, as `unreachable_views`
        if undefined_of is not None:
            missing_servers = undefined_of(tuple(st.tools))
            if missing_servers:
                rep.refusals.append(Finding("mcp-server-undefined", unit,
                                            f"step {unit!r} declares MCP server(s) {', '.join(missing_servers)} that "
                                            "the operator's own MCP configuration does not define; define them there "
                                            "(a repository `.mcp.json` does not count)"))
        for _owned in c.launcher_owned_paths:  # EXI-B30: a declared path must not cover a tracked or pre-existing file
            rep.warnings.append(Finding("launcher-owned-path", unit,
                                        f"executor {ex!r} declares launcher_owned_paths={c.launcher_owned_paths!r}; "
                                        "preflight cannot check tracked files without a workspace — "
                                        "the guard will exclude these paths from fingerprints",
                                        "warning"))
            break  # one warning per unit is enough
        if u.gate.judge is not None:
            judge_of(unit, ex, u.gate.judge, st.tools)
    return rep
