"""`report --loop` gives issue precision, the effect of fixes and time to fix from the filed-finding view, with the
window of the effect printed with its provenance (IMD-AC6, IMD-AC7, IMD-AC8; task lr1 AC 5, AC 6, AC 7, AC 8)."""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.store.layout import run_dir, state_root_path

from .conftest import hash_tree
from .test_cli import cli
from .test_improve_filed import issue, ran
from .test_improve_fix import write_fix
from .test_improve_held import CANARY, NOW, put


def fixed_at(days: float):  # type: ignore[no-untyped-def]
    return NOW - timedelta(days=days)


def filed_fp(repo: Path, n: int, filed: float, fix: float | None = None) -> None:
    """Fingerprint `n` was seen in thread `T-<n>`, filed `filed` days ago, and its fix recorded `fix` days ago."""
    put(repo, f"T-{n}", n, at=filed + 1)
    issue(repo, f"T-{n}", n, filed)
    if fix is not None:
        write_fix(repo, n, fixed_at(fix))


def figures(repo: Path, window: str = "all") -> dict[str, Any]:
    code, doc, err = cli(repo, None, "report", "--loop", window, "--json")
    assert code == 0, err
    (w,) = [w for w in doc["workflows"] if w["workflow"] == "demo"]
    w["_doc"] = doc
    return w


def twelve_runs(repo: Path) -> None:
    """R-1 to R-12 ended 18 to 7 days ago, in that order."""
    for i in range(1, 13):
        ran(repo, f"R-{i}", 19 - i)


def test_imd_ac6_precision_counts_a_fingerprint_once_and_only_in_the_window(repo: Path) -> None:  # IMD-AC6; AC 5
    for n in range(1, 11):
        filed_fp(repo, n, 9, fix=5 if n <= 6 else None)
    put(repo, "T-11", 1, at=9)
    issue(repo, "T-11", 1, 8, number=9)  # a second filing of fingerprint 1
    filed_fp(repo, 12, 40, fix=5)  # filed before the 30 day window
    w = figures(repo, "30d")
    p = w["issue_precision"]
    assert (p["value"], p["with_fix"], p["filed"], p["not_derived"]) == (0.6, 6, 10, None)
    assert figures(repo)["issue_precision"]["filed"] == 11  # the whole history counts the old one too
    doc = w["_doc"]
    assert doc["schema_version"] == 1
    for key in ("issue_precision", "fix_effect", "time_to_fix_days", "held_after_release", "estimated_saving"):
        assert {"value", "not_derived"} <= set(w[key])
    window = {p["name"]: p for p in doc["params"]}["effect.window_runs"]
    assert (window["value"], window["provenance"]) == (10, "default_no_data")


def test_imd_ac6_the_effect_counts_a_fix_not_seen_again_in_its_first_window_of_runs(repo: Path) -> None:  # IMD-AC6
    for n in range(1, 5):
        filed_fp(repo, n, 25, fix=20)
    twelve_runs(repo)
    put(repo, "R-3", 1, at=15.5)  # seen again in the 3rd run since the fix
    put(repo, "R-11", 2, at=7.5)  # first seen in the 11th run since: outside the first 10
    e = figures(repo)["fix_effect"]
    assert (e["value"], e["fixes"], e["not_seen_again"], e["waiting"], e["not_derived"]) == (0.75, 4, 3, 0, None)


@pytest.mark.parametrize(("days", "median"), [((2, 4, 9), 4.0), ((2, 3), 2.5)])
def test_imd_ac6_time_to_fix_is_the_median_of_days_from_filing_to_fix(repo: Path, days: tuple[int, ...],
                                                                       median: float) -> None:  # IMD-AC6
    for i, d in enumerate(days, 1):
        filed_fp(repo, i, 20, fix=20 - d)
    filed_fp(repo, 9, 5, fix=7)  # fixed before it was filed: left out of the median
    t = figures(repo)["time_to_fix_days"]
    assert (t["value"], t["fixes"], t["not_derived"]) == (median, len(days), None)


