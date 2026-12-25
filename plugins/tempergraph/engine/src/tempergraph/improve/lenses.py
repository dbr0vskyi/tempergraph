"""Which lenses fire at a final exit, and the model-free cost rules and gate scorecard (SIL-B10).

Friction and outcome need a judge in the loop child (T12.1.5); this module only decides that they fire, from
records. The cost lens is model-free here: fixed rules over a window of one workflow version.
"""

from __future__ import annotations

import json
import statistics
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.contracts import WorkflowSpec
from tempergraph.improve import aims as aimsmod
from tempergraph.improve import causes as causemod
from tempergraph.improve import params
from tempergraph.model import flow
from tempergraph.package.inventory import same_version
from tempergraph.store.layout import run_dir

STABLE_FRICTION = ("tool_access", "grant_missing", "retries_spent", "loop_budget_spent", "check_fail",
                   "gap_escalation", "retry_burst", "pushback", "agent_decided", "blocked_without_check")
LARGE = frozenset({"large", "opus"})


def _jsonl(path: Path) -> list[dict[str, Any]]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for ln in lines:
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if isinstance(r, dict):
            out.append(r)
    return out


def _cost(row: Mapping[str, Any]) -> float:
    c = row.get("cost") or {}
    return float(c.get("reported") or 0.0) + float(c.get("estimated_only") or 0.0)


def _final_rows(root: Path, workflow: str, version: str | None) -> list[dict[str, Any]]:
    return [r for r in _jsonl(root / "ledger.jsonl") if r.get("kind") == "run_segment"
            and r.get("workflow") == workflow and same_version(r.get("workflow_version"), version)
            and int(r.get("exit_code") or 0) in (0, 4, 5) and not r.get("suite_trial")]


