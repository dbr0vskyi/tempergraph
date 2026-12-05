"""Ask units, event waits and their deadlines (ASK-B5 to ASK-B13, HUM-B4, FLX-B8)."""

from __future__ import annotations

import dataclasses
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.api import Ask, Gate, Judge, Question, Routing, Script, Step, Wait, Workflow
from tempergraph.constants import ExitCode
from tempergraph.durability.status import _read, row
from tempergraph.executors.standins import answer, standin
from tempergraph.model.validate import errors, validate
from tempergraph.observe.detail import detail
from tempergraph.run import asking
from tempergraph.run.runner import RunSettings, resume, start
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import crit, named
from .test_run import MET, registry

NO_SLEEP = RunSettings(sleep=lambda s: None)
PLAN = answer("Planned.", session_id="s-plan")
JUDGE = answer(MET, tools=("Read",), session_id="j")
CAPS = {"claude": standin("claude").capabilities()}


def approved(value: str) -> bool:
    return value in ("yes", "no")


def ticket_ok(answers: dict[str, Any]) -> list[str]:
    return [] if str(answers.get("ticket", "")).startswith("PRJ-") else ["ticket must start with PRJ-"]


def write_questions(ctx: Any) -> dict[str, str]:
    (ctx.workdir / "questions.md").write_text("- scope: Which service is in scope?\n- owner: Who owns it?\n")
    return {"open_questions": "questions.md"}


def write_bad_questions(ctx: Any) -> dict[str, str]:
    (ctx.workdir / "questions.md").write_text("no list here\n")
    return {"open_questions": "questions.md"}


LACKING = '[{"name": "scope", "text": "Which service?", "default": "all"}, {"name": "owner", "text": "Who?"}]'
LISTED_OK = ('[{"name": "scope", "text": "Which service?", "default": "all"},'
             ' {"name": "owner", "text": "Who?", "required": false}]')


def _listing(ctx: Any, name: str, text: str) -> dict[str, str]:
    (ctx.workdir / name).write_text(text)
    return {"open_questions": name}


def write_lacking(ctx: Any) -> dict[str, str]:
    return _listing(ctx, "q.json", LACKING)


def write_listed_ok(ctx: Any) -> dict[str, str]:
    return _listing(ctx, "q.json", LISTED_OK)


def write_md_lacking(ctx: Any) -> dict[str, str]:
    return _listing(ctx, "q.md", "- scope: Which service?\n")


def plan_step(prompt: str = "Plan for {request}") -> Any:
    return Step(prompt=prompt, tools=["read"], gate=Gate(judge=Judge(stance="V."), criteria=[crit("c1")]))


def asking_wf(**ask: Any) -> Any:
    qs = [Question("env", "Which environment?", kind="choice", choices=["staging", "prod"]),
          Question("ticket", "Which ticket?"),
          Question("notify", "Notify the channel?", kind="bool", required=False, default=False)]
    units = {"details": Ask(questions=qs, **ask), "plan": plan_step()}
    return named(Workflow(order=["details", "plan"], units=units, issue_repository="acme/x",
                          routing=Routing(description="Ask, then plan")))


def waiting_wf(**wait: Any) -> Any:
    units = {"signoff": Wait(event="approved", check=approved, **wait), "plan": plan_step(),
             "manual": plan_step("Write the manual brief for {request}")}
    return named(Workflow(order=["signoff", "plan", "manual"], units=units, issue_repository="acme/x",
                          routing=Routing(description="Wait, then plan")))


def ex() -> Any:
    return standin("claude", steps=[PLAN, PLAN], judges=[JUDGE, JUDGE])


def begin(repo: Path, spec: Any, e: Any = None, task: str = "A-1") -> Any:
    return start(spec, task, {"request": "x"}, repo, registry(e or ex()), NO_SLEEP)


def again(repo: Path, spec: Any, e: Any = None, task: str = "A-1", decision: str | None = None, **kw: Any) -> Any:
    return resume(spec, task, repo, registry(e or ex()), decision=decision,
                  settings=dataclasses.replace(NO_SLEEP, **kw))


def recs(repo: Path, kind: str, task: str = "A-1") -> list[dict[str, Any]]:
    p = run_dir(state_root_path(repo), "demo", task) / "run.jsonl"
    return [r for r in map(json.loads, p.read_text().splitlines()) if r["kind"] == kind]


