"""`upgrade --check [--stamp]` and `upgrade-check [--stamp]` in release 1 (WUP-B10, WUP-B11, WUP-B12, WUP-B13, WUP-B19; VER-B16).

Release 1 builds the check and the stamp only; the transforms, the upgrade workflow, the branch and the pull
request are release 3 (ADR `first-release-is-simple-trusted-workflows-on-one-machine`). `--check` runs WUP phases 1 to 3 (locate, baseline, plan) read-only.
`--stamp` on a clean check runs the model-free verification V1 to V7 and writes `stamp.json` in the
package. V4 runs the audit's definition layer and fails on a finding at warning or above that the last
stamp's `audit` list lacks (a first stamp records the list). V6 (model-free suites) reports `skipped` until
eval suites (release 2) exist. V7 regenerates `diagram/` with the stamp, because the diagram is generated
and never typed (PKG-B11, PKG-B12).
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tempergraph.constants import ENGINE_VERSION, WORKFLOW_API
from tempergraph.contracts import READ_ONLY_CAPABILITIES, Capabilities, WorkflowSpec
from tempergraph.docs import write_json
from tempergraph.executors.capabilities import DECLARED
from tempergraph.model.diagram import diagram_model, to_mermaid
from tempergraph.model.validate import Finding, validate
from tempergraph.package.changelog import compatibility
from tempergraph.package.loader import LoadedPackage, PackageNotLoaded, load_package
from tempergraph.package.registry import plugin_cache
from tempergraph.store.layout import now_iso

STAMP = "stamp.json"


def read_stamp(root: Path) -> dict[str, Any] | None:
    try:
        doc = json.loads((root / STAMP).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) and doc.get("engine_version") else None


def _audit_keys(lp: Any, caps: Mapping[str, Capabilities]) -> list[str]:
    """V4 (WUP-B19): the definition layer's findings at warning or above, by rule and location. The host
    layer is left out: it describes this machine, not the package."""
    from tempergraph.audit import AuditContext, audit

    rep = audit(lp.spec, {"definition"}, AuditContext(target=lp.root, caps=caps), manifest=lp.manifests.engine)
    return sorted({f"{f.rule}|{f.unit or ''}|{f.item or ''}|{f.location.get('file', '')}" for f in rep.findings
                   if f.ignored is None and f.severity in ("error", "warning")})


def tool_set(spec: WorkflowSpec) -> dict[str, list[str]]:
    """Per executor, the tool names the steps and judges were checked against (VER-B16 `tool_set`)."""
    out: dict[str, set[str]] = {}
    for u in spec.units.values():
        ex = (u.step.executor if u.step else None) or spec.default_executor
        caps = DECLARED.get(ex)
        if caps is None:
            continue
        names = out.setdefault(ex, set())
        tools = list(u.step.tools) if u.step else []
        if u.gate.judge is not None:
            tools += sorted(READ_ONLY_CAPABILITIES & {"read", "search", "list"})
        for t in tools:
            key = "mcp:*" if t.startswith("mcp:") else "skill:*" if t.startswith("skill:") else t
            names.update(n.replace("{server}", t[4:].split("/")[0]).replace("{tool}", t.split("/")[-1])
                         for n in caps.tool_map.get(key, ()))
    return {k: sorted(v) for k, v in sorted(out.items())}


@dataclass(kw_only=True)
class Verification:
    check: str
    state: str  # passed, failed, skipped
    evidence: str = ""


@dataclass(kw_only=True)
class StampReport:
    workflow: str
    exit_code: int = 0
    compat: dict[str, Any] = field(default_factory=dict)
    pending: list[dict[str, Any]] = field(default_factory=list)
    not_touched: list[str] = field(default_factory=list)  # WUP-B1: entries in range with no hit
    checks: list[Verification] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    stamp: dict[str, Any] | None = None
    stamp_unchanged: bool = False  # AVR-B3: the stamp held the same content, so its file was left as it was
    refused: str = ""

    def to_json(self) -> dict[str, Any]:
        return {"schema_version": 1, "workflow": self.workflow, "exit_code": self.exit_code, "refused": self.refused,
                "compatibility": self.compat, "pending": self.pending, "not_touched": self.not_touched,
                "verification": [v.__dict__ for v in self.checks],
                "findings": [{"severity": f.severity, "code": f.code, "unit": f.unit, "message": f.message}
                             for f in self.findings],
                "stamp": self.stamp}


def _diagram_current(lp: LoadedPackage, model: Mapping[str, Any]) -> bool:
    try:
        doc = json.loads((lp.root / "diagram" / "model.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(doc, dict) and doc.get("digest") == model.get("digest")


def _outcome_revision(lp: Any) -> int:
    outcome = getattr(lp.spec, "outcome", None)
    return int(getattr(outcome, "revision", 0) or 0)


def check(path: Path, caps: Mapping[str, Capabilities], *, stamp: bool = False,
          fail_on_pending: bool = False, accept_revision: bool = False) -> StampReport:
    """`accept_revision` is `author verify`'s rung 10 (SCF-B18, SCF-B19, SCF-B20, SCF-B21, SCF-B22): an outcome revision newer than the last
    stamp's is the owner's re-approval, so V4 records the audit list anew instead of comparing (WUP-B19)."""
    root = path.resolve()
    rep = StampReport(workflow=root.name)
    if root.is_relative_to(plugin_cache().resolve()):  # WUP-B14, WUP-B7: phase 1 locate
        rep.refused, rep.exit_code = "upgrade the workflow's source; this is an installed copy", 2
        return rep
    try:
        lp = load_package(root)  # V1
    except PackageNotLoaded as exc:
        rep.checks.append(Verification(check="V1 load", state="failed", evidence=str(exc)))
        rep.exit_code = 4 if stamp else 2
        return rep
    rep.workflow = lp.spec.name
    rep.checks.append(Verification(check="V1 load", state="passed", evidence=lp.workflow_version))
    found = validate(lp.spec, caps)  # baseline and V2
    rep.findings = found
    prior = read_stamp(root)
    rep.compat = compatibility(lp.spec, root, prior, finding_codes={f.code for f in found})
    rep.pending = [{"item_id": eid, "hits": hits} for eid, hits in rep.compat["hits"].items()]
    rep.not_touched = [str(e) for e in rep.compat.get("entries") or [] if e not in rep.compat["hits"]]
    if not stamp:
        rep.exit_code = 6 if fail_on_pending and rep.pending else 0
        return rep
    errors = [f for f in found if f.severity == "error"]
    rep.checks.append(Verification(check="V2 validation", state="failed" if errors else "passed",
                                   evidence=f"{len(errors)} errors, {len(found) - len(errors)} warnings"))
    rep.checks.append(Verification(check="V3 proof", state="failed" if rep.pending else "passed",
                                   evidence=f"{len(rep.pending)} changelog items pending"))
    audit_keys = _audit_keys(lp, caps)
    before = (prior or {}).get("audit")
    revision = _outcome_revision(lp)
    stamped_revision = int((prior or {}).get("outcome_revision") or 1)
    if isinstance(before, list) and accept_revision and revision > stamped_revision:
        added = sorted(set(audit_keys) - set(before))
        rep.checks.append(Verification(check="V4 audit", state="passed",
                                       evidence=(f"outcome revision {revision} is newer than the stamped "
                                                 f"{stamped_revision}; new findings recorded: "
                                                 f"{', '.join(added) or 'none'}")))
    elif isinstance(before, list):
        new = sorted(set(audit_keys) - set(before))
        rep.checks.append(Verification(check="V4 audit", state="failed" if new else "passed",
                                       evidence=(f"new findings: {', '.join(new)}" if new else
                                                 f"no new finding at warning or above ({len(audit_keys)} known)")))
    else:
        rep.checks.append(Verification(check="V4 audit", state="passed",
                                       evidence=f"no audit baseline yet; {len(audit_keys)} findings recorded"))
    rep.checks.append(Verification(check="V5 change classes", state="passed", evidence="no change was made"))
    from tempergraph.improve.suites import green_model_free

    red = green_model_free(lp.spec)  # EVS-B7: the model-free regression suites must be green
    rep.checks.append(Verification(check="V6 suites", state="failed" if red else "passed",
                                   evidence="; ".join(red)[:400] if red else "check suites pass with LF and CRLF"))
    model = diagram_model(lp.spec)
    if any(v.state == "failed" for v in rep.checks):
        rep.exit_code = 4
        return rep
    current = _diagram_current(lp, model)
    _write_unless_same(root / "diagram" / "model.json", json.dumps(model, indent=2, ensure_ascii=False) + "\n",
                       lambda: write_json(root / "diagram" / "model.json", model, mode=0o644))
    _write_unless_same(root / "diagram" / "workflow.md", "```mermaid\n" + to_mermaid(model) + "\n```\n",
                       lambda: (root / "diagram" / "workflow.md").write_text(
                           "```mermaid\n" + to_mermaid(model) + "\n```\n", encoding="utf-8"))
    rep.checks.append(Verification(check="V7 diagram", state="passed",
                                   evidence="current" if current else "regenerated"))
    lp = load_package(root)  # the stamp records what the package now holds
    rep.stamp = {
        "schema_version": 1, "engine_version": ENGINE_VERSION, "workflow_api": WORKFLOW_API,
        "workflow_version": lp.workflow_version, "docs_digest": lp.docs_digest, "shape_digest": model["digest"],
        "entries_applied": _entries_applied(prior, rep.compat["entries"]),
        "tool_set": tool_set(lp.spec),
        "revisit": _revisit_states(lp.spec),
        "audit": audit_keys,
        "outcome_revision": revision,
        "baseline": {"error": 0, "warning": sum(1 for f in found if f.severity == "warning")},
        "stamped_at": now_iso(),
    }
    if same_but_time(prior, rep.stamp, "stamped_at"):  # AVR-B3: the time says when this content was first stamped
        rep.stamp["stamped_at"] = (prior or {})["stamped_at"]
        rep.stamp_unchanged = True
        return rep
    write_json(root / STAMP, rep.stamp, mode=0o644)
    return rep


def _write_unless_same(path: Path, text: str, write: Callable[[], object]) -> None:
    """AVR-B3: a generated file that already holds these bytes is not written, so its modification time stays."""
    try:
        if path.read_text(encoding="utf-8") == text:
            return
    except OSError:
        pass
    write()


def same_but_time(prior: Mapping[str, Any] | None, new: Mapping[str, Any], key: str) -> bool:
    """AVR-B3: whether a record already on disk holds what `new` holds, apart from its time field `key`, which the
    record must carry as text."""
    if not isinstance(prior, Mapping) or not isinstance(prior.get(key), str):
        return False
    return {k: v for k, v in prior.items() if k != key} == {k: v for k, v in new.items() if k != key}


def _revisit_states(spec: WorkflowSpec) -> dict[str, dict[str, str]]:
    """DRV-B3: the states of the decision records' revisit triggers that read offline (no issue, no CLI version)."""
    from tempergraph.audit.revisit import Readers, states

    return states(spec, Readers(engine_version=ENGINE_VERSION))


def _entries_applied(prior: Mapping[str, Any] | None, new_ids: Sequence[str],
                     by: Mapping[str, str] | None = None) -> list[dict[str, str]]:
    """VER-B16: the entries handled over the package's life. A restamp keeps what the prior stamp held, with
    its `by`, and adds the entries met since; a restamp of a package already current adds nothing."""
    out: list[dict[str, str]] = []
    seen: set[str] = set()
    for e in (prior or {}).get("entries_applied") or []:
        if isinstance(e, Mapping) and e.get("id") and str(e["id"]) not in seen:
            seen.add(str(e["id"]))
            out.append({"id": str(e["id"]), "by": str(e.get("by") or "none")})
    for eid in new_ids:
        if eid not in seen:
            seen.add(eid)
            out.append({"id": eid, "by": (by or {}).get(eid) or "none"})
    return out
