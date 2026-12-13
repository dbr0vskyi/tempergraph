"""Cloudflare Web Analytics on the site (`site-build.spec.md`, SBD-B4): the one script another host may serve."""

from __future__ import annotations

from pathlib import Path

import build


def test_sbd_ac9_every_page_loads_the_beacon_once(tmp_path: Path) -> None:
    out = tmp_path / "site"
    assert build.build(out, build.DEFAULT_URL) == []
    pages = list(out.rglob("*.html"))
    assert pages
    for page in pages:
        assert page.read_text(encoding="utf-8").count(build.BEACON) == 1, page


def test_sbd_ac9_the_beacon_passes_and_another_host_is_still_refused(tmp_path: Path) -> None:
    (tmp_path / "index.html").write_text(
        f'<script type="module" src="{build.BEACON}"></script><script src="https://cdn.example.com/x.js"></script>',
        encoding="utf-8",
    )
    problems = build.check(tmp_path, build.DEFAULT_URL)
    assert problems == ["index.html: <script> loads from another host: https://cdn.example.com/x.js"]
