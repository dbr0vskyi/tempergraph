"""temperspec: a task goes from triage through discovery and a plan to tested code and a draft pull request.

`prepare` runs no session: it installs the rule files and the project note, and sends a repository that has
no overview spec through `setup`, which writes the overview and a spec for each component the request names (every
component when it names none) from the code as it is.
Setup starts with its reading sessions: `list_components` lists the component folders and `read_component` reads
each in a read-only session, three at a time, before `setup` writes the specs from their findings (spec
parallel-reading).

`triage` reads the task, states its intent (goal, in scope, out of scope, assumptions), lists what the task leaves
open as uncertainty rows, each with its impact and where its answer is looked for, and routes the run: a small fix
that changes no spec goes straight to `code` (the quick lane), no gap in the specs and no open question that blocks
or shapes the change goes to `plan`, anything else to `discovery`, and a docs-only task ends after `discovery`.
A task whose every gap a spec already answers (the triage check has verified each `Covered by` mark) takes the
short visit `discovery_short` instead: it confirms the cited behaviours, writes the hand-off and its reading list,
and hands a gap it finds not answered to the full `discovery` (decision record `short-discovery-visit`). The full discovery starts
with `read_gap`: one read-only reading session for each gap row and each open question routed to the code, the
documents or a public source, when there are two or more, three at a time on the engine's concurrent map (spec
parallel-reading). Then come `owner_questions` and `ask_route`: a run whose list of questions holds one goes to
`ask_owner`, the one pause (a 24 hour deadline that takes the defaults of the open questions), and any other run
straight on (spec owner-questions; decision record `the-owner-is-asked-once-after-the-reading-sessions`). The one
writing session `discovery` follows, briefed with the findings and the owner's answers.
The `after` list of `code` and of each `phase` item starts with the script `removal`, which removes the file of each
marked removal row before the commit and the gate, with no session (spec file-removal).
After `code`, and before `code_join`, the script unit `regeneration` starts no session: it runs the commands the repository
declares in `tempergraph.regenerations.json` for the generated files whose inputs the run changed and commits what they
wrote (spec regeneration).
The code gate measures a quick change and sends a larger one back to `triage`, which then plans it. After `plan` the
switch `code_mode` chooses: `single` goes straight to `code` when the facts the plan check records are inside the
limits of `routing/code_mode.json`, and `phases` goes through `expand`, which writes the plan's task rows, otherwise
or when the switch cannot decide; the operator names the arm with `--arm code_mode=<arm>`. On `phases`, after
`expand`, the sequential map `phase` runs one item for each phase of the plan, one after another, each in a session of
its own that builds only that phase's rows, tests first, and is checked and committed on its own; a row that cannot be
built as the plan states it sends the run back from its phase to `expand`, or to `plan` for a defect in a phase's
heading, goal or weight or in the design, once for each (spec phase-coding, PHC-B20); `code` then runs as
the join on the whole change and holds the lines back to `plan`, `discovery` and `triage`. On `single`, `code` builds the
whole plan in one session. `code_join` is where both arms meet: a route that sends a quick-lane run to the outcome gate and every other run to
`independent_review`, a read-only reader that sees the change, the task's criteria and the repository and writes numbered
findings to `<task id>.review.md`; its gate sends a blocking finding back once, to `code` for a file the change touches
and to `plan` for any other, and a second blocking review pauses the run (spec independent-review). The engine commits after every step and the last stage
pushes.

The setting `conversation` (`never`, `blocking` or `always`, default `blocking`) says how much a run may ask the
owner. Under all three triage sorts each gap and writes the owner decisions with their defaults. `never` stops for
none of them (no step or gate asks, and the pull request lists the defaults as assumptions to confirm); `blocking`
pauses once, after the reading sessions, for the owner decisions and for each blocking question the reading could not
answer; `always` pauses once for them and for the reading of each findable gap (spec `conversation`).

Every step and judge states its model tier, its effort and why (`SIZING` below; decision record `model-and-effort-per-unit`). No unit
uses the large model tier. `discovery` thinks at the highest effort; its short visit, which designs nothing, at `high`.
"""

