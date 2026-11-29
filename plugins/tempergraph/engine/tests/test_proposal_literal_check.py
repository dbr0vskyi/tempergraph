"""The literal check of a proposal judges the words a patch adds, for every author, and a `literal` refusal records
where it hit and keeps no matched text (PLC-B1 to PLC-B8, PLC-AC1 to PLC-AC9)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import proposals as prp
from tempergraph.package.loader import load
from tempergraph.store.layout import state_root_path

from .fixtures.literal_package import LINES, LONG_STEP, SHAPE_LINES, literal_package, template_text
from .fixtures.packages import minimal_package
from .test_proposals import CLUSTER, RULE, patch, proposer_ex

TEMPLATE = [
    "Write release notes for {request} into notes.md.",
    "Keep the count at 250 entries or fewer.",
    "Follow the guide at https://example.com/guide when unsure.",
    "Check tickets such as ABC-12 against the changes.",
    'Use the heading "the plan before work" in notes.md.',
    "The owner's notes and the runs' logs and the owner's plan stay short.",
    "Each entry names the change it describes, says what a reader can now do, and stays short.",
    "Name the section the plan before work in each draft.",
]
STANDARD = [ln for ln in TEMPLATE[1:]]
CLEAN = " Say why when you cut one."


def text(lines: list[str]) -> str:
    return "\n".join(lines) + "\n"


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


@pytest.fixture
def pkg(repo: Path) -> Path:
    root = minimal_package(repo / "workflows")
    (root / "prompts" / "draft.md").write_text(text(TEMPLATE))
    (root / "standards").mkdir()
    (root / "standards" / "notes.md").write_text(text(STANDARD))
    manifest = root / "tempergraph.json"
    doc = json.loads(manifest.read_text())
    doc["step_files"] = ["standards/*.md"]
    manifest.write_text(json.dumps(doc, indent=2) + "\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "package")
    return root


def both(repo: Path, pkg: Path, edits: dict[str, str], rule: str = RULE) -> dict[str, Any]:
    """The record of one patch for author `person` and for author `proposer`; the two must agree (PLC-B6)."""
    root = state_root_path(repo)
    recs = [prp.record(root, load(pkg), CLUSTER, patch(pkg, edits), author=a, rule=rule)
            for a in ("person", "proposer")]
    keys = ("state", "refusal", "classes", "literal", "literal_hits")
    assert [r.get(k) for k in keys for r in recs[:1]] == [r.get(k) for k in keys for r in recs[1:]], recs
    return recs[0]


def with_line(lines: list[str], i: int, new: str) -> list[str]:
    return [*lines[:i], new, *lines[i + 1:]]


def test_added_literals_are_refused_for_every_author(repo: Path, pkg: Path) -> None:  # PLC-AC1, PLC-AC7
    for add, kind in [('Add a note "each entry names its change" last.', "quote"),
                      ("See PROJ-123 first.", "ticket_id"), ("See https://example.org/x first.", "url")]:
        rec = both(repo, pkg, {"prompts/draft.md": text([*TEMPLATE, add])})
        assert rec["refusal"] == "literal" and kind in rec["literal"], (add, rec)
    ev = state_root_path(repo) / "runs" / "release-notes" / "T-1" / "evidence"
    ev.mkdir(parents=True)
    (ev / "record.json").write_text(json.dumps({"request": {"request": "notes for the spring garden launch"}}))
    rec = both(repo, pkg, {"standards/notes.md": text([*STANDARD, "Cover the Spring GARDEN launch well."])})
    assert rec["refusal"] == "literal" and rec["literal"] == ["request_words"], rec


def test_text_the_file_holds_is_never_a_reason(repo: Path, pkg: Path) -> None:  # PLC-AC2, PLC-AC3, PLC-AC7
    for i in (1, 2, 3):
        rec = both(repo, pkg, {"prompts/draft.md": text(with_line(TEMPLATE, i, TEMPLATE[i] + CLEAN))})
        assert rec["state"] == "drafted", (i, rec)
        rec = both(repo, pkg, {"standards/notes.md": text(with_line(STANDARD, i - 1, STANDARD[i - 1] + CLEAN))})
        assert rec["state"] == "drafted" and rec["classes"] == ["standard"], (i, rec)
    quoted = with_line(TEMPLATE, 7, 'Name the section "the plan before work" in each draft.')
    assert both(repo, pkg, {"prompts/draft.md": text(quoted)})["state"] == "drafted"
    inside = with_line(TEMPLATE, 4, 'Use the heading "the plan before any work" in notes.md.')
    rec = both(repo, pkg, {"prompts/draft.md": text(inside)})
    assert rec["refusal"] == "literal" and rec["literal"] == ["quote"], rec


def test_only_added_words_count(repo: Path, pkg: Path) -> None:  # PLC-AC4, PLC-AC7
    wrapped = with_line(TEMPLATE, 6, "Each entry names the change it describes,\nsays what a reader can now do,\n"
                                     "and stays short.")
    assert both(repo, pkg, {"prompts/draft.md": text(wrapped)})["state"] == "drafted"
    moved = [*TEMPLATE[:1], *TEMPLATE[2:], TEMPLATE[1]]
    assert both(repo, pkg, {"prompts/draft.md": text(moved)})["state"] == "drafted"
    changed = with_line(TEMPLATE, 4, 'Use the heading "the plan after work" in notes.md.')
    rec = both(repo, pkg, {"prompts/draft.md": text(changed)})
    assert rec["refusal"] == "literal" and rec["literal"] == ["quote"], rec
    rec = both(repo, pkg, {"standards/new.md": "Read https://example.com/a first.\n"})
    assert rec["refusal"] == "literal" and rec["literal"] == ["url"], rec


def test_a_hit_is_measured_by_its_own_characters(repo: Path, pkg: Path) -> None:  # PLC-AC5
    url = "https://example.com/zebra"
    rec = both(repo, pkg, {"prompts/draft.md": text([*TEMPLATE, f"See {url} first."])})
    assert [h["length"] for h in rec["literal_hits"]] == [len(url)], rec
    quote = '"the plan before any work"'
    rec = both(repo, pkg, {"prompts/draft.md": text([*TEMPLATE, f"Say {quote} last."])})
    assert [h["length"] for h in rec["literal_hits"]] == [len(quote)], rec
    cut = [*TEMPLATE, 'Say "the plan before', 'any work" last.']
    assert both(repo, pkg, {"prompts/draft.md": text(cut)})["state"] == "drafted"


def test_words_the_file_holds_elsewhere_do_not_hide_an_added_span(repo: Path, pkg: Path) -> None:  # PLC-AC1, PLC-AC4
    # the words of the added quote and of the added request words all stand, in order, in other lines of the file
    rec = both(repo, pkg, {"prompts/draft.md": text([*TEMPLATE, 'Say "the plan before work" last.'])})
    assert rec["refusal"] == "literal" and rec["literal"] == ["quote"], rec
    ev = state_root_path(repo) / "runs" / "release-notes" / "T-1" / "evidence"
    ev.mkdir(parents=True)
    (ev / "record.json").write_text(json.dumps({"request": {"request": "Name the section the plan"}}))
    rec = both(repo, pkg, {"standards/notes.md": text([*STANDARD, "Please name the section the plan first."])})
    assert rec["refusal"] == "literal" and "request_words" in rec["literal"], rec


def test_a_patch_that_deletes_a_lessons_file_is_refused_not_a_crash(repo: Path, pkg: Path) -> None:  # LSN-AC2
    (pkg / "lessons").mkdir()
    (pkg / "lessons" / "draft.json").write_text(lessons_doc(("L-1", "Read each change before its entry.")))
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "lessons")
    rec = both(repo, pkg, {"lessons/draft.json": None})
    assert rec["refusal"] == "lessons_rewrite" and not rec.get("literal_hits"), rec


def lessons_doc(*entries: tuple[str, str]) -> str:
    return json.dumps({"schema_version": 1, "lessons": [{"id": i, "text": t, "status": "active", "source": "person"}
                                                        for i, t in entries]}) + "\n"


def test_a_lesson_entry_is_judged_whole(repo: Path, pkg: Path) -> None:  # PLC-AC6
    (pkg / "lessons").mkdir()
    (pkg / "lessons" / "draft.json").write_text(lessons_doc(("L-1", "Cover the spring garden launch well.")))
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "lessons")
    ev = state_root_path(repo) / "runs" / "release-notes" / "T-1" / "evidence"
    ev.mkdir(parents=True)
    (ev / "record.json").write_text(json.dumps({"request": {"request": "notes for the spring garden launch"}}))
    edit = lessons_doc(("L-1", "Cover the spring garden launch fully."))
    rec = both(repo, pkg, {"lessons/draft.json": edit})
    assert rec["refusal"] == "literal" and rec["literal"] == ["request_words"], rec
    beside = lessons_doc(("L-1", "Cover the spring garden launch well."), ("L-2", "Read each change before its entry."))
    rec = both(repo, pkg, {"lessons/draft.json": beside})
    assert rec["state"] == "drafted", rec


@pytest.fixture
def measured(repo: Path) -> Path:
    root = literal_package(repo / "workflows")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "package")
    return root


def test_clean_additions_to_the_measured_shapes_are_drafted(repo: Path, measured: Path) -> None:  # PLC-AC11
    for line_no in SHAPE_LINES.values():
        lines = with_line(LINES, line_no - 1, LINES[line_no - 1] + CLEAN)
        edits = {"prompts/draft.md": template_text(lines)}
        rec = both(repo, measured, edits)
        assert rec["state"] == "drafted" and rec["classes"] == ["prompt"], (line_no, rec)
        root = state_root_path(repo)
        prop = prp.propose(root, load(measured), CLUSTER, proposer_ex(edits))
        assert prop["state"] == "drafted" and prop["classes"] == ["prompt"], (line_no, prop)


def test_every_measured_line_that_matches_a_kind_takes_a_clean_edit(repo: Path, measured: Path) -> None:  # PLC-AC11
    from tempergraph.improve import lessons

    matching = [i for i, ln in enumerate(LINES) if lessons.spans(ln)]
    assert len(matching) > 0
    assert len(LONG_STEP) > 700 and LONG_STEP.count("'") >= 2 and not lessons.literals(LONG_STEP)
    for i in matching:
        rec = both(repo, measured, {"prompts/draft.md": template_text(with_line(LINES, i, LINES[i] + CLEAN))})
        assert rec.get("refusal") != "literal" and rec["state"] == "drafted", (i, rec)


def finding_for(repo: Path) -> str:
    """One fault finding of the workflow on disk; returns its cluster id."""
    root = state_root_path(repo)
    d = root / "runs" / "release-notes" / "T-1"
    d.mkdir(parents=True, exist_ok=True)
    f = {"kind": "finding", "thread": "release-notes/T-1", "workflow": "release-notes", "unit": "draft",
         "cause": "retries_spent", "class": "fault", "side": "workflow", "fingerprint": "workflow-retries_spent",
         "at": "2026-11-19T00:00:00+00:00", "request_digest": "T-1", "machine": "m1"}
    (d / "findings.json").write_text(json.dumps({"findings": [f]}))
    return str(prp.clusters(root, "release-notes")[0]["cluster_id"])


def test_improve_propose_prints_each_hit(repo: Path, pkg: Path, tmp_path: Path) -> None:  # PLC-AC10
    from tempergraph.catalog import Catalog

    from .test_cli import cli

    cid = finding_for(repo)
    url = "https://example.com/zebra"
    new = [*TEMPLATE, f"See PROJ-7 and {url} now."]
    diff = tmp_path / "change.diff"
    diff.write_text(patch(pkg, {"prompts/draft.md": text(new)}))
    catalog = Catalog(specs={"release-notes": load(pkg)})
    argv = ("improve", "propose", "release-notes", cid, "--patch", str(diff), "--rule", RULE)
    code, out, err = cli(repo, None, *argv, catalog=catalog)
    assert code == 2, err
    last = out.strip().splitlines()[-1]
    assert last == f"ticket_id prompts/draft.md line 9 length 6; url prompts/draft.md line 9 length {len(url)}", out
    code, doc, err = cli(repo, None, *argv, "--json", catalog=catalog)
    assert code == 2 and doc["literal_hits"] == [
        {"kind": "ticket_id", "file": "prompts/draft.md", "line": 9, "length": 6},
        {"kind": "url", "file": "prompts/draft.md", "line": 9, "length": len(url)}], (doc, err)
    code, shown, err = cli(repo, None, "improve", "show", doc["proposal_id"], catalog=catalog)
    assert code == 0 and shown["literal_hits"] == doc["literal_hits"], (shown, err)
    saved = state_root_path(repo) / "improve" / "proposals" / f"{doc['proposal_id']}.json"
    old = json.loads(saved.read_text())
    del old["literal_hits"]
    saved.write_text(json.dumps(old))
    code, shown, err = cli(repo, None, "improve", "show", doc["proposal_id"], catalog=catalog)
    assert code == 0 and "literal_hits" not in shown, (shown, err)


def test_a_refusal_records_where_and_keeps_no_text(repo: Path, pkg: Path) -> None:  # PLC-AC8, PLC-AC9
    url = "https://example.com/zebra"
    new = [*TEMPLATE[:2], f"See {url} first.", *TEMPLATE[2:]]
    rec = both(repo, pkg, {"prompts/draft.md": text(new)})
    assert rec["literal"] == ["url"]
    assert rec["literal_hits"] == [{"kind": "url", "file": "prompts/draft.md", "line": 3, "length": len(url)}]
    rec = both(repo, pkg, {"prompts/draft.md": text([*TEMPLATE, f"See PROJ-7 and {url}."])})
    assert rec["literal"] == ["ticket_id", "url"], rec
    assert [h["kind"] for h in rec["literal_hits"]] == ["ticket_id", "url"]
    canary = "CANARY-4821"
    rec = both(repo, pkg, {"prompts/draft.md": text([*TEMPLATE, f"See {canary} first."])})
    assert rec["refusal"] == "literal"
    saved = (state_root_path(repo) / "improve" / "proposals" / f"{rec['proposal_id']}.json").read_text()
    for blob in (saved, json.dumps(rec)):
        assert canary not in blob and "4821" not in blob
