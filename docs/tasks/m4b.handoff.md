# Hand-off: m4b

## Problem

The loop files an issue for a repeat whenever its count and its judge's answer allow it, whether the step only polished its work after feedback or the cause can be fixed, and it has no rule for which causes of the environment belong to one machine. The specs now state one rule: a finding made of repeats is classed `polish`, `avoidable` or `undecided` from the run's records, with a fixed list of signal words that name the kind of cause; only `avoidable` findings file; a cause of the environment files only when two machines recorded it; and two record fields, the judge's marks of a block and whether an attempt changed files, carry the facts the rule reads. The loop's summary, a dry run and a "seen again" comment follow because they read the same decision.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/repeat-classes.spec.md` (RPC-B1 to RPC-B11, RPC-B13: the class, the signals and what decides each), with its filing consequence in `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B11, FFD-B15)
- G2: `plugins/tempergraph/docs/specs/repeat-classes.spec.md` (RPC-B2 the fixed list of words, RPC-B12 the record of the decision) and `plugins/tempergraph/docs/specs/loop-failure-facts.spec.md` (LFF-B12 the issue body and the comment)
- G3: `plugins/tempergraph/docs/specs/environment-causes.spec.md` (ENC-B1 to ENC-B4). SIL-B11 in `self-improvement.spec.md` stays true as written and is not edited (33 bytes of room): the host side stays recorded only, and the new rule covers the other findings of class `infra`
- G4: `plugins/tempergraph/docs/specs/friction-causes.spec.md` (FRC-B1, FRC-B19, FRC-B20 to class `fault`; FRC-B14 to class `infra` for an environment override; FRC-B17 keeps its id and now says what makes a failed check a repeat, its mark `recovered` replaced by RPC-B1) and `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B11, FFD-B12, FFD-B13, FFD-B15 read the repeat class where they read `recovered`; FFD-B18 keeps its rule and its examples change)
- G5: `plugins/tempergraph/docs/specs/friction-causes.spec.md` (FRC-B7: the operator reason `environment` makes `answer_overrode:environment`; FRC-B14) and `plugins/tempergraph/docs/specs/environment-causes.spec.md` (ENC-B2, ENC-B3: that finding files only when two machines recorded it)
- G6: `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md` (JDG-B25: the marks of a block in the judgement record) and `plugins/tempergraph/docs/specs/run-events.spec.md` (EVT-B29: `changed` on the gate record); `reread` stays as JDG-B23 states it and no rule reads it
- G7: `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md` (SIL-B54: `held_back` counts the new reasons and `recorded` counts every finding), `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B19: a finding recorded with a reason writes nothing, in a dry run too, and the thread's findings keep its class, count, repeat class and signals), `plugins/tempergraph/docs/specs/loop-failure-facts.spec.md` (LFF-B12). The "seen again" comment and the dry run follow the decision with no new behaviour (ISS-B7 and LFS-B14 decide by the same reads and rules)

## Uncertainties closed

