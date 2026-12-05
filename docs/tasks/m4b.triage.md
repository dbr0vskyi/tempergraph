# Triage: m4b

## Task

`batch-queue/tasks/m4-polish-or-avoidable-repeat.md` (issue #396): the loop must tell a repeat that only made a step polish its own work from a repeat with a fixable cause, file only the second kind, and name the kind of cause. Engine only (`plugins/tempergraph`).

## Acceptance criteria

1. A repeat that only made the step improve its own work is not filed, by count or by attribution: the feedback of a check or a judge was answered by the next attempt of the same unit and item, with a change, and nothing paused between. It is recorded with that reason, counted, and still reaches the local backlog and what reads it.
2. A repeat with a cause that can be fixed so that it does not happen again is filed as today's rules allow, and the finding, the record of the decision and the issue body name the kind of cause from a fixed list of words.
3. Every finding made from a repeat holds its class, polish or avoidable, and the recorded signal that decided it, as ids, words and numbers only. A repeat whose records do not decide it is recorded as undecided and is not filed by this rule alone.
4. A cause that the records show to be of one machine only (load from another process, the network, credentials, the disk, the account's limit) is recorded and not filed; one that recurs in the same form across threads or machines is filed. An operator's `proceed` with the reason word `environment` follows the same rule and no longer files on the word or against it.
5. A test reclassifies the causes of the three live loop issues (#382, #383, #384) from records as the engine wrote them and shows which of their findings file under the rule. The loop's summary, a dry run and a "seen again" comment follow the same decisions; the summary's other figures are unchanged. The specs state the rule within their byte budgets, each new test carries the id it proves, and nothing names a workflow, a unit or a criterion.

## Intent

- Goal: the loop's issues stop being opened for repeats that were the step improving its work after feedback, and every issue it opens for a repeat says what kind of fixable cause it is.
- In scope: classing a repeat as polish, avoidable or undecided from the run's records; the fixed list of cause-kind words; the local-or-recurring rule for causes of one machine, including the `proceed` with reason `environment`; two new record fields (the judge's per-blocker marks, and whether an attempt changed files); the same decisions in the loop summary, the dry run and the "seen again" comment; the specs and tests that state and prove it.
- Out of scope: the rate itself (`m5`); one finding per failed check id (#389); the possibly-related search (#390); the judge's fixable-or-local criterion (`f2b`); the route back from a phase item (`m2`); version numbers and change-note ids (assigned at merge).
- Assumptions:
  - A1: the task's "Proposed design" table is a lead, not binding, and discovery may choose otherwise. If wrong: the specs copy a design the owner did not mean to fix.
  - A2: the owner's rule (D9, D10) is the decision, so the spec edits to FRC-B1, FRC-B19, FRC-B20, FFD-B11, FFD-B15, FFD-B18 and SIL-B11 are requested by this task. No architectural spec is marked, and no accepted decision record is known to be contradicted. If wrong: an owner decision is needed before those behaviours change.
  - A3: the record `loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate` (from `d2-loop-reporting-record`) has not reached this branch. This task is built to what the owner decided and aligned to the record when it merges. If wrong: a behaviour may need rewording, and any mark "changes with request m4b" is removed.
  - A4: the `check_fail` mark `recovered` (FRC-B17) stays as the base of the polish class for checks; whether `judge_blocked` shares one mark with a reason word is a design choice for discovery. If wrong: FRC-B17 and FFD-B11/FFD-B15 are rewritten to a shared mark and discovery writes more behaviours than assumed.

## Existing documents

- `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md`: FFD-B1 to FFD-B20, covering the count, attribution, `rate`, `recovered` (B11, B15), `designed` (B18), no failing thing (B17) and the decision records. It has no class polish/avoidable, no cause-kind words and no local-or-recurring rule.
- `plugins/tempergraph/docs/specs/friction-causes.spec.md`: FRC-B1 to FRC-B20. It records a trip back (B1), a judge block answered by a trip back (B19) and a spent loop budget (B20) as `designed`, and an environmental `proceed` (B14) as `designed`. FRC-B17 marks `recovered` for `check_fail` only. FRC-B18 says a cause reads no text.
- `plugins/tempergraph/docs/specs/self-improvement.spec.md`: SIL-B3 (pattern rule), SIL-B11 (fault sides; `infra` and `host` recorded without filing), SIL-B46.
- `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md`: the `loop_summary` record (SIL-B22).
- Named by the task and not read in full here: `budgets-and-failures.spec.md` (BUD-B1, B8, B11, B16, B17), `judge-and-verdict.spec.md`, `killed-commands.spec.md` (KIL-B4 to B15), `gate-and-human.spec.md` (HUM-B15, B17, B19), `run-events.spec.md` (the new record fields), `loop-filing-state.spec.md` (dry run records).
- `plugins/tempergraph/docs/adr/`: the d2 record is not there yet (A3).
- No spec carries `Kind: architecture`, so there is no `Architectural behaviours` section.

## Uncertainties

- U1 existing behaviour: the specs that say a trip back, the judge block before it and a spent loop budget are `designed` and never filed (FRC-B1, B19, B20, FFD-B18), and an `infra` or `host` cause is recorded without filing (SIL-B11). The task says "some of each" files. Which of these behaviours change, and which causes still stay `designed`? Shapes which behaviours are rewritten and which keep their ids. Route: docs
- U2 terms: "same form" of a cause across threads or machines (criterion 4), "fixable" and "undecided". The task's table gives thresholds (2 or more threads, or 2 or more machine ids, or the same prefix, or the same `infra_cause` with one executor version) but marks the design as not binding. What are the thresholds, and do they fit the pattern rule of SIL-B3 (three runs, three requests)? Shapes the recurrence behaviour. Route: docs
- U3 data: which record fields does the signal use? The `judgement` record lacks `defect_in`, `no_change` and `unread` per blocker, and "the attempt changed files" is kept only in run state. What do the two fields hold? Shapes the run-record behaviours. Route: code
- U4 life cycle: how are findings of old records, made before the fields existed, classed (the task: undecided and not filed)? Does the upgrade of an old thread's findings change? Shapes the undecided rule. Route: code
- U5 names: the fixed list of cause-kind words (`defect_elsewhere`, `judge_unread`, `unchanged`, `repeated`, `paused`, `preview_covered`, `contract`, `tool`, `recurring_environment`) and the field names of class and signal. The task lists the words as proposals. Shapes what the specs fix and what the issue body shows. Route: docs
- U6 scope: does polish apply to `judge_blocked` as well as `check_fail`, and to the `designed` trip-back kinds? The task's table says no polish for a trip back. Shapes which kinds can be polish. Route: docs
- U7 failures: criterion 1 says a polish repeat "still reaches the local backlog and what reads it", and "counted". Where is it counted, and does `m5` read it? Detail of the count's place. Route: plan
- U8 limits: the byte budgets of the two specs, which the task says are at their budgets. Does a behaviour have to move to another spec? Detail: a split is a layout choice the plan can settle. Route: plan
- U9 dependencies: the d2 record has not merged (A3). Detail: the task orders itself after it. Route: plan

## Gaps

- G1 spec gap: classing a repeat as polish, avoidable or undecided from run records, and its recorded signal. Owner capability is `friction-causes.spec.md` for the class and `friction-filing-decisions.spec.md` for the filing decision. Searched `plugins/tempergraph/docs/specs/` for "polish", "avoidable", "undecided": nothing. Findable
- G2 spec gap: the fixed list of cause-kind words in the finding, the decision record and the issue body. Searched for "kind of cause", "cause kind": nothing. The issue body belongs to `loop-issues.spec.md`. Findable
- G3 spec gap: the rule that a cause of one machine only is recorded and not filed, and one that recurs across threads or machines is filed. SIL-B11 (`infra` and `host`) records without filing and is the nearest owner. Searched "recurs", "one machine", "local" in the three specs: nothing for the recurrence. Findable
- G4 spec update: FRC-B1, FRC-B19, FRC-B20, FFD-B18 (and FFD-B11, FFD-B15 for `recovered`; SIL-B11) state the old rules that the owner's decision changes. Findable
- G5 spec update: `proceed` with the reason word `environment` (FRC-B7, FRC-B14, FFD-B18). It currently files nothing and is `designed`, and under criterion 4 it follows the local-or-recurring rule. Findable
- G6 existing behaviour: whether an attempt changed files is kept in the run's state (`changed`, BUD-B16) and written to no record; the `judgement` record's `reread` is read by no cause. Searched `run/nodes.py` and `improve/causes.py`. The owner spec is `run-events.spec.md`, which should state the two new fields. Findable
- G7 spec update: the loop summary, the dry run and the "seen again" comment follow the same decisions. Owners: `loop-summary-and-review-retries.spec.md`, `loop-filing-state.spec.md`, `loop-issues.spec.md`. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
