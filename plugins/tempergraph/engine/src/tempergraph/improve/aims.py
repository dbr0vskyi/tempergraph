"""What a workflow declares it aims for: `improvement.aims` of `tempergraph.json` (AIM-B1 to AIM-B9).

Every part is optional; a workflow with no block has no aims and the loop measures with the engine's own parameters.
The cost lens reads the targets and unit shares (`cost_findings`, AIM-B3, AIM-B4), the session view each unit's purpose
and share (`unit_lines`, AIM-B6), the artifact view the invariant patterns (`invariant_part`, AIM-B7), and `run --check`
the two warnings (`check_warnings`, AIM-B8, AIM-B9). A cost rule that wants a declared figure in place of an
engine-wide one asks `target` or `unit_share`, and names it in its finding with `declared` (AIM-B5).
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

PATH = "improvement.aims"
TARGETS = ("cost_usd", "wall_minutes", "touches", "met_share")
UNIT_FIELDS = ("purpose", "cost_share")
TOP = ("targets", "units", "invariants")
PURPOSE_CHARS = 200
MAX_PATHS = 50  # AIM-B7: the paths the artifact view lists, in all
STALE_DAYS = 30  # AIM-B9
MET = frozenset({"met", "met_with_open"})  # OUT-B19: the met rate counts both


@dataclass(frozen=True)
class Aims:
    targets: Mapping[str, float] = field(default_factory=dict)
    units: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    invariants: tuple[str, ...] = ()


def _number(v: Any) -> bool:
    return isinstance(v, int | float) and not isinstance(v, bool)


def problems(block: Any) -> list[str]:
    """AIM-B2: each problem of the block as `<full path>: <what is wrong>`; [] for a valid block."""
    if not isinstance(block, Mapping):
        return [f"{PATH}: must be an object with `targets`, `units` and `invariants`, each optional"]
    out = [f"{PATH}.{k}: unknown field" for k in block if k not in TOP]
    targets = block.get("targets", {})
    if not isinstance(targets, Mapping):
        out.append(f"{PATH}.targets: must be an object")
    else:
        for k, v in targets.items():
            where = f"{PATH}.targets.{k}"
            if k not in TARGETS:
                out.append(f"{where}: unknown field")
            elif not _number(v) or v < 0 or (k == "met_share" and v > 1):
                out.append(f"{where}: {v!r} must be a number {'from 0 to 1' if k == 'met_share' else 'of 0 or more'}")
    units = block.get("units", {})
    if not isinstance(units, Mapping):
        out.append(f"{PATH}.units: must map a unit name to an object")
    else:
        for unit, body in units.items():
            where = f"{PATH}.units.{unit}"
            if not isinstance(body, Mapping):
                out.append(f"{where}: must be an object with `purpose` and `cost_share`, each optional")
                continue
            for k, v in body.items():
                if k not in UNIT_FIELDS:
                    out.append(f"{where}.{k}: unknown field")
                elif k == "purpose" and (not isinstance(v, str) or "\n" in v or len(v) > PURPOSE_CHARS):
                    out.append(f"{where}.purpose: must be one line of at most {PURPOSE_CHARS} characters")
                elif k == "cost_share" and (not _number(v) or not 0 < v <= 1):
                    out.append(f"{where}.cost_share: {v!r} must be a number above 0 and at most 1")
    inv = block.get("invariants", [])
    if not isinstance(inv, list) or not all(isinstance(p, str) and p and not p.startswith("/")
                                            and ".." not in Path(p).parts for p in inv):
        out.append(f"{PATH}.invariants: must be a list of glob patterns relative to the repository, with no "
                   "absolute pattern and no `..`")
    return out


def parse(block: Any) -> Aims | None:
    """The block as aims, None when it is absent or has a problem (the manifest check refuses it, AIM-B2)."""
    if block is None or problems(block):
        return None
    return Aims(targets={k: float(v) for k, v in (block.get("targets") or {}).items()},
                units={str(u): dict(b) for u, b in (block.get("units") or {}).items()},
                invariants=tuple(block.get("invariants") or ()))


def read(package_root: Path | None) -> Aims | None:
    """The aims a package declares in its `tempergraph.json`, None when it declares none or cannot be read."""
    if package_root is None:
        return None
    try:
        doc = json.loads((Path(package_root) / "tempergraph.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    improvement = doc.get("improvement") if isinstance(doc, dict) else None
    return parse(improvement.get("aims")) if isinstance(improvement, dict) else None


def of(spec: Any) -> Aims | None:
    return read(getattr(spec, "package_root", None))


# -- the helpers a cost rule uses (AIM-B5) ------------------------------------------------------------------


def target(aims: Aims | None, name: str) -> float | None:
    """A declared per-run target (`cost_usd`, `wall_minutes`, `touches`, `met_share`), None when not declared."""
    return None if aims is None else aims.targets.get(name)


def unit_share(aims: Aims | None, unit: str) -> float | None:
    """A unit's declared share of a run's cost, None when not declared."""
    v = (aims.units.get(unit) or {}).get("cost_share") if aims is not None else None
    return float(v) if v is not None and _number(v) else None


def declared(field_path: str, value: float) -> dict[str, Any]:
    """AIM-B5: the provenance of a finding a declared aim decided."""
    return {"source": "declared", "field": f"{PATH}.{field_path}", "value": value}


def engine_default(*names: str) -> dict[str, Any]:
    """AIM-B5: the provenance of a finding the engine's own parameters decided (IMD-B23)."""
    return {"source": "default_no_data", "params": list(names)}


