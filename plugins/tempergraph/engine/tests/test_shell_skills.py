"""Structure of the plugin's shell skills (SHL-AC1, T9.2.6): frontmatter, links, no shipped workflow named
(SHL-AC1), and every engine verb and option a skill tells the model to run exists in the CLI."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import pytest

from tempergraph.cli.main import VERBS, _parser

from .test_source_rules import SHIPPED_WORKFLOW_NAMES

PLUGIN = Path(__file__).resolve().parents[2]
SKILLS = sorted((PLUGIN / "skills").glob("*/SKILL.md"))
CALL = re.compile(r"`tempergraph ([^`]+)`")


def _files(skill: Path) -> list[Path]:
    return [skill, *sorted((skill.parent / "references").rglob("*.md"))]


def _options(parser: argparse.ArgumentParser, words: list[str]) -> set[str]:
    """The options valid after `words` (verb, then sub-verbs) in the built parser."""
    found: set[str] = set()
    for act in parser._actions:
        found |= {o for o in act.option_strings if o.startswith("--")}
        if isinstance(act, argparse._SubParsersAction) and words and words[0] in act.choices:
            found |= _options(act.choices[words[0]], words[1:])
    return found


def test_there_are_skills() -> None:
    assert any(p.parent.name == "author" for p in SKILLS)


@pytest.mark.parametrize("skill", SKILLS, ids=[p.parent.name for p in SKILLS])
def test_frontmatter_links_and_size(skill: Path) -> None:
    text = skill.read_text(encoding="utf-8")
    front = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert front
    fields = dict(line.split(": ", 1) for line in front.group(1).splitlines())
    assert set(fields) <= {"name", "description", "allowed-tools"}
    assert fields["name"] == skill.parent.name and 20 < len(fields["description"]) <= 1024
    assert len(text.splitlines()) < 500  # a core under 500 lines, references read on demand (SHL-B7, SHL-B8, SHL-B11)
    for f in _files(skill):
        for target in re.findall(r"\]\(([^)#:]+)\)", f.read_text(encoding="utf-8")):
            assert (f.parent / target).exists(), f"{f.relative_to(PLUGIN)} links {target}"


@pytest.mark.parametrize("skill", SKILLS, ids=[p.parent.name for p in SKILLS])
def test_no_shipped_workflow_is_named(skill: Path) -> None:  # SHL-AC1
    for f in _files(skill):
        text = f.read_text(encoding="utf-8")
        assert not [w for w in SHIPPED_WORKFLOW_NAMES if w in text], f


@pytest.mark.parametrize("skill", SKILLS, ids=[p.parent.name for p in SKILLS])
def test_every_engine_call_exists(skill: Path) -> None:
    parser = _parser()
    calls = 0
    for f in _files(skill):
        for call in CALL.findall(f.read_text(encoding="utf-8")):
            words = [w for w in call.split() if not w.startswith(("<", "[", "--", "-")) and "|" not in w]
            verb = call.split()[0]
            assert verb in VERBS, f"{f.name}: {call}"
            valid = _options(parser, words)
            for opt in re.findall(r"(?<![\w-])(--[a-z][a-z-]*)", call):
                assert opt in valid, f"{f.name}: `tempergraph {call}` passes {opt}, which is not built"
            calls += 1
    assert calls > 0 or skill.parent.name == "bootstrap"  # the bootstrap skill runs its helper, not the engine


READ_ONLY = re.compile(r"^(Read|Grep|Glob|Bash\((git (status|log|diff)|ls|cat|grep|ps|tempergraph (status|facts|events|logs|attention|list|graph|"
                       r"validate|audit|workflows list|executors|worktree list|outcome show|upgrade-check|"
                       r"install --check|author show)):\*\))$")


def test_troubleshooter_grant_is_read_only() -> None:
    """SHL-B5, SHL-B12, SHL-B13: the troubleshooter's `allowed-tools` holds read rules only, and its text forbids the one flag a
    prefix cannot exclude."""
    text = (PLUGIN / "skills" / "troubleshoot" / "SKILL.md").read_text(encoding="utf-8")
    grant = re.search(r"^allowed-tools: (.+)$", text, re.M)
    assert grant
    rules = [r.strip() for r in grant.group(1).split(", ")]
    assert rules and all(READ_ONLY.match(r) for r in rules), [r for r in rules if not READ_ONLY.match(r)]
    assert "--stamp" in text


def test_install_skill_runs_only_its_fixed_commands() -> None:
    """LSK-AC3, structurally: every command the install skill names is the launcher's or the shim's."""
    text = (PLUGIN / "skills" / "install" / "SKILL.md").read_text(encoding="utf-8")
    commands = re.findall(r"`(<plugin>/bin/tempergraph [^`]+|<shim> [^`]+|tempergraph [^`]+)`", text)
    allowed = ("<plugin>/bin/tempergraph install", "<shim> workflows list", "<shim> executors --probe",
               "<shim> workflows register", "tempergraph executors")
    assert commands and all(c.startswith(allowed) for c in commands), commands
    for c in commands:
        if c.startswith("<plugin>/bin/tempergraph install"):
            from tempergraph.install.bootstrap import parser

            known = {o for a in parser()._actions for o in a.option_strings}
            assert set(re.findall(r"--[a-z-]+", c)) <= known, c


def test_evals_skill_proposes_only_on_request_and_never_confirms() -> None:
    """SHL-AC7 (SHL-B18, SHL-B19): the evals skill records a label only as a proposal and only when a person asks,
    never runs `evals confirm`, and names `evals sheet` and `evals confirm` as the person's commands."""
    skill = PLUGIN / "skills" / "evals" / "SKILL.md"
    text = " ".join(" ".join(f.read_text(encoding="utf-8") for f in _files(skill)).split())
    assert re.search(r"only when a person asks", text)
    assert re.search(r"proposed label|proposal", text)
    assert "Never run `tempergraph evals confirm`" in text
    assert re.search(r"never writes a gold label", text)
    assert "`tempergraph evals sheet" in text
    sentences = re.split(r"(?<=[.;:])\s+(?=[A-Z])", text)
    mentions = [s for s in sentences if "evals confirm" in s]
    assert mentions
    for s in mentions:
        assert re.search(r"[Nn]ever|person|themselves", s), f"the skill may run `evals confirm`: {s}"


