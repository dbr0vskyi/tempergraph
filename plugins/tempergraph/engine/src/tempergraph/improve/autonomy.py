"""The daily cap and the loop's own proposals and trials (SIL-B19, SIL-B20, LOP-B1, PRP-B11, PRP-B8; plan T12.8).

The daily cap bounds what the loop child spends without a person. A day is the UTC date. The spend of a day is the
`loop` ledger rows of the workflow, plus the proposals and trials recorded that day whose `author` is `loop`. It
bounds the loop's own proposals and trials in every mode; its friction judge and session review only in stable
mode, since dev mode is a person watching their own runs.

At autonomy `propose` the child runs the proposer on the top-ranked cluster that this run's findings belong to
and opens a draft pull request without a trial; at `trial` it trials the drafted proposal under the lower of the
trial cap and the day's room, and opens a draft pull request only when the trial is `shown_better` (PRP-B8).
One autonomous proposal per workflow per day; a cluster with a live proposal is skipped. Every run of the step that
drafts nothing, or whose proposal or trial is refused, records why (LOP-B6). Nothing merges.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.improve import params

LIVE_STATES = frozenset({"drafted", "trialling", "shown_better", "opened"})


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


def _day(now: datetime | None) -> str:
    return (now or datetime.now(UTC)).date().isoformat()


def daily_cap(setting: float | None) -> float:
    """The run setting `daily_cap_usd` (the workflow's `daily_cap_usd`, a settings file or `--daily-cap`), else
    `stable.daily_cap_usd` ($50), in every mode (SIL-B20, LOP-B1)."""
    return float(setting) if isinstance(setting, (int, float)) and setting >= 0 \
        else float(params.value("stable.daily_cap_usd"))


def _records(folder: Path) -> list[dict[str, Any]]:
    out = []
    for p in sorted(folder.glob("*.json")) if folder.is_dir() else ():
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(doc, dict):
            out.append(doc)
    return out


def _spend_of(doc: Mapping[str, Any]) -> float:
    s = doc.get("spend") or {}
    if isinstance(s.get("total"), (int, float)):
        return float(s["total"])
    return float(s.get("reported") or 0) + float(s.get("estimated") or 0)


def day_spend(root: Path, workflow: str, now: datetime | None = None) -> float:
    """What the loop spent on its own for one workflow today: loop rows, its own proposals and trials."""
    day = _day(now)
    total = 0.0
    for r in _jsonl(root / "ledger.jsonl"):
        if r.get("kind") == "loop" and r.get("workflow") == workflow and str(r.get("ts") or "")[:10] == day:
            c = r.get("cost") or {}
            total += float(c.get("reported") or 0) + float(c.get("estimated_only") or 0)
    for folder in (root / "improve" / "proposals", root / "improve" / "trials"):
        for doc in _records(folder):
            if doc.get("workflow") == workflow and doc.get("author") == "loop" and str(doc.get("at") or "")[:10] == day:
                total += _spend_of(doc)
    return round(total, 6)


def room(t: Mapping[str, Any], root: Path, now: datetime | None = None) -> float | None:
    """The room the loop's judges and reviews have: `day_room` in stable mode, None in dev mode, which does not cap
    them."""
    if str(t.get("mode") or "dev") != "stable":
        return None
    return day_room(t, root, now)


def day_room(t: Mapping[str, Any], root: Path, now: datetime | None = None) -> float:
    """The day's remaining loop budget for the ticket's workflow, in every mode (LOP-B1, LOP-B5)."""
    got = t.get("daily_cap_usd")
    cap = float(got) if isinstance(got, (int, float)) else float(params.value("stable.daily_cap_usd"))
    return round(cap - day_spend(root, str(t["workflow"]), now), 6)


def _proposed_today(root: Path, workflow: str, now: datetime | None) -> bool:
    """A proposal of the loop for the workflow is dated today. A record that cannot be read, or that a newer engine
    wrote, and was last written today holds the day too, unless it names another workflow: what it spent is not
    known, so the loop starts no second proposer session on it (LOP-B2)."""
    from tempergraph.constants import SCHEMA

    day = _day(now)
    folder = root / "improve" / "proposals"
    for p in sorted(folder.glob("*.json")) if folder.is_dir() else ():
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
            if not isinstance(doc, dict):
                raise ValueError("not an object")
        except (OSError, ValueError):
            doc = None
        if doc is not None:
            found = doc.get("schema_version")
            if not (isinstance(found, int) and found > SCHEMA["proposal"]):
                if doc.get("workflow") == workflow and doc.get("author") == "loop" \
                        and str(doc.get("at") or "")[:10] == day:
                    return True
                continue
            if isinstance(doc.get("workflow"), str) and doc["workflow"] != workflow:
                continue
        try:
            when = datetime.fromtimestamp(p.stat().st_mtime, UTC).date().isoformat()
        except OSError:
            continue
        if when == day:
            return True
    return False


def pick(root: Path, workflow: str, fingerprints: set[str]) -> tuple[dict[str, Any] | None, str]:
    """The top-ranked workflow-side cluster this run's findings belong to, with no live proposal; with none, why:
    `no_cluster` when no workflow-side cluster holds a finding of the run, else `live_proposal`."""
    from tempergraph.improve import proposals as prp

    live = {str((d.get("cluster") or {}).get("cluster_id")) for d in _records(prp.proposals_dir(root))
            if d.get("state") in LIVE_STATES}
    why = "no_cluster"
    for c in prp.clusters(root, workflow):
        if c.get("side") != "workflow" or not fingerprints & set(c.get("findings") or ()):
            continue
        if c["cluster_id"] not in live:
            return c, ""
        why = "live_proposal"
    return None, why


def act(t: Mapping[str, Any], registry: Any, host: Any, log: Any, now: datetime | None = None,
        reports: list[dict[str, Any]] | None = None, spent: float = 0.0) -> dict[str, Any]:
    """After filing: the loop's own proposal, and trial, at autonomy `propose` or `trial`, in either mode. The rows of
    the trial's result comments (LFS-B16) are added to `reports` when given. `spent` is what the child's own sessions
    cost before this step, which `day_spend` cannot read yet: the child writes its ledger row when it ends."""
    from tempergraph.docs import append_jsonl
    from tempergraph.durability import lock as durability_lock
    from tempergraph.store.layout import now_iso

    root = Path(str(t["state_root"]))
    wf = str(t["workflow"])
    level = str(t.get("autonomy") or "file")
    out: dict[str, Any] = {"level": level, "proposal": None, "trial": None, "pull_request": None}

    def note(kind: str, **kw: Any) -> None:
        append_jsonl(log, {"ts": now_iso(), "kind": kind, **kw})

    def left() -> float:
        return round(day_room(t, root, now) - spent, 6)

    def open_draft() -> None:
        """LOP-B9: a pull request that cannot open is recorded and fails nothing."""
        try:
            opened = prp.open_pr(root, spec, str(rec["proposal_id"]), host)
        except prp.ProposalError as exc:  # no repository, no git checkout
            opened = {"open_error": str(exc)}
        out["pull_request"] = opened.get("pull_request")
        note("loop_opened", proposal=rec.get("proposal_id"), pull_request=opened.get("pull_request"),
             error=opened.get("open_error"))

    skip = "level" if level not in ("propose", "trial") else "dry_run" if t.get("dry_run") \
        else "no_package" if not t.get("package_root") \
        else "daily_cap" if left() < float(params.value("autonomy.min_room_usd")) else None
    if skip:  # LOP-B6: the first reason that holds
        bad = [str(b) for b in t.get("level_unreadable") or ()]
        note("loop_skipped", step="propose", reason=skip, **({"unreadable": bad} if bad and skip == "level" else {}))
        return out
    from tempergraph.improve import proposals as prp
    from tempergraph.improve import trials as trl
    from tempergraph.package.loader import load

    try:  # LOP-B2: from the one-a-day check to the save of the proposal, one loop child of the workflow at a time
        with durability_lock.exclusive(root / "locks" / "loop-proposal" / f"{wf}.lock", timeout_s=0):
            if _proposed_today(root, wf, now):
                note("loop_skipped", step="propose", reason="one_per_day")
                return out
            cl, why = pick(root, wf, {str(f) for f in t.get("fingerprints") or ()})
            if cl is None:
                note("loop_skipped", step="propose", reason=why)
                return out
            spec = load(Path(str(t["package_root"])))
            ex = registry.get(str(t.get("executor") or spec.default_executor))
            if "cost_cap_usd" not in ex.capabilities().session_options:  # LOP-B1: no session without a ceiling
                note("loop_skipped", step="propose", reason="no_cap")
                return out
            rec = prp.propose(root, spec, cl, ex, alias=str(t.get("alias") or "medium"),
                              effort=str(t.get("effort") or "max"), author="loop", cap_usd=max(left(), 0.0))
            rec["author"] = "loop"
            prp.save(root, rec)
    except durability_lock.LockHeld:
        note("loop_skipped", step="propose", reason="one_per_day")
        return out
    out["proposal"] = rec.get("proposal_id")
    note("loop_proposed", proposal=rec.get("proposal_id"), cluster=cl["cluster_id"], state=rec.get("state"),
         refusal=rec.get("refusal"))
    if rec.get("state") != "drafted":
        note("loop_skipped", step="propose", reason="refused")
        return out
    if level == "propose":
        open_draft()
        return out
    per, _monthly = trl.caps(spec, None)
    cap = min(per, max(left(), 0.0))  # LOP-B5
    try:
        judge = ex if rec.get("side") == "grader" else None
        tr = trl.trial(root, spec, str(rec["proposal_id"]), trl.ChildRuns(repo=root.parent, registry=registry),
                       cap_usd=cap, judge_executor=judge)
    except trl.TrialRefused as exc:
        note("loop_skipped", step="trial", reason="refused", detail=str(exc)[:200])
        return out
    tr["author"] = "loop"
    trl.save(root, tr)
    out["trial"] = tr.get("trial_id")
    note("loop_trialled", trial=tr.get("trial_id"), decision=tr.get("decision"), reason=tr.get("reason"))
    try:  # PRP-B25: one result comment per issue of the cluster; its failure never stops the pull request
        trl.comment_result(root, tr, host, autonomy=level, thread=str(t.get("thread") or ""), rows=reports)
    except Exception as exc:  # noqa: BLE001 - best effort (SIL-B1)
        note("loop_skipped", step="trial_comment", reason="error", error=type(exc).__name__)
    if tr.get("decision") == "shown_better":  # PRP-B8: a draft pull request, never a merge
        open_draft()
    return out