def answers_file(repo: Path, task: str = "A-1") -> dict[str, Any]:
    return json.loads(asking.answers_path(run_dir(state_root_path(repo), "demo", task), "details").read_text())


# -- the ask unit ---------------------------------------------------------------------------------------


def test_an_ask_pauses_with_its_questions_and_no_session(repo: Path) -> None:
    e = ex()
    out = begin(repo, asking_wf(), e)
    assert out.exit_code is ExitCode.PAUSED and out.payload["kind"] == "input", out.message
    assert [q["name"] for q in out.payload["questions"]] == ["env", "ticket", "notify"]
    assert out.payload["questions"][0]["choices"] == ["staging", "prod"]
    assert "answer:<name>=<value>" in out.payload["resume"] and e.calls == []


def test_typed_answers_follow_the_table(repo: Path) -> None:  # ASK-B1, ASK-AC1
    spec = asking_wf()
    begin(repo, spec)
    bad = again(repo, spec, answers={"env": "dev"})
    assert bad.exit_code is ExitCode.USAGE and "staging, prod" in bad.message
    assert not asking.answers_path(run_dir(state_root_path(repo), "demo", "A-1"), "details").exists()
    part = again(repo, spec, answers={"env": "staging"})
    assert part.exit_code is ExitCode.PAUSED and part.payload["missing"] == ["ticket"]
    assert answers_file(repo)["answers"] == {"env": "staging"}
    early = again(repo, spec, decision="proceed")
    assert early.exit_code is ExitCode.USAGE and "ticket" in early.message
    done = again(repo, spec, decision="proceed", answers={"ticket": "PRJ-12"})
    assert done.exit_code is ExitCode.FINISHED, done.message
    assert answers_file(repo) == {"schema_version": 1, "unit": "details", "complete": True,
                                  "answers": {"env": "staging", "ticket": "PRJ-12", "notify": False}}


def test_a_complete_set_continues_without_proceed_and_stop_ends_the_run(repo: Path) -> None:
    spec = asking_wf()
    begin(repo, spec)
    done = again(repo, spec, answers={"env": "prod", "ticket": "PRJ-1"})
    assert done.exit_code is ExitCode.FINISHED, done.message
    begin(repo, spec, task="A-2")
    stop = again(repo, spec, task="A-2", decision="stop")
    assert stop.exit_code is ExitCode.STOPPED


def test_a_refused_word_and_an_unknown_question(repo: Path) -> None:
    spec = asking_wf()
    begin(repo, spec)
    assert again(repo, spec, decision="retry").exit_code is ExitCode.USAGE
    assert again(repo, spec, answers={"colour": "red"}).exit_code is ExitCode.USAGE
    assert again(repo, spec).reason == "decision_missing"


def test_the_authors_check_keeps_the_run_asking(repo: Path) -> None:
    spec = asking_wf(check=ticket_ok)
    begin(repo, spec)
    held = again(repo, spec, answers={"env": "prod", "ticket": "12"})
    assert held.exit_code is ExitCode.PAUSED and held.payload["check_problems"] == ["ticket must start with PRJ-"]
    assert again(repo, spec, answers={"ticket": "PRJ-12"}).exit_code is ExitCode.FINISHED


def with_answers_step(spec: Any, judge_refs: Any = None, prompt: str = "Plan {request} from {answers}") -> Any:
    st = Step(prompt=prompt, tools=["read"],
              gate=Gate(judge=Judge(stance="V.", references=judge_refs or []), criteria=[crit("c1")]))
    return dataclasses.replace(spec, units={**spec.units, "plan": st})


def test_answers_reach_later_steps_as_text_and_values(repo: Path) -> None:  # ASK-AC9, ASK-AC11 (ASK-B3)
    spec = with_answers_step(asking_wf())
    assert not errors(validate(spec, CAPS))
    e = ex()
    begin(repo, spec, e)
    again(repo, spec, e, answers={"env": "prod", "ticket": "PRJ-1"})
    step = next(c for c in e.calls if c.kind == "step")
    path = asking.answers_path(run_dir(state_root_path(repo), "demo", "A-1"), "details")
    prompt = step.request.prompt
    for text in ("env: prod", "ticket: PRJ-1"):
        assert text in prompt
    assert str(path) not in prompt and "answers/details.json" not in prompt
    snap, _ = _read(state_root_path(repo), spec, "demo/A-1")
    given = snap.values["values"]["details"]
    assert given["env"] == "prod" and given["ticket"] == "PRJ-1"
    assert str(snap.values["artifacts"]["details"]["answers"]) == str(path)


