# Triage: g4b

## Task

`batch-queue/tasks/g4b-gate-limit-follows-durations.md` (issue #450, part 2 of 2): the seconds a gate's commands are given follow the durations the engine has recorded for them, under a bound an operator can lower, and a person can read before a run how close each gate's commands are to the limit. Engine work only (generic, no workflow named).

## Acceptance criteria

1. A command whose finished runs with no other run on the machine are recorded at 0.9 of its gate's declared limit, and one recorded over it, is not ended when it next runs alone for its recorded duration plus the margin the spec states: the run finishes and the gate decides on its real result, with no operator action and no setting between. The tests seed the durations and use limits of seconds.
2. The limit does not have to be raised by hand as a command grows: over a series of fixture runs in which each finished run of the command takes a stated share longer than the one before, within the margin, none is ended at a limit, and no file and no setting is changed between them.
3. A command that never returns is still ended: the seconds the engine gives a command beyond its gate's declared limit never exceed a bound the spec states and an operator can lower, a fixture command that hangs is ended at that bound with its process tree, and a command with no finished run recorded has the declared limit.
4. A run does not loosen what verifies it, and a slower command is seen. A run ended at its limit and a run that waited or ran while another run's command held the machine's turn raise no later limit; a fixture command that fails still fails the gate with the longer limit; when a command is given more seconds than its gate's declared limit, the command's row and the check's record hold both numbers and what the longer one was read from. A spec states how this agrees with the record `overrides-never-change-what-verifies-the-work`.
5. Before a run starts, a person can read for each gate that runs commands the limit in force and the longest recorded duration of the commands it runs on this machine, and is told when the second is above a stated share of the first; a fixture with a seeded duration above the share shows the notice, and one below it shows none.

## Intent

- Goal: a command that is merely long is never ended by a limit nobody raised, without weakening what a gate verifies and without letting a hung command run unbounded; and a person sees, before a run, which gates are close to their limit.
- In scope: a rule that derives the seconds given to a command from its recorded finished durations when it ran alone, under an operator-lowerable ceiling; recording both numbers and the source when the derived seconds exceed the declared limit; a pre-run reading of limit in force and longest recorded duration with a notice share; specs, engine tests and fixtures for these.
- Out of scope: making the limit settable and the facts of a kill (g4a); long commands of two runs side by side (g2, #437); a run that continues without a person after a kill; the package's own limits and its record; making a suite shorter (#288); reuse of a passing suite; recurring killed commands in the repeat rule (#415); editing the accepted record `overrides-never-change-what-verifies-the-work`; version numbers and change-note ids.
- Assumptions:
  - A1: g4a and g2 have landed on the base this run starts from, so the settable limit (CLIM-B1 to CLIM-B7) and the facts `waited_s` and `overlapped` (KIL-B18, KIL-B19) are what the specs now state. If wrong: criterion 4's "alone" has no recorded fact to read and the run stops for the owner.
  - A2: a limit derived from recorded durations is not an override in the sense of the record `overrides-never-change-what-verifies-the-work`: it changes seconds only, as CLIM-B5 already states for the settable limit, so no conflict exists. If wrong: the record refuses it and the owner decides (task text asks for this).
  - A3: the pre-run reading belongs to `run --check` and `config show`, the verbs that already print resolved limits. If wrong: another verb is named and the spec changes.

## Existing documents

- `plugins/tempergraph/docs/specs/check-time-limit.spec.md`: owns the setting `check_timeout_s`, its range, default, sources and that setting it changes seconds only (CLIM-B1 to CLIM-B7); knows no derived limit.
- `plugins/tempergraph/docs/specs/killed-commands.spec.md`: the row of every finished or killed run with `limit_s`, `duration_s`, `outcome` (KIL-B2, KIL-B22), `last_finished_s` (KIL-B7), the pause (KIL-B4), `waited_s` and `overlapped` (KIL-B18, KIL-B19), the run alone (KIL-B9).
- `plugins/tempergraph/docs/specs/commands-left-to-the-gate.spec.md`: a command is heavy when its latest run took more than `self_check_defer_share` of the seconds it can be given (LTG-B8, LTG-B3); the preview's `limit_s` (LTG-B1).
- `plugins/tempergraph/docs/specs/command-turns.spec.md`: a wait counts against no limit (TRN-B5); a command is long by its records (TRN-B25).
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: a command's limit and the end of its tree (CHK-B12), the worker's limit (CHK-B16), the preview (CHK-B17), the run at the base (CHK-B18).
- `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md`: layers, `config show`, refusals before spend; a ceiling that is a run setting would be added here.
- `plugins/tempergraph/docs/adr/overrides-never-change-what-verifies-the-work.adr.md`: limits, budgets and caps are settable; assumption A1 that a setting cannot make a failing gate pass. The record is accepted, says nothing of a derived value, and is not edited.

## Uncertainties

- U1 existing behaviour: is the derived limit the command's own (`timeout_s` of a prefix or call) or the whole check's, and what does it mean for a second run of the same command in one check (the run at the base, CHK-B18)? Shapes which behaviours state the seconds and the check's deadline. Route: code
- U2 data: which recorded rows count: the thread's own `command_runs.jsonl` only, or every thread of the machine for the same command and folder (a first run in a new thread)? Shapes behaviours and criterion 5's "on this machine". Route: code
- U3 limits: the margin, the bound (ceiling) and its default and range, the share for the notice, and whether the basis is the longest or a share of the latest few durations are named in the criteria as "the spec states". Shapes the numbers written in the behaviours. Route: docs
- U4 existing behaviour: how is "alone" read from the rows (`waited_s` zero and `overlapped` false), and how are rows written before those facts existed counted? Shapes criterion 4's behaviour. Route: code
- U5 existing behaviour: "long" (TRN-B25) and "heavy" (LTG-B8) are read from a share of the seconds a command can be given; once those seconds follow durations, what are they read from? Shapes edits to two existing behaviours. Route: docs
- U6 life cycle: how a derived limit meets `retry` (KIL-B9), a resume, a changed declared limit, and a limit set by a person that is larger or smaller than the derived one? Shapes behaviours. Route: docs
- U7 existing behaviour: does the record `overrides-never-change-what-verifies-the-work` refuse a value derived from a run's own records (criterion 4 requires a spec statement of agreement)? Shapes whether a record is needed. Route: docs
- U8 terms: "finished runs ... recorded at 0.9 of its gate's declared limit" in criterion 1 and "a stated share longer" in criterion 2 leave which duration is measured (latest, longest) to the spec. Shapes tests. Route: docs
- U9 side effects: the format and the place of the pre-run notice in `run --check` and `config show`, and its exit code (none expected). Detail of the output. Route: plan

## Gaps

- G1 spec gap: the seconds given to a command follow its recorded alone-run durations, under an operator-lowerable ceiling, with a margin. Owner capability `check-time-limit.spec.md`. Searched `plugins/tempergraph/docs/specs/` for "margin", "ceiling", "follows", "derived", "recorded duration": no behaviour states it. Findable
- G2 spec gap: both numbers (declared and given) and the source of the longer one are held by the command's row and the check's record. Owner `killed-commands.spec.md` (row, KIL-B2) with the check record in `check-contract-and-command-runs.spec.md`. Searched for "read from", "given more": nothing. Findable
- G3 spec gap: a run that was ended, waited or overlapped another run raises no later limit. Owner `check-time-limit.spec.md`. Searched for "raise": nothing. Findable
- G4 spec gap: the pre-run reading of the limit in force, the longest recorded duration and a notice above a stated share. Owner `check-time-limit.spec.md` (with `run-settings-and-overrides.spec.md` for the verbs). Searched `config show` and `run --check` behaviours for "recorded duration": nothing. Findable
- G5 spec update: heavy and long are read from a share of the seconds a command can be given (LTG-B8, TRN-B25), and the preview's `limit_s` (LTG-B1) says the smaller of own limit and seconds left; these must say what they read once the seconds follow durations. Owner `commands-left-to-the-gate.spec.md`. Findable
- G6 spec update: how the derived limit agrees with the record `overrides-never-change-what-verifies-the-work`. CLIM-B5 and the purpose of `check-time-limit.spec.md` state it for a settable limit only. Findable
- G7 existing behaviour: the engine reads only the latest row of `command_runs.jsonl` to call a command long (task text names `run/checks.py` `is_long`); the code that gives a command its seconds and sets the check's deadline is stated by CHK-B12 and CHK-B16 in part. Searched `src/` for `is_long`, `limit_s`, `check_timeout_s`; to be read in discovery. Owner `check-contract-and-command-runs.spec.md`. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
