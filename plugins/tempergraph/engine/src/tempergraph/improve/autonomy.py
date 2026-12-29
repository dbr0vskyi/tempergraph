"""The loop's own proposals and trials, and the daily limit where one is in force (SIL-B19, SIL-B20, LOP-B1, PRP-B11,
PRP-B8; plan T12.8).

A daily limit is in force where a person or a package gave `daily_cap_usd`, in any mode; with none given there is
none, in every mode (LLIM-B4). A day is the UTC date. The spend of a day is the `loop` ledger rows of the workflow,
plus the proposals and trials recorded that day whose `author` is `loop`. Where a limit is in force it bounds the
loop's own proposals and trials, and what is left of it is the cost cap of each session of them; the friction judge
and session review are bounded by it in stable mode only.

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
    """The run setting `daily_cap_usd` (the workflow's, a settings file or `--daily-cap`) where a number from 0 is
    given, in every mode, else None: no mode has a built-in limit (SIL-B20, LOP-B1, LLIM-B4)."""
    if isinstance(setting, (int, float)) and not isinstance(setting, bool) and setting >= 0:
        return float(setting)
    return None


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
                # LOP-B1: what is reserved for a session or a trial that has not ended counts as spent, and the real
                # cost replaces it; a record a killed child left keeps its reservation for its day
                total += max(_spend_of(doc), float(doc.get("reserved_usd") or 0))
    return round(total, 6)


def room(t: Mapping[str, Any], root: Path, now: datetime | None = None) -> float | None:
    """The room the loop's judges and reviews have: `day_room` in stable mode where a daily limit is given, else None:
    dev mode never bounds them, and a stable day with no limit given has no bound."""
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


def pick(root: Path, workflow: str, fingerprints: set[str], spec: Any, done: set[str], *, reads: Any = None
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
    for c in prp.clusters(root, workflow, reads=reads):
        cid = str(c["cluster_id"])
        # a cause is open to this run's step when a finding of the run is in it, or when a defect record is (LOP-B18)
        if c.get("side") != "workflow" or not (fingerprints & set(c.get("findings") or ()) or c.get("writer")):
            continue
        seen = True
        if cid in done:
            continue
        # CID-B7: a keyed cluster with none of its own takes the latest proposal made without key ids
        had = mine.get(cid) or sorted(mine.get(str(c.get("keyless_cluster_id")), []),
                                      key=lambda d: str(d.get("at") or ""))[-1:]
        if any(d.get("state") in LIVE_STATES for d in had):
            skipped.append(("live_proposal", cid))
            continue
        ordered = sorted(had, key=lambda d: str(d.get("at") or ""))
        last = ordered[-1] if ordered else None
        if last is not None and spec is not None:
            now_evidence = prp.evidence_now(c, spec)
            if last.get("refusal") not in ENVIRONMENT_REFUSALS and prp.evidence_of(last) == now_evidence:
                skipped.append(("nothing_new", cid))
                continue
            before = ordered[-2] if len(ordered) > 1 else None  # LOP-B15: the same failure twice, nothing new since
            if last.get("refusal") in ENVIRONMENT_REFUSALS and before is not None \
                    and before.get("refusal") == last.get("refusal") \
                    and prp.evidence_of(before) == prp.evidence_of(last) == now_evidence:
                skipped.append(("failed_again", cid))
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
    out: dict[str, Any] = {"level": level, "proposal": None, "trial": None, "pull_request": None, "proposals": [],
                           "spend": {"proposals": {"reported": 0.0, "estimated": 0.0},
                                     "trials": {"reported": 0.0, "estimated": 0.0}}}  # LLIM-B7: by kind, for the child

    def add(kind: str, doc: Mapping[str, Any]) -> None:
        s = doc.get("spend") or {}
        if isinstance(s.get("total"), (int, float)):  # a trial's total counts as estimated, as the report does
            out["spend"][kind]["estimated"] += float(s["total"])
        else:
            out["spend"][kind]["reported"] += float(s.get("reported") or 0)
            out["spend"][kind]["estimated"] += float(s.get("estimated") or 0)

    def note(kind: str, **kw: Any) -> None:
        append_jsonl(log, {"ts": now_iso(), "kind": kind, **kw})

    def left() -> float | None:
        """What the day leaves where a limit is in force (LOP-B1), else None."""
        room_now = day_room(t, root, now)
        return None if room_now is None else round(room_now - spent, 6)

    def short() -> bool:
        """No room for a proposal: the day leaves less than the given `loop_min_room_usd`, or, with none given, no
        more than 0."""
        have = left()
        if have is None:
            return False
        need = (t.get("limits") or {}).get("loop_min_room_usd")
        return have < float(need) if isinstance(need, (int, float)) and need > 0 else have <= 0

    skip = "level" if level not in ("propose", "trial") else "dry_run" if t.get("dry_run") \
        else "no_package" if not t.get("package_root") else "daily_cap" if short() else None
    dirty = [] if skip else prp_dirty(Path(str(t["package_root"])))
    if skip is None and dirty:  # LOP-B16: the patch of a proposal could not be applied to it; nothing is spent
        skip = "package_dirty"
    if skip:  # LOP-B6: the first reason that holds
        bad = [str(b) for b in t.get("level_unreadable") or ()]
        note("loop_skipped", step="propose", reason=skip, **({"unreadable": bad} if bad and skip == "level" else {}))
        return out
    from tempergraph.improve import existing_work
    from tempergraph.improve import proposals as prp
    from tempergraph.improve import trials as trl
    from tempergraph.package.loader import load

    broken = unreadable(root)
    if broken:  # LOP-B2: a record that cannot be read blocks nothing; it is counted and named
        note("loop_skipped", step="propose", reason="unreadable_record", count=broken)
    prints = {str(f) for f in t.get("fingerprints") or ()}
    package = Path(str(t["package_root"]))
    done: set[str] = set()
    lockdir = root / "locks" / "loop-proposal"
    pending = lockdir / f"{wf}.pending.json"

    def take_pending() -> None:
        """LOP-B2: the findings of the children that ended while this one waited (a third child of the workflow)."""
        try:
            more = json.loads(pending.read_text(encoding="utf-8"))
            pending.unlink()
        except (OSError, ValueError):
            return
        if isinstance(more, list):
            prints.update(str(f) for f in more)

    def open_draft(spec: Any, rec: Mapping[str, Any]) -> None:
        """LOP-B9: a pull request that cannot open is recorded and fails nothing."""
        try:
            opened = prp.open_pr(root, spec, str(rec["proposal_id"]), host)
        except prp.ProposalError as exc:  # no repository, no git checkout, nothing published (LOP-B14)
            opened = {"open_error": str(exc)}
        out["pull_request"] = out["pull_request"] or opened.get("pull_request")
        note("loop_opened", proposal=rec.get("proposal_id"), pull_request=opened.get("pull_request"),
             error=opened.get("open_error"))

    from contextlib import ExitStack

    with ExitStack() as holding:
        # LOP-B2: one loop child of a workflow proposes at a time. A second waits for the first, which ends the wait
        # when it ends or dies (the OS frees the lock); a third, with one already waiting, hands its findings to the
        # waiting one and ends, so that no finding is lost and no more than two children of a workflow stay
        try:
            holding.enter_context(durability_lock.exclusive(lockdir / f"{wf}.lock", timeout_s=0))
        except durability_lock.LockHeld:
            waiter = ExitStack()
            try:
                waiter.enter_context(durability_lock.exclusive(lockdir / f"{wf}.waiter.lock", timeout_s=0))
            except durability_lock.LockHeld:
                with durability_lock.exclusive(lockdir / f"{wf}.pending.lock", timeout_s=60):
                    try:
                        mine = json.loads(pending.read_text(encoding="utf-8"))
                    except (OSError, ValueError):
                        mine = []
                    pending.write_text(json.dumps(sorted({*map(str, mine), *prints})), encoding="utf-8")
                note("loop_skipped", step="propose", reason="waiting_child")
                return out
            with waiter:
                holding.enter_context(durability_lock.exclusive(lockdir / f"{wf}.lock", timeout_s=float("inf")))
                with durability_lock.exclusive(lockdir / f"{wf}.pending.lock", timeout_s=60):
                    take_pending()
        from tempergraph.improve.loop_reads import Reads

        reads = Reads(root)  # IMD-B36: one holder for the pass, so a workflow's clusters are computed once
        asked_for = frozenset(prints)
        while True:
            with durability_lock.exclusive(lockdir / f"{wf}.pending.lock", timeout_s=60):
                take_pending()
            if frozenset(prints) != asked_for:  # IMD-B38: findings of runs that ended since are in no kept cluster
                reads, asked_for = Reads(root), frozenset(prints)
            if short():
                note("loop_skipped", step="propose", reason="daily_cap")
                return out
            spec = load(package)
            cl, passed, seen = pick(root, wf, prints, spec, done, reads=reads)
            for why, cid in passed:
                note("loop_skipped", step="propose", reason=why, cluster=cid)
            if cl is None:
                if not seen:
                    note("loop_skipped", step="propose", reason="no_cluster")
                return out
            done.add(str(cl["cluster_id"]))
            # LOP-B17, LOP-B19 to LOP-B21: no second draft for a cause that live work covers, none when the look fails
            work = existing_work.look(root, spec, cl, host, str(t.get("issue_repository") or spec.issue_repository or ""), now)
            if work.live:
                note("loop_skipped", step="propose", reason="work_exists", cluster=cl["cluster_id"],
                     found=work.found(), **({"unread": work.unread} if work.unread else {}))
                continue
            if work.unread:
                note("loop_skipped", step="propose", reason="error", cluster=cl["cluster_id"],
                     error="could not read " + ", ".join(work.unread), unread=work.unread)
                continue
            cl = {**cl, "cause_key": work.key}
            ex = registry.get(str(t.get("executor") or spec.default_executor))
            have = left()
            if have is not None and "cost_cap_usd" not in ex.capabilities().session_options:
                note("loop_skipped", step="propose", reason="no_cap")  # LOP-B1: no session without a ceiling
                return out
            rec = prp.propose(root, spec, cl, ex, alias=str(t.get("alias") or "medium"),
                              effort=str(t.get("effort") or "max"), author="loop",
                              cap_usd=None if have is None else max(have, 0.0))
            rec["author"] = "loop"
            rec["cause_key"] = work.key
            rec["found"] = work.found()  # LOP-B20
            rec.pop("reserved_usd", None)
            prp.save(root, rec)
            add("proposals", rec)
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
            per, _monthly = trl.caps(spec, None, t.get("limits"))
            have = left()
            given = [c for c in (per, None if have is None else max(have, 0.0)) if c is not None]
            cap = min(given) if given else None  # LOP-B5: the lower of those given, none with neither
            pid = str(rec["proposal_id"])
            if have is not None and cap is not None:  # LOP-B1: the trial's cap counts as spent while it runs
                prp.save(root, {**prp.load_proposal(root, pid), "reserved_usd": cap})
            try:
                judge = ex if rec.get("side") == "grader" else None
                tr = trl.trial(root, spec, pid, trl.ChildRuns(repo=root.parent, registry=registry), cap_usd=cap,
                               judge_executor=judge, limits=t.get("limits"))  # PRP-B7: a given monthly cap refuses it
            except trl.TrialRefused as exc:
                note("loop_skipped", step="trial", reason="refused", detail=str(exc)[:200])
                continue
            finally:
                prp.release_reservation(root, pid)
                reads = Reads(root)  # IMD-B38: the trial's child runs wrote findings the kept clusters do not hold
            tr["author"] = "loop"
            trl.save(root, tr)
            add("trials", tr)
            out["trial"] = out["trial"] or tr.get("trial_id")
            note("loop_trialled", trial=tr.get("trial_id"), decision=tr.get("decision"), reason=tr.get("reason"))
            try:  # PRP-B25: one result comment per issue of the cluster; its failure never stops the pull request
                trl.comment_result(root, tr, host, autonomy=level, thread=str(t.get("thread") or ""), rows=reports)
            except Exception as exc:  # noqa: BLE001 - best effort (SIL-B1)
                note("loop_skipped", step="trial_comment", reason="error", error=type(exc).__name__)
            if tr.get("decision") == "shown_better":  # PRP-B8: a draft pull request, never a merge
                open_draft(spec, prp.load_proposal(root, pid))


def prp_dirty(package: Path) -> list[str]:
    from tempergraph.improve import proposals as prp

    return prp.package_dirty(package)