def test_names_that_took_their_default_are_listed_in_the_step_prompt(repo: Path) -> None:  # ASK-AC10 (ASK-B12)
    spec = with_answers_step(defaults_wf())
    e = ex()
    begin(repo, spec, e)
    again(repo, spec, e, answers={"env": "prod"})
    _expire(repo)
    out = again(repo, spec, e, apply_deadline=True)
    assert out.exit_code is ExitCode.FINISHED, out.message
    prompt = next(c for c in e.calls if c.kind == "step").request.prompt
    assert "env: prod" in prompt
    line = next(x for x in prompt.splitlines() if x.startswith("Names that took their default"))
    assert "notify" in line and "ticket" in line and "env" not in line


CANARY = "canaryword-7731"


def write_notes(ctx: Any) -> dict[str, str]:
    (ctx.workdir / "notes.md").write_text(f"{CANARY}\n")
    return {"notes": "notes.md"}


def test_a_file_artifact_renders_its_path_and_the_answers_render_as_text(repo: Path) -> None:
    # VAL-AC2 (VAL-B2, VAL-B7), AC 1
    base = asking_wf()
    units = {"notes": Script(call=write_notes, produces={"notes": "file"}, gate=Gate()),
             "details": base.units["details"],
             "plan": plan_step("Notes {notes}, answers {answers}")}
    spec = dataclasses.replace(base, order=["notes", "details", "plan"], units=units)
    e = ex()
    begin(repo, spec, e)
    out = again(repo, spec, e, answers={"env": "prod", "ticket": "PRJ-1"})
    assert out.exit_code is ExitCode.FINISHED, out.message
    prompt = next(c for c in e.calls if c.kind == "step").request.prompt
    assert "notes.md" in prompt and CANARY not in prompt
    assert "env: prod" in prompt


BREAK: dict[str, Any] = {}


def break_the_file(ctx: Any) -> dict[str, str]:
    """A script between the ask and the step: it breaks the answers file the way the test says."""
    path = Path(BREAK["path"])
    if BREAK["how"] == "missing":
        path.unlink()
    else:
        path.write_text("{not json")
    return {}


def broken_wf(refs: Any = None, prompt: str = "Plan {request} from {answers}") -> Any:
    spec = with_answers_step(asking_wf(), refs, prompt)
    units = {"details": spec.units["details"], "breaker": Script(call=break_the_file, gate=Gate()),
             "plan": spec.units["plan"]}
    return dataclasses.replace(spec, order=["details", "breaker", "plan"], units=units)


def run_broken(repo: Path, how: str, spec: Any, e: Any, task: str = "A-1") -> Any:
    BREAK.update(how=how, path=str(asking.answers_path(run_dir(state_root_path(repo), "demo", task), "details")))
    begin(repo, spec, e, task=task)
    return again(repo, spec, e, task=task, answers={"env": "prod", "ticket": "PRJ-1"})


def test_an_unreadable_answers_file_starts_no_step_session(repo: Path) -> None:  # ASK-AC12, ASK-AC13 (ASK-B14, ASK-B16)
    for n, how in enumerate(("missing", "malformed")):
        task, e, spec = f"A-{n + 1}", ex(), broken_wf()
        out = run_broken(repo, how, spec, e, task)
        assert out.exit_code is ExitCode.PAUSED, out.message
        assert out.payload["kind"] == "escalation" and out.payload["reason"] == "answers_undelivered"
        assert not [c for c in e.calls if c.kind == "step"]
        (b,) = out.payload["blockers"]
        assert (b["criterion"], b["place"]) == ("answers", "details") and how in b["problem"]
        snap, _ = _read(state_root_path(repo), spec, f"demo/{task}")
        assert "plan" not in (snap.values.get("artifacts") or {}) and "plan" not in (snap.values.get("values") or {})
        assert "notify" not in json.dumps(snap.values.get("artifacts") or {}, default=str)
        (gate,) = row(state_root_path(repo), spec, f"demo/{task}")["pending_gates"]
        assert gate["kind"] == "escalation"
        shown = detail(state_root_path(repo), spec, f"demo/{task}", with_live=False)
        assert shown is not None and shown["pause"]["reason"] == "answers_undelivered"
        (shown_b,) = shown["pause"]["blockers"]
        assert (shown_b["criterion"], shown_b["place"]) == ("answers", "details") and how in shown_b["problem"]


