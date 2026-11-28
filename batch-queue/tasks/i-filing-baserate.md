A detector that fires at a fixed rate does not file an issue on its count alone: the pattern rule reads a base rate for four causes and leaves out a check failure the retry repaired (issue: to be filed; the owner files it and its number replaces this note)

A replay of 2026-11-28 on one machine's records gave 12 would-be creates, 4 of them noise from detectors that fire in most runs: `context_bloat` and `idle_burn` were recorded in 18 runs (`batch-queue/loop-automation-gap.md`), `idle_burn` at one unit 15 times in 8 threads and at another 14 times in 13 threads (#189). Such a cause meets "three runs, three requests" in a few days whatever the runs did. The area is the engine only (`plugins/tempergraph`): specs `friction-filing-decisions` (11.6 KB), `friction-causes` (22.2 KB), `self-improvement` (30.5 KB, at its budget: it changes only where it would be false). The engine names no workflow.

What the code does today, on the trunk at `a1474dea`:

- `filing._pattern` (`improve/filing.py:86-108`) counts the threads, distinct requests and machines that recorded a fingerprint with class `fault` in 30 days (SIL-B3, SIL-B46). `filing.decide` files a friction finding with reason `pattern_met` when the count is met and more than half of two or more recorded answers attributed it (SIL-B18), at any confidence; otherwise at a confidence of 0.75 or more with reason `fault` (`improve/filing.py:174-190`).
- `idle_burn` is added for any session with an idle span, `context_bloat` for a turn over 200k tokens or a peak above the last decile of the unit's history, `retry_same_path` for a retry whose overlap with the attempt before is at or over a threshold (`improve/digest.py:427-462`). Each is class `fault`.
- `check_fail:<unit>` is added for every `check` record with result FAIL that is not environmental (`improve/causes.py:319-320`), also when the next attempt of the same visit passed with no pause: the retry loop working as designed.
- A history line holds the fingerprint, the class, the thread, the time, the request digest and the machine; nothing says how many threads of the workflow reached a final exit in the window.

The rule this run builds. A cause of the catalog may be marked `rate`; the four marked are `context_bloat`, `idle_burn`, `retry_same_path` and `check_fail`. For a finding of a `rate` cause the count path of SIL-B18 needs, beside the pattern rule, a share: the threads that recorded the fingerprint in the window divided by the threads of the workflow that reached a final exit in the window. The count path files only when at least `base_rate.min_threads` (6) threads reached a final exit and the share is under `base_rate.max_share` (0.5). The confidence path is unchanged, so a `rate` cause still files when the friction judge attributes it at 0.75 or more.

Acceptance criteria:

1. The cause catalog (`improve/causes.py`) holds a `rate` mark, set for exactly the four causes above; `friction-causes` lists them, and a test fails when a fifth is marked without a spec line.
2. `base_rate.min_threads` (6) and `base_rate.max_share` (0.5) are parameter records in `improve/params.py` with their source ids.
3. The threads of a workflow that reached a final exit in the window are counted from the `loop_summary` records of the state root, each thread once, the exit's own thread included; a thread whose every segment was started by the engine as a trial or a suite is not counted.
4. For a `rate` finding whose pattern rule is met with a majority of answers: with fewer than 6 counted threads the decision is `record` with reason `base_rate_unknown`; with a share of 0.5 or more it is `record` with reason `base_rate`; with a share under 0.5 it is `file` with reason `pattern_met`. A test proves the three with 5, 8 and 8 threads.
5. A `rate` finding whose confidence is at or above `friction.file_confidence` and that the judge attributed files with reason `fault`, whatever its share. A test proves it at a share of 1.0.
6. A finding of a cause without the mark is decided exactly as today: a replay of the fixture runs of `tests/test_friction_replay.py` gives the same decisions and reasons.
7. A `check_fail:<unit>` finding carries `recovered`: true when every failing check of that unit and item in the segment was followed, in the same visit, by a passing check of that unit and item with no pause between; false otherwise. The finding's history line carries it.
8. The pattern rule does not count a history line with `recovered` true, and a finding that is itself `recovered` does not file by the count: its reason is `recovered`, with the counted numbers. A test: three threads with three requests whose check failed once and passed on the retry file nothing; three threads whose check failure ended in a pause file one issue, when the share of criterion 4 allows it.
9. The causes that file by the pattern rule alone (FFD-B7: what a decision answered; SIL-B34: an escape) and `resume_no_progress` (FFD-B8) are not `rate` causes and are decided as today.
10. `loop_result` holds, for a `rate` finding, the counted numbers beside the reason: `threads_with`, `threads_final` and `share` rounded to two places (FFD-B4), and a `would_file` row of a dry run holds the reason.
11. A replay test of 18 fixture threads with distinct requests, in which `context_bloat` and `idle_burn` are recorded in 15 and a third `rate` fingerprint in 4, files nothing for the first two and one issue for the third.
12. The friction judge's prompt and answer format do not change, and no session is added.
13. `friction-filing-decisions.spec.md` states the share rule, the two reasons and `recovered` with their criteria; `friction-causes.spec.md` states the mark; `self-improvement.spec.md` changes only where SIL-B3 or SIL-B18 would be false. Each stays within the spec budget and names no workflow. The guide `improving-workflows` names the three new reasons. Each new test carries the id of the spec criterion it proves.

Out of scope, each named in the report:

- Changing when a detector fires (the idle span length, the context threshold, the overlap threshold) and the class of any cause.
- The per-day cap on new issues (request `i-filing-cap`) and person-filed duplicates (request `i196b`).
- A base rate from the shared store across machines: the share is counted on the state root.
- The outcome lens, review observations (SIL-B16) and the proposer's backlog ranking.
- Fitting the two parameters from data: they are defaults with provenance `default_no_data`.

Order and collisions: `improve/filing.py` (`decide`, `_pattern`) is also edited by `i196b` and `i-filing-cap` (`file`); `improve/causes.py` by no other request of this batch. Run the three filing requests one after the other.

Likely files: `plugins/tempergraph/engine/src/tempergraph/improve/causes.py`, `improve/filing.py`, `improve/params.py`, `improve/record.py` (the history line), `improve/child.py` (the thread count handed to `decide`), tests beside `tests/test_friction_causes.py`, `tests/test_friction_replay.py`, the specs and the guide above. No file of a workflow package.
