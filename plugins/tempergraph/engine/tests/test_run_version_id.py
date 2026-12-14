"""The workflow version id a run records carries the content digest (VER-B15); readers that group by version accept
the plain form of rows written before (issue #526)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.package.inventory import same_version
from tempergraph.run import runner
from tempergraph.store.layout import state_root_path

from .test_pr_run_files import MET, MET2, REVIEW, go, judge, records, with_outcome_spec, writes_and_commits

ID = "0.1.0+aa2fa1bddfdf"


def test_a_run_records_the_version_with_its_digest(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner, "_content_version", lambda spec: ID)
    ex = standin("claude", steps=[writes_and_commits(tool=True), REVIEW],
                 judges=[judge(MET2), judge(MET), judge(MET, sid="o")])
    out = go(repo, ex, spec=with_outcome_spec(), task="V-1")
    assert out.exit_code is ExitCode.FINISHED, out.message
    started = next(r for r in records(repo, "V-1") if r["kind"] == "run_started")
    ledger = [json.loads(ln) for ln in (state_root_path(repo) / "ledger.jsonl").read_text().splitlines() if ln.strip()]
    (seg,) = [r for r in ledger if r.get("kind") == "run_segment"]
    assert started["workflow_version"] == ID and seg["workflow_version"] == ID


def test_the_plain_form_still_matches_its_id() -> None:
    assert same_version("0.1.0", ID) and same_version(ID, "0.1.0") and same_version(ID, ID)
    assert not same_version("0.1.0+aaaaaaaaaaaa", ID)
    assert not same_version("0.2.0", ID) and not same_version(None, ID)


def test_the_lens_and_digest_readers_accept_both_forms(tmp_path: Path) -> None:
    from tempergraph.improve.lenses import _final_rows

    rows = [{"kind": "run_segment", "workflow": "w", "workflow_version": v, "exit_code": 0} for v in ("0.1.0", ID, "0.2.0")]
    (tmp_path / "ledger.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    assert len(_final_rows(tmp_path, "w", ID)) == 2