def test_a_judge_reference_to_answers_starts_no_session_when_the_file_is_gone(repo: Path) -> None:  # ASK-AC12
    class Breaking:
        """A stand-in that removes the answers file while the step runs, so only the judge finds it gone."""

        def __init__(self) -> None:
            self.inner = ex()
            self.name = self.inner.name
            self.judged = 0

        def __getattr__(self, name: str) -> Any:
            return getattr(self.inner, name)

        def run_step(self, req: Any, sink: Any) -> Any:
            asking.answers_path(run_dir(state_root_path(repo), "demo", "A-1"), "details").unlink()
            return self.inner.run_step(req, sink)

        def run_judge(self, req: Any, views: Any, sink: Any) -> Any:
            self.judged += 1
            return self.inner.run_judge(req, views, sink)

    spec = with_answers_step(asking_wf(), ["answers"], "Plan {request}")
    e = Breaking()
    begin(repo, spec, e)
    out = again(repo, spec, e, answers={"env": "prod", "ticket": "PRJ-1"})
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "answers_undelivered", out.message
    assert e.judged == 0
    (b,) = out.payload["blockers"]
    assert b["criterion"] == "answers" and "missing" in b["problem"]


def test_an_optional_judge_reference_to_answers_pauses_the_same_way(repo: Path) -> None:  # ASK-AC12 (ASK-B14)
    spec = broken_wf({"answers": "optional"}, prompt="Plan {request}")
    e = ex()
    out = run_broken(repo, "missing", spec, e)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "answers_undelivered", out.message
    assert not [c for c in e.calls if c.kind == "judge"]


def test_an_upstream_claim_judged_with_unreadable_answers_keeps_the_pause_reason(repo: Path) -> None:
    # ASK-AC12, ASK-AC13 (ASK-B14, ASK-B16, ASK-B17): the claim judge of a step finds the answers gone
    claim = answer("The answers are thin\nUPSTREAM details: the answers name no scope", session_id="s-claim")

    class Claiming:
        def __init__(self) -> None:
            self.inner = standin("claude", steps=[claim], judges=[JUDGE])
            self.name = self.inner.name

        def __getattr__(self, name: str) -> Any:
            return getattr(self.inner, name)

        def run_step(self, req: Any, sink: Any) -> Any:
            asking.answers_path(run_dir(state_root_path(repo), "demo", "A-1"), "details").unlink()
            return self.inner.run_step(req, sink)

    base = asking_wf()
    step = Step(prompt="Plan {request}", tools=["read"],
                gate=Gate(judge=Judge(stance="V.", references=["answers"]), criteria=[crit("c1")],
                          back_targets=["details"]))
    spec = dataclasses.replace(base, units={**base.units, "plan": step})
    assert not errors(validate(spec, CAPS))
    e = Claiming()
    begin(repo, spec, e)
    out = again(repo, spec, e, answers={"env": "prod", "ticket": "PRJ-1"})
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "answers_undelivered", out.message
    assert not [c for c in e.inner.calls if c.kind == "judge"]
    (b,) = out.payload["blockers"]
    assert (b["criterion"], b["place"]) == ("answers", "details") and "missing" in b["problem"]


def test_a_step_or_judge_taking_ambiguous_answers_is_refused_naming_the_step() -> None:  # ASK-AC15 (ASK-B18)
    def two_asks(refs: Any = None, prompt: str = "Plan {request} from {answers}") -> Any:
        spec = with_answers_step(asking_wf(), refs, prompt)
        units = {"first": spec.units["details"], "second": Ask(questions=[Question("x", "X?")]),
                 "plan": spec.units["plan"]}
        return dataclasses.replace(spec, order=["first", "second", "plan"], units=units)

    for spec in (two_asks(), two_asks(["answers"], "Plan {request}")):
        bad = [e for e in errors(validate(spec, CAPS)) if e.code.startswith("ask-")]
        assert bad and all(e.unit == "plan" for e in bad), bad
    clash = with_answers_step(asking_wf())
    units = {**clash.units, "details": Ask(questions=[Question("answers", "Which?")])}
    bad = [e for e in errors(validate(dataclasses.replace(clash, units=units), CAPS)) if e.code.startswith("ask-")]
    assert bad and bad[0].unit == "plan", bad
    one = with_answers_step(asking_wf(), ["answers"])
    assert not [e for e in errors(validate(one, CAPS)) if e.code.startswith("ask-")]


