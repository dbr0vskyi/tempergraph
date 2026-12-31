"""The loop child: judged lenses after a final exit, then filing (SIL-B1, SIL-B10, SIL-B17, SIL-B18; T12.1.5).

The run's exit writes a hand-off ticket (ids, enums and paths only, never request text) under the home and
starts `python -m tempergraph.improve.child drain` through the detached child launcher (SEC-B7). The child
claims each ticket, runs the friction judge over the findings' metadata, decides each candidate with the filing
rules and files. Its failure never reaches the parent: the parent has exited and its exit code is written.

Release 1 shape: a fixed engine program of one judged session per ticket, not a compiled workflow; the judge
follows the run's judge executor on the mid-tier alias for 1800 s. The outcome lens spends no session: its
candidates are the final criteria the outcome gate's own judge graded unmet, and they file only while that judge
is `accepted` by calibration (SIL-B7, JCL); until then they are recorded `uncalibrated`. Like all filing code,
this module never opens the evidence file.
"""

from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import json
import os
import re
import sys
import time
import uuid
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.contracts import SessionOptions, SessionRequest, ViewSet, WorkflowSpec, effort_facts
from tempergraph.docs import append_jsonl, write_json
from tempergraph.durability import lock as durability_lock
from tempergraph.executors.registry import Registry, default_registry
from tempergraph.improve import autonomy, cause_ids, escape, filing, params, pause_facts, pr_later
from tempergraph.improve.codehost import CodeHost, GhCodeHost
from tempergraph.improve.record import read_findings
from tempergraph.package.held import registered_root
from tempergraph.run.log import Ledger, LiveSink, estimate
from tempergraph.store.layout import home_path, now_iso, run_dir

ALIAS = "medium"
EFFORT = "max"  # the loop reads session logs: Sonnet thinks at its most (SIL-B17)
TIMEOUT_S = 1800
clock = time.time  # replaceable, so a test runs the wait of SIL-B25 on a fake clock


def filing_clock() -> datetime:
    """The time a ticket files at (ISS-B13 day bound, mute age); replaceable, so a test makes two UTC days."""
    return datetime.now(UTC)


def _ticket_cap(t: Mapping[str, Any]) -> int | None:
    """ICAP-B2: the ticket's `issue_cap`; None (no cap) when it holds none or a value that is not a whole number
    from 0 to 50."""
    v = t.get("issue_cap")
    return v if isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 50 else None


def _related_max(t: Mapping[str, Any]) -> int | None:
    """LLIM-B1: the ticket's `limits.loop_related_max`; None (every candidate is listed) when it holds none."""
    v = (t.get("limits") or {}).get("loop_related_max")
    return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0 else None


sleep = time.sleep
FENCE = re.compile(r"```(?:json)?\s*\n(.*?)\n```", re.S)
BRIEF = """You review the friction of one workflow run for a self-improvement loop.

Each finding below was derived by rules from the run's records: a cause code, the side the rule blames
(`engine`, `workflow`, `executor:<name>` or `host`), the unit and a count. You see metadata only, never the
request or the outputs. For each finding decide whether the fault really lies on the side named, and how sure
you are (0 to 1). Say `attributed: false` when the records point elsewhere, for example a retry burst that
follows an infrastructure failure, or a check failure that a person's ruling caused.

An answer `attributed: true` can file the finding by the count whatever its confidence, so answer attribution
on the records, not on how sure you are of the remedy.

The section `What answered each pause` appears when a finding comes from a segment that ended in a pause. Each row
names the paused unit and item, why it paused, who answered it and how (the decision, whether a ruling or feedback
was given, never its words), the class of the decision's touch, whether the workspace changed between the pause and
the resume, and the verdict of the next gate of that unit and item. A `retry` that passes with the workspace
unchanged points at the judge or the check and not at the step, because the same work passed on a second look.
A `proceed` with a ruling says a person or the supervising caller overrode the gate, so the check's failure is not
by itself a fault of the step. An operator reason other than `plan` or `request` points away from the workflow's
step: `engine_defect`, `judge_error`, `environment` and `other` say the cause lay outside what the step did.

End with one fenced JSON block:
```json
{"findings": [{"fingerprint": "<id>", "attributed": true, "confidence": 0.8}]}
```"""


def tickets_dir(home: Path) -> Path:
    return home / "improve" / "tickets"


def loop_log(root: Path, workflow: str, task_id: str) -> Path:
    return run_dir(root, workflow, task_id) / "loop.jsonl"  # LOS-B7, LOS-B8, LOS-B9


def alias_of(t: Mapping[str, Any]) -> str:
    """The alias of the loop's own sessions: the run setting `loop_model` the ticket carries, else `medium`."""
    return str(t.get("alias") or ALIAS)


def options_of(t: Mapping[str, Any]) -> SessionOptions:
    """The options of the loop's own sessions: the run setting `loop_effort` the ticket carries, else `max`."""
    return SessionOptions(effort=t.get("effort") or EFFORT)  # type: ignore[arg-type]


def mode() -> str:
    return os.environ.get("TEMPERGRAPH_LOOP", "detached")


