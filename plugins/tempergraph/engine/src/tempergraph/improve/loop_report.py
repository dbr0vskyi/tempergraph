"""`report --loop`: the loop's own figures over a window, per workflow (IMD-B22; plan T12.8).

Read-only and model-free, from this state root: findings, the `loop.jsonl` records of each thread, the ledger's
`loop` rows, and the proposal and trial records. Release 1 reads no issue or pull request state from the code
host, so issue precision, time to fix, held after release and estimated saving print as not derived, with the
reason, never as zero (IMD-B22). Every parameter that decides a figure is printed with its provenance (IMD-B23).
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from tempergraph.improve import defect_figures, loop_summary, mutes, params
from tempergraph.improve.loop_reads import Reads

NOT_DERIVED = "issue and pull request states are not read from the code host in release 1"
FIGURE_PARAMS = ("cost.window_days", "proposals.label_value", "daily_cap_usd", "trial_cap_usd",
                 "monthly_trial_cap_usd", "reliability.min_labels", "rate.min_runs", "effect.window_runs",
                 "defects.agent_may_file")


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


def _docs(folder: Path) -> list[dict[str, Any]]:
    out = []
    for p in sorted(folder.glob("*.json")) if folder.is_dir() else ():
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(d, dict):
            out.append(d)
    return out


def _in(ts: Any, since: datetime | None) -> bool:
    return since is None or str(ts or "") >= since.isoformat()


def _spend(doc: Mapping[str, Any]) -> tuple[float, float]:
    s = doc.get("spend") or {}
    if "total" in s:
        return 0.0, float(s.get("total") or 0)  # a trial's total mixes both; shown as estimated
    return float(s.get("reported") or 0), float(s.get("estimated") or 0)


NOT_ENOUGH = "not enough runs"
NO_FIX = "no fix recorded yet"


def _fix_figures(root: Path, workflow: str, since: datetime | None, reads: Reads | None = None) -> dict[str, Any]:
    """IMD-B3, IMD-B25, IMD-B26: issue precision, the effect of fixes and time to fix, from the filed-finding view."""
    import statistics

    from tempergraph.improve import fixes
    from tempergraph.improve.held import _when

    rows = [r for r in fixes.filed(root, reads=reads) if r["workflow"] == workflow
            and (since is None or ((t := _when(r["first_filed"])) is not None and t >= since))]
    fixed = [r for r in rows if r["fix"] is not None]
    precision: dict[str, Any] = {"value": round(len(fixed) / len(rows), 3) if fixed else None,
                                 "with_fix": len(fixed), "filed": len(rows),
                                 "not_derived": None if fixed else (NO_FIX if rows else NOT_ENOUGH)}
    days = []
    for r in fixed:
        filed_at, fixed_at = _when(r["first_filed"]), _when(r["fix"]["recorded_at"])
        if filed_at is not None and fixed_at is not None and fixed_at >= filed_at:
            days.append((fixed_at - filed_at).total_seconds() / 86400)
    ttf = {"value": round(statistics.median(days), 1) if days else None, "fixes": len(days),
           "not_derived": None if days else NOT_ENOUGH}
    n = int(params.value("effect.window_runs"))
    ends = fixes._ended(root, workflow, reads) if fixed else {}
    sightings: dict[str, list[tuple[str, datetime]]] = {}
    for folder, task, f in fixes._findings(root, reads) if fixed else []:
        t = _when(f.get("at"))
        if f.get("class") != "designed" and t is not None and str(f.get("workflow") or folder) == workflow:
            sightings.setdefault(str(f.get("fingerprint")), []).append((task, t))
    full = seen = waiting = 0
    for r in fixed:
        recorded = _when(r["fix"]["recorded_at"])
        after = sorted((t, task) for task, t in ends.items() if recorded is not None and t > recorded)
        if len(after) < n:
            waiting += 1
            continue
        full += 1
        first = {task for _t, task in after[:n]}
        if any(task in first and t > recorded for task, t in sightings.get(r["fingerprint"], [])):  # type: ignore[operator]
            seen += 1
    effect = {"value": round((full - seen) / full, 3) if full else None, "fixes": full,
              "not_seen_again": full - seen, "waiting": waiting, "not_derived": None if full else NOT_ENOUGH}
    return {"issue_precision": precision, "fix_effect": effect, "time_to_fix_days": ttf}


def workflow_figures(root: Path, workflow: str, since: datetime | None, reads: Reads | None = None) -> dict[str, Any]:
    from tempergraph.improve import proposals as prp
    from tempergraph.improve.record import read_findings

    base = root / "runs" / workflow
    findings: list[dict[str, Any]] = []
    loop: list[dict[str, Any]] = []
    if reads is not None:
        for task in reads.threads(workflow):
            findings += [f for f in reads.findings(workflow, task) if _in(f.get("at"), since)]
            loop += [r for r in reads.loop_records(workflow, task) if _in(r.get("ts"), since)]
    else:
        for d in sorted(base.iterdir()) if base.is_dir() else ():
            findings += [f for f in read_findings(root, workflow, d.name) if _in(f.get("at"), since)]
            loop += [r for r in _jsonl(d / "loop.jsonl") if _in(r.get("ts"), since)]
    props = [p for p in _docs(root / "improve" / "proposals") if p.get("workflow") == workflow and _in(p.get("at"), since)]
    trials = [t for t in _docs(root / "improve" / "trials") if t.get("workflow") == workflow and _in(t.get("at"), since)]
    rows = [r for r in _jsonl(root / "ledger.jsonl") if r.get("kind") == "loop" and r.get("workflow") == workflow
            and _in(r.get("ts"), since)]
    spend = {k: {"reported": 0.0, "estimated": 0.0} for k in loop_summary.SPEND_KINDS}  # LLIM-B7
    for r in rows:
        by_kind = r.get("by_kind")
        if not isinstance(by_kind, dict):  # a row of an earlier engine: its whole cost counts as the judges', none left out
            by_kind = {"judges": r.get("cost") or {}}
        for k in ("judges", "reviews"):
            c = by_kind.get(k) or {}
            spend[k]["reported"] += float(c.get("reported") or 0)
            spend[k]["estimated"] += float(c.get("estimated_only") or 0)
    analyses = [a for a in _docs(root / "improve" / "analyses") if a.get("workflow") == workflow and _in(a.get("at"), since)]
    for a in analyses:
        s = a.get("spend") or {}
        spend["analyses"]["reported"] += float(s.get("reported_cost_usd") or 0)
        spend["analyses"]["estimated"] += float(s.get("estimated_cost_usd") or 0)
    for key, docs in (("proposals", props), ("trials", trials)):
        for doc in docs:
            rep, est = _spend(doc)
            spend[key]["reported"] += rep
            spend[key]["estimated"] += est
    for v in spend.values():
        v["reported"], v["estimated"] = round(v["reported"], 4), round(v["estimated"], 4)
    funnel = {"findings": len(findings), "clusters": len(prp.clusters(root, workflow, reads=reads)),
              "issues_filed": sum(1 for r in loop if r.get("kind") == "issue_filed"),
              "issues_commented": sum(1 for r in loop if r.get("kind") == "issue_commented"),
              "proposals": len(props), "by_loop": sum(1 for p in props if p.get("author") == "loop"),
              "trials": len(trials), "shown_better": sum(1 for t in trials if t.get("decision") == "shown_better"),
              "shown_better_unscorable": sum(int((t.get("unscorable") or {}).get("count") or 0) for t in trials
                                             if t.get("decision") == "shown_better"),
              "not_comparable": sum(1 for t in trials if t.get("decision") == "not_comparable"),
              "not_comparable_unscorable": sum(int((t.get("unscorable") or {}).get("count") or 0) for t in trials
                                               if t.get("decision") == "not_comparable"),
              "opened": sum(1 for p in props if p.get("state") in ("opened", "merged", "closed")), "merged": None,
              "held_after_release": None}
    latest: dict[str, dict[str, Any]] = {}  # LCR-B8: each cross-run rule's finding, its latest sighting
    for f in sorted(findings, key=lambda f: str(f.get("at") or "")):
        if f.get("lens") == "cost" and f.get("rule"):
            latest[str(f.get("fingerprint"))] = {"rule": f["rule"], "unit": f.get("unit"), "cause": f.get("cause"),
                                                 "at": f.get("at"), "files": bool(f.get("files")),
                                                 "figures": dict(f.get("figures") or {})}
    from tempergraph.improve import judge_counts

    return {"workflow": workflow, "funnel": funnel,
            "judge_faults": judge_counts.top_faults(judge_counts.rows(root, workflow, since, reads)),
            "rules": sorted(latest.values(), key=lambda r: (str(r["rule"]), str(r["unit"]))),
            **_fix_figures(root, workflow, since, reads),
            "defect_records": defect_figures.per_run(root, workflow, since, reads),
            "held_after_release": {"value": None, "not_derived": NOT_DERIVED},
            "estimated_saving": {"value": None, "not_derived": NOT_DERIVED},
            "loop_spend": spend,
            "reviews": sum(1 for r in loop if r.get("kind") == "review_done"),
            "skipped_daily_cap": sum(1 for r in loop if r.get("kind") == "loop_skipped"
                                     and r.get("reason") == "daily_cap"),
            "proposal_skips": _proposal_skips(loop),
            "proposal_volume": _proposal_volume(funnel, props, spend, loop),
            "mutes": mutes.for_workflow(mutes.listing(root, reads=reads), workflow)}  # MUT-B3: whatever the window


def _proposal_volume(funnel: Mapping[str, Any], props: Sequence[Mapping[str, Any]], spend: Mapping[str, Any],
                     loop: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """IMD-B34: how many causes were seen, proposals drafted, refused by reason, opened, merged and closed without
    a merge over the window, and what the loop's proposals, trials and children cost, in total and per run."""
    refused = Counter(str(p.get("refusal")) for p in props if p.get("state") == "refused")
    total = round(sum(float(v["reported"]) + float(v["estimated"]) for v in spend.values()), 4)
    runs = sum(1 for r in loop if r.get("kind") == "loop_started")
    return {"causes_seen": funnel["clusters"], "drafted": sum(1 for p in props if p.get("state") != "refused"),
            "refused": dict(sorted(refused.items())), "opened": funnel["opened"],
            "merged": sum(1 for p in props if p.get("state") == "merged"),
            "closed_unmerged": sum(1 for p in props if p.get("state") == "closed" or (
                p.get("state") == "opened" and p.get("pr_state") == "closed")),
            "cost_usd": total, "runs": runs, "cost_per_run_usd": round(total / runs, 4) if runs else None}