def test_questions_come_from_a_list_an_earlier_step_wrote(repo: Path) -> None:  # ASK-B2
    def wf(call: Any) -> Any:
        units = {"discover": Script(call=call, produces={"open_questions": "file"}, gate=Gate()),
                 "details": Ask(questions_from="open_questions"), "plan": plan_step()}
        return named(Workflow(order=["discover", "details", "plan"], units=units, issue_repository="acme/x",
                              routing=Routing(description="Ask what discovery left open")))

    out = begin(repo, wf(write_questions))
    assert out.exit_code is ExitCode.PAUSED and [q["name"] for q in out.payload["questions"]] == ["scope", "owner"]
    bad = begin(repo, wf(write_bad_questions), task="A-2")
    assert bad.exit_code is ExitCode.STOPPED and bad.reason == "ask" and recs(repo, "pause", "A-2") == []


def test_a_question_list_is_json_or_markdown_and_at_most_twenty() -> None:
    got = asking.from_list('[{"name": "env", "text": "Where?", "kind": "choice", "choices": ["a", "b"]}]')
    assert got[0].kind == "choice" and got[0].choices == ("a", "b")
    many = "\n".join(f"- q{i}: Question {i}?" for i in range(21))
    for text in (many, "[{\"name\": \"x\"}]", "- Bad Name: what?"):
        try:
            asking.from_list(text)
        except asking.AskFault:
            continue
        raise AssertionError(text)


def test_every_answer_kind_is_validated() -> None:
    def q(kind: str, **kw: Any) -> Any:
        return Question("a", "A?", kind=kind, **kw)

    assert asking.parse(q("number"), "12") == 12 and asking.parse(q("number"), "1.5") == 1.5
    assert asking.parse(q("bool"), "yes") is True and asking.parse(q("bool"), "no") is False
    assert asking.parse(q("choices", choices=["a", "b", "c"]), "a, c") == ["a", "c"]
    assert asking.parse(q("url"), "https://example.invalid/x") == "https://example.invalid/x"
    assert asking.parse(q("file"), "docs/a.md") == "docs/a.md"
    for kind, raw in (("number", "many"), ("bool", "perhaps"), ("url", "ftp://x"), ("file", "../x"),
                      ("file", "/etc/passwd"), ("text", " ")):
        try:
            asking.parse(q(kind), raw)
        except asking.AnswerRefused:
            continue
        raise AssertionError((kind, raw))


def test_partial_answers_survive_a_new_process_and_show_in_status(repo: Path) -> None:  # ASK-AC2, ASK-B4
    spec = asking_wf()
    begin(repo, spec)
    again(repo, spec, answers={"env": "staging"})
    r = row(state_root_path(repo), spec, "demo/A-1")
    (gate,) = r["pending_gates"]
    assert r["state"] == "paused" and (gate["kind"], gate["questions"], gate["unanswered"]) == ("input", 3, 1)
    assert [x["answered"] for x in recs(repo, "answers")] == [["env"]]
    assert again(repo, spec, answers={"ticket": "PRJ-9"}).exit_code is ExitCode.FINISHED
    assert answers_file(repo)["answers"]["env"] == "staging"


def test_validation_refuses_a_malformed_ask() -> None:  # ASK-AC3 for the placements this release has
    def codes(unit: Any, order: list[str] | None = None) -> set[str]:
        units = {"details": unit, "plan": plan_step()}
        spec = named(Workflow(order=order or ["details", "plan"], units=units, issue_repository="acme/x",
                              routing=Routing(description="x")))
        return {f.code for f in errors(validate(spec, CAPS))}

    assert "ask-invalid" in codes(Ask())
    assert "ask-invalid" in codes(Ask(questions=[Question("a", "A?")], questions_from="list"))
    assert "ask-from-unknown" in codes(Ask(questions_from="nothing"))
    assert "ask-question-invalid" in codes(Ask(questions=[Question("a", "A?", kind="choice")]))
    assert "person-unit-judge" in codes(Ask(questions=[Question("a", "A?")],
                                            gate=Gate(judge=Judge(stance="V."), criteria=[crit("c")])))
    assert "deadline-target-not-forward" in codes(Ask(questions=[Question("a", "A?")], deadline_s=5,
                                                     on_deadline="details"))
    assert "deadline-invalid" in codes(Ask(questions=[Question("a", "A?")], deadline_s=0))
    assert not codes(Ask(questions=[Question("a", "A?")], deadline_s=5, on_deadline="plan"))


