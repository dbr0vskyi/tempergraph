"""PCI-AC5, PCI-AC6: the cause analysis's session is given a copy of the package without `evals/`."""

from __future__ import annotations

import json
import shutil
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
from tempergraph.improve.proposer_brief import CAUSE_FILE, cause_offer
from tempergraph.package.loader import load
from tempergraph.store.layout import state_root_path

from .fixtures.packages import minimal_package
from .test_cli import cli

MARKER = "MARKER-7f3a-holdout-case-text"
PKG_NAME = "calibrated-flow"


def _world(tmp_path: Path) -> tuple[Path, SimpleNamespace, str]:
    state = tmp_path / "state"
    pkg = tmp_path / PKG_NAME
    (pkg / "prompts").mkdir(parents=True)
    (pkg / "prompts" / "a.md").write_text("\n".join(f"line {i}" for i in range(1, 41)), encoding="utf-8")
    for sid in ("good", "bad"):
        folder = pkg / "evals" / "calibration" / "draft" / sid
        folder.mkdir(parents=True)
        (folder / "case.json").write_text(json.dumps(
            {"schema_version": 1, "case_id": sid, "gate": "draft", "labels": [], "provenance": "synthetic",
             "state": "reviewed", "split": "holdout", "note": MARKER}), encoding="utf-8")
    for i in (1, 2, 3):
        d = state / "runs" / PKG_NAME / f"r{i}"
        d.mkdir(parents=True)
        f = {"fingerprint": f"fp{i}", "thread": f"{PKG_NAME}/r{i}", "class": "fault", "side": "workflow",
             "workflow": PKG_NAME, "unit": "draft", "cause": "planted_cause", "at": f"2026-01-0{i}T00:00:00Z"}
        (d / "findings.json").write_text(json.dumps({"findings": [f]}), encoding="utf-8")
    spec = SimpleNamespace(name=PKG_NAME, version="1", package_root=pkg, default_executor="claude")
    return state, spec, prp.clusters(state, PKG_NAME)[0]["cluster_id"]


def _evals(pkg: Path) -> dict[str, bytes]:
    return {str(p.relative_to(pkg)): p.read_bytes() for p in sorted((pkg / "evals").rglob("*")) if p.is_file()}


def _splits(pkg: Path) -> set[str]:
    return {json.loads(p.read_text()).get("split") for p in (pkg / "evals").rglob("case.json")}


def _reply(cause: str) -> str:
    body = {"cause": cause, "place": "prompts/a.md", "remedy_class": "prompt",
            "evidence": ["finding:fp1", "run:r1", "file:prompts/a.md:3"],
            "candidates": [{"files": ["prompts/a.md"], "change": "Add a stop rule.", "test": "Check it holds."}],
            "confidence": 0.8}
    return "```json\n" + json.dumps(body) + "\n```"


class Reader:
    """A stand-in session that lists and opens every file of its folder and reads the live evals meanwhile."""

    def __init__(self, live: Path, act: Any = None, echo: bool = True) -> None:
        self.live, self.act, self.echo = live, act, echo
        self.listed: list[str] = []
        self.workdirs: list[Path] = []
        self.live_seen: dict[str, bytes] = {}

    def __call__(self, req: Any) -> SessionResult:
        wd = Path(req.workdir)
        self.workdirs.append(wd)
        opened = []
        for p in sorted(wd.rglob("*")):
            self.listed.append(str(p.relative_to(wd)))
            if p.is_file():
                opened.append(p.read_text(encoding="utf-8", errors="replace"))
        self.live_seen = _evals(self.live)  # a second reader sees the live evals while the session runs
        if self.act is not None:
            self.act(req)
        return answer(_reply("It opened " + (" ".join(opened) if self.echo else f"{len(opened)} files")), cost=0.01)


def _run(state: Path, spec: Any, cid: str, step: Any) -> dict[str, Any]:
    return analysis.analyse(state, spec, cid, standin("claude", steps=[step]))


