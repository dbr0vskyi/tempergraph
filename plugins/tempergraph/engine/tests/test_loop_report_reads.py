"""`report --loop` opens each record file of a thread once and prints what it printed before (IMD-AC10; task lr2 AC 5).

The fixture is files only: 3 workflows of 60 threads, each thread with a `run.jsonl`, a `findings.json` of 10 findings
and a `loop.jsonl`; 8 clusters whose threads overlap; 4 fix records. The golden files are committed files that the test
only reads; a second test builds the text and the document they hold from the fixture's own numbers (never from the
report's output) and compares them.
"""

from __future__ import annotations

import builtins
import io
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.cli.main import main
from tempergraph.executors.registry import Registry
from tempergraph.improve.proposals import cluster_key
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import two_step
from .test_cli import PERSON, settings

GOLDEN = Path(__file__).parent / "golden"
WORKFLOWS = ("alpha", "beta", "demo")
THREADS = 60
CLUSTERS = 8
START = datetime(2026, 6, 1, tzinfo=UTC)
WATCHED = ("findings.json", "run.jsonl", "loop.jsonl")


def _write(path: Path, lines: list[dict[str, Any]]) -> None:
    path.write_text("".join(json.dumps(r) + "\n" for r in lines), encoding="utf-8")


def _fp(w: str, k: int) -> str:
    return f"fp-{w}-{k}"


def _thread(root: Path, w: str, i: int) -> None:
    task = f"T-{i:02d}"
    d = root / "runs" / w / task
    d.mkdir(parents=True)
    ended = START + timedelta(days=i)
    base = {"thread_id": f"{w}/{task}", "segment": 0}
    _write(d / "run.jsonl", [
        {"kind": "schema", "schema": 1},
        {**base, "seq": 1, "kind": "run_started", "ts": (ended - timedelta(days=1)).isoformat(), "origin": "cli",
         "workflow_version": "0.1.0"},
        {**base, "seq": 2, "kind": "unit_entered", "ts": (ended - timedelta(hours=5)).isoformat(), "unit": "draft"},
        {**base, "seq": 3, "kind": "agent_run", "ts": (ended - timedelta(hours=4)).isoformat(), "unit": "draft",
         "attempt": 2, "session_kind": "step", "session_key": "draft.2.step", "usage": {"reported_cost_usd": 0.25}},
        {**base, "seq": 4, "kind": "run_exit", "ts": ended.isoformat(), "exit_code": 0}])
    seen = (datetime.now(UTC) - timedelta(days=1)).isoformat(timespec="seconds")
    findings = [{"kind": "finding", "thread": f"{w}/{task}", "workflow": w, "unit": "draft", "cause": f"cause-{j % CLUSTERS}",
                 "class": "fault", "side": "workflow", "count": 1, "fingerprint": _fp(w, j % CLUSTERS), "at": seen,
                 "request_digest": task, "machine": "m"} for j in range(10)]
    (d / "findings.json").write_text(json.dumps({"schema_version": 1, "thread": f"{w}/{task}", "findings": findings}),
                                     encoding="utf-8")
    loop: list[dict[str, Any]] = [
        {"ts": ended.isoformat(), "kind": "issue_commented", "fingerprint": _fp(w, i % 3),
         "url": f"https://github.com/o/r/issues/{i % 3 + 1}#c{i}"}]
    if i == 0:
        loop += [{"ts": ended.isoformat(), "kind": "issue_filed", "fingerprint": _fp(w, k),
                  "url": f"https://github.com/o/r/issues/{k + 1}", "repo": "o/r"} for k in (0, 1)]
    _write(d / "loop.jsonl", loop)


def build(root: Path) -> None:
    for w in WORKFLOWS:
        for i in range(THREADS):
            _thread(root, w, i)
    fixes = root / "improve" / "fixes.jsonl"
    fixes.parent.mkdir(parents=True)
    rows = [{"kind": "fix_recorded", "schema_version": 1, "workflow": w, "fingerprint": _fp(w, k),
             "recorded_at": "2026-07-01T00:00:00+00:00", "commit": "a" * 40, "version": None}
            for w, k in (("demo", 0), ("demo", 1), ("alpha", 0), ("beta", 0))]
    _write(fixes, rows)