def test_defaults_deadline_is_refused_when_incomplete() -> None:  # FLX-AC7
    def found(unit: Any) -> list[Any]:
        units = {"details": unit, "plan": plan_step()}
        spec = named(Workflow(order=["details", "plan"], units=units, issue_repository="acme/x",
                              routing=Routing(description="x")))
        return errors(validate(spec, CAPS))

    complete = [Question("a", "A?", default="x"), Question("b", "B?", required=False)]
    for kw in ({"deadline_s": 60}, {}):
        assert not found(Ask(questions=complete, on_deadline="defaults", **kw)), kw
        bad = found(Ask(questions=[*complete, Question("owner", "Who owns it?")], on_deadline="defaults", **kw))
        assert [f.code for f in bad] == ["deadline-defaults-incomplete"], kw
        assert "owner" in bad[0].message, kw
    wait = Wait(event="approved", check=approved, deadline_s=60, on_deadline="defaults")
    assert [f.code for f in found(wait)] == ["deadline-defaults-not-ask"]
    assert not found(Ask(questions=complete, deadline_s=60, on_deadline="plan"))
    assert not found(Ask(questions=[Question("a", "A?")], deadline_s=60, on_deadline="escalate"))


def test_defaults_deadline_stops_an_ask_whose_list_lacks_a_default(repo: Path) -> None:  # ASK-AC8
    def wf(call: Any) -> Any:
        units = {"discover": Script(call=call, produces={"open_questions": "file"}, gate=Gate()),
                 "details": Ask(questions_from="open_questions", on_deadline="defaults"), "plan": plan_step()}
        return named(Workflow(order=["discover", "details", "plan"], units=units, issue_repository="acme/x",
                              routing=Routing(description="Ask what discovery left open")))

    assert not errors(validate(wf(write_lacking), CAPS))
    out = begin(repo, wf(write_lacking))
    assert out.exit_code is ExitCode.STOPPED and out.reason == "ask", out.message
    snap, _ = _read(state_root_path(repo), wf(write_lacking), "demo/A-1")
    assert "owner" in snap.values["run"]["stopped"]["detail"] and recs(repo, "pause") == []
    paused = begin(repo, wf(write_listed_ok), task="A-2")
    assert paused.exit_code is ExitCode.PAUSED and paused.payload["kind"] == "input", paused.message
    md = begin(repo, wf(write_md_lacking), task="A-3")
    assert md.exit_code is ExitCode.STOPPED and md.reason == "ask" and recs(repo, "pause", "A-3") == []


# -- the wait unit --------------------------------------------------------------------------------------


def test_a_wait_is_not_passable_by_word(repo: Path) -> None:  # HUM-B4, CMP-AC3 (CMP-B14 wait)
    spec = waiting_wf()
    e = ex()
    out = begin(repo, spec, e)
    assert out.exit_code is ExitCode.PAUSED and out.payload["kind"] == "event_wait" and e.calls == []
    assert out.payload["resume"].endswith(
        "--decision event:approved=<value> --reason <engine_defect|judge_error|environment|plan|request|other>")
    for word in ("proceed", "retry", "event:approved=maybe", "event:merged=yes"):
        refused = again(repo, spec, e, decision=word)
        assert refused.exit_code is ExitCode.USAGE, word
    assert e.calls == [] and recs(repo, "human") == []
    done = again(repo, spec, e, decision="event:approved=yes")
    assert done.exit_code is ExitCode.FINISHED, done.message


def test_a_wait_needs_a_check_and_takes_no_judge() -> None:  # WFM-B4
    spec = waiting_wf()
    assert not errors(validate(spec, CAPS))
    judged = dataclasses.replace(spec.units["signoff"], gate=Gate(judge=Judge(stance="V."), criteria=[crit("c")]))
    spec = dataclasses.replace(spec, units={**spec.units, "signoff": judged})
    assert "person-unit-judge" in {f.code for f in errors(validate(spec, CAPS))}


