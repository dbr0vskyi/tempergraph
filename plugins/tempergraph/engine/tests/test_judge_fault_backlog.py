"""A cluster of repeated blocks shows the sums of their facts in `improve backlog` (JFF-AC5).

The findings come from two real runs with stand-in executors; no model is called and no code host is read."""

from __future__ import annotations

import dataclasses
from pathlib import Path

from tempergraph.catalog import Catalog
from tempergraph.executors.standins import standin
from tempergraph.run.runner import resume

from .test_cli import cli
from .test_repeated_block_pause import review_spec, rv
from .test_run import DRAFT, NO_SLEEP, REVIEW, go, judge, registry


def test_jff_ac5_a_cluster_holds_the_sums_of_its_findings_facts_and_another_cause_holds_none(repo: Path) -> None:
    """AC 6, JFF-AC5: two runs pause for a repeated block and one is answered; the cluster sums both findings' counts,
    and a cluster of another cause holds no `repeat_facts`."""
    for task in ("T-1", "T-2"):
        ex = standin("claude", steps=[DRAFT, REVIEW] * 2,
                     judges=[judge(), judge(rv("UNMET", "MET"))] * 2)
        out = go(repo, ex, review_spec(), task=task)
        assert out.payload["reason"] == "block_repeat", out.message
    resume(review_spec(), "T-2", repo, registry(ex), decision="stop",
           settings=dataclasses.replace(NO_SLEEP, operator_reason="plan"))
    code, doc, err = cli(repo, None, "improve", "backlog", "demo", "--json", catalog=Catalog(specs={"demo": review_spec()}))
    assert code == 0, err
    got = {c["cause"]: c for c in doc["clusters"]}
    assert got["judge_repeated_block:c1"]["repeat_facts"] == {
        "text": {"same": 2}, "files": {"not recorded": 2}, "answers": {"not answered": 1, "plan": 1}}
    others = [c for cause, c in got.items() if cause != "judge_repeated_block:c1"]
    assert others and all("repeat_facts" not in c for c in others)
