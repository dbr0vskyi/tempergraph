"""The whole texts of the full form stay local (SDF-B3, SDF-B9, SDF-B10; SDF-AC10, SDF-AC11, SDF-AC1):
no published or journal document holds them, the read opens no session log, and the spec sits beside its parent.
"""

from __future__ import annotations

import inspect
import json
import re
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.observe import stop_document
from tempergraph.store.layout import home_path, run_dir, state_root_path

from .test_cli import cli
from .test_detail_pause_block import payload
from .test_run import MET, go, judge
from .test_stop_document_full import doc
from .test_stop_document_full_statement import full, one_step, say

CANARY = "zebra-whole-7f3a91"
PAD = "w" * 250
NEW_KEYS = {"answered_pause", "statement"}


def keys_of(value: Any) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {k for v in value.values() for k in keys_of(v)}
    if isinstance(value, list):
        return {k for v in value for k in keys_of(v)}
    return set()


@pytest.fixture
def planted(repo: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    """A real thread paused at a blocked line whose reply, pause blockers and questions hold the canary past 200."""
    from tempergraph.observe import detail

    spec = one_step()
    ex = standin("claude", steps=[say("BLOCKED: need the key", head="Tried " + PAD + CANARY)], judges=[judge(MET)])
    assert go(repo, ex, spec).exit_code is ExitCode.PAUSED
    p = payload(kind="input", reason="blocked", decisions=["proceed", "stop"],
                blockers=[{"criterion": "c1", "place": "a.py:1", "problem": PAD + CANARY, "fix": PAD + CANARY}],
                questions=[{"name": "q", "text": PAD + CANARY, "kind": "text", "choices": [], "required": True,
                            "default": None}])
    monkeypatch.setattr(stop_document, "_payload", lambda snap, first, rec: dict(p))
    real = detail.pause_history

    def history(*a: Any, **k: Any) -> Any:
        got = real(*a, **k)
        for e in got or []:
            e["payload"] = {**e["payload"], "blockers": p["blockers"]}
        return got

    monkeypatch.setattr(detail, "pause_history", history)
    return spec


# AC 8 of the task: the whole texts reach no published or journal document
def test_sdf_ac10_the_whole_texts_reach_no_published_or_journal_document(repo: Path, planted: Any) -> None:
    # SDF-AC10: the canary is whole in the full form only
    from tempergraph.catalog import Catalog
    from tempergraph.improve import filing, record
    from tempergraph.improve.filing import Candidate, Decision
    from tempergraph.observe import rows, supervision_cost
    from tempergraph.run import runner
    from tempergraph.run.events import records

    from .test_filing import declared_names, finding

    whole = json.dumps(full(repo, planted, "--json"))
    assert whole.count(CANARY) >= 3  # blocker problem, statement and question
    root = state_root_path(repo)
    log = run_dir(root, "demo", "T-1") / "run.jsonl"
    f = finding(thread="demo/T-1", workflow="demo")
    d = Decision(action="file", reason="pattern_met", candidate=Candidate(finding=f, lens="friction",
                                                                          declared=declared_names(f)),
                 repo="team/notes", counts={"runs": 3, "requests": 3, "machines": 1})
    journals = [supervision_cost.read(path) for _, _, path in supervision_cost.journals(home_path())]
    documents: dict[str, Any] = {
        "default why json": doc(repo, "--json"),
        "loop report": cli(repo, None, "report", "--loop", "--json", catalog=Catalog(specs={"demo": planted}))[1],
        "run row": rows.run_row(log, records(log)),
        "findings": record.read_findings(root, "demo", "T-1"),
        "ledger": runner.ledger_rows(root),
        "issue body": filing.body(d),
        "journal": journals,
    }
    for name, value in documents.items():
        assert CANARY not in json.dumps(value, default=str), name
        assert not (keys_of(value) & NEW_KEYS), name
    text = cli(repo, None, "why", "demo/T-1")[1]
    assert CANARY not in str(text) and "statement" not in str(text).lower().replace("statement of", "")
    assert not (keys_of(documents["default why json"]) & NEW_KEYS)


def test_sdf_ac11_a_session_log_is_never_read_for_the_statement(repo: Path, planted: Any) -> None:
    # SDF-AC11: a canary only a session log holds is not in the full form; with the logs removed it reads the same
    before = full(repo, planted, "--json")
    sdir = run_dir(state_root_path(repo), "demo", "T-1") / "sessions" / "w.1.step"
    sdir.mkdir(parents=True, exist_ok=True)
    for name in ("activity.jsonl", "raw.jsonl"):
        (sdir / name).write_text(json.dumps({"text": "LOG-ONLY-CANARY-55 BLOCKED: other words"}) + "\n")
    with_logs = full(repo, planted, "--json")
    assert "LOG-ONLY-CANARY-55" not in json.dumps(with_logs) and with_logs["statement"] == before["statement"]
    assert "LOG-ONLY-CANARY-55" not in full(repo, planted)
    import shutil

    shutil.rmtree(sdir.parent)
    assert full(repo, planted, "--json")["statement"] == before["statement"]


def test_sdf_ac11_no_code_of_the_full_form_names_a_session_log() -> None:
    # SDF-AC11: the readers SEC-B10 lists stay the same; the code that builds the full form names no session log
    from tempergraph.cli import main
    from tempergraph.observe import detail

    parts = [inspect.getsource(stop_document), inspect.getsource(detail._fill_answered),
             inspect.getsource(main.cmd_why)]
    for src in parts:
        assert "raw.jsonl" not in src and "activity.jsonl" not in src


# AC 9 of the task: the new spec sits beside its parent and each criterion is carried by a test
def test_sdf_ac1_the_spec_sits_beside_its_parent_and_each_criterion_is_carried_by_a_test() -> None:
    # SDF-AC1 (SDF-AC1 to SDF-AC13 of the new spec): its place, its ids and its size
    specs = Path(__file__).resolve().parents[2] / "docs" / "specs"
    path = specs / "stop-document-full.spec.md"
    assert (specs / "stop-document.spec.md").is_file() and path.is_file()
    text = path.read_text(encoding="utf-8")
    defined = set(re.findall(r"^- (SDF-AC\d+)", text, re.M))
    assert defined == {f"SDF-AC{n}" for n in range(1, 14)}
    assert len(path.read_bytes()) <= 30720 and len(text.splitlines()) <= 400
    files = [*Path(__file__).parent.glob("test_stop_document_full*.py"), Path(__file__).parent / "test_judge_grades_shown.py"]
    carried = "".join(p.read_text(encoding="utf-8") for p in files if p.name != Path(__file__).name)
    for ident in defined - {"SDF-AC1", "SDF-AC10", "SDF-AC11"}:  # these three are carried by this file's own tests
        assert re.search(rf"{ident}\b", carried), ident
