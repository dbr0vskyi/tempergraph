"""How model-facing text is built (PRA-B12, PRA-B13; GitHub issue #227): measures in `audit prompts` and the two
advisory definition rules, each with a fixture that raises it and a clean one that does not."""

from __future__ import annotations

import dataclasses
import io
import json
from pathlib import Path
from typing import Any

from tempergraph.audit import audit
from tempergraph.audit import catalog as cat
from tempergraph.audit.text_health import measure, sentences
from tempergraph.cli.main import main
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import standin
from tempergraph.package.loader import load_package

from .fixtures.packages import minimal_package, write
from .test_audit import ctx

HEAVY = "Write release notes for {request} into notes.md.\n\n" + "\n".join(
    f"- Never touch file {i}." for i in range(22)) + "\n"
SHARED = "Every claim in the notes cites the commit that makes it true, with its short hash."


def _rules(root: Path, tmp: Path) -> list[Any]:
    lp = load_package(root)
    return audit(lp.spec, {"definition"}, ctx(tmp), manifest=lp.manifests.engine).findings


def _rows(root: Path, tmp: Path) -> dict[str, Any]:
    out = io.StringIO()
    reg = Registry()
    reg.register(standin("claude"))
    assert main(["audit", "prompts", str(root), "--layer", "definition"], registry=reg, cwd=tmp, out=out,
                err=io.StringIO()) == 0
    return {r["file"]: r for r in json.loads(out.getvalue())["files"]}


def test_pra_ac7_measures_count_prohibitions_reasons_and_goal_branches() -> None:  # PRA-AC7 (PRA-B12)
    m = measure("Never edit tests, because a weakened test hides the defect.\n\nIf the plan has phases, run each.\n")
    assert (m.prohibitions, m.reasons) == (1, 1)
    assert 0 < m.goal_branch_share < 1
    assert measure("").goal_branch_share == 0.0
    assert sentences("Short one. " + SHARED) == {SHARED.lower()}


def test_pra_ac7_the_prompts_matrix_holds_sizes_structure_and_step_files(tmp_path: Path) -> None:  # PRA-AC7 (PRA-B12)
    root = minimal_package(tmp_path)
    manifest = json.loads((root / "tempergraph.json").read_text())
    write(root, "tempergraph.json", manifest | {"step_files": ["rules/*.md"]})
    write(root, "rules/notes.rule.md", "# Notes\n\nA heading per change kind.\n")
    write(root, "prompts/draft.md", "Write release notes for {request} into notes.md, following `rules/notes.rule.md`.\n")
    rows = _rows(root, tmp_path)
    draft = rows["prompts/draft.md"]
    assert draft["size"]["rendered"] > draft["size"]["chars"]  # the engine's blocks are appended
    assert draft["size"]["must_read_files"] == ["rules/notes.rule.md"]
    assert draft["size"]["must_read"] >= draft["size"]["rendered"] + len("# Notes\n\nA heading per change kind.\n")
    assert set(draft["structure"]) >= {"prohibitions", "reasons", "prohibitions_per_reason", "goal_branch_share",
                                       "repeated_sentences"}
    assert rows["rules/notes.rule.md"]["role"] == "step_file"
    assert rows["rules/notes.rule.md"]["used_by"] == ["draft:step_file"]


def test_pra_ac8_constraint_heavy_text_is_flagged_and_clean_text_is_not(tmp_path: Path) -> None:  # PRA-AC8 (PRA-B13)
    clean = minimal_package(tmp_path / "clean")
    assert not [f for f in _rules(clean, tmp_path) if f.rule.startswith("prompt-")]
    heavy = minimal_package(tmp_path / "heavy")
    write(heavy, "prompts/draft.md", HEAVY)
    found = [f for f in _rules(heavy, tmp_path) if f.rule == "prompt-constraint-heavy"]
    assert len(found) == 1 and found[0].unit == "draft" and found[0].severity == "warning"
    assert found[0].evidence["prohibitions"] == 22


def test_pra_ac8_a_sentence_in_three_files_is_repeated_text(tmp_path: Path) -> None:  # PRA-AC8 (PRA-B13)
    root = minimal_package(tmp_path)
    write(root, "prompts/draft.md", f"Write release notes for {{request}} into notes.md. {SHARED}\n")
    write(root, "judges/draft.md", f"# Stance\n\nVerify the notes. {SHARED}\n\n# Brief\n\nRead notes.md.\n")
    assert not [f for f in _rules(root, tmp_path) if f.rule == "prompt-repeated-text"]  # two files: under 3
    write(root, "skills/style/SKILL.md", f"---\nname: style\ndescription: d\n---\n{SHARED}\n")
    found = [f for f in _rules(root, tmp_path) if f.rule == "prompt-repeated-text"]
    assert len(found) == 1 and len(found[0].evidence["files"]) == 3


