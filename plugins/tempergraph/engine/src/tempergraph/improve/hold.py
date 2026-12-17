"""The hold above `decide` (HLF-B1 to HLF-B7): a finding that would file is held when one run saw it and no rule of the
remedy table names its remedy for it, or when its cause is never filed. When the hold cannot be applied, `unavailable`
holds each finding it could have held with the reason `hold_unavailable` (HLF-B11).

Publishing code: it reads findings (metadata) and the context the loop child built from ids, enums and numbers, never
the evidence file. This module imports no `child`.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.improve import filing, params, remedy_rules

NEVER_BASES = frozenset({"answer_overrode", "upstream_confirmed", "retry_same_failure", "agent_decided", "pushback"})
NEVER_WITH_DETAIL = frozenset({"retry_passed_unchanged:retry_budget"})
BUDGET_BASES = frozenset({"retries_spent", "loop_budget_spent"})  # never filed unless a rule of the table holds


def rerun_map(root: Path, workflow: str) -> dict[str, str]:
    """HLF-B4: each thread of the workflow that is a rerun, to the thread it reran, from the `run_started` record."""
    out: dict[str, str] = {}
    base = root / "runs" / workflow
    for d in sorted(base.iterdir()) if base.is_dir() else ():
        try:
            lines = (d / "run.jsonl").read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for ln in lines:
            try:
                rec = json.loads(ln)
            except ValueError:
                continue
            if isinstance(rec, dict) and rec.get("kind") == "run_started":
                src = rec.get("rerun_of")
                if isinstance(src, Mapping) and src.get("thread"):
                    out[f"{workflow}/{d.name}"] = str(src["thread"])
                break
    return out


def _origin(thread: str, reruns: Mapping[str, str]) -> str:
    seen = {thread}
    while thread in reruns and reruns[thread] not in seen:
        thread = reruns[thread]
        seen.add(thread)
    return thread


def runs_seen(c: filing.Candidate, history: Iterable[Mapping[str, Any]], reruns: Mapping[str, str],
              now: datetime | None = None) -> int:
    """HLF-B3, HLF-B4: the threads that recorded the candidate's fingerprint with its class inside the window, polish and
    undecided left out, the exit's own thread included, a rerun counted with the thread it reran."""
    f = c.finding
    now = now or datetime.now(UTC)
    since = (now - timedelta(days=int(params.value("pattern_rule.window_days")))).isoformat()
    threads = {str(h.get("thread")) for h in history
               if h.get("fingerprint") == f.get("fingerprint") and h.get("class") == f.get("class")
               and str(h.get("at") or "") >= since and h.get("repeat_class") not in ("polish", "undecided")}
    threads.add(str(f.get("thread")))
    return len({_origin(t, reruns) for t in threads})


def _rule_names_remedy(d: filing.Decision) -> bool:
    """LRR-B1: a rule of the remedy table holds for the finding, by the facts the report will show."""
    try:
        f = d.candidate.finding
        ctx = filing._context([d])
        facts = {**(ctx.get("rule_facts") or {}), "figures": f.get("figures")}
        return remedy_rules.choose(f.get("cause"), facts, (ctx.get("run") or {}).get("killed")) is not None
    except Exception:  # noqa: BLE001 - a context that cannot be built names no rule
        return False


def unavailable(d: filing.Decision) -> filing.Decision:
    """HLF-B11: the decision of a finding the hold could not be applied to. A decision that does not file stays; so does
    an outcome-lens engine fault (HLF-B2); any other filing decision is recorded `hold_unavailable`, with no `runs`."""
    if d.action != "file":
        return d
    f = d.candidate.finding
    if d.candidate.lens == "outcome" and f.get("class") == "fault" and f.get("side") == "engine":
        return d
    return filing.Decision(action="record", reason="hold_unavailable", candidate=d.candidate, repo=d.repo,
                           counts=d.counts,
                           counted={k: v for k, v in d.counted.items() if k != "runs"})


def apply(d: filing.Decision, history: Iterable[Mapping[str, Any]], reruns: Mapping[str, str],
          now: datetime | None = None) -> filing.Decision:
    """The decision itself when it files and passes the hold, else a `record` decision with reason `one_run` or
    `never_filed`, carrying `runs` in `counted`."""
    if d.action != "file":
        return d
    c = d.candidate
    f = c.finding
    cause = str(f.get("cause") or "")
    base = cause.split(":", 1)[0]
    n = runs_seen(c, list(history), reruns, now)

    def held(reason: str) -> filing.Decision:
        return filing.Decision(action="record", reason=reason, candidate=c, repo=d.repo, counts=d.counts,
                               counted={**d.counted, "runs": n})

    if base in NEVER_BASES or cause in NEVER_WITH_DETAIL:
        return held("never_filed")
    if base in BUDGET_BASES:
        return d if _rule_names_remedy(d) else held("never_filed")
    if c.lens == "outcome" and f.get("class") == "fault" and f.get("side") == "engine":
        return d  # HLF-B2
    if n > 1 or _rule_names_remedy(d):
        return d
    return held("one_run")
