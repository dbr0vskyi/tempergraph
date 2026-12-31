A reading step claims that nothing exists, that something is the only one or that it lacks a part only after a search of the claim's own words, names that search in the same sentence, and words the claim no wider than the search: the reading brief carries the rule the improvement loop drafted, and the rule is pinned by a test (issues: #382; loop analysis 3ee1842fe617, loop proposal 4171853b91a2)

Ready (2026-12-28), small, one run, target 15 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-28; written by an agent, no decision of the owner is quoted except: this stream fixes the issues the improvement loop filed, with the loop drafting each fix, so that the loop's value can be measured). The cause comes from the loop's analysis `3ee1842fe617` of cluster `94a131ad0e05c795` (cause `judge_blocked:ts-rdg-answers`, 81 runs, base version 0.11.0): place `prompts/read_gap.md`, class `prompt`, confidence 0.7. The change was drafted by the loop: proposal `4171853b91a2`, branch `improve/4171853b91a2`, a new step 8 of the reading brief and a cross-reference in step 2. Its rule, as the loop wrote it: "A claim that nothing exists, that something is the only one or that it lacks a part is written only after a search of the claim's own words and near names with each relevant hit read, names that search in its sentence, and is worded no wider than the search." Take the drafted change as the change to make; change its wording only where a spec, a decision record or a gate shows it wrong, and say why in the plan. Spec first (`gap-reading-brief.spec.md`). If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Operator's additions to the loop's draft (recorded as gaps of the loop): criterion 2 (the spec behaviour and the test, which the analysis's first candidate names and the draft left out).

Known to bear on it, read before the plan: issue #382 with its comments; the proposal's patch (`git diff dbr0vskyi/trunk improve/4171853b91a2 -- plugins/temperspec-tgraph/prompts/read_gap.md`, keeping in mind the draft was made from an older trunk); `prompts/read_gap.md` whole (its procedure, its retry section, the section on what a program checks and its line limit); `judges/read_gap.md` (how the judge grades `ts-rdg-answers`); `outcome.json` (`ts-rdg-answers`, `ts-rdg-cited`); `docs/specs/gap-reading-brief.spec.md`; `tests/test_gap_reading_brief.py`.

## Acceptance criteria

1. The reading brief states the rule in its procedure: before the session writes a claim that nothing exists, that something is the only one or that a thing lacks a part (a `Not answered:` line is one), or carries such a claim over from an earlier attempt, it searches the claim's own words and near names across the kinds of files the project holds, reads around each hit that bears on the claim, and names the terms and folders it searched in the same sentence, briefly; when it searched less, it writes what the files it opened show instead of a claim of absence. The step that tells it to stop reading once the row has its answer says it stops only after its claims of absence have passed that rule. The brief keeps the reason with the rule, in a few words.
2. `gap-reading-brief.spec.md` states the rule as a behaviour with an acceptance criterion, and a test in `tests/test_gap_reading_brief.py` renders the brief of a first attempt and of a retry and fails when the rule is missing from either.
3. No criterion of `outcome.json`, no judge brief and no check changes, and the brief's sections that a program checks keep their limits.
4. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased package version 0.11.0; one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id read at the run's base, written for a user: a reading now says that nothing exists only after a search it names; its `line` within 25 words and 200 characters. The package's stamp and generated files are renewed by the repository's declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

The analysis's third candidate (a program check that re-runs a stated search); its smaller causes (a cited place whose lines say something else, a finding cut mid-sentence); a judge that cannot open an outside source; a trial of the proposal; recording the fix (`improve fix`, the operator's, after the landing).

Likely files: `prompts/read_gap.md`, `docs/specs/gap-reading-brief.spec.md`, `tests/test_gap_reading_brief.py`, one change note, the stamp files.

Must not run beside: a run that edits `prompts/read_gap.md` of this package.