# -- the cost lens (AIM-B3, AIM-B4) -------------------------------------------------------------------------


def cost_findings(aims: Aims | None, run_costs: Sequence[float], run_walls: Sequence[float],
                  unit_costs: Mapping[str, float], scale: float) -> list[dict[str, Any]]:
    """The cost lens's findings that declared aims decide: `run_costs` and `run_walls` (minutes) per run of the
    window, `unit_costs` per unit over the window, `scale` the window's factor to 30 days."""
    if aims is None:
        return []
    out: list[dict[str, Any]] = []
    cost = target(aims, "cost_usd")
    if cost is not None and run_costs:
        mean = sum(run_costs) / len(run_costs)
        if mean > cost:
            out.append({"rule": "run_over_target", "unit": None, "mean_usd": round(mean, 4),
                        "monthly_saving_usd": round((mean - cost) * len(run_costs) * scale, 2),
                        "basis": "reported, else estimated", "provenance": declared("targets.cost_usd", cost)})
    wall = target(aims, "wall_minutes")
    walls = [w for w in run_walls if w is not None]
    if wall is not None and walls:
        mean = sum(walls) / len(walls)
        if mean > wall:
            out.append({"rule": "wall_over_target", "unit": None, "mean_minutes": round(mean, 1),
                        "monthly_saving_usd": None, "provenance": declared("targets.wall_minutes", wall)})
    total = sum(unit_costs.values())
    for unit, spent in sorted(unit_costs.items()):
        share = unit_share(aims, unit)
        if share is None or not total or spent / total <= share:
            continue
        out.append({"rule": "unit_over_share", "unit": unit, "share": round(spent / total, 3),
                    "monthly_saving_usd": round((spent / total - share) * total * scale, 2),
                    "basis": "reported, else estimated", "provenance": declared(f"units.{unit}.cost_share", share)})
    return out


# -- the reviewers (AIM-B6, AIM-B7) -------------------------------------------------------------------------


def unit_block(aims: Aims | None, unit: str) -> dict[str, Any]:
    """AIM-B6: the purpose and share a unit declares, for its declaration; {} when it declares neither."""
    body = (aims.units.get(unit) or {}) if aims is not None else {}
    return {k: body[k] for k in UNIT_FIELDS if k in body}


def invariant_matches(aims: Aims | None, repo: Path | None) -> dict[str, list[str]]:
    """AIM-B7, AIM-B8: each declared pattern and the repository-relative paths of the files it matches."""
    if aims is None or repo is None:
        return {}
    out: dict[str, list[str]] = {}
    for pattern in aims.invariants:
        try:
            out[pattern] = sorted(p.relative_to(repo).as_posix() for p in Path(repo).glob(pattern) if p.is_file())
        except (OSError, ValueError):
            out[pattern] = []
    return out


