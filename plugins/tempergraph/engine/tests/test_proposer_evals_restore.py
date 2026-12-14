"""The proposer's session leaves `evals/` as it found it: links, empty folders, modes and bytes (PCI-B13, PCI-AC14)."""

from __future__ import annotations

import json
import os
import stat
from pathlib import Path
from typing import Any

import pytest

from tempergraph.executors.standins import answer, standin
from tempergraph.improve import proposals as prp
from tempergraph.package.loader import load
from tempergraph.store.layout import state_root_path

from .test_proposal_case_isolation import add_cases, judge_block
from .test_proposal_case_isolation import pkg as pkg  # noqa: PLC0414  (a fixture, re-exported for pytest)
from .test_proposals import CLUSTER, PROMPT, RULE, git


def snapshot(folder: Path) -> dict[str, tuple[Any, ...]]:
    """Every entry under `folder`: kind, link target or bytes, and mode; links are not followed."""
    out: dict[str, tuple[Any, ...]] = {}
    for p in sorted(folder.rglob("*")):
        rel = str(p.relative_to(folder))
        mode = stat.S_IMODE(p.lstat().st_mode)
        if p.is_symlink():
            out[rel] = ("link", os.readlink(p))
        elif p.is_dir():
            out[rel] = ("dir", mode)
        else:
            out[rel] = ("file", p.read_bytes(), mode)
    return out


@pytest.fixture
def held(repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, tuple[Any, ...]]:
    """A package whose committed `evals/` holds links and a mode, and whose worktree gets an empty folder."""
    add_cases(repo, pkg)
    ev = pkg / "evals"
    (ev / "real.txt").write_text("real\n")
    (ev / "tool.sh").write_text("#!/bin/sh\n")
    (ev / "tool.sh").chmod(0o755)
    (ev / "realdir").mkdir()
    (ev / "realdir" / "x.txt").write_text("x\n")
    os.symlink("real.txt", ev / "link_file")
    os.symlink("realdir", ev / "link_dir")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "links")
    rel = pkg.relative_to(pkg.parent.parent)
    import tempergraph.git as tg

    real = tg.git

    expected: dict[str, tuple[Any, ...]] = {}

    def wrapped(args: list[str], cwd: Path, *a: Any, **kw: Any) -> Any:
        out = real(args, cwd, *a, **kw)
        if args[:2] == ["worktree", "add"]:
            folder = Path(args[-2]) / rel / "evals"
            (folder / "empty").mkdir()
            expected.update(snapshot(folder))  # the worktree as checked out: its own modes under the umask
        return out

    monkeypatch.setattr(tg, "git", wrapped)
    return expected


def step_writing(edits: dict[str, str]) -> Any:
    def step(req: Any) -> Any:
        for rel, text in edits.items():
            (req.workdir / rel).parent.mkdir(parents=True, exist_ok=True)
            (req.workdir / rel).write_text(text)
        return answer(f"Changed it.\nRULE: {RULE}")

    return step


def wt_evals(rec: dict[str, Any], pkg: Path) -> Path:
    return Path(rec["worktree"]) / pkg.relative_to(pkg.parent.parent) / "evals"


def test_pci_ac14_a_finished_session_leaves_every_entry_as_it_found_it(
        repo: Path, pkg: Path, held: dict[str, tuple[Any, ...]]) -> None:
    # AC 3, PCI-AC14 (PCI-B13)
    root, spec = state_root_path(repo), load(pkg)
    seen: dict[str, Any] = {}

    def judge(req: Any) -> Any:
        seen["judge"] = snapshot(req.workdir / "evals")
        return answer(judge_block(), tools=("Read",))

    rec = prp.propose(root, spec, CLUSTER, standin("claude", steps=[step_writing({"prompts/draft.md": PROMPT})],
                                                    judges=[judge]))
    assert rec["state"] == "drafted" and rec["refusal"] is None, rec
    assert not any(ln[6:].lstrip("ab/").startswith("evals/") for ln in rec["patch"].splitlines()
                   if ln.startswith(("--- ", "+++ ")))
    assert seen["judge"] == held
    assert snapshot(wt_evals(rec, pkg)) == held
    assert not list(Path(rec["worktree"]).parent.glob("*.evals"))


def test_pci_ac14_a_failed_session_leaves_every_entry_as_it_found_it(
        repo: Path, pkg: Path, held: dict[str, tuple[Any, ...]]) -> None:
    root, spec = state_root_path(repo), load(pkg)
    seen: dict[str, Path] = {}

    def boom(req: Any) -> Any:
        seen["work"] = req.workdir
        raise RuntimeError("the session failed")

    with pytest.raises(RuntimeError):
        prp.propose(root, spec, CLUSTER, standin("claude", steps=[boom]))
    assert snapshot(seen["work"] / "evals") == held
    assert not list(seen["work"].parents[len(pkg.relative_to(pkg.parent.parent).parts)].glob("*.evals"))