def test_imd_ac7_nothing_to_state_says_not_enough_runs_and_no_rate(repo: Path) -> None:  # IMD-AC7
    w = figures(repo)
    assert w["issue_precision"]["value"] is None and w["issue_precision"]["not_derived"] == "not enough runs"
    assert w["issue_precision"]["filed"] == 0
    filed_fp(repo, 1, 9)
    filed_fp(repo, 2, 9)
    w = figures(repo)
    p = w["issue_precision"]
    assert (p["value"], p["with_fix"], p["filed"], p["not_derived"]) == (None, 0, 2, "no fix recorded yet")
    for key in ("time_to_fix_days", "fix_effect"):
        assert w[key]["value"] is None and w[key]["not_derived"] == "not enough runs"
    assert w["time_to_fix_days"]["fixes"] == 0


def precision_line(repo: Path) -> str:
    code, out, err = cli(repo, None, "report", "--loop", "all")
    assert code == 0, err
    (line,) = [ln.strip() for ln in out.splitlines() if "precision" in ln]
    return line


def test_imd_ac9_filed_and_no_fix_says_no_fix_recorded_yet(repo: Path) -> None:  # IMD-AC9; AC 6
    assert precision_line(repo) == "precision: not enough runs (0 filed)"
    filed_fp(repo, 1, 9)
    filed_fp(repo, 2, 9)
    line = precision_line(repo)
    assert line == "precision: no fix recorded yet (2 filed)" and "%" not in line
    write_fix(repo, 1, fixed_at(5))
    assert precision_line(repo) == "precision: 50% (1 with a fix of 2 filed)"


def test_imd_ac7_a_fix_with_too_few_runs_since_waits_and_the_text_gives_counts_not_a_rate(repo: Path) -> None:
    # IMD-AC7
    for n, fix in ((1, 10.5), (2, 12.5), (3, 15.5)):  # 4, 6 and 9 runs ended since
        filed_fp(repo, n, 25, fix=fix)
    twelve_runs(repo)
    e = figures(repo)["fix_effect"]
    assert (e["value"], e["fixes"], e["waiting"], e["not_derived"]) == (None, 0, 3, "not enough runs")
    code, out, err = cli(repo, None, "report", "--loop", "all")
    assert code == 0, err
    lines = {ln.strip().split(":")[0].split(" ")[0]: ln for ln in out.splitlines()}
    assert "not enough runs" in out and "%" not in "".join(ln for ln in out.splitlines() if "effect" in ln)
    assert any("effect" in ln and "waiting 3" in ln for ln in out.splitlines()), lines
    assert any("precision" in ln and "3 filed" in ln for ln in out.splitlines())
    assert any("held after release" in ln and "not derived" in ln for ln in out.splitlines())
    assert any("effect.window_runs = 10 (threshold, default_no_data" in ln for ln in out.splitlines())
    w = figures(repo)
    assert w["held_after_release"]["value"] is None and w["held_after_release"]["not_derived"]
    assert w["estimated_saving"]["value"] is None and w["estimated_saving"]["not_derived"]


def test_imd_ac8_no_host_no_canary_and_the_report_writes_nothing(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # IMD-AC8; AC 6
    from tempergraph.cli import improve as cli_improve
    from tempergraph.improve import codehost

    calls: list[str] = []

    def host() -> Any:
        calls.append("host")
        raise AssertionError("no code host is built")

    monkeypatch.setattr(cli_improve, "_host", host)
    monkeypatch.setattr(codehost, "GhCodeHost", host)
    put(repo, "T-1", 1, at=10, request=CANARY, feedback=CANARY, notes=CANARY)
    issue(repo, "T-1", 1, 9)
    write_fix(repo, 1, fixed_at(5))
    evidence = run_dir(state_root_path(repo), "demo", "T-1") / "evidence" / "record.json"
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text(json.dumps({"request": CANARY, "feedback": CANARY, "notes": CANARY}))
    before = hash_tree(state_root_path(repo))
    for argv in (("--loop", "all"), ("--loop", "all", "--json")):
        code, out, err = cli(repo, None, "report", *argv)
        assert code == 0 and CANARY not in json.dumps(out) + err
        assert "precision" in json.dumps(out)
    assert not calls and hash_tree(state_root_path(repo)) == before
