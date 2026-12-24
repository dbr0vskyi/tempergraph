"""The loop's own proposals and trials, and the daily limit where one is in force (SIL-B19, SIL-B20, LOP-B1, PRP-B11,
PRP-B8; plan T12.8).

A daily limit is in force where a person set `daily_cap_usd`, in any mode, and in stable mode, whose default is
`stable.daily_cap_usd`; dev mode with none set has none. A day is the UTC date. The spend of a day is the `loop`
ledger rows of the workflow, plus the proposals and trials recorded that day whose `author` is `loop`. Where a limit
is in force it bounds the loop's own proposals and trials, and what is left of it is the cost cap of each session of
them; the friction judge and session review are capped in stable mode only.

At autonomy `propose` or `trial` the child drafts a proposal for each workflow-side cluster that a finding of this
run belongs to, best ranked first, one after the other, skipping a cluster with a live proposal and one whose last
proposal ended with nothing new to read or change (LOP-B2, LOP-B15). At `propose` it opens a draft pull request
without a trial; at `trial` it trials the drafted proposal under the lower of the trial cap and the day's room, and
opens a draft pull request only when the trial is `shown_better` (PRP-B8). Every run of the step that drafts nothing,
or whose proposal or trial is refused, records why (LOP-B6). Nothing merges.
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


def daily_cap(mode: str, setting: float | None) -> float | None:
    """The run setting `daily_cap_usd` (the workflow's, a settings file or `--daily-cap`) where a person set one, in
    any mode, else `stable.daily_cap_usd` ($50) in stable mode; None in dev mode with none set (SIL-B20, LOP-B1)."""
    if isinstance(setting, (int, float)) and setting >= 0:
        return float(setting)
    return float(params.value("stable.daily_cap_usd")) if mode == "stable" else None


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


def day_room(t: Mapping[str, Any], root: Path, now: datetime | None = None) -> float | None:
    """The day's remaining loop budget for the ticket's workflow where a limit is in force, else None (LOP-B1)."""
    cap = daily_cap(str(t.get("mode") or "dev"), t.get("daily_cap_usd"))
    return None if cap is None else round(cap - day_spend(root, str(t["workflow"]), now), 6)


#: A proposal that ended for a reason of the environment, and may be tried again at the next run (LOP-B15).
ENVIRONMENT_REFUSALS = frozenset({"proposer_not_finished", "judge_not_run"})


def unreadable(root: Path) -> int:
    """How many proposal records cannot be read (a damaged file, a newer schema); they block nothing (LOP-B2)."""
    from tempergraph.constants import SCHEMA

    n = 0
    folder = root / "improve" / "proposals"
    for p in sorted(folder.glob("*.json")) if folder.is_dir() else ():
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            n += 1
            continue
        found = doc.get("schema_version") if isinstance(doc, dict) else None
        n += not isinstance(doc, dict) or (isinstance(found, int) and found > SCHEMA["proposal"])
    return n


def pick(root: Path, workflow: str, fingerprints: set[str], package_root: Path | None, done: set[str]
         ) -> tuple[dict[str, Any] | None, list[tuple[str, str]], bool]:
    """The top-ranked workflow-side cluster that a finding of the run belongs to, that is not in `done` and is open
    for a proposal: it has no live proposal, and its last proposal did not end with nothing new to read or change
    since (LOP-B2, LOP-B15). Also the `(reason, cluster)` of each cluster passed over, `live_proposal` or
    `nothing_new`, and whether any workflow-side cluster held a finding of the run."""
    from tempergraph.improve import proposals as prp

    mine: dict[str, list[dict[str, Any]]] = {}
    for d in _records(prp.proposals_dir(root)):
        if d.get("workflow") == workflow:
            mine.setdefault(prp.proposal_cluster(d), []).append(d)
    skipped: list[tuple[str, str]] = []
    seen = False
    for c in prp.clusters(root, workflow):
        cid = str(c["cluster_id"])
        if c.get("side") != "workflow" or not fingerprints & set(c.get("findings") or ()):
            continue
        seen = True
        if cid in done:
            continue
        had = mine.get(cid, [])
        if any(d.get("state") in LIVE_STATES for d in had):
            skipped.append(("live_proposal", cid))
            continue
        last = max(had, key=lambda d: str(d.get("at") or ""), default=None)
        if last is not None and last.get("refusal") not in ENVIRONMENT_REFUSALS and package_root is not None \
                and prp.evidence_of(last) == prp.evidence_now(c, package_root):
            skipped.append(("nothing_new", cid))
            continue
        return c, skipped, seen
    return None, skipped, seen


def act(t: Mapping[str, Any], registry: Any, host: Any, log: Any, now: datetime | None = None,
        reports: list[dict[str, Any]] | None = None, spent: float = 0.0) -> dict[str, Any]:
    """After filing: the loop's own proposal for each open cluster of the run, and its trial, at autonomy `propose` or
    `trial`, in either mode. The rows of the trial's result comments (LFS-B16) are added to `reports` when given.
    `spent` is what the child's own sessions cost before this step, which `day_spend` cannot read yet: the child
    writes its ledger row when it ends."""
    from tempergraph.docs import append_jsonl
    from tempergraph.durability import lock as durability_lock
    from tempergraph.store.layout import now_iso

    root = Path(str(t["state_root"]))
    wf = str(t["workflow"])
    level = str(t.get("autonomy") or "file")
    out: dict[str, Any] = {"level": level, "proposal": None, "trial": None, "pull_request": None, "proposals": []}

    def note(kind: str, **kw: Any) -> None:
        append_jsonl(log, {"ts": now_iso(), "kind": kind, **kw})

    def left() -> float | None:
        """What the day leaves where a limit is in force (LOP-B1), else None."""
        room_now = day_room(t, root, now)
        return None if room_now is None else round(room_now - spent, 6)

    def short() -> bool:
        have = left()
        return have is not None and have < float(params.value("autonomy.min_room_usd"))

    skip = "level" if level not in ("propose", "trial") else "dry_run" if t.get("dry_run") \
        else "no_package" if not t.get("package_root") else "daily_cap" if short() else None
    if skip:  # LOP-B6: the first reason that holds
        bad = [str(b) for b in t.get("level_unreadable") or ()]
        note("loop_skipped", step="propose", reason=skip, **({"unreadable": bad} if bad and skip == "level" else {}))
        return out
    from tempergraph.improve import proposals as prp
    from tempergraph.improve import trials as trl
    from tempergraph.package.loader import load

    broken = unreadable(root)
    if broken:  # LOP-B2: a record that cannot be read blocks nothing; it is counted and named
        note("loop_skipped", step="propose", reason="unreadable_record", count=broken)
    prints = {str(f) for f in t.get("fingerprints") or ()}
    package = Path(str(t["package_root"]))
    done: set[str] = set()
    def open_draft(spec: Any, rec: Mapping[str, Any]) -> None:
        """LOP-B9: a pull request that cannot open is recorded and fails nothing."""
        try:
            opened = prp.open_pr(root, spec, str(rec["proposal_id"]), host)
        except prp.ProposalError as exc:  # no repository, no git checkout, nothing published (LOP-B14)
            opened = {"open_error": str(exc)}
        out["pull_request"] = out["pull_request"] or opened.get("pull_request")
        note("loop_opened", proposal=rec.get("proposal_id"), pull_request=opened.get("pull_request"),
             error=opened.get("open_error"))

    while True:
        # LOP-B2: from the pick to the save of the proposal one loop child of the workflow at a time; a second child
        # waits until the first ends or dies (the OS frees the lock), and then looks again
        with durability_lock.exclusive(root / "locks" / "loop-proposal" / f"{wf}.lock", timeout_s=float("inf")):
            if short():
                note("loop_skipped", step="propose", reason="daily_cap")
                return out
            cl, passed, seen = pick(root, wf, prints, package, done)
            for why, cid in passed:
                note("loop_skipped", step="propose", reason=why, cluster=cid)
            if cl is None:
                if not seen:
                    note("loop_skipped", step="propose", reason="no_cluster")
                return out
            done.add(str(cl["cluster_id"]))
            spec = load(package)
            ex = registry.get(str(t.get("executor") or spec.default_executor))
            have = left()
            if have is not None and "cost_cap_usd" not in ex.capabilities().session_options:
                note("loop_skipped", step="propose", reason="no_cap")  # LOP-B1: no session without a ceiling
                return out
            rec = prp.propose(root, spec, cl, ex, alias=str(t.get("alias") or "medium"),
                              effort=str(t.get("effort") or "max"), author="loop",
                              cap_usd=None if have is None else max(have, 0.0))
            rec["author"] = "loop"
            prp.save(root, rec)
        out["proposal"] = out["proposal"] or rec.get("proposal_id")
        out["proposals"].append(rec.get("proposal_id"))
        note("loop_proposed", proposal=rec.get("proposal_id"), cluster=cl["cluster_id"], state=rec.get("state"),
             refusal=rec.get("refusal"))
        if rec.get("state") != "drafted":
            note("loop_skipped", step="propose", reason="refused", cluster=cl["cluster_id"])
            continue

        if level == "propose":
            open_draft(spec, rec)
            continue
        per, _monthly = trl.caps(spec, None)
        have = left()
        cap = per if have is None else min(per, max(have, 0.0))  # LOP-B5
        try:
            judge = ex if rec.get("side") == "grader" else None
            tr = trl.trial(root, spec, str(rec["proposal_id"]), trl.ChildRuns(repo=root.parent, registry=registry),
                           cap_usd=cap, judge_executor=judge)
        except trl.TrialRefused as exc:
            note("loop_skipped", step="trial", reason="refused", detail=str(exc)[:200])
            continue
        tr["author"] = "loop"
        trl.save(root, tr)
        out["trial"] = out["trial"] or tr.get("trial_id")
        note("loop_trialled", trial=tr.get("trial_id"), decision=tr.get("decision"), reason=tr.get("reason"))
        try:  # PRP-B25: one result comment per issue of the cluster; its failure never stops the pull request
            trl.comment_result(root, tr, host, autonomy=level, thread=str(t.get("thread") or ""), rows=reports)
        except Exception as exc:  # noqa: BLE001 - best effort (SIL-B1)
            note("loop_skipped", step="trial_comment", reason="error", error=type(exc).__name__)
        if tr.get("decision") == "shown_better":  # PRP-B8: a draft pull request, never a merge
            open_draft(spec, rec)