def declared_labels(spec: WorkflowSpec) -> list[Any] | None:
    """ISS-B1: `improvement.issue_labels` of the workflow's `tempergraph.json`; none when absent or unreadable."""
    if spec.package_root is None:
        return None
    try:
        doc = json.loads((spec.package_root / "tempergraph.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    got = (doc.get("improvement") or {}).get("issue_labels") if isinstance(doc, dict) else None
    return list(got) if isinstance(got, list) else None


def _prompts(spec: WorkflowSpec) -> dict[str, dict[str, str]]:
    """ALN-B25, ALN-B26: each unit's step prompt as declared: `text` (inline, or a package file read now),
    `default`, or `unreadable` with no text. A unit with no step has no entry."""
    from tempergraph.contracts import TextRef
    from tempergraph.model.text import TextUnreadable, load_text

    out: dict[str, dict[str, str]] = {}
    for name, u in spec.units.items():
        if u.step is None:
            continue
        p = u.step.prompt
        if p == "default":
            out[name] = {"kind": "default"}
            continue
        try:
            out[name] = {"kind": "text", "text": load_text(spec, p if isinstance(p, TextRef) else str(p))}
        except TextUnreadable:
            out[name] = {"kind": "unreadable"}
    return out


def hand_off(root: Path, spec: WorkflowSpec, task_id: str, thread: str, summary: Mapping[str, Any], *,
             dry_run: bool, judge_executor: str, home: Path | None = None, operator_review: str | None = None,
             run_cost_usd: float = 0.0, trial: bool = False, daily_cap_usd: float | None = None,
             loop_model: str | None = None, loop_effort: str | None = None, trigger: str | None = None,
             loop_autonomy: str | None = None, dry_source: str = "default", lift: bool = False,
             issue_cap: int | None = None, limits: Mapping[str, float] | None = None, base_branch: str = "",
             own_repository: str | None = None, told: dict[str, Any] | None = None,
             defect: bool = False) -> Path | None:
    """Writes the ticket when a judged lens fired at this final exit and there is a fault to judge, when the
    outcome lens has candidates, or when the session review (SRV-B13, SRV-B14, SRV-B15) has a depth other than none;
    a `signals` review whose plan has no depth (a clean first-pass stable run) writes none (SIL-B1, SRV-B4)."""
    from tempergraph.improve import proposals as prp
    from tempergraph.improve import review
    from tempergraph.improve.calibration import has_score
    from tempergraph.improve.record import unit_decls

    lenses = summary.get("lenses") or {}
    friction = bool(lenses.get("friction")) and bool(summary.get("fault_fingerprints"))
    outcome = bool(summary.get("outcome_fingerprints"))  # graded by the outcome gate's own judge: no new session
    cost = bool(lenses.get("cost"))  # LCR-B1: the cost lens's turn; model-free, it starts no session
    final = "lenses" in summary  # a final exit (SIL-B8)
    prob = review.probation(root, spec.name, spec.version)
    depth = review.effective(spec.session_review, operator_review, spec.improvement_mode, prob, trial) \
        if final else "off"
    setting = depth  # ALN-B1: the setting before the `signals` probe lowers the depth
    reason = "trial" if trial else "probation" if prob and spec.improvement_mode != "dev" else \
        "dev" if spec.improvement_mode == "dev" else "signal"
    if depth == "signals":  # SIL-B1, SRV-B4: a `signals` plan with no depth is no review, so it starts no child
        try:
            probe = review.plan_for(
                {"state_root": str(root), "workflow": spec.name, "task_id": task_id, "workflow_version": spec.version,
                 "review": "signals", "mode": spec.improvement_mode, "run_cost_usd": float(run_cost_usd or 0.0),
                 "fingerprints": list(summary.get("fingerprints") or []), "limits": dict(limits or {}),
                 "daily_cap_usd": autonomy.daily_cap(spec.improvement_mode, daily_cap_usd)}, reason=reason)
            if probe["depth"] == "none":
                depth = "off"
        except Exception:  # noqa: BLE001 - the loop is best effort: when the plan cannot be made, keep the setting
            pass
    # LFS-B2, LFS-B4, LFS-B6: the level, the dry run and the hold decide the filing; the improvement mode has no part
    level, why = prp.filing_level(spec, os.environ.get("TEMPERGRAPH_AUTONOMY"), loop_autonomy, lift)
    unreadable = prp.unreadable_level(spec, os.environ.get("TEMPERGRAPH_AUTONOMY"), loop_autonomy)  # PRP-B32
    held = level == "record"
    filing = "held" if held else "dry_run" if dry_run else "file"
    filing_source = (why if why in ("machine_hold", "declared_record") else "declared_record") if held else dry_source
    # PRP-B26: a final exit of a workflow with a proposal to watch reads its pull request, a clean exit included
    watch = final and not dry_run and not trial and level != "record" and (
        prp.watching(root, spec.name) or bool(pr_later.pending(root, spec.name)))  # OUT-B23: a recorded pull request too
    if not (friction or outcome or cost or defect) and depth == "off" and not watch:
        if final:  # ALN-B24: a final exit that makes no ticket leaves one record; a pause leaves none
            append_jsonl(loop_log(root, spec.name, task_id),
                         {"ts": now_iso(), "kind": "artifact_review_skipped", "reason": "no_ticket"})
        return None
    tid = uuid.uuid4().hex[:16]
    artifact_block: dict[str, Any] | None = None
    if final and (friction or outcome or depth != "off"):  # ALN-B1: no new trigger; a watch-only ticket carries none
        from tempergraph.model import flow
        from tempergraph.package.manifest import declared_step_files

        criteria = [{"unit": u, "id": str(c["id"]), "text": str(c["text"]),
                     **({"serves": list(c["serves"])} if c.get("serves") else {})}  # ALN-B33
                    for u, d in unit_decls(spec).items() for c in d["criteria"]]
        if spec.outcome is not None:
            criteria += [{"unit": flow.OUTCOME_UNIT, "id": str(c.id), "text": str(c.text)}
                         for c in spec.outcome.final]
        artifact_block = {"setting": setting, "mode_ok": spec.improvement_mode == "dev" or prob,
                          "statement": spec.outcome.statement if spec.outcome is not None else "",
                          "step_files": list(declared_step_files(spec.package_root)), "criteria": criteria,
                          "base_branch": base_branch, "prompts": _prompts(spec)}
    ticket = {"schema_version": 1, "ticket_id": tid, "thread": thread, "workflow": spec.name,
              "workflow_version": spec.version, "task_id": task_id, "state_root": str(root),
              "issue_repository": spec.issue_repository, "mode": spec.improvement_mode, "dry_run": dry_run,
              "executor": judge_executor, "fingerprints": list(summary.get("fingerprints") or []),
              "pause_fingerprints": list(summary.get("pause_fingerprints") or []),  # SIL-B28: judged, never reviewed
              "lenses": {"friction": friction, "outcome": outcome, "cost": cost, **({"defect": True} if defect else {})},
              "outcome_calibrated": outcome and has_score(spec, "outcome", root), "at": now_iso(),
              "review": depth, "review_reason": reason, "run_cost_usd": round(float(run_cost_usd or 0.0), 6),
              "units": unit_decls(spec) if depth != "off" else {},
              "autonomy": level, **({"level_unreadable": unreadable} if unreadable else {}), "issue_cap": issue_cap, "limits": dict(limits or {}), "filing": filing, "filing_source": filing_source, "watch_only": not (friction or outcome or cost or defect) and depth == "off",
              "daily_cap_usd": autonomy.daily_cap(spec.improvement_mode, daily_cap_usd),  # None when none is given
              "alias": loop_model or ALIAS, "effort": loop_effort or EFFORT, "trigger": trigger,
              "package_root": str(registered_root(spec)) if spec.package_root else None,  # never a held copy
              "issue_labels": declared_labels(spec), "own_repository": own_repository,
              "declared": declared_names(spec),  # LRF-B3: on every ticket, a review `off` included
              "rates_version": _current_version(spec)}  # LRC-B8: the version the rate rows are read against
    if artifact_block is not None:
        ticket["artifact"] = artifact_block
    path = tickets_dir(home or home_path()) / f"{tid}.json"
    write_json(path, ticket)
    if told is not None:  # SIL-B64: what the exit says of the loop that follows it
        told.update({k: ticket[k] for k in ("filing", "watch_only", "issue_repository")})
    return path


def _current_version(spec: WorkflowSpec) -> str | None:
    """CRV-B9: the content version the workflow's package gives now, else None; best effort (SIL-B1)."""
    from tempergraph.improve import rates

    return rates.current_version(spec)


def declared_names(spec: WorkflowSpec) -> dict[str, Any]:
    """LRF-B3: the names the run's workflow declares, for the ticket: its name, units, criterion ids (a unit's and the
    outcome's final ones), check ids and model aliases, with the units, criteria and checks of each sub-workflow it runs
    (SWF-B9). The loop child reads an `id` of a report against them."""
    from tempergraph.improve.record import unit_decls
    from tempergraph.model import flow, subworkflow

    def own(s: WorkflowSpec) -> tuple[list[str], list[str]]:
        found = [str(c["id"]) for d in unit_decls(s).values() for c in d["criteria"]]
        if s.outcome is not None:
            found += [str(c.id) for c in s.outcome.final]
        return found, [u.gate.check.qualname for u in s.units.values() if u.gate.check is not None]

    criteria, checks = own(spec)
    aliases: list[str] = []
    for m in [*spec.model_profile, *spec.model_profile.values(), *(u.step.model for u in spec.units.values() if u.step)]:
        aliases += [x for x in (m if isinstance(m, tuple | list) else (m,)) if isinstance(x, str)]
    units = [*spec.units, *([flow.OUTCOME_UNIT] if spec.outcome is not None else [])]
    kids: list[subworkflow.Child] = []
    for name in subworkflow.units_of(spec):  # a sub-workflow's units, `<child>/<unit>`, as `record.py` reads a child
        rec = spec.units[name].subworkflow
        kid = subworkflow.read_child(rec.workflow) if rec is not None else None
        if isinstance(kid, subworkflow.Child):
            kids.append(kid)
            units += [f"{name}/{u}" for u in kid.spec.units]
            kid_criteria, kid_checks = own(kid.spec)  # SWF-B9: a finding about the child's unit names the child's ids
            criteria += kid_criteria
            checks += kid_checks
    tools = [t for u in spec.units.values() if u.step for t in u.step.tools]  # LRF-B22: what the workflow grants
    outputs = [k for u in spec.units.values() for k in ((u.step.produces if u.step else {}) or
                                                        (u.script.produces if u.script else {}))]  # what units produce
    outputs += [k for u in spec.units.values() if u.subworkflow is not None for k in u.subworkflow.produces]
    arms = [a for u in spec.units.values() for a in (*u.route_targets, *((*u.switch.arms, *u.switch.arms.values())
                                                                         if u.switch is not None else ()))]  # RAS-B4
    texts: dict[str, str] = {}  # LRF-B17: a criterion's id to its non-empty declared text (CON-B7)
    for s in [spec, *(k.spec for k in kids)]:
        for d in unit_decls(s).values():
            texts.update({str(c["id"]): str(c["text"]) for c in d["criteria"] if str(c.get("text") or "").strip()})
        if s.outcome is not None:
            texts.update({str(c.id): str(c.text) for c in s.outcome.final if str(c.text or "").strip()})
    settings, defaults, choices, digests = _declared_settings(spec)
    prefixes = [c for u in spec.units.values() if u.step for c in u.step.commands] + list(spec.allow_commands)
    return {"workflow": spec.name, "units": units, "criteria": list(dict.fromkeys(criteria)),
            "checks": list(dict.fromkeys(checks)), "aliases": list(dict.fromkeys(aliases)),
            "tools": list(dict.fromkeys(tools)), "texts": texts, "outputs": list(dict.fromkeys(outputs)),
            "arms": list(dict.fromkeys(arms)),
            "settings": settings, "setting_defaults": defaults, "setting_choices": choices,  # LRC-B1: keys are ids
            "setting_digests": digests,
            "prefixes": list(dict.fromkeys(str(p) for p in prefixes if str(p)))}  # LRC-B5: never ids (LRF-B22)


def _declared_settings(spec: WorkflowSpec) -> tuple[list[str], dict[str, Any], dict[str, list[str]], dict[str, str]]:
    """LRC-B1: the concrete keys a run's `settings_resolved` rows use (`run.<name>`, `<unit>.<name>`,
    `judge:<unit>.<name>`, `settings.<name>`; `settings.targets`), the value each takes when no operator layer sets it
    (what the workflow declares, else the catalog's; RST-B22) where that is a number, a boolean or a word of a closed
    list, the closed list of each key that takes one, and, for a key whose declared value is text, a list or a path,
    a digest of it (`issue_context.value_digest`): the value itself is never carried, so that the reader decides
    whether a set value equals the declared one and nothing a workflow or an operator typed is published."""
    from tempergraph import settings as st
    from tempergraph.contracts import RunOptions
    from tempergraph.improve import issue_context, report_sets

    try:
        base: Any = st.resolve(spec, RunOptions()).values  # no operator layer: the declared value of every key
    except Exception:  # best effort (SIL-B1): the ticket then holds the keys and no default
        base = {}
    keys: list[str] = []
    defaults: dict[str, Any] = {}
    choices: dict[str, list[str]] = {}
    digests: dict[str, str] = {}
    text_keys = {f"settings.{n}" for n, decl in spec.settings.items() if decl.kind == "text"}  # a row holds their digest
    for target, name, _ in st.targets(spec):
        keys.append(target)
        words: list[str] = list(report_sets.SETTING_CHOICES.get(name, ()))
        if not name and target.removeprefix("settings.") in spec.settings:
            decl = spec.settings[target.removeprefix("settings.")]
            words = [str(c) for c in decl.choices or ()] if decl.kind == "choice" else []
        if words:
            choices[target] = words
        d = base.get(target)
        if isinstance(d, bool | int | float) or (isinstance(d, str) and d in words):
            defaults[target] = d
        elif isinstance(d, str | list | tuple):  # a text, a path or a list: only a digest of the row's form is carried
            shown: Any = hashlib.sha256(d.encode()).hexdigest()[:16] \
                if isinstance(d, str) and target in text_keys else d  # as `resolve` shows it
            digests[target] = issue_context.value_digest(shown)
    return list(dict.fromkeys(keys)), defaults, choices, digests


def started_for(root: Path, workflow: str, task_id: str, thread: str, trigger: str, home: Path | None = None) -> bool:
    """SIL-B31: a loop for this thread and trigger exists: a ticket waiting or claimed, or a `loop_started` record."""
    folder = tickets_dir(home or home_path())
    for path in [*folder.glob("*.json"), *folder.glob("*.claimed")] if folder.is_dir() else ():
        try:
            t = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(t, dict) and t.get("thread") == thread and t.get("trigger") == trigger \
                and str(t.get("state_root")) == str(root):
            return True
    try:
        lines = loop_log(root, workflow, task_id).read_text(encoding="utf-8").splitlines()
    except OSError:
        return False
    for ln in lines:
        with contextlib.suppress(ValueError):
            r = json.loads(ln)
            if isinstance(r, dict) and r.get("kind") == "loop_started" and r.get("trigger") == trigger:
                return True
    return False


def held_by_tickets(root: Path, thread: str, home: Path | None = None) -> set[str]:
    """SIL-B28: the fingerprints that a waiting or claimed ticket of the thread holds (`fingerprints` and
    `pause_fingerprints`), read as `started_for` reads the tickets."""
    folder = tickets_dir(home or home_path())
    out: set[str] = set()
    for path in [*folder.glob("*.json"), *folder.glob("*.claimed")] if folder.is_dir() else ():
        try:
            t = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(t, dict) and t.get("thread") == thread and str(t.get("state_root")) == str(root):
            out |= {str(x) for x in [*(t.get("fingerprints") or ()), *(t.get("pause_fingerprints") or ())]}
    return out


def recorded_judgements(root: Path, workflow: str,
                        task_id: str) -> dict[str, list[tuple[tuple[str, ...], dict[str, Any]]]]:
    """SIL-B49: the judge's answers recorded in the thread's loop log for each fingerprint, oldest first, each with the
    key ids it counts for (CID-B4); a failed read gives none."""
    out: dict[str, list[tuple[tuple[str, ...], dict[str, Any]]]] = {}
    findings = read_findings(root, workflow, task_id)
    try:
        lines = loop_log(root, workflow, task_id).read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for ln in lines:
        with contextlib.suppress(ValueError, TypeError, KeyError):
            r = json.loads(ln)
            if isinstance(r, dict) and r.get("kind") == "loop_judged":
                for a in r.get("answers") or ():
                    fp = str(a["fingerprint"])
                    got = {"attributed": a["attributed"] is True, "confidence": float(a["confidence"])}
                    out.setdefault(fp, []).append((filing.ids_at(findings, fp, r.get("ts")), got))
    return out


def launch(home: Path | None = None) -> bool:
    from tempergraph import detach

    return detach.start("tempergraph.improve.child", ("drain",), home or home_path())


def drain(home: Path | None = None, registry: Registry | None = None,
          host: Callable[[], CodeHost] = GhCodeHost) -> list[dict[str, Any]]:
    """Claims and processes every waiting ticket, oldest first; one ticket's failure never stops the next."""
    folder = tickets_dir(home or home_path())
    done: list[dict[str, Any]] = []
    seen: dict[tuple[str, str], str] = {}  # (state root, workflow) -> package root of the tickets this child took
    for path in sorted(folder.glob("*.json"), key=lambda p: p.stat().st_mtime) if folder.is_dir() else ():
        claim = path.with_suffix(".claimed")
        try:
            os.replace(path, claim)  # one child per ticket
        except OSError:
            continue
        try:
            t = json.loads(claim.read_text(encoding="utf-8"))
            done.append(process(t, registry or default_registry(), host()))
            seen[str(t["state_root"]), str(t["workflow"])] = str(t["package_root"])
        except Exception as exc:  # noqa: BLE001 - the loop is best effort (SIL-B1)
            done.append({"ticket": path.stem, "error": type(exc).__name__})
        finally:
            claim.unlink(missing_ok=True)
    fill_short_records(seen)  # LOS-B28: after the last ticket, when nobody waits for this child
    return done


def fill_short_records(seen: Mapping[tuple[str, str], str]) -> None:
    """LOS-B28: the short records that the threads of these workflows lack; best effort, never raises."""
    from tempergraph.package.loader import load
    from tempergraph.store import short_record

    for (root, _workflow), package in seen.items():
        try:
            short_record.backfill(Path(root), load(Path(package)))
        except Exception:  # noqa: BLE001 - a record that is not made is read in full (LOS-B25)
            continue


def _history(root: Path, workflow: str, thread: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    base = root / "runs" / workflow
    for d in sorted(base.iterdir()) if base.is_dir() else ():
        out += [f for f in read_findings(root, workflow, d.name) if f.get("thread") != thread]
    return out


def _records(root: Path, workflow: str, task_id: str) -> list[dict[str, Any]]:
    try:
        lines = (run_dir(root, workflow, task_id) / "run.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for ln in lines:
        with contextlib.suppress(ValueError):
            r = json.loads(ln)
            if isinstance(r, dict):
                out.append(r)
    return out


def _answered(findings: Sequence[Mapping[str, Any]], answers: Mapping[str, Mapping[str, str]]) -> str:
    """SIL-B37: one line for each finding of a paused segment: what answered the pause, in the words of `pause_facts`."""
    rows = []
    for f in findings:
        a = answers.get(str(f.get("fingerprint")))
        if a:
            w = a["workspace"]
            ruling = a.get("ruling", "not recorded")
            given = a.get("operator_reason")
            op_reason = f"operator reason `{given}`" if given in pause_facts.OPERATOR_REASONS \
                else "operator reason not given"
            rows.append(f"- `{f.get('fingerprint')}`: unit `{a.get('unit', '-')}` item `{a.get('item', '-')}`; "
                        f"reason `{a['reason']}`; decision `{a['decision']}`; caller `{a['caller']}`; "
                        f"ruling {'given' if ruling == 'given' else 'not given' if ruling == 'not given' else 'not recorded'}; "
                        f"feedback {a['feedback']}; touch `{a.get('touch', 'not recorded')}`; "
                        f"{op_reason}; "
                        f"workspace {w if w in ('changed', 'unchanged') else 'not recorded'}; "
                        f"next gate verdict `{a['next_gate']}`")
    return "\n## What answered each pause\n" + "\n".join(rows) + "\n" if rows else ""


def prompt(findings: Sequence[Mapping[str, Any]], records: Sequence[Mapping[str, Any]],
           answers: Mapping[str, Mapping[str, str]] | None = None) -> str:
    """Metadata only: findings, what answered each paused segment's pause, and the last segment's record kinds per
    unit with criterion ids."""
    starts = [i for i, r in enumerate(records) if r.get("kind") == "run_started"] or [0]
    bounds = list(zip(starts, [*starts[1:], len(records)], strict=False))
    bound = {id(f): pause_facts.segment_of(f, records) for f in findings}  # SIL-B51: the same binding as the facts row
    # SIL-B45: every earlier segment that holds a bound listed finding, then the last segment
    chosen = [b for b in bounds[:-1] if any(v == b for v in bound.values())] + [bounds[-1]]
    rows = [f"- `{f.get('fingerprint')}` cause `{f.get('cause')}` class {f.get('class')} side `{f.get('side')}` "
            f"unit `{(f['child'] + '/') if f.get('child') else ''}{f.get('unit') or '-'}` count {f.get('count')}"
            + (f" (a child of `{f.get('parent')}`: workflow `{f.get('workflow')}`)" if f.get("child") else "")
            for f in findings]
    sections = "".join(_segment_section(records[lo:hi], [f for f in findings if bound[id(f)] == (lo, hi)])
                       for lo, hi in chosen)
    return BRIEF + "\n\n## Findings\n" + "\n".join(rows) + "\n" + _answered(findings, answers or {}) + sections


def _segment_section(seg_records: Sequence[Mapping[str, Any]], findings: Sequence[Mapping[str, Any]] = ()) -> str:
    """One segment's record kinds per unit with criterion ids, headed by its exit code and the reason of its pause (the
    run's own exit reason for a segment that did not pause); never text (SIL-B45)."""
    counts: dict[str, dict[str, int]] = {}
    blockers: dict[str, set[str]] = {}
    for r in seg_records:
        unit = f"{r['child']}/{r.get('unit') or '-'}" if r.get("child") else str(r.get("unit") or "-")  # SWF-B9
        k = str(r.get("kind") or "")
        counts.setdefault(unit, {})[k] = counts.get(unit, {}).get(k, 0) + 1
        for cid in r.get("blockers") or () if k == "judgement" else ():
            blockers.setdefault(unit, set()).add(str(cid))
    done = next((r for r in reversed(seg_records) if r.get("kind") == "run_exit"), None)
    head = ""
    if done is not None and isinstance(done.get("exit_code"), int):
        raw = pause_facts.pause_reason(seg_records, findings) if done["exit_code"] == 3 else str(done.get("reason") or "-")
        why = re.sub(r"[^A-Za-z0-9_.:-]", "", raw) or "-"  # SIL-B45: a record's text never reaches the judge's prompt
        head = f" (exit code {done['exit_code']}, reason {why})"
    seg = [f"- `{u}`: " + ", ".join(f"{k} {n}" for k, n in sorted(c.items()))
           + (f"; blocked on {', '.join(sorted(blockers[u]))}" if u in blockers else "") for u, c in counts.items()]
    return f"\n## The segment's records{head}\n" + "\n".join(seg) + "\n"


def parse(text: str) -> dict[str, dict[str, Any]]:
    blocks = FENCE.findall(text or "")
    if not blocks:
        return {}
    try:
        doc = json.loads(blocks[-1])
    except ValueError:
        return {}
    out: dict[str, dict[str, Any]] = {}
    for row in doc.get("findings") or [] if isinstance(doc, dict) else []:
        if isinstance(row, dict) and isinstance(row.get("confidence"), (int, float)):
            out[str(row.get("fingerprint"))] = {"attributed": row.get("attributed") is True,
                                                "confidence": max(0.0, min(1.0, float(row["confidence"])))}
    return out


def _ids_key(f: Mapping[str, Any]) -> tuple[str, tuple[str, ...]]:
    return str(f.get("fingerprint")), cause_ids.key_ids(f)


def _latest(findings: Sequence[Mapping[str, Any]], fps: set[str]) -> list[Mapping[str, Any]]:
    """The latest finding of each fingerprint and set of key ids (CID-B2)."""
    by: dict[tuple[str, tuple[str, ...]], Mapping[str, Any]] = {}
    for f in findings:
        if str(f.get("fingerprint")) in fps:
            by[_ids_key(f)] = f
    return list(by.values())


def _retry_usage_limited(t: Mapping[str, Any], registry: Registry, log: Path, limited: Sequence[Mapping[str, Any]],
                         cost: dict[str, float], left: float | None,
                         kinds: dict[str, dict[str, float]] | None = None) -> None:
    """SIL-B25, SIL-B26: wait for the latest reset reported within `review.retry_wait_hours` and run those reviews once
    more, every record marked `retry`, within the money caps. Never waits in the foreground (`TEMPERGRAPH_LOOP=inline`)
    or for an unknown or distant reset, and never runs a third time. A retry's failure is recorded and stops nothing."""
    if mode() == "inline":
        return
    bound = clock() + float(params.value("review.retry_wait_hours")) * 3600
    due = [e for e in limited if isinstance(e.get("resets_at"), int | float) and not isinstance(e.get("resets_at"), bool)
           and float(e["resets_at"]) <= bound]
    if not due:
        return
    try:
        from tempergraph.improve import review

        wait = max(float(e["resets_at"]) for e in due) - clock()
        if wait > 0:
            sleep(wait)
        spent = cost["reported"] + cost["estimated_only"]
        rv = review.run(t, registry, reason=str(t.get("review_reason") or "dev"),
                        keys=[str(e["session_key"]) for e in due], force_full=True, retry=True,
                        room=None if left is None else round(left - spent, 6))
        cost["reported"] += rv["cost"]["reported"]
        cost["estimated_only"] += rv["cost"]["estimated_only"]
        if kinds is not None:
            kinds["reviews"]["reported"] += rv["cost"]["reported"]
            kinds["reviews"]["estimated"] += rv["cost"]["estimated_only"]
    except Exception as exc:  # noqa: BLE001 - best effort (SIL-B1); the failure is a review that raised (SRV-B29)
        append_jsonl(log, {"ts": now_iso(), "kind": "review_failed", "error_class": "error",
                           "error": type(exc).__name__, "retry": True})


def _cost_lens(t: Mapping[str, Any], root: Path, log: Path) -> list[dict[str, Any]]:
    """LCR-B1: on the cost lens's turn, its rules over the version's runs, recorded as findings of the thread, and one
    `loop_lens` record with the window's runs and the findings by rule; a failure is recorded and files nothing."""
    if not (t.get("lenses") or {}).get("cost"):
        return []
    from tempergraph.improve import lenses

    try:
        doc, lines = lenses.record_cost(root, str(t["workflow"]), t.get("workflow_version"), str(t["task_id"]),
                                        str(t["thread"]))
    except Exception as exc:  # noqa: BLE001 - best effort (SIL-B1)
        append_jsonl(log, {"ts": now_iso(), "kind": "loop_skipped", "step": "cost", "reason": "error",
                           "error": type(exc).__name__})
        return []
    rules: dict[str, int] = {}
    for f in lines:
        rules[str(f["rule"])] = rules.get(str(f["rule"]), 0) + 1
    append_jsonl(log, {"ts": now_iso(), "kind": "loop_lens", "lens": "cost", "status": doc.get("status"),
                       "runs": doc.get("runs"), "findings": rules})
    return lines


def process(t: Mapping[str, Any], registry: Registry, host: CodeHost) -> dict[str, Any]:
    root = Path(str(t["state_root"]))
    wf, task, thread = str(t["workflow"]), str(t["task_id"]), str(t["thread"])
    log = loop_log(root, wf, task)
    judged_fps = {*(t.get("fingerprints") or ()), *(t.get("pause_fingerprints") or ())}  # SIL-B28
    mine = _latest(read_findings(root, wf, task), judged_fps)
    faults = [f for f in mine if f.get("class") == "fault" and f.get("lens") not in ("outcome", "review", "defect")]
    append_jsonl(log, {"ts": now_iso(), "kind": "loop_started", "ticket": t.get("ticket_id"),
                       "lenses": t.get("lenses"), "findings": len(mine), "trigger": t.get("trigger"),
                       "fingerprints": sorted(judged_fps),
                       "held": t.get("autonomy") == "record" or bool(t.get("dry_run"))})  # SIL-B47: handed again
    escaped: list[tuple[dict[str, Any], str]] = []  # the escape findings this read recorded, with their run's task
    if t.get("autonomy") != "record" and not t.get("dry_run"):  # PRP-B26, PRP-B27, PRP-B28: best effort (SIL-B1)
        try:
            from tempergraph.improve import proposals as prp

            prp.sync_pr_state(root, wf, host)
        except Exception as exc:  # noqa: BLE001
            append_jsonl(log, {"ts": now_iso(), "kind": "loop_skipped", "step": "pr_state", "reason": "error",
                               "error": type(exc).__name__})
        try:  # OUT-B23, OUT-B24, OUT-B25: the pull requests that runs of the workflow recorded
            # OUT-B30: one read at a time for the workflow, so overlapping reads leave one entry and one finding
            with durability_lock.exclusive(root / "locks" / "pull-request-read" / f"{wf}.lock"):
                for got in pr_later.read(root, wf, host):
                    if got.get("error"):  # OUT-B31: one record, no text, and the other pull requests are read
                        append_jsonl(log, {"ts": now_iso(), "kind": "loop_skipped", "step": "pull_request_read",
                                           "reason": "error", "thread": got["thread_id"], "number": got["number"],
                                           "error": got["error"]})
                        continue
                    try:  # OUT-B32: the finding follows the state, appended entry or not
                        lines = escape.record(root, wf, got["thread_id"], got["changed"])  # SIL-B33: no model call
                    except Exception as exc:  # noqa: BLE001 - left to the next read
                        append_jsonl(log, {"ts": now_iso(), "kind": "loop_skipped", "step": "pull_request_read",
                                           "reason": "error", "thread": got["thread_id"],
                                           "error": type(exc).__name__})
                        continue
                    if lines and t.get("mode") == "stable":  # SIL-B10: the outcome lens, for the earlier run
                        append_jsonl(log, {"ts": now_iso(), "kind": "loop_lens", "lens": "outcome",
                                           "trigger": "outcome_escape", "thread": got["thread_id"]})
                    escaped += [(f, got["task"]) for f in lines]
        except Exception as exc:  # noqa: BLE001
            append_jsonl(log, {"ts": now_iso(), "kind": "loop_skipped", "step": "pull_request_read", "reason": "error",
                               "error": type(exc).__name__})
        try:  # PRP-B9: a proposal that has just become merged is compared in the same ticket
            from tempergraph.improve import release

            release.compare_due(root, wf, host, filing.Outbox.at(root))
        except Exception as exc:  # noqa: BLE001
            append_jsonl(log, {"ts": now_iso(), "kind": "loop_skipped", "step": "release", "reason": "error",
                               "error": type(exc).__name__})
    if t.get("watch_only"):  # ALN-B24: a watch-only ticket makes no artifact review, an escape or not
        append_jsonl(log, {"ts": now_iso(), "kind": "artifact_review_skipped", "reason": "watch_only"})
    if t.get("watch_only") and not escaped:  # a read of the pull request and nothing else: no judge, review, filing or ledger row
        return {"ticket": t.get("ticket_id"), "thread": thread, "results": [], "cost": {"reported": 0.0,
                                                                                      "estimated_only": 0.0},
                "acted": {}}
    judged: dict[tuple[str, tuple[str, ...]], dict[str, Any]] = {}  # by fingerprint and key ids (CID-B4)
    cost = {"reported": 0.0, "estimated_only": 0.0}
    kinds: dict[str, dict[str, float]] = {k: {"reported": 0.0, "estimated": 0.0}  # LLIM-B7: the same cost, by kind
                                          for k in ("judges", "reviews", "analyses", "proposals", "trials")}
    left = autonomy.room(t, root)  # SIL-B19, SIL-B20: stable mode's daily cap skips the judges; records are still written
    capped = left is not None and left <= 0
    if capped:
        append_jsonl(log, {"ts": now_iso(), "kind": "loop_skipped", "step": "judges", "reason": "daily_cap"})
    try:  # FFD-B1: the answers recorded before this exit's own; a failed read gives none
        earlier = filing.answers_by_ids(root, wf, exclude=log)  # this thread's one answer is counted once, by decide
    except Exception:  # noqa: BLE001 - best effort (SIL-B1)
        earlier = {}
    try:  # FFD-B14: the workflow's threads that reached a final exit, read once; a failed read counts the exit's own
        threads_final = filing.final_threads(root, wf, task)
    except Exception:  # noqa: BLE001 - best effort (SIL-B1)
        threads_final = 1
    try:  # SIL-B37: what answered each pause; the loop is best effort (SIL-B1), so a failed read leaves it out
        answered = pause_facts.of(root, wf, task, faults)
    except Exception:  # noqa: BLE001
        answered = {}
    recorded = recorded_judgements(root, wf, task) if (t.get("lenses") or {}).get("friction") else {}
    for f in faults:  # SIL-B49, CID-B4: the latest recorded answer that counts for the finding's key ids
        fp, ids = _ids_key(f)
        prior = next((a for got, a in reversed(recorded.get(fp, [])) if cause_ids.counts(got, ids)), None)
        if prior is not None:
            judged[(fp, ids)] = prior
    unanswered = [f for f in faults if _ids_key(f) not in judged
                  and str(f.get("cause") or "").split(":", 1)[0] not in filing.JUDGE_FAULT_CAUSES]  # JFF-B4: the program decides
    if (t.get("lenses") or {}).get("friction") and unanswered and not capped:
        ex = registry.get(str(t.get("executor") or "claude"))
        sdir = run_dir(root, wf, task) / "loop" / "sessions" / f"friction-{t.get('ticket_id')}"
        req = SessionRequest(kind="judge", prompt=prompt(unanswered, _records(root, wf, task), answered), workdir=root,
                             alias=alias_of(t), session_key=f"loop.{t.get('ticket_id')}.judge", timeout_s=TIMEOUT_S,
                             session_dir=sdir, options=options_of(t))
        res = ex.run_judge(req, ViewSet(tool_less=True), LiveSink(sdir))
        if res.usage.reported_cost_usd is not None:
            cost["reported"] += res.usage.reported_cost_usd
            kinds["judges"]["reported"] += res.usage.reported_cost_usd
        else:
            est = float(res.usage.estimated_cost_usd or estimate(res.usage, res.model) or 0.0)
            cost["estimated_only"] += est
            kinds["judges"]["estimated"] += est
        got = parse(res.text) if res.ok else {}
        judged.update({_ids_key(f): got[fp] for f in unanswered if (fp := str(f.get("fingerprint"))) in got})
        answers = [{"fingerprint": fp,  # SIL-B36: what the judge answered, none of its text
                    "confidence": got[fp]["confidence"], "attributed": got[fp]["attributed"]}
                   for fp in dict.fromkeys(str(f.get("fingerprint")) for f in unanswered) if fp in got]
        append_jsonl(log, {"ts": now_iso(), "kind": "loop_judged", "lens": "friction", "executor": ex.name,
                           "alias": alias_of(t), **effort_facts(options_of(t).effort, res), "ok": res.ok,
                           "parsed": bool(got), "usage": dataclasses.asdict(res.usage),
                           "session_id": res.session_id, "answers": answers})
    reviewed_before = {str(f.get("fingerprint")) for f in read_findings(root, wf, task) if f.get("lens") == "review"}
    limited: list[dict[str, Any]] = []  # SIL-B25: the reviews that failed as `usage_limit`, with the reported reset
    categories: frozenset[str] = frozenset()
    if str(t.get("review") or "off") != "off" and not capped:  # SRV-B13, SRV-B14, SRV-B15, SIL-B17: before deciding and filing
        try:
            from tempergraph.improve import review

            categories = frozenset(review.CATALOG)
            spent = cost["reported"] + cost["estimated_only"]  # the judges above came out of the day's room too
            rv = review.run(t, registry, reason=str(t.get("review_reason") or "dev"),
                            room=None if left is None else round(left - spent, 6))  # SRV-B21, SIL-B20
            cost["reported"] += rv["cost"]["reported"]
            cost["estimated_only"] += rv["cost"]["estimated_only"]
            kinds["reviews"]["reported"] += rv["cost"]["reported"]
            kinds["reviews"]["estimated"] += rv["cost"]["estimated_only"]
            limited = list(rv.get("usage_limit") or [])
        except Exception as exc:  # noqa: BLE001 - the review is best effort (SRV-B1, SRV-B20, SRV-B21, SRV-B22, SRV-B18)
            append_jsonl(log, {"ts": now_iso(), "kind": "review_failed", "error_class": "error",
                               "error": type(exc).__name__})  # SRV-B29: names no session, counts as one review
        mine = _latest(read_findings(root, wf, task), judged_fps)  # SRV-B7: now corroborated
    if t.get("artifact"):  # ALN-B1, ALN-B14, ALN-B16: after the session reviews, before the filing; files nothing
        try:
            from tempergraph.improve import artifact

            spent = cost["reported"] + cost["estimated_only"]
            av = artifact.run(t, registry, room=None if left is None else round(left - spent, 6), log=log)
            cost["reported"] += av["cost"]["reported"]
            cost["estimated_only"] += av["cost"]["estimated_only"]
            kinds["reviews"]["reported"] += av["cost"]["reported"]
            kinds["reviews"]["estimated"] += av["cost"]["estimated_only"]
        except Exception as exc:  # noqa: BLE001 - best effort (SIL-B1)
            append_jsonl(log, {"ts": now_iso(), "kind": "artifact_review_failed", "error_class": "error",
                               "error": type(exc).__name__})
    cands: list[filing.Candidate] = []
    context: dict[str, Any] = {"records": _records(root, wf, task), "mode": t.get("mode"),  # ISS-B8 to ISS-B10
                               "judge_executor": t.get("executor"),
                               "declared": t.get("declared"),  # LRF-B3: none on a ticket of an earlier engine
                               "rates_root": root, "rates_version": t.get("rates_version"),  # LRC-B8: none on an earlier ticket
                               "own_repository": _own_repository(t, root)}  # LRRP-B1: the report's destination is read against it
    kept_lines = [f for f in read_findings(root, wf, task)  # SRV-B28: the review repeats this child recorded
                  if f.get("lens") == "review" and str(f.get("fingerprint")) not in reviewed_before]
    if t.get("artifact"):  # ALN-B34: the kept artifact observations a repeat or a model-free finding corroborates
        try:
            from tempergraph.improve import kept_findings

            kept_lines += kept_findings.record_artifact(root, wf, task, thread)
        except Exception as exc:  # noqa: BLE001 - best effort (SIL-B1)
            append_jsonl(log, {"ts": now_iso(), "kind": "loop_skipped", "step": "artifact_findings", "reason": "error",
                               "error": type(exc).__name__})
    for line in kept_lines:
        cands.append(filing.Candidate(finding=line, lens=str(line["lens"]), request_digest=line.get("request_digest"),
                                      issue_labels=t.get("issue_labels"), review_categories=categories, **context))
    cost_lines = _cost_lens(t, root, log)
    for line in cost_lines:  # LCR-B1, LCR-B6: the cost lens's findings file through the same path
        cands.append(filing.Candidate(finding=line, lens="cost", request_digest=line.get("request_digest"),
                                      issue_labels=t.get("issue_labels"), **context))
    thread_findings = read_findings(root, wf, task)
    for f in mine:
        if f.get("lens") == "review":  # SRV-B28: files once, from the child that recorded it (above)
            continue
        if f.get("lens") == "outcome":  # SIL-B7: files only once the outcome gate's judge is `accepted` (JCL)
            cands.append(filing.Candidate(finding=f, lens="outcome", calibrated=bool(t.get("outcome_calibrated")),
                                          request_digest=f.get("request_digest"), issue_labels=t.get("issue_labels"),
                                          review_categories=categories, **context))
            continue
        if f.get("lens") == "defect":  # PPD-B20: a record's finding is decided by the rules of any fault finding
            cands.append(filing.Candidate(finding=f, lens="defect", request_digest=f.get("request_digest"),
                                          issue_labels=t.get("issue_labels"), review_categories=categories, **context))
            continue
        if not (t.get("lenses") or {}).get("friction"):  # a review-only ticket files no friction finding
            continue
        fp, ids_of = _ids_key(f)
        j = judged.get((fp, ids_of))
        if str(f.get("cause") or "").split(":", 1)[0] == filing.THREAD_COUNT_CAUSE:  # FFD-B8: the thread's count, all segments
            same = [g for g in cause_ids.counted(thread_findings, f)  # CID-B4: within one set of key ids
                    if g.get("fingerprint") == f.get("fingerprint")]
            failed_ids = sorted({str(x) for g in same for x in g.get("failed") or ()})  # FFD-B20: the ids of every segment
            f = {**f, "count": sum(int(g.get("count") or 0) for g in same),
                 **({"failed": failed_ids[:20]} if failed_ids else {})}
        cands.append(filing.Candidate(finding=f, lens="friction", confidence=j["confidence"] if j else None,
                                      attributed=bool(j and j["attributed"]), request_digest=f.get("request_digest"),
                                      earlier_answers=[flag for got, flag in earlier.get(fp, ())
                                                       if cause_ids.counts(got, ids_of)],
                                      threads_final=threads_final,
                                      facts=answered.get(str(f.get("fingerprint")), {}),
                                      issue_labels=t.get("issue_labels"), review_categories=categories, **context))
    for f, etask in escaped:  # SIL-B34: an escape finding files by the pattern rule, not by calibration
        cands.append(filing.Candidate(finding=f, lens="outcome", calibrated=False, request_digest=f.get("request_digest"),
                                      issue_labels=t.get("issue_labels"), review_categories=categories,
                                      **{**context, "records": _records(root, wf, etask)}))
    history = _history(root, wf, thread)
    decisions = [filing.decide(c, history, str(t.get("issue_repository") or "")) for c in cands]
    try:  # HLF-B1, HLF-B5: the hold above `decide`; a failed hold holds each finding it could have held (HLF-B11, SIL-B1)
        from tempergraph.improve import hold

        reruns = hold.rerun_map(root, wf)
        decisions = [hold.apply(d, history, reruns) for d in decisions]
    except Exception:  # noqa: BLE001 - best effort
        if t.get("autonomy") != "record":  # at `record` nothing files, and the ledger reads the decisions as they were
            try:  # `filing` is loaded already: a hold that cannot even be imported is held the same way
                decisions = [filing.unavailable(d) for d in decisions]
            except Exception:  # noqa: BLE001 - fail closed: nothing that would file goes on to the filing
                decisions = [d for d in decisions if d.action != "file"]
    try:  # LFS-B16: the outbox as it stood before the filing, for the ledger of reports
        outbox_before = [dict(e) for e in filing.Outbox.at(root).entries()]
    except Exception:  # noqa: BLE001 - best effort (SIL-B1)
        outbox_before = []
    if t.get("autonomy") == "record":  # PRP-B11: findings, evidence and ledger rows only
        results = [{"op": "recorded", "fingerprint": d.candidate.finding.get("fingerprint"), "reason": "autonomy_record"}
                   for d in decisions]
    else:
        filed_at = filing_clock()
        try:  # LAR-B3: the analyses written to an issue, over every thread of the state root; a failed read passes none
            from tempergraph.improve import analysis_result

            analyses: set[tuple[str, int, str]] | None = analysis_result.written(root)
        except Exception:  # noqa: BLE001 - best effort (SIL-B1)
            analyses = None
        drafts = filing.Drafts(run_dir(root, wf, task), str(t.get("ticket_id") or "exit")) \
            if t.get("dry_run") else None  # LFS-B10, LFS-B12: a dry run keeps a draft of each write in the run folder
        try:  # OEV-B5: the thread's earlier reports, from its loop log; a log that cannot be read has none
            from tempergraph.improve.record import _jsonl

            reported = [r for r in _jsonl(log) if r.get("events") and r.get("repository")
                        and r.get("op") in ("filed", "commented", "comment_edited", "grouped", "redelivered")
                        and (r.get("url") or r.get("number"))]
        except Exception:  # noqa: BLE001 - best effort (SIL-B1)
            reported = []
        results = filing.file(decisions, host, filing.Outbox.at(root), dry_run=bool(t.get("dry_run")),
                              now=filed_at, issue_cap=_ticket_cap(t), drafts=drafts,
                              analyses_written=analyses, earlier=reported,
                              related_max=_related_max(t))
    report_rows: list[dict[str, Any]] = []
    try:  # LFS-B16, LFS-B17: after the send, in a guard of its own; a failure changes nothing that was sent
        from tempergraph.improve import reports

        report_rows = reports.record_filing(root, decisions, results, outbox_before, datetime.now(UTC),
                                            held=t.get("autonomy") == "record", dry_run=bool(t.get("dry_run")),
                                            thread=thread)
    except Exception:  # noqa: BLE001 - best effort (SIL-B1, SIL-B58)
        report_rows = []
    by_fp = {str(d.candidate.finding.get("fingerprint")): d for d in decisions}
    by_cause = {(str(d.candidate.finding.get("fingerprint")), filing.cause_key(d.candidate.finding)): d
                for d in decisions}
    for r in results:  # IMD-B21 loop events, ids and enums only
        kind = {"filed": "issue_filed", "commented": "issue_commented", "comment_edited": "comment_edited",
                                                  "analysis_commented": "analysis_commented"}.get(str(r.get("op")), "loop_result")
        d = by_cause.get((str(r.get("fingerprint")), str(r.get("cause_key")))) or by_fp.get(str(r.get("fingerprint")))
        extra: dict[str, Any] = {}
        if d is not None:  # CID-B4: the held listing takes off and merges holds by cause key
            extra["cause_key"] = filing.cause_key(d.candidate.finding)
            held_events = d.candidate.finding.get("events")
            if held_events and "events" not in r:  # OEV-B10: a row keeps the events, side, workflow and thread it is of
                extra.update(events=held_events, side=d.candidate.finding.get("side"),
                             workflow=d.candidate.finding.get("workflow"), thread=d.candidate.finding.get("thread"))
        if d is not None and kind != "loop_result":  # FFD-B5: why the issue was filed or commented
            extra["reason"] = d.reason
        if d is not None and d.counted and kind == "loop_result":  # FFD-B4, FFD-B16: the figures, as numbers
            extra.update({k: round(float(v), 2) if k == "share" else int(v) for k, v in d.counted.items()})
        if d is not None:  # RPC-B12: the class and its signal words, ids and numbers only
            fnd = d.candidate.finding
            if fnd.get("repeat_class"):
                extra["repeat_class"] = fnd["repeat_class"]
                extra["signals"] = fnd.get("signals") or {}
            if d.reason in ("recurring", "local") and "machines" in d.counted:  # ENC-B2, ENC-B3
                extra["machines"] = int(d.counted["machines"])
        if kind == "loop_result" and r.get("op") == "recorded" and t.get("dry_run"):  # HLF-B13: a dry run's held row
            extra["dry_run"] = True
        append_jsonl(log, {"ts": now_iso(), "kind": kind, **extra, **r})
    acted: dict[str, Any] = {}
    try:  # PRP-B11: the loop's own proposal and trial, after its judges and within the day's room
        repeats = [str(f["fingerprint"]) for f in read_findings(root, wf, task)  # SRV-B28: the review's own findings
                   if f.get("lens") == "review" and f.get("class") == "fault" and f.get("fingerprint")]  # go to the proposer
        result_rows: list[dict[str, Any]] = []  # LFS-B16: a trial's result comment is a report like the others
        try:
            if not (t.get("lenses") or {}).get("defect"):  # PPD-B20: a record's pass starts no session, so no proposer
                acted = autonomy.act({**t, "fingerprints": sorted({*map(str, t.get("fingerprints") or ()), *repeats})},
                                     registry, host, log, reports=result_rows,
                                     spent=cost["reported"] + cost["estimated_only"])  # LOP-B1: this child's own sessions
        finally:
            report_rows = [*report_rows, *result_rows]
    except Exception as exc:  # noqa: BLE001 - best effort (SIL-B1)
        append_jsonl(log, {"ts": now_iso(), "kind": "loop_skipped", "step": "propose", "reason": "error",
                           "error": type(exc).__name__})
    for k in ("proposals", "trials"):  # LLIM-B7: the proposals and trials this child made
        for part in ("reported", "estimated"):
            kinds[k][part] += float(((acted.get("spend") or {}).get(k) or {}).get(part) or 0)
    _retry_usage_limited(t, registry, log, limited, cost, left, kinds)  # SIL-B25, SIL-B26: once, before the summary
    try:  # SIL-B22: one summary per ticket for `attention` and the detail document; never stops the loop
        from tempergraph.improve import loop_summary, reports

        sent = reports.sent_members(report_rows)
        try:  # SIL-B56: the reports in the outbox when the child ended (an entry that reopens an issue is no report)
            waiting = len(reports.waiting_reports(root))
        except Exception:  # noqa: BLE001
            waiting = 0
        other = reports.other_repositories([r for r in report_rows if r.get("state") == "sent"],
                                           _own_repository(t, root))
        append_jsonl(log, loop_summary.build(root, wf, task, results, filing=t.get("filing"),
                                                  filing_source=t.get("filing_source"),
                                                  issue_cap="none" if (cap_now := _ticket_cap(t)) is None else cap_now,
                                                  sent=sent, waiting=waiting,
                                                  withheld=sum(1 for r in report_rows if r.get("state") == "withheld"),
                                                  notice=reports.notice(other) if other else None,
                                                  lens_rows=_lens_rows(cost_lines, results), spend=kinds))
    except Exception:  # noqa: BLE001 - best effort (SIL-B1)
        pass
    Ledger(path=root / "ledger.jsonl").append({"kind": "loop", "thread_id": thread, "workflow": wf,
                                               "workflow_version": t.get("workflow_version"), "cost": cost,
                                               "by_kind": {k: {"reported": round(kinds[k]["reported"], 6),
                                                               "estimated_only": round(kinds[k]["estimated"], 6)}
                                                           for k in ("judges", "reviews")},
                                               "ops": sorted({str(r.get("op")) for r in results})})
    return {"ticket": t.get("ticket_id"), "thread": thread, "results": results, "cost": cost, "acted": acted}


def _lens_rows(lines: Sequence[Mapping[str, Any]], results: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """LCR-B8: each finding of a cross-run rule this child recorded: its rule, unit and what the filing did."""
    ops = {str(r.get("fingerprint")): str(r.get("op")) for r in results if r.get("fingerprint")}
    return [{"rule": f.get("rule"), "unit": f.get("unit"), "op": ops.get(str(f.get("fingerprint")), "recorded")}
            for f in lines]


def _own_repository(t: Mapping[str, Any], root: Path) -> str | None:
    """SIL-B57: the run's own repository as its ticket holds it. A ticket written before the member existed holds
    none, so it is read now from the state root's checkout, as the exit reads it; None (not readable) counts every
    repository as another."""
    if "own_repository" in t:
        got = t.get("own_repository")
        return str(got) if got else None
    try:
        from tempergraph.git import main_checkout
        from tempergraph.identity import repo_slug

        return repo_slug(main_checkout(root.parent))
    except Exception:  # noqa: BLE001 - best effort (SIL-B1)
        return None


def main(argv: Sequence[str]) -> int:
    if list(argv) != ["drain"]:
        return 2
    drain()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
