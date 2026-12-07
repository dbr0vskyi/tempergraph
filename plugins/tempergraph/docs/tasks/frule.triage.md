# Triage: frule

## Task

`batch-queue/tasks/f-rule-filing-rule.md` (issue #372): the loop files a finding only when its cause names a failing thing at one unit, and never files a cause that records the system working. Engine only.

## Acceptance criteria

1. A finding is sent as a new issue only when its cause names a failing thing (a criterion id, a check finding id, a tool name, an error class) at one unit. A finding that does not is recorded with a reason that says so, is neither sent nor queued, and still reaches the local backlog and what reads it.
2. A cause that records the system working is not filed and is recorded as designed with its count: a trip back; a judge block after which the gate sent the run back; an operator's answer past a failure the check recorded as environmental; a spent loop budget. The rule reads cause classes, gate verdicts and reason words only, and names no workflow, unit or criterion.
3. A dry run shows the same decisions with no write, and the loop's summary counts the findings held back by each reason. A "seen again" comment on an open loop issue follows the same rule.
4. A replay test over fixture records holding one case of each class above, and one finding that names a criterion at one unit, gives exactly the filings criteria 1 and 2 say. The specs state the rule within their byte budgets (`friction-filing-decisions.spec.md`, `friction-causes.spec.md`), each new test carries the id of the criterion it proves, and the engine suite, `ruff check src tests` and `mypy` pass.

## Intent

- Goal: the issues the loop files are actionable faults at one place, not records of the system doing its designed work, so that the filed backlog is mostly actionable (measured: 26% actionable now, 80%+ with the rule).
- In scope: one filing rule in the loop's decision (a finding without a named failing thing at one unit is held back with a reason); a rule that classes four working-as-designed causes as `designed` with their count; the same decisions in a dry run; the loop summary counting held-back findings by reason; the "seen again" comment following the same rule; the two specs and tests.
- Out of scope: the facts in the body of a finding (`f-body-dropped-facts`); a judge's grade of a report; the cause allow-list an operator sets; the operator-answer causes beyond the environmental case; `resume_no_progress` (FFD-B8) unless discovery finds it must change; any workflow name in the engine.
- Assumptions:
  - A1: the task's order dependency holds, `f8-no-mention-and-marker` has merged into `improve/filing.py` before the code step. If wrong: the code step meets conflicting edits of the same file.
  - A2: "designed" is the existing class `designed` of FRC and SIL-B11 (not a new class), and a held-back finding still counts toward the local backlog. If wrong: the class set and the backlog spec change.
  - A3: the proposed design is not binding and no accepted decision record is moved (the task says so; names read only, the records `the-engine-names-no-workflow` and `review-observations-are-candidates-corroborated-before-they-file` were not opened in this step). If wrong: a criterion conflicts with a record and the owner is asked.
  - A4: a check failure is "named" only once its finding carries failed ids (`f-body-dropped-facts`); until then such findings are held back under criterion 1's reason. If wrong: many check findings stay unfiled longer than intended.

## Existing documents

- `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md`: owns which findings file (FFD-B1 to FFD-B16), their reasons and the loop's records. FFD-B7 says the four answer causes file by the pattern rule alone, including an environmental one (FRC-B7 `answer_overrode:environment` is not in FFD-B7's list, but the task says it files by count today); no behaviour says a finding must name a failing thing at one unit or that a held-back finding gets a reason.
- `plugins/tempergraph/docs/specs/friction-causes.spec.md`: owns causes, class and side. FRC-B1 gives `trip_back` class `fault`, which criterion 2 changes to `designed` for the working case; FRC-B14 says the answer causes are faults whoever decided; nothing states a judge block followed by BACK.
- `plugins/tempergraph/docs/specs/self-improvement.spec.md` (SIL-B3, SIL-B11, SIL-B18) and `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md` (SIL-B22): the pattern rule, class meaning and the `loop_summary` record where held-back counts go.
- No spec in the repository is marked `Kind: architecture`.

## Uncertainties

- U1 terms: what is "one unit" for a finding whose cause names no unit (`attempt_cap`, `finalizer_undelivered`) or several? Shapes which findings are held back. Route: code
- U2 existing behaviour: which cause codes today name a failing thing (criterion, check finding id, tool, error class) and which do not? Shapes the rule's definition of "named". Route: code
- U3 existing behaviour: how is "a judge block after which the gate sent the run back" read from run records (the `judgement` and gate records), and does FRC-B1 already carry it? Shapes the new designed cause. Route: code
- U4 data: are `trip_back`, judge-block and spent-budget findings "designed" as a new class value, a new cause code, or a reclassification of existing causes (FRC-B1 says `fault`)? Shapes FRC behaviours. Route: docs
- U5 data: what does the "reason that says so" look like (a new record reason beside `below_count` and `base_rate`), and is it a distinct reason per case? Shapes FFD reasons list. Route: docs
- U6 existing behaviour: how does the "seen again" comment path decide today, and does it share `filing.decide`? Shapes the criterion 3 behaviour. Route: code
- U7 limits: the specs' byte budgets (30,720 bytes): how much room is left in the two specs? Detail; a split may be needed. Route: plan

## Gaps

- G1 spec gap: a finding files only when its cause names a failing thing at one unit, and one that does not is recorded with a reason, neither sent nor queued, still in the local backlog. Searched `friction-filing-decisions.spec.md` and `self-improvement.spec.md` for "names", "failing thing", "one unit", "held back": nothing. Owner: `friction-filing-decisions.spec.md`. Findable
- G2 spec update: a cause that records the system working (trip back, judge block then BACK, environmental operator answer, spent budget) is `designed` with its count and is not filed; FFD-B7 and FRC-B1 and FRC-B14 state otherwise. Owners: `friction-causes.spec.md` (class) and `friction-filing-decisions.spec.md` (FFD-B7). Findable
- G3 existing behaviour: the dry run's `would_file` records and the "seen again" comment follow the same decision as a filing. Code in `improve/filing.py` (`decide`) does this and no spec states it for the new reason. Owner: `friction-filing-decisions.spec.md`. Findable
- G4 spec gap: the loop summary counts findings held back by each reason. Searched `loop-summary-and-review-retries.spec.md` for "held back", "reason": no count by reason. Owner: `loop-summary-and-review-retries.spec.md`. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