- U1: Assumed: the owner's rule is that trips back and spent loop budgets follow the polish or avoidable rule and that `infra` and `host` causes file when fixable (`batch-queue/tasks/d2-loop-reporting-record.md` lines 47-50 and 159; the task lines 5 and 20-24), so FRC-B1, FRC-B19 and FRC-B20 give class `fault` and `answer_overrode:environment` gets class `infra`; the causes that stay `designed` are those that record a person's input or approval, a stop or a cap, an upstream pause or a same-session agent decision (`input`, `approval`, `upstream`, `person_stop`, `cost_cap`, `blocked`, `agent_decided` of FRC-B6, `grant_unused`, `declared_unused`, `subagent_heavy`; `improve/causes.py` lines 34-133). If wrong: a cause the owner meant to file stays unfiled until its class changes, one word in the cause catalog and one example in FFD-B18
- U2: Assumed: a repeat is polish when the next attempt of the same unit and item changed files and its check or judgement passed with no pause between (RPC-B8); an environment cause files when two machines recorded its fingerprint inside the 30-day window (ENC-B2, ENC-B3, parameter `environment.min_machines` 2, provenance `default_no_data`); SIL-B3 is untouched, so an avoidable finding still files as today's rules allow and the task's "2 or more" does not replace its three runs and three requests. If wrong: counting threads of one machine as recurrence would file network and disk causes of one machine, and a stricter count (the pattern rule and two machines) would hold more back; either is one parameter and one count in ENC-B2 to ENC-B4
- U3: Answered: the judge's marks exist as `defect_in`, `no_change` and `unread` on each criterion finding (`plugins/tempergraph/engine/src/tempergraph/contracts.py` lines 810-819; the answer format in `plugins/tempergraph/engine/src/tempergraph/run/judging.py` lines 35-49), `derive` copies `no_change` and `defect_in` onto the blockers and leaves `unread` out (`judging.py` lines 336-338), and the judgement record writes none of them (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 2096-2104); whether the step changed files is `before != after` of the attempt (`nodes.py` line 772) and no record holds it. The fields are JDG-B25 `marks`, an object by criterion id, and EVT-B29 `changed` on the gate record, which `Nodes.gate` writes from the same attempt (`nodes.py` lines 2227-2235)
- U4: Answered: a finding is made once, at the exit of its segment, from that segment's records (`plugins/tempergraph/engine/src/tempergraph/improve/record.py` lines 249-297; `causes.derive` is called only at line 265) and nothing re-derives an older thread's findings. A record that lacks `changed` or `marks` makes a repeat `unrecorded` (RPC-B8, RPC-B9), so a finding made from such records is `undecided` and not filed, where an absent `recovered` read as not recovered and filed (`plugins/tempergraph/engine/src/tempergraph/improve/filing.py` lines 101-102 and 280); an earlier history line with no `repeat_class` is counted as before (FFD-B15)
- U5: Assumed: the signal words are `repaired`, `unrecorded` and the five kinds of cause `defect_elsewhere`, `paused`, `judge_unread`, `unchanged` and `repeated` (RPC-B2); the fields are `repeat_class` and `signals`, because `class` is SIL-B11's. `preview_covered`, `contract` and `tool` are left out: the `self_check` record holds counts and no ids (`commands-left-to-the-gate.spec.md` line 74), and an output-contract retry and a refused tool make no finding of a repeat. `recurring_environment` is the reason `recurring` of ENC-B3, since a recurrence is known only when the finding files. If wrong: a later request adds a word to RPC-B2 together with the record that decides it, and no id changes
- U6: Assumed: both `check_fail` and `judge_blocked` can be polish; a trip back and a spent loop budget are always `defect_elsewhere` (RPC-B10), because the gate's verdict `BACK` says the defect is in an earlier unit. If wrong: a trip back that the earlier unit's first retry fixed would be polish, and RPC-B10 and RPC-AC3 are rewritten

## Changed documents

- `plugins/tempergraph/docs/specs/repeat-classes.spec.md`: new (RPC)
- `plugins/tempergraph/docs/specs/environment-causes.spec.md`: new (ENC)
- `plugins/tempergraph/docs/specs/friction-causes.spec.md`: Purpose, FRC-B1, FRC-B7, FRC-B14, FRC-B17, FRC-B19, FRC-B20 and their criteria; rows under Depends on and Does not own
- `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md`: FFD-B5, FFD-B11, FFD-B12, FFD-B13, FFD-B15, FFD-B17, FFD-B18, FFD-B19 and their criteria, and the rows under Depends on and Does not own
- `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md`: JDG-B25 and JDG-AC16
- `plugins/tempergraph/docs/specs/run-events.spec.md`: EVT-B29 and EVT-AC14
- `plugins/tempergraph/docs/specs/loop-failure-facts.spec.md`: LFF-B12, LFF-AC12 and a row under Depends on
- `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md`: SIL-B54, SIL-AC65 and a row under Depends on; collateral: SIL-AC63 gained the link `DUR-B17` that its existing row under Depends on lacked
- `plugins/tempergraph/docs/specs/overview.spec.md`: two lines for the new specs; collateral: the lines of FFD and of the loop summary were shortened so that the overview stays under 30,720 bytes

## Decisions

- The triage note lists no owner decision (`Owner decisions`: None) and the conversation value was not supplied, so no question went to the owner: each question the owner alone could settle took the reading that changes least of what exists and is listed under Uncertainties closed or Open questions
- A finding keeps its class `fault` and gains `repeat_class` and `signals`, so a polish finding stays a fault that reaches the backlog and the friction judge (`improve/proposals.py` line 181 and `improve/child.py` line 452 read class `fault`) while FFD-B11 and FFD-B15 keep it from filing and from counting (task assumption A4, second branch: the mark `recovered` is replaced by one mark for checks and judge blocks, and FRC-B17 and FFD-B11 to FFD-B15 are rewritten to it)
- A finding is `avoidable` when any of its repeats shows a kind of cause (RPC-B11): filing counts runs, not repeats, so one fixable repeat in a run is enough for the run to count
- `answer_overrode:environment`, an `infra:<cause>` of a session and a check failure marked environmental are the causes of the environment that ENC-B2 and ENC-B3 decide; `usage_limit`, `auth` and `slow_host` are the host's and stay recorded only (SIL-B11)

