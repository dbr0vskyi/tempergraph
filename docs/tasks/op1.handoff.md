# Hand-off: op1

## Problem

The engine's read verbs load every registered package and the graph library for any answer, read the checkpoint of every thread in a list, and give no short answer for several threads, for the last gate decisions, for a part of a log, for the machine's turn or for what came of an outside source. Discovery states each of those as behaviours with criteria: what a read loads, a short record of each thread, a line form of `status`, `why --decisions`, `--record`, `--unit` and `--last` for `events` and `logs`, `status --turn`, the records and words of outside calls, a cost rule for the loop's clusters, and the skills' rules on files that are never read by hand. Nothing here changes a document, field or exit code that exists; fields and options are only added.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/read-verb-loading.spec.md` (RVL-B1, RVL-B2, RVL-B3; RVL-AC1, RVL-AC2)
- G2: `plugins/tempergraph/docs/specs/local-observability-store.spec.md` (LOS-B23, LOS-B24, LOS-B25, LOS-B26; LOS-AC9, LOS-AC10)
- G3: `plugins/tempergraph/docs/specs/status-lines.spec.md` (STL-B1 to STL-B14; STL-AC1 to STL-AC7), with the synopsis of `status` in `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B12) changed to name several selectors and the line form
- G4: `plugins/tempergraph/docs/specs/last-gate-decisions.spec.md` (LGD-B1 to LGD-B7; LGD-AC1 to LGD-AC4)
- G5: `plugins/tempergraph/docs/specs/partial-log-reads.spec.md` (PLR-B1 to PLR-B4; PLR-AC1 to PLR-AC3)
- G6: `plugins/tempergraph/docs/specs/command-turn-reading.spec.md` (TRR-B1 to TRR-B5; TRR-AC1 to TRR-AC4) for the turn, and `plugins/tempergraph/docs/specs/outside-result-reading.spec.md` (ORD-B1 to ORD-B4; ORD-AC1 to ORD-AC3) for outside results
- G7: `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B35, IMD-B36, IMD-B37; IMD-AC13, IMD-AC14)
- G8: `plugins/tempergraph/docs/specs/plugin-shell.spec.md` (SHL-B22, SHL-B23, SHL-B24; SHL-AC11, SHL-AC12, SHL-AC13)

## Uncertainties closed

- U1: Assumed: the options are named here, because no spec, guide or task names them and the triage note (A3) leaves the choice to the run: `--short`, `--full`, `--finished` and `--turn` for `status`; `--decisions` and `--last` for `why`; `--record`, `--unit` and `--last` for `events` and `logs`. `--kind` of `logs` already names a log file (`plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py`, lines 21-23), so the record kind took `--record`; `--all` was not taken because `--all-roots` abbreviates to it (`plugins/tempergraph/engine/src/tempergraph/cli/main.py`, line 223). If wrong: a rename in the specs that name them, in the two skills and in any script that adopted a name
- U2: Answered: no short record exists in the read path. `status` builds each row from the checkpoint, `exit.json`, `lineage.json`, `loop.jsonl`, the alias and the carry marker, and opens `run.jsonl` only for a running thread that holds its lock (`plugins/tempergraph/engine/src/tempergraph/durability/status.py`, lines 162-260); `attention` opens `run.jsonl` only for a paused thread with gates or a lost runner (`plugins/tempergraph/engine/src/tempergraph/observe/attention.py`, lines 29-83). The triage assumption A2 is wrong, so LOS-B23 to LOS-B26 specify a new record, `short-record.json`, that a thread's last process writes and that a read of every thread uses. The row of the status document holds fields that change after a thread ends, such as `registered_version`, `reruns`, `alias` and `carry` (same file, lines 141-159, 238-257), so the record answers the line form and `attention` in full (LOS-B26) and keeps the run log of a finished thread closed for every form of `status` (LOS-B24); the status document itself is built as it is today
- U3: Answered: `main()` builds the catalog with `from_registry()` for every verb but `help`, `aggregate` and `supervision hook|log|close` (`plugins/tempergraph/engine/src/tempergraph/cli/main.py`, lines 1669-1671), which loads each registered package (`plugins/tempergraph/engine/src/tempergraph/catalog.py`, lines 74-95); `_one` selects through `env.catalog.specs` (`plugins/tempergraph/engine/src/tempergraph/cli/main.py`, lines 1080-1088); `plugins/tempergraph/engine/src/tempergraph/compiler/graph.py` (lines 19-21) and `plugins/tempergraph/engine/src/tempergraph/durability/checkpoint.py` (line 19) import LangGraph at module level and `plugins/tempergraph/engine/src/tempergraph/durability/status.py` imports the checkpoint module (line 24), so `events` and `logs`, which read no checkpoint, still import the library through `_one`. A read needs the package where it builds the observer graph from the spec (`plugins/tempergraph/engine/src/tempergraph/durability/status.py`, lines 45-51): `status`, `status --detail`, `why`, `facts` and `wait`; `events` and `logs` use only the thread's name (`plugins/tempergraph/engine/src/tempergraph/cli/main.py`, lines 1176-1208; `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py`, lines 109-144). RVL-B1 to RVL-B3 state the rule and leave the per-verb table of modules to the test
- U5: Answered: the holder lives in `locks/command-turn/turn.json` of the home folder, which holds `thread`, `run_lock`, `runner_pid`, `token`, `tokens`, `prefix` and `since` (`plugins/tempergraph/engine/src/tempergraph/run/command_turn.py`, lines 1-11, 272-274); the order of waiters is `queue.json` beside it, whose entries hold a thread, a run lock and waiters with `token`, `pid` and `seq` only (same file, lines 198, 285-291), so a waiter's command prefix and the start of its wait come from its own run log (`open_wait`, same file, lines 366-406). The closed word is `outside_result` on the run, its stored row and the `check` entry (OCR-B16, OCR-B17 in `plugins/tempergraph/docs/specs/outside-command-results.spec.md`, lines 153-167); `ask` writes no record when a call begins (`plugins/tempergraph/engine/src/tempergraph/run/outside.py`, lines 135-207), so ORD-B1 and ORD-B2 add the two records that a line needs to name the wait
- U6: Answered: `improve backlog` calls `prp.clusters` with no holder (`plugins/tempergraph/engine/src/tempergraph/cli/improve.py`, line 815), and the loop's own calls are at `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` line 144, `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` lines 1040 and 2194 and `plugins/tempergraph/engine/src/tempergraph/improve/proposer_brief.py` line 67, while `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` lines 145 and 208 pass the per-call holder that IMD-B32 relies on (search of `prp.clusters(` under `engine/src/tempergraph`). IMD-B35 to IMD-B37 state the cost per call of `improve backlog` and per pass of the loop (one `loop_summary` record, SIL-B22 in `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md`) and name no step; which call sites change is the plan's

## Changed documents

- `plugins/tempergraph/docs/specs/read-verb-loading.spec.md`: new
- `plugins/tempergraph/docs/specs/status-lines.spec.md`: new
- `plugins/tempergraph/docs/specs/partial-log-reads.spec.md`: new
- `plugins/tempergraph/docs/specs/last-gate-decisions.spec.md`: new
- `plugins/tempergraph/docs/specs/command-turn-reading.spec.md`: new
- `plugins/tempergraph/docs/specs/outside-result-reading.spec.md`: new
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md`: `short-record.json` added to the list of LOS-B8, and LOS-B23, LOS-B24, LOS-B25, LOS-B26, LOS-AC9 and LOS-AC10 added
- `plugins/tempergraph/docs/specs/engine-cli.spec.md`: CLI-B12 names `status [selector…]` and says that `status` prints one line for each thread beside the status document and the detail document
- `plugins/tempergraph/docs/specs/improvement-data.spec.md`: IMD-B35, IMD-B36, IMD-B37, IMD-AC13 and IMD-AC14 added, two `Depends on` rows
- `plugins/tempergraph/docs/specs/plugin-shell.spec.md`: SHL-B22, SHL-B23, SHL-B24, SHL-AC11, SHL-AC12 and SHL-AC13 added, four `Depends on` rows
- `plugins/tempergraph/docs/specs/README.md`: one index line for each new spec (the index of the overview's Purpose is kept by hand in this repository)

The sentences of CLI-B12 (791 characters now) and LOS-B8 (1,411 characters now) were over the 500 characters of the spec rule on the base branch. Each edit changes one phrase and splits nothing, so discovery wrote none of that length and the check lists both only as leads; the plan may split them when it touches them.

The `ts-dis-adrpair` leads name pairs of accepted decision records that this run did not touch. Each pair is listed only because an edited spec (`engine-cli.spec.md`, `improvement-data.spec.md`, `local-observability-store.spec.md` or `plugin-shell.spec.md`) already names one record of it. Whether two such records stand beside each other is no gap of this task and no behaviour of this run depends on it, so discovery changed no accepted record and added no pointer line to one.

## Decisions

- The triage note lists no owner decision, so none is answered and none took its default
- The option names of U1 are this step's choice, as the triage note's A3 allows
- A finished thread is a thread whose state is `finished` (CON-B12); a stopped or unfinished thread stays in a list because a person may continue it
- The default number of last decisions is five (LGD-B1), because criterion 5 asks for a stated number and the spec must state it
- A finished thread's part of a cluster is kept for one call of `improve backlog` and for one pass of the loop (IMD-B35, IMD-B36, IMD-B37); criterion 3 allows "kept or indexed" and the kept form changes the least. An index that outlives the call is not specified
- The status document stays the default of a single selector on a pipe and with `--json`, and `--all-roots` keeps printing it, so that no script's document changes (criterion 8); the line form is the default for a terminal and for several selectors (STL-B1, STL-B2)

## Architectural behaviours

- EWB-B2: met. No new spec names a workflow, package, unit or criterion; the placeholders `w`, `a`, `b` stand in and every test makes its own fixtures
- EWB-B6: met. Each need of the operator is a mechanism of the engine that any workflow's threads use: a line form, a short record, a partial read, a turn read and outside-call records

## Inferred behaviours

- STL-B2: the status document stays the default of one selector on a pipe and with `--json`, and `--all-roots` keeps it; read in `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 1115-1167, `_emit` at line 481) and CLI-B15, so that no script's document changes (criterion 8)
- STL-B3, STL-B12: `--short` and `--full`; the pair gives a script a form that does not depend on a terminal, and `--full` is the document that `--json` prints, which criterion 3 calls "the full documents behind their options"
- STL-B10: the refusal of options that do not fit, with `--detail` and `--all-roots` among them; the usage error is CLI-B17, and `status --detail` takes one thread today (`plugins/tempergraph/engine/src/tempergraph/cli/main.py`, lines 1118-1129)
- STL-B9: `--finished` lists what STL-B8 leaves out; criterion 4 asks for an option and names none
- STL-B13: the line gives one figure, the reported total or the estimate marked `~`; OBS-B2 keeps the two apart and criterion 3 asks for "cost so far"
- STL-B14: the newest record of the run log and its age in whole seconds define "the last record and its age" of criterion 3
- STL-B5, STL-B11, STL-B6: several waits of one thread are joined by commas, and `waits` is a list of those items in the JSON document; criterion 3 names the four kinds of wait and no shape
- LOS-B23: the contents of the short record are the facts of the line of criterion 3; read in `plugins/tempergraph/engine/src/tempergraph/durability/status.py` (lines 162-260) for where each fact lives today
- LOS-B26: a checkpoint read grows with the history as a run-log read does, and criterion 2 says that a read of all threads "grows with what is live or waiting and not with the history"; read in `plugins/tempergraph/engine/src/tempergraph/durability/status.py` (lines 162-166), where `row` reads the checkpoint of each thread
- ORD-B1, ORD-B2, ORD-B3: the records that frame a call and the row field; criterion 3 names "an outside result" among what a thread waits for, and `plugins/tempergraph/engine/src/tempergraph/run/outside.py` (lines 135-207) writes nothing when a call begins
- ORD-B4: where `why` shows the closed word, a sibling of STD-B28; criterion 7 asks for the word and names no verb
- TRR-B3, LGD-B5: the JSON documents of `status --turn` and `why --decisions`; CLI-B15 gives machine output a `schema_version` and does not require a JSON form for each verb, and `why`, `events` and `status` already print JSON on `--json` (`plugins/tempergraph/engine/src/tempergraph/cli/main.py`, lines 222, 229, 255)
- TRR-B4: the turn is read with no write and no lock file; read in `plugins/tempergraph/engine/src/tempergraph/run/command_turn.py` (lines 142-148), where `no_live_command` does the same, and CLI-B8
- TRR-B5, PLR-B4, LGD-B7: refusals of options that do not fit, in the way of CLI-B17; no criterion asks for them and each makes a form unambiguous
- PLR-B1, PLR-B2: a word or a unit that no record carries prints nothing and exits 0, the way an unmatched filter reads a log
- LGD-B3: the line that counts the decisions left out; criterion 4 asks for such a line for finished threads and criterion 5 names none for decisions
- LGD-B6: a blocker's text is kept only for the last judged attempt (RDD-B10), so an earlier decision gives its id

## Open questions

- None

## Left to the plan

- U4: what "many finished threads" means for the count tests of LOS-AC10 and IMD-AC13, IMD-AC14; the number of last decisions is fixed at five in LGD-B1
- The per-verb table of modules that must not be imported (RVL-AC2), and how the catalog loads a package on demand where `env.catalog.specs` is read (`plugins/tempergraph/engine/src/tempergraph/cli/main.py` lines 1107, 1136, 1147, `_one`, `_no_thread`)
- How a read of every thread lists thread ids without importing the graph library or reading a checkpoint database, since `_threads` opens each workflow's database (`plugins/tempergraph/engine/src/tempergraph/durability/status.py`, lines 270-276)
- When the short record is written for a thread whose process was killed (none; LOS-B25 reads it in full), for a thread started before this release (none), and for one resumed after it finished (a new end rewrites it); an atomic write; a record of a later schema; the resolution of file times that LOS-B24 compares
- A change after the record that a line shows, such as an alias or a carry marker, and how `attention` still lists a finished thread whose carry deletion failed (CAR-B11)
- How the `warnings` and `trigger_stale` of the status document show in the line form, and what `--turn` reads when the home folder has no turn file or an unreadable one
- The text of the left-out line, and how a line shows an incomplete cost total (OBS-B2 ends a run line with `complete`, `estimated` or `incomplete`; STL-B13 gives one figure)
- What a waiting run of another state root shows for its wait start in TRR-B2, since its run log is found through the `run_lock` path that the queue holds
- Whether `--last` with `--follow` reads the tail of a large file without reading the file whole, and whether a test of the known record kinds needs a line for `outside_wait`
- Whether the clusters a later ask gets in one pass must show an issue the pass has just filed (IMD-B37)
- Two readers at once: a `status --turn` that reads while a run takes the turn, and a thread that ends while `status` reads its record
- LOS-AC1 compares the tree of a fixture run with the layout of LOS-B8, so its expected tree gains `short-record.json`; the guide `plugins/tempergraph/docs/guides/running-workflows.guide.md` and the help text of `status`, `why`, `events` and `logs` name the new options, because the root `CLAUDE.md` asks the guides to stay true to the CLI
- The changelog note for 0.14.0 that the task asks for (`plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`, next free id, `line` within 25 words and 200 characters), the text of both skills (`plugins/tempergraph/skills/operate/SKILL.md` lines 23-25 call raw files "the last resort"), and `.github/check-versions.py`
- The tests of criterion 10 that no criterion above settles: none starts a live model session, measures seconds or pins a change note id

## Reach

- `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 216-230, 253-258, 1080-1098, 1115-1208, 1296-1309, 1645-1675): the parsers of `status`, `events` and `why`, the handlers, `_one` and the catalog built for every verb
- `plugins/tempergraph/engine/src/tempergraph/catalog.py` (lines 29-95): `Catalog.specs` is an eager dict that `from_registry` fills by loading each package
- `plugins/tempergraph/engine/src/tempergraph/durability/status.py` (lines 24-51, 162-305): `row`, `select` and `status`, which every read of a thread passes through
- `plugins/tempergraph/engine/src/tempergraph/observe/attention.py` (lines 29-83): reads the status of every thread, then the run log of a paused or lost thread
- `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` (lines 17-26, 109-144): the parser and handler of `logs`, which `--record`, `--unit` and `--last` extend
- `plugins/tempergraph/engine/src/tempergraph/run/command_turn.py` (lines 1-11, 142-148, 198-297, 366-406): the turn file, the queue file and `open_wait`
- `plugins/tempergraph/engine/src/tempergraph/run/outside.py` (lines 135-207): `ask`, where a call to an outside source begins and ends
- `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 808-818): `improve backlog` asks for the clusters once for each workflow, with no holder
- `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (line 144): asks for the clusters once for each proposal of a pass, with no holder
- `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (lines 1040, 2194): one asks through its own cache of a call, the other asks for each issue it opens
- `plugins/tempergraph/engine/src/tempergraph/improve/proposer_brief.py` (line 67): asks for the clusters with no holder
- `plugins/tempergraph/engine/src/tempergraph/improve/analysis.py` (lines 504-514): asks for one cluster and then for the list, with no holder
- `plugins/tempergraph/engine/src/tempergraph/improve/review.py` (line 298): `prp.saturation` re-reads every finding on each call
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` (lines 145, 208): the calls that pass the per-call holder IMD-B32 relies on
- `plugins/tempergraph/skills/operate/SKILL.md` (lines 8-10, 23-25): the reading rule that SHL-B22 to SHL-B24 change
- `plugins/tempergraph/skills/run/SKILL.md` (lines 20-21, 55-63): the read-only questions that SHL-B22 to SHL-B24 change

## Reading list

- `plugins/tempergraph/docs/specs/read-verb-loading.spec.md` (RVL-B1 to RVL-B3): what a read loads and imports
- `plugins/tempergraph/docs/specs/status-lines.spec.md` (STL-B1 to STL-B14): the forms of `status`, the line, its facts, the waits and the left-out line
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md` (LOS-B8, LOS-B23 to LOS-B26, LOS-AC1, LOS-AC9, LOS-AC10): the short record and the read rules
- `plugins/tempergraph/docs/specs/partial-log-reads.spec.md` (PLR-B1 to PLR-B4): the three log options
- `plugins/tempergraph/docs/specs/last-gate-decisions.spec.md` (LGD-B1 to LGD-B7): `why --decisions`
- `plugins/tempergraph/docs/specs/command-turn-reading.spec.md` (TRR-B1 to TRR-B5): `status --turn`
- `plugins/tempergraph/docs/specs/outside-result-reading.spec.md` (ORD-B1 to ORD-B4): the call records, the row field and the words in `why`
- `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B32, IMD-B35 to IMD-B37): the open-once rule that `report --loop` has and the backlog and the pass get
- `plugins/tempergraph/docs/specs/plugin-shell.spec.md` (SHL-B22 to SHL-B24, SHL-AC11 to SHL-AC13): what the two skills say
- `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B8, CLI-B12, CLI-B15, CLI-B17, CLI-B29): the read-only rule, the synopsis, machine output, usage errors and the refusal of an unknown selector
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
- `plugins/tempergraph/engine/src/tempergraph/run/outside.py` (lines 135-207): where a call begins and ends
- `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 808-818): `improve backlog`
- `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (line 144): the loop's repeated asks for the clusters
- `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (lines 1040, 2194): the filing step's asks for the clusters
- `plugins/tempergraph/skills/operate/SKILL.md` (lines 8-10, 23-25): the text to change for the operator
- `plugins/tempergraph/skills/run/SKILL.md` (lines 20-21, 55-63): the text to change for the run driver
