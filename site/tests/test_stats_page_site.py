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
NUM = r"\d+(?:\.\d+)?"
INLINE = rf"--n:{NUM};--d:{NUM}|--a:{NUM};--b:{NUM};--d:{NUM}"  # lengths only; colours stay in classes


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
        words = set(re.findall(r"[a-zA-Z-]+", rest.lower())) - neutral - {"calc", "clamp", "min", "max", "color-mix", "in", "srgb"}
        assert not words, f"{prop}: {value}"
    out, _ = built
    main = main_of(out / "stats" / "index.html")
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(", main)
    styles = re.findall(r'style="([^"]*)"', main)
    assert styles
    for style in styles:
        assert re.fullmatch(INLINE, style), style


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
    # RSP-AC20
    out, _ = built
    main = main_of(out / "stats" / "index.html")
    assert "<script" not in main.lower()
    assert " onclick=" not in main and " onload=" not in main and "hidden" not in main and "<form" not in main
    committed = json.loads(site_build.STATS_DATA.read_text(encoding="utf-8"))
    versions = committed["groups"]["engine_versions"]
    big = [v for v, g in versions.items() if g["runs"] >= 10]
    assert main.count('class="kpi"') == 5
    assert len(re.findall(r'<table class="heatmap"', main)) == 2 + len(big)
    assert len(re.findall(r'<h4 id="friction-', main)) == 2 + len(versions)
    assert main.count('class="stack-bar"') == 4
    assert main.count('<span class="col"') == len(versions)


def test_every_anchor_of_the_page_matches_an_id_and_the_opening_section_links_the_new_views(
    built: tuple[Path, list[str]],
) -> None:
    # RSP-AC32, RSP-AC33, AC 5
    out, problems = built
    main = main_of(out / "stats" / "index.html")
    ids = set(re.findall(r'\bid="([^"]+)"', main))
    fragments = re.findall(r'href="#([^"]+)"', main)
    assert fragments and set(fragments) <= ids
    opening = main.split("<section", 1)[0]
    wanted = {"stats-friction", "stats-versions", "stats-method", "stats-tables"}
    assert {f for f in re.findall(r'href="#([^"]+)"', opening)} >= wanted
    assert wanted <= ids
    assert [p for p in problems if "stats/" in p and "#" in p] == []


def test_the_head_text_and_the_listing_line_name_the_new_views(built: tuple[Path, list[str]]) -> None:
    # RSP-AC33, AC 5
    out, _ = built
    head = (out / "stats" / "index.html").read_text(encoding="utf-8").split("</head>", 1)[0]
    description = re.search(r'<meta name="description" content="([^"]*)"', head)
    og = re.search(r'<meta property="og:description" content="([^"]*)"', head)
    listing = (out / "llms.txt").read_text(encoding="utf-8").splitlines()
    line = next(entry for entry in listing if f"({SITE_URL}stats/)" in entry)
    assert description and og
    for said in (description.group(1), og.group(1), line):
        assert "friction by step and kind" in said, said
        assert "engine version" in said, said
        assert "where an operator steps in" in said, said


def test_the_inline_styles_stay_the_bar_lengths_with_the_new_tables(built: tuple[Path, list[str]]) -> None:
    # RSP-AC18, AC 3
    out, _ = built
    main = main_of(out / "stats" / "index.html")
    assert 'id="stats-versions"' in main and 'id="stats-friction"' in main
    assert 'class="heat-' in main and 'class="hm-' in main
    for style in re.findall(r'style="([^"]*)"', main):
        assert re.fullmatch(INLINE, style), style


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


def test_a_version_lacking_friction_or_a_figure_fails_the_build_naming_the_field(
    run_main: Callable[[Path], tuple[int, str]], tmp_path: Path, make_data: Make, write_json: Callable[..., Path]
) -> None:
    # RSP-AC35, AC 5
    data = make_data()
    del data["groups"]["engine_versions"]["0.1.0"]["friction"]
    code, err = run_main(write_json(tmp_path, data))
    assert code == 1
    assert "site: data/run-stats.json: lacks field groups.engine_versions.0.1.0.friction" in err.splitlines()
    data = make_data()
    del data["groups"]["engine_versions"]["0.2.0"]["finished_without_operator_stop"]
    code, err = run_main(write_json(tmp_path, data))
    assert code == 1
    assert "site: data/run-stats.json: lacks field groups.engine_versions.0.2.0.finished_without_operator_stop" in err.splitlines()


def _page(rel: str, body: str = "", canonical: str | None = None, head_extra: str = "") -> str:
    """An indexable page of a small site, with the head `seo()` reads, as it stands after the build."""
    url = SITE_URL + rel.removesuffix("index.html")
    return (
        "<!doctype html><html><head>"
        f"<title>{rel}</title>"
        f'<meta name="description" content="The page {rel}.">'
        f'<link rel="canonical" href="{canonical or url}">'
        f'<meta property="og:title" content="{rel}">'
        f'<meta property="og:description" content="The page {rel}.">'
        f'<meta property="og:url" content="{url}">'
        f"{head_extra}</head><body><main>{body}</main></body></html>"
    )


@pytest.fixture
def small_site(tmp_path: Path) -> Callable[..., Path]:
    """Write a small built site (two indexable pages and an `llms.txt` that links both) and return its folder."""

    def write(pages: dict[str, str] | None = None, llms: str | None = None) -> Path:
        out = tmp_path / "small"
        files = {"index.html": _page("index.html"), "other/index.html": _page("other/index.html", '<h2 id="top">Top</h2>')}
        files.update(pages or {})
        for rel, text in files.items():
            (out / rel).parent.mkdir(parents=True, exist_ok=True)
            (out / rel).write_text(text, encoding="utf-8")
        text = llms if llms is not None else f"- [Home]({SITE_URL})\n- [Other]({SITE_URL}other/)\n"
        (out / "llms.txt").write_text(text, encoding="utf-8")
        return out

    return write


def _problems(out: Path) -> list[str]:
    return site_build.check(out.resolve(), SITE_URL) + site_build.seo(out, SITE_URL)


def test_the_small_site_of_the_fixture_has_no_problem(small_site: Callable[..., Path]) -> None:
    # SBD-AC1, SBD-AC2, SBD-AC3, SBD-AC4, SBD-AC5, SBD-AC6, AC 5 (the baseline of the tests below)
    assert _problems(small_site()) == []


def test_sbd_ac1_a_placeholder_left_unfilled_is_reported_with_its_page(small_site: Callable[..., Path]) -> None:
    # SBD-AC1, AC 5
    out = small_site({"other/index.html": _page("other/index.html", "<p>{site}</p>")})
    found = _problems(out)
    assert any("other/index.html" in p and "{site}" in p for p in found), found
    assert _problems(small_site({"other/index.html": _page("other/index.html", "<p>filled</p>")})) == []


def test_sbd_ac2_a_link_to_a_file_not_written_is_reported_with_page_and_link(small_site: Callable[..., Path]) -> None:
    # SBD-AC2, AC 5
    found = _problems(small_site({"index.html": _page("index.html", '<a href="missing/">gone</a>')}))
    assert any("index.html" in p and "missing/" in p for p in found), found
    kept = _page("index.html", '<a href="other/">folder</a> <a href="mailto:someone@example.org">mail</a>')
    assert _problems(small_site({"index.html": kept})) == []


def test_sbd_ac3_a_fragment_matching_no_id_is_reported_with_page_and_fragment(small_site: Callable[..., Path]) -> None:
    # SBD-AC3, AC 5
    found = _problems(small_site({"index.html": _page("index.html", '<a href="other/#nothing">x</a>')}))
    assert any("index.html" in p and "#nothing" in p for p in found), found
    assert _problems(small_site({"index.html": _page("index.html", '<a href="other/#top">x</a>')})) == []


def test_sbd_ac4_a_script_from_another_host_is_reported_with_page_and_address(small_site: Callable[..., Path]) -> None:
    # SBD-AC4, AC 5
    address = "https://cdn.example.org/x.js"
    found = _problems(small_site({"index.html": _page("index.html", f'<script src="{address}"></script>')}))
    assert any("index.html" in p and address in p for p in found), found
    assert _problems(small_site({"index.html": _page("index.html", '<a href="https://example.org/">out</a>')})) == []


def test_sbd_ac5_a_canonical_naming_another_address_is_reported(small_site: Callable[..., Path]) -> None:
    # SBD-AC5, AC 5
    wrong = _page("other/index.html", canonical=SITE_URL + "elsewhere/")
    found = _problems(small_site({"other/index.html": wrong}))
    assert any("other/index.html" in p and "canonical" in p for p in found), found
    hidden = '<!doctype html><html><head><title>Hidden</title><meta name="robots" content="noindex"></head><body></body></html>'
    assert _problems(small_site({"hidden/index.html": hidden})) == []


def test_sbd_ac6_an_indexable_page_not_in_llms_txt_is_reported(small_site: Callable[..., Path]) -> None:
    # SBD-AC6, AC 5
    found = _problems(small_site(llms=f"- [Home]({SITE_URL})\n"))
    assert any(p.startswith("other/index.html") and "not listed in llms.txt" in p for p in found), found
    post = {"blog/post/index.html": _page("blog/post/index.html")}
    assert _problems(small_site(post)) == []


def test_sbd_ac7_a_problem_is_printed_on_the_error_stream_and_fails_the_build(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], small_site: Callable[..., Path]
) -> None:
    # SBD-AC7, AC 5
    faulty = small_site({"index.html": _page("index.html", '<a href="missing/">gone</a>')})
    monkeypatch.setattr(site_build, "build", lambda out, url: _problems(faulty))
    monkeypatch.setattr(sys, "argv", ["build.py", "--out", str(faulty)])
    assert site_build.main() == 1
    captured = capsys.readouterr()
    lines = captured.err.splitlines()
    assert len(lines) == 1 and lines[0].startswith("site: ") and "missing/" in lines[0]
    assert "site: built" not in captured.out

    clean = small_site()
    monkeypatch.setattr(site_build, "build", lambda out, url: _problems(clean))
    monkeypatch.setattr(sys, "argv", ["build.py", "--out", str(clean)])
    assert site_build.main() == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    assert captured.out.startswith("site: built")


def test_the_committed_file_is_the_one_the_build_reads() -> None:
    # RSP-AC21, AC 5
    assert site_build.STATS_DATA == SITE / "data" / "run-stats.json"
    assert json.loads(site_build.STATS_DATA.read_text(encoding="utf-8"))["format"]["name"] == "tempergraph-run-stats"
