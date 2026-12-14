"""Every command and option of the CLI says what it does, in words a reader can act on (CLI-B31)."""

from __future__ import annotations

import argparse
import json
import re
from collections.abc import Iterator

import pytest

from tempergraph.cli.main import COMMANDS, HELP_GROUPS, OPERATOR_REASONS, _parser, main

# A behaviour id (`CLI-B6`, `RRN-AC5`) or a spec code in parentheses (`(EVT)`): references for maintainers, not readers.
SPEC_REF = re.compile(r"\b[A-Z]{2,4}-(?:B|AC)\d+\b|\([A-Z]{2,4}\)")


Parsers = Iterator[tuple[tuple[str, ...], argparse.ArgumentParser]]


def _parsers(p: argparse.ArgumentParser, path: tuple[str, ...] = ()) -> Parsers:
    yield path, p
    for a in p._actions:
        if isinstance(a, argparse._SubParsersAction):
            for name, sub in a.choices.items():
                yield from _parsers(sub, (*path, name))


def _helps(p: argparse.ArgumentParser, path: tuple[str, ...]) -> Iterator[tuple[str, str | None]]:
    for a in p._actions:
        if isinstance(a, argparse._SubParsersAction):
            texts = {c.dest: c.help for c in a._choices_actions}
            for name in a.choices:
                yield " ".join((*path, name)), texts.get(name)
        elif a.dest != "help" and a.help is not argparse.SUPPRESS:
            yield f"{' '.join(path) or 'tempergraph'} {'/'.join(a.option_strings) or a.dest}", a.help


def test_every_command_and_option_has_help_and_no_spec_ids() -> None:
    # CLI-AC22 (CLI-B31)
    missing, cited = [], []
    for path, p in _parsers(_parser()):
        for where, text in _helps(p, path):
            if not (text and text.strip()):
                missing.append(where)
            elif SPEC_REF.search(text):
                cited.append(f"{where}: {text}")
        for line in p.format_help().splitlines():
            if SPEC_REF.search(line):
                cited.append(f"{' '.join(path) or 'tempergraph'} --help: {line.strip()}")
    assert not missing, "no help text: " + ", ".join(missing)
    assert not cited, "help names a spec id:\n" + "\n".join(cited)


def test_every_relayed_help_counts_the_turns_after_what_was_shown() -> None:
    # AC 2: no `--relayed` help speaks of the person's last turn or message
    found = []
    for path, p in _parsers(_parser()):
        for a in p._actions:
            if "--relayed" in a.option_strings:
                found.append((" ".join(path) or "tempergraph", " ".join(str(a.help).split())))
    assert found
    for where, text in found:
        assert "last turn" not in text and "last message" not in text, f"{where}: {text}"
        assert "turns after what was shown" in text, f"{where}: {text}"


def test_resume_help_describes_its_arguments_and_spelled_settings() -> None:
    # CLI-AC22 (CLI-B31): the GIVEN of the spec, through the printed help
    resume = dict(_parsers(_parser()))[("resume",)]
    flat = " ".join(resume.format_help().split())
    for option, words in (("workflow", "the workflow of the thread"), ("thread", "the thread: <workflow>/<task id>"),
                          ("--feedback FEEDBACK", "feedback for the next attempt"),
                          ("--model MODEL", "the model of every step")):
        assert f"{option} {words}" in flat, option


def test_wait_help_shows_the_default_timeout_and_the_exit_codes(capsys: pytest.CaptureFixture[str]) -> None:
    # CLI-AC24 (CLI-B33), AC 3: what `tempergraph wait --help` prints
    default = dict(_parsers(_parser()))[("wait",)].parse_args(["x/y"]).timeout
    assert main(["wait", "--help"]) == 0
    printed = capsys.readouterr().out
    flat = " ".join(printed.split())
    assert f"default {default:g}" in flat
    for code, words in (
        ("0", "finished"), ("2", "usage or preflight refusal"), ("3", "paused for a person"),
        ("4", "stopped"), ("5", "budget spent or infra failure"),
        ("124", "timeout passed with a thread still running"),
    ):
        assert f"{code} {words}" in flat, code
    assert "new gate verdict" in flat and "without --any" in flat
    assert "5 budget spent or infra failure (also" not in flat  # 5 is no timeout
    assert not SPEC_REF.search(printed)


def test_wait_help_says_what_timeout_zero_and_skip_stopped_do(capsys: pytest.CaptureFixture[str]) -> None:
    # CLI-AC25 (CLI-B34), AC 2: --timeout 0, a negative value and --skip-stopped in `wait --help`
    assert main(["wait", "--help"]) == 0
    printed = capsys.readouterr().out
    flat = " ".join(printed.split())
    assert "--timeout" in flat and "0 waits with no time limit" in flat
    assert "negative" in flat and "refused" in flat
    assert "--skip-stopped" in flat and "not running when the wait began" in flat
    assert not SPEC_REF.search(printed)


def _tree_names(doc: dict) -> set[tuple[str, ...]]:
    out = set()

    def walk(v: dict, path: tuple[str, ...]) -> None:
        here = (*path, v["name"])
        out.add(here)
        for a in v["arguments"]:
            out.add((*here, a["name"]))
        for s in v["verbs"]:
            walk(s, here)

    for v in doc["verbs"]:
        walk(v, ())
    return out


def _parser_names() -> set[tuple[str, ...]]:
    out = set()
    for path, p in _parsers(_parser()):
        if not path:
            continue
        out.add(path)
        for a in p._actions:
            if isinstance(a, argparse._SubParsersAction) or a.dest == "help" or a.help is argparse.SUPPRESS:
                continue
            name = a.option_strings[-1] if a.option_strings else (a.metavar if isinstance(a.metavar, str) else a.dest)
            out.add((*path, name))
    return out


def test_help_json_prints_the_whole_command_tree(capsys: pytest.CaptureFixture[str]) -> None:
    # CLI-AC23 (CLI-B32)
    assert main(["help", "--json"]) == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["schema_version"] == 1 and doc["program"] == "tempergraph"
    assert doc["groups"] == [title for title, _ in HELP_GROUPS]
    names = [v["name"] for v in doc["verbs"]]
    assert sorted(names) == sorted(set(names)) == sorted(COMMANDS)
    group = {v: t for t, verbs in HELP_GROUPS for v in verbs}
    assert all(v["group"] == group[v["name"]] for v in doc["verbs"])
    assert _tree_names(doc) == _parser_names()
    verbs = {v["name"]: v for v in doc["verbs"]}
    resume = {a["name"]: a for a in verbs["resume"]["arguments"]}
    assert resume["workflow"]["positional"] and resume["thread"]["help"]
    assert resume["--reason"]["choices"] == list(OPERATOR_REASONS)
    assert {"add", "tick"} <= {s["name"] for s in verbs["schedule"]["verbs"]}
    assert [a["name"] for a in doc["options"]] == ["--state-root"]
