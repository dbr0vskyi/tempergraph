"""The full form of the stop document of a pause (SDF-B1 to SDF-B5, SDF-B8; SDF-AC1 to SDF-AC4, SDF-AC7 to SDF-AC9):
`why <thread> --full` gives every blocker and every question whole, and no other form changes.

Real threads (a stand-in run that pauses at an escalation) give the CLI; the pause's payload is replaced by the shapes a
run does not easily produce (25 blockers of which the gate lists 20, an ask of 500-character questions).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import SCHEMA
from tempergraph.executors.standins import standin
from tempergraph.observe import stop_document
from tempergraph.store.layout import home_path, state_root_path

from .conftest import hash_tree
from .test_cli import cli
from .test_detail_pause_block import interrupt, payload
from .test_reports import paused_run
from .test_stop_document import BOUND, exited, gate, long_questions, made, started, status_row
from .test_why_verb import held as held_lock

KEY = "sk-ant-CANARY0123456789abcdef"
STD_B1_KEYS = {"thread_id", "workflow", "state", "exit_code", "exit_reason", "unit", "item", "runner_lost", "pause",
               "last_pause", "attempt", "cost", "budgets", "units", "run", "events", "resume", "continue_with",
               "left_out"}


def blockers(n: int, size: int = 600, **first: Any) -> list[dict[str, Any]]:
    out = [{"criterion": f"c{i}", "place": f"f{i}.py:{i}", "problem": f"p{i}-" + "y" * size, "fix": f"fix{i}-" + "z" * size}
           for i in range(n)]
    if first:
        out[0] = {**out[0], **first}
    return out


@pytest.fixture
def pause_with(monkeypatch: pytest.MonkeyPatch, repo: Path) -> Any:
    """A real thread paused at an escalation whose pause payload is the given one."""
    paused_run(repo, "T-1")

    def use(p: dict[str, Any]) -> None:
        monkeypatch.setattr(stop_document, "_payload", lambda snap, first, rec: dict(p))

    return use


def doc(repo: Path, *argv: str, catalog: Any = None) -> Any:
    code, out, err = cli(repo, None, "why", "demo/T-1", *argv, **({"catalog": catalog} if catalog else {}))
    assert code == 0, err
    return out


# AC 1 of the task: the default forms are unchanged
def test_sdf_ac2_the_default_forms_stay_clipped_bounded_and_free_of_the_new_keys(repo: Path, pause_with: Any) -> None:
    # SDF-AC2: the default `why`, `wait`, `attention` clip and bound as before
    pause_with(payload(blockers=blockers(20, 1000), blockers_left_out=5))
    text = doc(repo)
    assert len(text) <= BOUND + 1 and "left out" in text and "y" * 300 not in text
    js = doc(repo, "--json")
    assert list(js)[0] == "schema_version" and "answered_pause" not in js and "statement" not in js
    for argv in (("wait", "demo/T-1", "--timeout", "5"), ("attention",)):
        code, out, _ = cli(repo, None, *argv)
        assert code in (0, 3) and "y" * 300 not in str(out) and "answered_pause" not in str(out)
    pause_with(payload(kind="input", reason="input", decisions=["proceed", "stop"], questions=long_questions(2, 500)))
    js = doc(repo, "--json")
    for q in js["pause"]["questions"]:
        assert set(q) == {"name", "text", "choices", "default", "required"} and len(q["text"]) <= 200


def test_sdf_ac2_the_pausing_run_s_standard_error_and_stop_key_stay_clipped_and_bounded(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # SDF-AC2: the run that pauses prints the default form to standard error and in the `stop` key of its JSON outcome
    from tempergraph.constants import ExitCode

    from .test_run import DRAFT, judge, verdict_block

    monkeypatch.setattr(stop_document, "_payload",
                        lambda snap, first, rec: dict(payload(blockers=blockers(20, 1000), blockers_left_out=5)))
    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    code, out, err = cli(repo, ex, "run", "demo", "notes", "--task-id", "T-1", "--json")
    assert code == ExitCode.PAUSED
    stop = out["stop"]
    assert set(stop) >= STD_B1_KEYS and "answered_pause" not in stop and "statement" not in stop
    assert all(len(line) <= 205 for line in stop["pause"]["blockers"])
    assert len(json.dumps(stop)) <= BOUND * 2 and "y" * 300 not in json.dumps(stop)
    assert "y" * 300 not in err and "answered_pause" not in err


# AC 2 of the task: every blocker of an escalation whole, numbered, scrubbed, with the left-out count
def test_sdf_ac4_every_listed_blocker_is_whole_numbered_and_the_gate_s_left_out_count_is_kept(
        repo: Path, pause_with: Any) -> None:
    # SDF-AC4
    items = blockers(20)
    items[3] = {**items[3], "problem": "key " + KEY + " " + "q" * 400}
    pause_with(payload(blockers=items, blockers_left_out=5))
    js = doc(repo, "--full", "--json")
    text = doc(repo, "--full")
    assert js["pause"]["blockers"] and len(js["pause"]["blockers"]) == 20 and js["left_out"] == {"blockers": 5}
    assert [ln for ln in text.splitlines() if ln.startswith("left out")] == ["left out: blockers 5"]
    for n, line in enumerate(js["pause"]["blockers"], 1):
        assert line.startswith(f"{n}. [c{n - 1}] f{n - 1}.py:{n - 1}: ") and line.endswith("z" * 600 + ")")
        assert ("y" * 600 in line) or n == 4
    assert "q" * 400 in js["pause"]["blockers"][3]
    assert len(text) > BOUND and text.splitlines()[-1] == "left out: blockers 5"
    assert "left out: earlier" not in text and "left out: units" not in text
    assert KEY not in text and KEY[:12] not in text and KEY not in json.dumps(js)
    for n in (1, 20):
        assert js["pause"]["blockers"][n - 1] in text


# AC 5 of the task: every question of an ask whole, with kind, choices, default, required and answered
def test_sdf_ac7_every_question_is_whole_in_the_asks_order_with_its_kind_and_marks(
        repo: Path, pause_with: Any) -> None:
    # SDF-AC7
    qs = [{"name": "env", "text": "e" * 500, "kind": "choice", "choices": ["staging", "prod"], "required": True,
           "default": "staging", "answered": False},
          {"name": "done", "text": "d" * 500, "kind": "text", "choices": [], "required": True, "default": None,
           "answered": True},
          {"name": "note", "text": "n" * 500, "kind": "text", "choices": [], "required": False, "default": None,
           "answered": False},
          {"name": "pick", "text": "Pick one: red, green or blue " + "w" * 300, "kind": "text", "choices": [],
           "required": True, "default": None, "answered": False}]
    pause_with(payload(kind="input", reason="input", decisions=["proceed", "stop"], questions=qs))
    js = doc(repo, "--full", "--json")
    got = js["pause"]["questions"]
    assert [q["name"] for q in got] == ["env", "done", "note", "pick"]
    for q, want in zip(got, qs, strict=True):
        assert set(q) == {"name", "kind", "text", "choices", "default", "required", "answered"}
        assert q == {k: want[k] for k in q}
    assert got[2]["required"] is False and got[1]["answered"] is True and got[0]["answered"] is False
    text = doc(repo, "--full")
    assert "env (choice, open, required): " + "e" * 500 + "; choices: staging, prod; default: staging;" in text
    assert "done (text, answered, required): " + "d" * 500 in text
    assert "note (text, open, optional): " + "n" * 500 in text
    assert text.count("choices:") == 1 and "consequence" not in text.lower()


def test_sdf_ac7_a_question_the_unit_s_answers_file_names_is_marked_answered(repo: Path, pause_with: Any) -> None:
    # SDF-AC7: a pending payload that marks no question answered; the unit's answers file names one (names only)
    from tempergraph.run import asking
    from tempergraph.store.layout import run_dir

    qs = [{"name": "a", "text": "A?", "kind": "text", "choices": [], "required": True, "default": None},
          {"name": "b", "text": "B?", "kind": "text", "choices": [], "required": True, "default": None}]
    pause_with(payload(kind="input", reason="input", decisions=["proceed", "stop"], questions=qs))
    asking.store(asking.answers_path(run_dir(state_root_path(repo), "demo", "T-1"), "review"), "review",
                 {"a": "SECRET-VALUE"}, done=False)
    js = doc(repo, "--full", "--json")
    assert [(q["name"], q["answered"]) for q in js["pause"]["questions"]] == [("a", True), ("b", False)]
    assert "SECRET-VALUE" not in doc(repo, "--full") and "SECRET-VALUE" not in json.dumps(js)


def test_sdf_ac3_the_help_of_why_lists_the_full_option_naming_what_it_prints_whole(
        repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # SDF-AC3
    cli(repo, None, "why", "--help")
    out = capsys.readouterr().out
    assert "--full" in out
    line = " ".join(out[out.index("--full"):].split())
    assert "blocker" in line and "statement" in line and "question" in line


# AC 6 of the task: the JSON form holds the same facts, values and counts as the text form
def test_sdf_ac8_the_json_form_holds_every_fact_of_the_text_form_with_the_same_counts(
        repo: Path, pause_with: Any) -> None:
    # SDF-AC8: blockers fixture of SDF-AC4 and ask fixture of SDF-AC7
    pause_with(payload(blockers=blockers(20), blockers_left_out=5))
    check_parity(repo)
    qs = [{"name": f"q{i}", "text": "t" * 500, "kind": "choice", "choices": ["a", "b"], "required": bool(i % 2),
           "default": "a", "answered": i == 1} for i in range(4)]
    pause_with(payload(kind="input", reason="input", decisions=["proceed", "stop"], questions=qs))
    check_parity(repo)


def check_parity(repo: Path, catalog: Any = None) -> None:
    text = doc(repo, "--full", catalog=catalog)
    js = doc(repo, "--full", "--json", catalog=catalog)
    assert list(js)[0] == "schema_version" and js["schema_version"] == SCHEMA["stop"]
    body = {k: v for k, v in js.items() if k != "schema_version"}
    leaves: list[Any] = []

    def walk(v: Any) -> None:
        if isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
        elif v is not None and not isinstance(v, bool):
            leaves.append(v)

    walk(body)
    for leaf in leaves:
        assert str(leaf) in text, leaf
    for name, n in body["left_out"].items():
        assert f"{name} {n}" in text.splitlines()[-1]


def test_sdf_ac1_the_full_form_of_a_paused_thread_gives_the_facts_and_keys_of_why(
        repo: Path, pause_with: Any) -> None:
    # SDF-AC1
    pause_with(payload(blockers=blockers(2)))
    plain, full = doc(repo, "--json"), doc(repo, "--full", "--json")
    assert list(full)[0] == "schema_version" and set(full) >= STD_B1_KEYS
    for key in ("thread_id", "state", "unit", "exit_code", "resume", "continue_with"):
        assert full[key] == plain[key]
    first = doc(repo).splitlines()
    for line in first[:5]:
        assert line in doc(repo, "--full").splitlines()


def test_sdf_ac1_a_stopped_and_a_finished_thread_exit_0_with_the_facts_of_why(repo: Path) -> None:
    # SDF-AC1
    from .test_cli import happy
    from .test_stop_resume import stopped_run

    stopped_run(repo, "drain")
    assert cli(repo, happy(), "run", "demo", "notes", "--task-id", "T-4")[0] == 0
    for task in ("T-1", "T-4"):
        code, plain, _ = cli(repo, None, "why", f"demo/{task}", "--json")
        code2, full, err = cli(repo, None, "why", f"demo/{task}", "--full", "--json")
        assert code == code2 == 0, err
        assert list(full)[0] == "schema_version" and set(full) >= STD_B1_KEYS
        assert full["state"] == plain["state"] and full["unit"] == plain["unit"]
        assert cli(repo, None, "why", f"demo/{task}", "--full")[0] == 0


def test_sdf_ac9_a_running_thread_and_an_unreadable_checkpoint_read_as_why_reads_them(repo: Path) -> None:
    # SDF-AC1, SDF-AC9
    paused_run(repo, "T-1")
    with held_lock(repo, "T-1"):
        for extra in ((), ("--json",)):
            assert cli(repo, None, "why", "demo/T-1", "--full", *extra)[1:] == cli(repo, None, "why", "demo/T-1", *extra)[1:]
        assert len(str(cli(repo, None, "why", "demo/T-1", "--full")[1]).strip().splitlines()) == 1
    from tempergraph.store.layout import checkpoint_path

    db = checkpoint_path(state_root_path(repo), "demo")
    for side in db.parent.glob(db.name + "-*"):
        side.unlink()
    db.write_bytes(b"this is not a database file" * 40)
    for extra in ((), ("--json",)):
        full = cli(repo, None, "why", "demo/T-1", "--full", *extra)
        assert full[0] == 0 and full[1:] == cli(repo, None, "why", "demo/T-1", *extra)[1:]
    assert cli(repo, None, "why", "demo/T-1", "--full", "--json")[1]["state"] == "unreadable"


# AC 7 of the task: the full read is a pure read
def test_sdf_ac9_the_full_read_changes_no_file_and_starts_no_session(repo: Path, pause_with: Any) -> None:
    # SDF-AC9
    pause_with(payload(blockers=blockers(3)))
    ex = standin("claude", steps=[], judges=[])
    root = state_root_path(repo)
    before = (hash_tree(root), hash_tree(home_path()))
    for extra in ((), ("--json",)):
        assert cli(repo, ex, "why", "demo/T-1", "--full", *extra)[0] == 0
    with held_lock(repo, "T-1"):
        assert cli(repo, ex, "why", "demo/T-1", "--full")[0] == 0
    assert (hash_tree(root), hash_tree(home_path())) == before
    assert ex.calls == []


ROUNDS: list[int] = []


def failing_check(ctx: Any) -> Any:
    from tempergraph.api import CheckFinding, CheckResult

    ROUNDS.append(1)
    return CheckResult(result="FAIL", evidence="e", findings=[CheckFinding(
        status="fail", criterion="c1", place="a.py:1", message=f"round{len(ROUNDS)} {KEY} " + "y" * 300,
        fix="z" * 300)])


def long_blocked() -> Any:
    """A one-step workflow whose check fails with a long, canary-bearing finding that names its round."""
    from tempergraph.api import Gate, Judge, Routing, Step, Workflow

    from .fixtures.workflows import crit, named

    ROUNDS.clear()
    check = failing_check

    units = {"work": Step(prompt="Do {request}", tools=["read"], gate=Gate(
        check=check, judge=Judge(stance="V."), criteria=[crit("c1")], retry_budget=0))}
    return named(Workflow(order=["work"], units=units, issue_repository="acme/x", routing=Routing(description="Work")))


def widen(monkeypatch: pytest.MonkeyPatch) -> None:
    """A check clips its findings to 200 characters at source: give each stored pause of the real history blockers of
    600 and 300 characters that name the pause's round, so that a clip on the reading side shows."""
    from tempergraph.observe import detail

    real = detail.pause_history

    def history(*a: Any, **k: Any) -> Any:
        got = real(*a, **k)
        for n, e in enumerate(got or [], 1):
            e["payload"] = {**e["payload"], "blockers": [
                {"criterion": "c1", "place": "a.py:1", "problem": f"round{n} {KEY} " + "y" * 600, "fix": "z" * 300}]}
        return got

    monkeypatch.setattr(detail, "pause_history", history)


