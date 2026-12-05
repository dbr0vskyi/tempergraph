# Triage: g4a

## Task

`batch-queue/tasks/g4a-gate-limit-settable-and-reported.md` (issue #450, part 1 of 2): the time limit of every gate that runs commands, the outcome gate included, becomes settable by the workflow and by an operator; a command that never returns is still ended; a pause for a command ended at its limit reports how long it ran against what it took before and whether another run was on the machine, and keeps what the command had already reported. Engine change (generic, no workflow named).

## Acceptance criteria

1. The limit of a gate's check can be set for every gate whose check runs commands, the gate the engine builds for the outcome included, by the workflow where it declares the gate or the outcome, and by an operator for one run through the same layers as any run setting (a settings file, a profile, the flag). A fixture workflow whose outcome check runs a command longer than the engine's default limit finishes that command when the workflow sets the limit and when the operator sets it; the value and its source are in the table `config show` and `run --check` print; a resume reapplies it; a value outside the declared range is refused before any spend.
2. Setting the limit changes seconds only. With a limit set at any layer the same check runs the same commands against the same criteria; a fixture command that fails still fails the gate under a higher limit; a command ended at a lower limit pauses the gate and never passes it; an override that names a check, a criterion or a command of a check is refused `not_a_setting` as before; and nothing a step session writes changes the limit. A spec states which side of the record `overrides-never-change-what-verifies-the-work` the limit of a check is on, and why.
3. A command that never returns is still ended: at each layer that can set the limit, a fixture command that hangs is ended with its process tree at the limit in force, and the limit has a stated upper bound. The check preview and the run alone after `retry` use the limit in force for the gate, not the engine's default.
4. A pause for a command ended at its limit, and the detail of the paused thread, say for each such command how many seconds it was given, how many it ran, how long its last finished run took, whether another run's command held or waited for the machine's turn while it ran, and how many seconds it had waited for the turn. Three fixture cases read differently from these facts alone: a command that ran alone and has a finished run close to its limit (too slow now), a command that ran while another run's command ran (overlapped), and a command that ran alone far past its last finished run or has none (hung).
5. What a command had reported before it was ended is not lost: for a fixture command that prints a failing result and is then ended at its limit, the pause says that the command had reported a failure and where its output is, with no argument text of the command; when the command later finishes in a run alone, its result goes to the check's verdict as before.

## Intent

- Goal: a long command (the engine's own suite) gets the time it needs at every gate, including the outcome gate, set by the workflow or an operator, without weakening what the gate verifies; and when a command is still ended, the pause lets a person tell "too slow now", "overlapped" and "hung" apart and does not hide a failure the command had already printed.
- In scope: a settable limit of a gate's check at gate and outcome-gate scope with a range and a stated upper bound; its layers, display, resume and refusal before spend; the same limit for the check preview and the run alone after `retry`; the overlap and turn-wait facts and the reported-failure fact in the pause and the detail; the spec statement of which side of the overrides record the limit is on; specs within their byte budgets; engine fixture tests.
- Out of scope: a limit that follows recorded durations and the pre-run reading of limits (`g4b`); a run that goes on without a person after a lone kill; long commands of two runs side by side (`g2`, #437); package limits, the stop-gap `2849b00a` and the package record on 1,800 s; making the suite shorter (#288); suite reuse; the repeat rule (#415); any edit to the accepted record's body; changing how waits for the machine's turn count (TRN-B5 stays).
- Assumptions:
  - A1: the limit of a check is on the settable side of `overrides-never-change-what-verifies-the-work` (a time limit, like `timeout_s`), so no conflict with the record; its Decision lists "limits" as settable and RST-B5 refuses in its name. If wrong: criteria 1 and 2 conflict with an accepted record and the run must stop for the owner.
  - A2: the record counts as accepted though its table says `proposed`, since the base holds it and no record replaces it; its body is not edited, a spec states the placement. If wrong: a pointer line or new record is wanted.
  - A3: the facts of criteria 4 and 5 can be built from what the engine already writes (`command_runs.jsonl`, `turn_wait` records, the output's tail and the prefix's `summary_pattern`), as the task's design proposes. If wrong: a new record on disk is needed and the data shape widens.
  - A4: no spec is `Kind: architecture` (none printed in the capability list), so no architectural behaviour is touched. If wrong: a behaviour of a marked spec may conflict with a criterion and an owner decision is missing from this note.

## Existing documents

- `plugins/tempergraph/docs/specs/killed-commands.spec.md`: KIL-B4 to KIL-B9, KIL-B12 and KIL-AC5 to KIL-AC8 state the pause, `limit_s`, `elapsed_s`, `last_finished_s`, `retry` runs under the gate's `check_timeout_s`; no overlap, turn-wait or reported-failure facts.
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: CHK-B12 (command limit is the smaller of its own and the check's seconds left), CHK-B16 (the gate's `check_timeout_s`, worker ended at limit plus 30 s), CHK-B17 (preview under the check's limit); near its 30 KB budget.
- `plugins/tempergraph/docs/specs/contracts.spec.md`: states the gate's `check_timeout_s`, default 1800.
- `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md`: RST-B19, RST-B20 (gate, unit, run keys), RST-B25 and RST-B7 (workflow-declared settings), RST-B26 (snapshot and resume), RST-B32 (refusal before spend), RST-B5 (not a setting); near its budget. No key for a check's limit.
- `plugins/tempergraph/docs/specs/run-outcome.spec.md`: OUT-B15 to OUT-B17 (the outcome gate), OUT-B8 (outcome file); no limit stated for its check.
- `plugins/tempergraph/docs/specs/command-turns.spec.md`: TRN-B5 (a wait counts against no limit).
- `plugins/tempergraph/docs/specs/state-and-run-migration.spec.md`: MIG-B15 (a resumed thread and workflow content).
- `plugins/tempergraph/docs/adr/overrides-never-change-what-verifies-the-work.adr.md`: settable "limits, budgets and caps"; criteria, checks, judge are not settings; A1 (override cannot make a failing gate pass). Read: no criterion contradicts it.

## Architectural behaviours

None

## Uncertainties

- U1 limits: what are the range and the upper bound of the check limit? Criterion 3 asks for "a stated upper bound" without a number. Shapes the range written in the settings behaviours and the refusal scenarios. Route: owner
- U2 scope: is one key enough for gate and outcome gate (outcome gate settable by `outcome.json`, workflow declaration and operator), or does the workflow layer use a gate field plus a catalog key? Shapes which behaviours and which spec owns them (settings catalog, contracts spec or `run-outcome.spec.md`). Route: docs
- U3 existing behaviour: how the engine reads a workflow-declared value for the outcome gate that the engine itself builds (`run/outcome.py`), and whether `outcome.json` validation accepts a new field. Shapes the outcome behaviours. Route: code
- U4 terms: "whether another run's command held or waited for the machine's turn while it ran" and "how many seconds it had waited": which states of the turn count as "held", and whether the facts are per command or per check. Shapes the extension of KIL-B6 and the three fixture cases. Route: code
- U5 data: what "the command had reported a failure" means for a command whose prefix declares no `summary_pattern`, and what the pause says then. Shapes the reported-failure behaviour. Route: code
- U6 failures: criterion 4 names three cases (too slow now, overlapped, hung) with no threshold for "close to its limit" or "far past"; whether the engine labels them or only gives the facts. Shapes whether a classification behaviour is written. Route: docs
- U7 life cycle: a thread resumed after the workflow's declared limit changed (MIG-B15), and `retry` on a thread paused before this change, whose rows lack the new facts. Detail of old rows. Route: plan
- U8 existing behaviour: the byte budgets (check contract 30,717 B, settings 30,600 B) leave no room; whether behaviours move to a new spec or are regrouped. Shapes where behaviours are written. Route: docs

## Gaps

- G1 spec gap: a settable time limit for a gate's check at the layers of run settings (catalog key, range, upper bound, source in `config show` and `run --check`, resume, refusal before spend). Owning capability: `run-settings-and-overrides.spec.md`. Searched `plugins/tempergraph/docs/specs/` for "check_timeout_s", "check limit", "timeout": only the fixed gate field in `contracts.spec.md` and CHK-B16. Findable
- G2 spec gap: the outcome gate's check limit set by the outcome or an operator. Owning capability: `run-outcome.spec.md` (OUT-B15). Searched for "outcome" with "limit": none. Findable
- G3 spec update: placement of the check limit relative to the overrides record (seconds only, time side of the record, a killed command never passes). `run-settings-and-overrides.spec.md` RST-B5 refuses in the record's name but does not place the limit. Findable
- G4 spec update: the check preview and `retry`'s run alone use the gate's limit in force; CHK-B16, CHK-B17 and KIL-B9 name `check_timeout_s` as the gate's declared value. Owning capability: `check-contract-and-command-runs.spec.md` and `killed-commands.spec.md`. Findable
- G5 spec update: the pause and the detail carry whether another run's command held or waited for the turn and the seconds waited. KIL-B6 and KIL-B8 hold `limit_s`, `elapsed_s`, `last_finished_s` only. Owning capability: `killed-commands.spec.md`, with the turn facts from `command-turns.spec.md`. Findable
- G6 spec gap: a pause names that a killed command had reported a failure and where its output is, with no argument text. Searched `killed-commands.spec.md` and `check-contract-and-command-runs.spec.md` for "summary", "reported": CHK-B12 keeps a scrubbed tail only. Owning capability: `killed-commands.spec.md`. Findable
- G7 existing behaviour: a hung command is ended with its process tree at its limit. CHK-B16 states the worker's ending at the limit plus 30 s; a command's own ending with its tree is not stated in CHK-B12 or CHK-B16. Owning capability: `check-contract-and-command-runs.spec.md`. Findable

## Owner decisions

- U1: What range does the check limit have, and what is its stated upper bound?
  - Options: a) 1 to 7,200 s, default 1,800 s; b) 1 to 14,400 s, default 1,800 s; c) 1 to 3,600 s, default 1,800 s
  - Default: a
  - If wrong: a value an operator needs is refused (bound too low) or a hung command holds the machine longer before it is ended (bound too high); the bound is a catalog edit to change

## Route

- Deliver: code
- Route: discovery