def test_improve_analyse_verb_gives_its_session_no_case_ac1(repo: Path) -> None:
    """AC 1 through the verb: `improve analyse` runs a session that finds no file of `evals/`."""
    pkg = minimal_package(repo / "workflows", name=PKG_NAME)
    (pkg / "prompts" / "a.md").write_text("\n".join(f"line {i}" for i in range(1, 41)), encoding="utf-8")
    for sid in ("good", "bad"):
        folder = pkg / "evals" / "calibration" / "draft" / sid
        folder.mkdir(parents=True)
        (folder / "case.json").write_text(json.dumps(
            {"schema_version": 1, "case_id": sid, "gate": "draft", "labels": [], "provenance": "synthetic",
             "state": "reviewed", "split": "holdout", "note": MARKER}), encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "package"], cwd=repo, check=True, capture_output=True)
    root = state_root_path(repo)
    for i in (1, 2, 3):
        d = root / "runs" / PKG_NAME / f"r{i}"
        d.mkdir(parents=True)
        f = {"fingerprint": f"fp{i}", "thread": f"{PKG_NAME}/r{i}", "class": "fault", "side": "workflow",
             "workflow": PKG_NAME, "unit": "draft", "cause": "planted_cause", "at": f"2026-01-0{i}T00:00:00Z"}
        (d / "findings.json").write_text(json.dumps({"findings": [f]}), encoding="utf-8")
    cid = str(prp.clusters(root, PKG_NAME)[0]["cluster_id"])
    before = _evals(pkg)
    reader = Reader(pkg, echo=False)
    code, doc, err = cli(repo, standin("claude", steps=[reader]), "improve", "analyse", PKG_NAME, cid,
                         "--executor", "claude", "--json", catalog=Catalog(specs={PKG_NAME: load(pkg)}))
    assert code == 0 and doc["state"] == "recorded", (err, doc.get("refusal"))
    assert reader.listed and not any(x.split("/")[0] == "evals" for x in reader.listed)
    assert reader.live_seen == before and Path(reader.workdirs[0]) != pkg
    assert MARKER not in json.dumps(doc)
    assert _splits(pkg) == {"holdout"} and _evals(pkg) == before


def test_session_finds_no_case_and_record_holds_no_marker_pci_ac5(tmp_path: Path) -> None:  # AC 1
    state, spec, cid = _world(tmp_path)
    pkg = spec.package_root
    before = _evals(pkg)
    reader = Reader(pkg)
    rec = _run(state, spec, cid, reader)
    assert rec["state"] == "recorded", rec
    assert reader.listed and not any(x.split("/")[0] == "evals" for x in reader.listed)
    assert "prompts/a.md" in reader.listed
    assert Path(reader.workdirs[0]) != pkg
    assert reader.live_seen == before and any(MARKER.encode() in v for v in before.values())
    assert MARKER not in json.dumps(rec)
    offer = cause_offer(state, PKG_NAME, prp.cluster(state, PKG_NAME, cid), tmp_path / "cause")
    assert offer.folder is not None
    assert MARKER not in (offer.folder / CAUSE_FILE).read_text(encoding="utf-8")
    assert _splits(pkg) == {"holdout"}
    assert _evals(pkg) == before


def test_live_evals_unchanged_after_failure_and_changed_package_pci_ac6(tmp_path: Path) -> None:  # AC 1
    state, spec, cid = _world(tmp_path)
    pkg = spec.package_root
    before = _evals(pkg)
    first = (pkg / "prompts" / "a.md").read_text(encoding="utf-8")

    def boom(req: Any) -> SessionResult:
        raise RuntimeError("session died")

    rec = _run(state, spec, cid, boom)
    assert rec["refusal"] == "session_failed" and _evals(pkg) == before

    def rewrite(req: Any) -> None:
        (Path(req.workdir) / "prompts" / "a.md").write_text("changed", encoding="utf-8")

    reader = Reader(pkg, act=rewrite)
    rec = _run(state, spec, cid, reader)
    assert rec["state"] == "refused" and rec["refusal"] == "changed_package"
    assert _evals(pkg) == before and _splits(pkg) == {"holdout"}
    assert (pkg / "prompts" / "a.md").read_text(encoding="utf-8") == first


