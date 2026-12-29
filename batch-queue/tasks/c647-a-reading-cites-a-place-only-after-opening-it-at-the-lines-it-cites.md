A reading session cites a place only after opening it with the read tool at the lines it cites, and takes lines and ids from what it opened, never from a search hit or an earlier attempt, so the citation check passes at the first attempt and a retry does not meet the same refusal again (issues: #647; loop analysis abf1eb6c07e2, loop proposal bc26826d077d)

Ready (2026-12-29), small, one run, target 15 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-29; written by an agent, no decision of the owner is quoted except: this stream fixes the issues the improvement loop filed, with the loop drafting each fix, so that the loop's value can be measured). The cause comes from the loop's analysis `abf1eb6c07e2` of cluster `04e802bf128a25d0` (cause `check_fail:read_gap`, base version 0.11.0): place `prompts/read_gap.md`, class `prompt`, confidence 0.55. A reading session writes its citations and its list of places not read without opening the files, taking lines and ids from search hits or from the rejected attempt, and a retry meets the read-it fix with more searches. The change was drafted by the loop: proposal `bc26826d077d`, branch `improve/bc26826d077d`, `prompts/read_gap.md` (the retry paragraph, step 2, the section on what the program checks), `docs/specs/gap-reading-brief.spec.md` and `tests/test_gap_reading_brief.py`. Its rule, as the loop wrote it: "A reading session cites a place only after opening it with the read tool at the lines it cites, and takes lines and ids from what it opened, never from a search hit or an earlier attempt." The draft was made before the change for #382 landed on this run's base: that change edited step 2 and added step 8 of the same brief and took the ids GRB-B4 to GRB-B7 and GRB-AC4 to GRB-AC6. Keep its rules, join the two into today's text without repeating either, and number this change's ids on from the last ones. Take the drafted change as the change to make; change its wording only where a spec, a decision record or a gate shows it wrong, and say why in the plan. Spec first (`gap-reading-brief.spec.md`). If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Operator's additions to the loop's draft: none.

Known to bear on it, read before the plan: issue #647 with its comments; the proposal's patch (`git diff dbr0vskyi/trunk improve/bc26826d077d -- plugins/temperspec-tgraph`); `prompts/read_gap.md` whole (its retry paragraph, step 2 and step 8, the section on what a program checks and its line limit); `workflow/temperspec/checks.py` (the citation check of a gap finding: what it refuses and the fix it names); `docs/specs/gap-reading-brief.spec.md`, `docs/specs/gap-finding-check.spec.md`; `tests/test_gap_reading_brief.py`, `tests/test_gap_finding_check.py`.

## Acceptance criteria

1. The reading brief tells the session to open each place with the read tool at the lines it cites before it writes its line, and to copy lines and ids from what it opened, never from a search hit or an earlier attempt, with the reason (the program opens every cited place and refuses a misstated one). Step 2 says a search finds a place and the read opens it. The retry paragraph says a file listed as not read that exists is opened with the read tool and cited. The rules landed for #382 stay, and no sentence is repeated.
2. `gap-reading-brief.spec.md` states the rule as a behaviour with an acceptance criterion, numbered on from the last ids, and a test that renders the first-attempt brief and the retry brief fails when the rule is missing.
3. No criterion of `outcome.json`, no judge brief and no check changes, and the section a program checks keeps its line limit.
4. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased package version 0.11.0; one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id read at the run's base, written for a user: a reading now cites only what it opened, at the lines it read; its `line` within 25 words and 200 characters. The package's stamp and generated files are renewed by the repository's declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

The analysis's third candidate (rewording the check's fix for a file listed as not read); a trial of the proposal; recording the fix (`improve fix`, the operator's, after the landing).

Likely files: `prompts/read_gap.md`, `docs/specs/gap-reading-brief.spec.md`, `tests/test_gap_reading_brief.py`, one change note, the stamp files.

Must not run beside: a run that edits `prompts/read_gap.md` of this package.
