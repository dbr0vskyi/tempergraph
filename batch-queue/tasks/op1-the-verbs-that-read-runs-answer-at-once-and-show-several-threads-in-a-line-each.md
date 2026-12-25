The verbs that read runs answer at once, whatever is registered and however large the store is, and show several threads in one line each, so that nobody who operates runs, a person or an agent, has a reason to read the engine's files by hand (owner's direction of 2026-12-24; issues: #697; related #247, #352)

Ready (2026-12-24), medium, one run, target 35 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-24). The owner's words, verbatim: "Why you are not using native cli of tempergraph? In case it's not suitable we should make it suitable for us and generic enough for anyone". They asked the same on 2026-12-19. The rest of this file is an agent's: what it did instead of using the verbs, and what it measured. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record.

Known to bear on it, read before the plan: `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B5, B6, B8, B12, B15), `stop-document*.spec.md` (STD, SDF: `why`, `why --full`), `run-detail-*.spec.md` (RDD), `local-observability-store.spec.md`, the specs of `wait` and `attention`, and the code `cli/main.py`, `catalog.py` (`from_registry`), `package/loader.py`, `observe/{stop_document,attention,detail,status*}.py`, `durability/checkpoint.py` (what it imports).

## Measured (the operator's machine, a Raspberry Pi 5 with load 10; 200 threads of one workflow, four registered packages; engine 0.14.0)

| Call | Seconds | Output |
|---|---|---|
| `why <thread>` of a running thread | 8.8 | 57 bytes |
| `status <thread>` | 12.1 | 2 kB |
| `status <thread> --detail --unit <unit>` | 13.7 | 193 kB |
| `logs <thread> --kind check` | 8.3 | 11.7 MB |
| `status` (every thread) | 84 | 419 kB |
| `attention` | 94 | 5.6 kB |
| `improve backlog <workflow>` (351 clusters) | over 200, ended by the caller's limit; the same computation measured alone: 278 | |
| the operator's own script: three threads, state, cost, unit, last record | 0.1 | 3 lines |

- Of 8.6 s of one `why`, 5.0 s load every registered package though the thread belongs to one, and about 2.5 s import the graph library and what it brings, which a read does not use.
- `wait --any` over three threads costs 5 s of processor time in two minutes and is fit for use.
- What the operator's scripts did that no verb does in one call: one line per named thread with state, cost, unit and visit, the last record and its age, and what it waits for; the last few gate decisions with failing criteria without the whole log; the reason an outside result was not used; the order of the threads that wait for the command turn.

## Acceptance criteria

1. A read loads what it needs. A verb that reads one thread loads at most that thread's package, and only where its answer needs the package; a verb that reads no checkpoint does not import the graph library. A test counts packages loaded and names the modules that must not be imported by each read verb, so that it holds on any machine; no test measures seconds.
2. A read of all threads grows with what is live or waiting and not with the history: `attention`, and `status` of every thread, open the run log of a finished thread only when its short record does not exist or is older than the log. A test counts files opened on a store of many finished threads.
3. One line per thread. `status` takes any number of threads and has a short text form, the default for a person at a terminal and for more than one thread: state, reason of the last end, cost so far, unit with visit and attempt, the last record and its age, and, when it waits, for what (a person, a usage limit, the command turn with its place and holder, an outside result). `--json` gives the same fields as one small document. The full documents stay as they are behind their options.
   The same holds for `improve backlog` and for the loop's own use of it: the findings of a finished thread are read once and their part of a cluster is kept or indexed, and a step of the loop that asks for the clusters several times in one pass computes them once.
4. Finished threads are left out of the list of every thread unless asked for; the line that says how many were left out names the option.
5. The last decisions. One call shows the last gate decisions of a thread (unit, attempt, verdict, failing criteria, the first line of each blocker, where it went), a stated number by default with an option for more; for the whole text it names `why --full`.
6. A log can be read in part: `logs` and `events` take the kinds of record, the unit and the last lines wanted; without them they behave as today.
7. The command turn and outside results are readable: who holds the turn, since when, which command, and the whole order of waiting threads; and for a command that asked an outside source, what came of it in its closed word.
8. Nothing existing breaks: every document and exit code stays, fields are only added, every read verb still writes nothing (CLI-B8).
9. The operate and run skills use these calls and say that the engine's files are not read by hand; where a caller still has to, the skill asks them to report the missing read as a finding.
10. Tests, generic and model-free, each failing at the base: the counts of criteria 1 and 2; the line for each state of criterion 3; several threads, an unknown one among them (named, the others shown); the last decisions of a thread with a retry, a send-back and a pause; the turn with three waiters; an outside result not used. No test starts a live model session, measures seconds or pins a fixed change note id.
11. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base. The landing review repeats the table above on the same machine.

Version and notes: one note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`, next free id at the run's base, for a user: reading runs is fast on a large store, and one command shows several runs in a line each; `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

Must not run beside: a run that edits `observe/attention.py`, `observe/detail.py` or `cli/observe_cli.py` (`tel2`, `pa1`, `jm1`): start after they have landed.
