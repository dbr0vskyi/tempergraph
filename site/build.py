#!/usr/bin/env python3
"""Build the project site: python site/build.py [--out DIR] [--site-url URL]

Writes a static site from `site/` into `--out` (default `_site` at the repository root), ready for GitHub Pages:

- fills `<!-- include: NAME -->` with `site/_partials/NAME.html` and replaces `{root}` (the relative way back to
  the site root; an absolute path in `404.html`, which Pages serves at any depth) and `{site}` (the site's URL);
- marks the header link whose `data-key` matches the page's `tg-section` meta with `aria-current="page"`;
- copies `site/assets/` and the shared images from the repository's `assets/` (logo, social preview, the flow
  diagram the README also shows), so the site and the README never carry two copies;
- writes `robots.txt`, `llms.txt`, `sitemap.xml` and `.nojekyll`;
- then checks the result and exits 1 on any problem: a local link or image that resolves to no file, a `#fragment`
  with no matching id, a placeholder left unfilled, or a stylesheet, script or image loaded from another host.

Standard library only. Preview with: python site/build.py && python -m http.server -d _site
"""

from __future__ import annotations

import argparse
import html.parser
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urlparse

SITE = Path(__file__).resolve().parent
REPO = SITE.parent
PARTIALS = SITE / "_partials"
SHARED = ("logo.svg", "social-preview.png", "how-it-works-light.svg", "how-it-works-dark.svg")
DEFAULT_URL = "https://dbr0vskyi.github.io/tempergraph/"
INCLUDE = re.compile(r"<!--\s*include:\s*([a-z0-9-]+)\s*-->")
SECTION = re.compile(r'<meta name="tg-section" content="([a-z0-9-]+)">')


def pages() -> list[Path]:
    return sorted(p for p in SITE.rglob("*.html") if PARTIALS not in p.parents)


def render(page: Path, site_url: str) -> str:
    rel = page.relative_to(SITE)
    if rel.name == "404.html":
        root = urlparse(site_url).path or "/"
    else:
        root = "../" * (len(rel.parts) - 1)
    text = page.read_text(encoding="utf-8")
    text = INCLUDE.sub(lambda m: (PARTIALS / f"{m.group(1)}.html").read_text(encoding="utf-8").rstrip("\n"), text)
    section = SECTION.search(text)
    if section:
        key = section.group(1)
        text = text.replace(f'data-key="{key}"', f'data-key="{key}" aria-current="page"', 1)
    return text.replace("{root}", root).replace("{site}", site_url)


class Refs(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.links: list[tuple[str, str, str]] = []  # (tag, attribute, value)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if value is None:
                continue
            if name == "id":
                self.ids.add(value)
            if name in ("href", "src") or (name == "content" and tag == "meta" and value.startswith("http")):
                self.links.append((tag, name, value))


def check(out: Path, site_url: str) -> list[str]:
    problems: list[str] = []
    parsed: dict[Path, Refs] = {}
    for page in sorted(out.rglob("*.html")):
        refs = Refs()
        text = page.read_text(encoding="utf-8")
        refs.feed(text)
        parsed[page] = refs
        for left in ("{root}", "{site}", "<!-- include"):
            if left in text:
                problems.append(f"{page.relative_to(out)}: unfilled placeholder {left!r}")
    base = urlparse(site_url).path or "/"
    for page, refs in parsed.items():
        name = page.relative_to(out)
        for tag, attr, value in refs.links:
            url = urlparse(value)
            if url.scheme in ("mailto", "data"):
                continue
            if url.scheme in ("http", "https"):
                same = value.startswith(site_url)
                if not same and tag in ("script", "img", "source", "link", "iframe"):
                    problems.append(f"{name}: <{tag}> loads from another host: {value}")
                continue
            if url.path.startswith("/"):
                if not url.path.startswith(base):
                    problems.append(f"{name}: absolute path outside the site: {value}")
                    continue
                target = out / url.path[len(base):]
            elif url.path:
                target = (page.parent / url.path).resolve()
            else:
                target = page
            if target.is_dir():
                target = target / "index.html"
            if not target.exists():
                problems.append(f"{name}: {attr}={value!r} resolves to no file")
                continue
            if url.fragment and target.suffix == ".html":
                ids = parsed[target.resolve()].ids
                if url.fragment not in ids:
                    problems.append(f"{name}: #{url.fragment} has no matching id in {target.resolve().relative_to(out)}")
    return problems


def build(out: Path, site_url: str) -> list[str]:
    if not site_url.endswith("/"):
        site_url += "/"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for page in pages():
        dest = out / page.relative_to(SITE)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(render(page, site_url), encoding="utf-8")
    shutil.copytree(SITE / "assets", out / "assets")
    for name in SHARED:
        shutil.copy2(REPO / "assets" / name, out / "assets" / name)
    for name in ("robots.txt", "llms.txt"):
        (out / name).write_text((SITE / name).read_text(encoding="utf-8").replace("{site}", site_url), encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    urls = []
    for page in pages():
        rel = page.relative_to(SITE).as_posix()
        if rel == "404.html":
            continue
        urls.append(site_url + rel.removesuffix("index.html"))
    rows = "\n".join(f"  <url><loc>{u}</loc></url>" for u in urls)
    (out / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}\n</urlset>\n',
        encoding="utf-8",
    )
    return check(out.resolve(), site_url)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=REPO / "_site")
    ap.add_argument("--site-url", default=DEFAULT_URL)
    args = ap.parse_args()
    problems = build(args.out, args.site_url)
    for p in problems:
        print(f"site: {p}", file=sys.stderr)
    if problems:
        return 1
    print(f"site: built {len(pages())} pages into {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
