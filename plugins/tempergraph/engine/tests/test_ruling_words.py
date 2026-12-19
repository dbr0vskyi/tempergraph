"""The one sentence about a ruling and the continuation command (RCW-B1, RCW-B2, RCW-B4, RCW-B6)."""

from __future__ import annotations

import contextlib
import json
from pathlib import Path

import pytest

from tempergraph.cli.main import main
from tempergraph.improve.pause_facts import OPERATOR_REASONS
from tempergraph.ruling_words import RULING_WORDS, continuation_command

PLUGIN = Path(__file__).resolve().parents[2]


def _squash(text: str) -> str:
    """Remove all whitespace, so a wrapped help line or a wrapped paragraph compares equal."""
    return "".join(text.split())


def _places(capsys: pytest.CaptureFixture[str]) -> dict[str, str]:
    assert main(["help", "--json"]) == 0
    doc = json.loads(capsys.readouterr().out)
    verbs = {v["name"]: v for v in doc["verbs"]}
    places = {}
    for verb in ("resume", "rerun"):
        arg = next(a for a in verbs[verb]["arguments"] if a["name"] == "--ruling")
        places[f"help json {verb}"] = arg["help"]
        with contextlib.suppress(SystemExit):
            main([verb, "--help"])
        places[f"help text {verb}"] = capsys.readouterr().out
    places["operate skill"] = (PLUGIN / "skills/operate/SKILL.md").read_text(encoding="utf-8")
    places["pauses page"] = (PLUGIN / "skills/run/references/pauses.md").read_text(encoding="utf-8")
    places["guide"] = (PLUGIN / "docs/guides/running-workflows.guide.md").read_text(encoding="utf-8")
    return places


def test_the_sentence_says_what_a_ruling_may_do_and_how_to_leave_a_criterion_out() -> None:
    # RCW-AC2 (RCW-B1)
    assert "how to read a criterion" in RULING_WORDS
    assert "settle a dispute between judges" in RULING_WORDS
    assert "does not change what a run must deliver" in RULING_WORDS
    assert "tempergraph run <workflow> <request> --continues <workflow>/<task id> --left-out <label>=<reason>" in RULING_WORDS
    assert "--changed" in RULING_WORDS


def test_every_place_holds_the_sentence_word_for_word_and_a_changed_word_fails(
        capsys: pytest.CaptureFixture[str]) -> None:
    # RCW-AC1, AC 1 (RCW-B1, RCW-B2, RCW-B4)
    places = _places(capsys)
    squashed = _squash(RULING_WORDS)
    for name, text in places.items():
        assert squashed in _squash(text), name
    changed = _squash(RULING_WORDS.replace("never", "ever").replace("judges", "judge"))
    assert changed != squashed
    for name, text in places.items():
        assert changed not in _squash(text), name


def test_the_continuation_command_names_the_thread_and_no_request_word() -> None:
    # RCW-B6
    reasons = "|".join(OPERATOR_REASONS)
    assert continuation_command("w/a") == (
        f"tempergraph run w <request> --continues w/a --left-out <label>=<reason> --reason <{reasons}>")
    assert reasons == "engine_defect|judge_error|environment|plan|request|other"


def test_the_help_verb_needs_no_langgraph() -> None:
    """The site's tests run `help --json` from source with only the standard library: the words module and the CLI
    must import without langgraph."""
    import subprocess
    import sys
    code = "import sys; sys.modules['langgraph'] = None; import tempergraph.cli.main, tempergraph.ruling_words"
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr[-400:]
