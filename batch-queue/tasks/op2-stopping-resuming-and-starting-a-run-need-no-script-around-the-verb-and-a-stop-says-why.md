Stopping, resuming and starting a run need no script around the verb, and a stop says why, so that what an operator decides reaches the loop and an agent can operate runs with the verbs alone (owner's direction of 2026-12-24; issues: #707, #691)

Ready (2026-12-24), small to medium, one run, target 25 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-24). The owner's words, verbatim: "Why you are not using native cli of tempergraph? In case it's not suitable we should make it suitable for us and generic enough for anyone", and, the same day, on guidance to runs: "We should treat orchestration (one which above runs) guidance, comments as feedback". The rest is an agent's. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record.

Known to bear on it, read before the plan: `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B9, B10), the specs of `stop`, of `resume` (its refusal `running`), of the exit pass of a run, `reruns-and-feedback.spec.md`, `caller-provenance.spec.md`, `supervision-metrics.spec.md`, `decision-reasons.spec.md`, `run-worktrees` and `carry` specs, and the code `cli/main.py`, `run/runner.py`, `run/stop*.py`.

## Measured (the operator's machine, 2026-12)

- `stop` takes no reason and no text. Two runs were stopped on 2026-12-24 with 36 and 48 USD spent and their work complete, for causes the loop should learn from (a check that would have repeated a suite of hours to settle nothing); the store holds `stopped_by_request` and nothing else.
- After a pause the process works on for seconds to minutes (its exit pass); `resume` in that time is refused as `running`. Of the last three answers one went through at the first try; the operator wraps every resume in a loop that repeats it.
- A run whose request file is not committed at its base cannot read it in its worktree; the operator makes a branch with one commit for every start.
- A ruling given at the pause of one item of a map did not reach the next items: the record holds `given_at` of the unit AFTER the map (`code` for a pause at `phase`), so the next item paused for the same reason; only `--ruling-for phase,code` helped (2026-12-25; against RRN-B1 and RRN-B15).
- Five options with the same values are repeated on every start and every resume of a run.

## Acceptance criteria

1. A stop says why. `stop` takes `--reason` with the closed words an answer to a pause takes and `--feedback` or `--feedback-file`; an agent's stop without a reason is refused like an agent's answer without one, before anything happens; the reason and the text are stored like those of an answer, joined to the stop, and the loop reads them as it reads those.
2. A stopped thread says what stood finished: its stop document names the last unit that passed, the branch and commit of its work and whether the workspace holds uncommitted changes, so that whoever takes the work over needs no search.
3. A resume waits for the pause to be answerable. `resume` given while the thread's own process is ending after its pause waits for it, says so once, and then answers; a thread that is really running is refused as today. The spec says how the two are told apart from records and how the wait ends when the process dies.
4. A request file outside the base is taken along. `run --worktree` with a request file that the base commit does not hold puts it into the worktree by the engine and records its digest and origin; the run's branch says which commit holds it; a file that would overwrite another one is refused before any spend.
5. Settings given at the start hold for the thread: a `--set` of `run` is in force on every later resume without being repeated, unless the resume names the key again; `status` shows where a value came from. If this is so today, the spec sentence and a test show it and the skill says it.
   A ruling given at a map's item applies to the unit it was given at, so to every later item of it, and to every later unit, whatever decision it came with; the answer to the resume names the units it reaches.
6. Everything above works for a person, an agent and a pipeline alike and appears in the help with one example each; the operate skill uses it.
7. Tests, generic and model-free, each failing at the base: a stop with a reason and a text read back by the loop's evidence; an agent's stop with no reason (refused, the run goes on); a resume in the exit pass (answered once) and at a live unit (refused); a dead process in the exit pass; a request file outside the base, and one that collides; a setting over two resumes. No test starts a live model session or pins a fixed change note id.
8. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: one note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`, next free id at the run's base, for a user: a stop can say why, a resume waits until a pause can be answered, and a run takes its request file along; `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

Must not run beside: `op1`, or a run that edits `run/runner.py` or `cli/main.py`.
