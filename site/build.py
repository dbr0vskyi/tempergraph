#!/usr/bin/env python3
"""Build the project site: python site/build.py [--out DIR] [--site-url URL]

Writes a static site from `site/` into `--out` (default `_site` at the repository root), ready for GitHub Pages:

- fills `<!-- include: NAME -->` with `site/_partials/NAME.html` and replaces `{root}` (the relative way back to
  the site root; an absolute path in `404.html`, which Pages serves at any depth) and `{site}` (the site's URL);
- marks the header link whose `data-key` matches the page's `tg-section` meta with `aria-current="page"`;
- adds a digest of its content to the URL of `site.css` and `site.js` (`?v=…`), so a browser that cached an
  older copy fetches the new one after a deploy;
- copies `site/assets/` and the shared images from the repository's `assets/` (logo, social preview, the flow
  diagram the README also shows), so the site and the README never carry two copies;
- writes the blog: one post per engine release, generated from the engine's change notes
  (`plugins/tempergraph/engine/src/tempergraph/data/changelog/*.json`, whose `release` gives the post's title, intro,
  summary and highlights; a written file `site/blog/releases/<version>.json` and the record's title and intro only for
  a version whose notes hold none) and dated in `site/blog/releases.json` (a version with notes and no date is left
  out, with no problem; a written file of any wrong shape is a problem that names the version and the fault, and
  the post shows only its well-formed parts),
  one post per article in `site/_posts/`, the index `blog/index.html` and the full-text feed `blog/rss.xml`, all
  laid out by `site/_layouts/`; `<!-- blog: latest -->` on a page lists the newest posts,
  `<!-- blog: articles -->` the newest ones a person wrote; every post names its
  author from `site/blog/authors.json` (release posts the automated release-notes author) and
  `<!-- author: KEY -->` on a page shows that author's card, with the photo when `site/assets/` holds it;
- writes the docs section `docs/` (see `docsgen.py`): the user guides rendered from their markdown, a CLI
  reference generated from `tempergraph help --json` with hand-written overlays, and the search index;
- fills `{stat:NAME}` with a count taken from the repository at build time (see `stats()`);
- fills `<!-- stats: page -->` (the run statistics page, `stats/`) from the committed data file
  `site/data/run-stats.json` alone (see `statspage.py`): a missing file, an unknown format or a missing field is a
  problem that names the file and the fault;
- writes `robots.txt`, `llms.txt`, `sitemap.xml` and `.nojekyll`;
- then checks the result and exits 1 on any problem: a local link or image that resolves to no file, a `#fragment`
  with no matching id, a placeholder left unfilled, a stylesheet, script or image loaded from another host, an
  release whose content is not consistent or lacks a title or an intro, or a page whose search and agent
  metadata has fallen behind (see `seo()`).

Standard library only. Preview with: python site/build.py && python -m http.server -d _site
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import html.parser
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urlparse

import docsgen
import statspage

SITE = Path(__file__).resolve().parent
REPO = SITE.parent
PARTIALS = SITE / "_partials"
LAYOUTS = SITE / "_layouts"
POSTS = SITE / "_posts"
RELEASES = SITE / "blog" / "releases.json"
WRITTEN = SITE / "blog" / "releases"  # one <version>.json of human-written release content per release
AUTHORS = SITE / "blog" / "authors.json"
CHANGELOG = REPO / "plugins" / "tempergraph" / "engine" / "src" / "tempergraph" / "data" / "changelog"
STATS_DATA = SITE / "data" / "run-stats.json"
STATS_MARKER = "<!-- stats: page -->"
HIDDEN = (PARTIALS, LAYOUTS, POSTS)
LATEST = 3
SHARED = ("logo.svg", "social-preview.png", "how-it-works-light.svg", "how-it-works-dark.svg")
DEFAULT_URL = "https://tempergraph.dev/"
# The one resource a page may load from another host: Cloudflare Web Analytics' cookieless beacon, added by the
# footer partial so every page counts visits (the site is DNS-only on Cloudflare, so nothing else sees them).
BEACON = "https://static.cloudflareinsights.com/beacon.min.js"
INCLUDE = re.compile(r"<!--\s*include:\s*([a-z0-9-]+)\s*-->")
AUTHOR_CARD = re.compile(r"<!--\s*author:\s*([a-z0-9-]+)\s*-->")
RELEASE_AUTHOR = "release-notes"
DEFAULT_AUTHOR = "yevhenii"
PYPI_FROM = (0, 7, 1)  # the first engine release published on PyPI
SECTION = re.compile(r'<meta name="tg-section" content="([a-z0-9-]+)">')
VERSIONED = ("site.css", "site.js")  # loaded by every page; their URLs carry a digest so a new build is never read stale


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
    for name in VERSIONED:
        text = text.replace(f'{{root}}assets/{name}"', f'{{root}}assets/{name}?v={digest(name)}"')
    return text.replace("{root}", root).replace("{site}", site_url)


def digest(name: str) -> str:
    return hashlib.sha256((SITE / "assets" / name).read_bytes()).hexdigest()[:10]


# Blog -------------------------------------------------------------------------------------------------------------

KINDS = {  # change-note kind -> heading, in the order a release post shows them
    "added": "New",
    "behaviour": "Behaviour changes",
    "fixed": "Fixed",
    "tightened": "Tightened",
    "changed": "Changed",
    "executor": "Executors",
}
FRONT = re.compile(r"\A<!--\n(.*?)\n-->\n", re.DOTALL)


class Post:
    def __init__(self, slug: str, title: str, date: dt.date, summary: str, body: str, kind: str, author: str,
                 tags: list[str]) -> None:
        self.slug, self.title, self.date, self.summary, self.body, self.kind = slug, title, date, summary, body, kind
        self.author, self.tags = author, tags

    @property
    def path(self) -> str:
        return f"blog/{self.slug}/"


def inline(text: str) -> str:
    """Escape a change note and turn its `code` spans into <code>."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(text, quote=False))