@pytest.mark.parametrize("target", ["evals/new/case.json", "evals/cases.json"])
def test_pci_ac14_what_the_session_wrote_under_evals_stays(
        repo: Path, pkg: Path, held: dict[str, tuple[Any, ...]], target: str) -> None:
    root, spec = state_root_path(repo), load(pkg)
    rec = prp.propose(root, spec, CLUSTER, standin("claude", steps=[step_writing({target: "session\n"})]))
    assert rec["state"] == "refused" and rec["refusal"] == "evals_touched", rec
    after = snapshot(wt_evals(rec, pkg))
    assert after[target.removeprefix("evals/")][1] == b"session\n"
    assert after["link_file"] == held["link_file"] and after["empty"] == held["empty"]


def test_pci_ac14_a_session_replacing_evals_with_a_link_writes_nothing_through_it(
        repo: Path, pkg: Path, held: dict[str, tuple[Any, ...]], tmp_path: Path) -> None:
    root, spec = state_root_path(repo), load(pkg)
    outside = tmp_path / "outside"
    outside.mkdir()

    def step(req: Any) -> Any:
        os.symlink(outside, req.workdir / "evals")
        return answer(f"Changed it.\nRULE: {RULE}")

    rec = prp.propose(root, spec, CLUSTER, standin("claude", steps=[step]))
    assert rec["state"] == "refused" and rec["refusal"] == "evals_touched", rec
    assert list(outside.iterdir()) == []


@pytest.fixture
def linked(repo: Path, pkg: Path) -> Path:
    """A package whose committed `evals` is a link to a folder holding a case; returns the link."""
    add_cases(repo, pkg)
    git(repo, "mv", str(pkg / "evals"), str(pkg / "evals-real"))
    os.symlink("evals-real", pkg / "evals")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "evals as a link")
    return pkg / "evals"


def test_pci_ac15_a_link_evals_comes_back_as_that_link(repo: Path, pkg: Path, linked: Path) -> None:
    # AC 3, PCI-AC15 (PCI-B13): a link alone does not refuse the proposal
    root, spec = state_root_path(repo), load(pkg)
    seen: dict[str, Any] = {}

    def judge(req: Any) -> Any:
        link = req.workdir / "evals"
        seen["judge"] = (link.is_symlink(), os.readlink(link) if link.is_symlink() else None)
        return answer(judge_block(), tools=("Read",))

    rec = prp.propose(root, spec, CLUSTER, standin("claude", steps=[step_writing({"prompts/draft.md": PROMPT})],
                                                    judges=[judge]))
    assert rec["state"] == "drafted" and rec["refusal"] is None, rec
    assert not any("evals" in ln for ln in rec["patch"].splitlines() if ln.startswith(("--- ", "+++ ")))
    assert seen["judge"] == (True, "evals-real")
    link = wt_evals(rec, pkg)
    assert link.is_symlink() and os.readlink(link) == "evals-real"
    assert not list(Path(rec["worktree"]).parent.glob("*.evals"))


def test_pci_ac15_a_failed_session_leaves_the_link_and_an_absent_evals_stays_absent(
        repo: Path, pkg: Path, linked: Path) -> None:
    root, spec = state_root_path(repo), load(pkg)
    seen: dict[str, Path] = {}

    def boom(req: Any) -> Any:
        seen["work"] = req.workdir
        raise RuntimeError("the session failed")

    with pytest.raises(RuntimeError):
        prp.propose(root, spec, CLUSTER, standin("claude", steps=[boom]))
    assert (seen["work"] / "evals").is_symlink() and os.readlink(seen["work"] / "evals") == "evals-real"
    assert not list(seen["work"].parents[len(pkg.relative_to(pkg.parent.parent).parts)].glob("*.evals"))

    git(repo, "rm", "-q", str(pkg / "evals"))
    git(repo, "rm", "-rq", str(pkg / "evals-real"))
    git(repo, "commit", "-q", "-m", "no evals")
    rec = prp.propose(root, spec, CLUSTER, drafting())
    assert rec["state"] == "drafted", rec
    assert not os.path.lexists(wt_evals(rec, pkg))
    assert not list(Path(rec["worktree"]).parent.glob("*.evals"))
    seen.clear()
    with pytest.raises(RuntimeError):
        prp.propose(root, spec, CLUSTER, standin("claude", steps=[boom]))
    assert not os.path.lexists(seen["work"] / "evals")
    assert not list(seen["work"].parents[len(pkg.relative_to(pkg.parent.parent).parts)].glob("*.evals"))


