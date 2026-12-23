A verification command whose runner did not start pauses the run at once instead of retrying, and the plan's trace check and proof-table checks skip a criterion that the thread's adjustment leaves out (follow-ups of `n4` and `h2pb`; #416)

Ready (2026-12-15), light. PACKAGE (temperspec), `plugins/temperspec-tgraph`: it changes one workflow's own checks and specs and asks nothing of the engine. Where this request needs something the engine does not do, it stops and states the need in workflow-neutral terms.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-15, operator): the owner decided the direction of this request on 2026-12-15 (queue documents, the decisions of that day). Where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run; inside the run the report says, by reading the base code, why each new test would fail there, and a missing base run is not a blocker for any gate.

Operator's decision under the owner's delegation (2026-12-15): (a) "verified nothing" pauses at once when the runner did not start, because a retry cannot install it, and still retries when the runner started and ran no test; (b) the plan's trace check and proof-table check skip a criterion that the thread's adjustment leaves out.

Known to bear on it, read before the plan:

- `code.spec.md`: `ts-code-empty`, `ts-code-verify`; `outcome-gate.spec.md`: OGT-B16 (the outcome gate judges the same way). Engine: CHK-B14 (an environmental result escalates with no retry and no judge), BUD-B11. The landing of `n4` (verified nothing is a plain retry; its own review names the cost of two useless retries).
- `continued-thread.spec.md`: CTD-B1 (a label names a criterion by its number), CTD-B4, CTD-B5 (a criterion left out is not a failure of the thread); `plan.spec.md` (`ts-plan-trace`), `expand.spec.md` (`ts-exp-tests`). The landing of `h2pb` states the gap: the mechanical plan checks are not told about a left-out criterion, so a plan must carry a requirement row and a proof row for a criterion nobody builds.
- Accepted record `a-failing-command-the-change-did-not-cause-is-environmental` and the `p5` record that supersedes it: this request does not change either; it only changes what happens when the runner did not start.

## Measured

Base: trunk `238876cc1`. Lines are of `workflow/temperspec/checks.py`.

- `_compared` (near line 2998): "verified nothing" is a plain failing finding (`FIX_EMPTY`, near line 2928), so the code step retries and the gate pauses only when its retries are spent. `RAN_NOTHING` (near line 2937) mixes two kinds: the runner never started (an interpreter line "No module named ...", a program missing) and the runner started and ran no test (nothing collected, usage line, collection error).
- `ts-plan-trace` (near line 2397 to 2407): fails "acceptance criterion n is named by no requirement" and, in a simple plan, a missing proof row, for every criterion of the triage note. `ts-exp-tests` (near line 2473): the same proof rows for an expanded plan. `continued.entries(ctx)`, `continued.criterion_number(label, known)` and `continued.listing` (the criteria without those left out) already exist (`workflow/temperspec/continued.py`).
- `continued-thread.spec.md` is 13,690 bytes, `plan.spec.md` 2,400, `expand.spec.md` 2,050, `code.spec.md` 11,970 (30,720 allowed).

## Acceptance criteria

1. When a verification command fails the same at the gate and the base and its output shows the runner did not start (the interpreter names a module it cannot find, or the program is not on the machine), the code check returns an environmental result: the gate pauses at once with no retry and no judge, the evidence says the runner did not start and what to repair, and the outcome gate does the same. When the runner started and ran no test (nothing collected, usage, collection error) the step retries as today. Proven by real fixture runs of the package with stand-in commands: one whose runner is missing pauses on the first attempt (retry count 0), one that starts and collects nothing retries. Must-fail: on trunk the first retries.
2. The plan's trace check (`ts-plan-trace`) and the expand step's proof-table check (`ts-exp-tests`) skip a criterion that the thread's adjustment leaves out: no requirement row and no proof row is demanded for it, a row for it is not a failure, and the evidence names the skipped criterion and that the adjustment left it out. A label that names no criterion of the triage note skips nothing, and a thread that continues none is checked as today. Proven through real runs of the plan and expand checks on a continued thread whose adjustment leaves out criterion 3: the plan passes without a row for 3 and fails without a row for 2. Must-fail: on trunk the plan without a row for 3 fails.

Everything else is as on the base: every other criterion of both checks, `ts-code-empty`'s retry, a changed criterion (CTD-B7), the prompts of a thread that continues none (CTD-B3).

Existing tests change by one rule: only one that pins "verified nothing" retrying for a missing runner, or a plan check failing for a left-out criterion, may change; each is listed with its reason. Each new test drives a real fixture run (the package's `start` or its checks on a fixture thread), never a function on a hand-built context, and the report says why it fails on the base. No fixture names a framework, command or folder of a repository.

Specs stay within 30,720 bytes (`wc -c`); new behaviour goes to the spec that owns it or one of its own. Generated files are renewed by the regeneration step or at merge. One change note (`line` at most 25 words, `group` `Plans`) goes in `plugins/temperspec-tgraph/changes/0.9.1.json` (`0.9.0.json` is released and never edited). No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_runner_not_started_run.py tests/test_runner_not_started.py tests/test_continued_thread.py tests/test_plan_rows.py tests/test_gate_criteria.py tests/test_package_neutrality.py` (add each test file the run creates) and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

- Split `RAN_NOTHING` into a "runner did not start" part and a "ran no test" part; the first part returns `_Environmental` with no record for the once-per-run answer. Both plan checks read the left-out numbers through `continued.listing`.

## Out of scope

- Comparing failing tests with the base (request `p5`); the engine's reuse of a failed result after the environment is repaired; the review gate's judges.

Likely files: `workflow/temperspec/checks.py`, `continued.py`, `docs/specs/code.spec.md`, `continued-thread.spec.md`, `plan.spec.md`, `expand.spec.md`, tests, one change note.

Must not run beside a request that edits the package's `workflow/temperspec/checks.py` or `outcome.json` (`p5` included: run `p6` after `p5` lands).