def rich(text: str) -> str:
    """Inline markup of written release content: `code` spans and **bold**."""
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", inline(text))


def plain(subject: str) -> str:
    """A change-note subject as a heading: first letter up, `code` kept as code."""
    return inline(subject[:1].upper() + subject[1:])


WRITTEN_FROM = (0, 11, 1)  # from this engine release on, every release needs its written content file
MAX_LINE = 200
MIN_HIGHLIGHTS = 1


def note_links(ids: list[str]) -> str:
    return ", ".join(f'<a href="#{html.escape(i)}">{html.escape(i)}</a>' for i in ids)


EMPTY_WRITTEN: dict = {"summary": "", "terms": None, "highlights": [], "groups": [], "upgrade": []}


def written_content(version: str, entries: list[dict], path: Path) -> tuple[list[str], dict]:
    """Read the written file `path` of a release: (problems, the well-formed parts of its content). A fault of any
    shape is a problem naming the version and the fault, never an exception (SBD-B9, SBD-B13)."""
    tag = f"blog: engine {version}"
    try:
        w = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        return [f"{tag}: written content is not valid JSON ({error})"], EMPTY_WRITTEN
    if not isinstance(w, dict):
        return [f"{tag}: written content is not a JSON object"], EMPTY_WRITTEN
    out = written_problems(version, entries, w)
    summary = w.get("summary")
    highlights = w.get("highlights")
    groups = []
    for g in w["groups"] if isinstance(w.get("groups"), list) else []:
        if isinstance(g, dict) and isinstance(g.get("title"), str) and isinstance(g.get("lines"), list):
            lines = [ln for ln in g["lines"] if isinstance(ln, dict) and isinstance(ln.get("id"), str)
                     and isinstance(ln.get("text"), str)]
            groups.append({"title": g["title"], "lines": lines})
    upgrade = [u for u in w["upgrade"] if isinstance(u, dict) and isinstance(u.get("text"), str)
               and isinstance(u.get("ids"), list) and all(isinstance(i, str) for i in u["ids"])] \
        if isinstance(w.get("upgrade"), list) else []
    return out, {"summary": summary if isinstance(summary, str) else "",
                 "terms": w.get("terms") if isinstance(w.get("terms"), str) else None,
                 "highlights": [h for h in highlights if isinstance(h, str)] if isinstance(highlights, list) else [],
                 "groups": groups, "upgrade": upgrade}


