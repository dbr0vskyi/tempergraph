#!/usr/bin/env python3
"""Colours of the site's stylesheet and the preview files of the run statistics page.

`python site/tools/statspreview.py BUILT_SITE_DIR PREVIEW_HTML SVG_DIR` writes the built statistics page with its
stylesheet inlined, and each SVG chart of the page, if any, as a standalone SVG file with its colours resolved to hex
(light mode); the page draws its charts in HTML and CSS, so the folder is usually left empty.
The functions `tokens` and `resolve` are what the tests use to compute contrast from the stylesheet's own values.
"""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

CSS = Path(__file__).resolve().parents[1] / "assets" / "site.css"
DECL = re.compile(r"--([\w-]+):\s*([^;]+);")
SVG_NS = "http://www.w3.org/2000/svg"


def blocks(css: str) -> dict[str, str]:
    light = re.search(r"\n:root \{(.*?)\n\}", css, re.DOTALL)
    media = re.search(r':root:not\(\[data-theme="light"\]\) \{(.*?)\n  \}', css, re.DOTALL)
    forced = re.search(r':root\[data-theme="dark"\] \{(.*?)\n\}', css, re.DOTALL)
    assert light and media and forced
    return {"light": light.group(1), "media": media.group(1), "forced": forced.group(1)}


def tokens(css: str, mode: str) -> dict[str, str]:
    """The custom properties in force: `light`, `dark` by the media query, or `forced` by `data-theme="dark"`."""
    found = blocks(css)
    out = dict(DECL.findall(found["light"]))
    if mode != "light":
        out.update(dict(DECL.findall(found["media" if mode == "dark" else "forced"])))
    return {k: v.strip() for k, v in out.items()}


def resolve(value: str, held: dict[str, str]) -> str:
    """A value with every `var(--name)` replaced by what the token holds, to the end of the chain."""
    while True:
        found = re.search(r"var\(--([\w-]+)\)", value)
        if not found:
            return value.strip()
        value = value.replace(found.group(0), held[found.group(1)])


def class_rules(css: str) -> dict[str, dict[str, str]]:
    """The `.vis .NAME { prop: value; }` rules of the stylesheet as {NAME: {prop: value}}."""
    out: dict[str, dict[str, str]] = {}
    for name, body in re.findall(r"^\.vis \.([\w-]+) \{([^}]*)\}", css, re.MULTILINE):
        out[name] = {p.strip(): v.strip() for p, v in re.findall(r"([\w-]+):\s*([^;]+);?", body)}
    return out


def standalone_style(css: str) -> str:
    held = tokens(css, "light")
    rules = [f".{name} {{ " + " ".join(f"{p}: {resolve(v, held)};" for p, v in props.items()) + " }"
             for name, props in class_rules(css).items()]
    return "<style>" + " ".join(rules).replace("var(--sans)", "sans-serif") + "</style>"


def standalone(svg: str, css: str, background: str) -> str:
    style = standalone_style(css)
    svg = svg.replace('<svg ', f'<svg xmlns="{SVG_NS}" width="720" ', 1).replace('class="vis-svg"', "")
    head, rest = svg.split(">", 1)
    return f'{head}>{style}<rect width="100%" height="100%" fill="{background}"/>{rest}'.replace(
        "<defs>", "<defs>", 1)


def main(argv: list[str]) -> int:
    site, preview, folder = Path(argv[1]), Path(argv[2]), Path(argv[3])
    page = (site / "stats" / "index.html").read_text(encoding="utf-8")
    css = CSS.read_text(encoding="utf-8")
    page = re.sub(r'<link[^>]*rel="stylesheet"[^>]*>', lambda m: "<style>" + css + "</style>", page)
    preview.write_text(page, encoding="utf-8")
    folder.mkdir(parents=True, exist_ok=True)
    held = tokens(css, "light")
    for old in folder.glob("*.svg"):
        old.unlink()
    charts = [s for s in re.findall(r"<svg\b.*?</svg>", page, re.DOTALL) if 'class="vis-svg"' in s]
    for index, svg in enumerate(charts):
        label = re.search(r'aria-label="([^"]*)"', svg)
        slug = re.sub(r"[^a-z0-9]+", "-", html.unescape(label.group(1) if label else "chart").lower())[:48].strip("-")
        (folder / f"{index + 1:02d}-{slug}.svg").write_text(standalone(svg, css, held["surface"]) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
