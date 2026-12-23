"""Several items of a mapped unit waiting for a person at once: every one is a pending gate that `status`, `why`,
`facts` and `attention` name with its own blockers, each printed resume command is accepted as printed, an answer for one
item leaves the others pending, and a refused resume exits with the code its JSON states (MAP-B21, MAP-B6, HUM-B3,
CLI-B6, CON-B13)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding, CheckResult, WorkflowSpec
from tempergraph.durability.status import row
from tempergraph.run.runner import probe_resume, resume
from tempergraph.store.layout import state_root_path

from .test_cli import cli
from .test_map import NO_SLEEP
from .test_map_concurrent import ByItem, concurrent, go
from .test_run import registry

ITEMS = [{"id": f"p{n}", "text": f"Phase {n}"} for n in range(1, 4)]


def fails_p1_and_p3(ctx: Any) -> CheckResult:
    """The check of p1 and p3 fails every attempt, each with a message of its own."""
    if ctx.item in ("p1", "p3"):
        return CheckResult(result="FAIL", evidence="missing", findings=[
            CheckFinding(status="fail", criterion="c-item", message=f"nothing found for {ctx.item}")])
    return CheckResult(result="PASS", evidence="ok")


def two_pending(repo: Path) -> tuple[WorkflowSpec, ByItem, Catalog]:
    spec = concurrent(concurrency=3, retry_budget=1, check=fails_p1_and_p3)
    ex = ByItem(ITEMS)
    out = go(repo, spec, ex)
    assert out.exit_code is ExitCode.PAUSED, out.message
    return spec, ex, Catalog(specs={"demo": spec})


def gates(repo: Path, spec: WorkflowSpec) -> list[dict[str, Any]]:
    return row(state_root_path(repo), spec, "demo/M-1")["pending_gates"]


def test_why_full_names_each_pending_item_with_its_own_blockers(repo: Path) -> None:  # MAP-AC18 (MAP-B21)
    spec, _, cat = two_pending(repo)
    assert [g["item"] for g in gates(repo, spec)] == ["p1", "p3"]
    code, doc, err = cli(repo, None, "why", "demo/M-1", "--full", "--json", catalog=cat)
    assert code == 0, err
    assert (doc["unit"], doc["item"]) == ("phase", "p1")
    assert "nothing found for p1" in json.dumps(doc["pause"]) and "nothing found for p3" not in json.dumps(doc["pause"])
    (other,) = doc["also_pending"]
    assert (other["unit"], other["item"], other["kind"]) == ("phase.p3", "p3", "budget")
    assert any("nothing found for p3" in b for b in other["blockers"])
    assert not any("nothing found for p1" in b for b in other["blockers"])  # its own blockers, not the first item's
    assert other["resume"] == gates(repo, spec)[1]["resume"]
    code, text, _ = cli(repo, None, "why", "demo/M-1", "--full", catalog=cat)
    assert code == 0 and "also waiting:" in text and "phase.p3 item p3" in text
    assert text.index("nothing found for p3") > text.index("phase.p3 item p3")


def test_why_names_the_blockers_of_the_gate_it_stops_at_not_those_of_the_last_pause_record(repo: Path) -> None:  # MAP-AC18
    spec, _, cat = two_pending(repo)
    code, doc, _ = cli(repo, None, "why", "demo/M-1", "--json", catalog=cat)
    assert code == 0 and doc["item"] == "p1" and doc["resume"][0] == gates(repo, spec)[0]["resume"]
    assert "p3" not in json.dumps(doc["pause"])  # the log's newest pause record is p3's
    assert len(doc["resume"]) == 2 and len(doc["also_pending"]) == 1


def test_attention_lists_each_pending_item_with_its_age_and_command(repo: Path) -> None:  # MAP-AC18 (MAP-B21, CLI-B6)
    spec, _, cat = two_pending(repo)
    code, doc, err = cli(repo, None, "attention", "--json", catalog=cat)
    assert code == 0, err
    listed = sorted((i for i in doc["items"] if i["thread_id"] == "demo/M-1"), key=lambda i: i["item"])
    assert [(i["unit"], i["item"], i["kind"]) for i in listed] == [("phase.p1", "p1", "budget"),
                                                                  ("phase.p3", "p3", "budget")]
    for item, gate in zip(listed, gates(repo, spec), strict=True):
        assert item["command"] == gate["resume"]
        assert item["waiting_since"] is not None and item["age_s"] is not None and item["age_s"] >= 0
        assert item["decisions"] == ["proceed", "retry", "stop"]


def test_status_and_facts_name_each_pending_item_and_each_printed_command_is_accepted(repo: Path) -> None:  # MAP-AC18
    spec, ex, cat = two_pending(repo)
    code, st, _ = cli(repo, None, "status", "--json", catalog=cat)
    assert code == 0
    pending = st["threads"][0]["pending_gates"]
    assert [(g["unit"], g["item"]) for g in pending] == [("phase.p1", "p1"), ("phase.p3", "p3")]
    code, facts, _ = cli(repo, None, "facts", "demo/M-1", catalog=cat)
    assert code == 0 and [(g["unit"], g["item"]) for g in facts["pending_gates"]] == [("phase.p1", "p1"), ("phase.p3", "p3")]
    for g in pending:  # the command as printed: its `--unit`, a decision word from its list
        words = g["resume"].split()
        named = words[words.index("--unit") + 1]
        refused = probe_resume(spec, "M-1", repo, registry(ex), decision="retry",
                               settings=dataclasses.replace(NO_SLEEP, unit=named))
        assert refused is None, refused.message if refused else ""


def test_an_answer_for_one_item_leaves_the_other_pending_and_shows_it(repo: Path) -> None:  # MAP-AC18 (MAP-B6, MAP-B21)
    spec, ex, cat = two_pending(repo)
    before = dict(ex.sessions)
    one = resume(spec, "M-1", repo, registry(ex), decision="retry", settings=dataclasses.replace(NO_SLEEP, unit="phase.p3"))
    assert one.exit_code is ExitCode.PAUSED, one.message
    assert [(g["unit"], g["item"]) for g in gates(repo, spec)] == [("phase.p1", "p1")]  # what still waits
    code, doc, _ = cli(repo, None, "why", "demo/M-1", "--json", catalog=cat)
    assert (doc["unit"], doc["item"]) == ("phase", "p1") and "also_pending" not in doc
    assert ex.sessions["phase.p1"] == before["phase.p1"]  # p1 was not touched by an answer for p3
    done = resume(spec, "M-1", repo, registry(ex), decision="proceed", settings=dataclasses.replace(NO_SLEEP, unit="phase.p1"))
    assert done.exit_code is ExitCode.PAUSED, done.message  # p3's retry failed its check again and its budget is spent
    assert [g["item"] for g in gates(repo, spec)] == ["p3"]
    assert ex.steps("p1") == 2 and ex.steps("p3") > 2  # p1 passed by the person's word; only p3 ran again


@pytest.mark.parametrize("detach", [False, True])
def test_a_refused_resume_exits_with_the_code_its_json_states(repo: Path, detach: bool,
                                                              monkeypatch: pytest.MonkeyPatch) -> None:  # MAP-AC18 (CON-B13)
    spec, ex, cat = two_pending(repo)
    monkeypatch.chdir(repo)
    argv = ["resume", "demo", "M-1", "--unit", "phase.p2", "--decision", "retry", "--json"] + (["--detach"] if detach else [])
    code, doc, err = cli(repo, ex, *argv, catalog=cat)
    assert doc["reason"] == "unit_unknown" and doc["exit_code"] == 2, err
    assert code == doc["exit_code"] == int(ExitCode.USAGE)
