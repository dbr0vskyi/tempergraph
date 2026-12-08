"""Tests of the blog's release posts (`site/build.py`): release content, written content, folded full notes, build
checks (SBD-B8 to SBD-B12, SBD-AC8 to SBD-AC11)."""

from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path

import build
import pytest

SITE = Path(__file__).resolve().parents[1]
URL = "https://tempergraph.dev/"


def render(tmp_path: Path) -> tuple[Path, list[str]]:
    out = tmp_path / "out"
    _, problems = build.blog(out, URL)
    return out, problems


def page(out: Path, version: str) -> str:
    return (out / "blog" / f"release-{version.replace('.', '-')}" / "index.html").read_text(encoding="utf-8")


def outside_details(text: str) -> str:
    return re.sub(r"<details.*?</details>", "", text, flags=re.DOTALL)


def notes(version: str) -> list[dict]:
    return json.loads((build.CHANGELOG / f"{version}.json").read_text(encoding="utf-8"))["entries"]


def test_the_release_posts_build_without_a_problem(tmp_path: Path) -> None:
    assert render(tmp_path)[1] == []


def test_the_0_11_0_post_leads_with_the_written_content(tmp_path: Path) -> None:
    out, _ = render(tmp_path)
    text = page(out, "0.11.0")
    written = json.loads((build.WRITTEN / "0.11.0.json").read_text(encoding="utf-8"))
    assert html.escape(written["summary"], quote=False) in text
    for h in written["highlights"]:
        assert build.rich(h) in text
    assert len(re.findall(r'<ol class="steps">.*?</ol>', text, re.DOTALL)) == 1
    steps = re.search(r'<ol class="steps">(.*?)</ol>', text, re.DOTALL).group(1)
    assert steps.count("<li>") == 8
    order = [text.index(m) for m in ('<h2 id="highlights">', 'class="upgrade"', '<h2 id="things-to-do-when-you-upgrade">',
                                     '<h2 id="all-changes">', '<h2 id="full-notes">')]
    assert order == sorted(order)
    body = text[text.index("All changes</h2>"):text.index("Full notes</h2>")]
    assert body.count("<h3>") == 6
    links = re.findall(r'\(<a href="#(E0\.11\.0-\d+)">', body)
    assert len(links) == 22
    ids = set(re.findall(r'<details class="full-note" id="([^"]+)"', text))
    assert set(links) <= ids
    assert text.count("<details") == 22


def test_no_full_note_text_shows_outside_the_folded_notes(tmp_path: Path) -> None:
    out, _ = render(tmp_path)
    for version in ("0.11.0", "0.11.1"):
        shown = outside_details(page(out, version))
        for e in notes(version):
            assert build.inline(e["note"]) not in shown


def test_an_older_release_renders_as_before(tmp_path: Path) -> None:
    """The page as the build wrote it before written content existed (digest of the stylesheet left out)."""
    out, _ = render(tmp_path)
    def unlinked(text: str) -> str:  # the Newer neighbour changes whenever a later post is added
        return re.sub(r'<a href="[^"]*"><span>Newer</span>.*?</a>', "", re.sub(r"\?v=[0-9a-f]+", "", text))

    fixture = (SITE / "tests" / "fixtures" / "release-0-10-0.page").read_text(encoding="utf-8")
    assert unlinked(page(out, "0.10.0")) == unlinked(fixture)


