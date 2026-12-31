The code step makes its one call of the check preview with the shell tool's longest timeout, makes no other call and writes no result line while the preview runs, and leaves a call that ended with no result to the gate, so that sessions stop spending turns and hours polling, restarting or handing over early (issues: #626; loop analysis bf23016ffebe, loop proposal db50ec84fea9)

Ready (2026-12-30), small, one run, target 15 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-30; written by an agent, no decision of the owner is quoted except: this stream fixes the issues the improvement loop filed, with the loop drafting each fix, so that the loop's value can be measured). The cause comes from the loop's analysis `bf23016ffebe` of cluster `8278bd1cb1c6ac97` (cause `review_repeat:wasted_turns` on the code unit, base version 0.11.0): place `prompts/code.md`, class `prompt`, confidence 0.6. The code prompt sends the session to the engine's check preview, which lasts as long as the plan's whole verification and usually leaves the shell's foreground, yet nothing in the prompt says how to start that call, how to wait for it or what to do when it returns with no result, so sessions fill the wait with polling turns (sleep or until loops, git status, reads of the background output file), restart the preview, or hand over early. Measured outside this cluster on 2026-12-29 and 30: in the runs of engine 0.14, previews and sleep polling inside sessions were 17.5% of engine time, 21 previews ended at the agent's 10-minute tool limit, and one code retry of a live run spent 65 minutes on previews and sleeps and ended without its output. The change was drafted by the loop: proposal `db50ec84fea9`, branch `improve/db50ec84fea9` (made from this run's base), step 9 of `prompts/code.md` and the `tests_passed` hand-over. Its rule, as the loop wrote it: "A step whose session runs a check that can outlast a shell call tells it to start the check once with the longest timeout, to make no other call and hand over nothing while it runs, and to leave a call that ended with no result to the gate, because a poll shows nothing until the check ends and a repeated call starts it again." Take the drafted change as the change to make; change its wording only where a spec, a decision record or a gate shows it wrong, and say why in the plan. Spec first (the spec that owns the code prompt's verification step, or `code.spec.md`). If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Operator's additions to the loop's draft (recorded as gaps of the loop): criterion 2 (the step's existing rules about the preview stay true, including that a command the preview leaves to the gate is run by the gate after the session) and criterion 3 (a spec behaviour and a test that pins the rule; the draft has none).

Known to bear on it, read before the plan: issue #626 with its comments; the proposal's patch (`git diff dbr0vskyi/trunk improve/db50ec84fea9 -- plugins/temperspec-tgraph`); `prompts/code.md` whole (step 9, the hand-over of `tests_passed`, and the preview section the engine appends to a brief); the engine's statement of what the check preview does when a command is long or left to the gate (`tempergraph self-check --help` and the self-check spec); the spec that owns the code prompt; the tests that read `prompts/code.md`.

## Acceptance criteria

1. Step 9 of the code prompt tells the session to make its one preview call with the shell tool's longest timeout, to make no other call and write no `ARTIFACT` line while it runs, and to leave a call that ended with no result to the gate, with the reason (a poll shows nothing until the check ends, a repeated call starts it again, and a line written early claims a result the session does not have). The prompt names no number of seconds of one shell tool.
2. Step 9's rules that stay are still true and are not repeated: the preview is called once, when nothing is left to change; no file is changed after it; a failing finding is mended with only the failing test files run as plain commands before one more call; a command the preview reports as left to the gate, or killed at its limit, is run by the gate after the session. No other step is contradicted.
3. The rule is stated as a spec behaviour with an acceptance criterion, and a test fails when the prompt drops one of its phrases.
4. No criterion of `outcome.json`, no judge brief and no check changes.
5. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix and each spec keeps its layout; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased package version 0.11.0; one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id read at the run's base, written for a user: the code step now waits for its check preview in one call instead of polling it; its `line` within 25 words and 200 characters. The package's stamp and generated files are renewed by the repository's declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

The preview's own behaviour and limits (the engine's); the phase prompt (a later change if its sessions show the same pattern); a trial of the proposal; recording the fix (`improve fix`, the operator's, after the landing).

Likely files: `prompts/code.md`, the owning spec, a test that reads the prompt, one change note, the stamp files.

Must not run beside: a run that edits `prompts/code.md` of this package.
