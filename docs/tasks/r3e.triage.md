# Triage: r3e

## Task

`batch-queue/tasks/r3e-a-stored-command-result-survives-changes-a-check-names.md`: engine slice of #189. A check may name workspace paths left out of the stored-result key, a result recorded at the base commit is shared by the units of a thread, and each check's record says per command whether it was run, reused or killed. Generic engine work; no workflow is named.

## Acceptance criteria

1. A check that asks for a stored result may name workspace paths that are no part of the question "has the tree changed". A stored result is then returned when every file outside those paths is as it was when the result was recorded. With no path named, the key and the behaviour are today's, byte for byte, proven by the existing tests unchanged.
2. A result is never returned for a tree that differs in a file outside the named paths, for a command whose stored run failed, was killed or did not finish, or to another thread where today's rules return none. Each is proven by a must-fail fixture through a real run.
3. A result recorded at the run's base commit by one unit's check is returned to another unit's check of the same thread that asks for the same command at the same base commit. A fixture run proves one start for two units.
4. The record of a check, and the stored row, state which paths were left out of the question, and for each command the check asked for whether it was run, reused or killed, with a count and a digest of the list of commands. No argument text is recorded beyond what the log holds today. A fixture proves that two checks with different lists give different digests, and that a reader of the run log can tell a reused result from a run without parsing evidence text.
5. A reused result takes no turn of the machine and no time of the check's limit, as today; the stop document and `status --detail` show a reused command as reused.

## Intent

- Goal: a gate that runs after an earlier gate passed the same long command does not start it again when only files the run's own bookkeeping wrote have changed, and the same base-commit run is not repeated by each unit of a thread; a reader can tell afterwards which commands ran, were reused or killed.
- In scope: a caller-given list of paths left out of the reuse key (CHK-B13); the base key without unit and visit (CHK-B20); per-command state, count, digest and left-out paths on the check record and stored row (CHK-B14, CLRD-B7 neighbourhood); reused shown in the stop document and `status --detail`; a new decision record for the widening with a pointer in the older record; one change note in `0.12.0.json`.
- Out of scope: which paths a workflow package names and any package check (`r3p`); command time limits (CLRD) and the machine's turn; running gate commands in a pipeline (#535); reuse across threads or machines; reading paths from any workspace file.
- Assumptions:
  - A1: the paths are an argument of the engine's call, given by check code, with no declaration file and no setting. If wrong: a declaration surface (workflow model, audit) must be specified.
  - A2: with no path named, the key is unchanged, so stored rows of older runs stay found. If wrong: an upgrade costs one extra run.
  - A3: the base key keeps thread, base commit, argv, program and python path, and drops unit and visit; a killed or unfinished base run is still never reused. If wrong: CHK-B20 scenarios are written differently.
  - A4: the existing assertion that pins one start per unit at the base is the only existing assertion that changes. If wrong: other changes are findings.

## Existing documents

- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: CHK-B13 (stored run and key: argv, folder, python path, program, tree content), CHK-B20 (base run reuse keyed on unit and visit; criterion 3 contradicts the "same visit of the same unit" wording, so it is a spec update), CHK-B14 (what a check returns), CHK-AC9, CHK-AC12.
- `plugins/tempergraph/docs/adr/a-stored-command-run-is-keyed-on-the-trees-content.adr.md`: accepted; keys on every file's content, no exception. The widening is the owner's decision of 2026-12-01 (task text).
- `plugins/tempergraph/docs/specs/command-limit-from-recorded-durations.spec.md`: CLRD-B7 (the check record lists commands given more than the limit); row/record neighbour of the new per-command state.
- `plugins/tempergraph/docs/specs/killed-commands.spec.md`: mentions reused/killed commands; neighbour of the per-command "killed" state.
- `plugins/tempergraph/docs/specs/command-turns.spec.md`: TRN-B1 (a reused result takes no turn), built; unchanged.
- `plugins/tempergraph/docs/specs/command-run-environment.spec.md`: CRE-B6 (reuse only with the same python path); part of the key.
- The stop document and run detail specs state how the stop document and `status --detail` show a check; none states a per-command `reused` marker (search of `reused` in `stop-document*`, `run-detail-document` found nothing).

## Uncertainties

- U1 existing behaviour: how must the new record relate to the accepted record `a-stored-command-run-is-keyed-on-the-trees-content`? The task says a new record that names the older one with a one-line pointer in it (beside it); `decision.rule.md` says a record that changes any part of an accepted decision replaces it whole, restating what holds, with only a pointer in the old one. Shapes which record and which spec link are written. Route: owner
- U2 terms: are the left-out paths exact paths, prefixes or patterns, and what does a path that does not exist mean? The task leaves it to the run, with the spec to state it. Shapes CHK-B13's rule and its scenarios. Route: code
- U3 data: what exactly does the stored row hold (paths, per-command state, count, digest), and which digest and which row format keep older rows readable? Shapes the behaviours of CHK-B14 and the row. Route: code
- U4 existing behaviour: where do `status --detail` and the stop document read a check's commands today, and does a `reused` marker already exist in the run detail document? Shapes which display behaviours are written. Route: code
- U5 life cycle: sharing the base result across units changes the key of base runs stored by earlier runs; are they found or ignored? Detail of upgrade. Route: plan
- U6 failures: criterion 2 says "never returned to another thread where today's rules return none" and criterion 4 says a reader "can tell" a reused result without parsing evidence text; the reader and the measure are not named. Shapes the criterion's observable form (a field of the log row). Route: docs
- U7 data: is a result stored while a left-out path differed returned later when that path differs again in a different way? (the key ignores the path whatever its content). Detail, settled by the key rule of U2. Route: plan

## Gaps

- G1 spec update: left-out paths in the stored-run key. Owner spec `check-contract-and-command-runs.spec.md` (CHK-B13) states the key as the whole tree and no exclusion. Searched `docs/specs/` for "left out", "exclude", "not count": nothing. Findable
- G2 spec update: a run at the base shared by the units of a thread. CHK-B20 states "same visit of the same unit". Findable
- G3 spec gap: per-command state (run, reused, killed), count, digest and left-out paths on a check's record and the stored row. Owner `check-contract-and-command-runs.spec.md` (CHK-B14); neighbours CLRD-B7 and LTG-B7 record other counts. Searched for "digest", "count of the commands": only LTG-B7 for preview calls. Findable
- G4 spec gap: the stop document and `status --detail` show a reused command as reused. Owner: the stop-document spec; searched `stop-document*`, `run-detail-document` for "reused": nothing. Findable
- G5 decision needed: relation of the new decision record to the accepted record (see U1). Owner decision

## Owner decisions

- G5: How is the widening recorded against the accepted record `a-stored-command-run-is-keyed-on-the-trees-content.adr.md`?
  - Options: a) a new record stands beside it, each with a pointer line naming the other (the task's wording; the body of the old record stays); b) a new record replaces it whole, restating what still holds, and the old record gains only a pointer line to the new one and the specs name the new record
  - Default: a
  - If wrong: `decision.rule.md` reads a record that changes part of a decision as a replacement; a note that is then judged wrong costs a rewritten record and a spec link change
- U1: same question as G5; the answer to G5 closes U1.
  - Options: a) beside with pointer lines; b) replaces whole
  - Default: a
  - If wrong: as G5

## Route

- Deliver: code
- Route: discovery
