"""The finding a defect record gives its thread: read by every reader, clustered by the backlog, followed by the fix
verb (PPD-AC8, PPD-AC9, PPD-AC10, PPD-AC13; task le1 AC 5, AC 6, AC 8)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.executors.standins import standin
from tempergraph.improve import causes
from tempergraph.improve.record import read_findings
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.subworkflows import home_dir, parent_spec, register_workflow
from .fixtures.workflows import named, two_step
from .test_cli import cli
from .test_defect_records_write import FIELDS, call, one
from .test_improve_filed import ran
from .test_improve_fix import COMMIT
from .test_improve_held import ago, log, put


@pytest.fixture(autouse=True)
def finished(repo: Path) -> None:
    for task in ("T-1", "T-2", "T-3"):
        ran(repo, task, 2)


def mine(repo: Path, task: str, workflow: str = "demo") -> list[dict[str, Any]]:
    return [f for f in read_findings(state_root_path(repo), workflow, task) if f.get("lens") == "defect"]


def clusters(repo: Path) -> list[dict[str, Any]]:
    code, doc, err = cli(repo, None, "improve", "backlog", "demo", "--json")
    assert code == 0, err
    return list(doc["clusters"])


def run_log(repo: Path, workflow: str, task: str, **started: Any) -> None:
    """A finished thread of `workflow`, its `run_started` holding `started`."""
    d = run_dir(state_root_path(repo), workflow, task)
    d.mkdir(parents=True, exist_ok=True)
    recs = [{"kind": "schema", "schema": 1},
            {"kind": "run_started", "ts": ago(3), "origin": "cli", "workflow_version": "0.1.0", "seq": 1,
             "thread_id": f"{workflow}/{task}", "segment": 0, **started},
            {"kind": "run_exit", "ts": ago(2), "exit_code": 0, "seq": 2, "thread_id": f"{workflow}/{task}",
             "segment": 0}]
    (d / "run.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")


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
    assert f["lens"] == "defect" and f["defect_id"] == rec["id"]
    ended = json.loads((run_dir(root, "demo", "T-1") / "run.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert f["at"] == ended["ts"] != rec["recorded_at"]  # the time of the run, the record keeps its own
    assert f["workflow_version"] == "0.1.0"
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
    assert "demo/T-2" not in {t for c in clusters(repo) for t in c.get("threads", [])}


def test_ppd_ac8_the_fingerprint_differs_between_workflows(repo: Path) -> None:  # PPD-AC8, AC 5
    run_log(repo, "other", "T-1")
    catalog = Catalog(specs={"demo": two_step(), "other": named(two_step(), "other")})
    for thread in ("demo/T-1", "other/T-1"):
        code, _, err = cli(repo, None, "improve", "defect", thread, *FIELDS, catalog=catalog)
        assert code == 0, err
    (a,), (b,) = mine(repo, "T-1"), mine(repo, "T-1", "other")
    assert a["cause"] == b["cause"] and a["fingerprint"] != b["fingerprint"]


def test_ppd_ac13_a_record_on_a_childs_unit_is_a_finding_of_the_child(repo: Path, tmp_path: Path) -> None:
    # PPD-AC13, AC 5
    register_workflow(home_dir(), tmp_path / "pkgs", "kid", issue_repository="acme/kid")
    run_log(repo, "demo", "P-1", children={"setup": {"workflow": "kid", "workflow_version": "0.3.1+abc"}})
    catalog = Catalog(specs={"demo": parent_spec("demo", workflow="kid")})
    code, _, err = cli(repo, None, "improve", "defect", "demo/P-1", "--unit", "setup/work", "--criterion", "c-work",
                       "--kind", "stray_file", "--severity", "noted", "--decidable", "yes", catalog=catalog)
    assert code == 0, err
    (f,) = mine(repo, "P-1")  # kept in the parent's thread
    assert (f["thread"], f["workflow"], f["workflow_version"], f["unit"], f["child"], f["parent"],
            f["issue_repository"]) == ("demo/P-1", "kid", "0.3.1+abc", "work", "setup", "demo", "acme/kid")


def test_ppd_ac9_the_backlog_clusters_records_with_the_writers_apart(repo: Path) -> None:  # PPD-AC9, AC 6
    agent = ({"CLAUDE_CODE_CHILD_SESSION": "1"}, False)
    put(repo, "T-1", 1)  # a cluster with no record
    first = one(repo, thread="demo/T-1")
    (c,) = [c for c in clusters(repo) if c["cause"].startswith("defect:")]
    assert c["runs"] == 1 and c["writer"] == {"person": 1, "agent": 0}
    second = one(repo, thread="demo/T-2", signals=agent)
    third = one(repo, "--severity", "blocked_merge", thread="demo/T-2", signals=agent)
    found = clusters(repo)
    (c,) = [c for c in found if c["cause"].startswith("defect:")]
    assert c["runs"] == 2 and c["writer"] == {"person": 1, "agent": 2}
    assert all("writer" not in other for other in found if other is not c)
    code, text, err = cli(repo, None, "improve", "backlog", "demo")
    assert code == 0, err
    lines = [ln for ln in str(text).splitlines() if "judge_blocked" in ln or "defect:" in ln]
    assert len(lines) == 2
    for ln in lines:
        assert ("2 runs, person 1, agent 2" in ln) == ("defect:" in ln)
        assert ("agent" in ln) == ("defect:" in ln)
    for rec in (first, second, third):
        assert cli(repo, None, "improve", "defect-withdraw", rec["id"])[0] == 0
    assert [x for x in clusters(repo) if x["cause"].startswith("defect:")] == []


def test_ppd_ac9_analyse_accepts_the_cluster_of_a_defect_finding(repo: Path) -> None:  # PPD-AC9, AC 6
    import subprocess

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
    one(repo, thread="demo/T-1")  # its run ended two days ago, before the fix
    fingerprint = mine(repo, "T-1")[0]["fingerprint"]
    code, _, err = cli(repo, standin("claude", steps=[], judges=[]), "improve", "fix", fingerprint, "--commit", COMMIT)
    assert code == 0, err
    log(repo, "T-1", {"kind": "issue_filed", "fingerprint": fingerprint, "repo": "o/r",
                      "url": "https://github.com/o/r/issues/7"}, 3)

    def followed() -> dict[str, Any]:
        code, doc, err = cli(repo, None, "improve", "filed", "--json")
        assert code == 0, err
        (got,) = [r for r in doc["filed"] if r["fingerprint"] == fingerprint]
        return got  # type: ignore[no-any-return]

    one(repo, thread="demo/T-3")  # written after the fix about a run that ended before it
    assert followed()["state"] == "fix_recorded"
    ran(repo, "T-2", -2)  # a real run that ended after the fix: two days after `NOW`, which no suite overtakes
    seen = one(repo, thread="demo/T-2")
    got = followed()
    assert got["state"] == "seen_again_after_fix" and got["sightings_since"] == 1 and got["runs_since"] >= 1
    assert cli(repo, None, "improve", "defect-withdraw", seen["id"])[0] == 0  # a withdrawn record is no sighting
    got = followed()
    assert got["state"] == "fix_recorded" and got["sightings_since"] == 0
