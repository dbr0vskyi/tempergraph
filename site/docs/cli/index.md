# CLI reference

The `tempergraph` command drives everything the engine does: it starts and answers runs, reads their state, authors and upgrades workflows, and improves them over time. In Claude Code you rarely type it yourself, because the `run` skill and the others call it for you; this reference is for driving runs yourself and for scripts.

`tempergraph --help` prints the same list of verbs, and `tempergraph <verb> --help` the options of one verb. `tempergraph help --json` prints the whole tree as one JSON document.

## Conventions

- A thread is named `<workflow>/<task id>` (for example `doc-refresh/t1`) or by its alias. A bare task id is refused with the threads it could mean.
- `--json` gives machine-readable output, for scripts and agents.
- `--state-root <dir>`, given before the verb, names where runs keep their state. Without it, the state goes to `.tempergraph/` in the folder you start in, or the nearest one above it.

## Exit codes

| Exit | Meaning | What to do |
|---|---|---|
| 0 | Finished; every step passed its gate | Read the outcome verdict, cost and branch |
| 2 | Refused; nothing ran or was spent | Follow the message; `run --check` shows the same refusal |
| 3 | Paused for a person | Decide, then [resume](resume.md) |
| 4 | Stopped or drained | Resume with the command the message gives |
| 5 | Retries spent, a run's own timeout, loop budget or infrastructure failure (never a `wait`'s time limit) | Not a success. Read the logs, then rerun or fix the workflow |
| 124 | A `wait` timed out with a thread still running; no run failed | Wait again, or read the thread with `status` |
| 127 | Engine not installed | See [Getting started](../getting-started) |
