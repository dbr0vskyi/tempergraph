"""The finding a defect record gives its thread: read by every reader, clustered by the backlog, followed by the fix
verb (PPD-AC8, PPD-AC9, PPD-AC10; task le1 AC 5, AC 6, AC 8).

Written before the source rows of phase 2 (cause `defect`, lens `defect`, the judge prompt's leave-out); the tests fail
without those three changes."""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.executors.standins import standin
from tempergraph.improve import causes
from tempergraph.improve.record import read_findings, write_findings
from tempergraph.store.layout import run_dir, state_root_path

from .test_cli import cli
from .test_defect_records_write import FIELDS, call, one
from .test_improve_filed import ran
from .test_improve_fix import COMMIT, fixes_file
from .test_improve_held import log, put


@pytest.fixture(autouse=True)
def finished(repo: Path) -> None:
    for task in ("T-1", "T-2", "T-3"):
        ran(repo, task, 2)


def mine(repo: Path, task: str) -> list[dict[str, Any]]:
    return [f for f in read_findings(state_root_path(repo), "demo", task) if f.get("lens") == "defect"]


def clusters(repo: Path) -> list[dict[str, Any]]:
    code, doc, err = cli(repo, None, "improve", "backlog", "demo", "--json")
    assert code == 0, err
    return list(doc["clusters"])


def test_ppd_ac8_a_record_gives_its_thread_one_finding_that_a_withdrawal_removes(repo: Path) -> None:  # PPD-AC8, AC 5
    root = state_root_path(repo)
    put(repo, "T-1", 1)  # another finding of the thread stays as it was
    before = read_findings(root, "demo", "T-1")
    ex = standin("claude", steps=[], judges=[])
    code, doc, err = cli(repo, ex, "improve", "defect", "demo/T-1", *FIELDS, "--json")
    assert code == 0, err
    rec = doc["records"][0]
    (f,) = mine(repo, "T-1")
    assert f["cause"] == "defect:stray_file:c-file" and f["class"] == "fault" and f["side"] == "workflow"
    assert f["unit"] == "draft" and f["thread"] == "demo/T-1" and f["writer"] == rec["writer"]
    assert f["lens"] == "defect" and f["defect_id"] == rec["id"] and f["at"] == rec["recorded_at"]
    assert causes.cause_of(f["cause"]).klass == "fault"
    assert [x for x in read_findings(root, "demo", "T-1") if x.get("lens") != "defect"] == before

    other = one(repo, thread="demo/T-2")  # same workflow, kind and criterion on another thread and unit
    code, _, _ = call(repo, "demo/T-3", "--unit", "review", "--criterion", "c-file", "--kind", "stray_file",
                      "--severity", "noted", "--decidable", "yes")
    assert code == 0 and other["id"]
    (g,) = mine(repo, "T-3")
    assert g["fingerprint"] == f["fingerprint"] == mine(repo, "T-2")[0]["fingerprint"]
    for kind, crit in (("document_gap", "c-file"), ("stray_file", "none")):  # kind or criterion differ
        code, _, err = call(repo, "demo/T-3", "--unit", "draft", "--criterion", crit, "--kind", kind,
                            "--severity", "noted", "--decidable", "yes")
        assert code == 0, err
    assert len({x["fingerprint"] for x in mine(repo, "T-3")}) == 3
    assert [x["cause"] for x in mine(repo, "T-3")][-1] == "defect:stray_file:none"

    # an escape finding of the same thread differs in cause code and lens and is its own cluster
    put(repo, "T-1", 9, cause="outcome_escape", lens="outcome")
    by = {(c["cause"]): c for c in clusters(repo)}
    assert "outcome_escape" in by and "defect:stray_file:c-file" in by

    code, _, err = cli(repo, None, "improve", "defect-withdraw", rec["id"])
    assert code == 0, err
    assert mine(repo, "T-1") == []
    assert len(read_findings(root, "demo", "T-1")) == len(before) + 1  # the escape row put above stays
    shutil.rmtree(run_dir(root, "demo", "T-2"))  # a removed thread's folder gives none
    assert read_findings(root, "demo", "T-2") == []
    assert "T-2" not in {t for c in clusters(repo) for t in c.get("threads", [])}


