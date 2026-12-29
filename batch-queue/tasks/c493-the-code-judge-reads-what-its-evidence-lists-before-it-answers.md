The code judge counts what it has read against what its evidence lists before it answers, and reads the rest first, so that it never grades a criterion PARTIAL for a file it did not open and sends the code step back with nothing to repair (issues: #493; loop proposal ba3522615d94)

Ready (2026-12-29), small, one run, target 15 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-29; written by an agent, no decision of the owner is quoted except: this stream fixes the issues the improvement loop filed, with the loop drafting each fix, so that the loop's value can be measured). The loop's cause analysis of cluster `b4b43bcb9a0dc3e6` (cause `judge_blocked:ts-code-aligned`, base version 0.11.0) gave no cause: record `62d0b8757c5a` is refused, `unparsed`. The change was drafted by the loop anyway: proposal `ba3522615d94`, branch `improve/ba3522615d94`, one sentence of the code judge's brief `judges/code.md` (its paragraph on the reading budget). Its rule, as the loop wrote it: "A judge counts what it has read against what its evidence lists before it answers and reads the rest, because a grade left on an unread place sends the build step back, or the run into a pause, with nothing to repair." The draft was made from a brief older than the change for #433 that landed on this run's base (the related-specs reading and the whole statement): keep that change. The draft also drops the sentence "When the list is longer than the budget, read the first files of the list up to the budget." Keep that rule unless the plan shows why it no longer holds. Take the drafted change as the change to make; change its wording only where a spec, a decision record or a gate shows it wrong, and say why in the plan. Spec first (`judge-places.spec.md` or the spec that owns the code judge's brief). If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Operator's additions to the loop's draft (recorded as gaps of the loop): criterion 2 (a spec behaviour and a test that pins the brief's rule; the draft has none) and the instruction above to keep the budget rule the draft dropped.

Known to bear on it, read before the plan: issue #493 with its comments; the proposal's patch (`git diff dbr0vskyi/trunk improve/ba3522615d94 -- plugins/temperspec-tgraph/judges/code.md`); `judges/code.md` whole; `outcome.json` (`ts-code-aligned`, `ts-code-related`); `workflow/temperspec/places.py` (the reading budget, the listed source files, a reader's result); the spec that owns the brief; the tests of the brief (`tests/test_judge_places_brief.py` and others that read `judges/code.md`).

## Acceptance criteria

1. The code judge's brief tells the judge, before it answers, to count how many of the edited specs and of the listed source files within the reading budget it has read (a reader's result counts), and to read the rest first, with the reason: a PARTIAL for an unread file sends the code step back, or the run into a pause, with nothing it can repair. The budget rule for a list longer than the budget, and the rules landed for #433, stay. No sentence is repeated.
2. The rule is stated as a spec behaviour with an acceptance criterion, and a test fails when the brief drops one of its phrases.
3. No criterion of `outcome.json` and no check changes.
4. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased package version 0.11.0; one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id read at the run's base, written for a user: the code gate now reads every file its evidence lists before it grades; its `line` within 25 words and 200 characters. The package's stamp and generated files are renewed by the repository's declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

The reading budget's size and the order of places (the check's); a trial of the proposal; recording the fix (`improve fix`, the operator's, after the landing).

Likely files: `judges/code.md`, the owning spec, a test of the brief, one change note, the stamp files.

Must not run beside: a run that edits `judges/code.md` of this package.