def test_pci_ac21_the_folder_a_link_evals_names_inside_the_package_is_withheld_and_protected_too(
        repo: Path, pkg: Path, linked: Path) -> None:
    # PCI-AC21 (PCI-B19): a session sees no case under the name the link points to, and a path it writes there is `evals_touched`
    root, spec = state_root_path(repo), load(pkg)
    before = snapshot(pkg / "evals-real")
    seen: dict[str, Any] = {}

    def look(req: Any) -> Any:
        seen["names"] = sorted(os.listdir(req.workdir))
        (req.workdir / "prompts" / "draft.md").write_text(PROMPT)
        return answer(f"Changed it.\nRULE: {RULE}")

    rec = prp.propose(root, spec, CLUSTER, standin("claude", steps=[look], judges=[
        lambda req: answer(judge_block(), tools=("Read",))]))
    assert "evals-real" not in seen["names"] and "evals" not in seen["names"], seen
    assert rec["state"] == "drafted", rec
    work = Path(rec["worktree"]) / pkg.relative_to(pkg.parent.parent)
    assert os.readlink(work / "evals") == "evals-real" and snapshot(work / "evals-real") == before
    assert not list(Path(rec["worktree"]).parent.glob("*.evals*"))

    rec = prp.propose(root, spec, CLUSTER, standin("claude", steps=[step_writing({"evals-real/new.json": "{}\n"})]))
    assert rec["state"] == "refused" and rec["refusal"] == "evals_touched", rec
    assert (Path(rec["worktree"]) / pkg.relative_to(pkg.parent.parent) / "evals-real" / "new.json").is_file()
    assert not list(Path(rec["worktree"]).parent.glob("*.evals*"))


def drafting() -> Any:
    """A stand-in that edits only the brief and whose judge is met."""
    return standin("claude", steps=[step_writing({"prompts/draft.md": PROMPT})],
                   judges=[lambda req: answer(judge_block(), tools=("Read",))])


def plant_leftovers(repo: Path) -> tuple[Path, Path, Path, Path]:
    """One withheld copy with its marker and one without, beside the worktrees; returns both copies and
    the worktree the marker names and the sibling worktree of the unmarked copy."""
    folder = repo.parent / f"{repo.name}.worktrees"
    folder.mkdir(parents=True, exist_ok=True)
    marked, bare = folder / "improve--aaa111.evals", folder / "improve--bbb222.evals"
    for copy in (marked, bare):
        (copy / "calibration").mkdir(parents=True)
        (copy / "calibration" / "case.json").write_text('{"kept": true}\n')
    named = folder / "improve--aaa111"
    (folder / "improve--aaa111.evals.from").write_text(
        json.dumps({"worktree": str(named), "package": str(named / "pkg")}))
    return marked, bare, named, folder / "improve--bbb222"


def test_pci_ac20_a_copy_an_earlier_session_left_is_named_and_not_touched(repo: Path, pkg: Path) -> None:
    # AC 3, PCI-AC20 (PCI-B18)
    root, spec = state_root_path(repo), load(pkg)
    clean = prp.propose(root, spec, CLUSTER, drafting())
    assert not clean.get("leftover_evals")
    marked, bare, named, sibling = plant_leftovers(repo)
    before = {p: snapshot(p) for p in (marked, bare)}
    rec = prp.propose(root, spec, CLUSTER, drafting())
    assert rec["state"] == "drafted", rec
    found = {e["path"]: e["worktree"] for e in rec["leftover_evals"]}
    assert found == {str(marked): str(named), str(bare): str(sibling)}
    assert {p: snapshot(p) for p in (marked, bare)} == before
    assert (marked.parent / "improve--aaa111.evals.from").is_file()


def test_pci_ac20_a_put_back_that_raises_keeps_the_copy_and_its_marker(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    add_cases(repo, pkg)
    root, spec = state_root_path(repo), load(pkg)
    seen: dict[str, Path] = {}

    def step(req: Any) -> Any:
        seen["work"] = req.workdir
        return answer(f"Changed it.\nRULE: {RULE}")

    def broken(held: Path, dest: Path) -> None:
        raise OSError("the put-back failed")

    monkeypatch.setattr(prp, "_put_back", broken)
    with pytest.raises(OSError):
        prp.propose(root, spec, CLUSTER, standin("claude", steps=[step]))
    folder = seen["work"].parents[len(pkg.relative_to(pkg.parent.parent).parts)]
    copies = list(folder.glob("improve--*.evals"))
    assert len(copies) == 1 and (copies[0].parent / (copies[0].name + ".from")).is_file()
    assert (copies[0] / "calibration").is_dir()


def test_pci_ac20_improve_propose_names_each_copy_and_what_can_be_done(
        repo: Path, pkg: Path, tmp_path: Path) -> None:
    from tempergraph.catalog import Catalog

    from .test_cli import cli
    from .test_proposal_literal_check import finding_for

    spec = load(pkg)
    catalog = Catalog(specs={"release-notes": spec})
    cid = finding_for(repo)
    marked, bare, named, sibling = plant_leftovers(repo)
    from .test_proposals import patch

    ex = drafting()
    code, text, err = cli(repo, ex, "improve", "propose", "release-notes", cid, catalog=catalog)
    assert code == 0, err
    for path, wt in ((marked, named), (bare, sibling)):
        assert str(path) in text and str(wt) in text
    assert "deleted" in text and "moved back" in text
    diff = tmp_path / "change.diff"
    diff.write_text(patch(pkg, {"prompts/draft.md": PROMPT}))
    code, text, err = cli(repo, None, "improve", "propose", "release-notes", cid,
                          "--patch", str(diff), "--rule", RULE, catalog=catalog)
    assert code == 0, err
    assert str(marked) not in text and str(bare) not in text
