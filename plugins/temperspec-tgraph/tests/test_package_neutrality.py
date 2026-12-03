"""The package names nothing of another repository (spec `package-neutrality`, PNT-AC1; task i307a AC 9).

The scan reads the names from the other documents of this repository and types none."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
OWN_SPECS = ROOT / "docs" / "specs"
ID = re.compile(r"\b[A-Z][A-Z0-9]{1,5}-(?:B|AC)\d+[a-z]?\b")
HEADING_ID = re.compile(r"^#{2,4} ([A-Z][A-Z0-9]{1,5}-B\d+[a-z]?)\b", re.M)
TOKEN = re.compile(r"(?<![\w.-])(?:[A-Z][A-Z0-9]{1,5}-(?:B|AC)\d+[a-z]?|[a-z0-9][a-z0-9-]*\.(?:spec|adr)\.md)(?![\w-])")
EXEMPT_PATHS = {"overview.spec.md"}


def _other_spec_folders() -> list[Path]:
    folders = [p for p in sorted((REPO / "plugins").glob("*/docs/specs")) if p != OWN_SPECS]
    top = REPO / "docs" / "specs"
    return folders + ([top] if top.is_dir() else [])


def _names() -> dict[str, str]:
    """Each name another document of the repository owns, with its kind."""
    names: dict[str, str] = {}
    for folder in _other_spec_folders():
        for spec in sorted(folder.glob("*.spec.md")):
            if spec.name not in EXEMPT_PATHS:
                names[spec.name] = "spec file"
            text = spec.read_text(encoding="utf-8")
            for found in HEADING_ID.findall(text):
                names[found] = "behaviour id"
            for found in re.findall(r"^- (?:\[[ x]\] )?([A-Z][A-Z0-9]{1,5}-AC\d+[a-z]?)\b", text, re.M):
                names[found] = "criterion id"
        records = folder.parent / "adr"
        if records.is_dir():
            for record in sorted(records.glob("*.adr.md")):
                names[record.name] = "decision record"
    own_ids = set(ID.findall(" ".join(p.read_text(encoding="utf-8") for p in OWN_SPECS.glob("*.spec.md"))))
    return {n: k for n, k in names.items() if n not in own_ids}


def _scanned(root: Path) -> list[Path]:
    found: list[Path] = []
    for pattern in ("prompts/*.md", "judges/*.md", "rules/*.md", "workflow/temperspec/checks.py"):
        found += sorted(root.glob(pattern))
    checks = root / "evals" / "checks"
    if checks.is_dir():
        found += sorted(p for p in checks.rglob("*") if p.is_file())
    return found


def _hits(files: list[Path], names: dict[str, str]) -> list[str]:
    hits: list[str] = []
    for f in files:
        try:
            text = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for token in sorted(set(TOKEN.findall(text))):
            if token in names:
                hits.append(f"{f.name}: {names[token]} {token}")
    return hits


def test_the_scan_reads_names_from_other_specs() -> None:  # PNT-AC1 AC 9
    names = _names()
    assert names and "behaviour id" in set(names.values()) and "spec file" in set(names.values())
    assert "overview.spec.md" not in names


def test_no_prompt_brief_rule_check_or_fixture_names_another_repositorys_document() -> None:  # PNT-AC1 AC 9
    hits = _hits(_scanned(ROOT), _names())
    assert hits == [], "\n".join(hits)


def test_a_copy_naming_a_spec_path_or_a_behaviour_id_of_another_package_is_named(tmp_path: Path) -> None:  # PNT-AC1 AC 9
    names = _names()
    spec_file = next(n for n, k in names.items() if k == "spec file")
    behaviour = next(n for n, k in names.items() if k == "behaviour id")
    (tmp_path / "prompts").mkdir()
    path_copy = tmp_path / "prompts" / "one.md"
    path_copy.write_text(f"Read `docs/specs/{spec_file}` first.\n", encoding="utf-8")
    id_copy = tmp_path / "prompts" / "two.md"
    id_copy.write_text(f"Keep {behaviour} true.\n", encoding="utf-8")
    hits = _hits(_scanned(tmp_path), names)
    assert any(h.startswith("one.md") and spec_file in h for h in hits)
    assert any(h.startswith("two.md") and behaviour in h for h in hits)


def test_a_copy_naming_the_overview_spec_is_not_named(tmp_path: Path) -> None:  # PNT-AC1 AC 9
    (tmp_path / "prompts").mkdir()
    (tmp_path / "prompts" / "one.md").write_text("Read `docs/specs/overview.spec.md` first.\n", encoding="utf-8")
    assert _hits(_scanned(tmp_path), _names()) == []


def test_the_architectural_fixtures_use_the_made_up_prefix_and_no_scanned_id() -> None:  # PNT-AC1 AC 9
    names = _names()
    for name in ("test_architectural_triage.py", "test_architectural_discovery.py", "test_architectural_replay.py",
                 "test_architectural_mark.py"):
        path = ROOT / "tests" / name
        if path.is_file():
            assert _hits([path], names) == [], name
