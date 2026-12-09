"""Caller provenance (PRV-B13, PRV-B14, B1–B10, AC-1, AC-4, AC-5)."""

from __future__ import annotations

import itertools
import json
import os
from pathlib import Path
from typing import Any

import pytest

from tempergraph.provenance import CallerRefused, classify, decide, may_widen

from .test_author_trial import pkg  # noqa: F401  (the fixture of the authoring package a grade is given to)
from .test_cli import cli, happy
from .test_feedback import records
from .test_run import DRAFT, REVIEW, judge

CC = {"CLAUDE_CODE_CHILD_SESSION": "1", "CLAUDE_CODE_SESSION_ID": "sess-1", "CLAUDECODE": "1"}


@pytest.mark.parametrize(("env", "tty", "declared", "app", "kind", "confidence", "host"), [
    ({}, True, None, None, "person", "observed", "terminal"),  # PRV-B1
    (CC, False, None, None, "agent", "marked", "claude-code"),  # PRV-B2
    ({"CLAUDECODE": "1"}, True, None, None, "person", "observed", "terminal"),  # PRV-B3
    ({"GITHUB_ACTIONS": "true", "CI": "true"}, False, None, None, "pipeline", "marked", "ci:github-actions"),  # B7
    ({}, False, None, None, "unknown", "none", "unknown"),  # PRV-B8
    ({}, False, "agent", "triage-bot", "agent", "declared", "messages-api-app"),  # PRV-B10
    ({}, True, "pipeline", None, "pipeline", "declared", "unknown"),
    ({}, False, "person", None, "unknown", "declared", "unknown"),  # row 7
])
def test_classification_rows(env: dict[str, str], tty: bool, declared: str | None, app: str | None, kind: str,
                             confidence: str, host: str) -> None:  # PRV-AC1
    b = classify(env, tty, declared=declared, caller_app=app)
    assert (b["kind"], b["confidence"], b["host"]) == (kind, confidence, host)
    if env.get("CLAUDECODE") and not env.get("CLAUDE_CODE_CHILD_SESSION"):
        assert {"signal": "S3", "value": "set"} in b["evidence"]


@pytest.mark.parametrize(("env", "declared", "code"), [
    (CC, "person", "caller_conflict"), ({}, "orchestrator", "caller_reserved"),
    ({"TEMPERGRAPH_SESSION_KEY": "draft-1"}, None, "engine_session_caller"),
    ({"TEMPERGRAPH_SUPERVISOR_TOKEN": "x"}, None, "supervisor_token_invalid"),
    ({"TEMPERGRAPH_SCHEDULE_TOKEN": "x"}, None, "schedule_token_invalid")])
def test_refused_callers(env: dict[str, str], declared: str | None, code: str) -> None:  # PRV-B5, PRV-B18, PRV-B17, PRV-B14, PRV-B13, PRV-B19, PRV-B15
    with pytest.raises(CallerRefused) as exc:
        classify(env, True, declared=declared)
    assert exc.value.code == code


def test_a_schedule_token_with_a_matching_entry_is_the_scheduler() -> None:  # TCK-AC4, TCK-B17
    import hashlib

    entry = {"schedule_id": "digest-1a2b", "token_digest": hashlib.sha256(b"s3cret").hexdigest(),
             "created": {"caller": {"kind": "person", "decided_by": "person"}}}
    seen: list[str] = []

    def lookup(fire_id: str) -> dict[str, Any] | None:
        seen.append(fire_id)
        return entry if fire_id.startswith("digest-1a2b@") else None

    fire = "digest-1a2b@20261124T0800Z"
    b = classify({"TEMPERGRAPH_SCHEDULE_TOKEN": "s3cret"}, False, schedule=fire, entry_for_fire=lookup)
    assert (b["kind"], b["confidence"], b["host"], seen) == ("scheduler", "attested", "schedule", [fire])
    assert b["schedule"] == {"schedule_id": "digest-1a2b", "fire_id": fire, "slot": "2026-11-24T08:00:00Z",
                             "created_by": {"kind": "person", "decided_by": "person"}}
    for env, name in (({"TEMPERGRAPH_SCHEDULE_TOKEN": "nope"}, fire), ({"TEMPERGRAPH_SCHEDULE_TOKEN": "s3cret"}, "x@20261124T0800Z")):
        with pytest.raises(CallerRefused) as exc:
            classify(env, False, schedule=name, entry_for_fire=lookup)
        assert exc.value.code == "schedule_token_invalid"
    with pytest.raises(CallerRefused) as exc:  # with no lookup the old refusal holds
        classify({"TEMPERGRAPH_SCHEDULE_TOKEN": "s3cret"}, False, schedule=fire)
    assert exc.value.code == "schedule_token_invalid"


