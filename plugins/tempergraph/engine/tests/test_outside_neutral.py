"""A declared source that fails like an absent network leaves the base behaviour (OCR-AC2, OCR-AC9)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import tempergraph

from . import test_outside_calls as shared
from .test_outside_calls import COMMAND, Repo

repo = shared.repo  # the fixture, shared by name

SOURCE_FIELDS = {"source", "outside_result", "commit_asked", "limit_s", "output_path", "duration_s", "waited_s"}
WORDS = ("github", "gitlab", "bitbucket", "jenkins", "circleci", "travis", "buildkite", "azure", "actions",
         "temperspec", "release-notes", "doc-refresh")


def _stored_fields(r: Repo) -> list[dict[str, Any]]:
    return [{k: v for k, v in row["run"].items() if k not in SOURCE_FIELDS} for row in r.rows()]


def _undeclare(r: Repo) -> None:
    r.commit({"tempergraph.commands.json": json.dumps({"schema_version": 1})}, "no declaration")


def test_ocr_ac2_ac9_a_failing_source_leaves_the_base_behaviour_and_names_no_product(repo: Repo) -> None:
    # OCR-AC2, OCR-AC9
    repo.declare(command="no-such-program-xyz", bound_s=2)  # the source fails as an absent network does
    declaration = (repo.root / "tempergraph.commands.json").read_text(encoding="utf-8").lower()
    with_source = repo.ctx().run(COMMAND, reuse=True)
    with_rows = _stored_fields(repo)

    _undeclare(repo)
    repo.store.unlink()
    without = repo.ctx().run(COMMAND, reuse=True)

    assert (with_source.exit_code, with_source.finished, with_source.reused) == (
        without.exit_code, without.finished, without.reused) == (1, True, False)
    assert with_source.outside_result == "unavailable" and not without.outside_result
    assert with_rows == _stored_fields(repo)

    changelog = Path(tempergraph.__file__).parent / "data" / "changelog" / "0.13.0.json"
    entries = [e for e in json.loads(changelog.read_text(encoding="utf-8"))["entries"] if "OCR-AC1" in e["proof"]]
    guide = Path(__file__).resolve().parents[2] / "docs" / "guides" / "running-workflows.guide.md"
    paragraphs = [p for p in guide.read_text(encoding="utf-8").splitlines() if "`outside_sources`" in p]
    assert paragraphs
    text = (declaration + json.dumps(entries) + "\n".join(paragraphs)).lower()
    assert entries and not [w for w in WORDS if w in text]


def test_oso_ac1_to_ac7_the_change_note_and_the_guide_state_the_base_commit_rule() -> None:
    # AC 7: OSO-AC1 to OSO-AC7 are carried by the note, and the guide names the new words
    changelog = Path(tempergraph.__file__).parent / "data" / "changelog" / "0.13.0.json"
    entries = [e for e in json.loads(changelog.read_text(encoding="utf-8"))["entries"] if "OCR-AC1" in e["proof"]]
    assert len(entries) == 1
    assert {f"OSO-AC{n}" for n in range(1, 8)} <= set(entries[0]["proof"])
    guide = Path(__file__).resolve().parents[2] / "docs" / "guides" / "running-workflows.guide.md"
    paragraphs = [p for p in guide.read_text(encoding="utf-8").splitlines() if "`outside_sources`" in p]
    text = "\n".join(paragraphs)
    assert all(w in text for w in ("no base commit", "source program changed", "run.outside_program_folders"))
    assert not [w for w in WORDS if w in (text + json.dumps(entries)).lower()]


def test_oso_ac8_to_ac15_the_note_and_the_guide_say_what_a_source_can_and_cannot_rely_on() -> None:
    # OSO-AC8, OSO-AC12, OSO-AC13: the layout words and the proof ids, in plain words
    changelog = Path(tempergraph.__file__).parent / "data" / "changelog" / "0.13.0.json"
    entries = [e for e in json.loads(changelog.read_text(encoding="utf-8"))["entries"] if "OCR-AC1" in e["proof"]]
    assert len(entries) == 1
    assert {f"OSO-AC{n}" for n in range(8, 16)} <= set(entries[0]["proof"])
    guide = Path(__file__).resolve().parents[2] / "docs" / "guides" / "running-workflows.guide.md"
    paragraphs = [p for p in guide.read_text(encoding="utf-8").splitlines() if "`outside_sources`" in p]
    for text in ("\n".join(paragraphs), entries[0]["note"]):
        low = text.lower()
        assert "no base layout" in text
        assert "can rely on" in low and "cannot" in low
        assert "need a run in a worktree" in low  # a run in the main checkout gets `no base layout`
        assert not [w for w in WORDS if w in low]
