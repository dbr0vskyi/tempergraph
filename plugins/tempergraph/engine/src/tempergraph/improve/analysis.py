"""Cause analysis of one cluster (CAN): the record store.

Records live under the state root: `improve/analyses/<analysis_id>.json`, one per analysis, whatever its
state (`recorded`, `no_cause_found`, `refused`). Session files live in `improve/analyses/sessions/`.
"""

from __future__ import annotations

import json
import re
import shutil
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tempergraph.docs import write_json
from tempergraph.improve.proposals import SIDE, Added, ProposalError, _request_shingles, literal_hits
from tempergraph.improve.review import FENCE
from tempergraph.store.layout import now_iso

ANALYSES_DIR = "improve/analyses"


def new_analysis_id() -> str:
    return uuid.uuid4().hex[:12]


def analyses_dir(root: Path) -> Path:
    return root / ANALYSES_DIR


def write_record(root: Path, rec: Mapping[str, Any]) -> dict[str, Any]:
    out = {"schema_version": 1, **dict(rec)}
    write_json(analyses_dir(root) / f"{out['analysis_id']}.json", out)
    return out


def load_analysis(root: Path, analysis_id: str) -> dict[str, Any]:
    if not re.match(r"^[A-Za-z0-9_-]{1,64}$", analysis_id):
        raise ProposalError(f"{analysis_id!r} is not an analysis id")
    path = analyses_dir(root) / f"{analysis_id}.json"
    if not path.is_file():
        raise ProposalError(f"no analysis {analysis_id}")
    return _read(path)