def test_a_marker_never_gives_a_person() -> None:  # PRV-AC4
    extras = [("CLAUDECODE", "1"), ("CI", "true"), ("GITHUB_ACTIONS", "true")]
    for n in range(len(extras) + 1):
        for combo in itertools.combinations(extras, n):
            for tty, declared in itertools.product((True, False), (None, "agent", "pipeline", "person")):
                env = {"CLAUDE_CODE_CHILD_SESSION": "1", **dict(combo)}
                try:
                    b = classify(env, tty, declared=declared)
                except CallerRefused:
                    continue
                assert b["kind"] != "person"


def journal(home: Path, *turns: dict[str, Any]) -> None:
    p = home / "supervision" / "claude-code" / "sess-1.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps({"kind": "person_turn", **t}) + "\n" for t in turns))


@pytest.mark.parametrize(("turns", "relayed", "decided_by", "relay"), [
    ([{"at": "2026-11-20T10:05:00+00:00", "names": ["proceed"]}], True, "person", "turn_named"),
    ([{"at": "2026-11-20T10:05:00+00:00", "names": []}], True, "person", "turn_only"),
    ([{"at": "2026-11-20T09:40:00+00:00", "names": ["proceed"]}], True, "agent", "claimed"),
    ([{"at": "2026-11-20T10:05:00+00:00", "names": ["proceed"]}], False, "agent", "none"),
])
def test_relay_table(tmp_path: Path, turns: list[dict[str, Any]], relayed: bool, decided_by: str,
                     relay: str) -> None:  # PRV-B4
    journal(tmp_path, *turns)
    b = decide(classify(CC, False), relayed=relayed, words=("proceed",), since="2026-11-20T10:00:00+00:00",
               home=tmp_path)
    assert (b["decided_by"], b["relay"]) == (decided_by, relay)
    assert may_widen(b) is (relay == "turn_named")


@pytest.mark.parametrize(("names", "decided_by", "relay"), [
    (["evals confirm"], "person", "turn_named"),
    (["confirm", "evals"], "person", "turn_only"),
    (["confirm"], "person", "turn_only"),
])
def test_a_phrase_is_one_name(tmp_path: Path, names: list[str], decided_by: str, relay: str) -> None:  # PRV-AC10
    journal(tmp_path, {"at": "2026-11-20T10:05:00+00:00", "names": names})
    since = "2026-11-20T10:00:00+00:00"
    b = decide(classify(CC, False), relayed=True, words=("evals confirm",), since=since, home=tmp_path)
    assert (b["decided_by"], b["relay"]) == (decided_by, relay)
    journal(tmp_path, {"at": "2026-11-20T09:40:00+00:00", "names": ["evals confirm"]})
    late = decide(classify(CC, False), relayed=True, words=("evals confirm",), since=since, home=tmp_path)
    assert (late["decided_by"], late["relay"]) == ("agent", "claimed")
    with pytest.raises(TypeError):
        decide(classify(CC, False), relayed=True, words=("evals confirm",), all_words=True,  # type: ignore[call-arg]
               home=tmp_path)


def ago(minutes: int) -> str:
    """A turn time `minutes` before now."""
    from datetime import UTC, datetime, timedelta

    return (datetime.now(UTC) - timedelta(minutes=minutes)).isoformat()


