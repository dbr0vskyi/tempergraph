# Triage: st2

## Task

Source: `batch-queue/tasks/st2-a-step-case-gives-the-step-what-a-run-gives-it-can-expect-a-stop-and-one-units-cases-run-alone.md` (engine, `plugins/tempergraph`). A step case hands the step the files of earlier units as a run does, can say the right result is a stop, can assert on what the step said, one unit's cases run alone, and a unit with no judge is graded by code.

The task's constraints, which bind later steps: no workflow, unit or criterion of a package is named in engine source or tests, and fixtures are made by the tests. One change note of kind `added` goes in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` with the next free id read at the run's base, written for a user (a step case can now hand a step the files earlier steps wrote and can expect a stop, and one step's cases can be run alone), its `line` within 25 words and 200 characters. Verify with the repository's declared commands for the engine (`tempergraph.commands.json`) and `python .github/check-versions.py --base origin/main --head HEAD`. The fails-on-the-base proof is made at the landing review, so no step runs a test at the base. No whole-suite measurement is asked beyond the declared commands. The proposed design is not binding: one script unit per named earlier unit that publishes the named files (as a mapped case's source unit does), the expected end as a field beside `expect`, the unit filter in the reader of step cases. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record.

## Acceptance criteria

1. A file of an earlier unit is an artifact in the trial. A step case can name, for a file in its `workspace/`, the earlier unit and the artifact key it stands for; in the trial the step's prompt, its check and its judge read it exactly as they read that artifact in a run. A value that is no file stays a value as today, and every existing case keeps running unchanged. The spec says the form, what happens when the named unit or key does not exist in the workflow (the case is listed invalid with a reason, before any spend), and that a mapped step's case uses the same form for files other than its list.
2. Proof on a generic fixture: a workflow whose second unit's check reads the first unit's artifact file passes a step trial of the second unit when the case supplies the file, and at the base's behaviour fails it; the trial's record names the artifacts it was given.
3. A case can expect a stop. A case can say, by a closed word, that the right end of the step is to stop and ask or to send the work back to a named earlier unit; the trial then offers the step the same ways back its unit has in the workflow; it is graded `passed` when the step ended that way and its assertions hold, `failed` when the step went on or ended another way, and it is counted in the rates like any trial that reached its end (EVS-B31 restated for it). The spec lists the closed words and what the step is told (nothing more than in a run).
4. An assertion can read what the step said. Assertions may read a value the step returned by its key, and a file whose path holds the trial's task id through a stated placeholder; both are code-graded and hold no model call.
5. One unit's cases run alone. `evals run <workflow> --kind step --unit <name>` runs only that unit's cases, composes with `--role` and `--trials`, and refuses an unknown unit with exit 2 naming the units that have cases; the suite's record says which unit was selected so that a partial run is not read as the whole suite.
6. A unit with no judge is graded by code (EVS-B32 built as specified), with a test for each of its scenarios.
7. Nothing else about grading changes: the grader order, the rule that an unaccepted judge defers to a person, the figures and the cap behave as before; a test shows an existing judged step case giving the same result record as at the base except for the new fields.
8. Tests, generic and model-free, each failing at the base, with stand-in executors: the fixture of criterion 2; an invalid artifact name (listed invalid, no spend); an expected stop met, an expected stop where the step goes on, an unexpected stop in a case that expects none; a value assertion and a task-id path assertion; the unit filter with a known and an unknown unit; the no-judge unit's two scenarios; the unchanged existing case. No test starts a live model session or pins a fixed change note id.
9. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are defined once; `eval-suites.spec.md` is at 26,918 of 30,720 bytes: stay within the limit or move the step-case behaviours to a spec of their own.

## Intent

- Goal: the steps of a workflow that read earlier units' files, or whose right result is a stop (often the most expensive ones), can be measured on step cases, one step at a time.
- In scope: naming a workspace file as an earlier unit's artifact; an expected stop or send-back and its grading; assertions on returned values and on paths holding the task id; `--unit` for `evals run --kind step` and its record; building EVS-B32; the specs and the change note.
- Out of scope: putting the five waiting cases back into a shipped package; trials of proposals on step cases (`step-level-trials.spec.md`, `step-trial-evidence.spec.md`); a writing concurrent map; any workflow package; judge calibration; drafting a step case in the new form from a thread (`evals draft --step`, `evals add --step`).
- Assumptions:
  - A1: the new assertion readings are for a step case's `expect`, not for a workflow case's `end_state`. If wrong: EVS-B12 and the workflow trial change too.
  - A2: a non-file value an earlier unit returned stays a start value of the trial, as today, and is not made a value of a named earlier unit. If wrong: a check that reads an earlier unit's value still gets nothing in a step trial and a further form is needed.
  - A3: a case that names no artifact and expects no stop is run as today, with no back targets and no fallback. If wrong: EVS-B30 changes for every case and existing results change.
  - A4: how a trial of a proposal grades a case that expects a stop is left to the step-level trial specs as they are. If wrong: `step-level-trials.spec.md` needs a rule in this run.

## Existing documents

- `plugins/tempergraph/docs/specs/eval-suites.spec.md`: step cases and trials (EVS-B10, B30, B31, B32, B33), assertions (EVS-B11), grader order (EVS-B16, B4), figures (EVS-B17), verbs (EVS-B18), rows and cap (EVS-B14); says nothing of artifacts by unit, expected stops, value assertions or a unit filter
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: architectural; the engine holds no identifier a package declares
- `plugins/tempergraph/docs/specs/step-level-trials.spec.md`: trials of proposals on step cases; counts a paused trial against its arm (STT-B4)
- `plugins/tempergraph/docs/specs/trial-case-intake-and-review.spec.md`: review of a case and drafting a step case from a thread (TCR-B3, B6, B7)
- `plugins/tempergraph/docs/specs/gate-and-human.spec.md`: pause kinds and send-backs by a check (HUM-B7, B8, B15, B18)
- `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md`: an upstream claim is judged on its own (JDG-B9)
- `plugins/tempergraph/docs/specs/check-chosen-back-target.spec.md`: the back target a check names (CBT-B1)
- `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md`: causes that escalate at once (BUD-B11), infrastructure failure (BUD-B8)
- `plugins/tempergraph/docs/specs/step-values-and-template-keys.spec.md`: how values and artifact paths render by key (VAL-B8, B9)
- `plugins/tempergraph/docs/adr/eval-graders-in-a-fixed-order-of-trust.adr.md`: code, then an accepted judge, then a person; no criterion contradicts it
- `plugins/tempergraph/docs/adr/step-level-trials-run-beside-whole-run-trials-with-a-stated-strength.adr.md`: trials of proposals on step cases; no criterion contradicts it

## Architectural behaviours

- EWB-B1: meets. Units, artifact keys and back targets are read from the workflow's declarations.
- EWB-B2: meets. The task forbids naming a package's workflow, unit or criterion in engine source or tests.
- EWB-B6: meets. Each addition is a general form any package's case can use.

## Uncertainties

- U1 failures: how is a step that stops in a case that expects no stop graded (today `paused`, counted in no rate, EVS-B31)? Shapes the restated EVS-B31. Route: owner
- U2 terms: which endings count as "stop and ask" and as "send the work back": the gate's decision, or the step's own last line (`BLOCKED:`, `UPSTREAM`), and do pauses of other causes count? Shapes the expected-stop behaviours. Route: owner
- U3 side effects: when the send-back rests on a judge that is not `accepted` (it rules on an upstream claim), is the trial graded by code as criterion 3 says, or does criterion 7's deferral to a person apply? Shapes the grader order for expected stops. Route: owner
- U4 data: which forms may an assertion on a returned value take? Shapes the assertion behaviour. Route: owner
- U5 scope: what does `--unit` do with `--kind check`, `judge` or `workflow`? Shapes the verb behaviour. Route: owner
- U6 names: which closed words name the two expected ends? Shapes the case form the spec states; follow the words the engine already uses for these ends. Route: code
- U7 data: is a case invalid, before spend, when the named key is a value and no file, the named unit is the step itself or a later one, or the named file is not in `workspace/`? Shapes the invalid-case rules; criterion 1 names only an unknown unit or key. Route: code
- U8 data: how does a case name the artifact of a mapped earlier unit, which a run holds once per item? Shapes the form. Route: code
- U9 failures: is a case invalid when it expects a send-back to a unit that is not a back target of its unit, or whose unit has no way to make that send-back (no judge and no `on_fail: back`)? Shapes the invalid-case rules. Route: code
- U10 existing behaviour: how does a mapped step's one-item trial end when its item stops or sends back, and can such a case expect it? Shapes the expected-stop behaviours for mapped steps. Route: code
- U11 failures: in a case that expects a stop, which ends stay uncounted (refused, infrastructure failure) and which are `failed` (a spent budget)? Shapes the restated EVS-B31. Route: docs
- U12 life cycle: where is the selected unit recorded (the suite document, each result row, `evals report`), given that the report groups latest runs by unit? Shapes criterion 5's behaviour. Route: code
- U13 names: the case fields for artifacts and the expected end, the task-id placeholder, and the new members of a result row. Detail of the form. Route: plan
- U14 failures: with `--unit`, does a unit whose cases are all invalid count as having cases, and are other units' invalid cases listed? Detail of the refusal and the listing. Route: plan
- U15 limits: do the step-case behaviours move to a spec of their own to keep `eval-suites.spec.md` within 30,720 bytes? Detail of the documents, ids kept either way. Route: plan

## Gaps

- G1 spec update: a case names a workspace file as the artifact of an earlier unit, read by prompt, check and judge as in a run, mapped step included. Owner: `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B10, B30 pass values only; B33 covers a map's list alone). Searched it for "artifact": only check fixtures and the map's list. Findable
- G2 spec update: a case naming an unknown unit or artifact key is listed invalid before spend. Owner: `eval-suites.spec.md` (EVS-B10 lists invalid cases for items only). Searched for "invalid": no artifact rule. Findable
- G3 spec gap: a step trial's result row names the artifacts it was given. Owner: `eval-suites.spec.md` (EVS-B14 lists what rows hold). Searched for "given", "artifact": nothing. Findable
- G4 spec gap: a case expects a stop or a send-back; its grading and counting. Owner: `eval-suites.spec.md` (EVS-B16, B30, B31). Searched for "expect a stop", "send", "blocked": nothing. Findable
- G5 spec update: the ways back a trial offers; EVS-B30 removes back targets and fallback from every trial. Owner: `eval-suites.spec.md`. Findable
- G6 spec update: assertions on a returned value and on a path holding the task id. Owner: `eval-suites.spec.md` (EVS-B11). Searched for "value", "placeholder", "task id": no assertion form. Findable
- G7 spec update: `evals run --kind step --unit`, its refusal and composition. Owner: `eval-suites.spec.md` (EVS-B18). Searched for "--unit": nothing. Findable
- G8 spec gap: the suite's record says which unit was selected. Owner: `eval-suites.spec.md`. Searched for "selected", "partial": only the cap's `partial`. Findable
- G9 spec update: a unit with no judge is graded by code; the step-case reader of `plugins/tempergraph/engine/src/tempergraph/improve/suites.py` still lists such a case invalid, so only the code lags. Covered by EVS-B32 and EVS-AC15
- G10 existing behaviour: `evals run` exits 1 when a regression trial is `failed` or `invalid`, and a case listed invalid does not change the exit code (`plugins/tempergraph/engine/src/tempergraph/cli/improve.py`). Owner: `eval-suites.spec.md` (EVS-B18). Searched it for "exit 1": nothing. Findable
- G11 existing behaviour: an assertion whose path leaves the workspace, or whose form is unknown, fails (`assertion_failures` in `improve/suites.py`). Owner: `eval-suites.spec.md` (EVS-B11). Searched it for "outside", "unknown": nothing. Findable

## Owner decisions

- U1: A step case that expects no stop, and the step stops: how is the trial recorded?
  - Options: a) `paused`, counted in no rate, as today; b) `failed` and counted in the rates
  - Default: a
  - If wrong: a step that stops when it should not is left out of the pass rates, so they read higher than they are
- U2: Which endings meet an expected stop?
  - Options: a) "stop and ask" is met by the step saying it is blocked, "send back" by the gate deciding to send the work to the named unit (a confirmed claim or a check's send-back); b) both are met by the step's own last line, confirmed or not; c) "stop and ask" is met by any pause that is not a spent budget, "send back" as in a)
  - Default: a
  - If wrong: cases are graded `failed` or `passed` for ends the author meant the other way, and the words are redefined
- U3: An expected send-back that was decided by a judge that is not accepted: who grades the trial?
  - Options: a) code, `passed` or `failed` by how the step ended and the assertions, as criterion 3 says; b) `needs_person` until the judge is accepted
  - Default: a
  - If wrong: a pass rests on an unmeasured judge's ruling on the claim
- U4: Which assertions may read a value the step returned?
  - Options: a) it exists, it is absent, it matches a pattern; b) those and an exact equality
  - Default: a
  - If wrong: an author writes an anchored pattern for equality until the form is added
- U5: What does `--unit` do on a suite kind other than `step`?
  - Options: a) refused with exit 2; b) filters `check` and `judge` suites by unit too
  - Default: a
  - If wrong: a person cannot run one unit's check or judge suite alone until it is added

## Route

- Deliver: code
- Route: discovery
