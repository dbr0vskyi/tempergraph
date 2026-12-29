The discovery step spends its few check-preview calls only when everything they check exists, mends every failing finding of a call before the next one, and edits after its last call only to mend what that call listed, so that the form defects of its documents are cleared before the gate (issues: #494; loop analysis ed5035da0cfc, loop proposal 63131c75367e)

Ready (2026-12-29), small, one run, target 15 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-29; written by an agent, no decision of the owner is quoted except: this stream fixes the issues the improvement loop filed, with the loop drafting each fix, so that the loop's value can be measured). The cause comes from the loop's analysis `ed5035da0cfc` of cluster `1c6377932fabee05` (cause `check_fail:discovery`, base version 0.11.0): place `prompts/discovery.md`, class `prompt`, confidence 0.45. The writing session of discovery cannot clear the form defects of its documents before the gate, because the check preview that exposes them is spent on early calls that run none of those checks, and the prompt does not say that the calls are few, that an early call is wasted, or that editing stops after the last call. The change was drafted by the loop: proposal `63131c75367e`, branch `improve/63131c75367e`, step 11 of `prompts/discovery.md` and `tests/test_discovery_preview_declared.py`. Its rule, as the loop wrote it: "A session with only a few self-check calls makes the first one only when everything it checks exists, mends every failing finding of a call before calling again, and after its last call edits only to mend a finding that call listed." Take the drafted change as the change to make; change its wording only where a spec, a decision record or a gate shows it wrong, and say why in the plan. Spec first (`discovery.spec.md`). If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Operator's additions to the loop's draft: none.

Known to bear on it, read before the plan: issue #494 with its comments; the proposal's patch (`git diff dbr0vskyi/trunk improve/63131c75367e -- plugins/temperspec-tgraph`); `prompts/discovery.md` whole (step 11 and the steps that write the documents and the hand-off); the engine's statement of how many preview calls a session has (the preview section the engine appends to a brief); `workflow/temperspec/checks.py` (`discovery_check`: what a call before the hand-off exists returns); `docs/specs/discovery.spec.md`; `tests/test_discovery_preview_declared.py`.

## Acceptance criteria

1. Step 11 of the discovery prompt says the preview allows only a few calls, that a call made before the hand-off exists lists only that missing file and is spent all the same (so the first call comes after the last document and the hand-off are written), that every failing finding of a call is mended before the next call, and that after the last call the session mends only what that call listed and edits nothing else, with the reason. No sentence is repeated and no other step is contradicted.
2. The rule is stated in `discovery.spec.md` as a behaviour with an acceptance criterion, and a test fails when the prompt drops one of its phrases.
3. No criterion of `outcome.json`, no judge brief and no check changes.
4. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased package version 0.11.0; one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id read at the run's base, written for a user: discovery now saves its few self-checks for when there is something to check; its `line` within 25 words and 200 characters. The package's stamp and generated files are renewed by the repository's declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

The analysis's second candidate (the check returning the document findings when the hand-off cannot be read); the number of preview calls (the engine's); a trial of the proposal; recording the fix (`improve fix`, the operator's, after the landing).

Likely files: `prompts/discovery.md`, `docs/specs/discovery.spec.md`, `tests/test_discovery_preview_declared.py`, one change note, the stamp files.

Must not run beside: a run that edits `prompts/discovery.md` of this package.