def test_a_call_with_no_recorded_moment_counts_the_turns_of_the_relay_window(tmp_path: Path) -> None:  # PRV-AC10, AC 2
    from tempergraph.provenance import RELAY_WINDOW, window_start

    assert RELAY_WINDOW.total_seconds() == 600
    journal(tmp_path, {"at": ago(30), "names": ["stop"]})
    old = decide(classify(CC, False), relayed=True, words=("stop",), since=window_start(), home=tmp_path)
    assert (old["decided_by"], old["relay"]) == ("agent", "claimed")
    journal(tmp_path, {"at": ago(30), "names": ["stop"]}, {"at": ago(2), "names": []})
    other = decide(classify(CC, False), relayed=True, words=("stop",), since=window_start(), home=tmp_path)
    assert (other["decided_by"], other["relay"]) == ("person", "turn_only")
    journal(tmp_path, {"at": ago(2), "names": ["stop"]})
    named = decide(classify(CC, False), relayed=True, words=("stop",), since=window_start(), home=tmp_path)
    assert (named["decided_by"], named["relay"]) == ("person", "turn_named")


def test_window_start_is_the_relay_window_before_now() -> None:  # PRV-AC10
    from datetime import UTC, datetime

    from tempergraph.provenance import RELAY_WINDOW, window_start

    now = datetime(2026, 12, 9, 12, 0, tzinfo=UTC)
    assert window_start(now) == (now - RELAY_WINDOW).isoformat() == "2026-12-09T11:50:00+00:00"


def test_a_relayed_stop_counts_only_a_turn_in_the_relay_window(repo: Path) -> None:  # PRV-AC10, PRV-B27, AC 2
    from tempergraph.durability.control import stop_file
    from tempergraph.durability.lock import RunLock
    from tempergraph.store.layout import lock_path, state_root_path

    home = Path(os.environ["TEMPERGRAPH_HOME"])
    cli(repo, happy(), "run", "demo", "notes", "--task-id", "T-5")
    root = state_root_path(repo)
    holder = RunLock(lock_path(root, "demo", "T-5")).acquire()  # a running thread
    try:
        seen = {}
        for name, turns in (("before", [{"at": ago(30), "names": ["stop"]}]), ("in", [{"at": ago(2), "names": ["stop"]}])):
            journal(home, *turns)
            code, _, err = cli(repo, None, "stop", "demo/T-5", "--relayed", signals=(CC, False))
            assert code == 0, err
            seen[name] = json.loads(stop_file(root, "demo", "T-5").read_text())["caller"]
            stop_file(root, "demo", "T-5").unlink()
    finally:
        holder.release()
    assert (seen["before"]["decided_by"], seen["before"]["relay"]) == ("agent", "claimed")
    assert (seen["in"]["decided_by"], seen["in"]["relay"]) == ("person", "turn_named")


