"""What `wait` prints when it ends (WTV-B1 to WTV-B8): one JSON document or, with `--text`, the text form.

The stop document of each named thread that is not running is built here with the builder `why` uses, after the wait
has ended, so the wait itself reads and writes what it did before."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from tempergraph.contracts import WorkflowSpec
from tempergraph.observe import stop_document


def _stops(root: Path, pairs: Sequence[tuple[WorkflowSpec, str]], threads: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """WTV-B2: the stop document of each thread that is not running, in the order named, as `why --json` makes it."""
    spec_of = {tid: spec for spec, tid in pairs}
    return [_model(root, spec_of[t["thread_id"]], t["thread_id"])
            for t in threads if t.get("state") != "running" and t["thread_id"] in spec_of]


def _model(root: Path, spec: WorkflowSpec, tid: str) -> dict[str, Any]:
    return stop_document.fit(stop_document.build(root, spec, tid))


def document(root: Path, pairs: Sequence[tuple[WorkflowSpec, str]], outcome: Any, *, any_: bool) -> dict[str, Any]:
    """WTV-B1: the JSON document of a wait; `thread_id` is there for `--any` only."""
    doc: dict[str, Any] = {"schema_version": 1, "state": outcome.state, "exit_code": int(outcome.exit_code),
                           "reason": outcome.reason}
    if any_:
        doc["thread_id"] = outcome.row.get("thread_id")
    doc["row"] = outcome.row
    doc["threads"] = list(outcome.threads)
    doc["stops"] = [json.loads(stop_document.to_json(m)) for m in _stops(root, pairs, outcome.threads)]
    return doc


def text(root: Path, pairs: Sequence[tuple[WorkflowSpec, str]], outcome: Any, timeout_s: float) -> str:
    """WTV-B6 to WTV-B8: the reason line, the `running:` line, then each stop with its `stopped_before_wait` line."""
    clause = f" {timeout_s:g} seconds" if outcome.reason == "timeout" else ""
    blocks = [f"{outcome.reason}:{clause}"]
    running = [t["thread_id"] for t in outcome.threads if t.get("state") == "running"]
    if running:
        blocks[0] += "\nrunning: " + " ".join(running)
    stops = iter(_stops(root, pairs, outcome.threads))
    for t in outcome.threads:
        if t.get("state") == "running" or t["thread_id"] not in {tid for _, tid in pairs}:
            continue
        flag = "true" if t.get("stopped_before_wait") else "false"
        blocks.append(f"stopped_before_wait: {flag}\n" + stop_document.to_text(next(stops)).rstrip("\n"))
    return "\n\n".join(blocks) + "\n"
