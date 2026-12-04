temperspec: a change whose tests never go through the path a user runs does not pass the code gate; each criterion names a test through a public entry point, and a test on a record the system never writes is flagged to the retry (issue: #418)

Ready (2026-12-04). Operator's order under the owner's hand-change rule of 2026-12-04, the owner may overrule (`OWNER-QUESTIONS.md`, Q30): slot 1, after `h2a`. Area: the package `plugins/temperspec-tgraph`; an engine change only if discovery shows a check lacks a fact it needs, and then stated for any workflow with an engine fixture.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint.

## Measured

`HAND-CHANGES.md`, 89 hand changes of 2026-12-01 to 2026-12-04: 16 rows are a defect that every gate of the run passed because the run's tests bypassed the real path; the second largest group. Each was found by the landing review. The five clearest, by the commit that fixed them on `dbr0vskyi/trunk`:

| Commit | Run | What the run's tests did | What the real path did |
|---|---|---|---|
| `adc0aef0` | `i304` (#304) | wrote the evidence file by hand | the writer (`write_prompt`) clipped the prompt to 32,000 characters on one line, so the view never held it whole |
| `171022b2` | `frule` (#372) | built the gate record by hand and wrote fields onto a finding | a spent loop budget records the verdict BACK with the token ESCALATE; the block before it was filed |
| `87c8cdeb` | `i189c` (#189) | replaced the process start with a counting stand-in and wrote the killed row by hand | a real script killed at the check's limit, left by the next preview, started once by the gate: never run |
| `ff9e74da` | `i134` (#134) | handed the changed paths to the function | in a preview the state holds no hand-off, so the listed documents were never read |
| `707400ef` | `i325` (#325) | used invented pointer lines that end with the path | the lines threads `d1` and `d2` had written are sentences with a link; the landed check failed both |

The other 11: `8bfa395b`, `93b76e12`, `9d8525d6`, `8e00bebd`, `fdb37c77`, `88504c87`, `d0c8ab2e`, `d4f81d3b`, `2f297bb5` (a size limit never tried on recorded values), and three seen only when a live check ran (`d65ac429`, `4f30dce0`, `b40d1324`; #348).

Today: `ts-code-proof` asks that a criterion is carried by a test that is not skipped; `ts-code-tests` (the code judge) asks that the test asserts what the criterion states and would fail if the result were absent (`judges/code.md`, "Tests"). Neither asks where the test enters. The pull request template has the line "No test hand-writes a record in a shape the system never emits"; no gate reads it. The independent reader has no shell and its brief does not ask for the writer of a fixture (#206, item 4, not built).

## Acceptance criteria

1. For each acceptance criterion the run's change names one test that enters through a public entry point, or states in one sentence why none exists. A public entry point is what a user or a caller of the system runs: a CLI verb, a start or a resume of a run, the loop child, a package's real check reached through a run. A criterion with neither a named test nor a reason does not pass the code gate.
2. A test that the change adds or edits and that writes a record, a state or a finding in a shape the system never emits (a field no producer writes, a record no producer writes in that form), or that replaces the function its criterion is about, is flagged with the test, and the record, field or function named.
3. The flag and the naming of criterion 1 are decided from the change itself: the test files and the code they call. What the step reported about its tests is a claim and decides nothing.
4. A flag reaches the retry of the code step as a finding the session can act on: the test, what it bypasses, and the entry point that would reach the same code. A flag on a test that is the only proof of a criterion blocks; any other flag is shown and does not block.
5. Held as recorded cases: the tests of the five commits above as they were before their fixes are flagged, and the tests those commits added are not.

The specs state the behaviour within their byte budgets, each new test carries the id it proves, and the package suite and `ruff check` pass. The tests of this request go through the package's own check and gate in a stand-in run, not through a call of the new function alone.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_temperspec.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`. If the engine changes: `cd plugins/tempergraph/engine && python -m pytest` on each test file the run creates or edits, `ruff check src tests` and `mypy` in that folder.

## Proposed design (not binding)

Checked: `code.spec.md` (`ts-code-proof`, `ts-code-tests`, `ts-code-order`), `independent-review.spec.md` (IRV-B3, IRV-B8, IRV-B20), `session-record-checks.spec.md`, `plan-rows.spec.md`, `judges/code.md`, `prompts/independent_review.md`, `.github/pull_request_template.md`; engine `check-contract-and-command-runs.spec.md`, `engine-workflow-boundary.spec.md` (EWB-B6, EWB-B7); decision records `review-independence-is-held-by-inputs-and-the-session-record`, `the-engine-names-no-workflow`. No accepted record was found that this request conflicts with. Discovery may choose otherwise and says why.

What a program can decide, and what it cannot (the owner asks for a robust rule, not a narrow one):

- A program can decide: that a criterion id has a test (today); that the code report or the plan names an entry-point test per criterion or a reason (a form check); that a test file the change touches replaces a name of the module the change edits (`monkeypatch.setattr`, `mock.patch` on a changed symbol); that a test writes a file of a known record kind (a `.jsonl` or `.json` under a run-state path) with a literal and never calls the producing module. These are leads with a low false-negative rate on the five cases and a real false-positive rate: a stand-in for a paid model call, a clock or a network host is right, and a recorded fixture reduced from a real run (`8bfa395b`) is right.
- A program cannot decide: whether a hand-written shape is one the system emits (that needs the producer's code read against the literal); whether a replaced function is the thing under test or its surroundings; whether an invented input stands where a real one exists (`707400ef`); whether the stated reason for "no entry-point test" holds. These are a judge's, with the evidence it must cite: the producer's file and the field, or the entry point it found.
- So: the check lists leads (test, pattern, the changed symbol or record kind) and fails only the form of criterion 1; the code judge gets the leads and one criterion, the template's line made gradable ("for each lead and each criterion's named test: open the code that writes what the test reads; a shape with no writer, or a replaced function the criterion is about, is the defect"); the independent reader's brief gets the same question (#206 item 4), since it reads the change with no knowledge of the run.
- The template's line stays as the person's check and names the gate's criterion id.
- The five cases are kept as fixtures reduced to the test and the producer, with every id generic.

## Out of scope

A live check run by a run (#348); a test that counts only once it has caught a planted bug (#344); enforcing the reader's blindness (#206 items 1, 2); the landing review on the whole path (`h2b`).

Likely files: `workflow/temperspec/checks.py`, `judges/code.md`, `prompts/code.md`, `prompts/independent_review.md`, `docs/specs/code.spec.md`, `docs/specs/independent-review.spec.md`, `outcome.json`, `.github/pull_request_template.md`, tests; the version files and one change note.

Must not run beside: a request that edits the package's `workflow/temperspec/checks.py` (`i287`, `i307b`, `i134j`, `r1-discovery`, `r3-suite-reuse`, `i83b`, `i83c`, `i203b`, `m2`, `r2`, `r4`, `r5`, `r6`), `judges/code.md` or `code.spec.md` (`i291`, `r3-suite-reuse`), or the independent review's brief or spec (`i206b`, `i307b`, `h2a` if it edits them, `h2b`). May run beside an engine-only run (`g1`, `m7`, `f9`, the loop-filing requests). Expected lane: standard.

After it lands: over the next 10 landings, the landing fixes whose cause is "tests bypass the real path" are counted in `HAND-CHANGES.md` against the 16 of 89 measured here, and stated on #418.

Order: slot 1, after `h2a-unmeetable-criterion`, before `f1a`.
