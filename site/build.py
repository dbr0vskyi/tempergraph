#!/usr/bin/env python3
"""Build the project site: python site/build.py [--out DIR] [--site-url URL]

Writes a static site from `site/` into `--out` (default `_site` at the repository root), ready for GitHub Pages:

- fills `<!-- include: NAME -->` with `site/_partials/NAME.html` and replaces `{root}` (the relative way back to
  the site root; an absolute path in `404.html`, which Pages serves at any depth) and `{site}` (the site's URL);
- marks the header link whose `data-key` matches the page's `tg-section` meta with `aria-current="page"`;
- copies `site/assets/` and the shared images from the repository's `assets/` (logo, social preview, the flow
  diagram the README also shows), so the site and the README never carry two copies;
- writes the blog: one post per engine release, generated from the engine's change notes
  (`plugins/tempergraph/engine/src/tempergraph/data/changelog/*.json`) and dated in `site/blog/releases.json`,
  one post per article in `site/_posts/`, the index `blog/index.html` and the full-text feed `blog/rss.xml`, all
  laid out by `site/_layouts/`; `<!-- blog: latest -->` on a page lists the newest posts;
- fills `{stat:NAME}` with a count taken from the repository at build time (see `stats()`);
- writes `robots.txt`, `llms.txt`, `sitemap.xml` and `.nojekyll`;
- then checks the result and exits 1 on any problem: a local link or image that resolves to no file, a `#fragment`
  with no matching id, a placeholder left unfilled, a stylesheet, script or image loaded from another host, an
  engine release with change notes and no date in `site/blog/releases.json`, or a page whose search and agent
  metadata has fallen behind (see `seo()`).

Standard library only. Preview with: python site/build.py && python -m http.server -d _site
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import html.parser
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urlparse

SITE = Path(__file__).resolve().parent
REPO = SITE.parent
PARTIALS = SITE / "_partials"
LAYOUTS = SITE / "_layouts"
POSTS = SITE / "_posts"
RELEASES = SITE / "blog" / "releases.json"
CHANGELOG = REPO / "plugins" / "tempergraph" / "engine" / "src" / "tempergraph" / "data" / "changelog"
HIDDEN = (PARTIALS, LAYOUTS, POSTS)
LATEST = 3
SHARED = ("logo.svg", "social-preview.png", "how-it-works-light.svg", "how-it-works-dark.svg")
DEFAULT_URL = "https://tempergraph.dev/"
INCLUDE = re.compile(r"<!--\s*include:\s*([a-z0-9-]+)\s*-->")
SECTION = re.compile(r'<meta name="tg-section" content="([a-z0-9-]+)">')


def pages() -> list[Path]:
    return sorted(p for p in SITE.rglob("*.html") if not any(h in p.parents for h in HIDDEN))


def render(page: Path, site_url: str, text: str | None = None) -> str:
    """Render a page of the site; `page` is where it sits (under SITE), `text` its source when it has no file."""
    rel = page.relative_to(SITE)
    if rel.name == "404.html":
        root = urlparse(site_url).path or "/"
    else:
        root = "../" * (len(rel.parts) - 1)
    if text is None:
        text = page.read_text(encoding="utf-8")
    text = INCLUDE.sub(lambda m: (PARTIALS / f"{m.group(1)}.html").read_text(encoding="utf-8").rstrip("\n"), text)
    section = SECTION.search(text)
    if section:
        key = section.group(1)
        text = text.replace(f'data-key="{key}"', f'data-key="{key}" aria-current="page"', 1)
    return text.replace("{root}", root).replace("{site}", site_url)


# Blog -------------------------------------------------------------------------------------------------------------

KINDS = {  # change-note kind -> heading, in the order a release post shows them
    "added": "New",
    "behaviour": "Behaviour changes",
    "tightened": "Tightened",
    "changed": "Changed",
    "executor": "Executors",
}
FRONT = re.compile(r"\A<!--\n(.*?)\n-->\n", re.S)


class Post:
    def __init__(self, slug: str, title: str, date: dt.date, summary: str, body: str, kind: str) -> None:
        self.slug, self.title, self.date, self.summary, self.body, self.kind = slug, title, date, summary, body, kind

    @property
    def path(self) -> str:
        return f"blog/{self.slug}/"


def inline(text: str) -> str:
    """Escape a change note and turn its `code` spans into <code>."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(text, quote=False))


