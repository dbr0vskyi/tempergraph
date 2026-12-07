"""A run holds its python path and is reused only with the same one (CRE-B5, CRE-B6; CRE-AC4, CRE-AC5)."""

from __future__ import annotations

import json
import time
from pathlib import Path

from tempergraph.api import CheckResult, callable_ref
from tempergraph.contracts import Criterion, GateSpec
from tempergraph.run.check_worker import run_in_worker
from tempergraph.run.checks import CheckContext, _stored

CMD = "python show.py"


def make(repo: Path, tmp_path: Path, store: Path, tag: str = "x") -> CheckContext:
    for d in ("a", "b"):
        (repo / d).mkdir(exist_ok=True)
        (repo / d / ".keep").write_text("")
    (repo / "show.py").write_text("print('hi')\n")
    return CheckContext(unit="u", workdir=repo, request={}, out_dir=tmp_path / f"out-{tag}", allow=(CMD,),
                        reuse_store=store, deadline_at=time.monotonic() + 120)


def test_cre_ac5_reuse_needs_the_same_list_in_the_same_order(repo: Path, tmp_path: Path) -> None:
    # CRE-AC5
    store = tmp_path / "runs.jsonl"
    first = make(repo, tmp_path, store).run(CMD, reuse=True, python_path=["a"])
    assert first.finished and not first.reused
    again = make(repo, tmp_path, store, "2").run(CMD, reuse=True, python_path=["a"])
    assert again.reused and again.python_path == ["a"]
    for other in ([], ["a", "b"], ["b", "a"]):
        assert not make(repo, tmp_path, store, "3").run(CMD, reuse=True, python_path=other).reused, other


def test_cre_ac5_a_run_made_with_none_is_not_reused_with_a_list(repo: Path, tmp_path: Path) -> None:
    # CRE-AC5
    store = tmp_path / "runs.jsonl"
    assert not make(repo, tmp_path, store).run(CMD, reuse=True).reused
    assert make(repo, tmp_path, store, "2").run(CMD, reuse=True).reused
    assert not make(repo, tmp_path, store, "3").run(CMD, reuse=True, python_path=["a"]).reused


def test_cre_ac4_the_run_and_the_record_hold_the_list(repo: Path, tmp_path: Path) -> None:
    # CRE-AC4
    store = tmp_path / "runs.jsonl"
    ctx = make(repo, tmp_path, store)
    r1 = ctx.run(CMD, reuse=True, python_path=["a", "b"])
    r2 = ctx.run(CMD, reuse=True)
    r3 = ctx.run(CMD, reuse=True, python_path=["a", "b"])
    assert r3.reused
    assert [r.python_path for r in (r1, r2, r3)] == [["a", "b"], [], ["a", "b"]]
    assert [r.to_json()["python_path"] for r in ctx.runs] == [["a", "b"], [], ["a", "b"]]


def calls(ctx: object) -> CheckResult:
    ctx.run(CMD, python_path=["a", "b"])  # type: ignore[attr-defined]
    ctx.run(CMD)  # type: ignore[attr-defined]
    return CheckResult(result="PASS")


def test_cre_ac4_the_record_of_a_check_holds_the_lists(repo: Path, tmp_path: Path) -> None:
    # CRE-AC4
    gate = GateSpec(check=callable_ref(calls), check_timeout_s=60, criteria=(Criterion(text="x", id="c-file"),))
    res, _ = run_in_worker(gate, make(repo, tmp_path, tmp_path / "runs.jsonl"))
    assert [r["python_path"] for r in res.runs] == [["a", "b"], []]


def test_cre_ac4_a_stored_row_without_the_field_reads_as_none(tmp_path: Path) -> None:
    # CRE-AC4
    store = tmp_path / "runs.jsonl"
    store.write_text(json.dumps({"key": "k", "at_base": False, "run": {"argv": ["x"], "exit_code": 0}}) + "\n")
    got = _stored(store, "k")
    assert got is not None and got.python_path == []