## Inferred behaviours

- RPC-B13: `trip_back` and `loop_budget_spent` hold `failed`, so that FFD-B17 lets an avoidable one file; read in `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` lines 253-261 (`_names_failing_thing`) and `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` lines 406-408 (`retries_spent` takes the unit's last failed ids and blockers)
- ENC-B1: a check failure marked environmental is a finding of side `workflow` with `failed`, so that a recurring one has a repository to file to; read in `improve/causes.py` lines 126 and 421-422 (class `infra`, side `host`, no `failed` today)
- ENC-B4: the machines of an environment cause are counted over findings of any class; read in `improve/filing.py` lines 101-103 (`_pattern` counts class `fault` only, SIL-B46)
- FFD-B17: `infra:<infra cause>` names a failing thing; `improve/filing.py` lines 31-32 and 253-261 list the naming causes, and an infra cause is an id of `contracts.py` lines 587-597
- RPC-B2 and RPC-B3 to RPC-B9: the order in which the signals are tried and what each one reads; the task's table (lines 36-55 of `batch-queue/tasks/m4-polish-or-avoidable-repeat.md`) is the lead, narrowed to the records that exist
- FFD-B15: a finding of repeat class `undecided` is not counted by the pattern rule, as a polish one is not; the neighbouring rule is FFD-B15 for `recovered`
- FFD-B5: the reason `recurring` for an issue filed on recurrence; the task asks for the record of the decision to name the kind and ENC-B3 needs a reason of its own beside `pattern_met` and `fault`
- RPC-B6, RPC-B8: a block that the judge marks `no_change` (the step's own work cannot fix it, `run/judging.py` lines 45-46) counts as `defect_elsewhere` and not as `unchanged`; `unchanged` reads only the attempt's `changed`

## Open questions

- Is a cause of the environment recurring when two machines recorded it, or also when several threads of one machine did, or only when the pattern rule of SIL-B3 is met on two machines? Options: a) two machines (ENC-B3); b) two threads on any machines; c) the pattern rule and two machines. Until answered: a
- May a finding `undecided` file by another path, such as the publish judge of the request that follows this one? Options: a) no path files it; b) a judge may file it. Until answered: a
- Does an `infra:<cause>` recorded at two units on two machines count as one recurrence, or only at one unit? Options: a) the fingerprint, which holds the unit; b) the cause without the unit, as one issue per cause is made (ISS-B7). Until answered: a
- Are `preview_covered`, `contract` and `tool` kinds of cause the owner wants named? Options: a) left out until a record decides them; b) added now with new record fields. Until answered: a

## Left to the plan