def _read(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: not a JSON object")
    return data


def list_records(root: Path, workflow: str) -> list[dict[str, Any]]:
    """Every readable record of the workflow; a file that cannot be read is skipped."""
    out: list[dict[str, Any]] = []
    d = analyses_dir(root)
    if not d.is_dir():
        return out
    for p in sorted(d.glob("*.json")):
        try:
            rec = _read(p)
        except Exception:
            continue
        if rec.get("workflow") == workflow and "analysis_id" in rec:
            out.append(rec)
    return out


def newest(root: Path, workflow: str, cluster_id: str) -> dict[str, Any] | None:
    """The record of the cluster with the latest `at`, then the greater `analysis_id`."""
    mine = [r for r in list_records(root, workflow) if r.get("cluster_id") == cluster_id]
    if not mine:
        return None
    return max(mine, key=lambda r: (str(r.get("at", "")), str(r["analysis_id"])))


def summary(rec: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if rec is None:
        return None
    return {"analysis_id": rec["analysis_id"], "state": rec["state"]}


PLACE_WORDS = ("engine", "environment", "request")
CLASSES = frozenset(SIDE) | frozenset(PLACE_WORDS)  # PRP-B14's change classes and the three place words (CAN-B18)
_KEYS = frozenset({"cause", "place", "remedy_class", "evidence", "candidates", "confidence"})
_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


@dataclass(frozen=True)
class Reply:
    """A readable analysis reply (CAN-B29): sentences whitespace-joined."""

    cause: str
    place: str
    remedy_class: str
    evidence: list[str]
    candidates: list[dict[str, Any]]
    confidence: float


@dataclass(frozen=True)
class NoCause:
    """A reply that says no cause was found (CAN-B15)."""


def _sentence(v: Any) -> str | None:
    if not isinstance(v, str):
        return None
    s = " ".join(v.split())
    return s or None


def read_reply(text: str) -> Reply | NoCause | None:
    """CAN-B16, CAN-B29, CAN-B18: the last fenced JSON block of a reply, or None when it cannot be read."""
    blocks = FENCE.findall(text)
    if not blocks:
        return None
    try:
        d = json.loads(blocks[-1])
    except ValueError:
        return None
    if not isinstance(d, dict):
        return None
    if d == {"no_cause_found": True}:
        return NoCause()
    if set(d) != _KEYS:
        return None
    cause, place, cls = _sentence(d["cause"]), _sentence(d["place"]), d["remedy_class"]
    conf, ev, cands = d["confidence"], d["evidence"], d["candidates"]
    if cause is None or place is None or not isinstance(cls, str):
        return None
    if place in PLACE_WORDS:
        if cls != place:
            return None
    elif cls not in CLASSES or cls in PLACE_WORDS:
        return None
    if isinstance(conf, bool) or not isinstance(conf, (int, float)) or not 0 <= conf <= 1:
        return None
    if not isinstance(ev, list) or not all(isinstance(e, str) for e in ev):
        return None
    if not isinstance(cands, list):
        return None
    out: list[dict[str, Any]] = []
    for c in cands:
        if not isinstance(c, dict) or set(c) != {"files", "change", "test"}:
            return None
        files, change, test = c["files"], _sentence(c["change"]), _sentence(c["test"])
        if not isinstance(files, list) or not all(isinstance(f, str) for f in files) or change is None or test is None:
            return None
        out.append({"files": list(files), "change": change, "test": test})
    return Reply(cause=cause, place=place, remedy_class=cls, evidence=list(ev), candidates=out,
                 confidence=float(conf))


def _engine_side(cluster: Mapping[str, Any]) -> bool:
    side = str(cluster.get("side") or "")
    return side == "engine" or side.startswith("executor:")


def _line_ok(root: Path, rel: str, line: int) -> bool:
    try:
        base = root.resolve()
        path = (base / rel).resolve()
        path.relative_to(base)
        if not path.is_file():
            return False
        return line >= 1 and len(path.read_text(encoding="utf-8").splitlines()) >= line
    except (OSError, ValueError, UnicodeDecodeError):
        return False


def check_citations(ids: Sequence[str], cluster: Mapping[str, Any], member_runs: Sequence[str], package_dir: Path,
                    engine_source: Path | None) -> list[str]:
    """CAN-B8, CAN-B9, CAN-B20: the ids that fail, as written and in order; no model is called."""
    findings = {str(x) for x in cluster.get("findings") or ()}
    roots = [package_dir] + ([engine_source] if engine_source is not None and _engine_side(cluster) else [])
    bad: list[str] = []
    for i in ids:
        kind, _, rest = i.partition(":")
        ok = False
        if kind == "finding":
            ok = rest in findings
        elif kind == "run":
            ok = rest in member_runs
        elif kind == "file":
            rel, _, n = rest.rpartition(":")
            ok = bool(rel) and n.isdigit() and any(_line_ok(r, rel, int(n)) for r in roots)
        if not ok:
            bad.append(i)
    return bad


def _outside(path: str) -> bool:
    return path.startswith("/") or ".." in Path(path).parts


def judge_reply(reply: Reply | NoCause, *, root: Path, workflow: str, cluster: Mapping[str, Any],
                member_runs: Sequence[str], package_dir: Path, engine_source: Path | None) -> dict[str, Any]:
    """CAN-B14: the record body of a reply, with at most one refusal, the first of the fixed order."""
    if isinstance(reply, NoCause):
        return {"state": "no_cause_found", "refusal": None, "cause": None, "place": None, "remedy_class": None,
                "evidence": [], "candidates": [], "confidence": None}
    body: dict[str, Any] = {"cause": reply.cause, "place": reply.place, "remedy_class": reply.remedy_class,
                            "evidence": list(reply.evidence), "candidates": [dict(c) for c in reply.candidates],
                            "confidence": reply.confidence}
    file_place = reply.place not in PLACE_WORDS
    refusal: str | None = None
    missing: list[str] = []
    if not 1 <= len(reply.candidates) <= 3:
        refusal = "candidates"
    elif not reply.evidence or (file_place and any(not c["files"] for c in reply.candidates)):
        refusal = "uncited"
    else:
        missing = check_citations(reply.evidence, cluster, member_runs, package_dir, engine_source)
        if missing:
            refusal = "citation_missing"
        elif (file_place and _outside(reply.place)) or any(_outside(f) for c in reply.candidates for f in c["files"]):
            refusal = "outside_package"
        else:
            sentences = [reply.cause, *(s for c in reply.candidates for s in (c["change"], c["test"]))]
            shingles = _request_shingles(root, workflow, [f"{workflow}/{r}" for r in member_runs])
            added = [Added(file="reply", text=s, ranges=((0, len(s)),)) for s in sentences]
            if literal_hits(added, shingles):
                refusal = "literal"
    if refusal is None:
        return {"state": "recorded", "refusal": None, **body}
    out = {"state": "refused", "refusal": refusal, **body}
    if refusal == "citation_missing":
        out["missing"] = missing
    return out


class AnalysisRefused(ValueError):
    """The verb refuses before any session or write: an unknown cluster, no package folder, a zero cap."""


REASK_SUFFIX = "End with the JSON block only."
reask_suffix = REASK_SUFFIX  # CAN-B16: appended to the prompt of the one re-ask
READ_TOOLS = ("read", "search", "list")  # CAN-B5: no tool that writes or runs a command
_REPLY_SHAPE = (
    '{"cause": "<one sentence>", "place": "<a package path, or engine, environment or request>", '
    '"remedy_class": "<a change class of the package files, or the place word>", '
    '"evidence": ["finding:<fingerprint>", "run:<run>", "file:<path>:<line>"], '
    '"candidates": [{"files": ["<package path>"], "change": "<one sentence>", "test": "<one sentence>"}], '
    '"confidence": <0 to 1>}'
)


def build_prompt(cluster: Mapping[str, Any], findings: Sequence[Mapping[str, Any]], member_runs: Sequence[str],
                 observations: str, citable: Sequence[str]) -> str:
    """CAN-B7: the cluster's facts, each member finding and run, the kept observations (datamarked), the citable ids."""
    facts = (f"- cause: {cluster.get('cause')}\n- unit: {cluster.get('unit')}\n- side: {cluster.get('side')}\n"
             f"- runs: {cluster.get('runs')}, distinct requests: {cluster.get('distinct_requests')}\n"
             f"- findings: {len(findings)}\n")
    lines = "\n".join(json.dumps(dict(f), sort_keys=True, default=str) for f in findings)
    return (
        "You find the cause of one cluster of findings the engine recorded across runs of a workflow. Your folder is "
        "the workflow package; you may read, search and list files, and nothing else. Do not change any file.\n\n"
        f"## Cluster\n{facts}\n## Member findings\n{lines}\n\n## Member runs\n" + "\n".join(member_runs) + "\n"
        + observations
        + "\n## Evidence you may cite\n" + "\n".join(citable)
        + "\nand `file:<path>:<line>` for a line of a file you read (a path inside the package; for a cluster of the "
        "engine or an executor, a line of the engine's source folder). Every id is checked by the engine.\n\n"
        "## Reply\nName one cause, where it lies, and one to three candidate changes (never a ticket id, URL, number or "
        "quotation from a run). Cite at least one id. End with one fenced JSON block (three backticks, `json`) of this "
        f"shape:\n{_REPLY_SHAPE}\nor, when no cause can be shown, {{\"no_cause_found\": true}}. Only the last "
        "fenced block is read.\n")


def _covered(package: Path) -> list[Path]:
    """The files `package_digest` covers, as paths relative to the package."""
    out: list[Path] = []
    for p in sorted(package.rglob("*")):
        rel = p.relative_to(package)
        if p.is_file() and rel.parts[0] not in ("evals", ".git") and "__pycache__" not in rel.parts:
            out.append(rel)
    return out


def _guarded(package_dir: Path, session_dir: Path, run: Callable[[], Any]) -> tuple[Any, Exception | None, bool]:
    """CAN-B6, CAN-B30: run a session with a copy of the covered files kept; whatever happens, restore them (a changed
    file rewritten, a created one removed), and report whether the digest differed."""
    from tempergraph.improve.proposals import package_digest

    before = session_dir / "before"
    digest = package_digest(package_dir)
    kept = _covered(package_dir)
    for rel in kept:
        (before / rel).parent.mkdir(parents=True, exist_ok=True)
        (before / rel).write_bytes((package_dir / rel).read_bytes())
    res: Any = None
    err: Exception | None = None
    changed = False
    try:
        try:
            res = run()
        except Exception as exc:  # noqa: BLE001 - a failed session is a record, and the package is restored below
            err = exc
        changed = package_digest(package_dir) != digest
    finally:
        keep = set(kept)
        for rel in _covered(package_dir):
            if rel not in keep:
                (package_dir / rel).unlink()
                for parent in (package_dir / rel).parents:
                    if parent == package_dir or any(parent.iterdir()):
                        break
                    parent.rmdir()
        for rel in kept:
            want = (before / rel).read_bytes()
            target = package_dir / rel
            if not target.is_file() or target.read_bytes() != want:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(want)
        shutil.rmtree(before, ignore_errors=True)
    return res, err, changed


@dataclass
class Asked:
    """What `ask` saw: the readable reply (or none), the failure, the spend, and whether the package changed."""

    reply: Reply | NoCause | None
    failure: dict[str, Any] | None
    spend: dict[str, Any]
    changed: bool


def ask(*, executor: Any, prompt: str, package_dir: Path, session_root: Path, analysis_id: str, cap: float,
        read_roots: tuple[Path, ...]) -> Asked:
    """CAN-B16, CAN-B25, CAN-B27, CAN-B31: at most two sessions; each gets what the cap leaves."""
    from tempergraph.contracts import EventSink, SessionOptions, SessionRequest
    from tempergraph.improve.review import ALIAS, EFFORT, TIMEOUT_S, _failure_class
    from tempergraph.run.log import estimate

    spend: dict[str, Any] = {"sessions": 0, "reported_cost_usd": 0.0, "estimated_cost_usd": 0.0}
    takes_cap = "cost_cap_usd" in executor.capabilities().session_options
    failure: dict[str, Any] | None = None
    for n in (1, 2):
        left = cap - spend["reported_cost_usd"] - spend["estimated_cost_usd"]
        if left <= 1e-9:
            return Asked(None, {"error_class": "cap_reached"}, spend, False)
        sdir = session_root / f"{analysis_id}.{n}"
        sdir.mkdir(parents=True, exist_ok=True)
        req = SessionRequest(
            kind="step", prompt=prompt if n == 1 else f"{prompt}\n\n{REASK_SUFFIX}", workdir=package_dir,
            alias=ALIAS, session_key=f"analyse.{analysis_id}.{n}.step", tools=READ_TOOLS, timeout_s=TIMEOUT_S,
            session_dir=sdir, enforce_tools=True, read_roots=read_roots,
            options=SessionOptions(effort=EFFORT, cost_cap_usd=left if takes_cap else None))  # type: ignore[arg-type]
        def session(r: SessionRequest = req) -> Any:
            return executor.run_step(r, EventSink())

        res, err, changed = _guarded(package_dir, sdir, session)
        spend["sessions"] += 1
        if res is not None:
            if res.usage.reported_cost_usd is not None:
                spend["reported_cost_usd"] += float(res.usage.reported_cost_usd)
            else:
                spend["estimated_cost_usd"] += float(res.usage.estimated_cost_usd or estimate(res.usage, res.model) or 0.0)
        if changed:
            return Asked(None, None, spend, True)
        if err is not None or res is None:
            return Asked(None, {"error_class": "error"}, spend, False)
        if not res.ok:
            return Asked(None, {"error_class": _failure_class(res)}, spend, False)
        reply = read_reply(res.text or "")
        if reply is not None:
            return Asked(reply, None, spend, False)
        failure = {"error_class": "unparsed"}
    return Asked(None, failure, spend, False)


def _empty_body() -> dict[str, Any]:
    return {"cause": None, "place": None, "remedy_class": None, "evidence": [], "candidates": [], "confidence": None}


def analyse(root: Path, spec: Any, cluster_id: str, executor: Any, engine_source: Path | None = None) -> dict[str, Any]:
    """CAN-B1 to CAN-B31: one read-only session on one cluster and the checked record, written under `improve/analyses/`.
    No code host is called; nothing outside the record and its session folder is written."""
    from tempergraph.constants import EXECUTOR_NAMES
    from tempergraph.improve import params
    from tempergraph.improve import proposals as prp

    wf = spec.name
    ex_name = getattr(executor, "name", None)
    if ex_name not in EXECUTOR_NAMES:
        raise AnalysisRefused(f"improve analyse: unknown executor {ex_name!r}")
    try:
        cl = prp.cluster(root, wf, cluster_id)
    except ProposalError as exc:
        raise AnalysisRefused(str(exc)) from exc
    pkg = spec.package_root
    if pkg is None or not Path(pkg).is_dir():
        raise AnalysisRefused(f"improve analyse: {wf} has no package folder")
    pkg = Path(pkg)
    cap = float(params.value("analysis.cap_usd"))
    if cap <= 0:
        raise AnalysisRefused("improve analyse: analysis.cap_usd is 0, so no session starts")
    listed = next((c for c in prp.clusters(root, wf) if cluster_id in (c["cluster_id"], c.get("twin_of"))), cl)
    fps = {str(x) for x in cl.get("findings") or ()}
    findings = [f for f in prp._findings(root, wf) if str(f.get("fingerprint")) in fps]
    runs = prp._member_runs(root, wf, cl)
    citable = [f"finding:{fp}" for fp in sorted(fps)] + [f"run:{r}" for r in runs]
    engine_side = _engine_side(cl)
    src: Path | None = None
    if engine_side:
        src = Path(engine_source) if engine_source is not None else Path(__file__).resolve().parents[1]
    prompt = build_prompt(cl, findings, runs, prp._observations_block(root, wf, cl), citable)
    aid = new_analysis_id()
    got = ask(executor=executor, prompt=prompt, package_dir=pkg, session_root=analyses_dir(root) / "sessions",
              analysis_id=aid, cap=cap, read_roots=(src,) if src is not None else ())
    head = {"analysis_id": aid, "workflow": wf, "cluster_id": listed["cluster_id"], "base_version": spec.version,
            "author": "person", "spend": got.spend}
    if got.changed:
        rec = base_record(state="refused", refusal="changed_package", **head, **_empty_body())
    elif got.reply is not None:
        body = judge_reply(got.reply, root=root, workflow=wf, cluster=cl, member_runs=runs, package_dir=pkg,
                           engine_source=src)
        rec = base_record(**head, **body)
    elif got.failure is not None and got.failure["error_class"] == "unparsed":
        rec = base_record(state="refused", refusal="unparsed", **head, **_empty_body())
    else:
        rec = base_record(state="refused", refusal="session_failed", error_class=(got.failure or {}).get("error_class"),
                          **head, **_empty_body())
    return write_record(root, rec)


def base_record(*, analysis_id: str, workflow: str, cluster_id: str | None, base_version: str, author: str,
                state: str, refusal: str | None, spend: Mapping[str, Any],
                **extra: Any) -> dict[str, Any]:
    """The body every record holds, whatever its state (CAN-B17); `extra` adds the state's own fields."""
    return {"analysis_id": analysis_id, "workflow": workflow, "cluster_id": cluster_id,
            "base_version": base_version, "author": author, "at": now_iso(), "state": state,
            "refusal": refusal, "spend": dict(spend), **extra}
