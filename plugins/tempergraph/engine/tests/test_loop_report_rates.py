"""The last 20 rows of the cause's rate in `## Evidence` of an issue and of a "seen again" comment, read through the
code behind `improve rates` (specs loop-report-conditions LRC-B8 to LRC-B12, cause-rates-by-version; task l3 AC 4).
Engine fixture workflows that name no workflow (EWB)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.improve import filing, rates
from tempergraph.improve import proposals as prp
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox

from .test_cause_rates import WF, run, spec_at
from .test_filing import NOW, finding
from .test_loop_report_fields import REPO, _candidate

FP = "ab12cd34ef56ab78"
CAUSE = "retry_burst"
NR = "not recorded"


def _runs(root: Path, version: str, n: int, hits: int, engine: str, day: str, unit: str = "a") -> None:
    """`n` real runs of `version` on the engine `engine`, the first `hits` of which hold a finding of the cause."""
    for i in range(n):
        task = f"{version.replace('.', '')}-{i:02d}"
        path = run(root, task, wver=version, at=f"2026-{day}T10:{i:02d}:00Z", units=(unit,), starts=[
            {"workflow_version": version, "engine_version": engine, "origin": "cli"}])
        if i < hits:
            fs = [{"fingerprint": FP, "thread": f"{WF}/{task}", "class": "fault", "side": "workflow", "workflow": WF,
                   "unit": unit, "cause": CAUSE, "at": f"2026-{day}T10:{i:02d}:00Z"}]
            (path.parent / "findings.json").write_text(json.dumps({"findings": fs}), encoding="utf-8")


def _cand(root: Path | None, current: str | None = "1.1.0", unit: str = "a") -> Candidate:
    f = finding(unit=unit, cause=CAUSE, fingerprint=FP, workflow=WF)
    cand = _candidate(f, records=[{"kind": "run_started", "ts": "2026-11-24T10:00:00+00:00"}])
    return dataclasses.replace(cand, own_repository=REPO, rates_root=root,
                               rates_spec=spec_at(current) if current else None)


def _both(tmp_path: Path, cand: Candidate) -> tuple[str, str]:
    d = filing.decide(cand, [], REPO, now=NOW)
    assert d.action == "file"
    host = MemoryCodeHost(clock=lambda: NOW)
    box = Outbox.at(tmp_path / "outbox")
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["filed"]
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["commented"]  # LRC-B12: filed, not withheld
    return host.issues[0]["body"], host.comments[0]["body"]


def _rate_lines(body: str, unit: str = "a") -> list[str]:
    ev = body.split("## Evidence\n", 1)[1].split("\n## ", 1)[0].splitlines()
    return [ln for ln in ev if ln.startswith(f"- `{unit}` rate")]


def _expected(root: Path, current: str) -> list[dict[str, Any]]:
    (cl,) = [c for c in prp.clusters(root, WF) if FP in c["findings"]]
    return rates.rows(root, spec_at(current), cl)


def test_lrc_ac5_the_rows_of_the_report_equal_the_text_of_the_verb_rows(tmp_path: Path) -> None:  # LRC-AC5, AC 4
    root = tmp_path / "state"
    _runs(root, "1.0.0", 40, 3, "0.10.0", "03-01")
    _runs(root, "1.1.0", 12, 0, "0.12.0", "04-01")
    want = _expected(root, "1.1.0")
    assert [r["version"] for r in want] == ["1.0.0", "1.1.0"]
    for body in _both(tmp_path, _cand(root)):
        lines = _rate_lines(body)
        assert len(lines) == len(want) == 2
        for line, row in zip(lines, want, strict=True):
            assert rates.row_text(row) in line  # the figures of the verb: version, n of d, what is counted, the rate
            for e in row["engine_versions"]:
                assert f"`{e}`" in line
        assert "3 of 40 runs, 7.5%" in lines[0] and "0 of 12 runs, 0.0%" in lines[1]
        assert "`0.10.0`" in lines[0] and "`0.12.0`" in lines[1]


def test_lrc_ac5_a_ticket_that_carries_the_current_version_and_no_spec_gives_the_same_rows(tmp_path: Path) -> None:  # LRC-AC5
    """The detached loop child holds no spec: the version the ticket carries stands for it."""
    root = tmp_path / "state"
    _runs(root, "1.0.0", 40, 3, "0.10.0", "03-01")
    _runs(root, "1.1.0", 12, 0, "0.12.0", "04-01")
    by_spec = _both(tmp_path / "a", _cand(root))
    by_ticket = _both(tmp_path / "b", dataclasses.replace(_cand(root), rates_spec=None, rates_version="1.1.0"))
    assert [_rate_lines(b) for b in by_ticket] == [_rate_lines(b) for b in by_spec]
    assert all(NR not in ln for b in by_ticket for ln in _rate_lines(b))


def test_lrc_ac5_the_first_and_the_last_run_are_times_to_the_second_and_no_thread(tmp_path: Path) -> None:  # LRC-AC5
    root = tmp_path / "state"
    _runs(root, "1.0.0", 12, 1, "0.10.0", "03-01")
    for body in _both(tmp_path, _cand(root, "1.0.0")):
        (line,) = _rate_lines(body)
        assert "first `2026-03-01T10:00:00`" in line and "last `2026-03-01T10:11:00`" in line
        assert WF + "/" not in line


def test_lrc_ac5_a_version_under_the_minimum_shows_counts_alone_and_one_at_it_shows_a_percentage(tmp_path: Path) -> None:  # LRC-AC5, AC 4
    root = tmp_path / "state"
    _runs(root, "1.0.0", 4, 2, "0.10.0", "03-01")
    _runs(root, "1.1.0", 10, 2, "0.11.0", "04-01")
    for body in _both(tmp_path, _cand(root)):
        few, enough = _rate_lines(body)
        assert "2 of 4 runs, too few runs (4, needs 10)" in few and "%" not in few
        assert "2 of 10 runs, 20.0%" in enough


def test_lrc_ac5_only_the_last_20_rows_are_written_in_the_order_of_the_verb(tmp_path: Path) -> None:  # LRC-AC5
    root = tmp_path / "state"
    for n in range(25):
        _runs(root, f"1.{n}.0", 1, 1 if n == 24 else 0, "0.10.0", f"{(n // 28) + 1:02d}-{(n % 28) + 1:02d}")
    want = _expected(root, "1.24.0")
    assert len(want) == 25
    for body in _both(tmp_path, _cand(root, "1.24.0")):
        lines = _rate_lines(body)
        assert len(lines) == 20
        for line, row in zip(lines, want[-20:], strict=True):
            assert rates.row_text(row) in line


def test_lrc_ac6_a_version_the_type_refuses_reads_not_recorded_and_the_report_is_filed(tmp_path: Path) -> None:  # LRC-AC6
    root = tmp_path / "state"
    run(root, "odd-00", wver=None, units=("a",), at="2026-03-01T10:00:00Z", starts=[{"origin": "cli"}])
    _runs(root, "1.1.0", 2, 1, "0.11.0", "04-01")
    for body in _both(tmp_path, _cand(root)):
        lines = _rate_lines(body)
        assert any(f"version {NR}" in ln for ln in lines)
        assert any("1.1.0: 1 of 2 runs" in ln for ln in lines)


def test_lrc_ac6_no_cluster_no_current_version_or_no_unit_read_not_recorded_and_the_report_is_filed(tmp_path: Path) -> None:  # LRC-AC6
    root = tmp_path / "state"
    _runs(root, "1.0.0", 3, 1, "0.10.0", "03-01")
    for n, cand in enumerate([_cand(root, None),  # no current version
                              _cand(tmp_path / "empty"),  # no run log and so no cluster
                              _cand(None)]):  # the run's state root unknown
        for body in _both(tmp_path / f"c{n}", cand):
            assert _rate_lines(body) == [f"- `a` rate: {NR}"]
