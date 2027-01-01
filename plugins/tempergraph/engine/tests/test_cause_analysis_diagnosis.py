"""Diagnosis of cause analyses (CAD): CAD-AC1, CAD-AC2, CAD-AC3 (AC 1, AC 2, AC 4). Scripted stand-in executors only."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.contracts import SessionResult
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import analysis
from tempergraph.improve import proposals as prp
from tempergraph.package.loader import load
from tempergraph.store.layout import state_root_path

from .fixtures.packages import minimal_package
from .test_cli import cli

TICK = "`" * 3
MARKER = "ZXQ-MARKER-7731"
GOOD: dict[str, Any] = {
    "cause": "The prompt never says to stop early.", "place": "prompts/a.md", "remedy_class": "prompt",
    "evidence": ["finding:fp1", "run:r1", "file:prompts/a.md:3"],
    "candidates": [{"files": ["prompts/a.md"], "change": "Add a stop rule.", "test": "Check the stop rule holds."}],
    "confidence": 0.8}


def _text(d: Any) -> str:
    return f"Some prose.\n{TICK}json\n{json.dumps(d)}\n{TICK}\n"


def _block(drop: str | None = None, **over: Any) -> str:
    d = {**GOOD, **over}
    if drop:
        del d[drop]
    return _text(d)


def _world(tmp_path: Path, name: str) -> tuple[Path, SimpleNamespace, str]:
    """A state root with three runs of workflow `name` whose findings share one cause, and a package folder."""
    base = tmp_path / name
    state, pkg = base / "state", base / "pkg"
    (pkg / "prompts").mkdir(parents=True)
    (pkg / "prompts" / "a.md").write_text("\n".join(f"line {i}" for i in range(1, 41)), encoding="utf-8")
    for i in (1, 2, 3):
        d = state / "runs" / name / f"r{i}"
        d.mkdir(parents=True)
        f = {"fingerprint": f"fp{i}", "thread": f"{name}/r{i}", "class": "fault", "side": "workflow", "workflow": name,
             "unit": "draft", "cause": "planted_cause", "at": f"2026-01-0{i}T00:00:00Z"}
        (d / "findings.json").write_text(json.dumps({"findings": [f]}), encoding="utf-8")
    spec = SimpleNamespace(name=name, version="1", package_root=pkg, default_executor="claude")
    return state, spec, prp.clusters(state, name)[0]["cluster_id"]


def _ex(*texts: Any) -> Any:
    return standin("claude", steps=[answer(t, cost=0.01) if isinstance(t, str) else t for t in texts])


def _run(tmp_path: Path, name: str, *texts: Any) -> tuple[dict[str, Any], Any]:
    state, spec, cid = _world(tmp_path, name)
    ex = _ex(*texts)
    return analysis.analyse(state, spec, cid, ex), ex


BAD_SUB = {"cause": "Another.", "place": "prompts/a.md", "remedy_class": "prompt", "share": 0, "evidence": ["run:r1"]}
CASES: list[tuple[str, str, str | None]] = [
    ("   \n", "no_reply_text", None),
    (f"Prose.\n{TICK}json\n{json.dumps(GOOD)}\n", "no_block", None),
    (f"{TICK}json\n[1, 2]\n{TICK}\n", "not_json", None),
    (f"{TICK}json\n{{not json\n{TICK}\n", "not_json", None),
    (_block(drop="evidence"), "keys", "evidence"),
    (_block(drop="cause"), "keys", "cause"),
    (_block(**{MARKER: 1}), "keys", None),
    (_block(confidence=7), "field_type", "confidence"),
    (_block(cause="  "), "field_type", "cause"),
    (_block(evidence="finding:fp1"), "field_type", "evidence"),
    (_block(candidates=[{"files": "x", "change": "c", "test": "t"}]), "field_type", "candidates"),
    (_block(candidates=[{"files": [], "change": "c", "test": "t", MARKER: 1}]), "field_type", "candidates"),
    (_block(sub_causes=[BAD_SUB]), "field_type", "sub_causes"),
    (_block(sub_causes=[{**BAD_SUB, "share": 40, "remedy_class": 5}]), "field_type", "sub_causes"),
    (_block(sub_causes=[{**BAD_SUB, "share": 40, "remedy_class": None}]), "field_type", "sub_causes"),
    (_block(place="environment", remedy_class="tools"), "pair", "remedy_class"),
    (_block(place="environment", remedy_class="tools", confidence=7), "field_type", "confidence"),
    (_block(drop="evidence", confidence=7, place="environment", remedy_class="tools"), "keys", "evidence"),
]


@pytest.mark.parametrize("name", ["alpha", "beta"])
def test_reasons_and_fields_cad_ac1(tmp_path: Path, name: str) -> None:
    """CAD-AC1 (AC 1, AC 2): the closed reason and field of every unreadable reply, the same for any workflow, and
    no word the reply chose in the record."""
    for text, reason, fld in CASES:
        rec, ex = _run(tmp_path / reason / str(fld or "none") / str(abs(hash(text))), name, text, text)
        assert rec["state"] == "refused" and rec["refusal"] == "unparsed", text
        assert (rec["reason"], rec["reason_field"]) == (reason, fld), text
        assert MARKER not in json.dumps(rec)
        assert all(MARKER not in c.request.prompt for c in ex.calls)
        for bad in ("Some prose", "never says to stop"):
            assert bad not in json.dumps(rec)


def test_record_holds_reason_and_no_text_cad_ac2(world: tuple[Path, Catalog, str]) -> None:
    """CAD-AC2 (AC 1, AC 2): first reply with no block, second lacking `confidence`; `improve show` prints the same
    three fields; a refusal of another kind holds none of them."""
    repo, catalog, cid = world
    first = f"{TICK}json\n{json.dumps({**GOOD, MARKER: 1})}\n"  # cut off, holds the marker
    second = _block(drop="confidence", **{MARKER: 2})
    code, rec, err = cli(repo, _ex(first, second), "improve", "analyse", "release-notes", cid, "--executor", "claude",
                         "--json", catalog=catalog)
    assert code == 0, err
    assert rec["refusal"] == "unparsed" and rec["reason"] == "keys" and rec["reason_field"] == "confidence"
    assert rec["second_session"] == "started" and rec["spend"]["sessions"] == 2
    assert MARKER not in json.dumps(rec)
    code, shown, err = cli(repo, None, "improve", "show", rec["analysis_id"], catalog=catalog)
    assert code == 0, err
    assert {k: shown[k] for k in ("reason", "reason_field", "second_session")} == {
        "reason": "keys", "reason_field": "confidence", "second_session": "started"}
    code, failed, err = cli(repo, _ex(SessionResult(ok=False, timed_out=True)), "improve", "analyse", "release-notes",
                            cid, "--executor", "claude", "--json", catalog=catalog)
    assert code == 0 and failed["refusal"] == "session_failed", err
    assert not {"reason", "reason_field", "second_session"} & set(failed)


@pytest.fixture
def world(repo: Path) -> tuple[Path, Catalog, str]:
    pkg = minimal_package(repo / "workflows")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "package"], cwd=repo, check=True, capture_output=True)
    root = state_root_path(repo)
    for i in (1, 2, 3):
        d = root / "runs" / "release-notes" / f"r{i}"
        d.mkdir(parents=True)
        f = {"fingerprint": f"fp{i}", "thread": f"release-notes/r{i}", "class": "fault", "side": "workflow",
             "workflow": "release-notes", "unit": "draft", "cause": "planted_cause", "at": f"2026-01-0{i}T00:00:00Z"}
        (d / "findings.json").write_text(json.dumps({"findings": [f]}), encoding="utf-8")
    spec = load(pkg)
    return repo, Catalog(specs={"release-notes": spec}), str(prp.clusters(root, "release-notes")[0]["cluster_id"])


def test_second_session_cad_ac3(tmp_path: Path) -> None:
    """CAD-AC3 (AC 4): `pair` starts no second session; `no_block` and `keys` are re-asked with a prompt that names
    the reason and field and none of the first reply's text; `field_type` then `pair` stops at two sessions."""
    pair = _block(place="environment", remedy_class="tools")
    rec, ex = _run(tmp_path / "p", "alpha", pair, _block())
    assert rec["refusal"] == "unparsed" and rec["reason"] == "pair" and rec["second_session"] == "skipped_repeats"
    assert rec["spend"]["sessions"] == 1 and len(ex.calls) == 1

    rec, ex = _run(tmp_path / "n", "alpha", f"Prose {MARKER}\n{TICK}json\n{{", _block())
    assert rec["state"] == "recorded" and rec["spend"]["sessions"] == 2 and len(ex.calls) == 2
    second = ex.calls[1].request.prompt
    assert "no_block" in second and MARKER not in second and "no_block" not in ex.calls[0].request.prompt

    rec, ex = _run(tmp_path / "k", "alpha", _block(drop="evidence", **{MARKER: 1}), _block())
    second = ex.calls[1].request.prompt
    assert "keys" in second and "evidence" in second and MARKER not in second and "Some prose" not in second

    rec, ex = _run(tmp_path / "f", "alpha", _block(confidence=7), pair, _block())
    assert (rec["reason"], rec["reason_field"], rec["second_session"]) == ("pair", "remedy_class", "started")
    assert rec["spend"]["sessions"] == 2 and len(ex.calls) == 2

    rec, ex = _run(tmp_path / "u", "alpha", "no block", "still no block")
    assert (rec["reason"], rec["second_session"]) == ("no_block", "started") and rec["spend"]["sessions"] == 2


