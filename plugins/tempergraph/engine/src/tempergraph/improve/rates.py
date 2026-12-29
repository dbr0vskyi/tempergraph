"""The rate of a backlog cluster's cause on each workflow version (CRV-B1 to CRV-B11, CRV-B14, CRV-B17). Model-free.

Reads run logs and the runs' recorded findings (the clusters come from `improve.proposals`) and writes nothing. Each workflow's logs are read once, so the verb, the backlog and the loop report give one figure.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tempergraph.contracts import WorkflowSpec
from tempergraph.improve import params, promotion
from tempergraph.improve.loop_reads import Reads

JUDGE = "judge_blocked:"
UNKNOWN = "?"  # CRV-B2: the version of a run whose log holds none
MIN_RUNS = "rate.min_runs"


REACH = frozenset({"unit_entered", "script", "check", "judgement", "gate"})  # CRV-B4: `gate` is written at every unit


@dataclass(frozen=True, kw_only=True)
class RunFacts:
    """What the rates read of one real run on one version (CRV-B2): its thread, the version, the time its last
    segment of that version ended, and, from the segments of that version only, the units it reached, its
    judgements, the fingerprints of its fault findings and the engine versions that ran them."""

    thread: str
    version: str
    ended_at: str
    units: frozenset[str]
    judgements: tuple[Mapping[str, Any], ...]
    findings: frozenset[str] = frozenset()
    engines: frozenset[str] = frozenset()


@dataclass
class _Part:
    """One version's share of a run's log, while it is read."""

    ended: str = ""
    last: str = ""
    units: set[str] = field(default_factory=set)
    judgements: list[Mapping[str, Any]] = field(default_factory=list)
    findings: set[str] = field(default_factory=set)
    engines: set[str] = field(default_factory=set)


def _unit(r: Mapping[str, Any]) -> str | None:
    """A record's unit; a sub-workflow child's unit is its own line, `<unit>/<child unit>` (SWF-B4)."""
    unit = r.get("unit")
    if not unit:
        return None
    return f"{r['child']}/{unit}" if r.get("child") else str(unit)


def segment_version(start: Mapping[str, Any]) -> str:
    """CRV-B2: the version a segment ran on, from its own `run_started` record."""
    return str(start.get("content_version") or start.get("workflow_version") or UNKNOWN)


def _parts(recs: Sequence[Mapping[str, Any]], findings: Sequence[Mapping[str, Any]]) -> dict[str, _Part]:
    """CRV-B2: a run's records and fault findings, each under the version of the segment that holds it; a finding
    that no segment is found for (SIL-B51) goes under the version the run ended on."""
    from tempergraph.improve.pause_facts import segment_of

    parts: dict[str, _Part] = {}
    cur: _Part | None = None
    for r in recs:
        kind = r.get("kind")
        if kind == "run_started":
            cur = parts.setdefault(segment_version(r), _Part())
            if r.get("engine_version"):
                cur.engines.add(str(r["engine_version"]))
        if cur is None:
            continue
        cur.last = str(r.get("ts") or cur.last)
        if kind == "run_exit":
            cur.ended = str(r.get("ts") or cur.ended)
        elif kind in REACH:
            if u := _unit(r):
                cur.units.add(u)
            if kind == "judgement":
                cur.judgements.append(r)
    for f in findings:
        if cur is None or f.get("class") != "fault":
            continue
        bound = segment_of(f, recs)
        part = parts[segment_version(recs[bound[0]])] if bound else cur
        part.findings.add(str(f.get("fingerprint")))
    return parts


def scan(root: Path, workflow: str, reads: Reads | None = None) -> list[RunFacts]:
    """CRV-B1, CRV-B2: the workflow's real runs, each once for every version one of its segments ran on. A log that
    cannot be read is skipped. With a holder the run logs and findings come from it (IMD-B32)."""
    from tempergraph.improve.record import read_findings
    from tempergraph.observe import report
    from tempergraph.run.events import records as read_records

    out: list[RunFacts] = []
    base = root / "runs" / workflow
    if reads is not None:
        logs = [base / task / "run.jsonl" for task in reads.threads(workflow) if (base / task / "run.jsonl").exists()]
    else:
        logs = sorted(base.glob("*/run.jsonl")) if base.is_dir() else []
    for log in logs:
        try:
            recs = reads.run_records(workflow, log.parent.name) if reads is not None else list(read_records(log))
            t = report.fold(recs, log.parent)
        except OSError:
            continue
        if t is None or not promotion.real_run(recs, t):
            continue
        found = reads.findings(workflow, log.parent.name) if reads is not None \
            else read_findings(root, workflow, log.parent.name)
        for version, p in _parts(recs, found).items():
            out.append(RunFacts(
                thread=t.thread_id, version=version, ended_at=p.ended or p.last or str(t.started_at or ""),
                units=frozenset(p.units), judgements=tuple(p.judgements), findings=frozenset(p.findings),
                engines=frozenset(p.engines)))
    return out


def current_version(spec: WorkflowSpec | None) -> str | None:
    """CRV-B9, CRV-B14: the content version the package's files give now, else the declared version; None for no
    spec or a package that fails to load."""
    if spec is None:
        return None
    try:
        return promotion.current_version(spec)
    except Exception:  # noqa: BLE001 - a package that cannot be loaded has no current version
        return None


def _status_of(s: Mapping[str, Any], token: str) -> bool:
    sid = s.get("id")
    if sid is not None:
        return str(sid) == token
    return s.get("n") is not None and str(s.get("n")) == token  # a criterion with no id is held by its number


def _row(version: str, current: bool, per: str, group: Sequence[RunFacts], occurrences: int, denominator: int
         ) -> dict[str, Any]:
    """CRV-B5 to CRV-B7: no rate is stated from fewer runs than `rate.min_runs`; the counts stay."""
    ordered = sorted(group, key=lambda r: (r.ended_at, r.thread))
    ends = [{"thread": r.thread, "ended_at": r.ended_at} for r in ordered]
    few = len(group) < params.value(MIN_RUNS)
    return {"version": version, "current": current, "per": per, "runs": len(group), "occurrences": occurrences,
            "denominator": denominator, "rate": round(occurrences / denominator, 3) if denominator and not few else None,
            "first_run": ends[0] if ends else None, "last_run": ends[-1] if ends else None,
            "too_few_runs": few, "engine_versions": sorted({e for r in group for e in r.engines})}


def cluster_rows(runs: Sequence[RunFacts], cluster: Mapping[str, Any], current: str | None) -> list[dict[str, Any]]:
    """CRV-B3 to CRV-B6, CRV-B10, CRV-B11: one row for each version in which a real run reached the cluster's unit,
    and the current version's row, ordered by each version's first run, a current version with no run last. A run
    of several versions is in the row of each, with what its segments of that version recorded."""
    unit = cluster.get("unit")
    if not unit:
        return []
    cause = str(cluster.get("cause") or "")
    token = cause[len(JUDGE):] if cause.startswith(JUDGE) else None
    per = "judgements" if token is not None else "runs"
    members = {str(f) for f in cluster.get("findings") or ()}
    groups: dict[str, list[RunFacts]] = defaultdict(list)
    for r in runs:
        if unit in r.units:
            groups[r.version].append(r)
    if current is not None:
        groups.setdefault(current, [])
    rows: list[dict[str, Any]] = []
    for version, group in groups.items():
        if token is not None:
            js = [j for r in group for j in r.judgements if _unit(j) == unit and any(
                _status_of(s, token) for s in j.get("statuses") or () if isinstance(s, Mapping))]
            den = len(js)
            occ = sum(1 for j in js if any(str(b) == token for b in j.get("blockers") or ()))
        else:
            den = len(group)
            occ = sum(1 for r in group if r.findings & members)
        rows.append(_row(version, version == current, per, group, occ, den))
    rows.sort(key=lambda r: (r["first_run"] is None, (r["first_run"] or {}).get("ended_at", ""),
                             (r["first_run"] or {}).get("thread", ""), r["version"]))
    return rows


def rows(root: Path, spec: WorkflowSpec | None, cluster: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The rows of one cluster, read from its workflow's run logs."""
    return cluster_rows(scan(root, str(cluster["workflow"])), cluster, current_version(spec))


