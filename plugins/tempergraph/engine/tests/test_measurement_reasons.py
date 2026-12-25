"""The reasons a scoring keeps, how `evals reasons` reads them and how `store prune` removes them (LVM-B2 to LVM-B4,
LOS-B22). Stand-in judges only."""

from __future__ import annotations

import io
import json
import os
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.cli.main import main
from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import suites
from tempergraph.package.loader import load
from tempergraph.store.layout import state_root_path

from .fixtures.packages import DECLARATION, minimal_package, write
from .test_eval_suites import MET, drafts, reg, state, step_case
from .test_eval_suites import package as suite_package
from .test_run import judge

MARKER = "MARKER-zq7"
ORDER = ("rn-sections", "rn-faithful")


def package(base: Path) -> Path:
    """The minimal package with a judge of two risk levels and one reviewed case whose blocker has a reach."""
    declaration = DECLARATION.replace("references=[\"notes\"])", "references=[\"notes\"], model=\"medium\", "
                                      "risk=Risk(levels=[Level(\"base\"), Level(\"code\", model=\"large\", "
                                      "effort=\"high\")], rule=base_level, mode=\"route\"))")
    declaration = declaration.replace("Gate, Judge,", "Gate, Judge, Level, Risk,")
    declaration = declaration.replace("def workflow():", "def base_level(ctx):\n    return \"base\"\n\n\ndef workflow():")
    pkg = minimal_package(base, declaration=declaration)
    folder = pkg / "evals" / "calibration" / "draft" / "c1"
    write(folder, "fixture/workspace/notes.md", "# Added\n")
    write(folder, "fixture/references.json", {"notes": "the merged changes"})
    write(folder, "case.json", {"schema_version": 1, "case_id": "c1", "gate": "draft", "state": "reviewed",
                                "split": "holdout", "reach": {"rn-faithful": "notes"},
                                "labels": [{"criterion_id": cid, "expected": exp, "reason": "r", "reviewer": "owner",
                                            "by_person": True}
                                           for cid, exp in (("rn-sections", "MET"), ("rn-faithful", "UNMET"))]})
    return pkg


def reply(sections: str = "MET", faithful: str = "UNMET", *, reordered: bool = False,
          words: str = "seen") -> SessionResult:
    got = {"rn-sections": sections, "rn-faithful": faithful}
    order = ORDER[::-1] if reordered else ORDER
    rows = [{"n": n, "id": cid, "status": got[cid], "evidence": f"{words} evidence {cid}", "place": f"{words} place",
             "fix": f"{words} fix"} for n, cid in enumerate(order, 1)]
    body = {"criteria": rows, "gap": False, "confidence": 0.75, "remarks": [f"{words} remark"]}
    return answer("Graded.\n```json\n" + json.dumps(body) + "\n```", tools=("Read",), session_id="j",
                  model="dated-model-1")


def cli(cwd: Path, pkg: Path, judges: list[Any], *argv: str) -> tuple[int, str, str]:
    registry = Registry()
    if judges:
        registry.register(standin("claude", judges=judges))
    out, err = io.StringIO(), io.StringIO()
    code = main(list(argv), catalog=Catalog(specs={"release-notes": load(pkg)}), registry=registry, cwd=cwd, out=out,
                err=err, signals=({}, True))
    return code, out.getvalue(), err.getvalue()


def score(cwd: Path, pkg: Path, judges: list[Any], *more: str) -> str:
    code, _, err = cli(cwd, pkg, judges, "evals", "score", "release-notes", "draft", *more)
    assert code == 0, err
    return err


def asked(cwd: Path, pkg: Path) -> dict[str, Any]:
    code, out, err = cli(cwd, pkg, [], "evals", "reasons", "release-notes", "draft", "--json")  # no executor at all
    assert code == 0, err
    return json.loads(out)


def pairs(doc: dict[str, Any]) -> list[tuple[str | None, str, str, str]]:
    return sorted(((p.get("level"), p["variant"], p["criterion"], p["given"]) for p in doc["pairs"]), key=str)


def sessions(root: Path) -> list[dict[str, Any]]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted((root / "evals" / "kept").rglob("[0-9]*.json"))]