def _proposal_skips(loop: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    """IMD-B33: how many `loop_skipped` records of the proposal step (LOP-B6) hold each reason."""
    counts = Counter(str(r.get("reason")) for r in loop
                     if r.get("kind") == "loop_skipped" and r.get("step") in ("propose", "trial"))
    return dict(sorted(counts.items()))


def cluster_rows(root: Path, workflow: str, spec: Any, reads: Reads | None = None) -> list[dict[str, Any]]:
    """CRV-B16: every cluster of the workflow's backlog, in its order and whatever the window, with the current
    version's row (null for a workflow with no spec, a cluster with no unit)."""
    from tempergraph.improve import proposals as prp
    from tempergraph.improve import rates

    cs = prp.clusters(root, workflow, reads=reads)
    now = rates.current_rates(root, workflow, spec, cs, reads)
    return [{"cluster_id": c["cluster_id"], "side": c["side"], "unit": c["unit"], "cause": c["cause"],
             "runs": c["runs"], "current_rate": now[str(c["cluster_id"])]} for c in cs]


def report(root: Path, workflows: Sequence[str], since: datetime | None,
           coverage: Callable[[str], Sequence[str]] | None = None,
           specs: Mapping[str, Any] | None = None, reads: Reads | None = None) -> dict[str, Any]:
    """Every figure of IMD-B22 per workflow; `coverage(workflow)` gives each judged gate's reliability grade, and
    `specs` the catalog's workflows by name, which give each cluster's current version (CRV-B16). One holder serves
    every reader, so each record file of a thread is opened once (IMD-B32); the caller may pass the one its
    `coverage` shares."""
    reads = reads or Reads(root)
    out = []
    for w in workflows:
        fig = workflow_figures(root, w, since, reads)
        fig["clusters"] = cluster_rows(root, w, (specs or {}).get(w), reads)
        passes, since_ts = loop_summary.hold_streak(loop_summary.ordered_passes(
            {t: reads.loop_records(w, t) for t in reads.threads(w)}))  # HLF-B17: whatever the window
        if passes >= loop_summary.HOLD_STREAK_FROM:
            fig["hold_unavailable"] = {"passes": passes, "since": since_ts}
        grades = list(coverage(w)) if coverage is not None else []
        fig["label_coverage"] = {g: round(grades.count(g) / len(grades), 3) for g in
                                 ("reliable", "unmeasured", "unreliable")} if grades else None
        out.append(fig)
    return {"schema_version": 1, "since": since.isoformat() if since else None, "workflows": out,
            "params": [params.PARAMS[k].to_json() for k in FIGURE_PARAMS if k in params.PARAMS]}


def text(doc: Mapping[str, Any]) -> str:
    lines = [f"loop report since {doc.get('since') or 'the start'}"]
    for w in doc["workflows"]:
        f = w["funnel"]
        lines.append(f"{w['workflow']}: findings {f['findings']} → clusters {f['clusters']} → issues {f['issues_filed']} "
                     f"(+{f['issues_commented']} comments) → proposals {f['proposals']} ({f['by_loop']} by the loop) → "
                     f"trials {f['trials']} → shown better {f['shown_better']} "
                     f"({f['shown_better_unscorable']} cases unscorable) → "
                     f"not comparable {f['not_comparable']} ({f['not_comparable_unscorable']} cases unscorable) → opened {f['opened']} → merged n/a")
        s = w["loop_spend"]
        lines.append("  spend: " + ", ".join(f"{k} ${v['reported']:.2f} reported, ${v['estimated']:.2f} estimated"
                                             for k, v in s.items()))
        cov = w.get("label_coverage")
        lines.append("  label coverage: " + (", ".join(f"{k} {v:.0%}" for k, v in cov.items()) if cov else "no gates"))
        lines.append(f"  reviews {w['reviews']}, days capped {w['skipped_daily_cap']}; held "
                     f"after release, saving: not derived ({NOT_DERIVED})")
        if w["proposal_skips"]:
            lines.append("  proposals skipped: " + ", ".join(f"{k} {n}" for k, n in w["proposal_skips"].items()))
        v = w["proposal_volume"]  # IMD-B34
        lines.append(f"  volume: causes seen {v['causes_seen']}, drafted {v['drafted']}, refused "
                     + (", ".join(f"{k} {n}" for k, n in v["refused"].items()) or "0")
                     + f", opened {v['opened']}, merged {v['merged']}, closed unmerged {v['closed_unmerged']}; cost "
                     f"${v['cost_usd']:.2f}" + (f", ${v['cost_per_run_usd']:.2f} a run over {v['runs']} runs"
                                                 if v["cost_per_run_usd"] is not None else ", no run"))
        p, e, t = w["issue_precision"], w["fix_effect"], w["time_to_fix_days"]
        lines.append("  precision: " + (f"{p['value']:.0%} ({p['with_fix']} with a fix of {p['filed']} filed)"
                                         if p["value"] is not None
                                         else f"{p['not_derived']} ({p['filed']} filed)"))
        lines.append("  effect of fixes: " + (f"{e['value']:.0%} not seen again ({e['not_seen_again']} of {e['fixes']} fixes)"
                                             if e["value"] is not None else f"{NOT_ENOUGH} ({e['fixes']} fixes"
                                             f" with the runs since)") + f", waiting {e['waiting']}")
        lines.append("  time to fix: " + (f"median {t['value']} days over {t['fixes']} fixes"
                                          if t["value"] is not None else f"{NOT_ENOUGH} ({t['fixes']} fixes)"))
        for m in w.get("mutes") or ():  # MUT-B3: no line for a workflow with no mute
            lines.append("  " + mutes.line(m))
        h = w.get("hold_unavailable")
        if isinstance(h, dict):
            lines.append(f"  hold  {w['workflow']}: unavailable for {h['passes']} consecutive passes since {h['since']}")
        if w.get("defect_records") is not None:
            lines.append("  defect records: " + defect_figures.per_run_text(w["defect_records"]))
        jf = w.get("judge_faults")
        if jf is not None and jf["rows"]:
            for r in jf["rows"]:
                lines.append(f"  judged {r['gate']} {r['criterion']}: {r['faulted']} of {r['graded']} faulted "
                             f"({jf['label']})")
        elif jf is not None:
            lines.append(f"  judged criteria ({jf['label']}): {NOT_ENOUGH} ({jf['rows_total']} rows, "
                         f"{jf['rows_at_minimum']} at the minimum)")
        for r in w.get("rules") or ():
            figs = ", ".join(f"{k} {v}" for k, v in sorted(r["figures"].items()))
            lines.append(f"  rule {r['rule']} {r['unit'] or '-'}: {figs or 'no figures'}"
                         + ("" if r["files"] else " (recorded, not filed)"))
        from tempergraph.improve import rates

        for c in w.get("clusters") or ():
            now = c["current_rate"]
            lines.append(f"  cluster {c['cluster_id']} {c['side']} {c['unit'] or '-'} {c['cause']}: {c['runs']} runs, "
                         + (f"current {rates.row_text(now)}" if now else "no current rate"))
    for p in doc["params"]:
        if p["kind"] == "cap":
            lines.append(f"  param {p['name']} (cap, {p['why']})")
        else:
            lines.append(f"  param {p['name']} = {p['value']} ({p['kind']}, {p['provenance']}, {p['source']})")
    return "\n".join(lines) + "\n"