@pytest.fixture
def broken(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """A copy of the written content of 0.11.0 that a test edits, with the build pointed at it."""
    folder = tmp_path / "written"
    shutil.copytree(build.WRITTEN, folder)
    monkeypatch.setattr(build, "WRITTEN", folder)

    def edit(change) -> list[str]:
        path = folder / "0.11.0.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        change(data)
        path.write_text(json.dumps(data), encoding="utf-8")
        problems: list[str] = []
        build.release_posts(problems)
        return problems

    return edit


def test_a_note_in_no_group_line_is_a_problem(broken) -> None:
    problems = broken(lambda d: d["groups"][0]["lines"].pop(0))
    assert any("E0.11.0-1 appears in 0 group lines" in p for p in problems)


def test_a_note_in_two_group_lines_is_a_problem(broken) -> None:
    problems = broken(lambda d: d["groups"][1]["lines"].append(d["groups"][0]["lines"][0]))
    assert any("E0.11.0-1 appears in 2 group lines" in p for p in problems)


def test_an_unknown_id_in_a_line_or_an_upgrade_item_is_a_problem(broken) -> None:
    def change(d):
        d["groups"][0]["lines"][0]["id"] = "E0.11.0-99"
        d["upgrade"][0]["ids"].append("E0.11.0-98")
    problems = broken(change)
    assert any("line names unknown note id 'E0.11.0-99'" in p for p in problems)
    assert any("upgrade item names unknown note id 'E0.11.0-98'" in p for p in problems)


def test_a_breaking_note_no_upgrade_item_names_is_a_problem(broken) -> None:
    problems = broken(lambda d: d["upgrade"].pop(0))
    assert any("E0.11.0-14 needs action or is breaking" in p for p in problems)


def test_a_missing_summary_or_highlight_is_a_problem(broken) -> None:
    def change(d):
        d["summary"] = ""
        d["highlights"] = []
    problems = broken(change)
    assert any("no summary" in p for p in problems)
    assert any("fewer than" in p and "highlights" in p for p in problems)


def test_a_line_over_200_characters_is_a_problem(broken) -> None:
    problems = broken(lambda d: d["groups"][0]["lines"][0].update(text="x" * 201))
    assert any("is over 200 characters" in p for p in problems)


def test_written_content_is_required_from_0_11_1_on(broken, tmp_path: Path) -> None:
    (build.WRITTEN / "0.11.1.json").unlink()
    problems: list[str] = []
    build.release_posts(problems)
    assert any("engine 0.11.1 has no written content" in p for p in problems)
    assert not any("engine 0.10.0" in p for p in problems)


# Release content in the notes (a scratch folder with notes files and a records file) ------------------------------


def entry(ident: str, **extra) -> dict:
    base = {"id": ident, "kind": "added", "subject": "a `thing`", "note": "The `thing` is new.",
            "migrate": {"action": "none", "reason": "nothing"}, "line": "A new `thing`.", "group": "Things"}
    base.update(extra)
    return base


def content(**extra) -> dict:
    base = {"summary": "A summary of the `thing`.", "highlights": ["The `thing`."], "title": "the thing",
            "intro": "An intro for the `thing`."}
    base.update(extra)
    return base


@pytest.fixture
def scratch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """A scratch repository folder; `put(version, entries, release=None, record=None, written=None)` writes a version."""
    changelog = tmp_path / "changelog"
    written = tmp_path / "releases"
    changelog.mkdir()
    written.mkdir()
    records: dict[str, dict] = {}
    monkeypatch.setattr(build, "REPO", tmp_path)
    monkeypatch.setattr(build, "CHANGELOG", changelog)
    monkeypatch.setattr(build, "RELEASES", tmp_path / "releases.json")
    monkeypatch.setattr(build, "WRITTEN", written)

    def put(version: str, entries: list[dict], release: dict | None = None, record: dict | None = None,
            written_file: dict | None = None) -> None:
        doc: dict = {"engine_version": version, "entries": entries}
        if release is not None:
            doc["release"] = release
        (changelog / f"{version}.json").write_text(json.dumps(doc), encoding="utf-8")
        if record is not None:
            records[version] = record
        (tmp_path / "releases.json").write_text(json.dumps(records), encoding="utf-8")
        if written_file is not None:
            (written / f"{version}.json").write_text(json.dumps(written_file), encoding="utf-8")

    put.run = lambda: _run()  # type: ignore[attr-defined]

    def _run() -> tuple[list[build.Post], list[str]]:
        problems: list[str] = []
        return build.release_posts(problems), problems

    (tmp_path / "releases.json").write_text("{}", encoding="utf-8")
    return put


def test_a_note_with_no_line_in_release_content_is_reported(scratch) -> None:
    # SBD-AC8, AC 3
    scratch("0.12.0", [entry("E1"), entry("E2", line="")], content(), {"date": "2026-01-02"})
    _, problems = scratch.run()
    assert any("0.12.0" in p and "E2" in p for p in problems)


def test_a_version_from_0_11_1_on_with_no_content_is_reported(scratch) -> None:
    # SBD-AC8, AC 3
    scratch("0.12.0", [entry("E1")], None, {"date": "2026-01-02"})
    _, problems = scratch.run()
    assert any("0.12.0" in p for p in problems)


def test_content_with_no_title_or_no_intro_is_reported(scratch) -> None:
    # SBD-AC8, AC 3
    scratch("0.12.0", [entry("E1")], {"summary": "S.", "highlights": ["H."], "intro": "I."}, {"date": "2026-01-02"})
    scratch("0.12.1", [entry("E1")], {"summary": "S.", "highlights": ["H."], "title": "t"}, {"date": "2026-01-03"})
    _, problems = scratch.run()
    assert any("0.12.0" in p and "title" in p for p in problems)
    assert any("0.12.1" in p and "intro" in p for p in problems)


def test_the_post_takes_title_and_intro_from_the_notes_not_the_record(scratch) -> None:
    # SBD-AC9, AC 3
    scratch("0.12.0", [entry("E1")], content(), {"date": "2026-01-02", "title": "record title", "intro": "record intro"})
    posts, problems = scratch.run()
    assert problems == []
    assert posts[0].title == "tempergraph 0.12.0: The thing"
    assert posts[0].summary == "An intro for the `thing`."


def test_a_written_file_gives_the_title_and_intro_of_its_record(scratch) -> None:
    # SBD-AC9, AC 3
    written = {"summary": "S.", "highlights": ["H."], "groups": [{"title": "T", "lines": [{"id": "E1", "text": "L."}]}]}
    scratch("0.12.0", [entry("E1", line="", group="")], None,
            {"date": "2026-01-02", "title": "record title", "intro": "record intro", "summary": "record summary"}, written)
    posts, problems = scratch.run()
    assert problems == []
    assert posts[0].title == "tempergraph 0.12.0: Record title"
    assert posts[0].summary == "record summary"


def test_an_older_version_with_a_record_and_no_content_reports_nothing(scratch) -> None:
    # SBD-AC10, AC 3
    scratch("0.10.0", [entry("E1")], None, {"date": "2025-01-02", "title": "old", "intro": "i", "summary": "s"})
    posts, problems = scratch.run()
    assert problems == []
    assert posts[0].title == "tempergraph 0.10.0: Old"


def test_a_version_with_no_record_leaves_no_post_and_no_problem(scratch) -> None:
    # SBD-AC11, AC 3
    scratch("0.12.0", [entry("E1")], content())
    posts, problems = scratch.run()
    assert posts == [] and problems == []


@pytest.mark.parametrize("upgrade", [
    [{"ids": ["E1"]}],
    [{"ids": ["E1"], "text": 5}],
    ["a step that is not an object"],
    [{"text": "Do it.", "ids": "E1"}],
])
def test_an_upgrade_step_with_no_text_is_a_problem_and_not_a_crash(scratch, upgrade) -> None:
    # SBD-AC8, SBD-AC9, AC 3
    scratch("0.12.0", [entry("E1")], content(upgrade=upgrade), {"date": "2026-01-02"})
    posts, problems = scratch.run()
    assert any("0.12.0" in p and "release.upgrade" in p for p in problems)
    assert len(posts) == 1


def test_a_highlight_that_is_not_a_text_is_a_problem_and_not_a_crash(scratch) -> None:
    # SBD-AC8, SBD-AC9, AC 3
    scratch("0.12.0", [entry("E1")], content(highlights=["Fine.", 5, None]), {"date": "2026-01-02"})
    posts, problems = scratch.run()
    assert any("0.12.0" in p and "highlight" in p for p in problems)
    assert len(posts) == 1


@pytest.mark.parametrize("date", ["", None, 5])
def test_a_date_that_is_not_a_text_counts_as_no_date(scratch, date) -> None:
    # SBD-AC11, AC 3
    scratch("0.12.0", [entry("E1")], content(), {"date": date})
    posts, problems = scratch.run()
    assert posts == [] and problems == []
