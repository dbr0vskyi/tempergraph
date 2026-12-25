"""`attention` (CLI-B6, AC-5): everything waiting on a person, oldest first, with the command that answers it.

Built from the status document of each state root and the last `pause` record of each paused thread, and from the
schedules of the home store (the items of TCK-B24 and `trigger_stale`, TCK-B7); reads only and calls no model (OVR-B15).
Orchestration items join with orchestration (release 4).
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.contracts import WorkflowSpec
from tempergraph.durability import carry as carrymod
from tempergraph.durability.status import listed, split_thread
from tempergraph.durability.status import row as status_row
from tempergraph.run.events import records
from tempergraph.store.layout import run_dir


def _since(text: Any) -> float | None:
    try:
        return datetime.fromisoformat(str(text).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _rows(state_root: Path, specs: Mapping[str, WorkflowSpec]) -> list[dict[str, Any]]:
    """The status rows `attention` reads. A finished thread whose short record is current (LOS-B24, LOS-B26) has none:
    nothing of it waits, so neither its checkpoint nor its run log is read, unless the carry marker, read now, says
    the remote refused the deletion of its branch (CAR-B11). Every other thread is read in full."""
    rows: list[dict[str, Any]] = []
    for spec, tid, record in listed(state_root, specs):
        task = split_thread(tid)[1]
        if record is not None and carrymod.marker(state_root, spec.name, task).get("state") != "delete_failed":
            continue
        try:
            rows.append(status_row(state_root, spec, tid))
        except Exception as exc:  # noqa: BLE001 - one unreadable thread marks only its row (DUR-B10, DUR-B3, DUR-B11)
            rows.append({"thread_id": tid, "workflow": spec.name, "state": "unreadable", "error": type(exc).__name__})
    return rows


def items(state_root: Path, specs: Mapping[str, WorkflowSpec], now: float | None = None) -> list[dict[str, Any]]:
    now = datetime.now(UTC).timestamp() if now is None else now
    out: list[dict[str, Any]] = []
    for row in _rows(state_root, specs):
        gates = row.get("pending_gates") or []
        if row.get("state") == "paused" and gates:
            wf, _, task = str(row["thread_id"]).partition("/")
            pauses: dict[tuple[str, Any], dict[str, Any]] = {}
            for r in records(run_dir(state_root, wf, task) / "run.jsonl"):
                if r.get("kind") == "pause" and r.get("unit"):  # MAP-B21: the items of a map pause at one unit
                    pauses[(str(r["unit"]), r.get("item"))] = r
                    pauses[(str(r["unit"]), None)] = r
            stop: dict[str, Any] | None = None
            try:  # SDD-B4, SDD-B5: one document for the thread, built from files opened read-only
                import json

                from tempergraph.observe import stop_document

                stop = json.loads(stop_document.to_json(
                    stop_document.fit(stop_document.build(state_root, specs[wf], str(row["thread_id"])))))
            except Exception:  # noqa: BLE001 - a document that cannot be built leaves the item without one
                stop = None
            for g in gates:
                unit = str(g.get("unit"))
                p = (pauses.get((unit, g.get("item"))) or pauses.get((unit.split(".", 1)[0], g.get("item")))
                     or pauses.get((unit, None)) or {})
                since = _since(p.get("ts"))
                reason = p.get("question") or p.get("reason") or g.get("kind")
                out.append({"thread_id": row["thread_id"], "workflow": row.get("workflow"), "alias": row.get("alias"),
                            "unit": g.get("unit"), "item": g.get("item"), "kind": g.get("kind"),
                            "waiting_since": p.get("ts"), "age_s": round(now - since, 1) if since else None,
                            "reason": reason, "decisions": p.get("decisions"), "command": g.get("resume"),
                            "state_root": str(state_root),
                            **({"schedule": row["schedule"]} if row.get("schedule") else {}),  # TCK-B4: a scheduled run's pause
                            **({"stop": stop} if stop is not None else {})})
        elif row.get("hand_over"):  # LRH-B5: a lost runner that awaits `handover`; no text of the run
            wf, _, task = str(row["thread_id"]).partition("/")
            recs = records(run_dir(state_root, wf, task) / "run.jsonl")
            at = recs[-1].get("ts") if recs else None
            since = _since(at)
            out.append({"thread_id": row["thread_id"], "workflow": row.get("workflow"), "alias": row.get("alias"),
                        "unit": None, "item": None, "kind": "lost_runner",
                        "waiting_since": at, "age_s": round(now - since, 1) if since else None,
                        "reason": "the runner was lost; awaits hand-over", "decisions": None,
                        "command": row["hand_over"], "state_root": str(state_root)})
        elif row.get("carry") == "delete_failed":  # CAR-B11: remote refused the state-branch deletion at finish
            wf, _, task = str(row["thread_id"]).partition("/")
            branch = carrymod.branch_name(wf, task)
            out.append({"thread_id": row["thread_id"], "workflow": row.get("workflow"), "alias": row.get("alias"),
                        "unit": None, "item": None, "kind": "carry_delete_failed",
                        "waiting_since": None, "age_s": None,
                        "reason": f"remote refused deletion of {branch}",
                        "decisions": None, "command": f"tempergraph carry drop {wf} {task}",
                        "state_root": str(state_root)})
    return out


STALE_INTERVALS = 3  # TCK-B7: a heartbeat older than this many tick intervals is stale
BLOCKING_AT = 3  # SCH-B22: overlap skips behind one unfinished fire


def _item(kind: str, sid: str, reason: str, command: str, at: Any, now: float, **extra: Any) -> dict[str, Any]:
    since = _since(at)
    return {"thread_id": None, "workflow": None, "alias": None, "unit": None, "item": None, "kind": kind,
            "schedule_id": sid, "waiting_since": at, "age_s": round(now - since, 1) if since else None, "reason": reason,
            "decisions": None, "command": command, "state_root": None, **extra}


def _last(log: list[dict[str, Any]], kind: str, reason: str | None = None) -> dict[str, Any] | None:
    return next((e for e in reversed(log) if e.get("kind") == kind and (reason is None or e.get("reason") == reason)), None)


def trigger_stale(home: Path | None = None, now: float | None = None) -> dict[str, Any] | None:
    """TCK-B7: active schedules and a `last_tick_at` older than three intervals; reads only."""
    from tempergraph.schedule import store, tick

    now = datetime.now(UTC).timestamp() if now is None else now
    beat = tick.read_heartbeat(home)
    if not beat or not any(e.get("state") == "active" for e in store.list_entries(home)):
        return None
    last = _since(beat.get("last_tick_at"))
    interval = int(beat.get("interval_s") or 60)
    if last is None or now - last <= STALE_INTERVALS * interval:
        return None
    return {"kind": "trigger_stale", "age_s": round(now - last, 1), "interval_s": interval, "last_tick_at": beat.get("last_tick_at"),
            "command": "tempergraph schedule trigger status"}


def schedule_items(home: Path | None = None, now: float | None = None) -> list[dict[str, Any]]:
    """TCK-B24: `schedule_missed`, `schedule_paused`, `schedule_budget`, `schedule_refused` and `blocking_schedule`,
    read from the schedules' entries and fire logs; each names its schedule and the command that answers it."""
    from tempergraph.schedule import store

    now = datetime.now(UTC).timestamp() if now is None else now
    out: list[dict[str, Any]] = []
    for entry in store.list_entries(home):
        sid, state = str(entry["schedule_id"]), entry.get("state")
        if state == "removed":
            continue
        log = store.read_log(sid, home)
        if state == "paused" and (p := _last(log, "paused", "failures")):
            out.append(_item("schedule_paused", sid, f"paused after {p.get('failures')} failures",
                             f"tempergraph schedule resume {sid}", p.get("at"), now))
        if (entry.get("when") or {}).get("kind") == "once" and (m := _last(log, "missed")):
            out.append(_item("schedule_missed", sid, f"the one-time slot {m.get('slot')} passed unstarted",
                             f"tempergraph schedule fire {sid}", m.get("at"), now))
        if b := _last(log, "skipped", "budget"):
            out.append(_item("schedule_budget", sid, f"the {(entry.get('budget') or {}).get('period')} budget is spent",
                             f"tempergraph schedule edit {sid} --budget <period>:<usd>", b.get("at"), now))
        handled = [e for e in log if e.get("kind") in ("started", "skipped", "missed", "refused")]
        if handled and handled[-1].get("kind") == "refused":
            r = handled[-1]
            who = f" ({r['executor']})" if r.get("executor") else ""
            out.append(_item("schedule_refused", sid, f"{r.get('reason')}{who}: {r.get('message') or 'the fire was refused'}",
                             f"tempergraph schedule show {sid}", r.get("at"), now, executor=r.get("executor")))
        ended = {e.get("fire_id") for e in log if e.get("kind") == "ended"}
        open_fire = next((e for e in reversed(log) if e.get("kind") == "started" and e.get("fire_id") not in ended), None)
        if open_fire is not None:
            n = sum(1 for e in log if e.get("kind") == "skipped" and e.get("reason") == "overlap"
                    and str(e.get("at") or "") >= str(open_fire.get("at") or ""))
            if n >= BLOCKING_AT:
                out.append(_item("blocking_schedule", sid, f"{n} slots were skipped behind {open_fire.get('thread')}",
                                 f"tempergraph status {open_fire.get('thread')}", open_fire.get("at"), now,
                                 blocking_schedule=n))
    return out


