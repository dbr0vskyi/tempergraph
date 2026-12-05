"""Tests of the run statistics page inside the whole site build (`site/build.py`, `site/stats/index.html`).

Each test carries the criterion of `run-statistics-page.spec.md` it proves and the `AC <n>` of the task.
A whole-site build runs the engine's `help --json` from source (`site/docsgen.py`), as the Pages job does, so these
tests need the engine's development environment.
"""

from __future__ import annotations

import ast
import importlib.util
import json
import re
import socket
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
import statspage

SITE = Path(__file__).resolve().parents[1]
SITE_URL = "https://tempergraph.dev/"
CSS = SITE / "assets" / "site.css"
Make = Callable[..., dict[str, Any]]


def _load_build() -> Any:
    spec = importlib.util.spec_from_file_location("site_build", SITE / "build.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["site_build"] = module
    spec.loader.exec_module(module)
    return module


site_build = _load_build()


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, list[str]]:
    out = tmp_path_factory.mktemp("site") / "_site"
    problems = site_build.build(out, SITE_URL)
    return out, problems


def main_of(page: Path) -> str:
    text = page.read_text(encoding="utf-8")
    found = re.search(r"<main\b[^>]*>(.*?)</main>", text, re.DOTALL)
    assert found
    return found.group(1)


def css_block() -> str:
    text = CSS.read_text(encoding="utf-8")
    found = re.search(r"/\* Run statistics page \*/(.*?)/\* End of run statistics page \*/", text, re.DOTALL)
    assert found, "the stylesheet holds no block for the run statistics page"
    return found.group(1)


def test_the_whole_site_builds_with_the_page_and_no_problem(built: tuple[Path, list[str]]) -> None:
    # RSP-AC23, AC 5
    out, problems = built
    # An engine release with change notes and no date in `site/blog/releases.json` is the blog's own check and the
    # release owner's to fix; every other check of SBD-B1 to SBD-B6 must pass for the new page.
    assert [p for p in problems if not p.startswith("blog: engine ")] == []
    page = out / "stats" / "index.html"
    assert page.is_file()
    assert "{{" not in page.read_text(encoding="utf-8")
    assert f"({SITE_URL}stats/)" in (out / "llms.txt").read_text(encoding="utf-8")


def test_the_header_links_the_page_and_marks_it_on_the_page_itself(built: tuple[Path, list[str]]) -> None:
    # RSP-AC23, AC 5
    out, _ = built
    home = (out / "index.html").read_text(encoding="utf-8")
    assert '<a href="stats/index.html" data-key="stats">' in home
    assert "aria-current" not in re.search(r'<a href="stats/index.html"[^>]*>', home).group(0)  # type: ignore[union-attr]
    stats = (out / "stats" / "index.html").read_text(encoding="utf-8")
    assert '<a href="../stats/index.html" data-key="stats" aria-current="page">' in stats
    assert 'name="tg-section" content="stats"' in stats


