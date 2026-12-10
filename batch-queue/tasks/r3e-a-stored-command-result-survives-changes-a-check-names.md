A check may name workspace paths that do not count when a stored command result is looked up, a result recorded at the base commit is shared by the units of a thread, and each check's record says which commands were run, reused or killed (issue: #189, engine slice `r3e`; related #535, #347)

Ready (2026-12-10), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository. This is the engine half of the older request `r3-suite-reuse` (2026-12-01), measured again on trunk and split before launch; the workflow package's half is the separate request `r3p`, written after this lands: nothing of a package is built, asked about or graded here.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Owner decision of 2026-12-01 (recorded on #189): a check may name paths that do not count for the reuse key; this widens the decision record `a-stored-command-run-is-keyed-on-the-trees-content`. Owner rule since then: an accepted decision record is never rewritten. So the widening is written as a new record that names the older one and what it narrows or widens, with a one-line pointer in the older record; the body of the older record stays as it is.

Known to bear on it, read before the plan:

- `check-contract-and-command-runs.spec.md`: CHK-B13 (a stored run and its key), CHK-B14 (a check's evidence), CHK-B20 (the result at the base commit and its key). `command-limits` specs: CLRD-B1 to CLRD-B11 (a command's limit follows recorded durations; built, not changed here). The command turn specs (a long command waits for the machine's turn; a reused result takes no turn). Decision records `a-stored-command-run-is-keyed-on-the-trees-content` and `a-gate-limit-follows-the-recorded-durations-of-its-commands`.
- The safety of reuse is the point of the key: a result is returned only for the tree it was measured on. Nothing here may return a result for a tree that differs in a file the check did not name.

## Measured

Base: trunk `f81a6bc70`, engine 0.12.0 (unreleased). Paths under `plugins/tempergraph/engine/src/tempergraph/run/`.

- `reuse_key` (`checks.py`, near lines 527 to 549) hashes every tracked or unignored file of the workspace outside the state root. `run()` (near line 206) takes `reuse` and no list of paths to leave out. So a stored result is lost when any file changes, whatever the file is.
- `base_reuse_key` (`checks.py`, near line 516) keys the result at the base commit on the unit and the visit (CHK-B20). The same command at the same base is run again by another unit of the same thread.
- A check's record holds `evidence`, `longer_limits` and the kill reason. It holds no count of the commands asked for, no digest of their list and no per-command state.
- Four finished threads of one workflow on one machine, 2026-12-09 and 2026-12-10 (run logs; a "suite" is a command of 2,000 to 3,500 s):

| Thread | Suite starts | Seconds in suites | Seconds waited for the machine's turn | Wall seconds |
|---|---|---|---|---|
| A | 9 (2 at the base) | 25,625 | 64 | 31,764 |
| B | 4 | 8,636 | 20,831 | 32,796 |
| C | 5 (1 at the base) | 12,175 | 31,235 | 54,512 |
| D | 0 (short commands only) | 0 | 37,723 | 51,540 |

- In every thread with a suite, a later gate started the suite again after an earlier gate had passed it. Between the two gates the tree differed only in files the run's own bookkeeping wrote: one notes file, and in thread B also 6 generated files renewed after the pass. No stored result was returned in any row. In thread A the later gate also ran the suite at the base commit again (2,150 s), because the base key holds the unit.
- With three or four threads live, each suite start waited 25 to 40 minutes for the machine's turn; one thread waited 2 hours 19 minutes for its first. A repeated suite costs its own seconds and the queue of every other thread behind it.

## Acceptance criteria

1. A check that asks for a stored result may name workspace paths that are no part of the question "has the tree changed". A stored result is then returned when every file outside those paths is as it was when the result was recorded. With no path named, the key and the behaviour are today's, byte for byte, proven by the existing tests unchanged.
2. A result is never returned for a tree that differs in a file outside the named paths, for a command whose stored run failed, was killed or did not finish, or to another thread where today's rules return none. Each is proven by a must-fail fixture through a real run.
3. A result recorded at the run's base commit by one unit's check is returned to another unit's check of the same thread that asks for the same command at the same base commit. A fixture run proves one start for two units.
4. The record of a check, and the stored row, state which paths were left out of the question, and for each command the check asked for whether it was run, reused or killed, with a count and a digest of the list of commands. No argument text is recorded beyond what the log holds today. A fixture proves that two checks with different lists give different digests, and that a reader of the run log can tell a reused result from a run without parsing evidence text.
5. A reused result takes no turn of the machine and no time of the check's limit, as today; the stop document and `status --detail` show a reused command as reused.

The specs state the behaviour within their byte budgets, each new test carries the id of the spec criterion it proves, and the engine test files named below, `ruff check src tests` and `mypy` pass.

The generated files stay as the generators write them. Version numbers and change-note ids are assigned at merge; the engine on trunk is 0.12.0 and unreleased, so the change adds one note, with a human `line` of at most 25 words and a `group`, to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`. Existing assertions change only where criterion 3 changes the base key (a test that pins one start per unit at the base); each is listed in the report with its reason, and a change to any other existing assertion is a finding.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_checks.py tests/test_reuse_key_content.py tests/test_check_at_base.py tests/test_finished_command_rows.py tests/test_contract_tables.py` (add each test file the run creates), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- The paths are an argument of the call that asks for a stored result, given by the check's own code: the engine reads them from no file of the workspace. Whether they are exact paths, prefixes or patterns is the run's choice; the spec states it and what a path that does not exist means.
- The key for criterion 1 is today's key computed over the tree without the named paths; the row keeps the list, so a reader can see what a result did not cover.
- The base key drops the unit and the visit and keeps the thread, the base commit and the command (criterion 3).

## Out of scope

- Which paths a workflow package names, the order of a package's units, and a package's check that a later gate's commands are the earlier gate's (request `r3p`).
- A command's time limit (built: CLRD) and the machine's turn (built).
- Running a gate's commands in a pipeline outside the machine (#535).
- Reuse across threads or across machines beyond today's rules.

Likely files: `engine/src/tempergraph/run/checks.py`, `run/check_worker.py`, the stored-run module, `run/nodes.py` (the check record), `observe/stop_document.py`, `docs/specs/check-contract-and-command-runs.spec.md`, a new decision record with a pointer in `a-stored-command-run-is-keyed-on-the-trees-content`, tests beside them, one change note.

Must not run beside a run that edits `run/checks.py`, `run/check_worker.py` or the check record in `run/nodes.py`. May run beside a package-only run and beside `o2b` (`cli/main.py`, `durability/status.py`).

After it lands (outside the run): request `r3p` makes the workflow package name its notes and renew its generated files before the first gate's commands; the suite starts per thread are then counted over the next 10 runs against the table above and stated on #189 and #277.