def loop_summaries(state_root: Path) -> list[dict[str, Any]]:
    """CLI-B20: for each workflow, its newest `loop_summary` when it holds a finding, an observation or a failed review
    (`review_failed`, the failed reviews by error class; `{}` in an older summary). Reads only."""
    from tempergraph.improve import loop_summary

    out: list[dict[str, Any]] = []
    base = state_root / "runs"
    for wdir in sorted(base.iterdir()) if base.is_dir() else ():
        s = loop_summary.newest(state_root, wdir.name) if wdir.is_dir() else None
        held = s.get("review_failed") if s is not None else None
        failed = {str(k): int(v) for k, v in held.items()} if isinstance(held, dict) else {}
        if s is None:
            continue
        sent = [x for x in s.get("sent") or [] if isinstance(x, dict)] if isinstance(s.get("sent"), list) else []
        waiting = int(s.get("waiting") or 0) if isinstance(s.get("waiting"), int) else 0
        withheld = int(s.get("withheld") or 0) if isinstance(s.get("withheld"), int) else 0
        notice = s.get("notice") if isinstance(s.get("notice"), str) and s.get("notice") else None
        passes, since = loop_summary.hold_streak(loop_summary.workflow_passes(state_root, wdir.name))
        holds = passes >= loop_summary.HOLD_STREAK_FROM
        if not (holds or s.get("recorded") or s.get("top") or failed or sent or waiting or withheld or notice):
            continue
        thread = str(s.get("thread") or "")
        hold = {"hold_unavailable": {"passes": passes, "since": since}} if holds else {}
        out.append({**hold, "workflow": wdir.name, "thread": thread, "at": s.get("ts"),
                    "recorded": int(s.get("recorded") or 0),
                    "filed": int(s.get("filed") or 0), "top": list(s.get("top") or []), "review_failed": failed,
                    "sent": sent, "waiting": waiting, "withheld": withheld,
                    **({"notice": notice} if notice else {}),
                    "command": f"tempergraph improve review show {thread}", "state_root": str(state_root)})
    return out


