A thread that continues an earlier thread after a caller adjusted the task outside the run starts from the adjusted request on the earlier thread's branch, names that thread and the adjustment, lists a criterion left out as not met and counts it per run, and no resume, rerun or rewind accepts a changed task (issue: #402; engine slice `h2c` of `h2a2`; D43; related #322, #359)

Ready (2026-12-13), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow and the engine does not read the text of a request. The engine half `h2e` has landed (trunk `4b8ab2c96`); the package half `h2p` is not built, asked about or graded here. A criterion of the task is, to the engine, a label the caller gives with a reason.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

## The owner's decisions (D42 and D43, 2026-12-05)

Owner's words: "Correct, we can change it by person or agent, but it should be out of scope of run itself, further run can only highlight that something is unreachable with reason. Human or orchestration outside should verify if it's true and adjust task".

D43 (owner: "Go with recommended"): after the task has been adjusted outside the run, a NEW run starts from the adjusted request and from the OLD run's branch; the old run ends with its task as written. "Left out of this run, listed as not met" is one form of adjusting: the adjusted request leaves the criterion out and records that it is deferred and why; it is never shown or counted as met; deferred criteria are counted per run in the stats. Known weaknesses: early-step cost not measured; the old thread's documents on the branch are not the new thread's own; cost per task is summed over the two threads.

## Lasting rulings stand as built

`resume --ruling` (record `feedback-can-be-a-lasting-ruling`; RRN-B14, RRN-B15) stays exactly as built; this request neither changes it nor lets it stand in for an adjustment. Whether it may is the open owner question Q60, not settled, asked or built here.

Known to bear on it, read before the plan:

- `a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it` (its consequence says continuing an adjusted task as a new run "is separate work that this record does not build") and `criteria-stay-as-stated.spec.md` (CRS-B1 to CRS-B3, CRS-AC1 to CRS-AC3: no adjustment on a thread's records). The adjustment here is part of the request a caller gives at the start, written before any gate; no part of a run writes it. The plan says how this stands with those sentences, or stops and asks.
- `overrides-never-change-what-verifies-the-work` (accepted), OUT-B5 (a weakening of the outcome by any caller but a person is refused: it concerns the outcome file's revision, not a task; the plan confirms or asks), PRV-B16, PRV-B17, PRV-B21, TPC-B2, RRN-B8, RRN-B17.

## Measured

Base: trunk `4b8ab2c96`. Paths under `engine/src/tempergraph/`.

- `run --worktree-base ref:<name>` starts at that commit with `base_branch` as the pull request base (WTR-B17, WTR-B21); `--carry` links nothing (CAR-B1). A file request must exist at the base ref (`request_missing_at_base`, CLI-AC21, `run/runner.py` near line 894), so an adjusted request file is today committed on the earlier branch.
- No record names a thread as the one another continues. `rerun` is the only link: `rerun_of` in `run_started` (`run/runner.py` near line 459), `lineage.json` (LOS-B7), `superseded_by` on status rows. A start from a branch carries none.
- `resume` and `rerun` have no `--input` and no request word in their parsers (`cli/main.py`; `--input` is on `run` near line 123); `engine-cli.spec.md` CLI-B10 lists `[--input k=v]` for `resume`, which the parser does not have. A rerun uses the source's resolved input and asks nothing (RRN-B8, RRN-B17).
- The outcome record (OUT-B18, `contracts.py` near line 1069) holds a verdict (`met`, `met_with_open`, `unmet`, `needs_person`, `not_reached`) and one row per final criterion of the workflow's outcome file; nothing of a task's own criteria, and no record or figure counts a deferred criterion (search of the specs).
- The caller block holds no request or reason text (PRV-B16). Published run rows read a closed list of facts (PRR-B2, PRR-B3); a run is one thread (RSA-B4), so no figure sums a task over two threads.
- Need (ids and numbers): threads continued by hand under a new task id: `j2` to `j2b` (26.6 USD together), `l1` to `l1b` to `l1b2`, `q7` to `q7b`, `g2` to `g2b`, `j1a` to `j1a2`, `q5` to `q5a`; criteria deferred in a start note: `l5` 3 and 4, `l4` 3. Not measured: the cost of the new thread's early steps when the work is mostly done.

## Acceptance criteria

1. A caller starts a thread by naming a thread it continues and the adjustment: which criteria of the request changed or were left out, the reason, who gave it (the caller block) and through what. The new thread starts at the tip of the earlier thread's branch, with that branch as its base, and its `run_started`, `status` and detail name the earlier thread and the adjustment; the earlier thread is unchanged by it. The start is refused with exit 2 before spend and writes nothing when the named thread does not exist or is running, when an adjustment names no reason, and when the caller is an agent and gives no reason. Fixtures with a person's adjustment and an agent's.
2. A criterion left out is listed in the new thread's outcome record, with its reason, as not met and never as met, in a field a program reads, not prose: the verdict of a run whose every gate passed is not `met`, the ledger row and the run row carry the count of left-out criteria, and the stats count them per run. A fixture whose gates all pass proves each; a run with none left out gives the record, verdict and row of the base.
3. A resume, a rerun or a rewind of an existing thread that is given a changed task, by any option the verbs give, exits 2, says why and writes nothing, so that no adjustment is dropped silently and none takes effect without its record on a new thread. A fixture tries each of the three verbs, the options of criterion 1's start, `--input` where a verb has it, and a request file changed since the start, for a person and an agent.
4. Everything else is as on the base: `run`, `rerun` (RRN-B8, RRN-B17), `--worktree-base`, `--carry`, the five answers at a pause, rulings, the outcome verdicts, the stats rows and the aggregate, proven by the existing tests unchanged.

Existing tests change by one rule: only a test that pins behaviour a criterion replaces (a request word or `--input` accepted by `resume`, or a row whose closed list of fields the new count extends); each is listed in the report with its reason, and a change beyond the rule is a finding. The specs state the behaviour within their byte budgets; each new test carries the id it proves and drives a fixture run through `run` and `resume` with a scripted judge, never a record written by hand. Generated files stay as the generators write them; version numbers and note ids are assigned at merge. Engine 0.12.0 is unreleased: one note, with a human `line` of at most 25 words and a `group` already used in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`, is added to that file. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_rerun.py tests/test_outcome_record.py tests/test_criteria_stay_as_stated.py tests/test_cli.py tests/test_run_aggregate.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `mypy` there.

## Proposed design (not binding)

- A new record beside the accepted one, one pointer line in each.
- The continuation as a field of the start record (like `rerun_of`) and a line of `lineage.json`; the left-out list a field of the adjustment, read by the outcome record, the rows and the stats. The verdict cap (a new word or `met_with_open`) is the plan's choice.
- The new thread's early steps may be given the earlier thread's hand-off and plan as named inputs marked as its own: package work (`h2p`), cost not measured; no design is asked.

## Out of scope

The package half `h2p`; what a ruling does (Q60); the cost of early steps; #413.

Likely files: `cli/main.py`, `run/runner.py`, `run/rerun.py`, `run/outcome_record.py`, `observe/rows.py`, `observe/detail.py`, `contracts.py`; the specs of the outcome, worktree, rerun, CLI, published rows and aggregate; a new record and `docs/adr/README.md`; tests; one note.

Must not run beside a request that edits `run/outcome_record.py`, `run/rerun.py`, `cli/main.py`, `observe/rows.py`, the aggregate or published-rows specs, or `docs/adr/README.md`.
