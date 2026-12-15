"""A grader trial that lists an unscorable case is `not_comparable`, never `shown_better` (TCO-B1 to TCO-B3,
TCO-AC1, TCO-AC2)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.executors.standins import standin
from tempergraph.improve import calibration as cal
from tempergraph.improve import loop_report
from tempergraph.improve import proposals as prp
from tempergraph.improve import trials as trl
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.package.loader import load
from tempergraph.store.layout import state_root_path

from .test_cli import cli
from .test_grader_trial_case_set import BRIEF, STANCE, add_third_criterion, outcome_edit, put_case
from .test_proposal_case_isolation import RULE, session
from .test_proposal_literal_check import finding_for
from .test_proposals import CLUSTER, git, patch
from .test_proposals import pkg as pkg  # noqa: PLC0414  (a fixture, re-exported for pytest)
from .test_run import registry

MARK = "MARKER-LINE"
SECRET = "secretf"  # in the id of each case the patch leaves unscorable
ISSUE = "https://github.com/o/r/issues/5"


def judge_wins_every_pair(monkeypatch: pytest.MonkeyPatch) -> None:
    """The arm whose brief holds the marker judges as labelled, the other arm the opposite."""
    def score(spec: Any, gate: str, ex: Any, **_kw: Any) -> dict[str, Any]:
        marked = MARK in (spec.package_root / BRIEF).read_text()
        flip = {"MET": "UNMET", "UNMET": "MET"}
        rows = [{"case": u.case.case_id, "statuses": {c: (e if marked else flip[e]) for c, e in u.labels.items()}}
                for u in cal.usable(spec, gate)[0]]
        return {"results": rows, "usage": {"cost_usd": 0.0}}

    monkeypatch.setattr(cal, "score", score)


def cases(pkg: Path, lost: int = 2) -> None:
    """Eight cases the patch keeps scorable and `lost` cases labelled on the criterion the patch rewords."""
    add_third_criterion(pkg)
    for i in range(8):
        put_case(pkg, f"e{i}", "rn-extra")
    for i in range(lost):
        put_case(pkg, f"{SECRET}{i}", "rn-faithful")


def edits(pkg: Path) -> dict[str, str | None]:
    return {"outcome.json": outcome_edit(pkg, reword=True), BRIEF: STANCE + MARK + "\n"}


def propose_cli(repo: Path, pkg: Path, catalog: Catalog, tmp_path: Path, files: dict[str, str | None]) -> str:
    diff = tmp_path / "change.diff"
    diff.write_text(patch(pkg, files))
    code, doc, err = cli(repo, standin("claude"), "improve", "propose", "release-notes", finding_for(repo),
                         "--patch", str(diff), "--rule", RULE, "--json", catalog=catalog)
    assert code != 2 and doc["state"] == "drafted", (doc, err)
    return str(doc["proposal_id"])


def test_a_grader_trial_that_lists_a_case_is_not_comparable_whatever_its_pairs_show(
        repo: Path, pkg: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 1 (TCO-AC1, TCO-AC2): through `improve propose --patch`, `improve trial`, `improve open`
    from tempergraph.cli import improve as cli_improve

    cases(pkg)
    judge_wins_every_pair(monkeypatch)
    host = MemoryCodeHost()
    monkeypatch.setattr(cli_improve, "_host", lambda: host)
    root, spec = state_root_path(repo), load(pkg)
    catalog = Catalog(specs={"release-notes": spec})
    pid = propose_cli(repo, pkg, catalog, tmp_path, edits(pkg))

    code, text, err = cli(repo, standin("claude"), "improve", "trial", pid, catalog=catalog)
    assert code == 0, err
    assert "not_comparable (unscorable_cases)" in text and "8 wins" in text and "2 unscorable" in text
    code, doc, err = cli(repo, standin("claude"), "improve", "trial", pid, "--json", catalog=catalog)
    assert code == 0, err
    assert doc["decision"] == "not_comparable" and doc["reason"] == "unscorable_cases"
    assert doc["counts"] == {"wins": 8, "losses": 0, "ties": 0, "in_sample": 0} and len(doc["pairs"]) == 8
    assert doc["unscorable"]["count"] == 2
    assert prp.load_proposal(root, pid)["state"] == "not_comparable"

    code, _out, _err = cli(repo, standin("claude"), "improve", "open", pid, catalog=catalog)
    assert code == 2 and host.pulls == []

    # the listed cases are relabelled on a criterion the patch leaves alone: the same proposal is trialled again
    for i in range(2):
        put_case(pkg, f"{SECRET}{i}", "rn-extra")
    code, again, err = cli(repo, standin("claude"), "improve", "trial", pid, "--json", catalog=catalog)
    assert code == 0, err
    assert "unscorable" not in again and again["decision"] == "shown_better"
    assert again["counts"]["wins"] == 10 and again["trial_id"] != doc["trial_id"]


def test_a_trial_that_lists_no_case_keeps_its_decision(
        repo: Path, pkg: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 1 (TCO-AC1)
    from tempergraph.cli import improve as cli_improve

    cases(pkg, lost=0)
    for i in range(2):
        put_case(pkg, f"{SECRET}{i}", "rn-extra")
    judge_wins_every_pair(monkeypatch)
    monkeypatch.setattr(cli_improve, "_host", lambda: MemoryCodeHost())
    catalog = Catalog(specs={"release-notes": load(pkg)})
    pid = propose_cli(repo, pkg, catalog, tmp_path, {BRIEF: STANCE + MARK + "\n"})
    code, doc, err = cli(repo, standin("claude"), "improve", "trial", pid, "--json", catalog=catalog)
    assert code == 0, err
    assert doc["decision"] == "shown_better" and "unscorable" not in doc


def test_the_verdict_and_its_count_are_shown_where_a_verdict_shows_and_no_case_is(
        repo: Path, pkg: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 2 (TCO-AC2): `improve show`, the result text, the comment and the pull request body
    from tempergraph.cli import improve as cli_improve

    cases(pkg)
    judge_wins_every_pair(monkeypatch)
    monkeypatch.setattr(cli_improve, "_host", lambda: MemoryCodeHost())
    root, spec = state_root_path(repo), load(pkg)
    catalog = Catalog(specs={"release-notes": spec})
    rec = prp.record(root, spec, {**CLUSTER, "issues": [ISSUE]}, patch(pkg, edits(pkg)), author="person", rule=RULE)
    code, doc, err = cli(repo, standin("claude"), "improve", "trial", str(rec["proposal_id"]), "--json",
                         catalog=catalog)
    assert code == 0, err
    code, shown, err = cli(repo, standin("claude"), "improve", "show", doc["trial_id"], catalog=catalog)
    assert code == 0, err
    assert shown["decision"] == "not_comparable" and shown["reason"] == "unscorable_cases"
    assert shown["unscorable"]["count"] == 2
    code, text, err = cli(repo, standin("claude"), "improve", "show", str(rec["proposal_id"]), catalog=catalog)
    assert code == 0, err
    assert text["state"] == "not_comparable"

    host = MemoryCodeHost()
    trl.comment_result(root, doc, host, autonomy="file")
    body = prp.report_body(prp.load_proposal(root, str(rec["proposal_id"])), doc)
    for name, t in {"result": trl.result_text(doc), "comment": host.comments[0]["body"], "body": body}.items():
        assert "not_comparable (unscorable_cases)" in t, name
        assert "Unscorable cases: 2 (labels_stale 2)." in t, name
        assert SECRET not in t and "rn-faithful" not in t and "merged change" not in t, name


def test_the_loop_step_at_autonomy_trial_opens_no_pull_request_and_the_funnel_counts_it_apart(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 1 (TCO-AC2, PCI-AC19)
    from tempergraph.improve import autonomy

    cases(pkg)
    git(repo, "add", "-A")  # the proposer's session starts from what is committed
    git(repo, "commit", "-q", "-m", "cases")
    judge_wins_every_pair(monkeypatch)
    finding_for(repo)
    root, spec = state_root_path(repo), load(pkg)
    host = MemoryCodeHost()
    ticket = {"state_root": str(root), "workflow": "release-notes", "autonomy": "trial", "mode": "stable",
              "package_root": str(pkg), "executor": "claude", "fingerprints": ["workflow-retries_spent"]}
    out = autonomy.act(ticket, registry(session(pkg, edits(pkg))), host, repo / "loop.jsonl")
    assert out["trial"] is not None, (out, (repo / "loop.jsonl").read_text())
    assert out["pull_request"] is None and host.pulls == []
    done = trl.load_trial(root, str(out["trial"]))
    assert done["decision"] == "not_comparable" and done["reason"] == "unscorable_cases"
    assert prp.load_proposal(root, str(out["proposal"]))["state"] == "not_comparable"

    funnel = loop_report.workflow_figures(root, "release-notes", None)["funnel"]
    assert funnel["trials"] == 1 and funnel["shown_better"] == 0 and funnel["shown_better_unscorable"] == 0
    assert funnel["not_comparable"] == 1 and funnel["not_comparable_unscorable"] == 2
    line = loop_report.text(loop_report.report(root, ["release-notes"], None))
    assert "not comparable 1 (2 cases unscorable)" in line and "shown better 0" in line
    assert spec.name == "release-notes"