# -- deadlines ------------------------------------------------------------------------------------------


def _expire(repo: Path, task: str = "A-1") -> None:
    """Move the pause's deadline into the past, as two days going by would."""
    import sqlite3

    from tempergraph.durability import engine_file

    db = engine_file.checkpoint_of(state_root_path(repo), "demo", task)
    past = (datetime.now(UTC) - timedelta(days=1)).isoformat(timespec="seconds")
    con = sqlite3.connect(db)
    try:
        for table, col in (("writes", "value"), ("checkpoints", "checkpoint")):
            for rowid, blob in con.execute(f"select rowid, {col} from {table}").fetchall():  # noqa: S608
                if isinstance(blob, bytes) and b"deadline_at" in blob:
                    start = blob.index(b"deadline_at")
                    at = blob.index(b"20", start)
                    con.execute(f"update {table} set {col} = ? where rowid = ?",  # noqa: S608
                                (blob[:at] + past.encode() + blob[at + len(past):], rowid))
        con.commit()
    finally:
        con.close()


def test_a_deadline_is_applied_only_on_request_and_only_when_passed(repo: Path) -> None:  # FLX-B3
    spec = waiting_wf(deadline_s=86400, on_deadline="escalate")
    out = begin(repo, spec)
    assert out.payload["deadline_at"] and out.payload["on_deadline"] == "escalate"
    (gate,) = row(state_root_path(repo), spec, "demo/A-1")["pending_gates"]
    assert gate["overdue"] is False
    early = again(repo, spec, apply_deadline=True)
    assert early.exit_code is ExitCode.USAGE and early.reason == "deadline_not_passed"
    _expire(repo)
    (gate,) = row(state_root_path(repo), spec, "demo/A-1")["pending_gates"]
    assert gate["overdue"] is True and gate["kind"] == "event_wait"  # nothing changes until it is applied
    esc = again(repo, spec, apply_deadline=True)
    assert esc.exit_code is ExitCode.PAUSED and esc.payload["kind"] == "escalation", esc.message
    assert esc.payload["reason"] == "deadline"
    done = again(repo, spec, decision="proceed")  # a person answers the escalation with the usual decisions
    assert done.exit_code is ExitCode.FINISHED, done.message


def test_a_deadline_can_stop_or_go_forward(repo: Path) -> None:
    stop = waiting_wf(deadline_s=60, on_deadline="stop")
    begin(repo, stop)
    _expire(repo)
    out = again(repo, stop, apply_deadline=True)
    assert out.exit_code is ExitCode.STOPPED and out.reason == "deadline"
    fwd = waiting_wf(deadline_s=60, on_deadline="manual")
    e = ex()
    begin(repo, fwd, e, task="A-2")
    _expire(repo, "A-2")
    out = again(repo, fwd, e, task="A-2", apply_deadline=True)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert [r["unit"] for r in recs(repo, "unit_entered", "A-2")] == ["signoff", "manual"]


def test_apply_deadline_without_a_deadline_is_refused(repo: Path) -> None:  # FLX-B6, FLX-B8
    spec = waiting_wf()
    begin(repo, spec)
    out = again(repo, spec, apply_deadline=True)
    assert out.exit_code is ExitCode.USAGE and recs(repo, "human") == []


# -- on_deadline: defaults ------------------------------------------------------------------------------


def only_prj(answers: dict[str, Any]) -> list[str]:
    return [] if str(answers.get("ticket", "")).startswith("PRJ-") else ["ticket must start with PRJ-"]


def default_questions(ticket: str = "PRJ-0") -> list[Any]:
    return [Question("env", "Which environment?", kind="choice", choices=["staging", "prod"], default="staging"),
            Question("ticket", "Which ticket?", default=ticket),
            Question("notify", "Notify the channel?", kind="bool", required=False, default=False)]


def defaults_wf(ticket: str = "PRJ-0", **ask: Any) -> Any:
    units = {"details": Ask(questions=default_questions(ticket), deadline_s=60, on_deadline="defaults", **ask),
             "plan": plan_step()}
    return named(Workflow(order=["details", "plan"], units=units, issue_repository="acme/x",
                          routing=Routing(description="Ask, then plan")))


