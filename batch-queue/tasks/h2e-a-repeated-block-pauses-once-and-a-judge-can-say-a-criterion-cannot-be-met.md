A thread that blocks again on a criterion pauses once and says so, a judge can say a criterion cannot be met as written (a pause, never a change), and nothing inside a run can change a criterion (issue: #402; engine slice `h2e` of `h2a2`; related #360, #450)

Ready (2026-12-13), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, unit or criterion of a package. This is the engine half of `h2a2` (2026-12-05), measured again and split before launch; the continuation of an adjusted task as a new thread (D43) is the separate request `h2c`, and the package half is `h2p`; neither is built, asked about or graded here. The branch of the stopped run `h2a` does not land; nothing of its "decision at a pause" path or record is carried over.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

## The owner's decisions (D42 and D43, 2026-12-05)

Owner's words: "Correct, we can change it by person or agent, but it should be out of scope of run itself, further run can only highlight that something is unreachable with reason. Human or orchestration outside should verify if it's true and adjust task".

The operator's reading, open to correction: (1) a run (a step, judge, reviewer or the engine) may only flag that a criterion cannot be met as written, with the fact that prevents it, and pause; it never records, proposes into effect or applies a change to a criterion. (2) Changing the criterion is an adjustment of the task, made from outside the run by a person or an orchestrating agent after verifying the run's reason, recorded with who, through what and why. (3) What gates grade after an adjustment is the adjusted task. There is no "decision at a pause that later gates are given".

D43 (owner: "Go with recommended"): after the task is adjusted outside the run, a NEW run starts from the adjusted request and the OLD run's branch; the old run ends with its task as written. "Left out of this run, listed as not met" is one form of adjusting, never shown as met, counted per run in the stats.

## Lasting rulings stand as built

Trunk has lasting rulings (`resume --ruling`, `--ruling-for`, `--revoke-ruling`; accepted record `feedback-can-be-a-lasting-ruling`; RRN-B14, RRN-B15): feedback text a caller gives at a pause, shown to later attempts and their judges as direction (`judging.py:197-203`, `gate.py:602`); checks never see it. A ruling is given by a caller outside the run through `resume`. This request changes nothing of it and grades nothing of it. Whether a ruling may stand in for an adjustment of the task is an open owner question (Q60) and is not settled, asked or built here; criterion 3 below is about a run's own sessions and the engine acting alone, not about a caller's `resume`.

Known to bear on it:

- Record `overrides-never-change-what-verifies-the-work` (now `accepted`; body not edited): "Changing the verification surface is a workflow change, made in the package and reviewed"; "A recorded weakening is still a weakening". A new record may stand beside it, one pointer line in each, only if it weakens nothing it states; else ask.
- BUD-B8, BUD-B16, HUM-B12 (`back:` resets a loop budget), JDG-B26 to B28 (the gap flag decides no verdict), OUT-B2, OUT-B18, RRN-B17, PRV-B14 to B22, CLI-B30, `worktree-mode.spec.md`, `stop-document.spec.md`.

## Measured

Base: trunk `40f9abb05`. Paths under `engine/src/tempergraph/run/`.

- A gate sends back at most `loop_budget` times per target (`gate.py:496-497`, default 1), then pauses; the pause holds no count of blocks on one criterion and no cost. A repeat in one visit is `check_repeat` (`nodes.py:1830`).
- The judgement holds `gap` (`judging.py:44`, `262`) and `gap_statement` (`nodes.py:2497`; stop document `stop_document.py:171-291`). No mark means "this criterion cannot be met as written".
- No fixture tries to change a criterion from inside a run.
- Stopped at a repeated block (figures of 2026-12-05, not re-measured): `f1b` (7 review visits, 38.52 USD), `m4b` (4, 40.13), `h2a` (32.92); 111.57 USD. Since: `j2` (26.6 USD with `j2b`), `q5` (44.88), `l2` at `loop_budget` (31.13), `o1c1` at `check_repeat` (20.32).

## Acceptance criteria

1. When a gate blocks on a criterion that an earlier visit of the same thread also ended blocked on, the run is not sent back for it again by itself: it pauses once, and the pause (payload, stop document, `status --detail`) says it is a repeat and names the criterion, the visits that blocked on it and what they cost. Only a block on that criterion counts. Fixtures: a visit that paused for another reason adds nothing; a criterion that passed later is forgotten; a visit's own retries are spent as before; after a person's answer the next block on it pauses again.
2. A judge can say of a criterion that it cannot be met as written, with the fact that prevents it. The statement pauses the run and shows the criterion, the fact and the question in the pause, the stop document and `status --detail`. It is never a pass and never a trip back and changes nothing: the criterion is graded as before. It is a mark of its own; the gap flag and JDG-B26 stay.
3. Nothing inside a run can change what a criterion says or whether it is graded. In a fixture, a step session, a judge, an independent reader step and the engine acting alone (retry, trip back, re-open) each try to record or apply an adjustment by every way the fixture gives them; the thread ends with every criterion as stated and no adjustment on its records. The answers `proceed`, `retry`, `back`, `rewind`, `stop` change no criterion.

The specs state the behaviour within their byte budgets. Each new test carries the id it proves and drives a fixture run through `run` and `resume` with a scripted judge.

Existing tests change by one rule: only a test that pins behaviour a criterion replaces (the pause at a spent loop budget); each is listed in the report with its reason, and a change beyond the rule is a finding.

Generated files stay as written by the generators. Version numbers and note ids are assigned at merge; the engine is 0.12.0 and unreleased, so the change adds one note, with a human `line` of at most 25 words and a `group`, to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_gate_back.py tests/test_rerun.py tests/test_judging.py tests/test_outcome_record.py tests/test_stop_document.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- 1: a count of blocks per criterion over visits, from the judgement, check and usage records.
- 2: a mark beside `gap`, its statement kept like `gap_statement`.
- 3: an absence, with a test that tries each way.
- A new record beside the accepted one, never a rewrite.

## Out of scope

A changed task as a new thread that names the one it continues, and a left-out criterion in the outcome record (`h2c`); the package half (`h2p`); what a ruling does (Q60, `u1`); the gap flag; #413; #450; how an agent verifies a reason (the operate skill).

Likely files: `run/gate.py`, `judging.py`, `runner.py`, `nodes.py`, `observe/stop_document.py`, the matching specs, a new record, tests, one note.

Must not run beside a request that edits `run/gate.py`, `run/judging.py`, `run/nodes.py`, the stop document or `docs/adr/README.md`, so not beside `u1`.

After it lands: stops at a repeated block are counted over 10 runs against 111.57 USD (#402).