def decide(spec: WorkflowSpec, root: Path, thread: str, findings: Sequence[Mapping[str, Any]],
           row: Mapping[str, Any], seg: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """SIL-B10 triggers for this final exit, in the workflow's improvement mode.

    `findings` are the segment's own findings and, at every final exit, the unjudged findings of the thread's
    earlier pauses (SIL-B28): a fault among them turns the friction lens on.
    """
    mode = spec.improvement_mode
    faults = [f for f in findings if f.get("class") == "fault"]
    bases = {str(f["cause"]).split(":", 1)[0] for f in faults}
    finals = _final_rows(root, spec.name, row.get("workflow_version"))
    n = len(finals)
    out: dict[str, Any] = {"mode": mode}
    if mode == "dev":
        friction = bool(faults)
    else:
        costs = [_cost(r) for r in finals[:-1]]
        p90 = statistics.quantiles(costs, n=10)[-1] if len(costs) >= 10 else None
        friction = bool(bases & set(STABLE_FRICTION)) or n <= int(params.value("stable.new_version_runs")) or (
            p90 is not None and _cost(row) > p90)
    out["friction"] = friction
    orec = row.get("outcome")
    if orec is not None:
        reached = orec.get("verdict") != "not_reached"
        conf = next((float(r.get("confidence") or 0) for r in reversed(seg) if r.get("kind") == "judgement"
                     and r.get("unit") == flow.OUTCOME_UNIT), None)
        if mode == "dev":
            fire = True
        else:
            low = conf is not None and conf <= params.value("outcome.low_confidence") and orec.get("verdict") == "met"
            clean = not faults
            fire = "pushback" in bases or low or (clean and n % int(params.value("outcome.audit_every")) == 0)
        judged = any(c.get("class") == "judge" and c.get("status") not in ("not_judged",)
                     for c in orec.get("criteria", []))
        out["outcome"] = {"fire": fire, "needs_judge": fire and (not reached or not judged)}
    else:
        out["outcome"] = {"fire": False, "needs_judge": False}
    out["cost"] = n > 0 and n % int(params.value("cost.every_n_exits")) == 0
    out["quality"] = scorecard(seg)
    return out


def scorecard(seg: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """Per gate: visits, attempts, first-try passes and blocker counts; reported only until a binding is reliable."""
    out: dict[str, dict[str, Any]] = {}
    tries: dict[str, int] = {}
    for r in seg:
        unit = str(r.get("unit") or "")
        if r.get("kind") == "unit_entered":
            tries[unit] = 0
            out.setdefault(unit, {"visits": 0, "attempts": 0, "first_try_pass": 0, "blockers": 0})["visits"] += 1
        elif r.get("kind") == "gate" and unit in out:
            tries[unit] = tries.get(unit, 0) + 1
            out[unit]["attempts"] += 1
            if r.get("token") == "PROCEED" and tries[unit] == 1:
                out[unit]["first_try_pass"] += 1
        elif r.get("kind") == "judgement" and unit in out:
            out[unit]["blockers"] += len(r.get("blockers") or [])
    for v in out.values():
        v["filing"] = "report_only"  # FBK-B5: a gate files only while its judge binding is `reliable`
    return out


def _sessions(root: Path, workflow: str, thread: str) -> list[dict[str, Any]]:
    task = thread.split("/", 1)[1] if "/" in thread else thread
    return _jsonl(run_dir(root, workflow, task) / "run.jsonl")


def _usage_cost(r: Mapping[str, Any]) -> float | None:
    u = r.get("usage") or {}
    rep, est = u.get("reported_cost_usd"), u.get("estimated_cost_usd")
    return float(rep) if rep is not None else float(est) if est is not None else None


COST_PARAMS = ("cost.window_days", "cost.min_runs", "cost.repeat_share", "cost.min_monthly_usd", "cost.max_lever_share",
               "cost.recent_runs", "cost.first_attempt_share", "cost.first_attempt_min_usd", "cost.min_verdicts",
               "cost.quiet_judge_pass_rate", "cost.quiet_judge_share", "cost.min_visits", "cost.first_try_fail_share")


def cost_rules(spec: WorkflowSpec, root: Path, version: str | None, now: datetime | None = None) -> dict[str, Any]:
    """The model-free cost lens over a 30-day window of one version (SIL-B10, LCR-B1 to LCR-B5)."""
    return cost_findings(root, spec.name, version, now, spec)


def cost_findings(root: Path, workflow: str, version: str | None, now: datetime | None = None,
                  spec: WorkflowSpec | None = None) -> dict[str, Any]:
    """The cost lens of one workflow version, read from the ledger and the run logs only (SIL-B10, LCR-B1 to LCR-B5):
    the release 1 rules over the window, then the rules over the version's last `cost.recent_runs` runs."""
    now = now or datetime.now(UTC)
    days = int(params.value("cost.window_days"))
    since = (now - timedelta(days=days)).isoformat()
    rows = [r for r in _final_rows(root, workflow, version) if str(r.get("ts") or "") >= since]
    threads = list(dict.fromkeys(str(r.get("thread_id")) for r in rows))
    base = {"workflow": workflow, "version": version, "window_days": days, "runs": len(threads),
            "params": [params.PARAMS[k].to_json() for k in COST_PARAMS]}
    if len(threads) < int(params.value("cost.min_runs")):
        return {**base, "status": "thin", "findings": [], "first_attempt": {}}
    per: dict[str, dict[str, float]] = {}
    blockers: dict[str, set[str]] = {}
    unpriced: dict[str, int] = {}
    large: dict[str, bool] = {}
    blocked_units: set[str] = set()
    for t in threads:
        last_check_fail: dict[str, bool] = {}
        for r in _sessions(root, workflow, t):
            unit = str(r.get("unit") or str(r.get("session_key") or "").split(".", 1)[0])
            if r.get("kind") == "check":
                last_check_fail[unit] = r.get("result") == "FAIL"
            elif r.get("kind") == "judgement":
                for cid in r.get("blockers") or ():
                    blockers.setdefault(f"{unit}:{cid}", set()).add(t)
                    blocked_units.add(unit)
            elif r.get("kind") == "agent_run":
                c = _usage_cost(r)
                k = str(r.get("session_kind") or "step")
                p = per.setdefault(unit, {"step": 0.0, "retry": 0.0, "judge": 0.0, "retry_after_check": 0.0})
                if c is None:
                    unpriced[unit] = unpriced.get(unit, 0) + 1
                    continue
                if k.startswith("judge"):
                    p["judge"] += c
                elif k == "retry":
                    p["retry"] += c
                    if last_check_fail.get(unit):
                        p["retry_after_check"] += c
                else:
                    p["step"] += c
                    if str(r.get("alias") or "").lower() in LARGE:
                        large[unit] = True
    scale = 30 / days
    lever = params.value("cost.max_lever_share")
    floor = params.value("cost.min_monthly_usd")
    found: list[dict[str, Any]] = []

    def add(rule: str, unit: str, usd: float, **extra: Any) -> None:
        saving = round(usd * lever * scale, 2)
        found.append({"rule": rule, "unit": unit, "monthly_saving_usd": saving, "filed": saving >= floor,
                      "basis": "reported, else estimated", **extra,
                      "provenance": aimsmod.engine_default("cost.max_lever_share", "cost.min_monthly_usd")})  # AIM-B5

    for unit, p in per.items():
        total = p["step"] + p["retry"] + p["judge"]
        if total and p["retry"] / total >= params.value("cost.repeat_share"):
            add("repeat_share", unit, p["retry"], share=round(p["retry"] / total, 3))
        if p["retry_after_check"]:
            add("retry_after_check", unit, p["retry_after_check"])
        if p["judge"] > p["step"] + p["retry"] > 0:
            add("judge_over_step", unit, p["judge"] - p["step"] - p["retry"])
        if large.get(unit) and unit not in blocked_units:
            add("expensive_unblocked", unit, p["step"])
    for key, ts in blockers.items():
        if len(ts) >= 3:
            unit, cid = key.split(":", 1)
            p = per.get(unit) or {}
            add("recurring_blocker", unit, float(p.get("retry", 0.0)), criterion=cid, runs=len(ts))
    for unit, n_unpriced in unpriced.items():
        found.append({"rule": "unpriced_gate", "unit": unit, "sessions": n_unpriced, "monthly_saving_usd": None,
                      "filed": False, "basis": "unpriced", "provenance": aimsmod.engine_default()})
    if spec is not None:
        found += _aimed(spec, root, rows, per, scale, floor)  # AIM-B3, AIM-B4: the workflow's declared aims
    recent = threads[-int(params.value("cost.recent_runs")):]
    shares, more = _recent_rules(root, workflow, recent, scale, floor)
    routes = _route_rules(root, workflow, threads[-int(params.value("route.recent_runs")):])
    return {**base, "status": "ok", "recent_runs": len(recent), "findings": found + more + routes,
            "first_attempt": shares}


def _route_rules(root: Path, workflow: str, threads: Sequence[str]) -> list[dict[str, Any]]:
    """RAS-B4: one finding per arm of a route taken in fewer than `route.rare_share` of at least `route.min_runs`
    runs of the version, with every arm's share and cost per run."""
    from tempergraph.observe import route_share

    runs = []
    for t in threads:
        recs = _sessions(root, workflow, t)
        costs = [c for c in (_usage_cost(r) for r in recs if r.get("kind") == "agent_run") if c is not None]
        runs.append(route_share.RunRoutes(workflow=workflow, version=None, cost=sum(costs) if costs else None,
                                          routes=[r for r in recs if r.get("kind") == "route"]))
    found: list[dict[str, Any]] = []
    for row in route_share.shares(runs):
        if row["runs"] < params.value("route.min_runs"):
            continue
        figures: dict[str, float] = {}
        for a in row["arms"]:
            figures[f"share.{a['arm']}"] = a["share"]
            if a["cost_per_run_usd"] is not None:
                figures[f"cost_per_run_usd.{a['arm']}"] = a["cost_per_run_usd"]
        for a in row["arms"]:
            if a["share"] < params.value("route.rare_share"):
                found.append({"rule": "rare_arm", "cause": f"route_rare_arm:{a['arm']}", "unit": row["unit"],
                              "runs": row["runs"], "arm_runs": a["runs"], "share": a["share"],
                              "arm_figures": figures, "filed": True, "basis": "route records"})
    return found


def _recent_rules(root: Path, workflow: str, threads: Sequence[str], scale: float,
                  floor: float) -> tuple[dict[str, float], list[dict[str, Any]]]:
    """LCR-B2 to LCR-B4 over the given runs: each unit's first-attempt share of the runs' cost, and the findings of the
    first-attempt share, the quiet judge and the first-try check failure."""
    run_usd = 0.0
    first: dict[str, float] = {}
    step: dict[str, float] = {}
    judge: dict[str, float] = {}
    verdicts: dict[str, list[bool]] = {}
    visits: dict[str, list[bool]] = {}
    for t in threads:
        judged: set[str] = set()
        checked: set[str] = set()
        for r in _sessions(root, workflow, t):
            kind = r.get("kind")
            unit = str(r.get("unit") or str(r.get("session_key") or "").split(".", 1)[0])
            if kind == "unit_entered":
                checked.discard(unit)
                visits.setdefault(unit, [])
            elif kind == "check" and unit not in checked:  # the first check of the visit
                checked.add(unit)
                visits.setdefault(unit, []).append(r.get("result") == "FAIL")
            elif kind == "judgement":
                judged.add(unit)
            elif kind == "gate" and unit in judged:  # the gate that routed on the judgement
                judged.discard(unit)
                verdicts.setdefault(unit, []).append(r.get("token") in ("PROCEED", "NEXT"))
            elif kind == "agent_run":
                c = _usage_cost(r)
                if c is None:
                    continue
                run_usd += c
                k = str(r.get("session_kind") or "step")
                if k.startswith("judge"):
                    judge[unit] = judge.get(unit, 0.0) + c
                else:
                    step[unit] = step.get(unit, 0.0) + c
                    if k == "step":
                        first[unit] = first.get(unit, 0.0) + c
    n = max(len(threads), 1)
    shares = {u: round(c / run_usd, 3) for u, c in sorted(first.items())} if run_usd else {}
    found: list[dict[str, Any]] = []
    for unit, share in shares.items():  # LCR-B2
        per_run = first[unit] / n
        if share > params.value("cost.first_attempt_share"):
            found.append({"rule": "first_attempt_share", "unit": unit, "share": share, "runs": len(threads),
                          "usd_per_run": round(per_run, 4),
                          "filed": per_run >= params.value("cost.first_attempt_min_usd"), "basis": "reported, else estimated"})
    for unit, vs in sorted(verdicts.items()):  # LCR-B3
        rate = sum(vs) / len(vs)
        own = step.get(unit, 0.0)
        share = judge.get(unit, 0.0) / own if own else 0.0
        if len(vs) >= params.value("cost.min_verdicts") and rate >= params.value("cost.quiet_judge_pass_rate") \
                and share > params.value("cost.quiet_judge_share"):
            monthly = round(judge.get(unit, 0.0) * scale, 2)
            found.append({"rule": "quiet_judge", "unit": unit, "verdicts": len(vs), "pass_rate": round(rate, 3),
                          "judge_usd": round(judge.get(unit, 0.0), 4), "judge_share": round(share, 3),
                          "monthly_usd": monthly, "filed": monthly >= floor, "basis": "reported, else estimated"})
    for unit, fails in sorted(visits.items()):  # LCR-B4: files whatever the cost of its retries
        if len(fails) >= params.value("cost.min_visits") and sum(fails) / len(fails) >= params.value(
                "cost.first_try_fail_share"):
            found.append({"rule": "first_try_check_fail", "unit": unit, "visits": len(fails),
                          "share": round(sum(fails) / len(fails), 3), "filed": True, "basis": "check records"})
    return shares, found


def _aimed(spec: WorkflowSpec, root: Path, rows: Sequence[Mapping[str, Any]], per: Mapping[str, Mapping[str, float]],
           scale: float, floor: float) -> list[dict[str, Any]]:
    """The cost lens's findings that the workflow's `improvement.aims` decide (AIM-B3 to AIM-B5)."""
    declared = aimsmod.of(spec)
    if declared is None:
        return []
    runs: dict[str, float] = {}
    for r in rows:
        runs[str(r.get("thread_id"))] = runs.get(str(r.get("thread_id")), 0.0) + _cost(r)
    walls = [w for t in runs if (w := aimsmod.wall_minutes(root, spec.name, t)) is not None] \
        if aimsmod.target(declared, "wall_minutes") is not None else []
    units = {u: p["step"] + p["retry"] + p["judge"] for u, p in per.items()}
    return [{**f, "filed": f["monthly_saving_usd"] is not None and f["monthly_saving_usd"] >= floor}
            for f in aimsmod.cost_findings(declared, list(runs.values()), walls, units, scale)]


def cause_class(code: str) -> str:
    return causemod.cause_of(code).klass


FIGURE_KEYS = ("share", "usd_per_run", "runs", "arm_runs", "verdicts", "pass_rate", "judge_usd", "judge_share", "monthly_usd",
               "visits", "monthly_saving_usd", "sessions")


def record_cost(root: Path, workflow: str, version: str | None, task_id: str, thread: str,
                now: datetime | None = None) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """LCR-B1, LCR-B5: the cost lens of the thread's version, each of its findings appended to the thread's findings as
    a finding of lens `cost` (cause `cost_<rule>`, numbers only); returns the lens and the lines it appended."""
    from tempergraph.improve.record import append_findings, fingerprint, read_findings
    from tempergraph.improve.repeat import CARRIED

    doc = cost_findings(root, workflow, version, now)
    existing = read_findings(root, workflow, task_id)
    carried = {k: existing[0][k] for k in CARRIED if existing and k in existing[0]}
    at = (now or datetime.now(UTC)).isoformat(timespec="seconds")
    lines: list[dict[str, Any]] = []
    for f in doc["findings"]:
        cause = str(f.get("cause") or f"cost_{f['rule']}" + (f":{f['criterion']}" if f.get("criterion") else ""))
        c = causemod.cause_of(cause)
        unit = str(f.get("unit") or "")
        figures = {k: f[k] for k in FIGURE_KEYS if isinstance(f.get(k), int | float) and not isinstance(f.get(k), bool)}
        figures.update(f.get("arm_figures") or {})  # RAS-B4: every arm's share and cost per run
        lines.append({"kind": "finding", "thread": thread, "workflow": workflow, **carried,
                      "workflow_version": version, "segment_exit": None, "unit": unit, "cause": cause,
                      "class": c.klass, "side": c.side,
                      "count": int(f.get("visits") or f.get("verdicts") or f.get("runs") or doc.get("runs") or 1),
                      "remedy": c.remedy, "fingerprint": fingerprint(c.side, workflow, cause, unit), "at": at,
                      "lens": "cost", "rule": f["rule"], "files": bool(f.get("filed")), "figures": figures})
    append_findings(root, workflow, task_id, thread, lines)
    return doc, lines
