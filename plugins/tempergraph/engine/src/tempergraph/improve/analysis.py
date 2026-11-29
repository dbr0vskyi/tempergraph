"""Cause analysis of one cluster (CAN): the record store.

Records live under the state root: `improve/analyses/<analysis_id>.json`, one per analysis, whatever its
state (`recorded`, `no_cause_found`, `refused`). Session files live in `improve/analyses/sessions/`.
"""

from __future__ import annotations

import json
import re
import uuid
from collections.abc import Mapping, Sequence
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


def base_record(*, analysis_id: str, workflow: str, cluster_id: str | None, base_version: str, author: str,
                state: str, refusal: str | None, spend: Mapping[str, Any],
                **extra: Any) -> dict[str, Any]:
    """The body every record holds, whatever its state (CAN-B17); `extra` adds the state's own fields."""
    return {"analysis_id": analysis_id, "workflow": workflow, "cluster_id": cluster_id,
            "base_version": base_version, "author": author, "at": now_iso(), "state": state,
            "refusal": refusal, "spend": dict(spend), **extra}
