"""Case sets, paired trials, the A/A noise floor and the trial caps (PRP-B17, PRP-B4, PRP-B12, PRP-B18, PRP-B21, PRP-B8, PRP-B22, B5 to B7, B9;
plan T12.6).

Release 1 (ADR `first-release-is-simple-trusted-workflows-on-one-machine` S4): before `batch` exists, each case runs as one engine child run at a time, arm A (the
base package) then arm B (the patched copy), each in its own engine worktree at the case's base commit
(`run.worktree.base = ref:<base>`), with `--dry-run` so the loop files nothing for them. A case that stops at
a pause is a tie (PRP open question default). A trial writes no code: only the proposer writes, on its own
branch (OVR-B16). Trial child runs are ordinary threads with `origin: trial`, so their spend is logged per session
like any run and joins no workflow run's cost line (PRP-AC6).
"""

from __future__ import annotations

import json
import math
import re
import shutil
import tempfile
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.contracts import WorkflowSpec, counts_as_met
from tempergraph.docs import read_json, write_json
from tempergraph.improve import params
from tempergraph.store.layout import now_iso, run_dir

TARGET = re.compile(r"^(first_pass_yield|gate_pass|criterion_met|run_cost|outcome_met|label_agreement)"
                    r"(?:\(([A-Za-z0-9_.-]+)(?:,\s*([A-Za-z0-9_.-]+))?\))?$")
JUDGE_GRADED = frozenset({"gate_pass", "criterion_met", "outcome_met"})
DECISIONS = ("shown_better", "not_shown", "regressed", "aborted", "not_comparable")


class TrialRefused(ValueError):
    """Refused before spend (exit 2)."""


# -- case sets (PRP-B17) ------------------------------------------------------------------------------------

@dataclass(frozen=True, kw_only=True)
class TrialCase:
    case_id: str
    base: str
    request: str
    expected_scope: str = ""
    origin: str = "authored"
    reviewed_by: str | None = None


def case_set(spec: WorkflowSpec) -> tuple[list[TrialCase], str]:
    """The package's `evals/cases.json`, reviewed cases only (harvested ones need `reviewed_by`)."""
    root = spec.package_root
    path = root / "evals" / "cases.json" if root is not None else None
    if path is None or not path.is_file():
        return [], ""
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return [], ""
    rows = doc.get("cases") if isinstance(doc, dict) else doc
    out = []
    for r in rows or []:
        cid = r.get("case_id") or r.get("id") if isinstance(r, dict) else None  # PKG-B25's minimal set uses `id`
        if not isinstance(r, dict) or not cid:
            continue
        c = TrialCase(case_id=str(cid), base=str(r.get("base") or "HEAD"), request=str(r.get("request") or ""),
                      expected_scope=str(r.get("expected_scope") or ""), origin=str(r.get("origin") or "authored"),
                      reviewed_by=r.get("reviewed_by"))
        if c.origin.startswith("harvested:") and not c.reviewed_by:
            continue
        out.append(c)
    import hashlib

    digest = hashlib.sha256(json.dumps([c.__dict__ for c in out], sort_keys=True).encode()).hexdigest()[:16]
    return out, digest


def in_sample(c: TrialCase, cluster_threads: Sequence[str]) -> bool:
    """A case harvested from a run of the proposal's cluster (PRP-B17)."""
    if not c.origin.startswith("harvested:"):
        return False
    run = c.origin.split(":", 1)[1]
    return any(run == t or run.startswith(t + "#") for t in cluster_threads)


# -- the decision rule (PRP-B18, PRP-B19, PRP-B20, ADR `paired-trial-on-a-fixed-case-set`) ------------------------------------------------------------------

def sign_count(n: int, alpha: float | None = None) -> int | None:
    """The fewest wins of `n` non-tied pairs with a one-sided sign-test p ≤ alpha (research `self-improvement-gap-analysis` F3); None if none."""
    alpha = params.value("trial.alpha") if alpha is None else alpha
    for k in range(n + 1):
        p = sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n
        if p <= alpha:
            return k
    return None


