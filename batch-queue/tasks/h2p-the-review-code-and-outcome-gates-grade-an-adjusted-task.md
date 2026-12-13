The temperspec review, code and outcome gates grade the adjusted task of a continued thread, list a left-out criterion as not met, and the early steps of the new thread start from the earlier thread's hand-off and plan (issue: #402; package slice `h2p` of `h2a2`; related #322, #359)

Not ready: after `h2c` lands. `h2e` has landed (trunk `4b8ab2c96`); the part of the package that needs only `h2e` (the judges' use of the statement that a criterion cannot be met, the reader's statement, the repeat pause as the package shows it) was split out as the ready request `h2p1` and is not in this one. The criteria below are in draft: the run that takes this request measures them again against the continuation, the adjustment record and the left-out list as `h2c` leaves them. PACKAGE, `plugins/temperspec-tgraph`: its review, code and outcome gates, its triage, discovery and plan, and its hand-off and pull request text. The engine names no workflow, unit or criterion of a package; nothing of the engine is built here.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

## The owner's decisions (D42 and D43, 2026-12-05)

Owner's words: "Correct, we can change it by person or agent, but it should be out of scope of run itself, further run can only highlight that something is unreachable with reason. Human or orchestration outside should verify if it's true and adjust task".

D43 (owner: "Go with recommended"): after the task is adjusted outside the run, a NEW run starts from the adjusted request and the OLD run's branch; the old run ends with its task as written. "Left out of this run, listed as not met" is one form of adjusting, never shown or counted as met, counted per run. Known weaknesses: the cost of the new thread's early steps is not measured; the old thread's documents on the branch are not the new thread's own.

## Lasting rulings stand as built

`resume --ruling` (record `feedback-can-be-a-lasting-ruling`; RRN-B14, RRN-B15) stays exactly as built: this request neither changes it nor lets it stand in for an adjustment. Whether it may is the open owner question Q60, not settled, asked or built here.

Known to bear on it, read before the plan:

- `h2c` as landed (the continuation, the adjustment record, the left-out list in the outcome record, the count per run) and `h2p1` as landed (the briefs' rule on the statement). This request uses their fields and words as they are.
- `independent-review.spec.md` IRV-B12 to IRV-B14, IRV-B24; `outcome-gate.spec.md` OGT-B13; `architectural-behaviours.spec.md` ABH-B5 (a criterion stands as the task states it until the owner decides); `pull-request-description.spec.md`; `gate-criteria.spec.md`; `judge-reading.spec.md`; `package-neutrality.spec.md`, `side-by-side-runs.spec.md` (what a run may read); engine record `overrides-never-change-what-verifies-the-work` (accepted): nothing here changes what a gate declares.

## Measured

Not measured on the engine after `h2c`; to be measured at launch. On trunk `4b8ab2c96`:

- The review, code and outcome gates hold collective criteria ("each acceptance criterion of the task is achieved"). No gate of the package knows of an adjusted or left-out criterion; nothing in the package names the thread a task continues.
- The reader's and the judge's briefs say that a criterion not met is a blocking finding (IRV-B24, near line 193). Findings on criteria the owner had left out sent `l5` (criteria 3 and 4) and `l4` (criterion 3) back or to a pause; each was answered by hand with a ruling, and the ruling held at `l5`.
- Threads continued by hand under a new task id: `j2` to `j2b`, `l1` to `l1b` to `l1b2`, `q7` to `q7b`, `g2` to `g2b`, `j1a` to `j1a2`, `q5` to `q5a`. At `j2b` the earlier thread's plan, hand-off and triage documents were removed at landing by hand. The cost of the new thread's early steps when the work is mostly done is not measured.
- The tests of the stopped run `h2a` called check functions on a hand-built context and drove no run; this is why its defects F3 (the review's judge was not told) and F4 (the outcome verdict stayed `met`) were not seen.

## Acceptance criteria (draft)

1. The review's judge, the code gate's judge and the outcome gate's judge are told, from the engine's adjustment record, which criteria of the task were adjusted or left out and why. A blocking finding that says only that a left-out criterion is not met sends the run nowhere; a real defect whose text names that criterion still blocks. Proven by a run through each gate with a scripted judge, both cases.
2. The run that leaves a criterion out does not end `met`: the engine's verdict shows it, not prose alone. The hand-off, the pull request text and the outcome record list each left-out criterion with its reason as not met, never as met, and the package's report states how many were left out.
3. Triage, discovery and plan of a continued thread take the earlier thread's hand-off and plan as named inputs marked as the earlier thread's, and write documents of the new thread's own; a document of the earlier thread found on the branch with no such mark is never read as the new thread's. A fixture shows each. Nothing says how the steps use them or what that costs.
4. Everything else is as on the base, proven by the existing tests unchanged: a run with no adjustment gives the same gates, briefs, documents and verdict.

Existing tests change by one rule: only a test that pins the text or verdict a criterion replaces; each is listed in the report with its reason. Each new test carries the id it proves and drives a run through `run` and `resume` with a scripted judge: never a check function on a hand-built context, never a gate record written by hand. The package specs state the behaviour within their byte budgets; generated files (stamps, `authoring.json`, the diagram, the outcome revision) are renewed by the regeneration step or at merge; version numbers and note ids are assigned at merge, with one note with a human `line` of at most 25 words and a `group` already in use in `plugins/temperspec-tgraph/changes/0.9.0.json`.

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_independent_review.py tests/test_outcome_gate.py tests/test_outcome_pause_run.py tests/test_package_neutrality.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

- One rule in the judges' briefs: what an adjusted or left-out criterion of the task means for a gate's collective criterion; the checks write the evidence line; the verdict is capped by the engine, not by a judge's prose.
- The earlier thread's hand-off and plan given as inputs the engine marks by thread id.
- The pull request text and the stats read the left-out list as a field.

## Out of scope

The engine (`h2e`, `h2c`); the judges' use of the statement and the repeat pause (`h2p1`); the review exercising the public entry points (`h2b`); routing an outcome failure to the step that can change the fact (#197); what a ruling does (Q60).

Likely files: `workflow/temperspec/checks.py`, `review.py`, `routing.py`, `summary.py`, `judges/independent_review.md`, `judges/code.md`, `outcome.json`, `independent-review.spec.md`, `outcome-gate.spec.md`, `pull-request-description.spec.md`, `triage.spec.md`; tests; one note.

Must not run beside a request that edits the package's `checks.py`, `outcome.json`, the review's files or briefs, or the review judge's eval cases (`q5b`, `q6a`, `r3p`, `v1`, `e2a` when live), and not beside `h2p1`.