def run(repo: Path, *argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    code = main(list(argv), catalog=Catalog(specs={"demo": two_step()}), registry=Registry(), cwd=repo, out=out, err=err,
                run_settings=settings(), signals=PERSON)
    return code, out.getvalue(), err.getvalue()


class Counter:
    """Counts each open or read of a record file under the state root, by the four calls a reader makes."""

    def __init__(self, root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.root = str(root)
        self.seen: dict[str, int] = {}
        self.depth = 0
        for owner, name in ((builtins, "open"), (Path, "open"), (Path, "read_text"), (Path, "read_bytes")):
            monkeypatch.setattr(owner, name, self._wrap(getattr(owner, name)))

    def _wrap(self, real: Any) -> Any:
        def wrapped(*args: Any, **kw: Any) -> Any:
            target = str(args[0]) if args else ""
            if self.depth == 0 and target.startswith(self.root) and Path(target).name in WATCHED:
                self.seen[target] = self.seen.get(target, 0) + 1
            self.depth += 1
            try:
                return real(*args, **kw)
            finally:
                self.depth -= 1
        return wrapped


def _golden(name: str, got: str) -> None:
    """The golden file is a committed file this test only reads; it is never written from the report's output."""
    assert got == (GOLDEN / name).read_text(encoding="utf-8")


# -- what the fixture says the report holds, written out from the fixture's own numbers ------------------------------

FIXES = {"alpha": 1, "beta": 1, "demo": 2}  # the fix records `build` writes, by workflow
PARAMS = [("cost.window_days", 30, "release 1 default"), ("proposals.label_value", 5, "PRP-B12"),
          ("daily_cap_usd", None, "SIL-B19, SIL-B20"), ("trial_cap_usd", None, "PRP-B7"),
          ("monthly_trial_cap_usd", None, "PRP-B11"), ("reliability.min_labels", 20, "FBK-B11, FBK-B12"),
          ("rate.min_runs", 10, "CRV-B7"), ("effect.window_runs", 10, "IMD-B25")]
AGENT_PARAM = ("defects.agent_may_file", 1, "owner_decision", "PPD-B21")  # the one parameter set by a decision


def _why(name: str) -> str:
    from tempergraph.improve import params

    return params.PARAMS[name].why


def _param_json(n: str, v: float | None, s: str) -> dict[str, Any]:
    if v is None:
        return {"name": n, "kind": "cap", "why": _why(n), "source": s}
    return {"name": n, "kind": "threshold", "why": _why(n), "value": v, "provenance": "default_no_data", "source": s}


def _param_line(n: str, v: float | None, s: str) -> str:
    if v is None:
        return f"  param {n} (cap, {_why(n)})"
    return f"  param {n} = {v} (threshold, default_no_data, {s})"
HELD_NOT_DERIVED = "issue and pull request states are not read from the code host in release 1"


def _cluster_ids(w: str) -> list[tuple[str, int]]:
    """The cluster of each cause of a workflow, ordered as the report orders equal clusters: by id."""
    return sorted((cluster_key({"side": "workflow", "workflow": w, "unit": "draft", "cause": f"cause-{k}"}), k)
                  for k in range(CLUSTERS))


def _rate(w: str) -> dict[str, Any] | None:
    if w != "demo":  # only a workflow of the catalog has a current version to give a rate for
        return None
    return {"version": "0.1.0", "current": True, "per": "runs", "runs": THREADS, "occurrences": THREADS,
            "denominator": THREADS, "rate": 1.0,
            "first_run": {"thread": "demo/T-00", "ended_at": START.isoformat()},
            "last_run": {"thread": f"demo/T-{THREADS - 1:02d}", "ended_at": (START + timedelta(days=THREADS - 1)).isoformat()},
            "too_few_runs": False, "engine_versions": []}


def expected_document() -> dict[str, Any]:
    spend = {"reported": 0.0, "estimated": 0.0}
    workflows = []
    for w in WORKFLOWS:
        fx = FIXES[w]
        workflows.append({
            "workflow": w,
            "funnel": {"findings": THREADS * 10, "clusters": CLUSTERS, "issues_filed": 2, "issues_commented": THREADS,
                       "proposals": 0, "by_loop": 0, "trials": 0, "shown_better": 0, "shown_better_unscorable": 0,
                       "not_comparable": 0, "not_comparable_unscorable": 0, "opened": 0, "merged": None,
                       "held_after_release": None},
            "judge_faults": {"label": "count from runs, not a calibration", "rows": [], "not_derived": "not enough runs",
                             "rows_total": 0, "rows_at_minimum": 0},
            "rules": [],
            "issue_precision": {"value": fx / 2, "with_fix": fx, "filed": 2, "not_derived": None},
            "fix_effect": {"value": 0.0, "fixes": fx, "not_seen_again": 0, "waiting": 0, "not_derived": None},
            "time_to_fix_days": {"value": 30.0, "fixes": fx, "not_derived": None},
            "defect_records": {"value": 0.0, "records": 0, "person": 0, "agent": 0, "runs": THREADS,
                               "not_derived": None},
            "held_after_release": {"value": None, "not_derived": HELD_NOT_DERIVED},
            "estimated_saving": {"value": None, "not_derived": HELD_NOT_DERIVED},
            "loop_spend": {k: spend for k in ("judges", "reviews", "analyses", "proposals", "trials")},  # LLIM-AC7
            "reviews": 0, "skipped_daily_cap": 0, "proposal_skips": {},  # IMD-AC11
            "proposal_volume": {"causes_seen": 8, "drafted": 0, "refused": {}, "opened": 0, "merged": 0,
                                "closed_unmerged": 0, "cost_usd": 0.0, "runs": 0, "cost_per_run_usd": None},  # IMD-AC12
            "mutes": [],  # MUT-AC3: a workflow with no mute holds an empty list
            "clusters": [{"cluster_id": cid, "side": "workflow", "unit": "draft", "cause": f"cause-{k}", "runs": THREADS,
                          "current_rate": _rate(w)} for cid, k in _cluster_ids(w)],
            "label_coverage": {"reliable": 0.0, "unmeasured": 1.0, "unreliable": 0.0} if w == "demo" else None})
    return {"schema_version": 1, "since": None, "workflows": workflows,
            "params": [_param_json(n, v, s) for n, v, s in PARAMS]
                      + [{"name": AGENT_PARAM[0], "kind": "threshold", "why": _why(AGENT_PARAM[0]),
                          "value": AGENT_PARAM[1], "provenance": AGENT_PARAM[2], "source": AGENT_PARAM[3]}]}


def expected_text() -> str:
    usd = "$0.00 reported, $0.00 estimated"
    lines = ["loop report since the start"]
    for w in WORKFLOWS:
        fx = FIXES[w]
        lines += [
            f"{w}: findings {THREADS * 10} → clusters {CLUSTERS} → issues 2 (+{THREADS} comments) → proposals 0 (0 by the loop)"
            " → trials 0 → shown better 0 (0 cases unscorable) → not comparable 0 (0 cases unscorable) → opened 0 → merged n/a",
            f"  spend: judges {usd}, reviews {usd}, analyses {usd}, proposals {usd}, trials {usd}",
            "  label coverage: reliable 0%, unmeasured 100%, unreliable 0%" if w == "demo" else "  label coverage: no gates",
            f"  reviews 0, days capped 0; held after release, saving: not derived ({HELD_NOT_DERIVED})",
            "  volume: causes seen 8, drafted 0, refused 0, opened 0, merged 0, closed unmerged 0; cost $0.00, no run",
            f"  precision: {fx * 50}% ({fx} with a fix of 2 filed)",
            f"  effect of fixes: 0% not seen again (0 of {fx} fixes), waiting 0",
            f"  time to fix: median 30.0 days over {fx} fixes",
            f"  defect records: 0.0 per run (0 records, 0 person, 0 agent, {THREADS} runs)",
            "  judged criteria (count from runs, not a calibration): not enough runs (0 rows, 0 at the minimum)"]
        for cid, k in _cluster_ids(w):
            rate = (f"current 0.1.0: {THREADS} of {THREADS} runs, 100.0%" if w == "demo" else "no current rate")
            lines.append(f"  cluster {cid} workflow draft cause-{k}: {THREADS} runs, {rate}")
    lines += [_param_line(n, v, s) for n, v, s in PARAMS]
    lines.append(f"  param {AGENT_PARAM[0]} = {AGENT_PARAM[1]} (threshold, {AGENT_PARAM[2]}, {AGENT_PARAM[3]})")
    return "\n".join(lines) + "\n"


def test_imd_ac10_each_record_file_is_opened_once(repo: Path) -> None:  # IMD-AC10; AC 5
    root = state_root_path(repo)
    build(root)
    outputs: dict[tuple[str, bool], str] = {}
    opened: dict[tuple[str, bool], dict[str, int]] = {}
    for window in ("all", "30d"):
        for as_json in (False, True):
            with pytest.MonkeyPatch.context() as mp:
                counter = Counter(root, mp)
                code, out, err = run(repo, "report", "--loop", window, *(("--json",) if as_json else ()))
            assert code == 0, err
            outputs[window, as_json] = out
            opened[window, as_json] = counter.seen
    _golden("loop_report_reads.txt", outputs["all", False])
    _golden("loop_report_reads.json", outputs["all", True])
    for key, seen in opened.items():
        twice = {p: n for p, n in seen.items() if n > 1}
        assert not twice, f"opened more than once with {key}: {sorted(twice.items())[:3]}"
        assert seen, "the wrap saw no record file"


def test_imd_ac10_the_golden_files_are_what_the_fixture_holds() -> None:  # IMD-AC10: golden built from the fixture; LLIM-AC5 (text: a cap prints no number), LLIM-AC7 (spend by kind), LLIM-AC8 (json: kind, why)
    assert (GOLDEN / "loop_report_reads.txt").read_text(encoding="utf-8") == expected_text()
    assert json.loads((GOLDEN / "loop_report_reads.json").read_text(encoding="utf-8")) == expected_document()


def test_imd_ac10_an_unreadable_or_torn_record_reads_as_empty_and_the_report_prints(repo: Path) -> None:  # IMD-AC10
    root = state_root_path(repo)
    for i in range(3):
        _thread(root, "demo", i)
    (root / "runs" / "demo" / "T-00" / "findings.json").unlink()
    (root / "runs" / "demo" / "T-00" / "findings.json").mkdir()  # a read of it raises OSError
    with (root / "runs" / "demo" / "T-01" / "loop.jsonl").open("a", encoding="utf-8") as fh:
        fh.write('{"ts": "2026-06-02T00:00:00+00:00", "kind": "issue_f')  # a torn last line
    (root / "runs" / "demo" / "T-02" / "run.jsonl").unlink()
    (root / "runs" / "demo" / "T-02" / "run.jsonl").mkdir()  # a read of it raises OSError
    code, out, err = run(repo, "report", "--loop", "all", "--json")
    assert code == 0, err
    (w,) = json.loads(out)["workflows"]
    assert w["funnel"]["findings"] == 20  # the two readable threads of 10 findings
    assert w["funnel"]["issues_commented"] == 3  # the torn line is skipped, the others count
    code, text, err = run(repo, "report", "--loop", "all")
    assert code == 0 and "demo: findings 20" in text, err


def test_imd_ac10_each_record_file_is_parsed_once(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # IMD-AC10
    """The time of `report --loop` is the parsing, not the opening: a thread's run log is parsed once per call."""
    from tempergraph.improve import loop_reads

    root = state_root_path(repo)
    build(root)
    parsed: list[int] = []
    real_records, real_findings = loop_reads.parse_records, loop_reads.parse_findings

    def records(data: bytes, since: int | None = None) -> list[dict[str, Any]]:
        parsed.append(hash(data))
        return real_records(data, since)

    def findings(text: str) -> list[dict[str, Any]]:
        parsed.append(hash(text))
        return real_findings(text)

    monkeypatch.setattr(loop_reads, "parse_records", records)
    monkeypatch.setattr(loop_reads, "parse_findings", findings)
    by_path: dict[Path, int] = {}
    real_lines = loop_reads.Reads._parse_lines

    def lines(self: Any, path: Path) -> list[dict[str, Any]]:
        by_path[path] = by_path.get(path, 0) + 1
        return real_lines(self, path)

    monkeypatch.setattr(loop_reads.Reads, "_parse_lines", lines)
    code, _, err = run(repo, "report", "--loop", "all", "--json")
    assert code == 0, err
    # 3 workflows x 60 threads: each findings.json and each run.jsonl is parsed once (before: once per cluster and per figure)
    assert len(parsed) <= 2 * len(WORKFLOWS) * THREADS, len(parsed)
    assert by_path and max(by_path.values()) == 1, sorted(by_path.items(), key=lambda kv: -kv[1])[:3]
