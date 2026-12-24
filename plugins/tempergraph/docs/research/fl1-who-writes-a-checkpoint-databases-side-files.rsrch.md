# Who writes a checkpoint database's side files while a step runs

## Problem statement

A comparison of the state root taken before and during a check preview saw the files `<workflow>.sqlite-wal` and `<workflow>.sqlite-shm` change. It blocks the question of which process wrote them, the run itself or a reader of the database, and the gap of whether a side file a reader leaves behind counts as state.

## Sources consulted

| Source | Type | Where |
|---|---|---|
| The check preview and its check worker | code | `plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py`, lines 110-156; `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py` |
| The run's writer and the graph invocation | code | `plugins/tempergraph/engine/src/tempergraph/run/runner.py`, lines 453, 522 and 633; `plugins/tempergraph/engine/src/tempergraph/durability/checkpoint.py`, lines 30-61 |
| Durability modes of a graph invocation | docs | https://reference.langchain.com/python/langgraph/pregel/main/Pregel/invoke |
| The format of the write-ahead log and its index | docs | https://www.sqlite.org/walformat.html |
| Write-ahead logging, read-only access | docs | https://www.sqlite.org/wal.html |

## Key findings

### F1 The check preview opens no checkpoint database `supported`

The preview reads its ticket, refreshes the git facts and runs the check in the check worker (`selfcheck.py`, lines 110-156). A search of `selfcheck.py` and `check_worker.py` for `sqlite`, `open_saver` and `open_readonly` finds nothing. A check of a workflow is that workflow's code and may open what it likes; the engine opens no database for it.

### F2 The run holds a writer open and lets the graph save in the background `supported`

The run opens a writer before the graph starts and closes it after the last record of the run (`runner.py`, lines 453 and 633), and invokes the graph with no `durability` argument (line 522). The library documents the default as `async`: "Changes are persisted asynchronously while the next step executes."

### F3 A save of an earlier step can land while a step's session runs `inferred`

From F2: the checkpoint of what ran before a step may still be being written when that step's session, and any preview inside it, has started. Not reproduced.

### F4 A reader never adds to the write-ahead log `inferred`

The sources describe writers appending to the log and readers looking pages up through the index, and an observer's connection is read-only (`checkpoint.py`, lines 47-61). So a new frame in `-wal` is a writer's work.

### F5 A reader may change the log's index `supported`

The format document says a connection updates a read mark, under an exclusive lock, "for the brief moment" it needs to: the index `-shm` can change because a reader read.

### F6 The log's index holds no database content `supported`

"The shm file does not contain any database content and is not required to recover the database following a crash." The log `-wal`, by contrast, "is part of the persistent state of the database" while it holds frames.

### F7 A reader may create the two files `supported`

A database in write-ahead mode is read when the two files exist or can be created in its folder, or when it is opened `immutable`. The engine opens `immutable` when no log is beside the store and `mode=ro` when one is (`checkpoint.py`, lines 53-54).

## Conclusions

1. The change of `-wal` seen beside a preview was written by the run's own writer, not by the preview (F1, F2, F4).
2. A change of `-shm` can come from the writer or from a reader (F5).
3. Comparing the bytes or the records of a live run's database at two moments of one step also sees what the run itself saves in between (F3).
4. A `-shm` file, and a `-wal` file with no frame, hold nothing that the database's records do not (F6, F7).

## Open questions

- How often a background save lands inside a step on a loaded machine: not measured.