def waiting_proposals(state_root: Path, now: float) -> list[dict[str, Any]]:
    """LOP-B10: the loop's own proposals that are `drafted` or `shown_better` and have no pull request, each with the
    command that opens it. Reads only; a record that cannot be read is left out."""
    from tempergraph.improve import proposals as prp

    out: list[dict[str, Any]] = []
    folder = prp.proposals_dir(state_root)
    for path in sorted(folder.glob("*.json")) if folder.is_dir() else ():
        try:
            rec = prp.load_proposal(state_root, path.stem)
        except Exception:  # noqa: BLE001 - a record that cannot be read, a newer schema included, is left out
            continue
        if rec.get("author") != "loop" or rec.get("state") not in ("drafted", "shown_better") \
                or rec.get("pull_request"):
            continue
        since = _since(rec.get("at"))
        out.append({"workflow": rec.get("workflow"), "id": path.stem, "state": rec.get("state"),
                    "age_s": round(now - since, 1) if since else None, "untried": bool(rec.get("untried")),
                    "command": f"tempergraph improve open {path.stem}", "state_root": str(state_root),
                    **({"blocked": str(rec["publish_blocked"])} if rec.get("publish_blocked") else {})})
    return out


def attention(roots: list[Path], specs: Mapping[str, WorkflowSpec], now: float | None = None,
              home: Path | None = None) -> dict[str, Any]:
    found: list[dict[str, Any]] = []
    loop: list[dict[str, Any]] = []
    proposals: list[dict[str, Any]] = []
    missing = []
    for root in roots:
        if not root.is_dir():
            missing.append(str(root))
            continue
        found += items(root, specs, now)
        loop += loop_summaries(root)
        proposals += waiting_proposals(root, datetime.now(UTC).timestamp() if now is None else now)
    proposals.sort(key=lambda p: (p["age_s"] is None, -(p["age_s"] or 0)))  # oldest first
    found += schedule_items(home, now)
    found.sort(key=lambda i: (i["waiting_since"] is None, i["waiting_since"] or ""))
    loop.sort(key=lambda s: str(s.get("at") or ""), reverse=True)  # newest first
    doc: dict[str, Any] = {"schema_version": 1, "items": found, "proposals": proposals, "loop": loop,
                           "missing_roots": missing}
    stale = trigger_stale(home, now)
    if stale:
        doc["trigger_stale"] = stale  # TCK-B7
    return doc