def release_posts(problems: list[str]) -> list[Post]:
    meta = json.loads(RELEASES.read_text(encoding="utf-8"))
    posts = []
    for path in sorted(CHANGELOG.glob("*.json")):
        notes = json.loads(path.read_text(encoding="utf-8"))
        version, entries = notes["engine_version"], notes["entries"]
        if not entries:
            continue
        info = meta.get(version)
        if not info or "date" not in info:
            problems.append(f"blog: engine {version} has change notes and no date in {RELEASES.relative_to(REPO)}")
            continue
        counts = []
        body = [f"<p>{inline(info['intro'])}</p>"] if info.get("intro") and info.get("summary") else []
        for kind, heading in KINDS.items():
            group = [e for e in entries if e["kind"] == kind]
            if not group:
                continue
            counts.append(f"{len(group)} {heading.lower() if kind != 'added' else 'new'}")
            body.append(f"<h2>{heading}</h2>")
            for e in group:
                extra = ""
                if e.get("breaking"):
                    extra += ' <span class="tag prog">breaking</span>'
                body.append(f'<h3><code>{html.escape(e["subject"])}</code>{extra}</h3>')
                body.append(f"<p>{inline(e['note'])}</p>")
                mig = e.get("migrate", {})
                if mig.get("action", "none") != "none":
                    reason = f": {inline(mig['reason'])}" if mig.get("reason") else ""
                    body.append(f'<p class="note">Migration: <strong>{html.escape(mig["action"])}</strong>{reason}</p>')
        unknown = sorted({e["kind"] for e in entries} - set(KINDS))
        if unknown:
            problems.append(f"blog: engine {version} has change-note kinds the blog does not show: {unknown}")
        body.append(
            f'<p class="note">The engine reads these notes itself: <code>tempergraph update --check</code> shows them '
            f'before an update. Source: <a href="https://github.com/dbr0vskyi/tempergraph/blob/main/'
            f'{path.relative_to(REPO).as_posix()}">{path.name}</a>.</p>'
        )
        title = f"tempergraph {version}" + (f": {info['title']}" if info.get("title") else "")
        summary = info.get("summary") or info.get("intro") or f"Engine {version}: " + ", ".join(counts) + "."
        posts.append(Post(f"release-{version.replace('.', '-')}", title, dt.date.fromisoformat(info["date"]),
                          summary, "\n".join(body), "Release"))
    return posts


def article_posts(problems: list[str]) -> list[Post]:
    posts = []
    for path in sorted(POSTS.glob("*.html")):
        text = path.read_text(encoding="utf-8")
        front = FRONT.match(text)
        if not front:
            problems.append(f"blog: {path.relative_to(REPO)} starts with no <!-- title/date/summary --> block")
            continue
        fields = dict(line.split(": ", 1) for line in front.group(1).splitlines() if ": " in line)
        missing = [k for k in ("title", "date", "summary") if k not in fields]
        if missing:
            problems.append(f"blog: {path.relative_to(REPO)} lacks {', '.join(missing)}")
            continue
        posts.append(Post(path.stem, fields["title"], dt.date.fromisoformat(fields["date"]), fields["summary"],
                          text[front.end():].strip(), "Article"))
    return posts


def human(date: dt.date) -> str:
    return f"{date.day} {date:%B %Y}"


