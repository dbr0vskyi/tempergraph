A test that carries a criterion's id fails when any result that criterion states is absent: the code and phase prompts carry the rule the improvement loop drafted, and the rule is pinned as a package fact (issues: #432; loop analysis 1f17a36f56fb, loop proposal a444fc9a10fc)

Ready (2026-12-28), small, one run, target 15 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-28; written by an agent, no decision of the owner is quoted except: this stream fixes the issues the improvement loop filed, with the loop drafting each fix, so that the loop's value can be measured). The change was drafted by the loop for cluster `5a05df64676002a8` (cause `judge_blocked:ts-code-tests`, 39 runs, base version 0.11.0): proposal `a444fc9a10fc`, commit `c865e6123` on branch `improve/a444fc9a10fc`, made from trunk `8d0f9241f`. Its rule, as the loop wrote it: "A criterion's id goes only on a test that fails if any result, case or clause of that criterion is absent, because the gate compares each tagged test with the criterion's own text." The loop's analysis of the same cluster places the cause in `prompts/code.md`, class `prompt`, with `prompts/phase.md` beside it. Take the drafted change as the change to make; change its wording only where a spec, a decision record or a gate shows it wrong, and say why in the plan. Spec first (`code.spec.md`, `phase-coding.spec.md`). If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Operator's additions to the loop's draft (recorded as gaps of the loop): criterion 2, which the analysis named as the draft's test and the draft left out.

Known to bear on it, read before the plan: issue #432 with its comments; the proposal's branch (`git show c865e6123`); `prompts/code.md` and `prompts/phase.md` (step 3 of each, the test-writing step); `judges/code.md` (what the code gate compares a tagged test with); `outcome.json` (`ts-code-tests` and the note on `ts-code-onetest`); `docs/specs/code.spec.md` (`ts-code-onetest`, a package fact proven by a test); `docs/specs/phase-coding.spec.md`; `tests/test_package_facts.py` (the `SAYS` map and how a fact is proven).

## Acceptance criteria

1. The code prompt and the phase prompt state the rule in their test-writing step: a criterion's id goes only on a test that fails when any result, case or clause of that criterion is absent, and before it tags a test the session opens the criterion's own text (the spec's line for the id, or the task's criterion in the triage note). The rule holds as well when an id is added to a test already written. Each prompt merges the rule with a sentence it already holds where one says the same, and does not repeat it.
2. The rule is a package fact of the code spec, as `ts-code-onetest` is (a new fact id, or `ts-code-onetest` widened; the plan says which and why), and `tests/test_package_facts.py` fails when either prompt drops one of its phrases.
3. No criterion of `outcome.json`, no judge brief and no check changes.
4. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased package version 0.11.0; one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id read at the run's base, written for a user: a test that carries a criterion's id is now written to check everything that criterion says; its `line` within 25 words and 200 characters. The package's stamp and generated files are renewed by the repository's declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

The two smaller causes the loop's analysis names (the code judge's reading order of places, `workflow/temperspec/places.py`; defects upstream of the code step, `prompts/expand.md`); a trial of the proposal; recording the fix (`improve fix`, the operator's, after the landing).

Likely files: `prompts/code.md`, `prompts/phase.md`, `docs/specs/code.spec.md`, `tests/test_package_facts.py`, one change note, the stamp files.

Must not run beside: a run that edits `prompts/code.md` or `prompts/phase.md` of this package.