def invariant_part(matches: Mapping[str, Sequence[str]]) -> str:
    """AIM-B7: the text of the artifact view's part, at most `MAX_PATHS` paths in all; "" with no pattern."""
    if not matches:
        return ""
    lines = ["The target repository declares its boundaries in the files these patterns match:"]
    left = MAX_PATHS
    for pattern, paths in matches.items():
        shown = list(paths)[:max(0, left)]
        left -= len(shown)
        more = f" and {len(paths) - len(shown)} more" if len(paths) > len(shown) else ""
        lines.append(f"{pattern}: {', '.join(shown) or '(no file)'}{more}")
    return "\n".join(lines)


# -- run --check (AIM-B8, AIM-B9) ---------------------------------------------------------------------------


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


def wall_minutes(root: Path, workflow: str, thread: str) -> float | None:
    """The minutes a thread's segments ran, from its run log, waits between segments left out."""
    from tempergraph.observe.rows import run_row
    from tempergraph.store.layout import run_dir

    log = run_dir(root, workflow, thread.split("/", 1)[-1]) / "run.jsonl"
    recs = _jsonl(log)
    segments = sorted({int(r.get("segment") or 0) for r in recs if r.get("kind") == "run_exit"})
    walls = [(run_row(log, recs, s) or {}).get("wall_s") for s in segments] if segments else []
    got = [float(w) for w in walls if isinstance(w, int | float)]
    return round(sum(got) / 60, 3) if got else None


def recent_runs(root: Path, workflow: str, now: datetime | None = None, days: int = STALE_DAYS
                ) -> list[dict[str, Any]]:
    """Per finished thread of the workflow whose last final exit is in the last `days`: cost, wall minutes,
    touches and outcome verdict, summed over its segments."""
    since = ((now or datetime.now(UTC)) - timedelta(days=days)).isoformat()
    rows = [r for r in _jsonl(root / "ledger.jsonl") if r.get("kind") == "run_segment" and r.get("workflow") == workflow
            and not r.get("suite_trial")]  # EVS-B41
    by: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        by.setdefault(str(r.get("thread_id")), []).append(r)
    out = []
    for thread, segs in by.items():
        last = segs[-1]
        if int(last.get("exit_code") or 0) not in (0, 4, 5) or str(last.get("ts") or "") < since:
            continue
        cost = sum(float((s.get("cost") or {}).get("reported") or 0) + float((s.get("cost") or {})
                                                                            .get("estimated_only") or 0) for s in segs)
        touches = sum(int(n) for s in segs for cls in ("rescue", "steer")
                      for n in (((s.get("supervision") or {}).get("touches") or {}).get(cls) or {}).values()
                      if isinstance(n, int))
        out.append({"thread": thread, "cost_usd": cost, "wall_minutes": wall_minutes(root, workflow, thread),
                    "touches": touches, "verdict": (last.get("outcome") or {}).get("verdict"),
                    "left_out": bool((last.get("outcome") or {}).get("left_out"))})
    return out


def check_warnings(spec: Any, repo: Path | None, root: Path | None,
                   now: datetime | None = None) -> list[dict[str, Any]]:
    """AIM-B8, AIM-B9: the warnings `run --check` adds for a workflow's aims; [] with no block."""
    aims = of(spec)
    if aims is None:
        return []
    out: list[dict[str, Any]] = []
    for pattern, paths in invariant_matches(aims, repo).items():
        if not paths:
            out.append({"code": "aims_invariant_unmatched", "unit": None,
                        "message": f"{PATH}.invariants pattern {pattern!r} matches no file of this repository"})
    runs = recent_runs(root, spec.name, now) if root is not None else []
    if not runs:
        return out
    for name in ("cost_usd", "wall_minutes", "touches"):
        t = target(aims, name)
        if t is not None and not any(r[name] is not None and r[name] <= t for r in runs):
            out.append({"code": "aims_target_stale", "unit": None,
                        "message": f"{PATH}.targets.{name} {t:g}: no run in the last {STALE_DAYS} days came under it"})
    share = target(aims, "met_share")
    reached = [r for r in runs if r["verdict"] not in (None, "not_reached")]
    if share is not None and reached and sum(1 for r in reached if r["verdict"] in MET and not r["left_out"]) / len(reached) < share:
        out.append({"code": "aims_target_stale", "unit": None,
                    "message": f"{PATH}.targets.met_share {share:g}: the runs of the last {STALE_DAYS} days met "
                               "their outcome less often"})
    return out