- U7: where the polish count is kept for the rate of request `m5`: `signals` `repaired` on each finding and `held_back` `polish` in each summary exist after this change; the plan says whether `m5` needs more
- U8: byte budgets: two new specs hold the rules, FRC and FFD shrank, SIL is unedited; the plan runs `tests/test_spec_budget.py` and the preview of the gate
- U9: the d2 record is not on this branch; the plan aligns its wording when it merges and removes any mark "changes with request m4"
- The test of criterion 5 reclassifies #382, #383 and #384 from records written by the engine before `marks` and `changed` existed: a block whose next judgement does not block, or a check that passes at the next attempt, is `unrecorded`, so its finding is `undecided` and files nothing; a block whose next judgement blocks on the same criterion is `repeated`, so its finding is `avoidable` and files as today's rules allow. The plan finds the fixtures of the owner's machine, or builds them to that shape
- How `derive` pairs a failed check or a block with the next attempt of its unit and item (a look-ahead over the segment's records), including a step session that failed between and an item of a mapped unit
- Where the retry budget spent at a gate counts as `paused` when the run ends with no pause record (run exit reason `budget`), and which unit it is read at
- The order in `filing.decide`: the repeat class is read before the count and attribution rules, and the environment rule before the early return for a class other than `fault`
- SIL-B18 and SIL-B35 say "a friction finding" (filed on its judge's answer, not filed without one); the plan reads them as findings of class `fault`, the only ones the judge is asked about (`improve/child.py` line 452), so ENC-B3 files a class `infra` finding with no judge answer and contradicts neither
- Reading an older history line that holds `recovered` true: FFD-B15 counts a line with no `repeat_class` as before, so for 30 days such a line counts; the plan says whether to read it as polish
- Remedy texts of `environmental`, `answer_overrode:environment` and `infra` say "Recorded only"; a finding that files needs a remedy that names the check or the environment (ENC-B1, FRC-B14)
- The friction judge still lists a polish finding (class `fault`); whether to leave it out of the prompt to save its session is a plan choice, since FFD-B11 records it whatever the judge answers
- `improve/params.py` gains `environment.min_machines` (2, `default_no_data`) as IMD-B23 asks of every threshold; the code comments that cite FRC-B17 move to RPC-B1
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md` says a trip back, a spent loop budget and an `answer_overrode:environment` are `designed` and that a repaired check failure is `recovered`: it is updated with the code
- A person's `retry` and the findings made from decisions (`retry_passed_unchanged`, `retry_same_failure`) hold no repeat class; `retries_spent`, `check_repeat`, `no_change`, `retry_burst` and `retry_same_path` keep today's rules and hold none either
- The executor version is not compared when an infra cause recurs (the task's table asks for one); the finding of an infra cause holds none today

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 452, 629-637): the judge's candidates are the findings of class `fault`; the records `issue_filed`, `issue_commented` and `loop_result` take `reason` and the counted figures there, the place for `repeat_class` and `signals`
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_summary.py` (lines 53-60): `_held_back` counts the recorded results by reason, so a new reason needs no change
- `plugins/tempergraph/engine/src/tempergraph/improve/record.py` (lines 159, 285-299): `ANSWER_FIELDS` names `recovered`; the finding line takes its class from the catalog or the finding
- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (line 181): the backlog clusters only findings of class `fault`, which is why a polish finding still reaches it
- `plugins/tempergraph/engine/src/tempergraph/improve/issue_context.py` (lines 98, 136, 168): lists the same decision causes as `filing.py` and reads the `infra` and `slow_host` classes
- `plugins/tempergraph/engine/src/tempergraph/improve/promotion.py` (line 317): counts findings of class `fault` by side
- `plugins/tempergraph/engine/src/tempergraph/improve/escape.py` (line 90): writes the class of its own finding from the catalog
- `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (lines 279-285, 336-338): `unread` feeds the re-read and is not copied onto a blocker
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1623-1660): the check record and the escalations that end an attempt, read for the next attempt's records
- `plugins/tempergraph/engine/tests/test_spec_budget.py` (line 45): `test_every_spec_within_budget` reads every spec

## Reading list

- `plugins/tempergraph/docs/specs/repeat-classes.spec.md` (RPC-B1 to RPC-B13): the class, signal and record rules the plan implements
- `plugins/tempergraph/docs/specs/environment-causes.spec.md` (ENC-B1 to ENC-B4): the local-or-recurring rule and the environmental finding
- `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B5, FFD-B11, FFD-B12, FFD-B13, FFD-B15, FFD-B17, FFD-B18, FFD-B19, FFD-B20, FFD-AC20): how the decision reads the class and the reasons it records
- `plugins/tempergraph/docs/specs/friction-causes.spec.md` (FRC-B1, FRC-B7, FRC-B14, FRC-B16, FRC-B17, FRC-B19, FRC-B20): the classes of the causes, what makes a failed check a repeat, and the kind of an override
- `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md` (JDG-B13, JDG-B15, JDG-B23, JDG-B25): the marks and the judgement record
- `plugins/tempergraph/docs/specs/run-events.spec.md` (EVT-B12, EVT-B16, EVT-B29): the gate record that carries `changed`
- `plugins/tempergraph/docs/specs/loop-failure-facts.spec.md` (LFF-B4, LFF-B12): the evidence line of an issue and a comment
- `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md` (SIL-B54, SIL-AC65): `held_back` by reason
- `plugins/tempergraph/docs/specs/self-improvement.spec.md` (SIL-B3, SIL-B11, SIL-B18, SIL-B35, SIL-B46): the pattern rule, class and side, filing and the judge's answer
- `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` (lines 17-147, 281-477): the catalog, `cause_of` and `derive`, where the class, the signals and the new causes' facts are made
- `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (lines 94-116, 200-299): `_pattern`, `decide`, `_counted`, `_judged`, the polish and environment branches
- `plugins/tempergraph/engine/src/tempergraph/improve/record.py` (lines 159, 249-310): the finding line and its fields
- `plugins/tempergraph/engine/src/tempergraph/improve/params.py` (lines 20-30): the parameter records
- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 452, 629-637): the judge's candidates and the decision records
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 740-790, 2037-2110, 2227-2245): `changed`, the judgement record and the gate record
- `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (lines 35-49, 279-353): the marks and `derive` of a verdict
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 587-597, 809-819): the infra causes and the judge's marks on a criterion finding
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (lines 7, 11, 31): the text the code change makes false
- `batch-queue/tasks/m4-polish-or-avoidable-repeat.md` (lines 30-72): the task's proposed table, the lead for the signals
