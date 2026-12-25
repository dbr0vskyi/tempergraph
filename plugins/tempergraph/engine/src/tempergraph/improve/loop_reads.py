"""One holder of the record files `report --loop` reads (IMD-B32).

A holder is made once per call. It reads the `findings.json`, `run.jsonl` and `loop.jsonl` of a thread at most once, as
bytes, keeps the content for the call and gives each reader its own parse of it, so the report's readers (the figures,
the clusters and their repeat cost and issues, the rates, the fix figures, the filed listing and the label coverage)
open each file once between them whatever the number of workflows and clusters. A file that cannot be read reads as
empty, as each reader did on its own. Nothing is written and nothing outlives the call.

The holder also keeps the clusters of a workflow once they are computed (`keep_clusters`, `kept_clusters`), so that a
workflow's clusters are computed once for the holder's life. The holder is made once for a call of `improve backlog` and
once for a pass of the loop (IMD-B35 to IMD-B37).

The parse is kept with the bytes: opening a file is cheap against parsing it, and a thread of a few clusters was parsed
once per cluster before. A reader gets the one list a file parses to and must not change it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.improve.record import parse_findings
from tempergraph.run.events import parse_records


class Reads:
    def __init__(self, root: Path) -> None:
        self.root = root
        self._held: dict[Path, bytes | None] = {}
        self._parsed: dict[tuple[str, Path], list[dict[str, Any]]] = {}
        self._clusters: dict[str, list[dict[str, Any]]] = {}

    def kept_clusters(self, workflow: str) -> list[dict[str, Any]] | None:
        """The clusters kept for a workflow, or None when none are kept yet."""
        return self._clusters.get(workflow)

    def keep_clusters(self, workflow: str, clusters: list[dict[str, Any]]) -> None:
        self._clusters[workflow] = clusters

    def _bytes(self, path: Path) -> bytes | None:
        if path not in self._held:
            try:
                self._held[path] = path.read_bytes()
            except OSError:
                self._held[path] = None
        return self._held[path]

    def _dir(self, workflow: str, task: str) -> Path:
        return self.root / "runs" / workflow / task

    def findings(self, workflow: str, task: str) -> list[dict[str, Any]]:
        path = self._dir(workflow, task) / "findings.json"
        if ("findings", path) not in self._parsed:
            data = self._bytes(path)
            try:
                self._parsed["findings", path] = parse_findings(data.decode("utf-8")) if data is not None else []
            except ValueError:
                self._parsed["findings", path] = []
        return self._parsed["findings", path]

    def run_records(self, workflow: str, task: str) -> list[dict[str, Any]]:
        path = self._dir(workflow, task) / "run.jsonl"
        if ("records", path) not in self._parsed:
            data = self._bytes(path)
            self._parsed["records", path] = parse_records(data) if data is not None else []
        return self._parsed["records", path]

    def _lines(self, path: Path) -> list[dict[str, Any]]:
        """Every line that is a JSON object, a bad line skipped (the reading of the loop log and of a run log's lines)."""
        if ("lines", path) not in self._parsed:
            self._parsed["lines", path] = self._parse_lines(path)
        return self._parsed["lines", path]

    def _parse_lines(self, path: Path) -> list[dict[str, Any]]:
        data = self._bytes(path)
        if data is None:
            return []
        out = []
        for ln in data.decode("utf-8").splitlines():
            try:
                row = json.loads(ln)
            except ValueError:
                continue
            if isinstance(row, dict):
                out.append(row)
        return out

    def run_lines(self, workflow: str, task: str) -> list[dict[str, Any]]:
        return self._lines(self._dir(workflow, task) / "run.jsonl")

    def loop_records(self, workflow: str, task: str) -> list[dict[str, Any]]:
        return self._lines(self._dir(workflow, task) / "loop.jsonl")

    def threads(self, workflow: str) -> list[str]:
        """The task folders of a workflow, in name order; a listing opens no record file."""
        base = self.root / "runs" / workflow
        return sorted(p.name for p in base.iterdir() if p.is_dir()) if base.is_dir() else []

    def workflows(self) -> list[str]:
        base = self.root / "runs"
        return sorted(p.name for p in base.iterdir() if p.is_dir()) if base.is_dir() else []

    def all_loop_logs(self) -> list[tuple[str, str, list[dict[str, Any]]]]:
        """Every thread's loop records of the state root, as `(workflow, task, records)`, in path order."""
        return [(w, t, self.loop_records(w, t)) for w in self.workflows() for t in self.threads(w)
                if (self._dir(w, t) / "loop.jsonl").exists()]
