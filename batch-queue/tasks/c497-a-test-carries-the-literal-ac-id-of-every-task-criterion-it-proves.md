A test carries the literal `AC <n>` of every task criterion it proves, even when its plan row names only a spec id, and the code report names such a test for each criterion, so that the code check's count of named tests is met at the first attempt (issues: #497; loop analysis eb1838c5456e, loop proposal 764ebf936605)

Ready (2026-12-29), small, one run, target 15 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-29; written by an agent, no decision of the owner is quoted except: this stream fixes the issues the improvement loop filed, with the loop drafting each fix, so that the loop's value can be measured). The cause comes from the loop's analysis `eb1838c5456e` of cluster `7d1f03517806f714` (cause `check_fail:code`, base version 0.11.0): place `prompts/code.md`, class `prompt`, confidence 0.72. The prompts let a test carry either the spec's criterion id or the task's `AC <n>`, while the check `ts-code-named` accepts a report row only when the test its Note names carries the literal `AC <n>`. The change was drafted by the loop: proposal `764ebf936605`, branch `improve/764ebf936605`, step 3 of `prompts/code.md` and `prompts/phase.md`, step 8 of `prompts/code.md`, and a test in `tests/test_temperspec.py`. Its rule, as the loop wrote it: "A test carries the literal id of every task criterion it proves, even when its row names a spec id, because a gate that matches ids as text does not count a spec id for a task criterion." The draft was made from a copy of step 3 that predates the rule landed for #432 (a test carries a criterion's id only if it fails when any part of that criterion is absent), which is on the run's base: keep both rules, joined into today's step 3 without repeating either. Take the drafted change as the change to make; change its wording only where a spec, a decision record or a gate shows it wrong, and say why in the plan. Spec first (`code.spec.md`, `phase-coding.spec.md`). If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Operator's additions to the loop's draft (recorded as gaps of the loop): criterion 3 (the pin of the prompt rule, as for #432 and #384; the draft's own test pins the check's reading of ids, not the prompts).

Known to bear on it, read before the plan: issue #497 with its comments; the proposal's patch (`git diff dbr0vskyi/trunk improve/764ebf936605 -- plugins/temperspec-tgraph`, keeping in mind it was made from an older trunk); `prompts/code.md` (steps 3 and 8, the quick lane) and `prompts/phase.md` (step 3); `workflow/temperspec/checks.py` and `workflow/temperspec/specfmt.py` (how `ts-code-named` reads a test's ids); `outcome.json` (`ts-code-named`); `docs/specs/code.spec.md` (its package facts, `ts-code-carries`, `ts-code-clauses`); `rules/plan.rule.md` (the Proves cell); `tests/test_temperspec.py`, `tests/test_package_facts.py`.

## Acceptance criteria

1. Both prompts tell the session that a test carries, in its name or a comment on it, the id its row names under Proves and the literal `AC <n>` of each task criterion it proves, even when its row names only a spec id, with the reason (the code check counts a named test only when it carries that `AC <n>`); the code prompt's report step says that the test a Rows row names carries that row's `AC <n>`. Step 3 of each prompt keeps the rule landed for #432 and repeats no sentence.
2. A test of the package shows how the check reads a test's ids: a spec id alone does not carry a task's `AC <n>`, and a test that carries both does.
3. The rule is a package fact of the code spec (a new fact id, or an existing one widened; the plan says which and why), and `tests/test_package_facts.py` fails when either prompt drops one of its phrases.
4. No criterion of `outcome.json`, no judge brief and no check changes.
5. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased package version 0.11.0; one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id read at the run's base, written for a user: a test now carries the task criterion's own id, so the code check counts it at the first try; its `line` within 25 words and 200 characters. The package's stamp and generated files are renewed by the repository's declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

The analysis's other candidates (splitting the check's finding by what failed; both ids in the plan rule's example row) and its smaller causes (a fix visit's order, the rule-file reading of a retry, a retry's route to a failing test); a trial of the proposal; recording the fix (`improve fix`, the operator's, after the landing).

Likely files: `prompts/code.md`, `prompts/phase.md`, `docs/specs/code.spec.md`, `tests/test_temperspec.py`, `tests/test_package_facts.py`, `tests/test_gate_criteria.py` (the count of facts), one change note, the stamp files.

Must not run beside: a run that edits `prompts/code.md` or `prompts/phase.md` of this package.