from typing import Any

from tempergraph.api import (
    Ask,
    ComplexitySwitch,
    Gate,
    Judge,
    Map,
    Measure,
    Readers,
    Route,
    Routing,
    Script,
    Setting,
    Step,
    Value,
    Workflow,
    stock,
    text,
)

from . import continued, specfmt
from .checks import (
    code_check,
    discovery_check,
    discovery_short_check,
    expand_check,
    owner_answers_check,
    phase_check,
    plan_check,
    read_component_check,
    read_gap_check,
    review_check,
    review_verdict_check,
    setup_check,
    triage_check,
)
from .places import MAX_ITEMS, READER_INSTRUCTION, reader_items
from .regeneration import regenerate, regenerate_before_gate, regeneration_check
from .removal import remove_marked
from .routing import (
    commit_step,
    finalize,
    gap_items,
    list_components,
    owner_questions,
    phase_items,
    prepare,
    review_after,
    review_before,
    review_verdict,
    route_ask,
    route_code_join,
    route_discovery,
    route_setup,
    route_short,
    route_triage,
)

MODEL = "medium"
READ = ["read", "search", "list"]
# What a plan may list as verification (VERIFY), and what the last stage runs on top. The toolchain commands are
# the repository's own: `@repository` stands for the commands its `tempergraph.commands.json` declares (CHK-B11,
# spec repository-commands), and `prepare` writes that file for a Python repository that has none. No toolchain
# command is listed here; read-only git is allowed in every repository. A check refuses `git push` and `gh` in a
# plan. The engine reads `cd <folder> && <command>` as the command run in that folder (CHK-B11), so a plan may
# copy a command from a repository's CLAUDE.md as written.
READ_ONLY_GIT = ["git --version", "git status", "git diff", "git log", "git show"]
VERIFY = [*READ_ONLY_GIT, "@repository"]
ALLOW = [*VERIFY, "git remote", "git push -u origin", "git add", "git rev-parse", "git ls-files",
         "git -c user.name=temperspec -c user.email=temperspec@localhost commit", "git commit",
         "gh pr list", "gh pr create", "gh pr edit"]


# Per unit: the step's effort and why, then its judge's effort and why. Every session runs on MODEL.
SIZING = {
    "setup": (("high", "It reads a whole repository once and writes the specs every later task trusts"),
             ("medium", "It compares each written spec with the code it describes, one file at a time")),
    "read_component": (("medium", "It reads one folder's code and tests and writes nothing; the writing session confirms each claim"),
                       ("medium", "It reads one findings line against one folder, and the writing step's own check comes later")),
    "triage": (("medium", "It reads one task and the spec index to sort gaps and pick a route; the check verifies the note's shape"),
              ("medium", "It reads one note against the task; the route it confirms is cheap to correct later")),
    "discovery_short": (("high", "It confirms that each behaviour triage cited answers its gap and lists the files the plan "
                                 "will need; it designs nothing, and the check verifies the cited ids"),
                        ("high", "A gap wrongly taken as answered costs a whole code session, so the verdict keeps the "
                                 "effort of the full visit's judge")),
    "read_gap": (("medium", "It reads one gap's documents and code and writes nothing; the writing session confirms each claim"),
                 ("medium", "It reads one findings line against one gap row, and the check of the writing step comes later")),
    "discovery": (("max", "It closes gaps by research and design, the deepest thinking in the workflow, and nothing downstream rechecks its facts"),
                 ("high", "It decides whether each gap is really closed across specs, records and research notes")),
    "plan": (("high", "It designs across specs and code, and a weak plan costs a whole code session"),
            ("high", "It judges that the design covers every criterion and contradicts no spec it references")),
    "expand": (("medium", "It turns an approved plan into task rows and decides little"),
              ("medium", "It compares the task rows with the plan they expand")),
    "phase": (("medium", "One phase of rows with the tests named; the check reads the rows and the judge the change"),
              ("medium", "It reads the rows of one phase against the files they name, and the check has read the marks")),
    "code": (("high", "It is a long session that builds test first; the tests and the code check catch slips that more effort would not"),
            ("high", "It reads the diff, the report and the proof of every criterion, and a miss ships a defect")),
    "independent_review": (("high", "It reads a whole change with no account of how it was built and must find what the "
                                    "build's own gates missed; a missed defect ships"),
                           ("medium", "It reads one findings document against the task's criteria to see that each was "
                                      "examined; the reader's judgement is not redone")),
}


