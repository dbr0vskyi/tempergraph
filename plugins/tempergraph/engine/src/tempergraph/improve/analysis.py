"""Cause analysis of one cluster (CAN): the record store.

Records live under the state root: `improve/analyses/<analysis_id>.json`, one per analysis, whatever its
state (`recorded`, `no_cause_found`, `refused`). Session files live in `improve/analyses/sessions/`.
"""

from __future__ import annotations

import json
import re
import uuid
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from tempergraph.docs import write_json
from tempergraph.improve.proposals import ProposalError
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


def base_record(*, analysis_id: str, workflow: str, cluster_id: str | None, base_version: str, author: str,
                state: str, refusal: str | None, spend: Mapping[str, Any],
                **extra: Any) -> dict[str, Any]:
    """The body every record holds, whatever its state (CAN-B17); `extra` adds the state's own fields."""
    return {"analysis_id": analysis_id, "workflow": workflow, "cluster_id": cluster_id,
            "base_version": base_version, "author": author, "at": now_iso(), "state": state,
            "refusal": refusal, "spend": dict(spend), **extra}
