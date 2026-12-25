---
task: op1
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/read-verb-loading.spec.md, plugins/tempergraph/docs/specs/status-lines.spec.md, plugins/tempergraph/docs/specs/partial-log-reads.spec.md, plugins/tempergraph/docs/specs/last-gate-decisions.spec.md, plugins/tempergraph/docs/specs/command-turn-reading.spec.md, plugins/tempergraph/docs/specs/outside-result-reading.spec.md, plugins/tempergraph/docs/specs/local-observability-store.spec.md, plugins/tempergraph/docs/specs/engine-cli.spec.md, plugins/tempergraph/docs/specs/improvement-data.spec.md, plugins/tempergraph/docs/specs/plugin-shell.spec.md]
---

# Plan: read verbs that answer at once and show several threads in a line each

## 0. Hand-off

- Triage note: `docs/tasks/op1.triage.md`; hand-off: `docs/tasks/op1.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/read-verb-loading.spec.md`, `status-lines.spec.md`, `partial-log-reads.spec.md`, `last-gate-decisions.spec.md`, `command-turn-reading.spec.md`, `outside-result-reading.spec.md` (all in the same folder), and the changed behaviours of `local-observability-store.spec.md` (LOS-B8, LOS-B23 to LOS-B26, LOS-AC9, LOS-AC10), `engine-cli.spec.md` (CLI-B12), `improvement-data.spec.md` (IMD-B35 to IMD-B37, IMD-AC13, IMD-AC14) and `plugin-shell.spec.md` (SHL-B22 to SHL-B24, SHL-AC11 to SHL-AC13).
- Extra files opened beyond the reading list, and why: `improve/loop_reads.py` and `improve/proposals.py` lines 150-259 (the holder that IMD-B32 gives `report --loop` and `clusters`, which IMD-B35 to IMD-B37 extend); `run/command_turn.py` in full (the turn and queue files TRR reads); `durability/checkpoint.py` (what imports LangGraph, and that `thread_ids` is one SQL query); `skills/troubleshoot/SKILL.md` (a search: SHL-B22 to SHL-B24 name `run` and `operate` only, so it stays); `tempergraph.commands.json` and `tempergraph.regenerations.json` (verification commands; no regeneration output is touched by this change); `data/changelog/0.14.0.json` (the next free note id); `site/docs/cli/` (no overlay exists for `status`, `why`, `events` or `logs`, so none changes).
- Why this design: the specs already state every behaviour, so the plan orders the work by what each phase needs from the one before: the catalog loads a package on demand (RVL), a thread's short record lets a read of every thread skip a finished thread's checkpoint and run log (LOS), the two outside-call records and the turn read give the line its waits (ORD, TRR), the line form is built on those (STL), then `why --decisions`, the partial log options and the loop's cluster cost, and last the skills, guide, help text and release note. No spec is edited by this plan.

Settled from the hand-off's `Left to the plan` and the triage note's `Detail` row:

- U4, many finished threads: the count tests of LOS-AC10 use 30 finished threads with current short records and one paused thread; those of IMD-AC13 and IMD-AC14 use three workflows of four threads whose findings fall into overlapping clusters. They assert counts of opened files, never seconds.
- The per-verb module table of RVL-AC2 lives in the test: for `events`, `logs` and `status --turn` it forbids `langgraph`, `tempergraph.compiler.graph` and `tempergraph.durability.checkpoint`; `attention` and `status --short` on finished threads forbid the same until a thread is read in full. Packages are counted by wrapping the package loader. `Catalog.specs` becomes a mapping that loads a package on its first access by name and lists registered names without loading, so verbs that use the whole mapping keep working; `_one` and `_no_thread` select through the names, and the thread's workflow is the only name loaded.
- Listing thread ids without the graph library: the thread list reads `SELECT DISTINCT thread_id FROM checkpoints` of each database through `sqlite3` opened read-only, in a module that imports no LangGraph; `thread_ids` stays for callers that hold a saver.
- The short record (LOS-B23 to LOS-B26): written atomically (temporary file, then replace) as the last file of a process's end, with a `schema_version`; a missing, unreadable or later-schema record is "not current" and the thread is read in full (LOS-B25); a thread started before this release has none and is read in full; a thread resumed after it finished gets the record rewritten by its next end; a killed process leaves the old record, which is older than the run log and so not current. "No earlier than the last write to the run log" compares `st_mtime_ns` of the two files, equal counting as current.
- A change after the record (alias, carry marker): the line and `attention` read the alias store and the carry marker at read time, small files that are not the run log, so a finished thread whose carry deletion failed is still listed (CAR-B11).
- `warnings` and `trigger_stale` are facts of the status document, not of a line; the line form shows neither (STL-B6 allows no other fact). Incomplete cost: the line gives the one figure STL-B13 states.
- The left-out line reads `<n> finished threads left out; --finished lists them`.
- `status --turn` on a home folder with no turn file or an unreadable one prints that no run holds the turn and exits 0 (TRR-B1; the turn is free then, TRN-B4).
- TRR-B2 for a waiting run of another state root: the wait start is read from that run's own run log, found from the `run_lock` path of the queue entry by the layout helpers; where the log cannot be found `since` is null.
- `--last` with `--follow` prints the last n records and then each new one; the test pins the output only. `--last` with `--activity` takes the last n activity lines (PLR-B3 says "to `events`"; PLR-B4 refuses only `--record` and `--unit` there).
- `--finished` with the status document or the detail document is accepted and changes nothing (STL-B9 binds it to the line form; STL-B10 does not refuse it).
- STL-AC4 reads "the same facts as its text line" as: for each fact named in STL-B6 the JSON value equals the text value, `cost` giving the reported and estimated figures of which the text shows one (STL-B13).
- Whether the clusters a later ask gets must show an issue the pass has just filed (IMD-B37): the phase starts by reading which fields each call site uses (`autonomy.py` line 144, `filing.py` lines 1040 and 2194, `proposer_brief.py` line 67, `analysis.py` lines 504-514); a kept result serves every ask that reads cluster ids, fingerprints and scores, and the IMD-AC14 test fixes that.
- Two readers at once: the turn and queue files and the short record are written by replace, so a reader sees the old or the new file whole; a short record that a thread's end replaces during a read is taken as not current at worst and read in full.
- The known-record-kinds test gains `outside_wait` (narrated line); LOS-AC1's expected tree gains `short-record.json`; the guide and the help text of `status`, `why`, `events` and `logs` name the new options.
- Review leads of the discovery step, reported and left as they are (this plan edits no spec): the synopsis of CLI-B12 does not list `--short`, `--full`, `--finished`, `--turn` or `why --decisions` (the new specs own them); the CLI-B12 and LOS-B8 sentences are over 500 characters on the base branch.
- Test files not named later and not run by the commands below: none; the verification runs both suites that read spec files or carry spec ids (`plugins/tempergraph/engine/tests/test_spec_budget.py`, `test_spec_form.py`, `test_cli.py`, `test_shell_skills.py`, `test_run_skills.py`, `test_read_only_contract.py`, the loop tests and the temperspec package's spec tests).

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1, AC 10 | A read verb loads at most the package of the thread it reads, none where its answer needs none, and imports no graph-library module when it reads no checkpoint; a test counts packages loaded and names the forbidden modules for each verb | RVL-B1, RVL-B2, RVL-B3, RVL-AC1, RVL-AC2 |
| R2 | AC 2, AC 10 | A thread's last process writes its short record; `attention` and `status` of every thread answer a finished thread from a current record, opening neither its run log nor its checkpoint, and read in full a thread whose record is missing, unreadable or older than the log; a test counts files opened on a store of many finished threads | LOS-B23, LOS-B24, LOS-B25, LOS-B26, LOS-B8, LOS-AC9, LOS-AC10, LOS-AC1 |
| R3 | AC 3, AC 10 | `status` takes any number of selectors and prints one line for each thread with the facts of STL-B4, STL-B13 and STL-B14, the form chosen by `--short`, `--full`, the number of selectors and the terminal; the status document is unchanged behind its options | STL-B1, STL-B2, STL-B3, STL-B12, STL-B4, STL-B13, STL-B14, STL-AC1, STL-AC2, CLI-B12 |
| R4 | AC 3, AC 10 | A line ends with what the thread waits for (a person, a usage limit, the machine's turn with place and holder, an outside source), and `--json` gives the same facts as one small document | STL-B5, STL-B11, STL-B6, STL-AC3, STL-AC4 |
| R5 | AC 3, AC 4, AC 10 | A selector that names no thread among several is named and the others are shown (exit 2); a list leaves out finished threads and says how many with `--finished` named; options that do not fit are refused before any read | STL-B7, STL-B8, STL-B9, STL-B10, STL-AC5, STL-AC6, STL-AC7 |
| R6 | AC 3, AC 10 | `improve backlog` reads each thread's findings, run log and loop log at most once, and a pass of the loop does so and computes a workflow's clusters once however many steps ask | IMD-B35, IMD-B36, IMD-B37, IMD-AC13, IMD-AC14 |
| R7 | AC 5, AC 10 | `why <thread> --decisions` prints the last five gate decisions (a number with `--last`), the left-out count, the line naming `why <thread> --full` and a JSON form | LGD-B1, LGD-B2, LGD-B3, LGD-B4, LGD-B5, LGD-B6, LGD-B7, LGD-AC1, LGD-AC2, LGD-AC3, LGD-AC4 |
| R8 | AC 6 | `events` and `logs` take `--record`, `--unit` and `--last`, with refusals for options that do not apply, and print what they printed before without them | PLR-B1, PLR-B2, PLR-B3, PLR-B4, PLR-AC1, PLR-AC2, PLR-AC3 |
| R9 | AC 7, AC 10 | `status --turn` prints who holds the machine's turn, since when and for which command, and the waiting runs in order, as text and JSON, writing nothing | TRR-B1, TRR-B2, TRR-B3, TRR-B4, TRR-B5, TRR-AC1, TRR-AC2, TRR-AC3, TRR-AC4 |
| R10 | AC 7, AC 10 | A call to an outside source is framed by an `asked` and an `ended` record, the status row names a call that has not ended, and `why` gives each call's closed word | ORD-B1, ORD-B2, ORD-B3, ORD-B4, ORD-AC1, ORD-AC2, ORD-AC3 |
| R11 | AC 8, AC 10 | Every existing document, field and exit code stays, fields are only added, every read verb writes nothing, and the 0.14.0 release note says in 25 words or fewer that reading runs is fast on a large store and one command shows several runs | CLI-B8, CLI-B12, CLI-B15 |
| R12 | AC 9 | The operate and run skills name the four calls, say the engine's files are never read by hand, and ask for a finding on a missing read | SHL-B22, SHL-B23, SHL-B24, SHL-AC11, SHL-AC12, SHL-AC13 |
| R13 | AC 10, AC 11 | Every test is generic and model-free, fails at the base commit unless it guards, starts no live session, measures no seconds and pins no change-note id; each edited spec stays within 30,720 bytes and 400 lines | RVL-AC1, LOS-AC10, STL-AC2, LGD-AC1, TRR-AC1, ORD-AC3 |

## 2. Phases

### Phase 1: Packages and the graph library load on demand

Goal: a read verb loads at most its thread's package, `events` and `logs` load none, and a read that reads no checkpoint imports no graph-library module (R1).
Weight: heavy (refactor)

### Phase 2: The short record and the read of every thread

Goal: a thread's last process writes `short-record.json`, and `attention` and `status` of every thread answer a finished thread from it without opening its run log or checkpoint (R2).
Weight: heavy (many-tests)

### Phase 3: Outside-call records and the read of the turn

Goal: a call to an outside source is announced and closed in the run log, the status row names an open call, `why` gives each call's closed word, and `status --turn` prints the holder and the waiting runs (R9, R10).
Weight: medium

### Phase 4: One line for each thread

Goal: `status` prints one line for each of several threads, as text or one JSON document, with the waits, the left-out line for finished threads and the refusals of options that do not fit (R3, R4, R5).
Weight: heavy (many-tests)

### Phase 5: The last decisions and parts of a log

Goal: `why --decisions` prints a thread's last gate decisions, and `events` and `logs` print only the kinds, unit and last lines asked for (R7, R8).
Weight: medium

### Phase 6: The loop's clusters are read once

Goal: `improve backlog` and one pass of the loop open each thread's record files at most once and compute a workflow's clusters once (R6).
Weight: medium

### Phase 7: Skills, guide, help text and release note

Goal: the operate and run skills, the running guide and the help text name the new calls, and the 0.14.0 note describes them, with nothing existing broken (R11, R12, R13).
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/temperspec-tgraph && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `python .github/check-versions.py --base origin/main --head HEAD`

## 4. Docs to update

- `plugins/tempergraph/skills/operate/SKILL.md`: lines 23-25 call raw files under `.tempergraph/` "the last resort"; SHL-B22 to SHL-B24 name the four calls, forbid a hand read and ask for a finding
- `plugins/tempergraph/skills/run/SKILL.md`: its read-only questions name `status [<thread>]` only; SHL-B22 to SHL-B24 add the four calls, the rule on files and the finding
- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: its command list for `status`, `events` and `logs` lacks the line form, `--turn`, `why --decisions`, `--record`, `--unit` and `--last`