def test_a_sub_cause_that_does_not_pair_is_left_out_not_refused_cad_ac7(tmp_path: Path) -> None:
    """CAD-AC7 (AC 1, AC 2): a sub-cause with a remedy class outside `CLASSES`, or inside it and not paired with its
    place, is recorded after one session and named by index, place class and remedy class; `field_type` stays."""
    outside = {**BAD_SUB, "share": 40, "remedy_class": "bogus", "evidence": ["run:r1"]}
    unpaired = {**BAD_SUB, "share": 40, "place": "environment", "remedy_class": "tools", "evidence": ["run:r1"]}
    kept = {**BAD_SUB, "share": 30, "evidence": ["run:r2"]}
    rec, ex = _run(tmp_path / "a", "alpha", _block(sub_causes=[kept, outside, unpaired]), _block())
    assert rec["state"] == "recorded" and rec["refusal"] is None, rec
    assert rec["spend"]["sessions"] == 1 and len(ex.calls) == 1
    assert [s["share"] for s in rec["sub_causes"]] == [30]
    assert rec["sub_causes_left_out"] == [{"index": 2, "place_class": "path", "remedy_class": None},
                                          {"index": 3, "place_class": "environment", "remedy_class": "tools"}]
    assert MARKER not in json.dumps(rec) and "Another." not in json.dumps(rec["sub_causes_left_out"])
    marked = {**BAD_SUB, "share": 40, "place": "environment", "remedy_class": MARKER, "evidence": ["run:r1"]}
    request_flow = {**BAD_SUB, "share": 20, "place": "request", "remedy_class": "flow", "evidence": ["run:r1"]}
    rec, ex = _run(tmp_path / "m", "alpha", _block(sub_causes=[kept, marked, request_flow]), _block())
    assert rec["state"] == "recorded" and rec["spend"]["sessions"] == 1, rec
    assert rec["sub_causes_left_out"] == [{"index": 2, "place_class": "environment", "remedy_class": None},
                                          {"index": 3, "place_class": "request", "remedy_class": "flow"}]
    assert MARKER not in json.dumps(rec)
    rec, ex = _run(tmp_path / "f", "alpha", _block(sub_causes=[unpaired, {**BAD_SUB, "share": 0}]), _block())
    assert rec["state"] == "recorded" and rec["spend"]["sessions"] == 2  # re-asked on field_type, then read


