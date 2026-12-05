"""A calibration case from a judged visit: the draft of what a gate's judge was given (CCI-B1 to CCI-B5).

A draft is rebuilt from local evidence (the run log, the thread's checkpoint history and the commit the judge graded)
and written only under the state root. It makes no model call and writes nothing in a package. No module of the
filing or publishing path imports this module (SEC-AC3): it reads the text of a project.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

from tempergraph import git as gitmod
from tempergraph.contracts import WorkflowSpec
from tempergraph.improve import calibration
from tempergraph.improve.calibration import CalibrationError
from tempergraph.model.prompt_lint import TICKED
from tempergraph.store.layout import run_dir

SYMLINK, SUBMODULE = "120000", "160000"


def drafts_dir(root: Path, gate: str) -> Path:
    return root / "evals" / "drafts" / gate


def draft_id(thread: str, gate: str, attempt: int) -> str:
    return "d-" + hashlib.sha256(f"{thread}\0{gate}\0{attempt}".encode()).hexdigest()[:10]


def _thread(spec: WorkflowSpec, thread: str) -> str:
    workflow, _, task = thread.partition("/")
    if workflow != spec.name or not task:
        raise CalibrationError(f"{thread!r} is not a thread of {spec.name} (<workflow>/<task id>)")
    return task


def _visit(root: Path, task: str, thread: str, gate: str, attempt: int) -> tuple[dict[str, Any], list[Path]]:
    """The one `judgement` record of the visit and the folders that may hold the commit it names."""
    from tempergraph.run.events import records

    workflow = thread.partition("/")[0]
    try:
        recs = records(run_dir(root, workflow, task) / "run.jsonl")
    except OSError:
        raise CalibrationError(f"{thread}: the run log cannot be read") from None
    found = [r for r in recs if r.get("kind") == "judgement" and r.get("unit") == gate
             and r.get("attempt") == attempt and not r.get("claim")]
    if not found:
        raise CalibrationError(f"{thread}: no judgement of {gate} at attempt {attempt}")
    if len(found) > 1:
        raise CalibrationError(f"{thread}: attempt {attempt} of {gate} is ambiguous ({len(found)} judgement records:"
                               " an item of a map or a slot of a contest)")
    rec = found[0]
    commit = str(rec.get("head_commit") or "")
    if not commit:
        raise CalibrationError(f"{thread}: the judgement of {gate} at attempt {attempt} records no head_commit")
    ws: dict[str, Any] = next((r for r in reversed(recs) if r.get("kind") == "workspace"), {})
    homes: list[Path] = []
    if ws.get("path") and Path(str(ws["path"])).is_dir():
        homes.append(Path(str(ws["path"])))
    top = gitmod.toplevel(root)
    if top is not None:
        homes.append(top)
    if not any(gitmod.readable_commit(h, commit) for h in homes):
        raise CalibrationError(f"{thread}: the repository does not hold commit {commit[:12]} of the judgement")
    return rec, homes


def snapshots(root: Path, spec: WorkflowSpec, task: str) -> list[Any]:
    """Every snapshot of the thread's checkpoint history, newest first, read-only; refuses a thread with none."""
    from tempergraph.compiler import compile_workflow
    from tempergraph.durability import engine_file
    from tempergraph.durability.checkpoint import open_readonly
    from tempergraph.run.outcome import with_outcome
    from tempergraph.run.runner import _Inert

    with open_readonly(engine_file.checkpoint_of(root, spec.name, task)) as saver:
        if saver is None:
            raise CalibrationError(f"{spec.name}/{task}: the thread's checkpoint is gone")
        cw = compile_workflow(with_outcome(spec), _Inert(), saver)
        history = list(cw.graph.get_state_history(cw.config(f"{spec.name}/{task}")))
    if not history:
        raise CalibrationError(f"{spec.name}/{task}: the thread has no checkpoint history")
    return history


def _snapshot(history: list[Any], gate: str, attempt: int) -> dict[str, Any]:
    """The newest snapshot the judge node of `gate` wrote for the attempt."""
    from tempergraph.model import flow

    gate_node = flow.node_names(gate)[2]
    for snap in history:  # the judge node has run and the gate node is next: the state the judge node wrote
        if gate_node in tuple(snap.next or ()):
            held = ((snap.values or {}).get("attempts") or {}).get(gate) or {}
            if held.get("attempt") == attempt:
                return dict(snap.values or {})
    raise CalibrationError(f"no checkpoint of the judge of {gate} at attempt {attempt}")