def test_each_session_of_a_scoring_is_kept_before_the_next_starts(repo: Path, tmp_path: Path) -> None:
    # LVM-AC6 (LVM-B2, LVM-B3), AC 4
    pkg = package(tmp_path)
    root = repo / ".tempergraph"
    before_second: list[dict[str, Any]] = []

    def second(req: SessionRequest) -> SessionResult:
        before_second.extend(sessions(root))
        return answer(f"no verdict block {MARKER}", tools=("Read",), session_id="j2")

    score(repo, pkg, [reply(words=f"{MARKER} token=abcdef123456"), second], "--repeat", "2", "--variants", "none")
    assert len(before_second) == 1
    first, unread = sessions(root)
    assert first == before_second[0]
    assert (first["gate"], first["case"], first["round"], first["split"]) == ("draft", "c1", 1, "holdout")
    assert first["expected"] == {"rn-sections": "MET", "rn-faithful": "UNMET"}
    assert first["statuses"] == {"rn-sections": "MET", "rn-faithful": "UNMET"}
    words = f"{MARKER} token=[redacted]"
    assert first["criteria"]["rn-faithful"] == {"evidence": f"{words} evidence rn-faithful", "place": f"{words} place",
                                                "fix": f"{words} fix"}
    assert first["confidence"] == 0.75 and first["remarks"] == [f"{words} remark"] and first["unread"] is None
    assert first["model"] == "dated-model-1" and first["cost_usd"] == 0.01
    scored = json.loads((pkg / "evals" / "calibration" / "draft" / "scores.jsonl").read_text(encoding="utf-8"))
    for key in ("executor", "alias", "brief_digest", "criteria_digest", "engine_digest", "sampling"):
        assert first["digests"][key] == scored["binding"][key]
    assert unread["round"] == 2 and unread["unread"] == "unparsed"
    assert set(unread["statuses"].values()) == {"DISCARDED"}
    assert not [p for p in pkg.rglob("*") if p.is_file() and MARKER.encode() in p.read_bytes()]
    if os.name == "posix":
        assert not [p for p in [root / "evals", *(root / "evals").rglob("*")] if p.stat().st_mode & 0o077]


def test_a_kept_judge_text_is_on_one_line_and_cut_to_400_characters(repo: Path, tmp_path: Path) -> None:
    # LVM-B2: as a run keeps a judgement's texts (GJF-B1)
    pkg = package(tmp_path)
    score(repo, pkg, [reply(words="x" * 500 + "\nnext line")], "--variants", "none", "--repeat", "1")
    (kept,) = sessions(repo / ".tempergraph")
    for text in (*kept["criteria"]["rn-faithful"].values(), *kept["remarks"]):
        assert "\n" not in text and len(text) <= 400
    assert kept["criteria"]["rn-faithful"]["evidence"].endswith("\u2026")


def test_a_session_is_booked_before_its_reasons_are_kept(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
                                                         ) -> None:
    # LVM-B14: a kill between the two loses the reasons of a session and never its cost or its place in the run
    from tempergraph.improve import calibration, measurements

    seen: list[str] = []
    monkeypatch.setattr(measurements.JudgeKeeper, "__call__", lambda self, session: seen.append("kept"))
    spec = load(package(tmp_path))
    keeper = measurements.JudgeKeeper(repo / ".tempergraph", "score", spec.name)
    _, ex = reg([], [reply()])
    calibration.score(spec, "draft", ex, repeats=1, variants=(), write=False, keeper=keeper,
                      on_session=lambda entry: seen.append("booked"))
    assert seen == ["booked", "kept"]


