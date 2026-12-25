"""The docs section of the site (`/docs/`), written by `site/build.py`.

- The guides are rendered from their markdown in `plugins/tempergraph/docs/guides/`, listed in `site/docs/nav.json`.
  A link to another guide stays on the site; a link to any other repository file goes to GitHub.
- The CLI reference is generated from `tempergraph help --json`, run from the engine's source, so it is the parser's
  own help text. An overlay `site/docs/cli/<verb>.md` adds what help text cannot carry: when to use the verb,
  examples and exit codes. It is placed after the verb's one-line help.
- Each page gets a sidebar, an on-this-page list, previous and next links and an edit link, and the build writes
  `docs/search.json`, the index the search box reads, and `docs/cli/tempergraph-cli.json`, the command tree for agents.

Standard library only.
"""

from __future__ import annotations

import html
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

SITE = Path(__file__).resolve().parent
REPO = SITE.parent
NAV = SITE / "docs" / "nav.json"
OVERLAYS = SITE / "docs" / "cli"
GUIDES = REPO / "plugins" / "tempergraph" / "docs" / "guides"
ENGINE_SRC = REPO / "plugins" / "tempergraph" / "engine" / "src"
GITHUB = "https://github.com/dbr0vskyi/tempergraph/"


# Markdown ---------------------------------------------------------------------------------------------------------

def slug(text: str) -> str:
    """A heading's id the way GitHub makes it, so `guide.md#anchor` links keep working on the site."""
    text = re.sub(r"<[^>]+>", "", text).lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


