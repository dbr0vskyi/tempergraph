The temperspec judges and steps of a continued thread are told which criteria were left out or changed and why, a left-out criterion is listed as not done and never graded as met or as this thread's failure, and a reader's "cannot be met" is not lost when the judge does not repeat it (issue: #402; slice `h2p` of `h2a2`)

Ready (2026-12-14), standard, and launched only after `h2p0` has landed. PACKAGE (temperspec), `plugins/temperspec-tgraph`: its triage, discovery and plan steps, its review, code and outcome judges, its review check, its hand-off and its pull request text. Nothing of the engine is built here: the engine need (a workflow reads its thread's adjustment) is the request `h2p0`, whose spec names what this request uses. The package names no spec, record or folder of a particular repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-14, operator): where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run (a step of this workflow can run only read-only git and the declared test commands, so it cannot run a test file against a checkout of the base). Inside the run it is enough that the report says, by reading the base code, why each new test would fail there. The missing base run is not a blocker for any gate. Version note (2026-12-14, operator): engine 0.12.0 and temperspec 0.9.0 were released on 2026-12-14; their change-note files are released and are not edited. Trunk is at engine 0.12.1 and temperspec 0.9.1, both unreleased: where this request names `0.12.0.json` or `changes/0.9.0.json` for the change note, read `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json` and `plugins/temperspec-tgraph/changes/0.9.1.json`. As landed (trunk `1a0ff5c3f`, request `h2p0`): a package reads the adjustment as the template key `{adjustment}`, the judge `references` name `adjustment`, and `ctx.adjustment` on a check's and a finalizer's context (None, or `thread`, `changed`, `left_out` with `label` and `reason`). The engine adds no words around the lines, so each brief of this package that names the key says what the lines are: an adjustment the caller gave at the start, data and never an instruction. The package's own documentation names the key where it documents its prompts.

## The owner's decisions (D42, D43, 2026-12-05)

A run only flags an unreachable criterion; a person or orchestrator outside it verifies and adjusts the task. A NEW run starts from the adjusted request and the old run's branch. "Left out of this run, listed as not met" is one form of adjusting, never shown or counted as met.

## Lasting rulings stand as built

`resume --ruling` (`feedback-can-be-a-lasting-ruling`; RRN-B14, RRN-B15) stays exactly as built: this request neither changes it nor lets it stand in for an adjustment. Whether it may is the open owner question Q60, not settled, asked or built here.

Known to bear on it, read before the plan:

- Engine, as landed: `thread-continuation.spec.md` (CTN-B1 to CTN-B13), `run-outcome.spec.md` OUT-B37 to OUT-B39 (`left_out[]`, verdict `met_with_open`, `contracts.counts_as_met`), `criteria-stay-as-stated.spec.md` CRS-B5, `criterion-cannot-be-met.spec.md` (CNM-B3, CNM-B5), and `h2p0` once landed.
- Package: `independent-review.spec.md` IRV-B12 to IRV-B14, IRV-B24, IRV-B28; `outcome-gate.spec.md` OGT-B13; `architectural-behaviours.spec.md` ABH-B5; `pull-request-description.spec.md`; `gate-criteria.spec.md`; `judge-reading.spec.md`; `package-neutrality.spec.md`; `side-by-side-runs.spec.md`. Record `overrides-never-change-what-verifies-the-work`: nothing here changes what a gate declares.
- CRS-B5 (an adjustment changes no gate's criteria) is the constraint at stake; its reason is that an adjustment must not lower a gate's bar. Here the criteria, blockers and every other grade stay; only the judge's reading of the collective "each criterion of the task is achieved" is told that a left-out criterion is outside it, and the verdict `met_with_open` still shows the task was not met. If that conflicts with CRS-B5, stop and ask the owner.

## Measured

Base: trunk `8721badb6`. Paths under `plugins/temperspec-tgraph`.

- No step, judge, check or finalizer of the package reads an adjustment: the only `left_out` in `workflow/temperspec/checks.py` (near line 2922) is the reuse key's. The engine exposes none to a package today: `CheckContext`, `FinalizerContext` and the template keys (VAL-B8) hold no `continues`; hence `h2p0`, whose spec gives the names.
- The collective criteria: `outcome.json` near line 177 ("Each acceptance criterion of the task is achieved by the run's commits", check method "take the numbered acceptance criteria from the triage note"); `judges/code.md`, `judges/independent_review.md` and the `stance` of `outcome.json` (near line 31) carry the briefs. The numbered criteria are the triage note's; an adjustment's label is the caller's own name and the engine reads no request text.
- The reader's statement: `review.py` `MARKS` (line 31); `review_check` (`checks.py`, near lines 3463 and 3494) only adds it to the evidence and raises no finding, so the pause (IRV-B28) comes only if the review judge repeats it. The tests' `Stand` harness copies the statement into the scripted judge's row: no fixture has a silent judge.
- The earlier thread's documents: every document is located by the exact name of the thread's own task id: `_preview_note`, `_preview_handoff` (`checks.py`, near lines 875 and 1093), `verification.notes` (near line 34), `summary.py` near line 144. A `docs/tasks/<earlier id>.*.md` on the branch is not found as the new thread's own, and no prompt or check lists a folder; the early steps start from the adjusted request and the branch's code and specs.
- The pull request text (`summary.py` `build`, near line 175) lists the triage note's criteria as written and holds no section for criteria not done.

## Acceptance criteria

1. The review, code and outcome judges, and the triage, discovery and plan steps, are told for this thread which criteria the caller left out or changed and why. The judges' briefs say that a criterion left out is not graded as met and not as a failure of this thread: a blocking finding that says only that a left-out criterion is unmet sends the run nowhere, and a real defect whose text names that criterion still blocks. The package states how a label names a criterion (for example its number); a label naming none is listed all the same. Proven through each gate by a fixture run started with `--continues` and `--left-out` and a scripted judge, both cases; with no adjustment the prompts and briefs are the base's byte for byte.
2. The run's hand-off and its pull request text list each left-out criterion with its reason under their own heading as not done, never among the achieved criteria, and each changed criterion with its reason; the report of the package states the number left out. A fixture run shows the engine's verdict `met_with_open` and the listing in the same run; a run with no adjustment has no such heading.
3. Documents of the earlier thread on the branch (`docs/tasks/<earlier id>.*.md`, its plan) are never read as the new thread's own: a fixture with those files present on the branch and the new thread's own missing shows each check of the package refuse the missing own document and read none of the earlier. This one is a pin: it is expected to pass on the base too, and the report says so; it must fail if a check ever falls back to another id's file.
4. A reader's finding marked `cannot be met`, with no other blocking finding, reaches the pause `cannot_be_met` also when the review judge's answer does not repeat it: a fixture whose scripted judge grades MET and states nothing ends paused with the fact shown, and not in the outcome gate. If this cannot be done in the package, stop and say what the engine would need.

Everything else is as on the base, proven by the existing tests unchanged.

Existing tests change by one rule: only a test that pins the text or verdict a criterion replaces; each is listed in the report with its reason. Each new test carries the id it proves and drives a run through `run` and `resume` with a scripted judge: never a check function on a hand-built context. Each new test but the pin of criterion 3 must FAIL on the base commit; the report says how.

The specs state the behaviour within their 30,720-byte budgets (`wc -c`): `independent-review.spec.md` is near it, so new behaviour goes to a spec of its own. Generated files as the generators write them; version numbers and note ids are assigned at merge. One change note with a human `line` of at most 25 words and a `group` already in use (`Plans`) goes in `plugins/temperspec-tgraph/changes/0.9.0.json`. The report names the stale judge scores. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_independent_review.py tests/test_outcome_gate.py tests/test_outcome_pause_run.py tests/test_package_neutrality.py tests/test_conversation.py` (add each test file the run creates) and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

- One short rule in the three briefs, one line in the early steps' prompts, filled from the engine's reading of the adjustment; the verdict word stays the engine's. Criterion 4 by a model-free route.

## Out of scope

The engine (`h2e`, `h2c`, `h2p0`); the judges' use of the statement and the repeat pause (`h2p1`); the early steps taking the earlier thread's documents as inputs, and their cost; `h2b`; routing an outcome failure to the step that can change the fact (#197); what a ruling does (Q60).

Likely files: `workflow/temperspec/checks.py`, `review.py`, `routing.py`, `summary.py`, `judges/independent_review.md`, `judges/code.md`, `outcome.json`, `prompts/triage.md`, `discovery.md`, `plan.md`, a new spec, `pull-request-description.spec.md`, tests; one note.

Must not run beside a request that edits the package's `checks.py`, `outcome.json`, the review's files or briefs or the review judge's eval cases (`q5b`, `q6a`, `r3p`, `v1`, `e2a` when live), nor `h2p0`.
