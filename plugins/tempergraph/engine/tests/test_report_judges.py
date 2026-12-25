"""`report --judges` and the judged criteria of `report --loop` (JBC-AC6, JBC-AC7, JBC-AC9). Runs use stand-in
executors and the large stores are run logs written by hand; no model is called and no code host is reached."""

from __future__ import annotations

import json
import subprocess
import time
import urllib.request
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.store.layout import run_dir, state_root_path

from .test_cli import cli
from .test_judge_counts import WF, grade_many, judgement, thread
from .test_judge_grades_kept import block, met, three
from .test_judge_text_canary import CANARY, unread_pause
from .test_run import DRAFT, REVIEW, go, judge

LABEL = "count from runs, not a calibration"


def test_report_judges_is_labelled_and_states_its_window_jbc_ac6(repo: Path) -> None:
    """AC 4, JBC-AC6:text and JSON hold the label, the window and `judge_counts.min_cases` with its provenance; the
    window word is kept; a window after every judgement gives no row."""
    root = state_root_path(repo)
    grade_many(root, "gate", "c1", 4, 12)
    code, text, err = cli(repo, None, "report", "--judges", WF)
    assert code == 0, err
    assert LABEL in text and "30d" in text and "judge_counts.min_cases" in text and "gate" in text and "c1" in text
    code, doc, err = cli(repo, None, "report", "--judges", WF, "7d", "--json")
    assert code == 0, err
    assert doc["label"] == LABEL and doc["window"] == "7d" and doc["workflow"] == WF
    (p,) = [p for p in doc["params"] if p["name"] == "judge_counts.min_cases"]
    assert p["value"] == 10 and p["provenance"] == "default_no_data" and "JBC-B9" in p["source"]
    (row,) = doc["rows"]
    assert (row["gate"], row["criterion"], row["graded"]) == ("gate", "c1", 12)
    assert row["unsure"] == {"count": 4, "of": 12, "rate": pytest.approx(1 / 3, abs=0.001), "too_few": False,
                             "not_recorded": 0}
    code, empty, err = cli(repo, None, "report", "--judges", "nothing", "all", "--json")
    assert code == 0 and empty["rows"] == [] and empty["window"] == "all", err


def test_evals_bar_prints_the_same_after_report_judges_jbc_ac6(repo: Path) -> None:
    """JBC-AC6 (JBC-B13): `evals bar` prints the same before and after `report --judges` runs."""
    root = state_root_path(repo)
    grade_many(root, "gate", "c1", 4, 12)
    before = cli(repo, None, "evals", "bar", "demo", "--json")
    plain = cli(repo, None, "evals", "bar", "demo")
    assert cli(repo, None, "report", "--judges", WF)[0] == 0
    assert cli(repo, None, "evals", "bar", "demo", "--json") == before
    assert cli(repo, None, "evals", "bar", "demo") == plain


def test_a_pass_a_person_labelled_wrong_is_contradicted_jbc_ac4(repo: Path) -> None:
    """AC 3, JBC-AC4 (JBC-B8): a real run whose draft gate passed two blockers, then a person's `label disagree` on
    that gate: the label that names a criterion contradicts that one, the one that names none every met grade."""
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(block([met(), met(), met()])), judge()])
    assert go(repo, ex, three()).exit_code is ExitCode.FINISHED

    def contradicted() -> dict[str, tuple[int, int]]:
        code, doc, err = cli(repo, None, "report", "--judges", "demo", "--json")
        assert code == 0, err
        return {r["criterion"]: (r["contradicted"]["count"], r["contradicted"]["of"]) for r in doc["rows"]
                if r["gate"] == "draft"}

    assert contradicted() == {"c-file": (0, 1), "c-two": (0, 1), "w1": (0, 1)}
    cat = Catalog(specs={"demo": three()})
    code, _doc, err = cli(repo, None, "label", "demo/T-1", "draft", "--value", "disagree", "--criterion", "c-two",
                          catalog=cat)
    assert code == 0, err
    assert contradicted() == {"c-file": (0, 1), "c-two": (1, 1), "w1": (0, 1)}
    assert cli(repo, None, "label", "demo/T-1", "draft", "--value", "disagree", catalog=cat)[0] == 0
    assert contradicted() == {"c-file": (1, 1), "c-two": (1, 1), "w1": (1, 1)}


