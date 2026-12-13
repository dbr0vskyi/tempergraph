temperspec's review, code and outcome judges are told when a criterion cannot be met as written and the review's reader can state it, and the package's pauses for a repeated block show it and say what a person sees (issue: #402; package slice `h2p1` of `h2a2`, split from `h2p`; related #322, #359)

Ready (2026-12-13), standard. PACKAGE (temperspec), `plugins/temperspec-tgraph`: it changes one workflow's briefs, review reader and specs, and asks nothing of the engine. The engine half `h2e` has landed (trunk `4b8ab2c96`): a repeated block on one criterion pauses once (`block_repeat`) and a judge's row may carry `cannot_be_met` (a pause, never a change; CNM-B1 to CNM-B7, RBP-B1 to RBP-B4, CRS-B1 to CRS-B3 in the engine specs). A changed task, an adjusted or left-out criterion and the new thread (`h2c`, then `h2p`) are not built, asked about or graded here. Where this request needs something the engine does not do, it stops and states the need in workflow-neutral terms (EWB-B6, EWB-B7).

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

## The owner's decisions (D42, 2026-12-05)

Owner's words: "Correct, we can change it by person or agent, but it should be out of scope of run itself, further run can only highlight that something is unreachable with reason. Human or orchestration outside should verify if it's true and adjust task". Reading, open to correction: a run only flags a criterion it cannot meet, with the fact, and pauses; nothing inside a run changes a criterion.

## Lasting rulings stand as built

`resume --ruling` (record `feedback-can-be-a-lasting-ruling`; RRN-B14, RRN-B15) stays exactly as built: this request neither changes it nor lets it stand in for an adjustment. Whether it may is the open owner question Q60, not settled, asked or built here.

Known to bear on it, read before the plan:

- Engine specs `criterion-cannot-be-met.spec.md`, `repeated-block-pause.spec.md`, `criteria-stay-as-stated.spec.md`; the engine record `a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it` and the accepted `overrides-never-change-what-verifies-the-work`: a gate's declared criteria change in the package, reviewed; nothing here changes what a gate declares or lets a statement change a grade.
- Package: `independent-review.spec.md` IRV-B8, IRV-B12 to IRV-B14, IRV-B24; `outcome-gate.spec.md` OGT-B13 (a fact no step can change pauses the gate); `regeneration-failures.spec.md` RGF-B7; `architectural-behaviours.spec.md` ABH-B5 (a criterion stands as the task states it until the owner decides); `judge-reading.spec.md`; `package-neutrality.spec.md`.

## Measured

Base: trunk `4b8ab2c96`, temperspec 0.9.0 (unreleased). Paths under `plugins/temperspec-tgraph/`.

- The engine shows every judge, in its answer format, the offer of `cannot_be_met` (CNM-B1). No brief in `judges/` (`independent_review.md` 3,150 bytes, `code.md` 9,663 bytes, the outcome judge's brief) says when to use it; a search of the package finds the word only in tests of the landing. `independent_review.md` tells the judge to report what the reader's findings document says and not to judge whether a blocking finding is right; the findings document has no mark for a reader's statement that a criterion cannot be met (none in `workflow/temperspec/review.py`), so such a finding is a blocking finding and sends the run back (IRV-B24, near line 193).
- Stopped by the operator at a repeated block: `f1b` (7 review visits, 38.52 USD), `m4b` (4, 40.13 USD); since then `q5` (44.88), `l2` at `loop_budget` (31.13), `o1c1` (20.32).
- The review's second blocking visit on its one criterion is now the repeat pause: three tests changed at the landing of `h2e` (`tests/test_independent_review.py` near line 1037, `tests/test_regeneration_run.py` near lines 249 and 425) from `kind == "budget"` to `escalation` with reason `block_repeat`. IRV-B13 and RGF-B7 do not say what the pause shows; the landing review noted that the pause comes before `on_budget_spent`, so a gate that declares `stop` (`blueprint.json`, `workflow/temperspec/__init__.py`, most units) now pauses (exit 3) at a second block on one criterion where it ended (exit 5), and no package spec says so.

## Acceptance criteria

1. The briefs of the review judge, the code judge and the outcome judge say when a criterion cannot be met as written: a fact no step can change (as OGT-B13 names for the outcome gate), not a defect a step could fix, not a place the judge did not open; and that a defect still a blocking finding. A fixture run through each of the three gates with a scripted judge that states `cannot_be_met` ends paused, shows the criterion, the fact and the question, sends the run to no step, and grades the criterion as the judge graded it; a scripted judge that grades a fixable defect UNMET with no statement sends the run back as on the base.
2. The review's reader can say, in its findings document, that a criterion cannot be met as written and give the fact, and the review gate then pauses with that statement and does not send the run back for it. A fixture run with a scripted reader and judge proves it, and proves that a defect the same reader marks blocking beside it still counts.
3. A person at the pause for a repeated block of the review, of the regeneration unit and of a gate that declares `stop` sees that it is a repeat, the criterion and what the visits cost; the package's specs (IRV-B13, RGF-B7 and the unit specs that declare `stop`) state what it shows and that a gate that declared `stop` now pauses at a second block on one criterion. Fixture runs prove each, and a first block is sent back as on the base.
4. Everything else is as on the base, proven by the existing tests unchanged, except the three the landing of `h2e` changed.

Existing tests change by one rule: only a test that pins the text or verdict a criterion replaces; each is listed in the report with its reason. The specs state the behaviour within their byte budgets; each new test carries the id it proves and drives a run through `run` and `resume` with a scripted judge, never a gate record written by hand, never a check function on a hand-built context. Briefs and checks name no spec, record or folder of a repository (`tests/test_package_neutrality.py`). Generated files (stamps, `authoring.json`, the diagram, the outcome revision) are renewed by the regeneration step or at merge; version numbers and note ids are assigned at merge; one note, with a human `line` of at most 25 words and a `group` already in use, is added to `plugins/temperspec-tgraph/changes/0.9.0.json`. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_independent_review.py tests/test_outcome_gate.py tests/test_outcome_pause_run.py tests/test_judge_reading.py tests/test_answers_in_briefs.py tests/test_regeneration_run.py tests/test_package_neutrality.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

- One short rule in the three briefs, as the outcome gate already states OGT-B13 for its check.
- A line of the findings document for the reader's statement, read by `review.py` and the review gate's check; the statement then reaches the judge's row.
- The specs say what the engine's pause shows, citing RBP-B1, and do not copy it.

## Out of scope

The engine (`h2e`, `h2c`); a changed task, a left-out criterion and the new thread (`h2p`); the review exercising public entry points (`h2b`); routing an outcome failure to the step that can change the fact (#197); what a ruling does (Q60).

Likely files: `judges/independent_review.md`, `judges/code.md`, the outcome judge's brief, `workflow/temperspec/review.py`, `checks.py`, `routing.py`, `independent-review.spec.md`, `outcome-gate.spec.md`, `regeneration-failures.spec.md`, tests, one note.

Must not run beside a request that edits the package's `checks.py`, `outcome.json`, the review's files or briefs, or the review judge's eval cases (`q5b`, `q6a`, `r3p`, `v1`, `e2a` when live), and not beside `h2p`.