def written_problems(version: str, entries: list[dict], w: dict) -> list[str]:
    """What is wrong with the written content `w` (a JSON object) of a release against its change notes."""
    out, known = [], {e["id"] for e in entries}
    tag = f"blog: engine {version}"
    if not isinstance(w.get("summary"), str) or not w["summary"].strip():
        out.append(f"{tag}: written content has no summary")
    highlights = w.get("highlights")
    if not isinstance(highlights, list):
        out.append(f"{tag}: written `highlights` is not a list")
    elif len(highlights) < MIN_HIGHLIGHTS or not all(isinstance(h, str) and h.strip() for h in highlights):
        out.append(f"{tag}: written content has fewer than {MIN_HIGHLIGHTS} highlights")
    groups = w.get("groups", [])
    lines: list[tuple[str, dict]] = []
    if not isinstance(groups, list):
        out.append(f"{tag}: written `groups` is not a list")
        groups = []
    for g in groups:
        if not isinstance(g, dict):
            out.append(f"{tag}: a group of written content is not an object")
            continue
        title = g.get("title")
        if not isinstance(title, str):
            out.append(f"{tag}: a group of written content has no `title`")
        if not isinstance(g.get("lines"), list):
            out.append(f"{tag}: group {title!r} of written content has no list of `lines`")
            continue
        for ln in g["lines"]:
            if not isinstance(ln, dict):
                out.append(f"{tag}: a line in group {title!r} is not an object")
                continue
            if not isinstance(ln.get("id"), str):
                out.append(f"{tag}: a line in group {title!r} has no `id`")
            if not isinstance(ln.get("text"), str):
                out.append(f"{tag}: a line of {ln.get('id')} in group {title!r} has no `text`")
            lines.append((str(title), ln))
    for title, ln in lines:
        if len(ln.get("text") or "") > MAX_LINE:
            out.append(f"{tag}: line of {ln.get('id')} in {title!r} is over {MAX_LINE} characters")
        if isinstance(ln.get("id"), str) and ln["id"] not in known:
            out.append(f"{tag}: line names unknown note id {ln.get('id')!r}")
    seen = [ln.get("id") for _, ln in lines]
    for i in sorted(known):
        if seen.count(i) != 1:
            out.append(f"{tag}: note {i} appears in {seen.count(i)} group lines, not exactly one")
    named = set()
    upgrade = w.get("upgrade", [])
    if not isinstance(upgrade, list):
        out.append(f"{tag}: written `upgrade` is not a list")
        upgrade = []
    for item in upgrade:
        if not isinstance(item, dict):
            out.append(f"{tag}: an upgrade item is not an object")
            continue
        ids = item.get("ids")
        if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
            out.append(f"{tag}: an upgrade item has no list of `ids`")
            ids = []
        if not isinstance(item.get("text"), str) or not item["text"].strip():
            out.append(f"{tag}: an upgrade item has no `text` (ids: {', '.join(ids)})")
        else:
            named.update(ids)
        for i in ids:
            if i not in known:
                out.append(f"{tag}: upgrade item names unknown note id {i!r}")
    for e in entries:
        if (e.get("breaking") or e.get("migrate", {}).get("action", "none") != "none") and e["id"] not in named:
            out.append(f"{tag}: note {e['id']} needs action or is breaking and no upgrade item names it")
    return out