def test_a_folder_that_cannot_be_made_ends_session_failed_with_no_session_pci_ac5(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    state, spec, cid = _world(tmp_path)
    pkg = spec.package_root
    real = shutil.copyfile

    def failing(src: Any, dst: Any, *a: Any, **kw: Any) -> Any:
        if Path(src).is_relative_to(pkg):
            raise OSError("no space")
        return real(src, dst, *a, **kw)

    monkeypatch.setattr(shutil, "copyfile", failing)
    ex = standin("claude", steps=[answer(_reply("x"), cost=0.01)])
    rec = analysis.analyse(state, spec, cid, ex)
    assert rec["state"] == "refused" and rec["refusal"] == "session_failed"
    assert ex.calls == []
    assert _evals(pkg) and (pkg / "evals").is_dir()


def test_two_analyses_at_once_get_two_folders_pci_ac6(tmp_path: Path) -> None:
    state, spec, cid = _world(tmp_path)
    pkg = spec.package_root
    before = _evals(pkg)
    inner = Reader(pkg)
    outer_dirs: list[Path] = []

    def outer(req: Any) -> SessionResult:
        outer_dirs.append(Path(req.workdir))
        assert _run(state, spec, cid, inner)["state"] == "recorded"
        assert Path(req.workdir).is_dir() and not (Path(req.workdir) / "evals").exists()
        return answer(_reply("fine"), cost=0.01)

    assert _run(state, spec, cid, outer)["state"] == "recorded"
    assert outer_dirs[0] != inner.workdirs[0]
    assert _evals(pkg) == before


def test_links_to_a_case_or_outside_the_package_are_not_copied_pci_ac5(tmp_path: Path) -> None:  # AC 1
    state, spec, cid = _world(tmp_path)
    pkg = spec.package_root
    outside = tmp_path / "outside.txt"
    outside.write_text(MARKER + " outside", encoding="utf-8")
    case = pkg / "evals" / "calibration" / "draft" / "good" / "case.json"
    (pkg / "case-link.json").symlink_to(case)
    (pkg / "outside-link.txt").symlink_to(outside)
    before, links = _evals(pkg), sorted(p.name for p in pkg.iterdir())
    reader = Reader(pkg)
    rec = _run(state, spec, cid, reader)
    assert rec["state"] == "recorded", rec
    assert "prompts/a.md" in reader.listed
    assert "case-link.json" not in reader.listed and "outside-link.txt" not in reader.listed
    assert MARKER not in json.dumps(rec)
    assert _evals(pkg) == before and sorted(p.name for p in pkg.iterdir()) == links
    assert (pkg / "case-link.json").is_symlink() and (pkg / "outside-link.txt").is_symlink()


def test_a_top_level_evals_in_another_letter_case_is_not_copied_pci_ac5(tmp_path: Path) -> None:  # AC 1
    """On a case-folding folder `Evals/` is `evals/`; the copy leaves out the name in every letter case."""
    state, spec, cid = _world(tmp_path)
    pkg = spec.package_root
    for name in ("Evals", "EVALS"):
        (pkg / name).mkdir()
        (pkg / name / "case.json").write_text(MARKER, encoding="utf-8")
    (pkg / "folded-link.json").symlink_to(pkg / "Evals" / "case.json")
    reader = Reader(pkg)
    rec = _run(state, spec, cid, reader)
    assert rec["state"] == "recorded", rec
    assert "prompts/a.md" in reader.listed
    assert not any(x.split("/")[0].lower() == "evals" for x in reader.listed)
    assert "folded-link.json" not in reader.listed
