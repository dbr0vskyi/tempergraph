"""Partial reads of a log: `--record`, `--unit` and `--last` of `events` and `logs` (PLR-B1 to PLR-B4; PLR-AC1 to PLR-AC3)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.store.layout import run_dir, state_root_path

from .test_cli import cli

THREAD = "demo/T-1"


def _hashes(root: Path) -> dict[str, str]:
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob("*")) if p.is_file()}


def _log(repo: Path) -> list[dict[str, Any]]:
    """A run log of several kinds and units: seq 1 is the segment's start, 12 its exit."""
    kinds = [("unit_entered", "a"), ("check", "a"), ("gate", "a"), ("unit_entered", "b"), ("check", "b"),
             ("gate", "b"), ("pause", "b"), ("gate", "a"), ("check", "a"), ("budget", None), ("gate", "b")]
    recs: list[dict[str, Any]] = [{"seq": 1, "kind": "run_started", "ts": "2026-12-01T10:00:00Z", "segment": 0}]
    for i, (kind, unit) in enumerate(kinds, 2):
        recs.append({"seq": i, "kind": kind, "ts": "2026-12-01T10:00:00Z", **({"unit": unit} if unit else {})})
    recs.append({"seq": 13, "kind": "run_exit", "ts": "2026-12-01T10:01:00Z", "segment": 0, "exit_code": 3,
                 "reason": "paused"})
    d = run_dir(state_root_path(repo), "demo", "T-1")
    d.mkdir(parents=True, exist_ok=True)
    (d / "run.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")
    return recs


def _seqs(text: Any) -> list[int]:
    if text is None:  # `cli` reads an empty output as None and one JSON line as its document
        return []
    if isinstance(text, dict):
        return [text["seq"]]
    return [json.loads(ln)["seq"] for ln in str(text).splitlines() if ln.strip()]


def _want(recs: list[dict[str, Any]], kinds: tuple[str, ...] = (), unit: str | None = None,
          last: int | None = None) -> list[int]:
    chosen = [r for r in recs if (not kinds or r["kind"] in kinds) and (unit is None or r.get("unit") == unit)]
    return [r["seq"] for r in (chosen[-last:] if last else chosen)]


CASES = [
    ((), {}),
    (("--record", "gate", "--record", "pause"), {"kinds": ("gate", "pause")}),
    (("--record", "nosuchkind"), {"kinds": ("nosuchkind",)}),
    (("--unit", "a"), {"unit": "a"}),
    (("--unit", "nosuchunit"), {"unit": "nosuchunit"}),
    (("--unit", "a", "--record", "check"), {"unit": "a", "kinds": ("check",)}),
    (("--last", "3"), {"last": 3}),
    (("--record", "gate", "--last", "3"), {"kinds": ("gate",), "last": 3}),
    (("--unit", "b", "--record", "gate", "--last", "1"), {"unit": "b", "kinds": ("gate",), "last": 1}),
    (("--last", "100"), {"last": 100}),
]


@pytest.mark.parametrize(("argv", "want"), CASES)
def test_plr_ac1_events_prints_exactly_the_records_the_options_select(  # PLR-AC1, AC 6
        repo: Path, argv: tuple[str, ...], want: dict[str, Any]) -> None:
    recs = _log(repo)
    code, text, err = cli(repo, None, "events", THREAD, "--json", *argv)
    assert code == 0, err
    assert _seqs(text) == _want(recs, **want)


@pytest.mark.parametrize(("argv", "want"), CASES)
def test_plr_ac1_logs_of_the_run_kind_prints_the_same_records_as_lines_of_the_file(  # PLR-AC1
        repo: Path, argv: tuple[str, ...], want: dict[str, Any]) -> None:
    recs = _log(repo)
    code, text, err = cli(repo, None, "logs", THREAD, "--kind", "run", *argv)
    assert code == 0, err
    assert _seqs(text) == _want(recs, **want)


def test_plr_ac1_since_chooses_before_last_does(repo: Path) -> None:  # PLR-AC1
    recs = _log(repo)
    code, text, _ = cli(repo, None, "events", THREAD, "--json", "--since", "10", "--last", "5")
    assert code == 0 and _seqs(text) == [r["seq"] for r in recs if r["seq"] > 10][-5:]


def test_plr_ac1_follow_with_filters_prints_only_the_matching_records(repo: Path) -> None:  # PLR-AC1
    recs = _log(repo)
    code, text, err = cli(repo, None, "events", THREAD, "--json", "--follow", "--timeout", "5",
                          "--record", "gate", "--unit", "b")
    assert code == 0, err
    assert _seqs(text) == _want(recs, kinds=("gate",), unit="b")
    code, text, err = cli(repo, None, "events", THREAD, "--json", "--follow", "--timeout", "5", "--last", "3")
    assert code == 0, err
    assert _seqs(text) == _want(recs, last=3)


def test_plr_ac2_logs_last_prints_the_last_lines_of_a_check_output_and_of_other_kinds(repo: Path) -> None:  # PLR-AC2
    _log(repo)
    root = run_dir(state_root_path(repo), "demo", "T-1")
    out = root / "checks" / "a" / "1"
    out.mkdir(parents=True)
    (out / "stdout.log").write_text("".join(f"line {i}\n" for i in range(1, 11)), encoding="utf-8")
    code, text, err = cli(repo, None, "logs", THREAD, "--kind", "check", "--session", "a.1", "--last", "3")
    assert code == 0, err
    assert str(text).splitlines() == ["line 8", "line 9", "line 10"]
    (root / "process.log").write_text("".join(f"p{i}\n" for i in range(1, 6)), encoding="utf-8")
    code, text, _ = cli(repo, None, "logs", THREAD, "--kind", "process", "--last", "2")
    assert code == 0 and str(text).splitlines() == ["p4", "p5"]
    code, text, _ = cli(repo, None, "logs", THREAD, "--kind", "process")
    assert str(text).splitlines() == [f"p{i}" for i in range(1, 6)]


@pytest.mark.parametrize(("argv", "named"), [
    (("events", THREAD, "--last", "0"), "--last"),
    (("events", THREAD, "--last", "-2"), "--last"),
    (("events", THREAD, "--last", "many"), "--last"),
    (("events", THREAD, "--activity", "k1", "--record", "gate"), "--record"),
    (("events", THREAD, "--activity", "k1", "--unit", "a"), "--unit"),
    (("logs", THREAD, "--last", "5"), "--last"),
    (("logs", THREAD, "--kind", "run", "--last", "0"), "--last"),
    (("logs", THREAD, "--kind", "raw", "--session", "k1", "--unit", "a"), "--unit"),
    (("logs", THREAD, "--kind", "process", "--record", "gate"), "--record"),
])
def test_plr_ac3_options_that_do_not_apply_exit_2_naming_them_and_change_nothing(
        repo: Path, argv: tuple[str, ...], named: str) -> None:  # PLR-AC3
    _log(repo)
    before = _hashes(state_root_path(repo))
    code, _, err = cli(repo, None, *argv)
    assert code == 2 and named in err, err
    assert _hashes(state_root_path(repo)) == before