def shows(s: dict[str, Any]) -> bool:
    """Whether the newest summary has something for `loop_line` to show."""
    return bool(s.get("recorded") or s.get("top") or s.get("review_failed") or s.get("sent") or s.get("waiting")
                or s.get("withheld") or s.get("notice"))


def hold_line(s: dict[str, Any]) -> str:
    """HLF-B16: the workflow, the failing passes in a row and the time of the oldest; empty without the member."""
    h = s.get("hold_unavailable")
    if not isinstance(h, dict):
        return ""
    return f"  hold  {s['workflow']}: unavailable for {h['passes']} consecutive passes since {h['since']}"


def loop_line(s: dict[str, Any]) -> str:
    """The text form of one summary: the counts, the failed reviews by error class when any (`16 reviews failed:
    usage_limit 16`), then each observation, then the command (no note text)."""
    rows = "".join(f"\n        {o.get('category')}  {o.get('unit')}  {o.get('confidence')}" for o in s.get("top") or [])
    failed = s.get("review_failed") or {}
    lost = f", {sum(failed.values())} reviews failed: " + ", ".join(f"{k} {n}" for k, n in sorted(failed.items())) \
        if failed else ""
    from tempergraph.improve import reports

    reported = ""
    if s.get("sent") or s.get("waiting") or s.get("withheld") or s.get("notice"):
        reported = "".join(f"\n        {reports.report_line({**x, 'state': 'sent'})}" for x in s.get("sent") or [])
        reported += f"\n        {s.get('waiting') or 0} waiting, {s.get('withheld') or 0} withheld"
        if s.get("notice"):
            reported += f"\n        {s['notice']}"
    return (f"  loop  {s['thread']}: {s['recorded']} recorded, {s['filed']} filed{lost}{rows}{reported}\n"
            f"        {s['command']}")


def _age(age: float | None) -> str:
    if age is None:
        return "?"
    return f"{int(age // 3600)}h{int(age % 3600 // 60):02d}m" if age >= 3600 else f"{int(age // 60)}m"


def proposal_line(p: dict[str, Any]) -> str:
    """LOP-B10: one waiting proposal with its age, then the command that opens it."""
    untried = "  untried" if p["untried"] else ""
    blocked = f"  not pushed: {p['blocked']}" if p.get("blocked") else ""  # LOP-B14
    return (f"{_age(p['age_s']):>6}  proposal  {p['workflow']}  {p['id']}  {p['state']}{untried}{blocked}\n"
            f"        {p['command']}")


def stale_line(s: dict[str, Any]) -> str:
    return (f"  trigger_stale  no tick for {int(s['age_s'] // 60)}m (interval {s['interval_s']}s)\n"
            f"        {s['command']}")


def line(i: dict[str, Any]) -> str:
    when = _age(i.get("age_s"))
    if i.get("schedule_id") and not i.get("unit"):  # a schedule item (TCK-B24)
        return f"{when:>6}  {i['kind']}  {i['schedule_id']}: {i['reason']}\n        {i['command']}"
    where = f"{i['unit']}" + (f"[{i['item']}]" if i.get("item") else "")
    sched = f"  (schedule {i['schedule']['schedule_id']})" if i.get("schedule") else ""
    if i.get("kind") == "lost_runner":  # LRH-B5: no unit to show
        return f"{when:>6}  {i.get('alias') or i['thread_id']}  {i['kind']}: {i['reason']}\n        {i['command']}"
    return f"{when:>6}  {i.get('alias') or i['thread_id']}  {where}  {i['kind']}: {i['reason']}{sched}\n        {i['command']}"
