"""Task v1b, phase 2: the reader records what it examined (RVF-B9, RVF-B10)."""

from __future__ import annotations

import importlib
import subprocess
from pathlib import Path
from types import SimpleNamespace

from tempergraph.package.loader import load_package

ROOT = Path(__file__).resolve().parents[1]
load_package(ROOT)
routing = importlib.import_module("tgwf_temperspec.routing")
specfmt = importlib.import_module("tgwf_temperspec.specfmt")

DRAFT = ".tempergraph/review/findings.md"
REVIEW = "docs/tasks/i1.review.md"
EXAMINED = ["1. `src/a.py:2` the loop ends", "2. `src/a.py:3` the retry is served", "3. `src/a.py:4` the list is sorted"]


def _git(work: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=work, check=True,
                   capture_output=True)


def _commit(work: Path, subject: str, files: dict[str, str]) -> None:
    for rel, text in files.items():
        (work / rel).parent.mkdir(parents=True, exist_ok=True)
        (work / rel).write_text(text)
    _git(work, "add", "-A", "-f")
    _git(work, "commit", "-q", "-m", subject)


def _work(tmp_path: Path) -> Path:
    work = tmp_path / "repo"
    work.mkdir()
    _git(work, "init", "-q")
    _commit(work, "init", {"src/a.py": "a\nb\nc\nd\n", "docs/tasks/i1.triage.md": "# Triage\n"})
    return work


def _ctx(work: Path) -> SimpleNamespace:
    return SimpleNamespace(workdir=str(work), request={"task_id": "i1"},
                           artifacts={"triage": {"triage_note": "docs/tasks/i1.triage.md"}})


def _review(work: Path, examined: list[str] | None) -> dict[str, list[str]]:
    body = "## Findings\n\nNone\n"
    if examined is not None:
        body += "\n## Examined\n\n" + "\n".join(examined) + "\n"
    (work / DRAFT).parent.mkdir(parents=True, exist_ok=True)
    (work / DRAFT).write_text(body)
    assert routing.review_after(_ctx(work)) == {"findings": REVIEW}
    return specfmt.sections((work / REVIEW).read_text())


def test_rvf_ac9_the_committed_document_keeps_the_examined_section(tmp_path: Path) -> None:
    # AC 6, RVF-AC9 (RVF-B9)
    work = _work(tmp_path)
    sections = _review(work, EXAMINED)
    assert [ln for ln in sections["Examined"] if ln.strip()] == EXAMINED
    assert "Findings" in sections


def test_rvf_ac9_a_draft_with_no_examined_section_gives_none(tmp_path: Path) -> None:
    # AC 6, RVF-AC9 (RVF-B9)
    work = _work(tmp_path)
    assert "Examined" not in _review(work, None)


def test_rvf_ac9_a_second_review_holds_only_its_own_items(tmp_path: Path) -> None:
    # AC 6, RVF-AC9 (RVF-B9)
    work = _work(tmp_path)
    _review(work, ["1. `src/a.py:1` first visit"])
    _commit(work, "docs(temperspec): independent_review for i1", {REVIEW: (work / REVIEW).read_text()})
    _commit(work, "feat(temperspec): code for i1", {"src/b.py": "b\n"})
    sections = _review(work, EXAMINED)
    assert [ln for ln in sections["Examined"] if ln.strip()] == EXAMINED
    assert "first visit" not in (work / REVIEW).read_text()


def test_rvf_ac10_the_reader_is_told_to_write_the_examined_section() -> None:
    # AC 6, RVF-AC10 (RVF-B10)
    text = (ROOT / "prompts" / "independent_review.md").read_text()
    for token in ("## Examined", "N. `file:line` text", "acceptance criterion", "made up"):
        assert token in text