class Markdown:
    """The markdown the guides use: headings, paragraphs, lists, fenced code, tables, quotes, inline code, links,
    bold and italics. `link(href)` rewrites each link target."""

    def __init__(self, link: object, picture: object = None) -> None:
        self.link = link
        self.picture = picture or (lambda alt, src: f'<img src="{html.escape(src)}" alt="{alt}">')
        self.headings: list[tuple[int, str, str]] = []  # (level, id, text)

    def inline(self, text: str) -> str:
        codes: list[str] = []

        def keep(m: re.Match[str]) -> str:
            codes.append(f"<code>{html.escape(m.group(1), quote=False)}</code>")
            return f"\x00{len(codes) - 1}\x00"

        text = re.sub(r"`([^`]+)`", keep, text)
        text = html.escape(text, quote=False)

        def a(m: re.Match[str]) -> str:
            href = self.link(html.unescape(m.group(2)))  # type: ignore[operator]
            return f'<a href="{html.escape(href)}">{m.group(1)}</a>'

        text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", a, text)
        text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
        text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
        text = re.sub(r"(?<![\w_])_(?!\s)(.+?)(?<!\s)_(?![\w_])", r"<em>\1</em>", text)
        return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)

    def heading(self, level: int, raw: str) -> str:
        inner = self.inline(raw)
        hid = slug(inner)
        while any(h == hid for _, h, _ in self.headings):
            hid += "-1"
        self.headings.append((level, hid, html.unescape(re.sub(r"<[^>]+>", "", inner))))
        return f'<h{level} id="{hid}">{inner}<a class="anchor" href="#{hid}" aria-label="Link to this section">#</a></h{level}>'

    def render(self, text: str, skip_h1: bool = True) -> str:
        lines = text.replace("\r\n", "\n").split("\n")
        out: list[str] = []
        i = 0
        para: list[str] = []

        def flush() -> None:
            if para:
                out.append(f"<p>{self.inline(' '.join(x.strip() for x in para))}</p>")
                para.clear()

        while i < len(lines):
            line = lines[i]
            fence = re.match(r"^(\s*)```(\w*)\s*$", line)
            if fence:
                flush()
                lang, body = fence.group(2), []
                i += 1
                while i < len(lines) and not re.match(r"^\s*```\s*$", lines[i]):
                    body.append(lines[i][len(fence.group(1)):])
                    i += 1
                i += 1
                code = html.escape("\n".join(body))
                label = {"sh": "shell", "bash": "shell", "": "text"}.get(lang, lang)
                out.append(f'<div class="code"><div class="bar"><span>{label}</span>'
                           f'<button class="copy" type="button">Copy</button></div><pre><code>{code}</code></pre></div>')
                continue
            h = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", line)
            if h:
                flush()
                level = len(h.group(1))
                if not (level == 1 and skip_h1):
                    out.append(self.heading(level, h.group(2)))
                i += 1
                continue
            if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|?\s*:?-+", lines[i + 1]):
                flush()
                head = self.cells(line)
                i += 2
                rows = []
                while i < len(lines) and lines[i].startswith("|"):
                    rows.append(self.cells(lines[i]))
                    i += 1
                out.append('<div class="table-scroll"><table><thead><tr>'
                           + "".join(f"<th>{self.inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
                           + "".join("<tr>" + "".join(f"<td>{self.inline(c)}</td>" for c in r) + "</tr>" for r in rows)
                           + "</tbody></table></div>")
                continue
            if re.match(r"^\s*([-*]|\d+\.)\s+", line):
                flush()
                i = self.list(lines, i, out)
                continue
            if line.startswith(">"):
                flush()
                quote = []
                while i < len(lines) and lines[i].startswith(">"):
                    quote.append(lines[i][1:].strip())
                    i += 1
                out.append(f"<blockquote><p>{self.inline(' '.join(quote))}</p></blockquote>")
                continue
            picture = re.match(r"^!\[([^\]]*)\]\(([^)\s]+)\)\s*$", line)
            if picture and not para:
                out.append(self.picture(html.escape(picture.group(1)), picture.group(2)))
                i += 1
                continue
            if not line.strip():
                flush()
            else:
                para.append(line)
            i += 1
        flush()
        return "\n".join(out)

    @staticmethod
    def cells(line: str) -> list[str]:
        parts = re.split(r"(?<!\\)\|", line.strip().strip("|"))
        return [p.strip().replace("\\|", "|") for p in parts]

    def list(self, lines: list[str], i: int, out: list[str]) -> int:
        first = re.match(r"^(\s*)([-*]|\d+\.)\s+", lines[i])
        assert first
        indent, ordered = len(first.group(1)), first.group(2)[0].isdigit()
        items: list[list[str]] = []
        while i < len(lines):
            m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)", lines[i])
            if m and len(m.group(1)) == indent:
                items.append([m.group(3)])
                i += 1
            elif lines[i].strip() and (lines[i].startswith(" " * (indent + 2)) or not m) and items \
                    and not lines[i].startswith(("#", "|", "```")):
                items[-1].append(lines[i])
                i += 1
            else:
                break
        tag = "ol" if ordered else "ul"
        body = []
        for item in items:
            nested = next((k for k, x in enumerate(item[1:], 1) if re.match(r"^\s+([-*]|\d+\.)\s+", x)), None)
            text = item if nested is None else item[:nested]
            inner = self.inline(" ".join(x.strip() for x in text))
            if nested is not None:
                sub: list[str] = []
                self.list(item[nested:], 0, sub)
                inner += "".join(sub)
            body.append(f"<li>{inner}</li>")
        out.append(f"<{tag}>" + "".join(body) + f"</{tag}>")
        return i


# Pages ------------------------------------------------------------------------------------------------------------

@dataclass
class Page:
    path: str  # under the site root, ending in "/"
    title: str  # the page's <h1> and its sidebar label
    description: str
    body: str
    section: str
    source: str  # repository path the edit link points at
    label: str = ""  # the sidebar label, when it differs from the title
    headings: list[tuple[int, str, str]] = field(default_factory=list)
    text: str = ""  # plain text for the search index


def first_paragraph(md: str) -> str:
    for block in re.split(r"\n\s*\n", md):
        b = block.strip()
        if b and not b.startswith(("#", "|", "```", "-", ">")):
            t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", " ".join(b.split()))
            t = t.replace("`", "").replace("**", "")
            return t if len(t) <= 160 else t[:157].rsplit(" ", 1)[0] + "…"
    return ""