def test_loop_report_shows_the_three_largest_shares_jbc_ac7_jbc_ac6(repo: Path) -> None:
    """JBC-AC7, JBC-AC6: four rows at the minimum give the three largest shares in order with two counts each, as
    lines and as `judge_faults`; a workflow whose rows are all under the minimum says `not enough runs` with the
    two numbers of rows."""
    root = state_root_path(repo)
    for gate, faulted in (("g1", 2), ("g2", 8), ("g3", 5), ("g4", 6)):
        grade_many(root, gate, "c", faulted, 12)
    grade_many(root, "g5", "c", 3, 9)  # under the minimum: in no line
    task = root / "runs" / "small" / "t"
    task.mkdir(parents=True)
    (task / "run.jsonl").write_text(json.dumps(judgement("g", {"c": "PARTIAL"})) + "\n", encoding="utf-8")
    code, doc, err = cli(repo, None, "report", "--loop", "all", "--json")
    assert code == 0, err
    mine = next(w for w in doc["workflows"] if w["workflow"] == WF)["judge_faults"]
    assert mine["label"] == LABEL and mine["not_derived"] is None
    assert [(r["gate"], r["criterion"], r["faulted"], r["graded"]) for r in mine["rows"]] == [
        ("g2", "c", 8, 12), ("g4", "c", 6, 12), ("g3", "c", 5, 12)]
    small = next(w for w in doc["workflows"] if w["workflow"] == "small")["judge_faults"]
    assert small["rows"] == [] and small["not_derived"] == "not enough runs"
    assert (small["rows_total"], small["rows_at_minimum"]) == (1, 0)
    code, text, err = cli(repo, None, "report", "--loop", "all")
    assert code == 0, err
    lines = [ln for ln in text.splitlines() if "g2" in ln and "judge" in ln]
    assert len(lines) == 1 and "8 of 12" in lines[0] and LABEL in lines[0]
    assert not [ln for ln in text.splitlines() if " g1 " in ln or "g5" in ln]
    assert "not enough runs (1 rows, 0 at the minimum)" in text


def test_report_judges_asks_nothing_and_prints_no_text_of_a_run_jbc_ac9(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """JBC-AC9: no process starts and no request is made; a canary in the evidence, place and fix a scripted judge gave
    in a real run is in no line, with and without `--json`."""
    unread_pause(repo)
    held = run_dir(state_root_path(repo), "demo", "T-1") / "evidence" / "judgements" / "draft" / "1.1.json"
    grades = json.loads(held.read_text(encoding="utf-8"))["grades"]
    assert grades and all(CANARY in g[k] for g in grades for k in ("evidence", "place", "fix"))  # the texts are held

    def refuse(*_a: Any, **_k: Any) -> None:
        raise AssertionError("a process or a request started")

    real = subprocess.Popen

    def only_git(args: Any, *a: Any, **k: Any) -> Any:  # the state root's own lookup; no session, no code host
        if list(args)[:1] != ["git"]:
            refuse()
        return real(args, *a, **k)

    monkeypatch.setattr(subprocess, "Popen", only_git)
    monkeypatch.setattr(urllib.request, "urlopen", refuse)
    code, text, err = cli(repo, None, "report", "--judges", WF)
    assert code == 0, err
    code, raw, err = cli(repo, None, "report", "--judges", WF, "--json")
    assert code == 0, err
    code, loop, err = cli(repo, None, "report", "--loop", "all")
    assert code == 0, err
    assert [r["criterion"] for r in raw["rows"]] == ["c-file"]
    assert CANARY not in text and CANARY not in json.dumps(raw) and CANARY not in loop


def test_five_thousand_judgements_read_within_five_seconds_jbc_ac9(repo: Path) -> None:
    """JBC-AC9: 5,000 `judgement` records over four gates print within 5 seconds, with and without `--json`."""
    root = state_root_path(repo)
    gates = ("g1", "g2", "g3", "g4")
    for t in range(100):
        records = [judgement(gates[a % 4], {"c1": "PARTIAL" if a % 3 == 0 else "MET", "c2": "MET"}, attempt=a // 4 + 1)
                   for a in range(50)]
        thread(root, f"t{t:03d}", *records)
    for extra in ((), ("--json",)):
        started = time.monotonic()
        code, _out, err = cli(repo, None, "report", "--judges", WF, *extra)
        assert code == 0, err
        assert time.monotonic() - started < 5