def _given(spec: WorkflowSpec, gate: str, state: dict[str, Any]) -> dict[str, Any]:
    """The request, account, subject, references and check result the judge node built the prompt from."""
    g, _, _ = calibration.gate_spec(spec, gate)
    assert g.judge is not None
    att = (state.get("attempts") or {}).get(gate) or {}
    arts = (state.get("artifacts") or {}).get(gate) or {}
    vals = (state.get("values") or {}).get(gate) or {}
    refs: dict[str, str] = {}
    for ref in g.judge.references:
        for chan in ("artifacts", "values"):
            for vs in (state.get(chan) or {}).values():
                if isinstance(vs, dict) and ref in vs:
                    refs[str(ref)] = str(vs[ref])
    inputs = (state.get("request") or {}).get("inputs") or {}
    for ref in g.judge.references:
        if ref not in refs and ref != "request" and ref in inputs:
            refs[str(ref)] = str(inputs[ref])
    subject = {**{str(k): str(v) for k, v in arts.items()}, **{str(k): str(v) for k, v in vals.items()}}
    return {"request": str(inputs.get("request", "")), "account": str(att.get("text") or ""), "references": refs,
            "subject": subject, "check": att.get("check")}


def reach_of(g: Any, references: dict[str, str]) -> dict[str, str]:
    """CCI-B5: a judged blocker whose text names, in backticks, exactly one reference key the attempt held."""
    out: dict[str, str] = {}
    held = calibration.judged_blockers(g)
    for c in g.criteria:
        if c.id and str(c.id) in held:
            keys = list(dict.fromkeys(TICKED.findall(str(c.text))))
            if len(keys) == 1 and keys[0] in references:
                out[str(c.id)] = keys[0]
    return out


def export_workspace(homes: list[Path], commit: str, dest: Path) -> int:
    """The regular files of `commit` under the workspace's folder, written into `dest`; links are not followed."""
    dest.mkdir(parents=True, exist_ok=True)
    for home in homes:
        if not gitmod.readable_commit(home, commit):
            continue
        prefix = gitmod.prefix(home) if home != gitmod.toplevel(home) else ""
        try:
            listing = gitmod.git(["ls-tree", "-r", "-z", "--full-tree", commit], home)
            count = 0
            for entry in listing.split("\0"):
                meta, _, name = entry.partition("\t")
                if not name:
                    continue
                mode, kind, sha = (meta.split() + ["", "", ""])[:3]
                if prefix:
                    if not name.startswith(prefix + "/"):
                        continue
                    name = name[len(prefix) + 1:]
                if kind != "blob" or mode in (SYMLINK, SUBMODULE) or ".." in Path(name).parts:
                    continue
                target = dest / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(gitmod.git_bytes(["cat-file", "blob", sha], home))
                count += 1
        except gitmod.GitError as exc:
            raise CalibrationError(f"the workspace of commit {commit[:12]} cannot be exported ({exc})") from None
        return count
    raise CalibrationError(f"the repository does not hold commit {commit[:12]}")


def draft(root: Path, spec: WorkflowSpec, thread: str, gate: str, attempt: int) -> dict[str, Any]:
    """`evals draft`: builds `evals/drafts/<gate>/<draft id>/` of the state root, and nothing else (CCI-B1 to CCI-B5)."""
    task = _thread(spec, thread)
    g, _, _ = calibration.gate_spec(spec, gate)
    rec, homes = _visit(root, task, thread, gate, attempt)
    given = _given(spec, gate, _snapshot(snapshots(root, spec, task), gate, attempt))
    did = draft_id(thread, gate, attempt)
    final = drafts_dir(root, gate) / did
    work = drafts_dir(root, gate) / f".{did}.building"
    shutil.rmtree(work, ignore_errors=True)
    try:
        fx = work / "fixture"
        fx.mkdir(parents=True)
        files = export_workspace(homes, str(rec["head_commit"]), fx / "workspace")
        (fx / "request.md").write_text(given["request"], encoding="utf-8")
        (fx / "account.md").write_text(given["account"], encoding="utf-8")
        for name, doc in (("references.json", given["references"]), ("subject.json", given["subject"])):
            (fx / name).write_text(json.dumps(doc, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        if given["check"] is not None:
            (fx / "check.json").write_text(json.dumps(given["check"], sort_keys=True, indent=2, default=str) + "\n",
                                           encoding="utf-8")
        reach = reach_of(g, given["references"])
        doc = {"schema_version": 1, "draft_id": did, "gate": gate, "provenance": "harvested", "thread": thread,
               "run_id": rec.get("run_id"), "attempt": attempt, "judgement": rec.get("seq"),
               "head_commit": rec["head_commit"], "dirty": rec.get("dirty"),
               "criteria_digest": rec.get("criteria_digest"), "reach": reach}
        (work / "case.json").write_text(json.dumps(doc, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        shutil.rmtree(final, ignore_errors=True)
        work.rename(final)
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)
        raise
    return {"draft_id": did, "path": str(final), "gate": gate, "thread": thread, "attempt": attempt,
            "head_commit": rec["head_commit"], "dirty": rec.get("dirty"), "workspace_files": files,
            "references": sorted(given["references"]), "reach": reach}
