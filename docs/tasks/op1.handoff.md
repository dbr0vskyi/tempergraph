# Hand-off: op1

## Problem

The engine's read verbs load every registered package and the graph library for any answer, read the checkpoint of every thread in a list, and give no short answer for several threads, for the last gate decisions, for a part of a log, for the machine's turn or for what came of an outside source. Discovery states each of those as behaviours with criteria: what a read loads, a short record of each thread, a line form of `status`, `why --decisions`, `--record`, `--unit` and `--last` for `events` and `logs`, `status --turn`, the records and words of outside calls, a cost rule for the loop's clusters, and the skills' rule that the engine's files are not read by hand. Nothing here changes a document, field or exit code that exists; fields and options are only added.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/read-verb-loading.spec.md` (RVL-B1, RVL-B2, RVL-B3; RVL-AC1, RVL-AC2)
- G2: `plugins/tempergraph/docs/specs/local-observability-store.spec.md` (LOS-B23, LOS-B24, LOS-B25; LOS-AC9, LOS-AC10)
- G3: `plugins/tempergraph/docs/specs/status-lines.spec.md` (STL-B1 to STL-B11; STL-AC1 to STL-AC6)
- G4: `plugins/tempergraph/docs/specs/last-gate-decisions.spec.md` (LGD-B1 to LGD-B6; LGD-AC1 to LGD-AC4)
- G5: `plugins/tempergraph/docs/specs/partial-log-reads.spec.md` (PLR-B1 to PLR-B4; PLR-AC1 to PLR-AC3)
- G6: `plugins/tempergraph/docs/specs/command-turn-reading.spec.md` (TRR-B1 to TRR-B5; TRR-AC1 to TRR-AC4) for the turn, and `plugins/tempergraph/docs/specs/outside-result-reading.spec.md` (ORD-B1 to ORD-B4; ORD-AC1 to ORD-AC3) for outside results
- G7: `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B35, IMD-B36, IMD-B37; IMD-AC13, IMD-AC14)
- G8: `plugins/tempergraph/docs/specs/plugin-shell.spec.md` (SHL-B22, SHL-B23; SHL-AC11, SHL-AC12)

## Uncertainties closed

- U1: Assumed: the options are named here, because no spec, guide or task names them and the triage note (A3) leaves the choice to the run: `--short`, `--full`, `--finished` and `--turn` for `status`; `--decisions` and `--last` for `why`; `--record`, `--unit` and `--last` for `events` and `logs`. `--kind` of `logs` already names a log file (`plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py`, lines 21-23), so the record kind took `--record`; `--all` was not taken because `--all-roots` abbreviates to it (`plugins/tempergraph/engine/src/tempergraph/cli/main.py`, line 223). If wrong: a rename in the specs that name them, in the two skills and in any script that adopted a name
- U2: Answered: no short record exists in the read path. `status` builds each row from the checkpoint, `exit.json`, `lineage.json`, `loop.jsonl` and the alias and carry markers, and opens `run.jsonl` only for a running thread that holds its lock (`plugins/tempergraph/engine/src/tempergraph/durability/status.py`, lines 162-260); `attention` opens `run.jsonl` only for a paused thread with gates or a lost runner (`plugins/tempergraph/engine/src/tempergraph/observe/attention.py`, lines 29-83). The triage assumption A2 is wrong, so LOS-B23 to LOS-B25 specify a new record, `short-record.json`, that a thread's last process writes and that a read of every thread uses
- U3: Answered: `main()` builds the catalog with `from_registry()` for every verb but `help`, `aggregate` and `supervision hook|log|close` (`plugins/tempergraph/engine/src/tempergraph/cli/main.py`, lines 1669-1675), which loads each registered package (`plugins/tempergraph/engine/src/tempergraph/catalog.py`, lines 74-95); `_one` selects through `env.catalog.specs` (`plugins/tempergraph/engine/src/tempergraph/cli/main.py`, lines 1080-1088); `plugins/tempergraph/engine/src/tempergraph/compiler/graph.py` (lines 19-21) and `plugins/tempergraph/engine/src/tempergraph/durability/checkpoint.py` (line 19) import LangGraph at module level and `plugins/tempergraph/engine/src/tempergraph/durability/status.py` imports the checkpoint module (lines 24-31), so `events` and `logs`, which read no checkpoint, still import the library through `_one`. A read needs the package where it builds the observer graph from the spec (`plugins/tempergraph/engine/src/tempergraph/durability/status.py`, lines 45-51): `status`, `status --detail`, `why`, `facts` and `wait`; `events` and `logs` use only the thread's name (`plugins/tempergraph/engine/src/tempergraph/cli/main.py`, lines 1176-1208; `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py`, lines 109-144). RVL-B1 to RVL-B3 state the rule and leave the per-verb table of modules to the test
- U5: Answered: the holder lives in `locks/command-turn/turn.json` of the home folder, which holds `thread`, `run_lock`, `runner_pid`, `token`, `tokens`, `prefix` and `since` (`plugins/tempergraph/engine/src/tempergraph/run/command_turn.py`, lines 1-11, 272-274); the order of waiters is `queue.json` beside it, whose entries hold a thread, a run lock and waiters with `token`, `pid` and `seq` only (same file, lines 198, 285-291), so a waiter's command prefix and the start of its wait come from its own run log (`open_wait`, same file, lines 366-406). The closed word is `outside_result` on the run, its stored row and the `check` entry (OCR-B16, OCR-B17 in `plugins/tempergraph/docs/specs/outside-command-results.spec.md`, lines 153-167); `ask` writes no record when a call begins (`plugins/tempergraph/engine/src/tempergraph/run/outside.py`, lines 135-203), so ORD-B1 and ORD-B2 add the two records that a line needs to name the wait
- U6: Answered: `improve backlog` calls `prp.clusters` with no holder, and the loop's own calls are at `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` line 144, `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` lines 1040 and 2194 and `plugins/tempergraph/engine/src/tempergraph/improve/proposer_brief.py` line 67, while `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` lines 145 and 208 pass the per-call holder that IMD-B32 relies on (search of `clusters(` under `improve/`). IMD-B35 to IMD-B37 state the cost per call of `improve backlog` and per pass of the loop (one `loop_summary` record, HLF-B14 in `plugins/tempergraph/docs/specs/loop-held-findings.spec.md`, line 137) and name no step; which call sites change is the plan's

## Changed documents

- `plugins/tempergraph/docs/specs/read-verb-loading.spec.md`: new
- `plugins/tempergraph/docs/specs/status-lines.spec.md`: new
- `plugins/tempergraph/docs/specs/partial-log-reads.spec.md`: new
- `plugins/tempergraph/docs/specs/last-gate-decisions.spec.md`: new
- `plugins/tempergraph/docs/specs/command-turn-reading.spec.md`: new
- `plugins/tempergraph/docs/specs/outside-result-reading.spec.md`: new
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md`: LOS-B23, LOS-B24, LOS-B25, LOS-AC9 and LOS-AC10 added
- `plugins/tempergraph/docs/specs/improvement-data.spec.md`: IMD-B35, IMD-B36, IMD-B37, IMD-AC13 and IMD-AC14 added, two `Depends on` rows
- `plugins/tempergraph/docs/specs/plugin-shell.spec.md`: SHL-B22, SHL-B23, SHL-AC11 and SHL-AC12 added, four `Depends on` rows
- `plugins/tempergraph/docs/specs/README.md`: one index line for each new spec (the overview keeps this index by hand)

## Decisions

- The triage note lists no owner decision, so none is answered and none took its default
- The option names of U1 are this step's choice, as the triage note's A3 allows
- A finished thread is a thread whose state is `finished` (CON-B12); a stopped or unfinished thread stays in a list because a person may continue it
- The default number of last decisions is five (LGD-B1), because criterion 5 asks for a stated number and the spec must state it

## Architectural behaviours

- EWB-B2: met. No new spec names a workflow, package, unit or criterion; the placeholders `w`, `a`, `b` stand in and every test makes its own fixtures
- EWB-B6: met. Each need of the operator is a mechanism of the engine that any workflow's threads use: a line form, a short record, a partial read, a turn read and outside-call records

## Inferred behaviours

- STL-B2: the status document stays the default of a single selector on a pipe; read in `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 1115-1167, `_emit` at line 481) and CLI-B15, so that no script's document changes (criterion 8)
- STL-B3, STL-B10: `--short` and `--full` and the refusal of two forms together; the pair gives scripts a form that does not depend on a terminal (CLI-B17 for the usage error)
- STL-B9: `--finished` lists what STL-B8 leaves out; criterion 4 asks for an option and names none
- LOS-B23: the contents of the short record are the facts of the line of criterion 3; read in `plugins/tempergraph/engine/src/tempergraph/durability/status.py` (lines 162-260) for where each fact lives today
- ORD-B1, ORD-B2, ORD-B3: the records that frame a call and the row field; criterion 3 names "an outside result" among what a thread waits for, and `plugins/tempergraph/engine/src/tempergraph/run/outside.py` (lines 135-203) writes nothing when a call begins
- ORD-B4: where `why` shows the closed word, a sibling of STD-B28; criterion 7 asks for the word and names no verb
- TRR-B4: the turn is read with no write and no lock file; read in `plugins/tempergraph/engine/src/tempergraph/run/command_turn.py` (lines 142-148), where `no_live_command` does the same, and CLI-B8
- TRR-B5, PLR-B4, LGD-B6: refusals of options that do not fit, in the way of CLI-B17; no criterion asks for them and each makes a form unambiguous
- LGD-B5: a blocker's text is kept only for the last judged attempt (RDD-B10), so an earlier decision gives its id

## Open questions

- Is a finished thread's part of a cluster kept for later calls (an index that outlives the call), or only for one call of `improve backlog` and one pass of the loop? Options: a) for one call and one pass (IMD-B35, IMD-B36, IMD-B37); b) an index written when a thread's findings are recorded, which needs a second writer. Until answered: a
- Do a stopped or an unfinished thread count as finished for the left-out list of STL-B8? Options: a) no, only the state `finished`; b) yes, every thread that is not running or paused. Until answered: a

## Left to the plan

- CLI-B12 (`plugins/tempergraph/docs/specs/engine-cli.spec.md`, line 161) names `status [selector]` and says `status` prints the status document or one thread's detail document, while STL-B1 to STL-B3 add several selectors and the line form; discovery left it alone because its sentence is over 700 characters, over the 500 of the spec rule, the spec has 208 bytes under its limit, and an edit would make it a sentence discovery wrote. STL's Purpose names CLI-B12 as the behaviour it adds to. The plan rewords the synopsis to `status [selector…]` and names the line form when it splits that sentence
- LOS-B8 (`plugins/tempergraph/docs/specs/local-observability-store.spec.md`, line 49) lists the files of a run folder and does not name `short-record.json`; discovery left it alone because its sentence is over 1,300 characters, and LOS-B23 names the file and its folder. The plan adds the file to the list when it splits that sentence
- U4: what "many finished threads" means for the count test of LOS-AC10 and the loop tests; the number of last decisions is fixed at five in LGD-B1
- The per-verb table of modules that must not be imported (RVL-AC2), and how the catalog loads a package on demand where `env.catalog.specs` is read (`plugins/tempergraph/engine/src/tempergraph/cli/main.py` lines 1107, 1136, 1147, `_one`, `_no_thread`)
- How a read of every thread lists thread ids without importing the graph library or reading a checkpoint database, since `_threads` opens each workflow's database (`plugins/tempergraph/engine/src/tempergraph/durability/status.py`, lines 270-276)
- When the short record is written for a thread whose process was killed (none; LOS-B25 reads it in full), for a thread started before this release (none), and for one resumed after it finished (a new end rewrites it); an atomic write; a record of a later schema
- A change after the record that a line shows, such as an alias or a carry marker, and how `attention` still lists a finished thread whose carry deletion failed (CAR-B11)
- How `--all-roots`, the `warnings` and `trigger_stale` of the status document combine with the line form, and what `--turn` reads when the home folder has no turn file or an unreadable one
- The text of the left-out line, the unit of `age_s`, the figure of `cost` for an incomplete total, and `waits` when a wait has no place or no holder (DUR-B21)
- What a waiting run of another state root shows for its wait start in TRR-B2, since its run log is found through the `run_lock` path that the queue holds
- Whether `--last` with `--follow` reads the tail of a large file without reading the file whole, and whether a test of the known record kinds needs a line for `outside_wait`
- Whether the clusters a later ask gets in one pass must show an issue the pass has just filed (IMD-B37)
- Two readers at once: a `status --turn` that reads while a run takes the turn, and a thread that ends while `status` reads its record
- The changelog note for 0.14.0 that the task asks for (`plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`, next free id, `line` within 25 words and 200 characters), the text of both skills (`plugins/tempergraph/skills/operate/SKILL.md` lines 23-25 call raw files "the last resort"), and `.github/check-versions.py`
- The tests of criterion 10 that no criterion above settles: none starts a live model session, measures seconds or pins a change note id

## Reach

- `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 216-230, 253-258, 1080-1098, 1115-1208, 1296-1309, 1645-1675): the parsers of `status`, `events` and `why`, the handlers, `_one` and the catalog built for every verb
- `plugins/tempergraph/engine/src/tempergraph/catalog.py` (lines 29-95): `Catalog.specs` is an eager dict that `from_registry` fills by loading each package
- `plugins/tempergraph/engine/src/tempergraph/durability/status.py` (lines 24-51, 162-305): `row`, `select` and `status`, which every read of a thread passes through
- `plugins/tempergraph/engine/src/tempergraph/observe/attention.py` (lines 29-83): reads the status of every thread, then the run log of a paused or lost thread
- `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` (lines 17-26, 109-144): the parser and handler of `logs`, which `--record`, `--unit` and `--last` extend
- `plugins/tempergraph/engine/src/tempergraph/run/command_turn.py` (lines 1-11, 142-148, 198-297, 366-406): the turn file, the queue file and `open_wait`
- `plugins/tempergraph/engine/src/tempergraph/run/outside.py` (lines 135-203): `ask`, where a call to an outside source begins and ends
- `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (line 144): asks for the clusters once for each proposal of a pass, with no holder
- `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (lines 1040, 2194): one asks through its own cache of a call, the other asks for each issue it opens
- `plugins/tempergraph/engine/src/tempergraph/improve/proposer_brief.py` (line 67): asks for the clusters with no holder
- `plugins/tempergraph/engine/src/tempergraph/improve/analysis.py` (lines 504-514): asks for one cluster and then for the list, with no holder
- `plugins/tempergraph/engine/src/tempergraph/improve/review.py` (line 298): `prp.saturation` re-reads every finding on each call
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` (lines 145, 208): the calls that pass the per-call holder IMD-B32 relies on
- `plugins/tempergraph/skills/operate/SKILL.md` (lines 8-10, 23-25): the reading rule that SHL-B22 and SHL-B23 change
- `plugins/tempergraph/skills/run/SKILL.md` (lines 20-21, 55-63): the read-only questions that SHL-B22 and SHL-B23 change

## Reading list

- `plugins/tempergraph/docs/specs/read-verb-loading.spec.md` (RVL-B1 to RVL-B3): what a read loads and imports
- `plugins/tempergraph/docs/specs/status-lines.spec.md` (STL-B1 to STL-B11): the line form, its forms and facts, the left-out line
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md` (LOS-B8, LOS-B23 to LOS-B25, LOS-AC9, LOS-AC10): the short record and the read rule
- `plugins/tempergraph/docs/specs/partial-log-reads.spec.md` (PLR-B1 to PLR-B4): the three log options
- `plugins/tempergraph/docs/specs/last-gate-decisions.spec.md` (LGD-B1 to LGD-B6): `why --decisions`
- `plugins/tempergraph/docs/specs/command-turn-reading.spec.md` (TRR-B1 to TRR-B5): `status --turn`
- `plugins/tempergraph/docs/specs/outside-result-reading.spec.md` (ORD-B1 to ORD-B4): the call records, the row field and the words in `why`
- `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B32, IMD-B35 to IMD-B37): the open-once rule that `report --loop` has and the backlog and the pass get
- `plugins/tempergraph/docs/specs/plugin-shell.spec.md` (SHL-B22, SHL-B23, SHL-AC11, SHL-AC12): what the two skills say
- `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B8, CLI-B12, CLI-B15, CLI-B29): the read-only rule, the synopsis that the plan rewords, machine output and the refusal of an unknown selector
- `plugins/tempergraph/docs/specs/durability-and-resume.spec.md` (DUR-B4, DUR-B11, DUR-B13, DUR-B21, DUR-B22): the status row that the line is built from
- `plugins/tempergraph/docs/specs/stop-document.spec.md` (STD-B6, STD-B10, STD-B13, STD-B14, STD-B28): the stop document that `--decisions` and ORD-B4 sit beside
- `plugins/tempergraph/docs/specs/run-detail-document.spec.md` (RDD-B9, RDD-B10, RDD-B25): the gate, route target and blockers of an attempt
- `plugins/tempergraph/docs/specs/command-turn-queue.spec.md` (TRQ-B1, TRQ-B3, TRQ-B6): the order of waiters and their records
- `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B5, OCR-B14, OCR-B16, OCR-B17): when a source is asked and the closed words
- `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 216-230, 1080-1098, 1115-1208, 1645-1675): parsers, `_one`, handlers and the catalog
- `plugins/tempergraph/engine/src/tempergraph/catalog.py` (lines 29-95): the eager catalog
- `plugins/tempergraph/engine/src/tempergraph/durability/status.py` (lines 24-51, 162-305): `row`, `select` and `status`
- `plugins/tempergraph/engine/src/tempergraph/observe/attention.py` (lines 29-83): the read of every thread for `attention`
- `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` (lines 17-26, 109-144): `logs`
- `plugins/tempergraph/engine/src/tempergraph/run/command_turn.py` (lines 142-148, 198-297, 366-406): the turn and queue files and `open_wait`
- `plugins/tempergraph/engine/src/tempergraph/run/outside.py` (lines 135-203): where a call begins and ends
- `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (line 144): the loop's repeated asks for the clusters
- `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (lines 1040, 2194): the filing step's asks for the clusters
- `plugins/tempergraph/skills/operate/SKILL.md` (lines 8-10, 23-25): the text to change for the operator
- `plugins/tempergraph/skills/run/SKILL.md` (lines 20-21, 55-63): the text to change for the run driver
