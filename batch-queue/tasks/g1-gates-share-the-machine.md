Two or more runs on one machine each finish their long verification commands inside their limits without an operator staggering them; a run that waits for the machine says so, and the wait is bounded (issue: #400; related #189)

Ready (2026-12-04). Owner answer of 2026-12-04 to Q10: "go with recommendation": queue a request so two runs' gates can share the machine. Engine only (`plugins/tempergraph`); the engine names no workflow.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

- 2026-12-03, thread `temperspec/fbody` (#210): 2 pauses, both `command_killed` at the code gate; the full suite ended at its 1,800 s limit while another run's suite ran on the same machine. Two runs' suites ended each other twice that day.
- 2026-12-02, thread `temperspec/i307a`: the suite was killed at its limit, run again alone within its run (KIL-B9) and killed again while a second run's suite ran; both kill retries were spent (`code.command_killed` 2 of 2). With the machine free the same command passed in 18.5 minutes.
- The engine's suite takes about 16 minutes alone and 26 under contention on this machine (#189).
- A command "run alone" is alone within its own run only; no machine-wide lock, queue or shared result exists for commands (#189).
- Since 2026-12-03 the operator passes one run at a time through the code and outcome gates by hand. `--pause-before` does not survive a resume (seen on `temperspec/m1`), so it cannot be used to stagger.

## Acceptance criteria

1. A long command of one run does not make another run's command exceed its limit: two fixture runs started together on one machine, each with a verification command that takes most of its limit when run alone, both reach a verdict of that command with no kill at the limit caused by the other, and no operator action between.
2. A run that waits for the machine says so: `status`, the stop report and `wait` show that it waits, for which kind of command and since when, as ids, words and numbers; the time a command waits is not counted against its limit, and the run's records hold the wait.
3. The wait is bounded: past a stated time (a run setting with a default) the run pauses with a reason of its own that is not `command_killed` and spends none of the kill retries; a run that held the machine and died, was stopped or lost its runner does not keep another waiting.
4. Nothing changes for a single run: with no other run on the machine the same commands start at once, under the same limits, and the records it writes hold no wait; a command the engine does not know to be long is never made to wait.
5. The specs state the behaviour within their byte budgets, each new test carries the id it proves, nothing names a workflow, and the engine suite, `ruff check src tests` and `mypy` pass.

Version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_command_killed.py tests/test_commands_left_to_the_gate.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `killed-commands.spec.md` (KIL-B1 to KIL-B17), `check-contract-and-command-runs.spec.md` (CHK-B13, CHK-B17, CHK-B20), `commands-left-to-the-gate.spec.md` (LTG-B1 to LTG-B3), `workspace-and-concurrency.spec.md`, `test-suite.spec.md` (TST-B21), `run-settings-and-overrides.spec.md` (RST-B22); decision records `a-preview-leaves-a-command-that-cannot-finish-to-the-gate`, `a-stored-command-run-is-keyed-on-the-trees-content`, `a-check-runs-a-command-at-the-runs-base-in-a-checkout-the-engine-makes`, `observers-read-files-not-sockets` (a lock file is a file; no socket, no daemon). Discovery may choose otherwise and says why.

Two ways, and what each needs:

| Way | How it works | What it needs | What it does not give |
|---|---|---|---|
| A machine-wide lock or queue for commands the engine knows to be long | before a command whose recorded duration is over a share of its limit starts, the run takes a lock that every run of the machine shares; others wait their turn | a place for the lock that every state root of the machine shares (the home state folder); a rule for "long" from the durations the engine already records for each command (as the preview's deferral of #189 reads them, LTG-B3); the limit's clock started when the command starts, not when it queues; the wait in `status`, the stop report and the records; a bound and a pause reason; release when the holder's process is gone | nothing for the first run of a command, which has no recorded duration (the kill and its run alone, KIL-B9, still cover it; the run alone should take the same lock) |
| Suite sharding (`--shard K/N`, TST-B21, engine 0.8.0) | the repository's commands list holds N shorter commands in place of one, each with its own limit and stored result | a change in each repository's `tempergraph.commands.json`, not in the engine; a suite that can be shared out (this repository's can; another's may not); a limit for each share | two runs still slow each other, so it bounds nothing and criterion 1 holds only by margin; no wait is shown; N result rows for each tree |

The lock serves all five criteria; sharding alone serves none of 2 to 4. They combine: a share is a shorter turn at the lock. A preview's command inside a step session (CHK-B17) takes the same lock or is left to the gate when the wait would outlast the session; discovery says which.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

A heavy command in a node of its own (#189, the wider research); reuse of a passing suite (`r3-suite-reuse`, #347); tests with a fixed wall-clock limit (#288); two runs in one workspace.

Likely files: the engine's command runner and its lock (`run/commands.py` or the module that runs a check's commands), `run/gate.py`, `settings.py` (the bound), the stop document and `status`, `killed-commands.spec.md` or a new spec, tests; the version files and one change note.

Must not run beside: a request that edits `run/gate.py` or the command runner (`r3-suite-reuse`, `a2`, `i287`, `i303`, `i211a`, `i255b`), `settings.py` (`f9`, `i208b`), the stop document or `status` (`o1b`, `o1c`, `o2`, `i295b`); May run beside a package-only run and a loop reporting request that does not edit `settings.py`. Expected lane: standard.

Order: slot 1, after `r1-discovery` and before `o1b-stop-document-2`. It comes before `s1-overview-index`, and the engine's overview spec has 10 bytes free: its behaviours go into an existing spec, or `s1` is run in front of it if discovery needs a new engine spec. Until it lands the orchestrator starts a second run only when the first is past its code gate, or accepts the risk for a run whose verification is short.