def fill(layout: str, values: dict[str, str]) -> str:
    text = (LAYOUTS / layout).read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def post_list(posts: list[Post]) -> str:
    rows = []
    for p in posts:
        rows.append(
            f'<li class="post-row"><a href="{{root}}{p.path}index.html"><span class="post-meta">'
            f'<time datetime="{p.date.isoformat()}">{human(p.date)}</time> · {p.kind}</span>'
            f"<strong>{html.escape(p.title)}</strong><span>{html.escape(p.summary)}</span></a></li>"
        )
    return '<ul class="post-list">\n' + "\n".join(rows) + "\n</ul>"


def blog(out: Path, site_url: str) -> tuple[list[Post], list[str]]:
    problems: list[str] = []
    posts = sorted(release_posts(problems) + article_posts(problems), key=lambda p: (p.date, p.kind == "Article"),
                   reverse=True)
    for p in posts:
        values = {"title": html.escape(p.title), "summary": html.escape(p.summary), "date": p.date.isoformat(),
                  "date_human": human(p.date), "kind": p.kind, "slug": p.slug, "body": p.body}
        page = SITE / p.path / "index.html"
        dest = out / p.path / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(render(page, site_url, fill("post.html", values)), encoding="utf-8")
    page = SITE / "blog" / "index.html"
    (out / "blog").mkdir(parents=True, exist_ok=True)
    (out / "blog" / "index.html").write_text(render(page, site_url, fill("blog.html", {"posts": post_list(posts)})),
                                             encoding="utf-8")
    (out / "blog" / "rss.xml").write_text(feed(posts, site_url), encoding="utf-8")
    return posts, problems


def feed(posts: list[Post], site_url: str) -> str:
    """RSS 2.0 with every post in full; links in a body are made absolute, since a reader shows it off the site."""
    items = []
    for p in posts:
        body = render(SITE / p.path / "index.html", site_url, p.body)
        body = re.sub(r'(href|src)="(?!https?:|mailto:|#)((?:\.\./)*)', rf'\1="{site_url}', body)
        when = dt.datetime.combine(p.date, dt.time(12, 0), tzinfo=dt.UTC)
        items.append(
            "  <item>\n"
            f"    <title>{html.escape(p.title)}</title>\n"
            f"    <link>{site_url}{p.path}</link>\n"
            f'    <guid isPermaLink="true">{site_url}{p.path}</guid>\n'
            f"    <pubDate>{when:%a, %d %b %Y %H:%M:%S} +0000</pubDate>\n"
            f"    <category>{p.kind}</category>\n"
            f"    <description>{html.escape(p.summary)}</description>\n"
            f"    <content:encoded><![CDATA[{body.replace(']]>', ']]]]><![CDATA[>')}]]></content:encoded>\n"
            "  </item>"
        )
    newest = posts[0].date if posts else dt.date.today()
    built = dt.datetime.combine(newest, dt.time(12, 0), tzinfo=dt.UTC)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/">\n'
        "<channel>\n"
        "  <title>tempergraph blog</title>\n"
        f"  <link>{site_url}blog/</link>\n"
        f'  <atom:link href="{site_url}blog/rss.xml" rel="self" type="application/rss+xml"/>\n'
        "  <description>Engine releases and articles from tempergraph, tempered rails for AI workflows.</description>\n"
        "  <language>en</language>\n"
        f"  <lastBuildDate>{built:%a, %d %b %Y %H:%M:%S} +0000</lastBuildDate>\n"
        + "\n".join(items) + "\n</channel>\n</rss>\n"
    )


def stats() -> dict[str, str]:
    """Counts the home page shows, taken from the repository so they never go stale."""
    plugins = REPO / "plugins"
    tests = sum(len(re.findall(r"^\s*(?:async )?def test_", p.read_text(encoding="utf-8"), re.M))
                for p in plugins.rglob("test_*.py") if "tests" in p.parts and not any("fixture" in x for x in p.parts))
    releases = sum(1 for p in CHANGELOG.glob("*.json") if json.loads(p.read_text(encoding="utf-8"))["entries"])
    engine = json.loads((CHANGELOG.parent / "release.json").read_text(encoding="utf-8"))["engine_version"]
    return {
        "engine": engine,
        "releases": str(releases),
        "specs": str(sum(1 for _ in plugins.glob("*/docs/specs/*.spec.md"))),
        "adrs": str(sum(1 for _ in plugins.glob("*/docs/adr/*.adr.md"))),
        "tests": f"{tests:,}",
        "packages": str(sum(1 for _ in plugins.glob("*/tempergraph.json"))),
    }


