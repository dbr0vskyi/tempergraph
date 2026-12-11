"""Issue 566: the triage step previews its gate's check, and its prompt shows one worked `## Change` section that
passes the quick lane's limits in a repository that declares its command (ts-tri-preview, ts-tri-previewed,
ts-tri-example)."""

from __future__ import annotations

import importlib
import json
import re
import time
from pathlib import Path
from typing import Any

from tempergraph.run.checks import CheckContext, GitFacts, run_check
from tempergraph.package.loader import load_package

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
fmt = importlib.import_module("tgwf_temperspec.specfmt")
PROMPT = ROOT / "prompts" / "triage.md"
NOTE = "docs/tasks/i1.triage.md"

HEAD = """# Triage: i1

## Task

The loader reports a missing config file.

## Acceptance criteria

1. A missing config file is reported by its path

## Intent

- Goal: the tool reports a missing config file
- In scope: the criterion
- Out of scope: the rest
- Assumptions: None

## Existing documents

- `{spec}`: states the loader

## Uncertainties

None

## Gaps

- G1 spec update: the message. `{spec}` states the loader. Findable

## Route

- Deliver: code
- Route: quick

"""


def _example() -> str:
    """The worked `## Change` section of the prompt, as the session reads it."""
    text = PROMPT.read_text(encoding="utf-8")
    blocks = [b for b in re.findall(r"```markdown\n(.*?)```", text, re.S) if "## Change" in b]
    assert len(blocks) == 1, "the triage prompt holds one worked Change section"
    return "\n".join(line.strip() for line in blocks[0].splitlines()) + "\n"


def _repo(tmp_path: Path, note: str, *, declared: tuple[str, ...] = ("pytest",)) -> Path:
    """A fixture repository: the example's spec file, a commands file and the note in `docs/tasks/`."""
    change = fmt.parse_triage(note).change_specs
    for spec, _ in change:
        (tmp_path / spec).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / spec).write_text("# Config file\n", encoding="utf-8")
    (tmp_path / "tempergraph.commands.json").write_text(
        json.dumps({"schema_version": 1, "commands": list(declared)}), encoding="utf-8")
    (tmp_path / NOTE).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / NOTE).write_text(note, encoding="utf-8")
    return tmp_path


def _note(change: str) -> str:
    spec = fmt.parse_triage(HEAD.format(spec="x") + change).change_specs[0][0]
    return HEAD.format(spec=spec) + change


def _check(work: Path, *, preview: bool) -> list[Any]:
    ctx = CheckContext(unit="triage", workdir=work, request={"task_id": "i1"},
                       artifacts={} if preview else {"triage": {"triage_note": NOTE}},
                       values={} if preview else {"triage": {"route": "quick", "gaps": "some"}},
                       git=GitFacts(changed_paths=(NOTE,)), allow=SPEC.allow_commands,
                       out_dir=work.parent / f"{work.name}.out", deadline_at=time.monotonic() + 60, preview=preview)
    return list(run_check(SPEC.units["triage"].gate, ctx)[0].findings)


def _route_fails(found: list[Any]) -> list[str]:
    return sorted(f.message for f in found if f.criterion == "ts-tri-route" and f.status == "fail")


def test_ts_tri_preview_the_step_declares_the_preview_and_the_prompt_says_when_to_call_and_end() -> None:
    step = SPEC.units["triage"].step
    assert step is not None and step.self_check is True
    text = " ".join(PROMPT.read_text(encoding="utf-8").split()).lower()
    assert "no shell except the check preview" in text and "this step has no shell:" not in text
    checks = importlib.import_module("tgwf_temperspec.checks")
    found = checks._prompt_says("ts-tri-preview")
    assert [f.status for f in found] == ["pass"], [f.message for f in found]


def test_ts_tri_example_the_worked_change_section_passes_the_quick_lane_in_a_repository_that_declares_it(
        tmp_path: Path) -> None:
    change = _example()
    note = _note(change)
    parsed = fmt.parse_triage(note)
    assert parsed.change_specs and all("/" in p and p.endswith(".spec.md") for p, _ in parsed.change_specs)
    work = _repo(tmp_path, note)
    assert fmt.quick_problems(parsed, spec_exists=lambda p: (work / p).is_file()) == []
    found = _check(work, preview=False)
    assert _route_fails(found) == []
    assert any(f.criterion == "ts-tri-route" and f.status == "pass" for f in found)


def test_ts_tri_example_the_same_section_fails_the_route_where_its_command_is_not_declared(tmp_path: Path) -> None:
    work = _repo(tmp_path, _note(_example()), declared=("make",))
    assert any("not declared" in m for m in _route_fails(_check(work, preview=False)))


def test_ts_tri_previewed_the_preview_reads_the_unhanded_note_and_lists_the_gates_route_failures(
        tmp_path: Path) -> None:
    bad = _example().replace("CFG-AC6)", "CFG-AC6, CFG-AC7, CFG-AC8, CFG-AC9)")
    work = _repo(tmp_path, _note(bad))
    preview, gate = _check(work, preview=True), _check(work, preview=False)
    assert _route_fails(preview) == _route_fails(gate) != []
    assert any("4 criterion ids" in m for m in _route_fails(preview))
    assert not [f for f in preview if f.criterion == "ts-tri-commit"]
    assert [f for f in gate if f.criterion == "ts-tri-commit"]