def plain(fragment: str) -> str:
    fragment = re.sub(r'<a class="anchor"[^>]*>#</a>', "", fragment)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def sentence(text: str | None) -> str:
    """A one-line help text as a sentence: first letter up, a full stop at the end."""
    t = (text or "").strip()
    return t[:1].upper() + t[1:] + ("" if not t or t.endswith((".", ")")) else ".")


def guide_pages(nav: dict, problems: list[str]) -> list[Page]:
    entries = [g for s in nav["sections"] for g in s.get("guides", [])]
    by_file = {g["source"]: g for g in entries}
    for f in sorted(GUIDES.glob("*.guide.md")):
        if f.name not in by_file:
            problems.append(f"docs: guide {f.relative_to(REPO)} is not in {NAV.relative_to(REPO)}")
    pages = []
    for g in entries:
        src = GUIDES / g["source"]
        if not src.exists():
            problems.append(f"docs: {NAV.relative_to(REPO)} names {g['source']}, which is not in {GUIDES.relative_to(REPO)}")
            continue
        md = src.read_text(encoding="utf-8")
        h1 = re.search(r"^#\s+(.+)$", md, re.M)

        def link(href: str, here: Path = src) -> str:
            url = urlparse(href)
            if url.scheme or href.startswith("#"):
                return href
            target = (here.parent / url.path).resolve()
            if target == GUIDES / "README.md":
                return "{root}docs/index.html"
            if target.name in by_file and target.parent == GUIDES:
                return f"{{root}}docs/{by_file[target.name]['slug']}/index.html" + (f"#{url.fragment}" if url.fragment else "")
            try:
                rel = target.relative_to(REPO).as_posix()
            except ValueError:
                problems.append(f"docs: {here.name} links outside the repository: {href}")
                return href
            kind = "tree" if target.is_dir() else "blob"
            return f"{GITHUB}{kind}/main/{rel}" + (f"#{url.fragment}" if url.fragment else "")

        def picture(alt: str, name: str, here: Path = src) -> str:
            """A guide's diagram, drawn into the page: the wide form and, for a phone, NAME-tall.svg. Inside the page
            it takes the colours of site/assets/line.css, so its own style and white ground are left out."""
            forms = []
            for file, form in ((name, "l-wide"), (name.replace(".svg", "-tall.svg"), "l-tall")):
                path = here.parent / file
                if not path.exists():
                    problems.append(f"docs: {here.name} shows {file}, which does not exist")
                    return ""
                svg = re.sub(r"<style>.*?</style>\n|<rect class=\"l-bgr\"[^>]*/>\n", "", path.read_text(encoding="utf-8"), flags=re.DOTALL)
                forms.append(svg.replace("<svg ", f'<svg class="l-graph {form}" aria-hidden="true" ', 1).strip())
            return f'<div class="l-draw" role="img" aria-label="{alt}">' + "".join(forms) + "</div>"

        m = Markdown(link, picture)
        body = m.render(md)
        pages.append(Page(f"docs/{g['slug']}/", g.get("title") or (h1.group(1) if h1 else g["slug"]),
                          g.get("description") or first_paragraph(md), body, "Guides",
                          src.relative_to(REPO).as_posix(), g.get("label", ""), m.headings, plain(body)))
    return pages


# CLI reference ----------------------------------------------------------------------------------------------------