def test_evals_skill_tells_a_person_how_to_confirm_and_what_to_say_to_a_relay() -> None:
    """AC 4, SHL-AC9 (SHL-B20): the evals skill names the two commands for the person's own terminal and says that, for
    an agent to relay the confirmation, the person's own message must name `evals confirm`."""
    skill = PLUGIN / "skills" / "evals" / "SKILL.md"
    text = " ".join(" ".join(f.read_text(encoding="utf-8") for f in _files(skill)).split())
    assert "`tempergraph evals sheet" in text
    assert "`tempergraph evals confirm" in text
    assert "own terminal" in text
    assert re.search(r"own message[^.]*names? `evals confirm`", text)
    assert "run evals confirm" in text
    # LPC-AC13: the phrase of a relayed label, the moment and the negation
    assert re.search(r"`evals label`", text)
    assert re.search(r"after the sheet was printed", text)
    assert re.search(r"no negation word before the phrase in its sentence", text)
    assert re.search(r"`evals add` refuses a line that is only an? (e-?mail )?address, a long mixed token or a known "
                     r"credential prefix", text)


def test_operator_marks_its_answers_and_waits_once() -> None:
    """SHL-AC8 (SHL-B17): every `run` and `resume` the operator skill names carries `--as-agent`, and it waits on
    several threads with `wait --any`; the troubleshooter reads `events`, `logs` and `attention`."""
    text = (PLUGIN / "skills" / "operate" / "SKILL.md").read_text(encoding="utf-8")
    calls = CALL.findall(text)
    starts = [c for c in calls if c.split()[0] in ("run", "resume") and "--check" not in c]
    assert starts and all("--as-agent" in c for c in starts), starts
    decided = [c for c in starts if c.startswith("resume") and "--decision" in c]
    assert decided and all("--reason" in c for c in decided), decided  # CLI-B30
    assert any(c.startswith("wait ") and "--any" in c for c in calls)
    grant = re.search(r"^allowed-tools: (.+)$",
                      (PLUGIN / "skills" / "troubleshoot" / "SKILL.md").read_text(encoding="utf-8"), re.M)
    assert grant and all(f"Bash(tempergraph {v}:*)" in grant.group(1) for v in ("events", "logs", "attention"))


def test_operator_records_a_defect_found_after_a_pass() -> None:
    """SHL-AC10, AC 9: the operator skill's step for exit 0 names `improve defect` with every option of a record,
    options the CLI parser builds, as `--as-agent`, and says an agent's record is filed by the rules of a person's."""
    skill = (PLUGIN / "skills" / "operate" / "SKILL.md").read_text(encoding="utf-8")
    steps = [s for s in re.split(r"(?m)^(?=\d+\. |## )", skill) if re.match(r"\d+\. \*\*On exit 0\*\*", s)]
    assert len(steps) == 1, "one numbered step handles exit 0"
    text = " ".join(steps[0].split())
    calls = [c for c in CALL.findall(text) if c.startswith("improve defect ")]
    assert calls, "no `improve defect` call in the step for exit 0"
    call = calls[0]
    given = set(re.findall(r"--[a-z-]+", call))
    assert {"--unit", "--criterion", "--kind", "--severity", "--decidable", "--as-agent"} <= given
    assert "none" in call and "<thread>" in call
    assert given <= _options(_parser(), call.split()[:2])
    assert re.search(r"same rules as a person", text) and "defects.agent_may_file" in text
