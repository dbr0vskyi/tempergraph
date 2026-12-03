# Hand-off: frule

## Problem

The loop files a finding as a new issue, or adds a "seen again" comment, whenever its judge attributes it and the count allows. So the filed backlog holds records of the system doing its designed work and findings that name nothing to act on (26% actionable in the owner's measurement). The task's rule: a friction finding files only when it names a failing thing at one unit; four causes that record the system working (a trip back, a judge block that the gate answered by sending the run back, an operator's answer past a failure the check marked environmental, a spent loop budget) get class `designed` and are never filed; a dry run, the "seen again" comment and the loop's summary follow the same decisions.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B17, FFD-B19; FFD-AC17, FFD-AC19, FFD-AC20): a friction finding files only when it names a unit and a failing thing, and is recorded `no_failing_thing` otherwise; a recorded finding sends nothing and queues nothing, and stays in the thread's findings
- G2: `plugins/tempergraph/docs/specs/friction-causes.spec.md` (FRC-B1 and FRC-B14 changed, FRC-B19 and FRC-B20 new; FRC-AC1 and FRC-AC14 changed, FRC-AC19 and FRC-AC20 new) for the class of the four causes, and `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B7 limited to class `fault`, FFD-B18, FFD-AC18) for the decision a `designed` finding gets
- G3: `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B19, FFD-AC19): the dry run, the "seen again" comment, the pre-bind and the bound comment share the one finding decision, so a finding recorded with a reason leaves no `would_*` record, no draft and no comment; code read: `improve/child.py` 597, `improve/filing.py` 1076-1081
- G4: `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md` (SIL-B54, SIL-AC65): the summary's `held_back`, the findings recorded instead of filed, counted by reason

## Uncertainties closed

- U1: Answered: a finding holds one unit string and no list (`plugins/tempergraph/engine/src/tempergraph/improve/causes.py` 271-272, 411-416); the causes made at a run's exit hold an empty unit (`retries_spent` on a budget exit, `person_stop`, `cost_cap`, `attempt_cap`, `finalizer_undelivered:<outcome>`, lines 372-385; FRC-B2 and FRC-B3 say they name no unit). `from_unit` is a second reference of one finding, never a second unit (241-242; FRC-B9). So "at one unit" means the finding names a unit, and FFD-B17 holds back one that names none.
- U2: Answered: the cause codes that end in the id, class or name of what failed are `judge_blocked:<criterion id>` (`causes.py` 334-336; `improve/prebinding.py` 20 names it the one cause whose detail is a criterion id), `tool_access:<refusal class>` (347-349), `unknown_tool_name:<tool name>` (326-328) and `grant_missing:<capability>` (408-410). `check_fail:<unit>` ends in the unit and the failed ids stay on the `check` record (329-333), so it names nothing until a finding holds them; `executor_error:unknown` ends in a constant (324-325); `escalation:<reason>`, `retry_passed_unchanged:<reason>`, `finalizer_undelivered:<outcome>` and `guard:discarded` end in a word; `retries_spent`, `retry_burst`, `gap_escalation`, `blocked_without_check`, `no_change`, `agent_decided:<pause cause>` and the digest causes carry none. FFD-B17 lists the four codes and adds "holds the id of a failed criterion or check finding", which `criteria` of FRC-B8 already is and which `check_fail` becomes once its finding holds failed ids (A4).
- U3: Answered: the judge node writes the `judgement` record with its `blockers` (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py` 2082-2090) and the gate node then writes the unit's `gate` record with `verdict` and `token` (2219-2221); `derive` reads both in order and pairs neither (`causes.py` 297-299, 334-336), and FRC-B1 covers only the gate's trip back. FRC-B19 reads "a judge block after which the gate sent the run back" as: the gate of the same unit and item that follows the judgement routed the run back, which is FRC-B1's condition (verdict and token `BACK`).
- U4: Answered: the class set already holds `designed` (`causes.py` 17; SIL-B11), a finding's own class overrides the catalog's (`improve/record.py` 291; `causes.py` 396-404 and 411-416, the precedent of FRC-B6) and `cause_of` already classes by a code's suffix (138-145). So the change is a reclassification with no new class value and no new cause code: `trip_back` and `loop_budget_spent` take class `designed` as causes, `answer_overrode:environment` by its kind, and `judge_blocked` per finding by FRC-B19's condition. The fingerprint is unchanged, and SIL-B46 keeps earlier `designed` runs out of a fault finding's count.
- U5: Assumed: one reason for criterion 1, `no_failing_thing`, with no separate word for a finding that names no unit (the record shows its unit and cause), and the class word `designed` for the four causes, which `decide` already gives any class other than `fault` (`improve/filing.py` 205-206; `tests/test_loop_child.py` 133). If wrong: a second word joins FFD-B17 and the summary needs no change, because SIL-B54 counts whatever reason a decision carries.
- U6: Answered: the "seen again" comment shares the one decision: `improve/child.py` 597 decides each candidate, `filing._file` (`improve/filing.py` 1076-1081) turns each decision that is not `file` into a `recorded` result and sends only `file` decisions to `_decide` (887-979), which picks the comment or the create, and a dry run calls the same `_decide` (982-1022). A hold-back inside `decide` therefore stops the issue, the comment, the outbox entry, the `would_*` records and the draft, with no change to the comment path. Not shared: `_redeliver` (731-755) and `_comment_bound` (680-709) send entries queued earlier without `decide` (see Left to the plan).

## Changed documents

- `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md`: Purpose, Depends on and Does not own gain the new rows; FFD-B7 limited to class `fault`; FFD-B12 gains the reason `no_failing_thing`; scenarios and criteria of FFD-B10, FFD-B11 and FFD-B13 (FFD-AC10, FFD-AC11, FFD-AC13, FFD-AC15) say that the finding names a failing thing; FFD-B17 to FFD-B19 and FFD-AC17 to FFD-AC20 are new
- `plugins/tempergraph/docs/specs/friction-causes.spec.md`: Purpose and Depends on; FRC-B1 and FRC-AC1 (class `designed`); FRC-B14 and FRC-AC14 (`answer_overrode:environment` is `designed`); FRC-B19, FRC-B20, FRC-AC19 and FRC-AC20 are new
- `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md`: Purpose and Depends on; SIL-B54 and SIL-AC65 are new
- Collateral, each because the rule made a statement false: `plugins/tempergraph/docs/specs/self-improvement.spec.md` (SIL-B15 no longer files a workflow issue for agent rescues; the scenario of SIL-B18 uses `judge_blocked` where it used `gap_escalation`; four Depends on rows that the changed SIL-B15 links; 18 bytes fewer than before), `plugins/tempergraph/docs/specs/supervision-metrics.spec.md` (SUP-B7 clusters agent rescues and files no issue for them; one Depends on row), `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B7 scenarios and SRV-AC15 name `tool_access` where they named `tool_repeat`), `plugins/tempergraph/docs/specs/runs-without-a-final-exit.spec.md` (the scenario of SIL-B47 and SIL-AC43 pause on `tool_access` where they paused on `gap_escalation`)
- `plugins/tempergraph/docs/tasks/frule.handoff.md`: new

