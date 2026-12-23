A read-only step can run on `agy` when the operator chooses that executor for that step, with the engine starting the tool, reading its stream, naming its outcome and refusing whatever the tool cannot hold, so that the first real work moves off the default executor (Antigravity stream, slice 4; related #35, #340)

Ready (2026-12-24), medium, one run, target 30 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests. PRIORITY: below every request of the self-improvement track (owner, 2026-12-24: "it's lower priority than self improvement related improvements and fixes"); it fills a free place and takes none.

Start note (operator, 2026-12-24). The owner's aim, verbatim: "We need it so we could offload to agy streams some work". Three slices are on trunk and are the ground: the stream reader (EAG-B13 to EAG-B32), the outcome of a session (AGO), the arguments and per-session settings (AGC). Nothing starts the tool yet and the registry holds one executor. This slice starts it for ONE kind of session: a step that declares only reading capabilities. A step that writes or runs commands, and every judge, reader and re-read, stay refused on this executor (EAG-B3; the gatekeeper of #340 and an isolated session home are what they wait for): the refusal is part of this task, not a gap in it. The owner's sign-in is used by the unmodified tool alone; no step of this run signs in or out, reads, copies or prints a credential, token or real settings file of the tool, or starts a session of it: tests use a stand-in binary that replays recorded streams. A live check is the operator's, after the landing. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record.

Known to bear on it, read before the plan: `executor-antigravity.spec.md` (EAG-B8, B33, B9, B11, B12, B1, B17, B18, B3, B7, B15, B24, B2), `executor-antigravity-command.spec.md` (AGC-B1 to B18), `executor-antigravity-outcome.spec.md` (AGO-B1 to B21), `executor-interface.spec.md`, `run-settings-and-overrides.spec.md` (the setting `executor` per unit), `cross-executor-judging`, `budgets-and-failures.spec.md`, `session-contract.spec.md`, the research note `antigravity-cli-headless.rsrch.md`, the code `executors/antigravity.py`, `executors/antigravity_command.py`, `executors/registry.py`, `executors/launcher.py`, `executors/preflight.py`, `executors/claude.py` (the shape of an executor), and the recorded streams under the engine's tests.

## Measured (the operator's machine, 2026-12-24)

- Of 4,181 USD of recorded session cost, one read-only reading step of a shipped workflow took 388 USD in 2,243 sessions. It writes nothing, runs three at a time, and a model-free check opens every place it cites before a judge on the default executor grades it.
- The tool on the machine is 1.6.1; the probes behind the specs were made on 1.6.0.
- A read-only session's settings stop writes and commands and leave reads outside the workspace open (AGC-B13): stated, not closed.

## Acceptance criteria

1. An executor `antigravity` can be chosen for a unit with the existing executor setting, and only by an operator's setting: no workflow default, alias or package picks it, and with no such setting no path of the engine starts the tool or probes it.
2. A step whose declared capabilities are all reading ones (files; web reading where the tool map names it) is started with exactly the arguments, settings and working folder the command slice gives, the prompt on standard input and never in the arguments, under the engine's own time and idle limits; its stream becomes the session events and its end the outcome the two other slices define. Usage counts one session and never the conversation (EAG-B25); a cost the tool does not report is unknown and never zero, and the run's cost total says it is incomplete.
3. Refused at preflight, before any spend, each with a closed word and what to do: a step with a writing, shell or unmapped capability; a judge, reader or re-read; a step whose declaration requires confinement to the workspace (AGC-B16); a missing tool; a signed-out tool, as far as the documented non-interactive listing shows it; a model name the tool does not list; a version outside the tested range is a warning that names the range.
4. The run says what is weaker. Preflight, the run's record and its status name in one line that the unit runs on this executor and that reads outside the workspace are not blocked there; the workspace is compared before and after the session, and a session that changed a file it may not change is a failed session with its own word, never a success.
5. The rest of the run is untouched: the unit's check and judge run as before on their own executor, a retry goes to the same executor, and a spent allowance or an expired sign-in of the tool pauses the run with that cause (AGO-B17, AGO-B18), spends no retry and is recorded as the host's cause. A setting may name an executor to fall back to only if the existing settings already offer one; nothing new is invented for it here.
6. The engine handles nothing of the tool's credentials (AGC-B17), kept true by the existing tests extended to the launch path; no recorded line, log or error text holds more than the scrubber lets through.
7. Tests, model-free, with a stand-in binary that replays recorded streams, each failing at the base: a clean read-only step; a soft denial; an error result; a time-out by the engine; a stream that breaks off; a spent allowance; an expired sign-in; a file changed by the session; every refusal of criterion 3; a run whose unit is on this executor and whose judge is on the other; no setting, no start and no probe. No test starts the real tool.
8. The report gives the operator the exact commands for the live check (one short run with one unit on this executor, in a scratch repository) and what to compare; and lists what a writing step still needs.
9. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; behaviours of the specs not built by this slice are named in the report.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: engine 0.13.0 is unreleased; one note of kind `added` in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`, next free id at the run's base, for a user: a read-only step can now run on the Antigravity CLI when you choose it for that step, and what is weaker there; `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

Writing or command-running steps; judges and readers on this executor; the gatekeeper hook and the isolated session home (#340); an API key or cloud project as another way to sign in; choosing the executor by quota or load; sessions of the loop itself.

Likely files: `executors/antigravity.py`, `executors/registry.py`, `executors/preflight.py`, `executors/capabilities.py`, the settings catalogue, the three specs, tests, the running guide, one change note.

Must not run beside: a run that edits `executors/preflight.py` or `executors/registry.py`.
