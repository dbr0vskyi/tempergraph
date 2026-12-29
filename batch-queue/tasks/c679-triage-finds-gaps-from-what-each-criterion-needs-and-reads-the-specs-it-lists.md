Triage finds a task's gaps from what each acceptance criterion needs, compares each need with the specs it opened and read rather than with lines a search printed, and names on a gap row only a search it ran, so that the gaps gate does not block a note for a need it missed or a spec it never read (issues: #679; loop proposal c9444059075c)

Ready (2026-12-29), small, one run, target 15 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-29; written by an agent, no decision of the owner is quoted except: this stream fixes the issues the improvement loop filed, with the loop drafting each fix, so that the loop's value can be measured). The loop's cause analysis of cluster `51417e55150843f0` (cause `judge_blocked:ts-tri-gaps`, base version 0.11.0) gave no cause: record `a8d0dd4fa840` is refused, `unparsed`. The change was drafted by the loop anyway: proposal `c9444059075c`, branch `improve/c9444059075c`, steps 4 and 6 of `prompts/triage.md`. Its rule, as the loop wrote it: "List a task's gaps by taking each acceptance criterion's needs in turn and comparing them with the specs you opened and read, not with lines a search printed, and name on each gap row only a search you ran." The draft was made from a trunk older than this run's base; `prompts/triage.md` has not changed since, so the patch applies as it is. Take the drafted change as the change to make; change its wording only where a spec, a decision record or a gate shows it wrong, and say why in the plan. Spec first (`triage.spec.md`, the spec that owns the triage brief). If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Operator's additions to the loop's draft (recorded as gaps of the loop): criterion 2 (a sentence that says what the gate does must be true of the gate; the draft says "The gate repeats each search", and the triage judge's brief tells the judge to search for each concept itself, which is close to that claim but not the same) and criterion 3 (a spec behaviour and a test that pins the prompt's rule; the draft has none).

Known to bear on it, read before the plan: issue #679 with its comments; the proposal's patch (`git diff 60ef414c9 improve/c9444059075c -- plugins/temperspec-tgraph`); `prompts/triage.md` whole (steps 4 to 6 and their sub-items); `judges/triage.md` (how the judge grades the gaps); `outcome.json` (`ts-tri-gaps`, its scale and check method); `rules/` the task-notes rule that gives the gap row's form; `docs/specs/triage.spec.md`; the tests that read `prompts/triage.md` (`tests/test_package_facts.py` and others).

## Acceptance criteria

1. Step 4 of the triage prompt tells the session to take the acceptance criteria one at a time and name what each needs of the system (a rule, limit, default, name or case it states or implies), to search the capability list and the spec, decision record, research and plan folders for each need and not only for the task's words, and to open with the read tool each document it lists, with the reason (a line a search printed shows a heading, not what the document states). Step 6 decides for each need whether a spec the session opened covers it with the criterion's own limits, defaults and cases, and a gap row names only searches the session ran. The sub-items of steps 4 and 6 (architectural behaviours, decision records, `existing behaviour`, the owning spec, `Covered by`) stay true. No sentence is repeated and no other step is contradicted.
2. Every sentence the change adds about what the gate does is true of the triage gate's judge brief or check; the plan quotes the line that shows it, and a sentence the gate does not bear out is reworded or dropped.
3. The rule is stated in `triage.spec.md` as a behaviour with an acceptance criterion, and a test fails when the prompt drops one of its phrases.
4. No criterion of `outcome.json`, no judge brief and no check changes.
5. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased package version 0.11.0; one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id read at the run's base, written for a user: triage now finds gaps from what each criterion needs and reads every spec it lists; its `line` within 25 words and 200 characters. The package's stamp and generated files are renewed by the repository's declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

The triage judge's brief and the gaps criterion's scale (the gate's own); a trial of the proposal; recording the fix (`improve fix`, the operator's, after the landing).

Likely files: `prompts/triage.md`, `docs/specs/triage.spec.md`, a test that reads the prompt, one change note, the stamp files.

Must not run beside: a run that edits `prompts/triage.md` of this package.
