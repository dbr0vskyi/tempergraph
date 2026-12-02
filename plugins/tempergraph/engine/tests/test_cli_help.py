"""Every command and option of the CLI says what it does, in words a reader can act on (CLI-B31)."""

from __future__ import annotations

import argparse
import re
from collections.abc import Iterator

from tempergraph.cli.main import _parser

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


def test_resume_help_describes_its_arguments_and_spelled_settings() -> None:
    # CLI-AC22 (CLI-B31): the GIVEN of the spec, through the printed help
    resume = dict(_parsers(_parser()))[("resume",)]
    flat = " ".join(resume.format_help().split())
    for option, words in (("workflow", "the workflow of the thread"), ("thread", "the thread: <workflow>/<task id>"),
                          ("--feedback FEEDBACK", "feedback for the next attempt"),
                          ("--model MODEL", "the model of every step")):
        assert f"{option} {words}" in flat, option
