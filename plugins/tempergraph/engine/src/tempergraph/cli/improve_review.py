"""`tempergraph improve review <selector>`, `improve review show <selector>`, `improve review summary` (SRV-B23) and
`improve review recheck` (SRV-B62).

`improve review <selector>` plans and runs a review of one run now, `reason: person`, under the per-run cap; a
person's review always reads `full` (the `signals` plans belong to the loop's own reviews in stable mode), and
`--full` is accepted and changes nothing. `--dry-run` prints the plan and its estimate and spends nothing. `show`,
`summary` and `recheck` are read-only. Exit 0, or 2 for a bad selector or option. Results stay on the machine
(SRV-B22).
"""

from __future__ import annotations

import argparse
from typing import Any

from tempergraph.constants import ExitCode


def add_review_parser(isub: Any) -> None:
    rv = isub.add_parser("review", help="the review of a run's sessions: run it, show it, sum it up or re-check it")
    rv.add_argument("first", metavar="selector", help="a thread selector, or `show` / `summary` / `recheck`")
    rv.add_argument("second", nargs="?", default=None, help=argparse.SUPPRESS)
    rv.add_argument("--session", action="append", default=[], metavar="KEY", help="review only these sessions")
    rv.add_argument("--full", action="store_true", help="read every session in full")
    rv.add_argument("--dry-run", action="store_true", help="print the plan and the estimate; spend nothing")
    rv.add_argument("--version", default=None, help="summary, recheck: one workflow version")
    rv.add_argument("--window", choices=("30d", "7d", "24h", "all"), default="all",
                    help="summary, recheck: the reviews done in this window (default all)")
    rv.add_argument("--json", action="store_true", help="print the review as JSON")


def _ledger_cost(root: Any, thread: str) -> float:
    from tempergraph.improve.review import _jsonl

    total = 0.0
    for r in _jsonl(root / "ledger.jsonl"):
        if r.get("kind") == "run_segment" and r.get("thread_id") == thread:
            c = r.get("cost") or {}
            total += float(c.get("reported") or 0.0) + float(c.get("estimated_only") or 0.0)
    return total


def _text(doc: dict[str, Any]) -> str:
    lines = []
    plan = doc.get("plan") or {}
    if "plan" in doc:
        cap = "no cap" if plan.get("cap_usd") is None else f"cap {plan.get('cap_usd')} USD"
        lines.append(f"plan: depth {plan.get('depth')}, {len(plan.get('targets') or [])} sessions, "
                     f"{cap}, about {plan.get('estimate_tokens')} tokens")
    for s in plan.get("skipped") or []:
        more = f" (executor {s.get('executor') or '-'})" if s.get("reason") == "unreadable_stream" else ""
        lines.append(f"  skipped {s.get('session_key')}: {s.get('reason')}{more}")
    for s in doc.get("sessions") or []:
        lines.append(f"{s.get('session_key')}: {len(s.get('observations') or [])} kept, "
                     f"{s.get('unsupported')} unsupported")
        for o in s.get("observations") or []:
            lines.append(f"  {o.get('category')} turns {o.get('turns')} remedy {o.get('remedy_class')}: "
                         f"{o.get('note') or ''}")
        for o in s.get("dropped") or []:  # SRV-B59
            lines.append(f"  dropped {o.get('category')} turns {o.get('turns')}: {o.get('reason')}")
    art = doc.get("artifact")
    if isinstance(art, dict):
        kind = str(art.get("kind"))
        if kind == "artifact_review_skipped":
            unknown = [str(u) for u in art.get("unknown") or []]
            lines.append(f"artifact review skipped: {art.get('reason')}"
                         + (f" (unknown: {', '.join(unknown)})" if unknown else ""))
        elif kind == "artifact_review_failed":
            lines.append(f"artifact review failed: {art.get('error_class')}")
        else:
            lines.append(f"artifact review: {len(art.get('observations') or [])} kept, "
                         f"{art.get('unsupported')} unsupported")
            for o in art.get("observations") or []:
                cites = [f"{d.get('file')}:{d.get('line')}" for d in o.get("diff") or []]
                std = o.get("standard")
                if isinstance(std, dict):
                    cites.append(f"{std.get('file')}:{std.get('line')}")
                pr = o.get("prompt")
                if isinstance(pr, dict):
                    cites.append(f"{pr.get('unit')}:{pr.get('line')}")
                rq = o.get("request")
                if isinstance(rq, dict):
                    cites.append(f"request:{rq.get('line')}")
                lines.append(f"  {o.get('category')} remedy {o.get('remedy_class')} cites {', '.join(cites)}"
                             f" criterion {o.get('criterion')}: {o.get('note') or ''}")
    for r in doc.get("rows") or []:
        lines.append(f"{r['workflow']} {r['unit']} {r['category']} {r['check']}: {r['count']}")
    for r in doc.get("rates") or []:  # SRV-B50
        lines.append(f"{r['workflow']} {r['version'] or '-'} {r['category']}: {r['kept']} of {r['sessions']} "
                     f"sessions reviewed ({r['rate']})")
    if "window" in doc:
        lines.append(f"window: {doc['window']}")
    for r in doc["observations"] if "nothing_kept" in doc else ():  # SRV-B60
        why = ", ".join(f"{word} {n}" for word, n in sorted(r["dropped"].items()))
        lines.append(f"{r['side']} {r['category']}: {r['made']} made, {r['kept']} kept"
                     + (f", dropped: {why}" if why else ""))
    for side, r in (doc.get("nothing_kept") or {}).items():  # SRV-B61
        share = "-" if r["share"] is None else r["share"]
        lines.append(f"{side} sessions with nothing kept: {r['nothing_kept']} of {r['sessions']} ({share})")
    for r in doc.get("moves") or []:  # SRV-B62
        lines.append(f"{r['category']}: {r['to_kept']} dropped to kept, {r['to_dropped']} kept to dropped, "
                     f"{r['not_checked']} not checked, {r['view_unknown']} view_unknown")
    return "\n".join(lines) + "\n"