def consistency_problems(entries: list, release: object) -> list[str]:
    """The consistency of release content (release-content spec, Purpose): shapes, a summary, a highlight, one line of
    at most 200 characters for every note, no step naming an unknown id, every `breaking` or action note named by a
    step that has a text. The same rules and verdict as `consistency_problems` of .github/check-versions.py."""
    out: list[str] = []
    notes = [e for e in entries if isinstance(e, dict)]
    ids = {str(e.get("id")) for e in notes}
    if not isinstance(release, dict):
        return ["holds no `release` object"]
    summary = release.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        out.append("`release` has no summary")
    highlights = release.get("highlights")
    if not isinstance(highlights, list) or not highlights or not all(isinstance(h, str) and h.strip() for h in highlights):
        out.append("`release` has no highlight (a list of texts)")
    for key in ("terms", "title", "intro"):
        if key in release and not isinstance(release[key], str):
            out.append(f"`release.{key}` is not a text")
    upgrade = release.get("upgrade", [])
    named: set[str] = set()
    if not isinstance(upgrade, list):
        out.append("`release.upgrade` is not a list of steps")
        upgrade = []
    for step in upgrade:
        step_ids = step.get("ids") if isinstance(step, dict) else None
        if not isinstance(step, dict) or not isinstance(step_ids, list) or not all(isinstance(i, str) for i in step_ids):
            out.append("a step in `release.upgrade` holds no list of `ids`")
            continue
        has_text = isinstance(step.get("text"), str) and bool(step["text"].strip())
        if not has_text:
            out.append(f"a step in `release.upgrade` has no `text` (ids: {', '.join(step_ids)})")
        for i in step_ids:
            if i not in ids:
                out.append(f"step names {i}, which no entry has")
            elif has_text:
                named.add(i)
    for e in notes:
        eid = str(e.get("id"))
        line = e.get("line")
        if not isinstance(line, str) or not line.strip():
            out.append(f"entry {eid} has no `line`")
        elif len(line) > MAX_LINE:
            out.append(f"entry {eid} has a `line` of more than {MAX_LINE} characters")
        migrate = e.get("migrate")
        action = migrate.get("action") if isinstance(migrate, dict) else None
        if (e.get("breaking") is True or action not in (None, "none")) and eid not in named:
            out.append(f"entry {eid} is breaking or has a migrate action and no step with a text names it")
    return out


def note_groups(entries: list[dict]) -> list[tuple[str, list[tuple[str, str]]]]:
    """The topics of release content in the notes: (group, [(id, line)]), topics in order of first appearance."""
    topics: dict[str, list[tuple[str, str]]] = {}
    for e in entries:
        topics.setdefault(str(e.get("group") or "Changes"), []).append((e["id"], str(e.get("line") or e["subject"])))
    return list(topics.items())


def written_groups(w: dict) -> list[tuple[str, list[tuple[str, str]]]]:
    return [(g["title"], [(ln["id"], ln["text"]) for ln in g["lines"]]) for g in w.get("groups", [])]


def post_body(entries: list[dict], w: dict, on_pypi: bool, pypi: str,
                 groups: list[tuple[str, list[tuple[str, str]]]] | None = None) -> list[str]:
    """A release post that leads with its release content (the notes' `release` or a written file) and folds the full
    notes."""
    if groups is None:
        groups = written_groups(w)
    body = [f"<p>{rich(w['summary'])}</p>"]
    if w.get("terms"):
        body.append(f'<p class="note">{rich(w["terms"])}</p>')
    body.append("<h2>Highlights</h2><ul>" + "".join(f"<li>{rich(h)}</li>" for h in w.get("highlights", [])) + "</ul>")
    body.append(
        '<div class="upgrade"><p><strong>Upgrade.</strong> In Claude Code, <code>tempergraph update --check</code> '
        f"shows these notes first and <code>tempergraph update</code> applies them.{pypi}</p>"
        + ('<pre><code>python -m pip install -U tempergraph</code></pre>' if on_pypi else "") + "</div>"
    )
    if w.get("upgrade"):
        body.append('<h2>Things to do when you upgrade</h2><ol class="steps">' + "".join(
            f"<li>{rich(u['text'])} ({note_links(u.get('ids', []))})</li>" for u in w["upgrade"]) + "</ol>")
    body.append("<h2>All changes</h2>")
    for title, lines in groups:
        body.append(f"<h3>{inline(title)}</h3><ul>" + "".join(
            f'<li>{rich(text)} (<a href="#{html.escape(ident)}">{html.escape(ident)}</a>)</li>'
            for ident, text in lines) + "</ul>")
    body.append("<h2>Full notes</h2>")
    for kind in KINDS:
        for e in (e for e in entries if e["kind"] == kind):
            extra = ' <span class="tag prog">breaking</span>' if e.get("breaking") else ""
            body.append(f'<details class="full-note" id="{html.escape(e["id"])}"><summary><code>{html.escape(e["id"])}</code> '
                        f"{plain(e['subject'])}{extra}</summary><p>{inline(e['note'])}</p>{for_you(e)}</details>")
    return body


