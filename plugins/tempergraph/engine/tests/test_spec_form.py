"""The engine's specs follow the spec rule of the docs README, and no old section reference is left (OVR-AC2, OVR-AC3).

The form checked here is the one the docs README states: a title, Purpose, optionally Depends on and Does not own
(the spec rule), Behaviours, Acceptance criteria and, while a question is open, Open questions; each behaviour a `WHEN … THE … SHALL …` line and at least one
`GIVEN … WHEN … THEN …` scenario; each criterion naming the behaviours it proves, every behaviour named by one.
"""

from __future__ import annotations

import re
from pathlib import Path

from .conftest import DOCS, REPO_ROOT

SPECS = sorted((DOCS / "specs").glob("*.spec.md"))
SECTIONS = ("Purpose", "Behaviours", "Acceptance criteria", "Open questions")
OPTIONAL = ("Depends on", "Does not own")  # between Purpose and Behaviours, in this order, each only with a row
BEHAVIOUR = re.compile(r"^### ([A-Z]{3})-B(\d+) \S")
STATEMENT = re.compile(r"^WHEN .+? THE .+? SHALL [a-z]")
SCENARIO = re.compile(r"^- GIVEN .+ WHEN .+ THEN .+")
CRITERION = re.compile(r"^- ([A-Z]{3})-AC(\d+) \(([^)]+)\): \S")


def _prefixes() -> set[str]:
    out = set()
    for p in SPECS:
        m = re.search(r"^### ([A-Z]{3})-B\d+", p.read_text(), re.M)
        if m:
            out.add(m.group(1))
    return out


def _problems(text: str) -> list[str]:
    lines = text.splitlines()
    found: list[str] = []
    if not lines or not lines[0].startswith("# "):
        found.append("first line is not the `# ` title")
    heads = [ln[3:].strip() for ln in lines if ln.startswith("## ")]
    lists = [h for h in heads if h in OPTIONAL]
    if lists != [h for h in OPTIONAL if h in lists] or heads[1:1 + len(lists)] != lists:
        found.append(f"`Depends on` and `Does not own` follow Purpose in that order: {heads}")
    heads = [h for h in heads if h not in OPTIONAL]
    if heads[:3] != list(SECTIONS[:3]) or heads[3:] not in ([], [SECTIONS[3]]):
        found.append(f"sections are {heads}")
    if "```" in text:
        found.append("a code block")
    if re.search(r"^\s*- \[[ x]\]", text, re.M):
        found.append("a checkbox")
    prefixes, behaviours, named = set(), [], set()
    for i, ln in enumerate(lines):
        m = BEHAVIOUR.match(ln)
        if m:
            bid = f"{m.group(1)}-B{m.group(2)}"
            behaviours.append(bid)
            body = []
            for nxt in lines[i + 1:]:
                if nxt.startswith("#"):
                    break
                body.append(nxt)
            filled = [b for b in body if b.strip()]
            if not filled or not STATEMENT.match(filled[0]):
                found.append(f"{bid}: first line is not `WHEN … THE … SHALL …`")
            if not any(SCENARIO.match(b) for b in filled):
                found.append(f"{bid}: no `- GIVEN … WHEN … THEN …` scenario")
        c = CRITERION.match(ln)
        if c:
            prefixes.add(c.group(1))
            named |= set(re.findall(r"[A-Z]{3}-B\d+", c.group(3)))
    # One prefix per spec; a behaviour moved by a split keeps its old id (spec-migration plan, Over the cap).
    if len(prefixes) > 1 or (behaviours and prefixes and behaviours[0].split("-")[0] not in prefixes):
        found.append(f"criteria prefixes {sorted(prefixes)} against first behaviour {behaviours[:1]}")
    found += [f"{b}: named by no criterion" for b in behaviours if b not in named]
    if len(set(behaviours)) != len(behaviours):
        found.append("a behaviour id defined twice")
    return found


def test_every_spec_follows_the_spec_rule() -> None:
    bad = {p.name: probs for p in SPECS if (probs := _problems(p.read_text()))}
    assert bad == {}, bad


def _index() -> str:
    """The index of the component specs: `specs/README.md`, which the overview's Purpose links."""
    overview = (DOCS / "specs" / "overview.spec.md").read_text().split("## Behaviours", 1)[0]
    assert "(README.md)" in overview, "the overview's Purpose does not link the index"
    return (DOCS / "specs" / "README.md").read_text()


def test_the_overview_names_every_spec() -> None:
    """OVR-AC2: every spec is named in the index the overview's Purpose links, once, by its path."""
    index = _index()
    wrong = {p.name: index.count(f"({p.name})") for p in SPECS
             if p.name != "overview.spec.md" and index.count(f"({p.name})") != 1}
    assert wrong == {}, wrong


def test_ac13_the_new_specs_are_named_and_the_budget_holds() -> None:
    """AC 13: the two new specs exist, the overview names them, none names a workflow, the check spec fits its budget."""
    names = ("command-run-environment.spec.md", "engine-identity.spec.md")
    overview = _index()
    for name in names:
        path = DOCS / "specs" / name
        assert path.is_file(), name
        assert f"({name})" in overview, name
        text = path.read_text().lower()
        for workflow in ("temperspec", "release-notes", "doc-refresh"):
            assert workflow not in text, (name, workflow)
    assert (DOCS / "specs" / "check-contract-and-command-runs.spec.md").stat().st_size <= 30720


def _scanned() -> list[Path]:
    skip = ("/node_modules/", "/.git/", "spec-migration.plan.md", "rationale-carried-from-the-engine-specs")
    out = []
    for p in (REPO_ROOT / "plugins").rglob("*"):
        s = p.as_posix()
        if p.is_file() and p.suffix in (".md", ".py", ".ts", ".tsx", ".json") and not any(k in s for k in skip):
            out.append(p)
    return out + [REPO_ROOT / "README.md", REPO_ROOT / "CLAUDE.md"]


def test_no_old_section_reference_is_left() -> None:
    """The section map in the spec-migration plan resolves old references; nothing outside it writes one."""
    engine = "|".join(sorted(_prefixes()))
    old = re.compile(rf"\b(?:{engine}) §\d|\b(?:{engine})-AC-\d|\b[Cc]ontracts? C\d+\b")
    hits = []
    for p in _scanned():
        try:
            text = p.read_text()
        except (UnicodeDecodeError, OSError):
            continue
        hits += [f"{p.relative_to(REPO_ROOT)}: {m.group(0)}" for m in old.finditer(text)]
    assert hits == [], hits[:20]