def decide(pairs: Sequence[Mapping[str, Any]], guards: Sequence[Mapping[str, Any]],
           noise_floor: float | str = "unknown", *, aborted: bool = False) -> dict[str, Any]:
    out_pairs = [p for p in pairs if not p.get("in_sample")]
    wins = sum(1 for p in out_pairs if p["result"] == "win")
    losses = sum(1 for p in out_pairs if p["result"] == "loss")
    ties = sum(1 for p in out_pairs if p["result"] == "tie")
    n = wins + losses
    counts = {"wins": wins, "losses": losses, "ties": ties, "in_sample": len(pairs) - len(out_pairs)}
    warnings = []
    if isinstance(noise_floor, int | float) and noise_floor > params.value("trial.noisy_floor"):
        warnings.append("noisy_case_set")
    base = {"counts": counts, "warnings": warnings, "need": sign_count(n) if n else None}
    if aborted:
        return {**base, "decision": "aborted", "reason": "cap_reached"}
    need = sign_count(n)
    if any(g["state"] == "failed" for g in guards):
        return {**base, "decision": "regressed", "reason": "guard:" + ",".join(g["name"] for g in guards
                                                                             if g["state"] == "failed")}
    if need is not None and n >= params.value("trial.min_pairs") and losses >= need:
        return {**base, "decision": "regressed", "reason": "losses"}
    if n < params.value("trial.min_pairs"):
        return {**base, "decision": "not_shown", "reason": "too_few_pairs"}
    if need is not None and wins >= need:
        return {**base, "decision": "shown_better", "reason": None}
    return {**base, "decision": "not_shown", "reason": None}


def guard_states(a: Mapping[str, float], b: Mapping[str, float]) -> list[dict[str, Any]]:
    """The default guards: run cost +15%, outcome met −1 case, check pass −1 case, gate escapes +1."""
    out = []
    cost_a, cost_b = float(a.get("cost") or 0), float(b.get("cost") or 0)
    limit = cost_a * (1 + params.value("trial.guard_cost"))
    out.append({"name": "run_cost", "a": round(cost_a, 4), "b": round(cost_b, 4),
                "state": "failed" if cost_a > 0 and cost_b > limit else "held"})
    for name, key, margin, worse in (("outcome_met", "outcome_met", "trial.guard_outcome_cases", -1),
                                     ("check_pass", "check_pass", "trial.guard_check_cases", -1),
                                     ("gate_escapes", "escapes", "trial.guard_escapes", 1)):
        va, vb = float(a.get(key) or 0), float(b.get(key) or 0)
        bad = (vb - va) * worse >= params.value(margin)
        out.append({"name": name, "a": va, "b": vb, "state": "failed" if bad else "held"})
    return out


# -- metrics of one child run --------------------------------------------------------------------------------

def parse_target(target: str) -> tuple[str, str | None, str | None]:
    m = TARGET.match(target.replace(" ", ""))
    if not m:
        raise TrialRefused(f"target {target!r} is not one of first_pass_yield(unit), gate_pass(unit), "
                           "criterion_met(unit, id), run_cost, outcome_met, label_agreement(gate)")
    return m.group(1), m.group(2), m.group(3)


def _records(root: Path, workflow: str, task: str) -> list[dict[str, Any]]:
    from tempergraph.run.events import records

    return records(run_dir(root, workflow, task) / "run.jsonl")


def run_cost(recs: Sequence[Mapping[str, Any]]) -> float:
    ex: Mapping[str, Any] = next((r for r in reversed(recs) if r.get("kind") == "run_exit"), {})
    c = ex.get("cost") or {}
    reported = float(c.get("reported") or 0)
    return reported + float(c.get("estimated_only") or 0) if reported else float(c.get("estimated") or 0)