def test_improve_show_prints_the_sub_cause_left_out_cad_ac6(world: tuple[Path, Catalog, str]) -> None:
    """CAD-AC6 (AC 5): `improve analyse` records a reply whose second sub-cause has a file path as place and the remedy
    class `engine` after one session, and `improve show` prints that one entry; a reply whose sub-causes all pair
    leaves the list empty."""
    repo, catalog, cid = world
    cause = {**GOOD, "place": "prompts/draft.md", "evidence": ["finding:fp1", "run:r1", "file:prompts/draft.md:1"],
             "candidates": [{"files": ["prompts/draft.md"], "change": "Add a stop rule.", "test": "Check it."}]}
    sub = {**BAD_SUB, "place": "prompts/draft.md", "evidence": ["run:r1"]}
    mixed = {**cause, "sub_causes": [{**sub, "share": 30}, {**sub, "share": 40, "remedy_class": "engine"},
                                     {**sub, "share": 30}]}
    code, rec, err = cli(repo, _ex(_text(mixed)), "improve", "analyse", "release-notes", cid, "--executor", "claude",
                         "--json", catalog=catalog)
    assert code == 0 and rec["state"] == "recorded" and rec["spend"]["sessions"] == 1, err
    assert [s["share"] for s in rec["sub_causes"]] == [30, 30]
    entry = {"index": 2, "place_class": "path", "remedy_class": "engine"}
    assert rec["sub_causes_left_out"] == [entry]
    code, shown, err = cli(repo, None, "improve", "show", rec["analysis_id"], catalog=catalog)
    assert code == 0 and shown["sub_causes_left_out"] == [entry], err
    allpair = {**cause, "sub_causes": [{**sub, "share": 30}, {**sub, "share": 30}]}
    code, rec, err = cli(repo, _ex(_text(allpair)), "improve", "analyse", "release-notes", cid, "--executor", "claude",
                         "--json", catalog=catalog)
    assert code == 0 and rec["state"] == "recorded" and rec["sub_causes_left_out"] == [], err
    code, shown, err = cli(repo, None, "improve", "show", rec["analysis_id"], catalog=catalog)
    assert code == 0 and shown["sub_causes_left_out"] == [], err