def answered(repo: Path, *words: str) -> Any:
    """Start the long-blocked workflow and answer each pause with the word; returns its spec."""
    from tempergraph.constants import ExitCode
    from tempergraph.executors.standins import answer
    from tempergraph.run.runner import start

    from .test_agent_reason import PERSON, decide
    from .test_run import NO_SLEEP, judge, registry

    spec = long_blocked()
    ex = standin("claude", steps=[answer("Done.", session_id="s")] * 4, judges=[judge()] * 4)
    assert start(spec, "T-1", {"request": "x"}, repo, registry(ex), NO_SLEEP).exit_code is ExitCode.PAUSED
    for word in words:
        out = decide(repo, ex, word, PERSON, spec=spec, operator_reason="other")
        assert out.exit_code in (ExitCode.PAUSED, ExitCode.FINISHED, ExitCode.STOPPED), out.message
    return spec


# AC 3 of the task: the newest answered pause of a stopped thread, whole and marked as answered
def test_sdf_ac5_a_stopped_thread_gives_the_blockers_of_its_newest_answered_pause_whole(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # SDF-AC5, SDF-AC8: two escalations answered `retry` then `stop`
    from tempergraph.catalog import Catalog

    widen(monkeypatch)
    spec = answered(repo, "retry", "stop")
    cat = Catalog(specs={"demo": spec})
    js = doc(repo, "--full", "--json", catalog=cat)
    code, detail, err = cli(repo, None, "status", "demo/T-1", "--detail", "--json", catalog=cat)
    assert code == 0, err
    (unit,) = [u for u in detail["units"] if u["name"] == "work"]
    assert len(unit["answered_pauses"]) == 2
    last = unit["answered_pauses"][-1]
    got = js["answered_pause"]
    assert {k: got[k] for k in ("unit", "item", "kind", "reason")} == {
        "unit": "work", "item": last["item"], "kind": last["kind"], "reason": last["reason"]}
    assert got["blockers"] and all("y" * 600 in b and "z" * 300 in b for b in got["blockers"])
    assert "round2" in got["blockers"][0] and "round1" not in got["blockers"][0]
    assert KEY not in json.dumps(js) and KEY[:12] not in json.dumps(js)
    text = doc(repo, "--full", catalog=cat)
    assert f"answered pause: work, {last['kind']}, reason {last['reason']}" in text
    assert got["blockers"][0] in text
    check_parity(repo, cat)


def test_sdf_ac5_a_finished_thread_answered_proceed_gives_its_pause(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # SDF-AC5
    from tempergraph.catalog import Catalog

    widen(monkeypatch)
    cat = Catalog(specs={"demo": answered(repo, "proceed")})
    js = doc(repo, "--full", "--json", catalog=cat)
    assert js["state"] == "finished" and js["answered_pause"]["unit"] == "work"
    assert js["answered_pause"]["blockers"] and "y" * 600 in js["answered_pause"]["blockers"][0]
    assert js["last_pause"]["unit"] == "work"


def test_sdf_ac5_a_thread_with_no_answered_pause_has_no_answered_pause(repo: Path, pause_with: Any) -> None:
    # SDF-AC5: a paused thread (its pause is the pause block) and a finished thread that never paused
    from .test_cli import happy

    pause_with(payload(blockers=blockers(1)))
    assert "answered_pause" not in doc(repo, "--full", "--json")
    assert cli(repo, happy(), "run", "demo", "notes", "--task-id", "T-9")[0] == 0
    code, out, err = cli(repo, None, "why", "demo/T-9", "--full", "--json")
    assert code == 0, err
    assert out["state"] == "finished" and "answered_pause" not in out
    assert not [ln for ln in cli(repo, None, "why", "demo/T-9", "--full")[1].splitlines()
                if ln.startswith("answered pause")]


def test_sdf_ac5_a_history_that_cannot_be_read_gives_null_blockers_and_not_recorded(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # SDF-AC5, SDF-AC8
    from tempergraph.catalog import Catalog

    cat = Catalog(specs={"demo": answered(repo, "proceed")})
    monkeypatch.setattr("tempergraph.observe.detail.pause_history", lambda *a, **k: None)
    js = doc(repo, "--full", "--json", catalog=cat)
    assert js["answered_pause"]["unit"] == "work" and js["answered_pause"]["blockers"] is None
    text = doc(repo, "--full", catalog=cat)
    lines = text.splitlines()
    at = next(i for i, ln in enumerate(lines) if ln.startswith("answered pause: work"))
    assert "not recorded" in "\n".join(lines[at:at + 2])
    check_parity(repo, cat)


def test_sdf_ac4_the_model_built_without_the_option_keeps_the_clip_for_a_caller_that_passes_nothing() -> None:
    # SDF-AC2: `assemble` without `full` is the default form
    p = payload(blockers=blockers(1))
    model = made(status_row(gate()), interrupt(p), [started(), exited(3, "paused")])
    assert len(model["pause"]["blockers"][0]) <= 205
    assert "kind" not in str(model["pause"].get("questions", ""))