def cmd_review(env: Any, a: argparse.Namespace) -> int:
    from tempergraph.cli.improve import _file_limits
    from tempergraph.cli.main import UsageError, _emit, _one, _root
    from tempergraph.improve import review, review_recheck
    from tempergraph.improve.record import unit_decls

    def out(doc: dict[str, Any]) -> int:
        if a.json:
            _emit(env, doc)
        else:
            env.out.write(_text(doc))
        return int(ExitCode.FINISHED)

    def declared(workflow: str) -> dict[str, dict[str, Any]]:
        spec = env.catalog.specs.get(workflow)
        return unit_decls(spec) if spec is not None else {}

    root = _root(env)
    if a.first == "summary":
        return out(review.summary(root, a.second, a.version, a.window))
    if a.first == "recheck":
        return out(review_recheck.recheck(root, a.second, a.version, a.window, declared))
    if a.first == "show":
        if a.second is None:
            raise UsageError("improve review show takes a selector")
        spec, tid = _one(env, a.second)
        return out(review.show(root, spec.name, tid.split("/", 1)[-1]))
    if a.second is not None:
        raise UsageError("improve review takes one selector, or show <selector>, or summary [workflow], or recheck "
                         "[workflow]")
    from tempergraph import settings as rst

    spec, tid = _one(env, a.first)
    task = tid.split("/", 1)[-1]
    # LLIM-B2: the package's declared cap is the lowest rank; a settings file's value wins over it
    limits = {**rst.package_limits(spec), **_file_limits(root)}
    t = {"state_root": str(root), "workflow": spec.name, "task_id": task, "thread": tid, "review": "full",
         "mode": spec.improvement_mode, "executor": spec.default_executor, "units": unit_decls(spec),
         "run_cost_usd": _ledger_cost(root, tid), "limits": limits}
    got = review.run(t, env.registry, reason="person", keys=tuple(a.session), force_full=True, dry_run=a.dry_run)
    doc = {"schema_version": 1, "thread": tid, "plan": got["plan"], "done": got["done"], "failed": got["failed"],
           "cost": got["cost"], **({} if a.dry_run else {"sessions": review.show(root, spec.name, task)["sessions"]})}
    return out(doc)