def test_ppd_ac9_the_backlog_clusters_records_and_analyse_accepts_the_cluster(repo: Path) -> None:  # PPD-AC9, AC 6
    first = one(repo, thread="demo/T-1")
    (c,) = [c for c in clusters(repo) if c["cause"].startswith("defect:")]
    assert c["runs"] == 1
    second = one(repo, thread="demo/T-2")
    (c,) = [c for c in clusters(repo) if c["cause"].startswith("defect:")]
    assert c["runs"] == 2
    for rec in (first, second):
        assert cli(repo, None, "improve", "defect-withdraw", rec["id"])[0] == 0
    assert [x for x in clusters(repo) if x["cause"].startswith("defect:")] == []


def test_ppd_ac9_analyse_accepts_the_cluster_of_a_defect_finding(repo: Path) -> None:  # PPD-AC9, AC 6
    import subprocess

    from tempergraph.catalog import Catalog
    from tempergraph.improve import proposals as prp
    from tempergraph.package.loader import load

    from .fixtures.packages import minimal_package

    wf = "release-notes"
    pkg = minimal_package(repo / "workflows")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "package"], cwd=repo, check=True, capture_output=True)
    root = state_root_path(repo)
    for i in (1, 2):  # two threads' findings as a record gives them
        d = root / "runs" / wf / f"r{i}"
        d.mkdir(parents=True)
        f = {"fingerprint": "fpdefect", "thread": f"{wf}/r{i}", "class": "fault", "side": "workflow", "workflow": wf,
             "unit": "draft", "cause": "defect:stray_file:c1", "lens": "defect", "at": f"2026-01-0{i}T00:00:00Z"}
        (d / "findings.json").write_text(json.dumps({"findings": [f]}), encoding="utf-8")
    (c,) = prp.clusters(root, wf)
    assert c["runs"] == 2
    ex = standin("claude", steps=[], judges=[])
    code, _, err = cli(repo, ex, "improve", "analyse", wf, str(c["cluster_id"]), "--executor", "claude",
                       catalog=Catalog(specs={wf: load(pkg)}))
    assert code != 2, err  # not refused as an unknown cluster


def test_ppd_ac10_the_fix_verb_follows_the_finding_and_filed_counts_since(repo: Path) -> None:  # PPD-AC10, AC 8
    one(repo, thread="demo/T-1")
    fingerprint = mine(repo, "T-1")[0]["fingerprint"]
    code, _, err = cli(repo, standin("claude", steps=[], judges=[]), "improve", "fix", fingerprint, "--commit", COMMIT)
    assert code == 0, err
    # the recorded fix moves a day back, so that a record of a real run written now is a sighting since it
    root = state_root_path(repo)
    older = [{**f, "at": (datetime.now(UTC) - timedelta(days=3)).isoformat(timespec="seconds")}
             for f in read_findings(root, "demo", "T-1")]
    write_findings(root, "demo", "T-1", "demo/T-1", older)
    row = {"kind": "fix_recorded", "schema_version": 1, "workflow": "demo", "fingerprint": fingerprint,
           "recorded_at": (datetime.now(UTC) - timedelta(days=1)).isoformat(timespec="seconds"),
           "commit": COMMIT, "version": None}
    fixes_file(repo).write_text(json.dumps(row) + "\n", encoding="utf-8")
    log(repo, "T-1", {"kind": "issue_filed", "fingerprint": fingerprint, "repo": "o/r",
                      "url": "https://github.com/o/r/issues/7"}, 3)
    ran(repo, "T-2", 0.2)  # a real run that ended after the fix
    one(repo, thread="demo/T-2")
    code, doc, err = cli(repo, None, "improve", "filed", "--json")
    assert code == 0, err
    (got,) = [r for r in doc["filed"] if r["fingerprint"] == fingerprint]
    assert got["state"] == "seen_again_after_fix" and got["sightings_since"] == 1 and got["runs_since"] >= 1