def measures(recs: Sequence[Mapping[str, Any]], metric: str, unit: str | None, crit: str | None) -> dict[str, Any]:
    """The target value of one child run and the guard inputs; higher is better except `run_cost`."""
    ex: Mapping[str, Any] = next((r for r in reversed(recs) if r.get("kind") == "run_exit"), {})
    paused = ex.get("exit_code") == 3
    gates = [r for r in recs if r.get("kind") == "gate" and (unit is None or r.get("unit") == unit)]
    value: float | None
    if metric == "first_pass_yield":
        value = 1.0 if gates and gates[0].get("verdict") == "PROCEED" else 0.0
    elif metric == "gate_pass":
        value = sum(g.get("verdict") == "PROCEED" for g in gates) / len(gates) if gates else 0.0
    elif metric == "criterion_met":
        j: Mapping[str, Any] = next((r for r in reversed(recs) if r.get("kind") == "judgement" and r.get("unit") == unit), {})
        value = 1.0 if any(s.get("id") == crit and s.get("status") == "MET" for s in j.get("statuses") or []) else 0.0
    elif metric == "run_cost":
        value = run_cost(recs)
    elif metric == "outcome_met":
        oc: Mapping[str, Any] = next((r for r in reversed(recs) if r.get("kind") == "outcome"), {})
        value = 1.0 if counts_as_met(oc) else 0.0
    else:
        value = None
    o: Mapping[str, Any] = next((r for r in reversed(recs) if r.get("kind") == "outcome"), {})
    checks = [r for r in recs if r.get("kind") == "check"]
    proceeded: set[str] = set()
    escapes = 0
    for g in (r for r in recs if r.get("kind") == "gate"):
        if g.get("verdict") == "PROCEED":
            proceeded.add(str(g.get("unit")))
        elif g.get("verdict") == "BACK":
            escapes += 1 if any(str(r.get("unit")) in proceeded for r in recs
                                if r.get("kind") == "unit_entered" and r.get("entered_from") == f"back:{g.get('unit')}"
                                and int(r.get("seq") or 0) > int(g.get("seq") or 0)) else 0
    return {"value": value, "paused": paused, "cost": run_cost(recs),
            "outcome_met": 1.0 if counts_as_met(o) else 0.0,
            "check_pass": 1.0 if checks and all(c.get("result") == "PASS" for c in checks) else 0.0,
            "escapes": float(escapes), "exit_code": ex.get("exit_code")}


def pair_result(metric: str, a: Mapping[str, Any], b: Mapping[str, Any]) -> str:
    if a.get("paused") or b.get("paused") or a.get("value") is None or b.get("value") is None:
        return "tie"  # a case that stops at a pause is a tie
    va, vb = float(a["value"]), float(b["value"])
    if abs(va - vb) < 1e-9:
        return "tie"
    better = vb < va if metric == "run_cost" else vb > va
    return "win" if better else "loss"


# -- records and caps ----------------------------------------------------------------------------------------

def trials_dir(root: Path) -> Path:
    return root / "improve" / "trials"


def save(root: Path, rec: Mapping[str, Any]) -> None:
    write_json(trials_dir(root) / f"{rec['trial_id']}.json", dict(rec))


def load_trial(root: Path, trial_id: str) -> dict[str, Any]:
    if not re.match(r"^[A-Za-z0-9_-]{1,64}$", trial_id):
        raise TrialRefused(f"{trial_id!r} is not a trial id")
    path = trials_dir(root) / f"{trial_id}.json"
    if not path.is_file():
        raise TrialRefused(f"no trial {trial_id}")
    return dict(read_json(path, "trial"))


def all_trials(root: Path) -> list[dict[str, Any]]:
    d = trials_dir(root)
    out = []
    for p in sorted(d.glob("*.json")) if d.is_dir() else []:
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return out


def _improvement(spec: WorkflowSpec) -> dict[str, Any]:
    root = spec.package_root
    try:
        doc = json.loads((root / "tempergraph.json").read_text(encoding="utf-8")) if root else {}
    except (OSError, ValueError):
        return {}
    return dict(doc.get("improvement") or {}) if isinstance(doc, dict) else {}


def _given(*sources: Mapping[str, Any] | None, key: str) -> float | None:
    """The first number from 0 that a source gives for `key` (a given 0 is a cap, LLIM-B1), else None."""
    for src in sources:
        v = (src or {}).get(key)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0:
            return float(v)
    return None