def for_you(e: dict) -> str:
    mig = e.get("migrate", {})
    if mig.get("action", "none") == "none":
        you = "Nothing to do" + (f": {inline(mig['reason'])}" if mig.get("reason") else "") + "."
    else:
        reason = f": {inline(mig['reason'])}" if mig.get("reason") else ""
        you = f"<strong>{html.escape(mig['action'])}</strong>{reason}."
    return f'<p class="for-you"><span>For you</span> {you}</p>'


def release_posts(problems: list[str]) -> list[Post]:
    meta = json.loads(RELEASES.read_text(encoding="utf-8"))
    posts = []
    for path in sorted(CHANGELOG.glob("*.json")):
        notes = json.loads(path.read_text(encoding="utf-8"))
        version, entries = notes["engine_version"], notes["entries"]
        if not entries:
            continue
        info = meta.get(version)
        if not info or not isinstance(info.get("date"), str) or not info["date"]:
            continue  # SBD-B12: an unreleased version is left out of the blog, with no problem
        counts = []
        release = notes.get("release")
        title_text, intro_text = info.get("title"), info.get("intro")
        on_pypi = tuple(int(x) for x in version.split(".")) >= PYPI_FROM
        pypi = (f' The engine alone: <a href="https://pypi.org/project/tempergraph/{version}/">tempergraph {version} on '
                f"PyPI</a>.") if on_pypi else ""
        written = WRITTEN / f"{version}.json"
        if release is not None:
            tag = f"blog: engine {version}"
            problems += [f"{tag}: {p}" for p in consistency_problems(entries, release)]
            rel = release if isinstance(release, dict) else {}
            for key in ("title", "intro"):
                if not isinstance(rel.get(key), str) or not rel[key].strip():
                    problems.append(f"{tag}: release content has no {key}")
            title_text = rel.get("title") if isinstance(rel.get("title"), str) else None
            intro_text = rel.get("intro") if isinstance(rel.get("intro"), str) else None
            info = {**info, "summary": intro_text}
            # A malformed highlight or step is already a problem above; the post shows only the well-formed ones, so
            # the build prints the problems and exits 1 instead of dying on a traceback (SBD-B7, SBD-B9).
            highlights = rel.get("highlights") if isinstance(rel.get("highlights"), list) else []
            upgrade = rel.get("upgrade") if isinstance(rel.get("upgrade"), list) else []
            steps = [s for s in upgrade if isinstance(s, dict) and isinstance(s.get("text"), str)
                     and isinstance(s.get("ids"), list) and all(isinstance(i, str) for i in s["ids"])]
            body = post_body(entries, {"summary": str(rel.get("summary") or ""),
                                          "terms": rel.get("terms") if isinstance(rel.get("terms"), str) else None,
                                          "highlights": [h for h in highlights if isinstance(h, str)],
                                          "upgrade": steps},
                                on_pypi, pypi, note_groups(entries))
            counts = [f"{sum(e['kind'] == k for e in entries)} {h.lower()}" for k, h in KINDS.items()
                      if any(e["kind"] == k for e in entries)]
        elif written.exists():
            found, w = written_content(version, entries, written)
            problems += found
            body = post_body(entries, w, on_pypi, pypi)
            counts = [f"{sum(e['kind'] == k for e in entries)} {h.lower()}" for k, h in KINDS.items()
                      if any(e["kind"] == k for e in entries)]
        else:
            if tuple(int(x) for x in version.split(".")) >= WRITTEN_FROM:
                problems.append(f"blog: engine {version} has no written content in site/blog/releases/{version}.json")
            body = [f"<p>{inline(info['intro'])}</p>"] if info.get("intro") and info.get("summary") else []
            body.append(
                '<div class="upgrade"><p><strong>Upgrade.</strong> In Claude Code, <code>tempergraph update --check</code> '
                f"shows these notes first and <code>tempergraph update</code> applies them.{pypi}</p>"
                + ('<pre><code>python -m pip install -U tempergraph</code></pre>' if on_pypi else "") + "</div>"
            )
            act = [e for e in entries if e.get("breaking") or e.get("migrate", {}).get("action", "none") != "none"]
            if act:
                body.append('<div class="callout"><h2>Before you upgrade</h2><ul>')
                for e in act:
                    mig = e.get("migrate", {})
                    what = f"<strong>{html.escape(mig.get('action', 'none'))}</strong>: " if mig.get("action", "none") != "none" else ""
                    body.append(f"<li>{plain(e['subject'])}{' (breaking)' if e.get('breaking') else ''}. "
                                f"{what}{inline(mig.get('reason', ''))}</li>")
                body.append("</ul></div>")
            for kind, heading in KINDS.items():
                group = [e for e in entries if e["kind"] == kind]
                if not group:
                    continue
                counts.append(f"{len(group)} {heading.lower() if kind != 'added' else 'new'}")
                body.append(f"<h2>{heading}</h2>")
                for e in group:
                    extra = ' <span class="tag prog">breaking</span>' if e.get("breaking") else ""
                    body.append(f"<h3>{plain(e['subject'])}{extra}</h3>")
                    body.append(f"<p>{inline(e['note'])}</p>")
                    body.append(for_you(e))
        unknown = sorted({e["kind"] for e in entries} - set(KINDS))
        if unknown:
            problems.append(f"blog: engine {version} has change-note kinds the blog does not show: {unknown}")
        body.append(
            f'<p class="note">Written by the site build from the engine\'s change notes, the same notes the engine '
            f'reads itself. Source: <a href="https://github.com/dbr0vskyi/tempergraph/blob/main/'
            f'{path.relative_to(REPO).as_posix()}">{path.name}</a>.</p>'
        )
        title = f"tempergraph {version}" + (f": {title_text[0].upper()}{title_text[1:]}" if title_text else "")
        summary = info.get("summary") or intro_text or f"Engine {version}: " + ", ".join(counts) + "."
        posts.append(Post(f"release-{version.replace('.', '-')}", title, dt.date.fromisoformat(info["date"]),
                          summary, "\n".join(body), "Release", RELEASE_AUTHOR, ["release"]))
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
        tags = [x.strip() for x in fields.get("tags", "").split(",") if x.strip()]
        posts.append(Post(path.stem, fields["title"], dt.date.fromisoformat(fields["date"]), fields["summary"],
                          text[front.end():].strip(), "Article", fields.get("author", DEFAULT_AUTHOR), tags))
    return posts