def interventions(repo: Path) -> list[dict[str, Any]]:
    p = state_root_path(repo) / "ledger.jsonl"
    rows = [json.loads(ln) for ln in p.read_text().splitlines()] if p.exists() else []
    return [r for r in rows if r.get("kind") == "intervention"]


def test_applied_deadline_completes_an_ask_from_its_defaults(repo: Path) -> None:  # ASK-AC5, FLX-AC6
    for n, ask in enumerate(({}, {"check": only_prj})):
        spec, task = defaults_wf(**ask), f"A-{n + 1}"
        e = ex()
        begin(repo, spec, e, task=task)
        held = again(repo, spec, e, task=task, answers={"env": "prod"})
        assert held.exit_code is ExitCode.PAUSED and held.payload["missing"] == ["ticket"]
        _expire(repo, task)
        done = again(repo, spec, e, task=task, apply_deadline=True)
        assert done.exit_code is ExitCode.FINISHED, done.message
        assert answers_file(repo, task) == {"schema_version": 1, "unit": "details", "complete": True,
                                            "answers": {"env": "prod", "ticket": "PRJ-0", "notify": False},
                                            "defaulted": ["ticket", "notify"]}
        assert [r["unit"] for r in recs(repo, "unit_entered", task)] == ["details", "plan"]
        assert interventions(repo)[-1]["decision"] == "deadline" and interventions(repo)[-1]["unit"] == "details"


def test_applied_deadline_refused_by_the_check_keeps_the_ask_open(repo: Path) -> None:  # ASK-AC6, FLX-AC6
    spec = defaults_wf(ticket="12", check=only_prj)
    begin(repo, spec)
    again(repo, spec, answers={"env": "prod"})
    _expire(repo)
    out = again(repo, spec, apply_deadline=True)
    assert out.exit_code is ExitCode.PAUSED and out.payload["check_problems"] == ["ticket must start with PRJ-"]
    assert answers_file(repo) == {"schema_version": 1, "unit": "details", "complete": False,
                                  "answers": {"env": "prod"}}
    (gate,) = row(state_root_path(repo), spec, "demo/A-1")["pending_gates"]
    assert gate["overdue"] is True and gate["kind"] == "input"
    assert interventions(repo)[-1]["decision"] == "deadline"


def test_defaulted_lists_only_the_questions_that_took_a_default(repo: Path) -> None:  # ASK-AC7
    spec = defaults_wf()
    begin(repo, spec)
    again(repo, spec, answers={"ticket": "PRJ-7"})
    _expire(repo)
    assert again(repo, spec, apply_deadline=True).exit_code is ExitCode.FINISHED
    assert answers_file(repo)["defaulted"] == ["env", "notify"]
    assert answers_file(repo)["answers"]["ticket"] == "PRJ-7"
    qs = default_questions()
    assert asking.defaulted(qs, {"env": "prod", "ticket": "t", "notify": True}) == []
    assert asking.defaulted(qs, {"env": "prod"}) == ["ticket", "notify"]
    begin(repo, spec, task="A-2")  # a person's `proceed` that takes defaults is not marked
    assert again(repo, spec, task="A-2", decision="proceed", answers={"env": "staging"}).exit_code is ExitCode.FINISHED
    assert "defaulted" not in answers_file(repo, "A-2")


def test_defaults_deadline_before_the_time_is_refused_with_nothing_written(repo: Path) -> None:  # FLX-AC6
    spec = defaults_wf()
    begin(repo, spec)
    out = again(repo, spec, apply_deadline=True)
    assert out.exit_code is ExitCode.USAGE and out.reason == "deadline_not_passed"
    assert not asking.answers_path(run_dir(state_root_path(repo), "demo", "A-1"), "details").exists()
    assert recs(repo, "human") == [] and interventions(repo) == []


def test_defaults_is_a_word_not_a_unit_name() -> None:  # FLX-AC5
    from tempergraph.model import flow
    from tempergraph.model.diagram import diagram_model, to_mermaid

    spec = defaults_wf()
    ask = spec.units["details"].ask
    assert ask is not None
    esc = dataclasses.replace(spec, units={**spec.units, "details": dataclasses.replace(
        spec.units["details"], ask=dataclasses.replace(ask, on_deadline="escalate"))})
    assert flow.deadline_node(spec, "details") is None
    assert flow.reachable_units(spec) == flow.reachable_units(esc)
    assert to_mermaid(diagram_model(spec)) == to_mermaid(diagram_model(esc))