def caps(spec: WorkflowSpec, requested: float | None, limits: Mapping[str, Any] | None = None
         ) -> tuple[float | None, float | None]:
    """`(per, monthly)`: the given `limits`, else the package's `improvement` value (the lowest rank, LLIM-B2), else
    None (no built-in cap, PRP-B7). `per` is the lower of itself and `requested` where both are given, `requested`
    alone where only it is."""
    imp = _improvement(spec)
    per = _given(limits, imp, key="trial_cap_usd")
    monthly = _given(limits, imp, key="monthly_trial_cap_usd")
    if requested is not None:
        per = float(requested) if per is None else min(per, float(requested))
    return per, monthly


def month_spend(root: Path, workflow: str, now: datetime | None = None) -> float:
    since = ((now or datetime.now(UTC)) - timedelta(days=30)).isoformat()
    return sum(float((t.get("spend") or {}).get("total") or 0) for t in all_trials(root)
               if t.get("workflow") == workflow and str(t.get("at") or "") >= since)


def noise_floor(root: Path, workflow: str, digest: str) -> float | str:
    aa = [t for t in all_trials(root) if t.get("kind") == "aa" and t.get("workflow") == workflow
          and t.get("case_set_digest") == digest]
    return aa[-1].get("noise_floor", "unknown") if aa else "unknown"


# -- running arms --------------------------------------------------------------------------------------------

ArmRunner = Callable[[WorkflowSpec, TrialCase, str, str], list[dict[str, Any]]]


@dataclass(kw_only=True)
class ChildRuns:
    """Runs one case of one arm as an engine child run in `repo`, at the case's base, dry-run."""

    repo: Path
    registry: Any
    settings: Callable[..., Any] | None = None
    tasks: list[str] = field(default_factory=list)

    def __call__(self, spec: WorkflowSpec, case: TrialCase, arm: str, trial_id: str) -> list[dict[str, Any]]:
        from tempergraph.run.runner import RunSettings, start
        from tempergraph.store.layout import state_root_path

        task = re.sub(r"[^A-Za-z0-9._-]", "-", f"tr-{trial_id[:10]}-{case.case_id}-{arm}")[:64]
        base = case.base if case.base.startswith("ref:") else f"ref:{case.base}"
        rs = RunSettings(origin="trial", dry_run=True, workspace="worktree",
                         flags={"run.worktree.base": base}, caller={"kind": "engine", "decided_by": "engine"})
        if self.settings is not None:
            rs = self.settings(rs)
        start(spec, task, {"request": case.request}, self.repo, self.registry, rs)
        self.tasks.append(task)
        return _records(state_root_path(self.repo), spec.name, task)


def _load(path: Path) -> WorkflowSpec:
    from tempergraph.package.loader import load

    return load(path)


def _judge_ready(root: Path, spec: WorkflowSpec, gate: str) -> tuple[bool, str]:
    """PRP-B18, PRP-B19, PRP-B20: a judge-graded target needs FBK `reliable` and JCL `accepted` for that gate's judge."""
    from tempergraph.improve import calibration as cal
    from tempergraph.improve import reliability as rel

    try:
        accepted = cal.has_score(spec, gate, root)
        grade = rel.report(root, spec.name, [gate], lambda g, b: cal.passing(spec, g))[0]["grade"]
    except (cal.CalibrationError, OSError, ValueError):
        return False, "unscored"
    if grade != "reliable":
        return False, f"judge {gate} is {grade} (FBK)"
    if not accepted:
        return False, f"judge {gate} is not accepted (JCL)"
    return True, ""