def human(date: dt.date) -> str:
    return f"{date.day} {date:%B %Y}"


def fill(layout: str, values: dict[str, str]) -> str:
    text = (LAYOUTS / layout).read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def authors() -> dict[str, dict]:
    return json.loads(AUTHORS.read_text(encoding="utf-8"))


def avatar(key: str, size: int) -> str:
    """The author's photo when `site/assets/` holds it, else a disc with their initials (or the logo for a bot)."""
    a = authors()[key]
    cls = f'avatar{" bot" if a.get("automated") else ""}'
    if a.get("photo") and (SITE / a["photo"]).exists():
        return (f'<img class="{cls}" src="{{root}}{a["photo"]}" alt="{html.escape(a["name"])}" width="{size}" '
                f'height="{size}" loading="lazy">')
    if a.get("automated"):
        return f'<img class="{cls}" src="{{root}}assets/logo.svg" alt="" width="{size}" height="{size}">'
    initials = "".join(w[0] for w in a["name"].split()[:2])
    return f'<span class="{cls}" style="width:{size}px;height:{size}px" aria-hidden="true">{initials}</span>'


def byline(p: Post, size: int = 40) -> str:
    a = authors()[p.author]
    name = html.escape(a["name"])
    if a.get("url"):
        name = f'<a href="{a["url"]}" rel="author">{name}</a>'
    badge = ' <span class="tag auto">automated</span>' if a.get("automated") else ""
    return (f'<div class="byline">{avatar(p.author, size)}<div><span class="by-name"><strong>{name}</strong>{badge}'
            f'</span><span class="by-role">{html.escape(a["role"])}</span></div></div>')


