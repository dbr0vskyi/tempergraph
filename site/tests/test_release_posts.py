"""Tests of the blog's release posts (`site/build.py`): written content, folded full notes, build checks (SBD-B8, SBD-AC8)."""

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
    now = re.sub(r"\?v=[0-9a-f]+", "", page(out, "0.10.0"))
    assert now == (SITE / "tests" / "fixtures" / "release-0-10-0.page").read_text(encoding="utf-8")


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