def trial(root: Path, spec: WorkflowSpec, proposal_id: str, run_arm: ArmRunner, *, target: str | None = None,
          cap_usd: float | None = None, now: datetime | None = None, judge_executor: Any = None,
          limits: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """`improve trial`: both arms on the case set, then the decision. Refusals spend nothing."""
    from tempergraph.improve import calibration as cal
    from tempergraph.improve import proposals as prp

    rec = prp.load_proposal(root, proposal_id)
    if rec.get("state") not in ("drafted", "not_shown", "aborted", "not_comparable"):
        raise TrialRefused(f"proposal {proposal_id} is {rec.get('state')}; only a drafted proposal is trialled")
    if rec.get("review_only"):
        raise TrialRefused("a widening tools proposal is opened for review, never trialled alone (ADR `a-person-may-grant-a-step-tools-for-a-run`)")
    unit = (rec.get("cluster") or {}).get("unit")
    judged = bool(unit) and unit in cal.judged_gates(spec)
    if rec.get("side") == "grader":
        target = target or f"label_agreement({unit})"
    target = target or (f"first_pass_yield({unit})" if unit and not judged else "run_cost")
    metric, tunit, crit = parse_target(target)
    if "weakening" in (rec.get("classes") or []) and metric not in ("label_agreement",):
        raise TrialRefused("a weakening proposal is trialled on grader metrics only (PRP-B2)")
    gates: list[str] = []
    if metric in JUDGE_GRADED:
        gates = ["outcome" if metric == "outcome_met" else str(tunit)]
    elif metric == "first_pass_yield":  # TGT-B1: with no unit named it counts the first gate of any unit
        every = cal.judged_gates(spec)
        gates = every if tunit is None else [tunit] if tunit in every else []
    for gate in gates:
        ok, why = _judge_ready(root, spec, gate)
        if not ok:
            fix = "evals bar" if "not accepted" in why else "labels grades"
            raise TrialRefused(f"judge-graded target refused before spend: gate {gate}: {why}; "
                               f"see `{fix} {spec.name}`; run_cost stays open as a target")
    per_cap, monthly = caps(spec, cap_usd, limits)
    if monthly is not None and month_spend(root, spec.name, now) >= monthly:
        raise TrialRefused(f"monthly trial cap ${monthly:.0f} reached for {spec.name}")
    if prp.package_digest(spec.package_root) != rec.get("base_digest"):  # type: ignore[arg-type]
        raise TrialRefused("stale_base: the package changed since the proposal; rerun the proposer")
    tid = uuid.uuid4().hex[:12]
    out: dict[str, Any] = {"schema_version": 1, "kind": "trial", "trial_id": tid, "proposal_id": proposal_id,
                           "workflow": spec.name, "target_metric": target, "at": (now or datetime.now(UTC)).isoformat()}
    if metric == "label_agreement":
        if judge_executor is None:
            raise TrialRefused("a label_agreement trial needs the gate's judge executor")
        capped: dict[str, Any] = {} if per_cap is None else {"cap_usd": per_cap}
        return trial_grader(root, spec, proposal_id, judge_executor, gate=str(tunit), now=now, **capped)
    cases, digest = case_set(spec)
    if not cases:
        raise TrialRefused("no reviewed case set (evals/cases.json)")
    out["case_set_digest"] = digest
    out["noise_floor"] = noise_floor(root, spec.name, digest)
    rec["state"], rec["trial_id"] = "trialling", tid
    prp.save(root, rec)
    pairs: list[dict[str, Any]] = []
    spend = {"A": 0.0, "B": 0.0}
    sums = {"A": {"cost": 0.0, "outcome_met": 0.0, "check_pass": 0.0, "escapes": 0.0},
            "B": {"cost": 0.0, "outcome_met": 0.0, "check_pass": 0.0, "escapes": 0.0}}
    aborted = False
    threads = list((rec.get("cluster") or {}).get("threads") or [])
    with tempfile.TemporaryDirectory(prefix="tg-trial-") as tmp:
        assert spec.package_root is not None
        b_root = prp.apply_patch(spec.package_root, str(rec.get("patch") or ""), Path(tmp) / spec.package_root.name)
        for case in cases:
            if per_cap is not None and spend["A"] + spend["B"] >= per_cap:
                aborted = True  # PRP-B7: no further case starts; the pairs so far are kept
                break
            got = {}
            for arm, path in (("A", spec.package_root), ("B", b_root)):
                arm_spec = _load(path)  # loaded afresh per arm: callables resolve against this arm's code
                recs = run_arm(arm_spec, case, arm, tid)
                got[arm] = measures(recs, metric, tunit, crit)
                spend[arm] += got[arm]["cost"]
                for k in sums[arm]:
                    sums[arm][k] += float(got[arm][k])
            pairs.append({"case": case.case_id, "a": got["A"]["value"], "b": got["B"]["value"],
                          "result": pair_result(metric, got["A"], got["B"]), "in_sample": in_sample(case, threads),
                          "stopped": bool(got["A"]["paused"] or got["B"]["paused"])})
        _load(spec.package_root)  # the import map points at the live package again
    guards = guard_states(sums["A"], sums["B"])
    out.update(pairs=pairs, guards=guards, spend={**{k: round(v, 6) for k, v in spend.items()},
                                                  "total": round(spend["A"] + spend["B"], 6), "cap": per_cap})
    out.update(decide(pairs, guards, out["noise_floor"], aborted=aborted))
    save(root, out)
    rec["state"] = out["decision"]
    if pairs:
        rec["untried"] = False  # LOP-B7: never set back
    prp.save(root, rec)
    return out


def trial_grader(root: Path, spec: WorkflowSpec, proposal_id: str, executor: Any, *, gate: str | None = None,
                 now: datetime | None = None, cap_usd: float | None = None) -> dict[str, Any]:
    """PRP-B5 for a grader proposal: per calibration case, the share of labelled criteria whose judged status
    class matches the label, A against B. Under `cap_usd`, arm B gets what arm A leaves, and a trial with a partial
    score ends `aborted` (PRP-B7, LOP-B5)."""
    from tempergraph.improve import calibration as cal
    from tempergraph.improve import proposals as prp

    rec = prp.load_proposal(root, proposal_id)
    if rec.get("state") not in ("drafted", "not_shown", "aborted", "not_comparable"):
        raise TrialRefused(f"proposal {proposal_id} is {rec.get('state')}")
    gate = gate or str((rec.get("cluster") or {}).get("unit"))
    assert spec.package_root is not None
    tid = uuid.uuid4().hex[:12]
    out: dict[str, Any] = {"schema_version": 1, "kind": "trial", "trial_id": tid, "proposal_id": proposal_id,
                           "workflow": spec.name, "target_metric": f"label_agreement({gate})",
                           "at": (now or datetime.now(UTC)).isoformat(), "noise_floor": "unknown"}
    with tempfile.TemporaryDirectory(prefix="tg-trial-") as tmp:
        b_root = prp.apply_patch(spec.package_root, str(rec.get("patch") or ""), Path(tmp) / spec.package_root.name)
        live_evals, b_evals = spec.package_root / "evals", b_root / "evals"  # PCI-B4: both arms hold the cases before
        if b_evals.exists():
            shutil.rmtree(b_evals)
        if live_evals.is_dir():
            shutil.copytree(live_evals, b_evals)
        scored: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
        held: dict[str, tuple[list[Any], list[dict[str, Any]]]] = {}
        for arm, path in (("A", spec.package_root), ("B", b_root)):
            arm_spec = _load(path)
            try:
                held[arm] = cal.usable(arm_spec, gate)
                left = None if cap_usd is None else \
                    cap_usd - (float(scored["A"][0]["usage"]["cost_usd"]) if "A" in scored else 0.0)
                scored[arm] = (cal.score(arm_spec, gate, executor, repeats=1, variants=(), write=False, cap_usd=left),
                               {u.case.case_id: u.labels for u in held[arm][0]})
            except cal.CalibrationError as exc:
                raise TrialRefused(str(exc)) from exc
        _load(spec.package_root)
    out["case_set_digest"] = cal.case_set_digest(held["A"][0])  # PCI-B12: the cases arm A scores before the patch
    a_labels = scored["A"][1]
    b_labels = scored["B"][1]
    b_why = {s["case"]: s.get("why") for s in held["B"][1]}
    paired: set[str] = set()
    lost: list[dict[str, str]] = []
    for u in sorted(held["A"][0], key=lambda u: u.case.case_id):  # PCI-B14: arm B must hold every label of arm A
        cid = u.case.case_id
        if cid in b_labels and set(a_labels[cid]) <= set(b_labels[cid]):
            paired.add(cid)
            continue
        why = b_why.get(cid)
        if why in ("invalid", "candidate", "fixture_changed", "labels_stale"):
            lost.append({"case": cid, "why": str(why)})
        else:
            lost.append({"case": cid, "why": "labels_stale" if cid in b_labels else "other"})
    if lost:  # PCI-B9: listed, never counted (PCI-B11)
        out["unscorable"] = {"count": len(lost), "cases": lost}

    def agreement(arm: str) -> dict[str, float]:
        res, _ = scored[arm]
        out_: dict[str, float] = {}
        for r in res["results"]:
            lab = a_labels.get(r["case"]) or {}  # both arms over arm A's labels
            if not lab or r["case"] not in paired:
                continue
            same = [cal._klass(str(r["statuses"].get(c, cal.DISCARDED))) == cal._klass(e) for c, e in lab.items()]
            out_[r["case"]] = sum(same) / len(same)
        return out_

    a, b = agreement("A"), agreement("B")
    pairs = [{"case": c, "a": a[c], "b": b[c], "result": pair_result("label_agreement", {"value": a[c]},
                                                                     {"value": b[c]}), "in_sample": False}
             for c in sorted(set(a) & set(b))]
    spend = {"A": scored["A"][0]["usage"]["cost_usd"], "B": scored["B"][0]["usage"]["cost_usd"]}
    out.update(pairs=pairs, guards=[], spend={**spend, "total": round(spend["A"] + spend["B"], 6)})
    out.update(decide(pairs, [], aborted=any(scored[arm][0].get("partial") for arm in scored)))
    if int((out.get("unscorable") or {}).get("count") or 0) > 0:  # TCO-B1: a lost case leaves the arms not comparable
        out.update(decision="not_comparable", reason="unscorable_cases")
    save(root, out)
    rec["state"], rec["trial_id"] = out["decision"], tid
    if pairs:
        rec["untried"] = False  # LOP-B7: never set back
    prp.save(root, rec)
    return out


RESULT_MARKER = "<!-- tg-agent: kind=result agent=loop -->"  # CONTRIBUTING.md 5.1
RESULT_FOOTER = "---\n_Generated by [Claude Code](https://claude.ai/code)_"


UNSCORABLE_REASONS = ("invalid", "candidate", "fixture_changed", "labels_stale", "other")


def unscorable_line(trial: Mapping[str, Any]) -> str | None:
    """PCI-B16: `Unscorable cases: <count> (<why> <n>, ...).` from a trial's `unscorable` listing, reasons in the
    order of the closed set, no case id; none for a trial that lists no case."""
    listing = trial.get("unscorable") or {}
    cases = listing.get("cases") or []
    count = int(listing.get("count") or 0)
    if not count:
        return None
    seen = [str(c.get("why")) if str(c.get("why")) in UNSCORABLE_REASONS else "other" for c in cases]
    parts = ", ".join(f"{w} {seen.count(w)}" for w in UNSCORABLE_REASONS if w in seen)
    return f"Unscorable cases: {count}" + (f" ({parts})" if parts else "") + "."


def result_text(t: Mapping[str, Any]) -> str:
    """PRP-B25: the trial's decision and figures in the agent comment format; ids, enums and numbers, no run text."""
    from tempergraph.improve.loop_text import noat, place_line

    c = t.get("counts") or {}
    spend = t.get("spend") or {}
    guards = ", ".join(f"{noat(g.get('name'))} {noat(g.get('state'))}" for g in t.get("guards") or []
                       if noat(g.get("name"))) or "none"  # LIT-B2: a value that holds `@` is left out
    reason = f" ({noat(t.get('reason'))})" if noat(t.get("reason")) else ""
    metric = f" on `{noat(t.get('target_metric'))}`" if noat(t.get("target_metric")) else ""
    rows = [RESULT_MARKER, f"**Result:** trial `{noat(t.get('trial_id'))}` of proposal `{noat(t.get('proposal_id'))}`: "
            f"{noat(t.get('decision'))}{reason}{metric}.", "",
            f"Pairs: {c.get('wins', 0)} wins, {c.get('losses', 0)} losses, {c.get('ties', 0)} ties out of sample; "
            f"{c.get('in_sample', 0)} in-sample pairs reported apart.",
            *([line] if (line := unscorable_line(t)) else []),
            f"Guards: {guards}.",
            f"Noise floor: {t.get('noise_floor')}. Spend: ${float(spend.get('total') or 0):.2f}.", "",
            "The loop never merges; a person decides.", "", RESULT_FOOTER]
    return place_line("\n".join(rows))  # LIT-B1: the marker stays first (CONTRIBUTING.md 5.1), the line is second


def comment_result(root: Path, trial: Mapping[str, Any], host: Any, *, autonomy: str, thread: str = "",
                   rows: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """PRP-B25: one `result` comment on each issue of the trialled proposal's cluster, in any decision, at autonomy
    `file` or above; none at `record`. A host that cannot be reached leaves the comment in the outbox (SIL-B19) and the
    trial record untouched. Each comment is a report (LFS-B16): it leaves a row in the ledger of reports, `sent` or
    `waiting`, and the rows are added to `rows` when given; a ledger that cannot be written changes nothing sent."""
    from tempergraph.improve import filing, reports
    from tempergraph.improve import proposals as prp
    from tempergraph.improve.codehost import CodeHostError

    if autonomy not in ("file", "propose", "trial"):
        return []
    try:
        rec = prp.load_proposal(root, str(trial.get("proposal_id")))
    except prp.ProposalError:
        return []
    text = result_text(trial)
    out: list[dict[str, Any]] = []
    for ref in dict.fromkeys(r for r in map(prp.issue_ref, (rec.get("cluster") or {}).get("issues") or []) if r):
        p = {"op": "comment", "repo": ref[0], "number": ref[1], "body": text,
             "fingerprint": reports.result_fingerprint(trial.get("trial_id"), ref[0], ref[1]),
             "report": reports.RESULT, "cause": reports.RESULT_CAUSE}  # the listing names its kind while it waits
        try:
            out.append({"op": "commented", "url": filing._deliver(host, p), "repo": ref[0], "number": ref[1]})
        except CodeHostError:
            filing.Outbox.at(root).add(p)
            out.append({"op": "queued", "repo": ref[0], "number": ref[1]})
    try:  # LFS-B16: after the sends, in a guard of its own
        made = reports.record_results(root, out, datetime.now(UTC), trial_id=trial.get("trial_id"), thread=thread)
    except Exception:  # noqa: BLE001 - best effort
        made = []
    if rows is not None:
        rows += made
    return out


def aa(root: Path, spec: WorkflowSpec, run_arm: ArmRunner, *, cap_usd: float | None = None,
       limits: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """`improve aa`: the case set twice on the current version; the share of differing pairs is the floor."""
    cases, digest = case_set(spec)
    if not cases:
        raise TrialRefused("no reviewed case set (evals/cases.json)")
    per_cap, monthly = caps(spec, cap_usd, limits)
    if monthly is not None and month_spend(root, spec.name) >= monthly:
        raise TrialRefused(f"monthly trial cap ${monthly:.0f} reached for {spec.name}")
    tid = uuid.uuid4().hex[:12]
    pairs: list[dict[str, Any]] = []
    spent = 0.0
    aborted = False
    for case in cases:
        if per_cap is not None and spent >= per_cap:
            aborted = True
            break
        vals = []
        for arm in ("A1", "A2"):
            m = measures(run_arm(_load(spec.package_root), case, arm, tid), "run_cost", None, None)  # type: ignore[arg-type]
            spent += m["cost"]
            vals.append(m)
        differ = (vals[0]["exit_code"], vals[0]["outcome_met"], vals[0]["check_pass"]) != (
            vals[1]["exit_code"], vals[1]["outcome_met"], vals[1]["check_pass"])
        pairs.append({"case": case.case_id, "differ": differ})
    floor: float | str = (sum(1 for p in pairs if p["differ"]) / len(pairs)) if pairs else "unknown"
    out = {"schema_version": 1, "kind": "aa", "trial_id": tid, "workflow": spec.name, "case_set_digest": digest,
           "pairs": pairs, "noise_floor": floor, "aborted": aborted, "spend": {"total": round(spent, 6)},
           "at": now_iso()}
    save(root, out)
    return out