def author_card(key: str) -> str:
    """The author block a page asks for with <!-- author: KEY -->: photo, name, role and links."""
    a = authors()[key]
    links = " · ".join(f'<a href="{u}">{html.escape(n)}</a>' for n, u in a.get("links", {}).items())
    return (f'<div class="author-card">{avatar(key, 72)}<div><strong>{html.escape(a["name"])}</strong>'
            f'<span>{"<br>".join(html.escape(x) for x in a.get("bio", a["role"]).split(" · "))}</span>'
            + (f'<span class="author-links">{links}</span>' if links else "") + "</div></div>")


def minutes(p: Post) -> int:
    return max(1, round(len(re.sub(r"<[^>]+>", " ", p.body).split()) / 220))


def row(p: Post) -> str:
    kind = p.kind.lower()
    who = authors()[p.author]["name"]
    return (
        f'<li class="post-row" data-post-kind="{kind}"><a href="{{root}}{p.path}index.html">'
        f'<time datetime="{p.date.isoformat()}">{p.date:%b} {p.date.day}</time>'
        f'<span class="post-body"><span class="post-meta"><span class="tag {kind}">{p.kind}</span> {html.escape(who)}'
        f" · {minutes(p)} min read</span><strong>{html.escape(p.title)}</strong><span>{html.escape(p.summary)}</span>"
        "</span></a></li>"
    )


def post_list(posts: list[Post]) -> str:
    return '<ul class="post-list">\n' + "\n".join(row(p) for p in posts) + "\n</ul>"


def blog_index(posts: list[Post]) -> str:
    """The latest post as a featured card, a filter by kind (shown by the script), then every post by year."""
    parts = []
    if posts:
        p = posts[0]
        parts.append(
            f'<a class="featured" href="{{root}}{p.path}index.html"><span class="post-meta">Latest · '
            f'<span class="tag {p.kind.lower()}">{p.kind}</span> · <time datetime="{p.date.isoformat()}">'
            f"{human(p.date)}</time></span><strong>{html.escape(p.title)}</strong>"
            f"<span>{html.escape(p.summary)}</span><span class=\"more\">Read the post →</span></a>"
        )
    kinds = sorted({p.kind for p in posts})
    buttons = [f'<button type="button" data-kind="all" aria-pressed="true">Everything <span>{len(posts)}</span></button>']
    for k in kinds:
        n = sum(1 for p in posts if p.kind == k)
        buttons.append(f'<button type="button" data-kind="{k.lower()}" aria-pressed="false">{k}s <span>{n}</span></button>')
    parts.append('<div class="post-filter" role="group" aria-label="Show posts" hidden>' + "".join(buttons) + "</div>")
    for year in sorted({p.date.year for p in posts}, reverse=True):
        parts.append(f'<div class="post-year"><h2>{year}</h2>{post_list([p for p in posts if p.date.year == year])}</div>')
    return "\n".join(parts)


def anchors(body: str) -> tuple[str, list[tuple[str, str]]]:
    """Give each <h2> of a post an id; return the body and the (id, text) pairs for its table of contents."""
    toc: list[tuple[str, str]] = []

    def name(m: re.Match[str]) -> str:
        text = re.sub(r"<[^>]+>", "", m.group(1))
        slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "section"
        while slug in (s for s, _ in toc):
            slug += "-2"
        toc.append((slug, html.escape(html.unescape(text))))
        return f'<h2 id="{slug}">{m.group(1)}</h2>'

    return re.sub(r"<h2>(.*?)</h2>", name, body), toc


def neighbour(p: Post | None, label: str) -> str:
    if p is None:
        return "<span></span>"
    return f'<a href="{{root}}{p.path}index.html"><span>{label}</span>{html.escape(p.title)}</a>'


def author_ld(key: str, site_url: str) -> str:
    a = authors()[key]
    if a.get("automated"):
        return json.dumps({"@type": "Organization", "name": "tempergraph", "url": site_url})
    return json.dumps({"@type": "Person", "name": a["name"], "url": a.get("url", site_url)})


