"""The words the engine writes for `entered_from` and for a decision are in their closed lists (LRF-B23, LRF-AC11).

The test reads the engine's own definitions (the `Decision.word` annotation, the decision literals of the runner and
the `entered_from` strings of the run modules, by `ast`), so it fails when the engine adds a word the list lacks.
"""

from __future__ import annotations

import ast
import importlib
import inspect
from typing import get_args, get_type_hints

from tempergraph.contracts import Decision
from tempergraph.improve import issue_context, report_sets

from .test_loop_report_fields import FACTS, _records, friction_finding

RUN_MODULES = ("nodes", "gate", "rerun", "subrun")


def _tree(name: str) -> ast.AST:
    module = importlib.import_module(f"tempergraph.run.{name}")
    return ast.parse(inspect.getsource(module))


def _prefix(node: ast.AST) -> str | None:
    """The word a string or an f-string starts with, up to the first `:`; None when it starts with a value."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value.partition(":")[0]
    if isinstance(node, ast.JoinedStr) and node.values and isinstance(node.values[0], ast.Constant):
        text = str(node.values[0].value)
        return text.partition(":")[0] if ":" in text or len(node.values) == 1 else None
    return None


def _returned(node: ast.expr) -> set[str]:
    """The words a returned expression is: a string, an f-string, or either branch of a conditional of those."""
    if isinstance(node, ast.IfExp):
        return _returned(node.body) | _returned(node.orelse)
    w = _prefix(node)
    return {w} if w is not None else set()


def _entered_from_words() -> set[str]:
    words: set[str] = set()
    for name in RUN_MODULES:
        for node in ast.walk(_tree(name)):
            if isinstance(node, ast.keyword) and node.arg == "entered_from":
                if (w := _prefix(node.value)) is not None:
                    words.add(w)
            elif isinstance(node, ast.Dict):
                for k, v in zip(node.keys, node.values, strict=True):
                    if isinstance(k, ast.Constant) and k.value == "entered_from" and (w := _prefix(v)) is not None:
                        words.add(w)
            elif isinstance(node, ast.FunctionDef) and node.name in ("_entered_from", "_entered"):
                for ret in (n for n in ast.walk(node) if isinstance(n, ast.Return) and n.value is not None):
                    words |= {w for w in _returned(ret.value) if w}
    return words


def _decision_words() -> set[str]:
    words = set(get_args(get_type_hints(Decision)["word"]))
    for node in ast.walk(_tree("runner")):
        if isinstance(node, ast.Dict):
            for k, v in zip(node.keys, node.values, strict=True):
                if isinstance(k, ast.Constant) and k.value == "decision" and isinstance(v, ast.Constant) \
                        and isinstance(v.value, str):
                    words.add(v.value)
    return words


def test_lrf_ac11_the_engine_reads_words_for_entered_from_and_decisions() -> None:  # LRF-AC11
    assert {"join", "start", "proceed", "rerun", "back", "rearm"} <= _entered_from_words()
    assert {"proceed", "retry", "back", "rewind", "stop", "event", "answer", "deadline", "usage_limit"} \
        <= _decision_words()


def test_lrf_ac11_every_decision_word_the_engine_writes_is_in_the_closed_list() -> None:  # LRF-AC11, LRF-B23, AC 5
    missing = _decision_words() - report_sets.DECISIONS
    assert not missing, sorted(missing)
    assert report_sets.closed("decision") == report_sets.DECISIONS


def test_lrf_ac11_every_entered_from_word_the_engine_writes_is_in_the_closed_list() -> None:  # LRF-AC11, LRF-B23, AC 5
    written = _entered_from_words() | {w for w in _decision_words() if w in ("back", "rewind", "rearm", "rerun")}
    missing = {w for w in written if w and w not in report_sets.ENTERED_FROM}
    assert not missing, sorted(missing)
    assert "join" in report_sets.ENTERED_FROM


def test_lrf_ac11_a_line_that_entered_from_join_and_an_answered_event_decision_read_as_written() -> None:  # LRF-AC11
    recs = [*_records()[:-1], {"kind": "unit_entered", "unit": "draft", "visit": 1, "entered_from": "join"},
            _records()[-1]]
    lines, _ = issue_context.log_lines(recs, ["draft"])
    assert any("unit_entered" in ln and "entered_from=join" in ln.split() for ln in lines), lines
    got = issue_context.answers(
        _records(), [friction_finding("judge_blocked:c1", "fault", "workflow")], ["draft"],
        facts={**FACTS, "decision": "event"}, declared={"workflow": "demo", "units": ["draft"], "criteria": ["c1"]})
    assert "decision `event`" in got["answered"], got["answered"]
    assert "not recorded" not in got["answered"].split(";")[0]
