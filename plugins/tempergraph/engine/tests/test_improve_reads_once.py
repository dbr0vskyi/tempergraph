"""`improve backlog` and one pass of the loop open each record file once and compute a workflow's clusters once
(IMD-AC13, IMD-AC14; task op1 AC 3, AC 10).

The fixture is three workflows of four threads, each thread with a `run.jsonl`, a `findings.json` of ten findings and a
`loop.jsonl`; eight clusters per workflow whose threads overlap. The expected clusters are written out from the
fixture's own numbers, never from the verb's output.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.cli.main import main
from tempergraph.executors.registry import Registry
from tempergraph.improve import proposals as prp
from tempergraph.improve.loop_reads import Reads
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import named, two_step
from .test_cli import PERSON, settings
from .test_loop_report_reads import CLUSTERS, Counter, _fp, _thread

WORKFLOWS = ("alpha", "beta", "demo")
THREADS = 4


def _build(root: Path) -> None:
    for w in WORKFLOWS:
        for i in range(THREADS):
            _thread(root, w, i)


def _expected(w: str) -> dict[str, dict[str, Any]]:
    """Each cluster of a workflow by id, from the fixture: four runs, one repeat session of $0.25 in each."""
    issues = {0: ["https://github.com/o/r/issues/1"], 1: ["https://github.com/o/r/issues/2"],
              2: ["https://github.com/o/r/issues/3"]}  # the comment of thread i is on issue i % 3 + 1; thread 0 filed 1, 2
    out = {}
    for k in range(CLUSTERS):
        cid = prp.cluster_key({"side": "workflow", "workflow": w, "unit": "draft", "cause": f"cause-{k}"})
        out[cid] = {"findings": [_fp(w, k)], "runs": THREADS, "repeat_cost_usd": 1.0, "score": 1.0,
                    "issues": issues.get(k, [])}
    return out


def _run(repo: Path, *argv: str) -> tuple[int, str, str]:
    import io

    out, err = io.StringIO(), io.StringIO()
    catalog = Catalog(specs={w: named(two_step(), w) for w in WORKFLOWS})
    code = main(list(argv), catalog=catalog, registry=Registry(), cwd=repo, out=out, err=err,
                run_settings=settings(), signals=PERSON)
    return code, out.getvalue(), err.getvalue()


def _once(seen: dict[str, int]) -> None:
    assert seen, "the wrap saw no record file"
    twice = {p: n for p, n in seen.items() if n > 1}
    assert not twice, f"opened more than once: {sorted(twice.items())[:3]}"


@pytest.mark.parametrize("argv", [("improve", "backlog", "--json"), ("improve", "backlog", "demo", "--json")])
def test_imd_ac13_backlog_opens_each_record_file_once(repo: Path, argv: tuple[str, ...]) -> None:  # IMD-AC13; AC 3
    root = state_root_path(repo)
    _build(root)
    with pytest.MonkeyPatch.context() as mp:
        counter = Counter(root, mp)
        code, out, err = _run(repo, *argv)
    assert code == 0, err
    _once(counter.seen)
    listed = json.loads(out)["clusters"]
    wanted = [w for w in WORKFLOWS if len(argv) == 3 or w == "demo"]
    assert len(listed) == CLUSTERS * len(wanted)
    for w in wanted:
        mine = {c["cluster_id"]: c for c in listed if c["workflow"] == w}
        expected = _expected(w)
        assert set(mine) == set(expected)
        for cid, want in expected.items():
            for key, value in want.items():
                assert mine[cid][key] == value, (w, cid, key)


def test_imd_ac14_a_pass_opens_each_file_once_and_computes_clusters_once(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # IMD-AC14; AC 3, AC 10
    from tempergraph.improve import autonomy, proposer_brief

    root = state_root_path(repo)
    _build(root)
    computed: list[str] = []
    real = prp._findings

    def counted(r: Path, workflow: str, reads: Any = None) -> Any:
        computed.append(workflow)
        return real(r, workflow, reads)

    monkeypatch.setattr(prp, "_findings", counted)
    counter = Counter(root, monkeypatch)
    reads = Reads(root)
    firsts = {}
    for w in ("alpha", "beta"):
        want = _expected(w)
        fps = {_fp(w, 0)}
        for _ in range(3):  # the proposing step asks again and again
            cl, _passed, seen = autonomy.pick(root, w, fps, None, set(), reads=reads)
            assert seen and cl is not None
        firsts[w] = cl
        for _ in range(2):  # the brief and the cluster lookups of the same pass
            rec = proposer_brief.newest_record(root, w, cl, reads=reads)
            assert rec is None
            assert prp.cluster(root, w, cl["cluster_id"], reads=reads)["cluster_id"] == cl["cluster_id"]
        got = {c["cluster_id"]: c for c in prp.clusters(root, w, reads=reads)}
        assert set(got) == set(want)
        assert all(got[cid]["score"] == v["score"] and got[cid]["findings"] == v["findings"] for cid, v in want.items())
    _once(counter.seen)
    assert sorted(computed) == ["alpha", "beta"]  # each workflow once, the other not at all

    # a second pass opens a file once as well: a holder lives for one pass
    counter.seen.clear()
    pass_two = Reads(root)
    autonomy.pick(root, "alpha", {_fp("alpha", 0)}, None, set(), reads=pass_two)
    autonomy.pick(root, "alpha", {_fp("alpha", 0)}, None, set(), reads=pass_two)
    _once(counter.seen)
    assert computed.count("alpha") == 2


def test_imd_b38_a_kept_list_answers_no_ask_with_a_time_and_a_memo_serves_a_holder(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # IMD-AC14
    from datetime import UTC, datetime, timedelta

    root = state_root_path(repo)
    _build(root)
    reads = Reads(root)
    first = prp.clusters(root, "alpha", reads=reads)
    assert prp.clusters(root, "alpha", reads=reads) is first  # kept for the holder
    later = datetime.now(UTC) + timedelta(days=400)  # past the window: nothing of the cost is inside it
    assert prp.clusters(root, "alpha", later, reads=reads) is not first
    assert reads.kept_clusters("alpha") is first
    computed: list[int] = []
    real = prp._clusters
    monkeypatch.setattr(prp, "_clusters", lambda *a, **k: (computed.append(1), real(*a, **k))[1])
    with prp.memo_clusters():  # the preview's memo and a holder together: computed once
        a = prp.clusters(root, "alpha", reads=Reads(root))
        assert prp.clusters(root, "alpha") == a
        assert prp.clusters(root, "alpha", reads=Reads(root)) == a
        a[0]['score'] = -1.0  # a change by a reader does not reach the next one
        assert prp.clusters(root, "alpha", reads=Reads(root))[0]['score'] != -1.0
    assert len(computed) == 1