def test_pra_ac8_thresholds_are_parameters_without_data() -> None:  # PRA-AC8 (PRA-B13)
    for name in ("prompt_prohibitions_per_reason", "prompt_repeat_files"):
        assert cat.PARAMS[name].source.startswith("default_no_data")
    assert cat.rule("prompt-constraint-heavy").severity == "warning"
    assert cat.rule("prompt-repeated-text").severity == "info"  # advisory: it never blocks a stamp


# -- dated prompt patterns (PRA-B14, PRA-AC9) -------------------------------------------------------------------------

PATTERN_RULES = {"prompt-pressure-words", "prompt-verification-ritual", "prompt-scripted-reasoning",
                 "prompt-standing-delegation", "prompt-unenforced-output-cap"}


def _patterns(root: Path, tmp: Path) -> list[Any]:
    return [f for f in _rules(root, tmp) if f.rule in PATTERN_RULES]


def _with_prompt(tmp: Path, text: str) -> Path:
    root = minimal_package(tmp)
    write(root, "prompts/draft.md", text)
    return root


def test_pra_ac9_a_ritual_and_a_booster_give_two_findings_and_a_named_check_gives_none(tmp_path: Path) -> None:
    # PRA-AC9 (PRA-B14)
    root = _with_prompt(tmp_path / "bad", "Write release notes for {request} into notes.md. You MUST keep it short.\n\n"
                        "Double-check your work before you finish.\n")
    found = _patterns(root, tmp_path)
    assert sorted(f.rule for f in found) == ["prompt-pressure-words", "prompt-verification-ritual"]
    assert all(f.severity == "info" and f.evidence["rule_version"] == 1 and f.location["line"] for f in found)
    assert not any(f.shown() for f in found)  # info stays out of the quiet default view
    good = _with_prompt(tmp_path / "good", "Write release notes for {request} into notes.md. Keep it short, because "
                        "a reader skims it.\n\nBefore you finish, run `grep -c TODO notes.md` and fix what it finds. "
                        "Think about what a reviewer would ask.\n")
    assert not _patterns(good, tmp_path)


def test_pra_ac9_each_pattern_has_a_fixture_that_fires_and_one_that_does_not(tmp_path: Path) -> None:  # PRA-AC9 (PRA-B14)
    from tempergraph.audit.prompt_patterns import find

    fire = {
        "pressure": "NEVER touch the lockfile.",
        "ritual": "Double-check your work.",
        "scripted": "Think step by step before answering.",
        "delegation": "You should always delegate research to a subagent.",
        "cap": "Keep the summary to at most 120 words.",
    }
    quiet = {
        "pressure": "IMPORTANT: keep the lockfile, because the build pins it.\nNever touch it by hand.",
        "ritual": "Double-check the output with `ruff check`.",
        "scripted": "State the goal and cite the evidence for each claim.",
        "delegation": "Delegate the log search to a subagent when it spans more than ten files.",
        "cap": "Keep the summary short enough to read in a minute.",
    }
    for kind, text in fire.items():
        assert [h.kind for h in find(text, 1)] == [kind], kind
    for kind, text in quiet.items():
        assert not find(text, 1), kind
    assert not find("MUST NOT happen.\n```\nNEVER\n```", 0)  # version 0 reads nothing
    assert [h.line for h in find("a\n\n```\nNEVER\n```\nIMPORTANT stuff.", 1)] == [6]  # fenced code is no instruction


def test_pra_ac9_a_cap_is_quiet_when_the_gate_has_a_check_and_a_package_can_pin_the_version(tmp_path: Path) -> None:
    # PRA-AC9 (PRA-B14)
    root = _with_prompt(tmp_path / "cap", "Write release notes for {request} into notes.md in at most 200 words.\n")
    assert not _patterns(root, tmp_path)  # the gate's check may be the one that counts
    lp = load_package(root)
    bare = dataclasses.replace(lp.spec, units={n: dataclasses.replace(u, gate=dataclasses.replace(u.gate, check=None))
                                               for n, u in lp.spec.units.items()})
    found = [f for f in audit(bare, {"definition"}, ctx(tmp_path)).findings if f.rule in PATTERN_RULES]
    assert [f.rule for f in found] == ["prompt-unenforced-output-cap"] and found[0].evidence["count"] == 1
    manifest = json.loads((root / "tempergraph.json").read_text())
    write(root, "prompts/draft.md", "Write notes for {request} into notes.md. NEVER skip the changelog.\n")
    write(root, "tempergraph.json", manifest | {"audit": {"prompt_pattern_version": 0}})
    assert not _patterns(root, tmp_path)
    write(root, "tempergraph.json", manifest | {"audit": {"ignore": [
        {"rule": "prompt-pressure-words", "reason": "the changelog is required by the release policy"}]}})
    lp = load_package(root)
    rep = audit(lp.spec, {"definition"}, ctx(tmp_path), manifest=lp.manifests.engine)
    (hit,) = [f for f in rep.findings if f.rule == "prompt-pressure-words"]
    assert hit.ignored is not None  # AUD-B14: an ignore with a reason silences it