def _sized(unit: str) -> dict[str, Any]:
    effort, why = SIZING[unit][0]
    return {"model": MODEL, "effort": effort, "sizing": why}


def _removal() -> Any:
    return Script(call=remove_marked, name="removal", side_effects="workspace",
                  summary="Remove the files of marked removal rows")


def _handoff_sections() -> Any:
    return Script(call=continued.handoff_sections, name="handoff_sections", side_effects="workspace",
                  summary="List the criteria left out and changed in the hand-off")


def _commit() -> Any:
    return Script(call=commit_step, name="commit", side_effects="workspace", summary="Commit the step's files")


def _judge(unit: str, references: Any, timeout_s: int | None = None) -> Any:
    effort, why = SIZING[unit][1]
    return Judge(file=f"judges/{unit}.md", references=references, model=MODEL, effort=effort, sizing=why,
                 timeout_s=timeout_s)


def workflow() -> Any:
    return Workflow(
        order=["prepare", "setup_route", "list_components", "read_component", "setup", "triage", "discovery_short",
               "read_gap", "owner_questions", "ask_route", "ask_owner", "discovery", "plan", "code_mode",
               "expand", "phase", "code", "regeneration", "code_join", "independent_review",
               "review_verdict"],
        routing=Routing(
            description="Take a task from its acceptance criteria to specs, a plan, tested code and a draft "
                        "pull request",
            when_to_use="A change to a repository that keeps behaviour specs; say `docs only` to stop after "
                        "the specs"),
        issue_repository="dbr0vskyi/tempergraph",
        allow_commands=ALLOW,
        settings={"delivery": Setting(
            kind="choice", default="pull_request", choices=["pull_request", "push", "commit", "none"],
            meaning="How far the last stage takes the run's work. `pull_request` pushes the run's branch and opens "
                    "a draft pull request, or reuses the open one: the work is in the pull request. `push` pushes the "
                    "branch and opens nothing: the work is on the remote's branch. `commit` commits what the "
                    "workspace still holds uncommitted and pushes nothing: the work is on the local branch. `none` "
                    "writes nothing: the work is on the local branch as the steps left it"),
                  "conversation": Setting(
            kind="choice", default="blocking", choices=["never", "blocking", "always"],
            meaning="How much a run may ask the owner. `never` keeps the run unattended: triage sorts each gap and "
                    "takes a default for each owner decision, no step stops for one, and the pull request lists the "
                    "defaults as assumptions to confirm. `blocking` sorts the same way and pauses the run once, after "
                    "the reading sessions, for the owner decisions, each with its default. `always` pauses once in the same way and "
                    "also asks whether the reading of each findable gap is right"),
                  "base_failures": Setting(
            kind="choice", default="answer_once", choices=["answer_once", "each_gate"],
            meaning="How often a run asks about a verification command that fails the same way at the run's base "
                    "commit. `answer_once`: a `proceed` answer at the code gate's pause stands for the same command, "
                    "exit code and failure at the later gates of the run. `each_gate`: every gate whose command "
                    "fails so pauses again; `--set settings.base_failures=each_gate` on a resume revokes the "
                    "standing answer")},
        units={
            "prepare": Script(
                call=prepare, summary="Install rules and the project note; see if setup is due",
                side_effects="workspace", gate=Gate(),
                produces={"setup_needed": Value(choices=["yes"], optional=True),
                          "setup_ready": Value(choices=["yes"], optional=True),
                          "adjustment_note": Value(max_chars=4000, overflow="keep", optional=True)}),
            "setup_route": Route(select=route_setup, targets=["list_components", "triage"]),
            "list_components": Script(
                call=list_components, summary="List the component folders to read", side_effects="workspace",
                gate=Gate(), produces={"component_list": "file",
                                       "component_scope": Value(max_chars=4000, overflow="keep")}),
            "read_component": Map(
                items_from=("list_components", "component_list"), mode="concurrent", concurrency=3,
                on_empty="skip",
                step=Step(
                    prompt=text("prompts/read_component.md"), summary="Read one component folder; report findings",
                    **_sized("read_component"), tools=READ, timeout_s=1200,
                    produces={"component_finding": Value(max_chars=2400, overflow="keep")},  # PRL-B15
                    gate=Gate(check=read_component_check, judge=_judge("read_component", []),
                              on_budget_spent="stop"))),
            "setup": Step(
                prompt=text("prompts/setup.md"), summary="Write the overview and a spec per component in scope",
                **_sized("setup"), tools=[*READ, "edit", "write"], timeout_s=3600,
                produces={"overview": "file", "setup_note": "file"}, after=[_commit()],
                gate=Gate(check=setup_check, judge=_judge("setup", ["overview", "setup_note"]),
                          on_budget_spent="stop")),
            "triage": Step(
                prompt=text("prompts/triage.md"), summary="Read the task, find the gaps, pick the route",
                **_sized("triage"), tools=[*READ, "write"], timeout_s=1200,
                produces={"triage_note": "file", "gaps": Value(choices=["some", "none"]),
                          "route": Value(choices=list(specfmt.ROUTES)),
                          "covered": Value(choices=["no", "yes"], optional=True)},
                after=[_commit()], self_check=True,
                route=route_triage, route_targets=["discovery_short", "read_gap", "plan", "code"],
                gate=Gate(check=triage_check, judge=_judge("triage", ["triage_note"]), on_budget_spent="stop")),
            "discovery_short": Step(
                prompt=text("prompts/discovery_short.md"),
                summary="Confirm the cited behaviours; write the hand-off",
                **_sized("discovery_short"), timeout_s=1200, tools=[*READ, "write"],
                produces={"handoff": "file", "settled": Value(choices=["no", "yes"])},
                after=[_handoff_sections(), _commit()], route=route_short, route_targets=["read_gap", "plan"],
                gate=Gate(check=discovery_short_check,
                          judge=_judge("discovery_short", ["handoff", "triage_note"]), on_budget_spent="stop")),
            "read_gap": Map(
                items_from=("triage", "triage_note"), extract=gap_items, mode="concurrent", concurrency=3,
                on_empty="skip",
                step=Step(
                    prompt=text("prompts/read_gap.md"), summary="Read one gap's documents and code; report findings",
                    **_sized("read_gap"), tools=[*READ, "web_search", "web_fetch"], timeout_s=1200,
                    produces={"gap_finding": Value(max_chars=2400, overflow="keep")},  # PRL-B15
                    gate=Gate(check=read_gap_check, judge=_judge("read_gap", ["triage_note"]), on_budget_spent="ask"))),
            # OWQ-B1, OWQ-B2: a run that goes to the full discovery lists what the owner is asked once its reading
            # sessions have ended; a run whose list holds a question pauses once, before the writing session, and
            # takes the defaults at its deadline.
            "owner_questions": Script(
                call=owner_questions, summary="List the owner's questions of the one pause", side_effects="workspace",
                gate=Gate(), produces={"question_list": "file", "empty": Value(choices=["yes"], optional=True)}),
            "ask_route": Route(select=route_ask, targets=["ask_owner", "discovery"]),
            "ask_owner": Ask(questions_from="question_list", context=["triage_note"], check=owner_answers_check,
                             deadline_s=86400, on_deadline="defaults"),
            "discovery": Step(
                prompt=text("prompts/discovery.md"), summary="Close each gap with a spec, record or research note",
                **_sized("discovery"), timeout_s=3600,
                tools=[*READ, "edit", "write", "web_search", "web_fetch"], produces={"handoff": "file"},
                self_check=True, after=[_handoff_sections(), _commit()], route=route_discovery, route_targets=["plan", "finalizer"],
                gate=Gate(check=discovery_check, judge=_judge("discovery", {"handoff": "required", "triage_note": "required",
                                                          "answers": "optional"}),
                          on_budget_spent="stop")),
            "plan": Step(
                prompt=text("prompts/plan.md"), summary="Design requirements and phases; state complexity",
                **_sized("plan"), tools=[*READ, "edit", "write"], timeout_s=1800,
                produces={"plan": "file", "complexity": Value(choices=["complex", "simple"])},
                after=[_commit()],
                gate=Gate(check=plan_check, judge=_judge("plan", ["plan", "triage_note"]),
                          back_targets=["discovery"])),
            # CDM-B1 to CDM-B7: the route after the plan is the engine's complexity switch. `single` goes to the code
            # step, `phases` (the safe arm) through the expand step first; the measures are the facts the plan check
            # records, the limits are read from `routing/code_mode.json`, and both arms meet at `code_join`.
            "code_mode": ComplexitySwitch(
                arms={"single": "code", "phases": "expand"},
                measures=[Measure(name, stock.fact("plan", name)) for name in (
                    "phases", "rows", "test_rows", "files", "commands", "reading_bytes", "heavy_phases")],
                joins_at="code_join", size="phases"),
            "expand": Step(
                prompt=text("prompts/expand.md"), summary="Write task rows and verification for a complex plan",
                **_sized("expand"), tools=[*READ, "edit", "write"], timeout_s=1800, produces={"phases": "file"},
                after=[_commit()],
                gate=Gate(check=expand_check, judge=_judge("expand", ["phases", "plan"]),
                          back_targets=["plan", "discovery"])),
            # PHC-B1 to PHC-B10: on the arm `phases` the map runs one item for each phase of the expanded plan, one after
            # another, each in a session of its own that the `after` script commits; the gate of the sequential map lists
            # the lines back to the expand and plan steps (MAP-B11, MAP-B17), one trip for each target and a person asked
            # when a budget is spent; the code step stays the join (PHC-B11 to PHC-B14).
            "phase": Map(
                items_from=("expand", "phases"), extract=phase_items, mode="sequential",
                step=Step(
                    prompt=text("prompts/phase.md"), summary="Build one phase of the plan, tests first, and commit it",
                    **_sized("phase"), tools=[*READ, "edit", "write", "shell"], commands=VERIFY, timeout_s=3600,
                    # FRM-B2 to FRM-B6: the file of a marked removal row goes before the commit and the gate
                    produces={"phase_note": Value(max_chars=1500)}, after=[_removal(), _commit()],
                    gate=Gate(check=phase_check, judge=_judge("phase", ["phases", "triage_note"]),
                              back_targets=["expand", "plan"], loop_budget=1, on_budget_spent="ask"))),
            "code": Step(
                prompt=text("prompts/code.md"), summary="Build the plan test first in one session",
                **_sized("code"), tools=[*READ, "edit", "write", "shell"], commands=VERIFY, timeout_s=5400,
                produces={"code_report": "file", "tests_passed": Value(choices=["yes", "no"])},
                # FRM-B2 to FRM-B6: the file of a marked removal row goes before the commit and the gate
                # RGN-B21: the due regenerations run and commit after the step's own commit, so the gate below
                # sees the regenerated tree; the unit `regeneration` judges that pass.
                after=[_removal(), _commit(),
                       Script(call=regenerate_before_gate, name="regeneration_pass", side_effects="workspace",
                              summary="Regenerate declared files that changed, before the gate")],
                self_check=True,
                # The limit is for the whole check, every verification command together. The engine's own
                # suite alone has taken more than 1,600 s, and the default of 1,800 s ended it while it ran.
                gate=Gate(check=code_check, check_timeout_s=3600,
                          # JPL-B4: one read-only session for each place the check marked for a reader, before the judge
                          readers=Readers(items_from=("triage", "triage_note"), instruction=READER_INSTRUCTION,
                                          extract=reader_items, max_items=MAX_ITEMS, timeout_s=300),
                          # A read of up to 50 source files (the reading budget of the check evidence) may not fit
                          # the engine's default judge time of 600 s, and a judge timeout escalates (JDG-B4).
                          judge=_judge("code", {"code_report": "required", "triage_note": "required",
                                                "plan": "optional", "adjustment": "optional"}, timeout_s=1800),
                          back_targets=["plan", "discovery", "triage"])),
            # RGN-B1 to RGN-B12: after the code step on both arms, before the join, a script unit with no session judges
            # the pass of the regenerations the repository declares in `tempergraph.regenerations.json` for the files
            # whose inputs the run changed; the pass ran after the code step's session and before its gate (the `after`
            # script of the step) and committed what the commands wrote; the unit's gate check turns the record into a
            # verdict, and a call with no pass to judge runs it (a retry).
            # RGF-B1 to RGF-B8: a failure goes back to the code step alone, on both arms, once; a second failure
            # pauses, and a failure of the environment pauses at once.
            "regeneration": Script(
                call=regenerate, name="regeneration", side_effects="workspace",
                summary="Regenerate declared files that changed", produces={"regeneration_report": "file"},
                gate=Gate(check=regeneration_check, on_fail="back", back_targets=["code"], loop_budget=1,
                          on_budget_spent="ask")),
            # IRV-B1, IRV-B2: both arms meet here; every run, the quick lane included, goes on to the review.
            "code_join": Route(select=route_code_join, targets=["independent_review", "finalizer"]),
            # IRV-B3 to IRV-B14: a reader that sees the change, the task's criteria and the repository and nothing of the
            # run's other outputs; the `before` script writes its inputs (the change, the criteria and, in the quick
            # lane, the scope), the `after` script builds the committed
            # findings document. RBV-B6: the unit keeps its check (form, session, commit) and a judge that grades what the
            # reader examined (`ts-rev-examined`); it lists no back target, so a failing check retries the reader. The
            # unit `review_verdict` after it holds the check-only gate that decides the blocking findings, names the step
            # and states a finding marked `cannot be met`: one trip back for each target (`loop_budget` 1); on a second
            # review its check names the step the first trip used, so the second blocking review pauses (`on_budget_spent`
            # ask). The review judge reads the thread's adjustment as the code judge does (VAL-B17); the verdict check
            # reads none (RBV-B11): a finding marked blocking counts whichever criterion its text names.
            "independent_review": Step(
                prompt=text("prompts/independent_review.md"),
                summary="Read the change as an independent reader; write findings",
                **_sized("independent_review"), tools=["read", "search", "list", "write"], timeout_s=1800,
                produces={"findings": "file"},
                before=[Script(call=review_before, name="review_before", side_effects="workspace",
                               summary="Write the change and the task's criteria for the reader")],
                after=[Script(call=review_after, name="review_after", side_effects="workspace",
                              summary="Build the committed findings document", produces={"findings": "file"}),
                       _commit()],
                gate=Gate(check=review_check,
                          judge=_judge("independent_review", {"findings": "required", "triage_note": "required",
                                                              "adjustment": "optional"}))),
            "review_verdict": Script(
                call=review_verdict, name="review_verdict", side_effects="none",
                summary="Decide blocking findings, the step back and the statement",
                gate=Gate(check=review_verdict_check, on_fail="back", back_targets=["plan", "code"], loop_budget=1)),
        },
        finalizer=finalize,
        finalizer_outcomes=["opened", "reused", "pushed", "skipped", "committed", "left"],
    )