def command_tree() -> dict:
    """The engine's own `tempergraph help --json`, run from its source with no install."""
    env = {**os.environ, "PYTHONPATH": str(ENGINE_SRC)}
    done = subprocess.run([sys.executable, "-m", "tempergraph", "help", "--json"], cwd=REPO, env=env,
                          capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise RuntimeError(f"tempergraph help --json failed: {done.stderr.strip()[-400:]}")
    return json.loads(done.stdout)


def esc(text: str | None) -> str:
    """Help text: escaped, with `code` spans."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(text or "", quote=False))


def signature(a: dict) -> str:
    if a["positional"]:
        name = f"&lt;{html.escape(a['name'])}&gt;"
        if a["nargs"] in ("*", "+", "..."):
            name += "…"
        return f"<code>{name}</code>"
    flags = ", ".join(html.escape(f) for f in a["flags"])
    if a["takes_value"]:
        if a["choices"]:
            flags += " " + html.escape("{" + ",".join(a["choices"]) + "}")
        elif a["metavar"]:
            flags += " " + html.escape(a["metavar"])
    return f"<code>{flags}</code>"


def arg_rows(args: list[dict]) -> str:
    rows = []
    for a in args:
        notes = []
        if a["positional"] and a["nargs"] in ("?", "*"):
            notes.append("optional")
        if a.get("required") and not a["positional"]:
            notes.append("required")
        if a["repeatable"]:
            notes.append("repeatable")
        if "default" in a and a["default"] not in ("", False):
            notes.append(f"default <code>{html.escape(str(a['default']))}</code>")
        note = f'<span class="arg-note">{", ".join(notes)}</span>' if notes else ""
        rows.append(f"<tr><td>{signature(a)}</td><td>{esc(a['help'])}{note}</td></tr>")
    return "".join(rows)


def arg_tables(args: list[dict]) -> str:
    pos = [a for a in args if a["positional"]]
    opt = [a for a in args if not a["positional"]]
    out = []
    if pos:
        out.append('<div class="table-scroll"><table class="args"><thead><tr><th>Argument</th><th>What it is</th>'
                   f"</tr></thead><tbody>{arg_rows(pos)}</tbody></table></div>")
    if opt:
        out.append('<div class="table-scroll"><table class="args"><thead><tr><th>Option</th><th>What it does</th>'
                   f"</tr></thead><tbody>{arg_rows(opt)}</tbody></table></div>")
    return "".join(out)


def usage(text: str) -> str:
    return (f'<div class="code"><div class="bar"><span>usage</span><button class="copy" type="button">Copy</button>'
            f"</div><pre><code>{html.escape(text)}</code></pre></div>")


def sub_sections(verb: dict, m: Markdown, path: list[str], level: int = 2) -> str:
    out = []
    for s in verb["verbs"]:
        name = " ".join([*path, s["name"]])
        out.append(m.heading(level, f"`{name}`"))
        if s["help"]:
            out.append(f"<p>{esc(s['help'])}</p>")
        out.append(usage(s["usage"]))
        out.append(arg_tables(s["arguments"]))
        out.append(sub_sections(s, m, [*path, s["name"]], min(level + 1, 4)))
    return "".join(out)


def overlay(name: str, m: Markdown) -> str:
    f = OVERLAYS / f"{name}.md"
    return m.render(f.read_text(encoding="utf-8"), skip_h1=True) if f.exists() else ""


def site_link(href: str) -> str:
    """A link in an overlay: another verb's page by `verb.md`, a guide by `guides/<file>`, else as written."""
    url = urlparse(href)
    if url.scheme or href.startswith(("#", "{root}")):
        return href
    frag = f"#{url.fragment}" if url.fragment else ""
    if url.path == "index.md":
        return f"{{root}}docs/cli/index.html{frag}"
    if url.path.endswith(".md") and "/" not in url.path:
        return f"{{root}}docs/cli/{url.path[:-3]}/index.html{frag}"
    if url.path.startswith("../"):
        return f"{{root}}docs/{url.path[3:].strip('/')}/index.html{frag}"
    return href


def cli_pages(tree: dict, problems: list[str]) -> list[Page]:
    verbs = {v["name"]: v for v in tree["verbs"]}
    for f in sorted(OVERLAYS.glob("*.md")):
        if f.stem not in verbs and f.stem != "index":
            problems.append(f"docs: {f.relative_to(REPO)} is for {f.stem!r}, which is not a verb of the CLI")
    pages = []
    m = Markdown(site_link)
    rows = []
    for group in tree["groups"]:
        rows.append(m.heading(2, group))
        rows.append('<div class="table-scroll"><table class="verbs"><tbody>')
        for v in tree["verbs"]:
            if v["group"] == group:
                rows.append(f'<tr><td><a href="{{root}}docs/cli/{v["name"]}/index.html"><code>{v["name"]}</code></a></td>'
                            f"<td>{esc(v['help'])}</td></tr>")
        rows.append("</tbody></table></div>")
    intro = overlay("index", m)
    glob = m.heading(2, "Global options") + arg_tables(tree["options"])
    body = intro + "".join(rows) + glob
    pages.append(Page("docs/cli/", "CLI reference",
                      f"Every tempergraph command and option, generated from the CLI's own help (engine "
                      f"{tree['engine_version']}).", body, "CLI reference",
                      "plugins/tempergraph/engine/src/tempergraph/cli/main.py", "Overview", m.headings, plain(body)))
    for v in tree["verbs"]:
        m = Markdown(site_link)
        parts = [f'<p class="lede-doc">{esc(sentence(v["help"]))}</p>', overlay(v["name"], m)]
        if v["verbs"]:
            parts.append(m.heading(2, "Usage"))
        parts.append(usage(v["usage"]))
        parts.append(arg_tables(v["arguments"]))
        parts.append(sub_sections(v, m, [v["name"]]))
        body = "".join(parts)
        source = (OVERLAYS / f"{v['name']}.md") if (OVERLAYS / f"{v['name']}.md").exists() else None
        desc = (v["help"] or "").replace("`", "")
        pages.append(Page(f"docs/cli/{v['name']}/", f"tempergraph {v['name']}",
                          f"tempergraph {v['name']}: {desc}."[:200], body, v["group"],
                          source.relative_to(REPO).as_posix() if source else
                          "plugins/tempergraph/engine/src/tempergraph/cli/main.py", v["name"], m.headings, plain(body)))
    return pages


# Layout -----------------------------------------------------------------------------------------------------------

def sidebar(nav: dict, pages: list[Page], current: Page, tree: dict) -> str:
    by_path = {p.path: p for p in pages}
    out = ['<nav class="doc-nav" aria-label="Docs">']
    for s in nav["sections"]:
        out.append(f'<p class="doc-nav-title">{html.escape(s["title"])}</p><ul>')
        for g in s.get("guides", []):
            p = by_path.get(f"docs/{g['slug']}/")
            if p:
                out.append(item(p, current))
        out.append("</ul>")
    out.append('<p class="doc-nav-title">CLI reference</p><ul>')
    out.append(item(by_path["docs/cli/"], current))
    out.append("</ul>")
    for group in tree["groups"]:
        here = any(v["name"] == current.label and v["group"] == group for v in tree["verbs"])
        out.append(f'<details{" open" if here else ""}><summary>{html.escape(group)}</summary><ul>')
        for v in tree["verbs"]:
            if v["group"] == group:
                out.append(item(by_path[f"docs/cli/{v['name']}/"], current))
        out.append("</ul></details>")
    out.append("</nav>")
    return "".join(out)


def item(p: Page, current: Page) -> str:
    mark = ' aria-current="page"' if p.path == current.path else ""
    label = html.escape(p.label or p.title)
    if p.path.startswith("docs/cli/") and p.path != "docs/cli/":
        label = f"<code>{label}</code>"
    return f'<li><a href="{{root}}{p.path}index.html"{mark}>{label}</a></li>'


def toc(p: Page) -> str:
    hs = [(lvl, hid, t) for lvl, hid, t in p.headings if lvl in (2, 3)]
    if len(hs) < 2:
        return ""
    items = "".join(f'<li class="l{lvl}"><a href="#{hid}">{html.escape(t)}</a></li>' for lvl, hid, t in hs)
    return f'<nav class="doc-toc" aria-label="On this page"><strong>On this page</strong><ul>{items}</ul></nav>'


def neighbours(order: list[Page], i: int) -> str:
    prev = order[i - 1] if i else None
    nxt = order[i + 1] if i + 1 < len(order) else None
    a = (f'<a href="{{root}}{prev.path}index.html"><span>Previous</span>{html.escape(prev.title)}</a>'
         if prev else "<span></span>")
    b = (f'<a href="{{root}}{nxt.path}index.html"><span>Next</span>{html.escape(nxt.title)}</a>'
         if nxt else "<span></span>")
    return f'<nav class="post-nav" aria-label="More docs">{a}{b}</nav>'


def landing(nav: dict, pages: list[Page], tree: dict) -> Page:
    by_path = {p.path: p for p in pages}
    cards = []
    for s in nav["sections"]:
        for g in s.get("guides", []):
            p = by_path.get(f"docs/{g['slug']}/")
            if p:
                cards.append(f'<a class="doc-card" href="{{root}}{p.path}index.html"><strong>{html.escape(p.title)}'
                             f"</strong><span>{html.escape(p.description)}</span></a>")
    cards.append(f'<a class="doc-card" href="{{root}}docs/cli/index.html"><strong>CLI reference</strong><span>Every '
                 f"command and option of <code>tempergraph</code>, {len(tree['verbs'])} verbs, generated from the "
                 "CLI's own help.</span></a>")
    body = (f"<p>{esc(nav['intro'])}</p>" + '<div class="doc-cards">' + "".join(cards) + "</div>"
            + "<p>Agents can read the whole command tree as JSON: "
              '<a href="{root}docs/cli/tempergraph-cli.json"><code>docs/cli/tempergraph-cli.json</code></a>, the output '
              "of <code>tempergraph help --json</code>.</p>")
    return Page("docs/", "Documentation", nav["description"], body, "Docs", NAV.relative_to(REPO).as_posix(),
                "Overview", [], plain(body))


def pages_of(problems: list[str]) -> tuple[list[Page], dict, dict]:
    nav = json.loads(NAV.read_text(encoding="utf-8"))
    tree = command_tree()
    guides = guide_pages(nav, problems)
    cli = cli_pages(tree, problems)
    return [landing(nav, guides, tree), *guides, *cli], nav, tree


def write(out: Path, site_url: str, render: object, fill: object) -> list[str]:
    """Write every docs page, the search index and the command tree; return the problems found."""
    problems: list[str] = []
    pages, nav, tree = pages_of(problems)
    version = tree["engine_version"]
    for i, p in enumerate(pages):
        edit = f"{GITHUB}blob/main/{p.source}"
        crumbs = '<a href="{root}docs/index.html">Docs</a>' + (f" · {html.escape(p.section)}" if p.path != "docs/" else "")
        values = {
            "title": html.escape(p.title), "description": html.escape(p.description, quote=True), "path": p.path,
            "crumbs": crumbs, "body": p.body, "sidebar": sidebar(nav, pages, p, tree), "toc": toc(p),
            "nav": neighbours(pages, i), "edit": edit, "version": version,
        }
        dest = out / p.path / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(render(SITE / p.path / "index.html", site_url, fill("doc.html", values)),  # type: ignore[operator]
                        encoding="utf-8")
    index = []
    for p in pages:
        index.append({"t": p.title, "u": p.path, "h": "", "x": p.description})
        for _, hid, text in p.headings:
            index.append({"t": p.title, "u": f"{p.path}#{hid}", "h": text, "x": ""})
    for p in pages:  # body text, for words that are in no heading
        index.append({"t": p.title, "u": p.path, "h": "", "x": p.text[:4000], "b": 1})
    (out / "docs" / "search.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")),
                                              encoding="utf-8")
    (out / "docs" / "cli" / "tempergraph-cli.json").write_text(json.dumps(tree, indent=1, ensure_ascii=False),
                                                               encoding="utf-8")
    return problems