def current_rates(root: Path, workflow: str, spec: WorkflowSpec | None, clusters: Sequence[Mapping[str, Any]],
                  reads: Reads | None = None) -> dict[str, dict[str, Any] | None]:
    """CRV-B14: each cluster's current-version row from one read of the workflow's logs; None for a cluster with no
    unit or a workflow with no current version."""
    current = current_version(spec)
    out: dict[str, dict[str, Any] | None] = {str(c["cluster_id"]): None for c in clusters}
    if current is None or not any(c.get("unit") for c in clusters):
        return out
    runs = scan(root, workflow, reads)
    for c in clusters:
        out[str(c["cluster_id"])] = next((r for r in cluster_rows(runs, c, current) if r["current"]), None)
    return out


def row_text(row: Mapping[str, Any]) -> str:
    """CRV-B8: the version, `n of d` with what is counted, then the rate as a percentage to one decimal place, `no
    runs`, or `too few runs` with the run count and the limit; `rate n/a` when a version of enough runs holds no
    denominator."""
    head = f"{row['version']}: {row['occurrences']} of {row['denominator']} {row['per']}"
    if not row["runs"]:
        tail = "no runs"
    elif row["too_few_runs"]:
        tail = f"too few runs ({row['runs']}, needs {int(params.value(MIN_RUNS))})"
    elif not row["denominator"]:
        tail = "rate n/a"
    else:
        tail = f"{row['occurrences'] / row['denominator'] * 100:.1f}%"
    return f"{head}, {tail}"


def verb_text(row: Mapping[str, Any]) -> str:
    """CRV-B11: the row as `improve rates` prints it: the text of CRV-B8, then the first and the last run of the
    version with the time each ended, the engine versions that ran them, and a mark on the current version."""
    text = row_text(row)
    first, last = row.get("first_run"), row.get("last_run")
    if first and last:
        text += f", first {first['thread']} {first['ended_at']}, last {last['thread']} {last['ended_at']}"
    if row.get("engine_versions"):
        text += ", engine " + ", ".join(row["engine_versions"])
    return text + ("  (current)" if row["current"] else "")


def param() -> dict[str, object]:
    """CRV-B17: the parameter that decides, with its provenance."""
    return params.PARAMS[MIN_RUNS].to_json()


def param_line() -> str:
    """CRV-B17: the parameter as a text line, in the form `report --loop` prints its parameters."""
    p = params.PARAMS[MIN_RUNS]
    return f"param {p.name} = {p.value} ({p.kind}, {p.provenance}, {p.source})"