def test_a_cause_pair_fault_with_an_unpaired_sub_cause_is_skipped_cad_ac6(tmp_path: Path) -> None:
    """CAD-AC6 (AC 5, AC 6): the cause's own pair fault is `pair` on `remedy_class`, skipped after one session, with
    no entry; a `field_type` fault with an unpaired sub-cause still starts a second session."""
    unpaired = {**BAD_SUB, "share": 40, "place": "environment", "remedy_class": "tools", "evidence": ["run:r1"]}
    rec, ex = _run(tmp_path / "p", "alpha", _block(place="environment", remedy_class="tools", sub_causes=[unpaired]),
                   _block())
    assert rec["state"] == "refused" and rec["refusal"] == "unparsed"
    assert (rec["reason"], rec["reason_field"], rec["second_session"]) == ("pair", "remedy_class", "skipped_repeats")
    assert rec["spend"]["sessions"] == 1 and len(ex.calls) == 1
    assert not rec.get("sub_causes_left_out")
    rec, ex = _run(tmp_path / "t", "alpha", _block(confidence=7, sub_causes=[unpaired]), _block())
    assert rec["state"] == "recorded" and rec["spend"]["sessions"] == 2 and len(ex.calls) == 2


def test_every_cad_criterion_is_carried_and_specs_fit_cad_ac1_to_ac5() -> None:
    """AC 7: each of CAD-AC1..7 is carried by a test of the tests folder, none skipped; three specs fit their budget."""
    import ast

    from .conftest import ENGINE_ROOT, REPO_ROOT

    carried: dict[int, list[str]] = {n: [] for n in range(1, 8)}
    for p in sorted((ENGINE_ROOT / "tests").glob("test_*.py")):
        src = p.read_text(encoding="utf-8")
        for node in ast.walk(ast.parse(src)):
            if not isinstance(node, ast.FunctionDef) or not node.name.startswith("test_"):
                continue
            if node.name == "test_every_cad_criterion_is_carried_and_specs_fit_cad_ac1_to_ac5":
                continue  # this test names the criteria, it does not carry them
            own = f"{node.name}\n{ast.get_docstring(node) or ''}"
            skipped = any("skip" in ast.unparse(d) for d in node.decorator_list)
            for n in carried:
                if re.search(rf"CAD-AC{n}\b|cad_ac{n}\b", own):
                    assert not skipped, f"{p.name}::{node.name} carries CAD-AC{n} and is skipped"
                    carried[n].append(node.name)
    for n, names in carried.items():
        assert names, f"CAD-AC{n} is carried by no test"
    specs = REPO_ROOT / "plugins/tempergraph/docs/specs"
    for name in ("cause-analysis-diagnosis", "cause-analysis", "proposer-brief"):
        body = (specs / f"{name}.spec.md").read_bytes()
        assert len(body.decode("utf-8").splitlines()) <= 400 and len(body) <= 30720, name