Sizes after the edits, counted from line lengths (no shell in this step): the friction causes spec is about 29.1 KB in 208 lines and the friction filing decisions spec about 27.7 KB in 192 lines, both under the 30,720-byte budget with about 1.5 KB and 3 KB left; the batch notes put the self-improvement spec at 30,705 bytes before, and the edits there are 18 bytes net smaller.

## Decisions

- The triage note lists no owner decision and the run holds no answers file, so no decision is `answered` or `default taken`.
- A3 is checked: `plugins/tempergraph/docs/adr/review-observations-are-candidates-corroborated-before-they-file.adr.md` makes a review observation file nothing alone and corroborates a model-free finding that files by itself, and the rule only adds a condition to that finding; `plugins/tempergraph/docs/adr/the-engine-names-no-workflow.adr.md` is met because no behaviour names a workflow, a unit or a criterion of one. No record is moved and no record is written.
- Scope of the rule (criterion 1): friction findings that the judge's answers decide (SIL-B18). The answer causes and `resume_no_progress` keep their count-only rules (FFD-B7, FFD-B8), as the task's proposed design and its out-of-scope list say, and the outcome lens keeps SIL-B7 and SIL-B34.
- The rule sits after the existing tests: a finding that would not file keeps its reason (`not_judged`, `not_attributed`, `few_answers`, `below_count`, `recovered`, `base_rate_unknown`, `base_rate`) and the numbers of FFD-B4; only a finding that would have filed is recorded `no_failing_thing`. So the summary's `no_failing_thing` is exactly the filings the rule removed.
- `check_fail` is not in the list of four (A4): it files only when its finding holds the id of a failed check finding, which the next request gives it. Until then no cause marked `rate` files, and the scenarios of FFD-B10, FFD-B11 and FFD-B13 say "names a failing thing" or "holds the id of a failed check finding" so that they stay true.
- "A spent loop budget" is the cause `loop_budget_spent` (FRC-B20); the operator-answer causes beyond the environmental case, `answer_overrode:budget` among them, are out of scope and unchanged.

## Inferred behaviours