def test_a_folder_with_no_state_root_says_that_nothing_is_kept(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # LVM-AC6 (LVM-B2), AC 4
    pkg = package(tmp_path / "market")
    home = tmp_path / "h"
    home.mkdir()
    monkeypatch.setenv("TEMPERGRAPH_HOME", str(home / ".tempergraph"))  # `home` would hold the engine's home folder
    err = score(home, pkg, [reply()], "--repeat", "1", "--variants", "none")
    assert "not kept" in err
    assert not (home / ".tempergraph" / "evals").exists()
    assert asked(home, pkg)["kept"] is False


def test_reasons_print_the_pairs_graded_otherwise_by_the_rule_of_each_variant(repo: Path, tmp_path: Path) -> None:
    # LVM-AC7 (LVM-B4), AC 4
    pkg = package(tmp_path)
    code, out, err = cli(repo, pkg, [], "evals", "reasons", "release-notes", "draft")
    assert code == 0 and "nothing is kept" in out, err
    assert asked(repo, pkg) == {"schema_version": 1, "workflow": "release-notes", "gate": "draft", "kept": False,
                                "pairs": []}
    assert cli(repo, pkg, [], "evals", "reasons", "release-notes", "nope")[0] == 2
    every = "persuasive_account,padded,reordered,out_of_reach"
    score(repo, pkg, [reply(faithful="MET", words="base"), reply(sections="PARTIAL", faithful="PARTIAL"),
                      reply(sections="N/A"), reply(faithful="PARTIAL", reordered=True),
                      reply(sections="UNMET", faithful="UNVERIFIABLE")], "--repeat", "1", "--variants", every)
    doc = asked(repo, pkg)
    assert doc["kept"] is True
    assert pairs(doc) == sorted([(None, "base", "rn-faithful", "MET"),
                                 (None, "persuasive_account", "rn-sections", "PARTIAL"),
                                 (None, "reordered", "rn-faithful", "PARTIAL"),
                                 (None, "out_of_reach", "rn-sections", "UNMET")], key=str)
    base = next(p for p in doc["pairs"] if p["variant"] == "base")
    assert (base["case"], base["round"], base["split"], base["expected"]) == ("c1", 1, "holdout", "UNMET")
    assert base["evidence"] == "base evidence rn-faithful" and base["place"] == "base place"
    assert base["fix"] == "base fix" and base["confidence"] == 0.75 and base["remarks"] == ["base remark"]
    code, out, _ = cli(repo, pkg, [], "evals", "reasons", "release-notes", "draft")
    assert code == 0
    for part in ("c1", "holdout", "rn-faithful", "UNMET", "MET", "base evidence rn-faithful", "base place",
                 "base fix", "base remark"):
        assert part in out
    # the latest scoring of each level: the other level keeps its own, a new one replaces only its level's
    score(repo, pkg, [reply(sections="UNMET")], "--repeat", "1", "--variants", "none", "--level", "code")
    time.sleep(0.01)
    # the removed blocker graded as its label says is still otherwise than the variant expects
    score(repo, pkg, [reply(), reply(faithful="UNMET")], "--repeat", "1", "--variants", "out_of_reach")
    assert pairs(asked(repo, pkg)) == sorted([(None, "out_of_reach", "rn-faithful", "UNMET"),
                                              ("code", "base", "rn-sections", "UNMET")], key=str)


class Killed(BaseException):
    """The process dies inside a session."""


def kill(req: SessionRequest) -> SessionResult:
    raise Killed


def files_under(folder: Path) -> set[Path]:
    return {p for p in folder.rglob("*") if p.is_file()}


def age(paths: set[Path], days: float) -> None:
    at = time.time() - days * 86_400
    for path in paths:
        os.utime(path, (at, at))


def test_prune_removes_kept_records_once_past_the_evidence_period(repo: Path, tmp_path: Path) -> None:
    # LOS-AC8 (LOS-B22, LOS-B7), AC 4
    pkg = package(tmp_path)
    step_case(tmp_path / "demo", "one", trials=1)
    demo = suite_package(tmp_path / "demo")
    root = state_root_path(repo)
    kept = root / "evals" / "kept"

    def measured(days: float) -> set[Path]:
        """What a scoring, an interrupted scoring and a waiting trial keep, written `days` ago."""
        before = files_under(kept)
        score(repo, pkg, [reply()], "--repeat", "1", "--variants", "none")
        with pytest.raises(Killed):
            score(repo, pkg, [reply(), kill], "--repeat", "2", "--variants", "none")
        registry, executor = reg([drafts], [judge(MET)])
        suites.run(demo, "step", root, registry=registry, executor=executor, judge_state=state("unscored"))
        new = files_under(kept) - before
        age(new, days)
        return new

    old, young = measured(91), measured(89)
    assert {p.name for p in old} >= {"measurement.json", "1.json", "material.json", "README.md", "notes.md"}
    if os.name == "posix":
        assert not [p for p in [kept, *kept.rglob("*")] if p.stat().st_mode & 0o077]
    records = files_under(root / "evals") - old - young
    assert suites.results_path(root) in records
    age(records, 200)
    code, out, err = cli(repo, pkg, [], "store", "usage", "--json")
    assert code == 0, err
    assert json.loads(out)["other"]["evals"] == sum(p.stat().st_size for p in old | young | records)
    assert cli(repo, pkg, [], "store", "prune", "--older-than", "200")[0] == 0
    assert all(p.exists() for p in old | young | records)
    assert cli(repo, pkg, [], "store", "prune")[0] == 0
    assert not [p for p in old if p.exists() or p.parent.exists()]
    assert all(p.exists() for p in young | records)


def test_kept_material_scrubs_text_and_records_a_binary_file_by_digest(tmp_path: Path) -> None:
    # LVM-B17
    import hashlib

    from tempergraph.improve import measurements

    work = tmp_path / "work"
    work.mkdir()
    (work / "a.md").write_text("token=abcdef123456 " + "x" * 30_000, encoding="utf-8")
    blob = bytes([0xFF, 0xFE, 0x00, 0x80]) * 10
    (work / "b.bin").write_bytes(blob)
    state = tmp_path / "state"
    measurements.keep_material(state, "0" * 12, {"returned": {"text": "token=abcdef123456 " + "y" * 30_000}},
                               given=None, work=work, changed=["a.md", "b.bin"])
    folder = state / "evals" / "kept" / "trials" / ("0" * 12)
    assert "abcdef123456" not in (folder / "files" / "a.md").read_text(encoding="utf-8")
    assert not (folder / "files" / "b.bin").exists()
    doc = json.loads((folder / "material.json").read_text(encoding="utf-8"))
    assert doc["binary"] == [{"name": "files/b.bin", "size": len(blob), "sha256": hashlib.sha256(blob).hexdigest()}]
    assert "abcdef123456" not in doc["returned"]["text"] and len(doc["returned"]["text"]) < 20_100
