# Triage: g2b

## Task

`batch-queue/tasks/g2b-wait-only-for-commands-known-or-declared-long.md` (issue #437, continues thread `temperspec/g2` on branch `tg/temperspec/g2`): a command waits for the machine's turn only when it is recorded long or declared long by the repository, and every finished command leaves a duration record.

## Acceptance criteria

1. A command that has no record and that the repository has not declared long starts at once while another run's long command holds the turn. A fixture with two real runs started together shows it for a short undeclared command in a gate's check and for the command of a script unit: neither waits, writes a `turn_wait` record or ends in a pause. When the repository's declaration marks the command long, its first start waits and the two long commands do not overlap (the fixture of criterion 2 of #437 still passes, with the declaration added), and a command recorded or declared long takes the turn at every start as TRN-B25 says.
2. Every finished command leaves a record of how long it took, whether or not the call asked for reuse, in a check, in a preview, at the base, in a script and in a run alone. The record is the one the turn and the preview already read, so that "short" and "long" are learned for every command a thread runs. A fixture shows that a command that ran for 1 s and was started without reuse does not take the turn at its second start while another run's long command holds it, and that a command whose recorded run took more than the share does.
3. What criteria 1, 3 and 4 of #437 required still holds: two runs with commands recorded at 0.5 and 0.8 of their limit run them one after the other, and neither is killed at its limit; a script's command and a run alone take the turn; a run alone on the machine starts every command at once, with no wait in its records and with the same limits, and its previews start and leave the same commands as before. The tests of the branch that prove them (`test_command_turn_overlap.py`, `test_command_turn_scripts.py`, `test_command_turn_checks.py`, `test_command_turn_runs.py`, `test_command_turn_worker.py`, `test_long_command_rule.py`, `test_killed_command_facts.py`) still pass unchanged, or with only the declaration added or a seeded row removed where the old rule needed it; none is weakened. A two-run test proves that a PREVIEW starts no command that is long (recorded or declared) while another run holds the turn, leaves it to the gate and never waits, and starts a command that is not long.
4. No wait is caused by the main workflow's own bookkeeping. A fixture workflow whose check calls an undeclared quick command twenty times (a stand-in for the git and gh calls of a check) while another run holds the turn for a long command records no `turn_wait` record, no run marked `turn_spent` and no `machine_busy` pause; the check's own time is not lengthened by another run's command.
5. The decision record and the documents say it. The record `a-command-takes-the-machines-turn-unless-its-records-show-it-short` replaces the accepted record `a-long-command-takes-a-turn-that-every-run-on-the-machine-shares` whole (D38), its decision is rewritten to criteria 1 and 2, and nothing of the old decision that still holds is dropped silently: the old assumption A2 (the default of 3,600 s covers two long commands ahead of a run), the old "revisit when #189 is closed" and the old clause "a turn that cannot be taken starts the command" (TRN-B17) are each restated or the record says that the decision changes and why. The specs (`command-turns.spec.md`, `commands-left-to-the-gate.spec.md`, `script-units-and-hybrid-steps.spec.md`) state the rule of criteria 1 and 2 within their byte budgets; no spec, guide or skill states the earlier rule (a command with no record is long); and the guide says that the first start of a command the repository declared long can wait for another run's command, and what bounds that wait.

## Intent

- Goal: a run's own short commands (git, gh, the package's checks) never queue behind another run's suite, while suites still take turns, including at their first start when the repository declares them long.
- In scope: a repository declaration of long commands (read where the engine resolves a command, CHK-B11) and the rule that only recorded-long or declared-long commands take the turn; a duration row for every finished command in every call site; the preview using the same long rule while `self_check_defer_share` alone keeps deciding "heavy"; the repository's own `tempergraph.commands.json` marking its test-suite prefixes; the decision record, three specs, the guide, tests and the change note content; the docstring distinction of "long" and "heavy".
- Out of scope: stop request during a wait (#438); a turn whose owner died (#439); order of waiters and `wait --any` (#440); limits that follow recorded durations (`g4b`, #450); a heavy command in a node of its own (#189); reuse of a passing suite (#347); more than one turn on a machine; review findings 3 and 5 unless lines are touched; a full engine suite run as verification; version numbers and generated stamps.
- Assumptions:
  - A1: the declaration's file format is for discovery to choose and the spec to state; the task proposes a mark on a prefix in `tempergraph.commands.json`. If wrong: the spec and reader change, and `h3`/`i203b` that read the file collide.
  - A2: the accepted record `a-long-command-takes-a-turn-that-every-run-on-the-machine-shares` is replaced on the run's base (the branch `tg/temperspec/g2` holds the replacing record), so the task's criterion 5 conflicts with no accepted record and the new record is edited in place. If wrong: the edit is refused and a further record is needed.
  - A3: a row for every finished command must not make an unreuseful call reusable (CHK-B13). If wrong: a stale result is reused.
  - A4: a command's declared-long mark applies to the prefix in the declaration, whether the command is run in a check, a script, a run alone or at the base. If wrong: scope of the mark narrows and criterion 1 changes.

## Existing documents

- `plugins/tempergraph/docs/specs/command-turns.spec.md`: owns the turn, TRN-B2, TRN-B25 (no record is long), TRN-B26, TRN-B16 (preview); states the rule the task changes
- `plugins/tempergraph/docs/specs/commands-left-to-the-gate.spec.md`: LTG-B3 and LTG-B8 state "heavy" by the latest record and `self_check_defer_share`
- `plugins/tempergraph/docs/specs/script-units-and-hybrid-steps.spec.md`: SCR-B5, SCR-B13 (a script's command and its spent wait)
- `plugins/tempergraph/docs/specs/killed-commands.spec.md`: KIL-B1 states a row for a killed run whether or not reuse was asked; KIL-B7 same command
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: CHK-B11 command resolution against the declaration, CHK-B12 runs, CHK-B13 reuse
- `plugins/tempergraph/docs/adr/a-command-takes-the-machines-turn-unless-its-records-show-it-short.adr.md`: the branch record to rewrite (option A today; option D names a declaration)
- `plugins/tempergraph/docs/adr/a-long-command-takes-a-turn-that-every-run-on-the-machine-shares.adr.md`: the replaced record, pointer line only
- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: the guide to update
- `docs/tasks/g2.*.md`: the earlier thread's notes, not this thread's

## Uncertainties

- U1 failures: the first start of an undeclared long command is unprotected (the task's price of criterion 1; the task says the owner is asked, Q51). Shapes the rule in TRN-B2/TRN-B25 and the record's decision. Route: owner
- U2 data: which finished runs leave a row (check, preview, base, script, run alone) and how the row is kept from making a call reusable (CHK-B13), a field, a kind or no reuse key. Shapes CHK-B13, KIL-B1 and what KIL-B7 reads. Route: code
- U3 names: the form of the declaration (a mark on a prefix in `tempergraph.commands.json`), how an unmarked prefix keeps its meaning (CHK-B11) and how the guide names it. Shapes a new behaviour in the owning spec. Route: code
- U4 existing behaviour: how the preview decides "left to the gate" for a long command today (workspace never takes the turn, base takes it when free; TRN-B16) versus criterion 3's "starts no long command while another run holds the turn". Shapes TRN-B16 and LTG-B3. Route: code
- U5 limits: a row for every command, 20+ calls per check, is measured only as 0.4 ms for the turn; growth of `command_runs.jsonl` and its read cost are not stated. Detail of the plan. Route: plan
- U6 life cycle: a record of a command in the thread's file that predates this change (rows only from reuse calls) and a declaration removed or changed between runs. Shapes whether a recorded-short row beats a declaration. Route: docs

## Gaps

- G1 spec gap: a repository declares a command prefix long, and the engine reads the mark. Searched `docs/specs/` for `tempergraph.commands.json`, "declared long", "declare": CHK-B11 resolves a command against the file but states no long mark; the capability is the command turn (`command-turns.spec.md`), the file resolution is `check-contract-and-command-runs.spec.md`. Findable
- G2 spec update: which commands are long for the turn (recorded long, killed or declared long; no record and not declared starts at once). `command-turns.spec.md` TRN-B2 and TRN-B25 state the opposite (no record is long). Findable
- G3 spec update: every finished command leaves a duration row whether or not reuse was asked, without becoming reusable. KIL-B1 states it for kills only, CHK-B13 states reuse; owner `killed-commands.spec.md` with `check-contract-and-command-runs.spec.md`. Findable
- G4 spec update: the preview leaves a long command to the gate while another run holds the turn, and "long" for the turn is told from "heavy" for the preview. TRN-B16, LTG-B3 and LTG-B8 partly state it; owner `commands-left-to-the-gate.spec.md`. Findable
- G5 spec update: a script's command takes the turn only when long, and a short command of a script leaves a row. SCR-B5 and SCR-B13 state the wait and the spent wait only; owner `script-units-and-hybrid-steps.spec.md`. Findable
- G6 existing behaviour: a finished run leaves a row only when the call asked for reuse (`run/checks.py`, around 196-199) and the script command runs with reuse off (`run/nodes.py` near 1387); no spec states that rule. Owner `check-contract-and-command-runs.spec.md`. Findable
- G7 decision needed: the first start of an undeclared command that turns out long is unprotected (U1). Owner decision

## Owner decisions

- G7: A command with no record and no declaration starts at once, so the first start of an undeclared long command can overlap another run's suite and be slowed past its limit. Does the owner accept this price?
  - Options: a) accept it: undeclared with no record starts at once, protection comes from the declaration and from records; b) keep the earlier rule (a command with no record waits) and stop for a changed request
  - Default: a
  - If wrong: a suite run first, undeclared, beside another run's suite may be killed at its limit once; or the main workflow's git and gh calls wait again if b is taken and the task is stopped
- U1: Same question as G7 as an uncertainty; answered together with it.
  - Options: a) accept; b) keep the earlier rule and stop
  - Default: a
  - If wrong: as G7

## Route

- Deliver: code
- Route: discovery