def blog(out: Path, site_url: str) -> tuple[list[Post], list[str]]:
    problems: list[str] = []
    posts = sorted(release_posts(problems) + article_posts(problems), key=lambda p: (p.date, p.kind == "Article"),
                   reverse=True)
    known = authors()
    for p in posts:
        if p.author not in known:
            problems.append(f"blog: {p.slug} names author {p.author!r}, not in {AUTHORS.relative_to(REPO)}")
            p.author = DEFAULT_AUTHOR
    for i, p in enumerate(posts):
        body, toc = anchors(p.body)
        nav = ""
        if len(toc) >= 3:
            nav = ('<nav class="toc" aria-label="On this page"><strong>On this page</strong><ol>'
                   + "".join(f'<li><a href="#{s}">{t}</a></li>' for s, t in toc) + "</ol></nav>")
        tags = "".join(f'<span class="tag">{html.escape(x)}</span>' for x in p.tags)
        values = {"title": html.escape(p.title), "summary": html.escape(p.summary), "date": p.date.isoformat(),
                  "date_human": human(p.date), "kind": p.kind, "slug": p.slug, "body": body, "toc": nav,
                  "byline": byline(p), "minutes": str(minutes(p)), "tags": tags,
                  "author_ld": author_ld(p.author, site_url),
                  "newer": neighbour(posts[i - 1] if i else None, "Newer"),
                  "older": neighbour(posts[i + 1] if i + 1 < len(posts) else None, "Older")}
        page = SITE / p.path / "index.html"
        dest = out / p.path / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(render(page, site_url, fill("post.html", values)), encoding="utf-8")
    page = SITE / "blog" / "index.html"
    (out / "blog").mkdir(parents=True, exist_ok=True)
    (out / "blog" / "index.html").write_text(render(page, site_url, fill("blog.html", {"posts": blog_index(posts)})),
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
            f"    <dc:creator>{html.escape(authors()[p.author]['name'])}</dc:creator>\n"
            f"    <description>{html.escape(p.summary)}</description>\n"
            f"    <content:encoded><![CDATA[{body.replace(']]>', ']]]]><![CDATA[>')}]]></content:encoded>\n"
            "  </item>"
        )
    newest = posts[0].date if posts else dt.date.today()
    built = dt.datetime.combine(newest, dt.time(12, 0), tzinfo=dt.UTC)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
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
    tests = sum(len(re.findall(r"^\s*(?:async )?def test_", p.read_text(encoding="utf-8"), re.MULTILINE))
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
    text = text.replace("<!-- blog: articles -->", post_list([p for p in posts if p.kind == "Article"][:LATEST]))
    text = AUTHOR_CARD.sub(lambda m: author_card(m.group(1)), text)
    return re.sub(r"\{stat:([a-z]+)\}", lambda m: counts.get(m.group(1), m.group(0)), text)


def meta(text: str, attr: str, name: str) -> str | None:
    m = re.search(rf'<meta {attr}="{re.escape(name)}" content="([^"]*)">', text)
    return m.group(1) if m else None


def seo(out: Path, site_url: str) -> list[str]:
    """What search engines and AI agents read must keep up with the pages.

    Every indexable page has a title, a description, a canonical URL that is its own address, and Open Graph
    title, description and URL matching it; every page outside the blog's posts and the CLI reference's
    verb pages is listed in llms.txt (the blog index and the CLI reference stand for them). The sitemap and the feed are generated, so they cannot fall behind.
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
        listed = not (rel.startswith("blog/") and rel != "blog/index.html") \
            and not (rel.startswith("docs/cli/") and rel != "docs/cli/index.html")
        if listed and f"({url})" not in llms:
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
        for left in ("{root}", "{site}", "<!-- include", "<!-- blog:", "<!-- author:", "{stat:", "{{"):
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
                if tag == "script" and value == BEACON:
                    continue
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
    problems += docsgen.write(out, site_url, render, fill)
    counts = stats()
    try:
        stats_page = statspage.render(statspage.load(STATS_DATA))
    except statspage.StatsError as error:
        problems.append(str(error))
        stats_page = ""
    for page in pages():
        dest = out / page.relative_to(SITE)
        dest.parent.mkdir(parents=True, exist_ok=True)
        text = fill_page(page.read_text(encoding="utf-8"), posts, counts).replace(STATS_MARKER, stats_page)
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
