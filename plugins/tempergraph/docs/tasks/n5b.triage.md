# Triage: n5b

## Task

`batch-queue/tasks/n5b-a-base-run-reads-nothing-of-the-live-workspace-and-a-run-that-did-not-start-is-not-a-failure.md`: a command run at the base (with or without an overlay) must not read or write the live workspace through what the engine controls, a run that did not run to its end must be visible as such in the check record and on the result type, and bad overlay paths must be refusals, not exceptions or silent lays.

## Acceptance criteria

1. A command run at the base, with or without an overlay, cannot read or write the live workspace through what the engine controls, and the spec states what the engine cannot control. Proven through a fixture workflow whose check makes the call, driven through `run`, with the engine's own environment led to the workspace (a path variable at the workspace, or an installed pointer to it, set by the fixture): the workspace holds a changed source file the base lacks, and the command either does not see it, or the engine detects the exposure and the call is reported as not valid as a base run, never as a result, with the reason in the record. Afterwards the workspace is byte for byte as before the call, cache folders included. Must-fail: a fixture whose command imports the changed file and is returned as an ordinary base result. The run chooses how; it does not change the environment of a command without the owner's answer (see above).
2. A refused call and every other state in which a command did not run to its end at the base (refused, not started, killed, no turn, runner missing) appear in the check record's `commands` with a reason from a closed set and the paths, never content. The result type shows a not-run to any reader that asks whether the command failed: a check that asks "did the command fail at the base" gets yes only when the command ran to its end there (a method or property on the result, or another way the run picks). Existing call sites keep working. Must-fail: a fixture check that tests only the exit code is not led to treat a not-run as a failing exit.
3. A path whose first component is `.git`, a path with a NUL byte, a name over the limit, and a list over a stated cap on the number and total size of the files are refusals (`not_started`, reason, no checkout), not exceptions. The cap is stated in the spec. Each is a must-fail fixture: on trunk the first is laid and the next two raise.
4. Everything else is as on the base: a call with no overlay and a clean environment, the key (CRO-B5, CHK-B20), the clean-up (CHK-B21) and the refusals of CRO-B2 and CRO-B3 as today, proven by the existing tests.

## Intent

- Goal: a result a check reads as "the base's own behaviour" really is the base's, and a command that never ran to its end is never counted as a failing one, so a check cannot fail or pass a run on a result that does not measure the base.
- In scope: stating and enforcing the limit of isolation of a base run (CRO spec); detecting an exposure the engine can see before the command starts; recording every not-run state in the check record's `commands` with a closed set of reasons; a way on `CommandRun` to ask "did it fail to run to its end"; overlay path refusals (`.git` first component, NUL byte, over-long name, cap on number and total size); a new decision record with a pointer; engine fixture tests driven through `run`; one change note.
- Out of scope: changing the environment of a command (CRE-B1) and the open question of CHK-B18 unless the owner answers; what a package names and does with a result (`n6`); deleted or renamed files in an overlay; the shared limit history of an overlaid and a plain run; any workflow-specific code or test.
- Assumptions:
  - A1: the engine cannot see an editable install's pointer, so for that case the spec states a limit and only a path entry inside the workspace or main checkout is detected. If wrong: the detection covers more and CRO gains more behaviours.
  - A2: the closed set of reasons reuses the existing `refused` reasons and the states of CRR-B5, adding only what is missing. If wrong: CRR-B5/B6 are reworded more widely.
  - A3: a call reported "not valid as a base run" is a not-run state and uses the same record path as criterion 2. If wrong: a separate record field is needed.
  - A4: the cap on the overlay's number and size is a new limit that does not contradict A4 of the accepted overlay record (which says a cap is decided if wrong); the new record sits beside it with pointers. If wrong: the record must be replaced whole.

## Existing documents

- `plugins/tempergraph/docs/specs/command-run-overlay.spec.md`: CRO-B1 to CRO-B5 state the overlay, refusals, copies and key; no limit of isolation, no `.git`/NUL/name/cap refusal.
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: CHK-B12, CHK-B18 (open question on installed copy, "until answered: no"), CHK-B19, CHK-B20, CHK-B21, CHK-B14. Only a pointer may be added (80 bytes free).
- `plugins/tempergraph/docs/specs/command-run-environment.spec.md`: CRE-B1 (inherited environment on purpose), CRE-B3, CRE-B4, CRE-B7 (base checkout's folders first).
- `plugins/tempergraph/docs/specs/command-run-reuse.spec.md`: CRR-B5 (states), CRR-B6 (check record `commands`), CRR-B7.
- `plugins/tempergraph/docs/adr/a-check-may-lay-named-workspace-files-over-the-base-checkout.adr.md`: Risks name the editable install; assumption A4 says no cap, "if wrong: a cap is decided".
- `plugins/tempergraph/docs/adr/a-check-runs-a-command-at-the-runs-base-in-a-checkout-the-engine-makes.adr.md`: the base checkout.
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: marked architecture.

## Architectural behaviours

- EWB-B2: meets. The criteria are stated for any workflow and proven with an engine fixture that names no workflow; no identifier of a package is copied.

## Uncertainties

- U1 limits: what numbers cap the count and the total size of overlay files, and what is the name-length limit? Shapes the new CRO behaviour and its criterion. Route: code
- U2 existing behaviour: which exposures can the engine see before a start (path variable entries inside the workspace or main checkout; other cases such as an editable install) and which are the stated limit? Shapes which behaviours CRO gains and what the spec says it cannot control. Route: code
- U3 terms: what is the closed set of reasons for a not-run, and how does "not valid as a base run" appear in the record (state, reason)? Shapes CRR-B5/B6 wording. Route: docs
- U4 existing behaviour: which of killed, no turn, runner missing and unstarted already appear in `commands` today and which entries are missing? Shapes how many states change. Route: code
- U5 failures: how is "byte for byte as before, cache folders included" observed when a command is not started because of detected exposure versus not detected? Detail of the fixture. Route: plan

## Gaps

- G1 spec update: the limit of isolation of a base run (what the engine controls, what it detects and refuses, what it cannot control). Owner capability: `plugins/tempergraph/docs/specs/command-run-overlay.spec.md`. Searched specs for "editable", "PYTHONPATH", "exposure": only CHK-B18's open question and the record. Findable
- G2 spec update: every not-run state listed in the check record's `commands` with a reason from a closed set. Owner capability: `plugins/tempergraph/docs/specs/command-run-reuse.spec.md` (CRR-B5, CRR-B6). Searched "not_started", "refused", "commands": states are listed but refusals without a record entry are not stated. Findable
- G3 existing behaviour: a result reads as failed only when the command ran to its end (a refused return is not added to the runs; `exit_code` is `None`). Owner capability: `plugins/tempergraph/docs/specs/command-run-reuse.spec.md`. Searched specs for "failed to run", "exit_code": nothing. Findable
- G4 spec gap: overlay path refusals for a `.git` first component, a NUL byte, a name over the limit, and a cap on number and total size. Owner capability: `plugins/tempergraph/docs/specs/command-run-overlay.spec.md`. Searched "\.git", "NUL", "cap", "size" in the overlay spec: nothing. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
