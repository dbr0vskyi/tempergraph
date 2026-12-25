# Triage: op1

## Task

`batch-queue/tasks/op1-the-verbs-that-read-runs-answer-at-once-and-show-several-threads-in-a-line-each.md`: the engine's read verbs answer fast on a large store and `status` shows several threads in one line each, so nobody has a reason to read the engine's files by hand (issues #697, #247, #352).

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

## Intent

- Goal: a person or an agent who operates runs gets every answer they need from the engine's verbs, fast on a large store, with several threads at a glance, and never reads the engine's files by hand.
- In scope: lazy loading of packages and the graph library by read verbs; skipping logs of finished threads through short records; a one-line `status` form for many threads (text and `--json`); leaving finished threads out of the all-threads list; last gate decisions of a thread; partial reads of `logs` and `events`; readable command turn and outside results; computing `improve backlog` clusters once and keeping per-thread findings; the operate and run skills; a changelog note for 0.14.0; specs with criteria.
- Out of scope: measuring seconds in any test; changing existing documents, fields or exit codes; any workflow-specific name in engine source or tests; new write behaviour of read verbs; the landing review's table repeat (made by the landing review, not a step).
- Assumptions:
  - A1: the engine's generic rule (EWB) holds, so no package, unit or criterion name is typed in source or tests. If wrong: tests fail the suite's identifier check.
  - A2: "the short record" of criterion 2 is an existing per-thread summary in the observability store. If wrong: a new record must be specified and written, which widens the change.
  - A3: the option name that lists finished threads is chosen by the run. If wrong: a later rename breaks scripts that adopted it.
  - A4: the run starts after `tel2`, `pa1` and `jm1` have landed, as the task says. If wrong: edits to `observe/attention.py`, `observe/detail.py` and `cli/observe_cli.py` collide.

## Existing documents

- `plugins/tempergraph/docs/specs/engine-cli.spec.md`: CLI-B5, B6, B8, B12, B15, B29 cover the read verbs, read-only rule, status/events/logs/wait, machine output and unknown selectors; none states lazy loading, a multi-thread line form, a finished-thread filter or partial log reads.
- `plugins/tempergraph/docs/specs/stop-document.spec.md` and `stop-document-full.spec.md`, `stop-document-attempt-history.spec.md`: `why` and `why --full`; attempt history is not a last-decisions call.
- `plugins/tempergraph/docs/specs/run-detail-document.spec.md`, `run-detail-reading.spec.md`: the full detail document stays as it is.
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md`: the store and its records; whether it holds a short record per thread is read in discovery.
- `plugins/tempergraph/docs/specs/wait-verb.spec.md`: `wait` is fit for use and stays.
- `plugins/tempergraph/docs/specs/command-turns.spec.md`, `command-turn-queue.spec.md`, `command-turn-holds.spec.md`: the turn, its queue and holders; a read of them is not stated.
- `plugins/tempergraph/docs/specs/self-improvement.spec.md`, `improvement-proposals.spec.md`: the loop and `improve backlog` clustering.
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: architectural (EWB).

## Architectural behaviours

- EWB-B2: meets. The task is generic and names no identifier a package declares; tests make their own fixtures.
- EWB-B6: meets. The operator's need becomes a mechanism any workflow can use.

## Uncertainties

- U1 names: what is the option that lists finished threads, and the option for the number of decisions and for log parts? Shapes the names that specs and skills state. Route: docs
- U2 existing behaviour: does a short record per thread exist today, and how does `status` of every thread pick state now? Shapes whether criterion 2 needs a new record. Route: code
- U3 existing behaviour: which modules does each read verb import today, and which need the package? Shapes the module list the test names for criterion 1. Route: code
- U4 limits: what is "many finished threads" and the default number of last decisions? Detail the plan can settle. Route: plan
- U5 data: how does a command that asked an outside source keep its closed word, and where does the turn's holder and since-time live? Shapes the fields of criterion 7. Route: code
- U6 scope: "the loop's own use" of `improve backlog` (criterion 3) names no call site. Shapes which step of the loop changes. Route: code

## Gaps

- G1 spec gap: lazy loading of packages and of the graph library by read verbs. Owner spec `plugins/tempergraph/docs/specs/engine-cli.spec.md`. Searched the specs for "lazy", "import", "graph library": nothing states it. Findable
- G2 spec gap: a read of all threads opens a finished thread's log only when its short record is missing or older. Owner spec `plugins/tempergraph/docs/specs/local-observability-store.spec.md`. Searched for "short record": nothing about the read path. Findable
- G3 spec gap: one line per thread, `status` with many threads, text and `--json` forms, finished threads left out with a counted line. Owner spec `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B12 covers `status` only for one thread or all). Searched for "one line", "left out": nothing. Findable
- G4 spec gap: the last gate decisions of a thread in one call. Owner spec `plugins/tempergraph/docs/specs/stop-document.spec.md`. Searched for "last decisions", "gate decisions": no call states it. Findable
- G5 spec gap: partial reads of `logs` and `events` by kind, unit and last lines. Owner spec `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B12). Searched for "--kind", "--unit": nothing found that states the combination. Findable
- G6 spec gap: reading the command turn (holder, since, command, order of waiters) and the closed word of an outside result. Owner spec `plugins/tempergraph/docs/specs/command-turns.spec.md`. Searched for "holder", "order of waiting": the queue exists, a read of it is not stated. Findable
- G7 spec gap: `improve backlog` and the loop compute clusters once per pass and keep each finished thread's part. Owner spec `plugins/tempergraph/docs/specs/self-improvement.spec.md`. Searched for "backlog", "cluster": no rule on cost. Findable
- G8 spec gap: the operate and run skills say the engine's files are not read by hand and ask for a finding on a missing read. Owner spec `plugins/tempergraph/docs/specs/engine-cli.spec.md`; the skill text is read in discovery. Searched specs for "by hand": nothing. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