def fill_page(text: str, posts: list[Post], counts: dict[str, str]) -> str:
    text = text.replace("<!-- blog: latest -->", post_list(posts[:LATEST]))
    return re.sub(r"\{stat:([a-z]+)\}", lambda m: counts.get(m.group(1), m.group(0)), text)


def meta(text: str, attr: str, name: str) -> str | None:
    m = re.search(rf'<meta {attr}="{re.escape(name)}" content="([^"]*)">', text)
    return m.group(1) if m else None


def seo(out: Path, site_url: str) -> list[str]:
    """What search engines and AI agents read must keep up with the pages.

    Every indexable page has a title, a description, a canonical URL that is its own address, and Open Graph
    title, description and URL matching it; every page outside the blog's posts is listed in llms.txt (the
    blog index stands for its posts). The sitemap and the feed are generated, so they cannot fall behind.
    """
    problems = []
    llms = (out / "llms.txt").read_text(encoding="utf-8")
    for page in sorted(out.rglob("*.html")):
        rel = page.relative_to(out).as_posix()
        text = page.read_text(encoding="utf-8")
        if 'name="robots" content="noindex"' in text:
            continue
        url = site_url + rel.removesuffix("index.html")
        canonical = re.search(r'<link rel="canonical" href="([^"]*)">', text)
        if not re.search(r"<title>[^<]+</title>", text):
            problems.append(f"{rel}: no <title>")
        if not meta(text, "name", "description"):
            problems.append(f"{rel}: no meta description")
        if not canonical or canonical.group(1) != url:
            problems.append(f"{rel}: canonical is {canonical.group(1) if canonical else None!r}, not {url!r}")
        for prop in ("og:title", "og:description"):
            if not meta(text, "property", prop):
                problems.append(f"{rel}: no {prop}")
        if meta(text, "property", "og:url") != url:
            problems.append(f"{rel}: og:url is not {url!r}")
        if (not rel.startswith("blog/") or rel == "blog/index.html") and f"({url})" not in llms:
            problems.append(f"{rel}: not listed in llms.txt as ({url})")
    return problems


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
        for left in ("{root}", "{site}", "<!-- include", "<!-- blog:", "{stat:", "{{"):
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
    posts, problems = blog(out, site_url)
    counts = stats()
    for page in pages():
        dest = out / page.relative_to(SITE)
        dest.parent.mkdir(parents=True, exist_ok=True)
        text = fill_page(page.read_text(encoding="utf-8"), posts, counts)
        dest.write_text(render(page, site_url, text), encoding="utf-8")
    shutil.copytree(SITE / "assets", out / "assets")
    for name in SHARED:
        shutil.copy2(REPO / "assets" / name, out / "assets" / name)
    for name in ("robots.txt", "llms.txt"):
        (out / name).write_text((SITE / name).read_text(encoding="utf-8").replace("{site}", site_url), encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    urls = []
    for page in sorted(out.rglob("*.html")):
        rel = page.relative_to(out).as_posix()
        if rel == "404.html":
            continue
        urls.append(site_url + rel.removesuffix("index.html"))
    rows = "\n".join(f"  <url><loc>{u}</loc></url>" for u in urls)
    (out / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}\n</urlset>\n',
        encoding="utf-8",
    )
    return problems + check(out.resolve(), site_url) + seo(out, site_url)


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
    print(f"site: built {sum(1 for _ in args.out.rglob('*.html'))} pages into {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