- FFD-B17: the list of four causes and the clause "holds the id of a failed criterion or check finding" are read in `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` (326-336, 347-349, 408-410) and `plugins/tempergraph/engine/src/tempergraph/improve/prebinding.py` (20); the task names the kinds of thing, not the causes; the position after the existing reasons is a choice (`plugins/tempergraph/engine/src/tempergraph/improve/filing.py` 197-265)
- FFD-B18: read in `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (205-206) and tested in `plugins/tempergraph/engine/tests/test_loop_child.py` (133)
- FFD-B19: read in `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (1076-1081, 887-979, 982-1022); LFS-B2 (third scenario) and LFS-B5 state the dry-run half for findings that would file
- FRC-B19 (class `fault` when any judgement that blocked on the criterion was not followed by a trip back): the group rule of `agent_decided` in `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` (396-404) and FRC-B6
- FRC-B20: the cause is made at `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` (352-353), tested in `plugins/tempergraph/engine/tests/test_improve.py` (53-54), and no spec stated it; HUM-B17 gives the pause
- SIL-B54 counts every reason, `autonomy_record` included, not only the new ones: `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (598-600) and `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (1076-1081) give each of them one `recorded` result
- SIL-B15 and SUP-B7 lose their issue: SUP-B7's scenario is an agent answering an environmental escalation with `proceed`, which criterion 2 names as the system working, and `agent_decided` names no failing thing (criterion 1)

## Open questions

- Should a cluster of `agent_decided` findings still file one workflow issue, as SIL-B15 and SUP-B7 said? Options: a) hold it back as every finding that names no failing thing, which is what is written; b) exempt `agent_decided` in FFD-B17 and restore SIL-B15 and SUP-B7. Until answered: a.

## Left to the plan

- U7: the byte budgets of the two specs. Counted from line lengths: the friction causes spec has about 1.5 KB left and the friction filing decisions spec about 3 KB; the plan adds no text to them, and measures both with the gate's own figure before it ends
- The tests whose fixtures file a finding that names nothing must name something (a `judge_blocked` or a `tool_access` finding, or a finding that holds the id of a failed check finding): `tests/test_filing.py` (the base finding is `retry_burst`), `tests/test_friction_replay.py` (the steady cause `empty_output`, `context_bloat`, `idle_burn`, `retry_same_path`), `tests/test_friction_base_rate.py`, `tests/test_pause_findings_at_final_exit.py` and `tests/test_pause_hand_on.py` (`gap_escalation`), `tests/test_review_corroboration.py` (the corroborated `tool_repeat`), `tests/test_loop_issues.py`, `tests/test_loop_child.py`, `tests/test_loop_summary.py`
- The name of the field in which a finding holds the id of a failed check finding or an error class: `criteria` exists (FRC-B8) and the next request (`f-body-dropped-facts`) adds the rest; the plan picks one field the rule reads, the check record's own name `failed` (CHK-B26) being the likely one
- Entries queued before the rule: `_redeliver` and `_comment_bound` send them without `decide`, so an entry of a finding that is now held back goes out unless it has expired; the plan says whether it is dropped or left to expire (ISS-B18)
- `tool_access:unclassified` (a refusal with no class, `causes.py` 349): the plan says whether it names a class; the spec names none
- Findings held back for naming are class `fault` and the friction judge is still asked about them (`child.py` 449); whether the judge should be spared the cost of asking is not asked by the task and is unchanged
- Whether `status --detail` or `attention` shows `held_back` is not asked (SIL-AC63 and SIL-AC64 show `filing`, `capped` and `issue_cap` there); a summary written before the field exists has none, and a reader treats it as empty
- A judgement with no gate record after it in the segment (the run stopped between them) is not followed by a trip back, so its finding is class `fault`; a map's judgement pairs with the gate of the same item
- Readers of class `fault` change with the class: the friction lens in dev mode fires on faults only, so a run whose only findings are the four causes no longer starts a loop child (`improve/lenses.py` 62); clusters and promotion counts read faults only (`improve/proposals.py` 140 and 181, `improve/promotion.py` 317); the plan checks their tests
- The replay of criterion 4 is FFD-AC20: one fixture thread with the four cases and one finding that names a criterion, run through the loop child with the memory code host, in a filing and in a dry run

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/lenses.py` (22-23, 62): the friction lens reads `class == fault`; `trip_back`, `loop_budget_spent`, the environmental override and a judge block sent back leave it
- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (140, 181): clusters take only class `fault`
- `plugins/tempergraph/engine/src/tempergraph/improve/promotion.py` (317): fault counts take only class `fault`
- `plugins/tempergraph/engine/src/tempergraph/improve/record.py` (222-225, 291): the coverage test of friction findings and the line that lets a finding's own class win over the catalog's
- `plugins/tempergraph/engine/src/tempergraph/improve/prebinding.py` (20, 45): holds `judge_blocked` as the one cause with a criterion id, a copy of what FFD-B17 lists
- `plugins/tempergraph/engine/src/tempergraph/improve/review.py` (147, 153): ranks causes by name, among them `agent_decided`
- `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (476): where the loop budget is spent, the pause reason `loop_budget`