def test_a_relayed_stamp_counts_only_a_turn_in_the_relay_window(
        tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # PRV-AC10, PRV-B27, AC 2
    from tempergraph.catalog import Catalog
    from tempergraph.improve import promotion as pro
    from tempergraph.package.loader import load_package
    from tempergraph.store.layout import state_root_path

    from .fixtures.packages import minimal_package
    from .test_promotion import cli as promote
    from .test_promotion import window_of

    source = minimal_package(tmp_path / "src")  # a package with ten good runs of its current version
    spec = load_package(source).spec
    window_of(state_root_path(repo), wf="release-notes", content=load_package(source).workflow_version)
    monkeypatch.setattr(pro, "_judges", lambda spec, root: {
        "row": pro._row("P4", "judges", 1, "1 of 1 gates", True), "bindings": {"draft": {"alias": "medium"}}})
    home = Path(os.environ["TEMPERGRAPH_HOME"])
    cat = Catalog(specs={spec.name: spec})
    argv = ("promote-check", spec.name, "--to", "local-stable", "--stamp", "--relayed")
    journal(home, {"at": ago(30), "names": ["stamp"]})
    code, _, err = promote(repo, *argv, catalog=cat, signals=(CC, False))
    assert code == 2 and "needs a person" in err and not (source / "promotion.json").exists()
    journal(home, {"at": ago(30), "names": ["stamp"]}, {"at": ago(2), "names": ["promote"]})
    code, _, err = promote(repo, *argv, catalog=cat, signals=(CC, False))
    assert code == 0, err
    stamp = json.loads((source / "promotion.json").read_text())["stamps"]["local-stable"]["caller"]
    assert (stamp["decided_by"], stamp["relay"]) == ("person", "turn_named")


def test_a_relayed_grade_counts_only_a_turn_after_the_trial(
        pkg: Path, tmp_path: Path) -> None:  # noqa: F811  # PRV-AC10, AC 2
    import io
    import subprocess

    from tempergraph.cli.main import main

    from .test_author_trial import draft_judge, registry, seed_answers, step, verdict

    git = tmp_path / "git"
    git.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=git, check=True)
    subprocess.run(["git", "-c", "user.email=t@example.invalid", "-c", "user.name=t", "commit", "-q", "--allow-empty",
                    "-m", "start"], cwd=git, check=True)
    reg = registry([step], seed_answers() + [draft_judge("MET"), verdict("MET", sid="j-outcome")])
    assert main(["author", "verify", str(pkg), "--trial", "--case", "case-1", "--json"], registry=reg, cwd=git,
                out=io.StringIO(), err=io.StringIO(), signals=({}, True)) == 0
    home = Path(os.environ["TEMPERGRAPH_HOME"])
    by = {}
    for name, turns in (("before", [{"at": "2020-01-01T00:00:00+00:00", "names": ["author", "grade"]}]),
                        ("after", [{"at": "2999-01-01T00:00:00+00:00", "names": ["author"]}])):
        journal(home, *turns)
        out = io.StringIO()
        code = main(["author", "grade", str(pkg), "--criterion", "rn-complete", "--status", "MET", "--reason", "Listed.",
                     "--relayed", "--json"], registry=reg, cwd=git, out=out, err=io.StringIO(), signals=(CC, False))
        assert code == 0
        by[name] = json.loads(out.getvalue())["by_person"]
    assert by == {"before": False, "after": True}


def test_cli_records_the_caller_and_refuses_a_conflict(repo: Path) -> None:  # PRV-B1, B5
    code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", "P-1")
    assert code == 0, err
    c = records(repo, "P-1", "run_started")[0]["caller"]
    assert c["kind"] == "person" and c["confidence"] == "observed" and c["call_id"]
    code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", "P-2", "--caller", "person",
                       signals=(CC, False))
    assert code == 2 and "caller_conflict" in err
    assert not (repo / ".tempergraph" / "runs" / "demo" / "P-2").exists()
    code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", "P-3", "--relayed")
    assert code == 2 and "relay_not_applicable" in err


def test_a_relayed_grant_needs_a_named_person_turn(repo: Path) -> None:  # PRV-B9, AC-5
    from tempergraph.executors.standins import answer, standin

    home = Path(os.environ["TEMPERGRAPH_HOME"])
    blocked = answer("No tracker\nBLOCKED: refused", denied=("mcp__tracker__get_issue",))
    ex = standin("claude", steps=[blocked], judges=[])
    assert cli(repo, ex, "run", "demo", "notes", "--task-id", "P-4", signals=(CC, False))[0] == 3
    grant = ["resume", "demo", "P-4", "--decision", "retry", "--grant", "draft=mcp:tracker/get_issue", "--relayed"]
    code, _, err = cli(repo, ex, *grant, signals=(CC, False))
    assert code == 2 and "widening_by_agent" in err
    journal(home, {"at": "2999-01-01T00:00:00+00:00", "names": ["retry"]})
    ex.steps, ex.judges = [DRAFT, REVIEW], [judge(), judge()]
    code, _, err = cli(repo, ex, *grant, signals=(CC, False))
    assert code == 0, err
    human = records(repo, "P-4", "human")[-1]["caller"]
    assert human["kind"] == "agent" and human["decided_by"] == "person" and human["relay"] == "turn_named"