def test_the_styles_set_colours_by_tokens_only(built: tuple[Path, list[str]]) -> None:
    # RSP-AC18, AC 4
    block = css_block()
    assert "var(--" in block
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(|\bhwb\(|\blab\(|\blch\(|\boklch\(|\bcolor\(", block)
    colour_props = r"(?:^|;|\{)\s*(color|background(?:-color)?|border(?:-(?:top|right|bottom|left))?(?:-color)?|outline(?:-color)?|fill|stroke|box-shadow)\s*:([^;}]*)"
    neutral = {"solid", "dashed", "dotted", "none", "transparent", "currentcolor", "inherit", "auto", "inset", "initial"}
    for prop, value in re.findall(colour_props, block):
        rest = re.sub(r"var\(--[a-z0-9-]+\)", " ", value)
        rest = re.sub(r"-?\d*\.?\d+(?:px|em|rem|%|vw|vh)?", " ", rest)
        words = set(re.findall(r"[a-zA-Z-]+", rest.lower())) - neutral - {"calc", "clamp", "min", "max"}
        assert not words, f"{prop}: {value}"
    out, _ = built
    main = main_of(out / "stats" / "index.html")
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(", main)
    styles = re.findall(r'style="([^"]*)"', main)
    assert styles
    for style in styles:
        assert re.fullmatch(r"--n:\d+;--d:\d+", style), style


def test_nothing_is_loaded_from_outside_the_site(built: tuple[Path, list[str]]) -> None:
    # RSP-AC19, AC 4
    def outside(address: str) -> bool:
        return bool(re.match(r"(?:https?:)?//", address.strip())) and not address.strip().startswith(SITE_URL)

    out, _ = built
    page = (out / "stats" / "index.html").read_text(encoding="utf-8")
    loaded = re.findall(r'<(?:script|img|iframe|source|video|audio|embed|object|track)\b[^>]*?\bsrc="([^"]*)"', page)
    loaded += re.findall(r'<link\b[^>]*?\bhref="([^"]*)"', page)
    loaded += [u for s in re.findall(r'\bsrcset="([^"]*)"', page) for u in s.split()]
    assert loaded
    assert not [a for a in loaded if outside(a)]
    block = css_block()
    for address in re.findall(r"url\(\s*['\"]?([^)'\"]*)", block) + re.findall(r"@import\s+(?:url\()?['\"]?([^'\")\s;]*)", block):
        assert not outside(address), address
    assert "@import" not in block


def test_every_figure_and_table_is_in_the_markup_with_no_script(built: tuple[Path, list[str]]) -> None:
    # RSP-AC20, AC 4
    out, _ = built
    main = main_of(out / "stats" / "index.html")
    assert "<script" not in main.lower()
    assert " onclick=" not in main and " onload=" not in main and "hidden" not in main
    assert main.count('class="figure-block"') == 5
    assert len(re.findall(r"<figure\b", main)) == 2
    assert len(re.findall(r"<table\b", main)) == 2
    assert "<details" not in main


def test_the_page_is_built_from_the_file_alone_with_no_network(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # RSP-AC21, AC 5
    data = statspage.load(site_build.STATS_DATA)
    with_network = statspage.render(data)

    def refuse(*args: Any, **kwargs: Any) -> Any:
        raise OSError("the network is unreachable")

    monkeypatch.setattr(socket, "socket", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.chdir(tmp_path)  # a folder with no run store
    assert statspage.render(statspage.load(site_build.STATS_DATA)) == with_network
    tree = ast.parse(Path(statspage.__file__).read_text(encoding="utf-8"))
    imported = {n.names[0].name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import)}
    imported |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    assert not imported & {"socket", "urllib", "http", "requests", "subprocess", "tempergraph"}


@pytest.fixture
def run_main(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Iterator[Callable[[Path], tuple[int, str]]]:
    def run(data_file: Path) -> tuple[int, str]:
        monkeypatch.setattr(site_build, "STATS_DATA", data_file)
        monkeypatch.setattr(sys, "argv", ["build.py", "--out", str(tmp_path / "_out")])
        code = site_build.main()
        return code, capsys.readouterr().err

    yield run


def test_a_missing_data_file_fails_the_build_naming_the_file(run_main: Callable[[Path], tuple[int, str]], tmp_path: Path) -> None:
    # RSP-AC22, AC 5
    code, err = run_main(tmp_path / "no-such" / "run-stats.json")
    assert code == 1
    assert "site: data/run-stats.json: is missing" in err.splitlines()


def test_an_unknown_format_version_fails_the_build_naming_the_format(
    run_main: Callable[[Path], tuple[int, str]], tmp_path: Path, make_data: Make, write_json: Callable[..., Path]
) -> None:
    # RSP-AC22, AC 5
    data = make_data()
    data["format"]["version"] = 3
    code, err = run_main(write_json(tmp_path, data))
    assert code == 1
    assert "site: data/run-stats.json: has format tempergraph-run-stats version 3, the page reads tempergraph-run-stats version 2" in err


def test_a_missing_field_fails_the_build_naming_the_field(
    run_main: Callable[[Path], tuple[int, str]], tmp_path: Path, make_data: Make, write_json: Callable[..., Path]
) -> None:
    # RSP-AC22, AC 5
    data = make_data()
    del data["groups"]["all_runs"]["runs"]
    code, err = run_main(write_json(tmp_path, data))
    assert code == 1
    assert "site: data/run-stats.json: lacks field groups.all_runs.runs" in err


def test_the_committed_file_is_the_one_the_build_reads() -> None:
    # RSP-AC21, AC 5
    assert site_build.STATS_DATA == SITE / "data" / "run-stats.json"
    assert json.loads(site_build.STATS_DATA.read_text(encoding="utf-8"))["format"]["name"] == "tempergraph-run-stats"