## Reading list

- `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B7, FFD-B12, FFD-B17 to FFD-B19, FFD-AC17 to FFD-AC20; the scenarios of FFD-B10, FFD-B11, FFD-B13): the filing behaviours the plan implements
- `plugins/tempergraph/docs/specs/friction-causes.spec.md` (FRC-B1, FRC-B14, FRC-B19, FRC-B20, FRC-AC1, FRC-AC14, FRC-AC19, FRC-AC20): the class changes
- `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md` (SIL-B54, SIL-AC65): the `held_back` field
- `plugins/tempergraph/docs/specs/self-improvement.spec.md` (SIL-B15, SIL-B18, SIL-B46): the agent-rescue behaviour that no longer files, the scenario that now names `judge_blocked`, and the count of faults only
- `plugins/tempergraph/docs/specs/supervision-metrics.spec.md` (SUP-B7): the cluster that files no issue
- `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B7, SRV-AC15): the corroboration scenarios whose finding must name something
- `plugins/tempergraph/docs/specs/runs-without-a-final-exit.spec.md` (SIL-B47, SIL-AC43): the scenarios whose pause finding must name something
- `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (27-30, 197-265, 680-755, 887-1022, 1053-1089): `decide`, the two paths that send queued entries, the shared `_decide`, the dry-run records and the recorded results
- `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` (29-135, 138-145, 164-255, 258-416): the catalog, the suffix classes, the answer causes and `derive` (the gate and judgement records at 297-299 and 334-338, the budget pause at 352-353, the class precedent at 396-404)
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_summary.py` (51-69): `build`, where `held_back` is counted from the results
- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (449, 568-642): the candidates, the decision, the autonomy hold, the result records and the summary call
- `plugins/tempergraph/engine/src/tempergraph/improve/record.py` (222-225, 291): how a finding gets its class
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (2082-2090, 2219-2224): the judgement and gate records that FRC-B19 pairs
- `plugins/tempergraph/engine/tests/test_filing.py` (19-52, 68-91): the fixture finding (`retry_burst`) and the filing assertions the rule changes
- `plugins/tempergraph/engine/tests/test_friction_replay.py` (18-104): the replay through the loop child that FFD-AC20 follows, and its unnamed fixture causes
- `plugins/tempergraph/engine/tests/test_friction_causes.py` (255-333): the cause fixtures and the class assertions of FRC-AC6 that FRC-AC19 follows
- `plugins/tempergraph/engine/tests/test_improve.py` (53-54): the table that makes `loop_budget_spent` from a budget pause
- `plugins/tempergraph/engine/tests/test_loop_child.py` (133): the assertion of the reason `designed`
- `plugins/tempergraph/engine/tests/test_friction_base_rate.py` (FFD-AC10 to FFD-AC16; lines 46-295): searched, not read in full; its fixtures name unnamed causes and must name a failing thing
- `plugins/tempergraph/engine/tests/test_answer_filing.py` (FFD-AC7 to FFD-AC9; lines 48-120): searched, not read in full; the answer causes keep their rule and a test for the environmental kind joins it
- `plugins/tempergraph/engine/tests/test_loop_summary.py` (SIL-AC14, SIL-AC16, SIL-AC64; lines 52-168): searched, not read in full; where the summary's `held_back` is tested
- `plugins/tempergraph/engine/tests/test_pause_findings_at_final_exit.py` (SIL-AC39, SIL-AC43, SIL-AC48; lines 60-514): searched, not read in full; the `gap_escalation` fixtures whose filing outcome changes (SIL-AC43 at 123)
- `plugins/tempergraph/engine/tests/test_pause_hand_on.py` (SIL-AC57, SIL-AC59; lines 71-220): searched, not read in full; the held-then-lifted fixtures that file one issue for a pause finding
- `plugins/tempergraph/engine/tests/test_review_corroboration.py` (SRV-AC15; lines 26-114): searched, not read in full; the corroboration fixture built on the `tool_repeat` finding
- `plugins/tempergraph/engine/tests/test_dry_run_matches_filing.py` (LFS-AC9, LFS-AC10, LFS-AC14; lines 71-139): searched, not read in full; the check that a dry run equals a filing, which FFD-B19 extends to findings recorded with a reason
