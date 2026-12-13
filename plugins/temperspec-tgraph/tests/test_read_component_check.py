"""ts-rdc-paths and ts-rdc-ruleread: the gate check of a component's reading reads the finding where a run keeps it, as
a value of the step, and where the check's eval fixtures keep it, as an artifact file."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec


def _check(work: Path, *, values: dict[str, Any] | None = None, artifacts: dict[str, Any] | None = None) -> list[Any]:
    ctx = CheckContext(unit="read_component", workdir=work, request={}, artifacts=artifacts or {}, values=values or {},
                       git=GitFacts(), allow=SPEC.allow_commands, out_dir=work.parent / f"{work.name}.out",
                       deadline_at=time.monotonic() + 60)
    return list(run_check(SPEC.units["read_component"].gate, ctx)[0].findings)


def _repo(tmp_path: Path) -> Path:
    (tmp_path / "src" / "tool").mkdir(parents=True)
    (tmp_path / "src" / "tool" / "config.py").write_text("TIMEOUT = 30\n", encoding="utf-8")
    return tmp_path


def _paths(found: list[Any]) -> list[str]:
    return [f.status for f in found if f.criterion == "ts-rdc-paths"]


def test_ts_rdc_paths_a_finding_kept_as_a_value_of_the_step_is_read(tmp_path: Path) -> None:
    work = _repo(tmp_path)
    good = {"read_component": {"component_finding": "`src/tool/config.py` (line 1: `TIMEOUT = 30`) holds the timeout."}}
    assert _paths(_check(work, values=good)) == ["pass"]
    bad = {"read_component": {"component_finding": "`src/tool/missing.py` (line 5) holds the retries."}}
    found = [f for f in _check(work, values=bad) if f.criterion == "ts-rdc-paths"]
    assert [f.status for f in found] == ["fail"] and found[0].place == "src/tool/missing.py"


def test_ts_rdc_paths_a_finding_kept_as_a_file_is_read_and_none_at_all_fails(tmp_path: Path) -> None:
    work = _repo(tmp_path)
    (work / "component_finding.md").write_text("`src/tool/config.py` holds the timeout.", encoding="utf-8")
    assert _paths(_check(work, artifacts={"read_component": {"component_finding": "component_finding.md"}})) == ["pass"]
    assert _paths(_check(work)) == ["fail"]
