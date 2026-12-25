# Friction filing decisions

## Purpose

How the answers of the loop's friction judge decide whether a friction finding files, which findings file by the count with no answer, the share of a workflow's threads under which a finding of a cause marked `rate` files by the count, the failing thing at one unit that a friction finding must name to file, and what the loop writes about each decision: when the answers recorded for a fingerprint attribute it, the one reason that a finding which is not filed carries, what it leaves unwritten, the numbers and the reason that the loop's records hold, and what the judge is told about attribution. An answer is an entry of the loop's record of what its judge answered ([SIL-B36](self-improvement.spec.md)), and the exit is the final exit whose findings the loop is deciding on ([SIL-B9](self-improvement.spec.md)). Workflow owners and the engine's maintainers who read a thread's `loop.jsonl` to see why a finding did or did not file depend on it.

## Depends on

- `check-contract-and-command-runs.spec.md`: the criteria a check record names as failed (CHK-B26)
- `environment-causes.spec.md`: a finding that files on its recurrence (ENC-B3)
- `friction-causes.spec.md`: the causes of what a decision answered (FRC-B7 to FRC-B12); the mark `rate` (FRC-B16)
- `gate-and-human.spec.md`: what a decision answered (HUM-B19)
- `loop-failure-facts.spec.md`: the error classes of an engine error (LFF-B1)
- `loop-filing-state.spec.md`: the records and drafts of a dry run (LFS-B8, LFS-B9)
- `loop-issues.spec.md`: what an id is by its form (ISS-B10)
- `loop-report-fields.spec.md`: the ids a report shows (LRF-B3)
- `loop-summary-and-review-retries.spec.md`: the `loop_summary` record (SIL-B22)
- `promotion-check.spec.md`: the runs that a window leaves out (PRO-B8)
- `repeat-classes.spec.md`: the repeat class of a finding (RPC-B1)
- `runs-without-a-final-exit.spec.md`: the loop records what its friction judge answered (SIL-B36)
- `self-improvement.spec.md`: pattern rule (SIL-B3); filing by attribution (SIL-B18); class (SIL-B11)

## Does not own

- The pattern rule that files a finding and what the loop does without an answer (SIL-B18, SIL-B3, SIL-B35): `self-improvement.spec.md`
- Which causes are marked `rate` and which have class `designed`: `friction-causes.spec.md`
- The records and drafts that a dry run writes: `loop-filing-state.spec.md`
- What a `loop_summary` record holds: `loop-summary-and-review-retries.spec.md`
- What a filed issue or comment holds: `loop-issues.spec.md`
- The hold of a finding that would file: `loop-held-findings.spec.md`

## Behaviours

### FFD-B1 A finding files by the count only on a majority of its recorded answers

WHEN a friction finding of a cause that files by its judge's answers, whose confidence is below `friction.file_confidence`, has a fingerprint that meets the pattern rule of [SIL-B3](self-improvement.spec.md) THE loop SHALL file it only if at least two answers of the friction judge are recorded for that fingerprint inside `pattern_rule.window_days` ([SIL-B36](self-improvement.spec.md)), this exit's answer included, and more than half of them are `attributed: true`.

- GIVEN a fingerprint that meets the pattern rule and three recorded answers inside the window, attributed at 0.5, not attributed at 0.5 and, at this exit, attributed at 0.5 WHEN filing runs THEN one issue is filed
- GIVEN two recorded answers, an earlier one not attributed and this exit's attributed at 0.5, with the pattern rule met WHEN filing runs THEN the finding is recorded and no issue is filed
- GIVEN an attributed answer recorded 31 days before and this exit's attributed at 0.5, with the pattern rule met WHEN filing runs THEN the finding is recorded and no issue is filed

### FFD-B2 A finding that is not attributed is recorded `not_attributed`

WHEN a friction finding of class `fault` and of a cause that files by its judge's answers, which its judge answered for, is not filed because the judge did not attribute it at this exit, at any confidence, or because its fingerprint meets the pattern rule of [SIL-B3](self-improvement.spec.md) on two or more recorded answers of which not more than half are attributed, THE loop SHALL record it `not_attributed`.

- GIVEN a finding that its judge marked not attributed at 0.9, with the pattern rule met WHEN filing runs THEN it is recorded `not_attributed` and no issue is filed
- GIVEN two recorded answers, an earlier one attributed and this exit's not attributed WHEN filing runs THEN the finding is recorded `not_attributed`
- GIVEN two recorded answers, an earlier one not attributed and this exit's attributed at 0.5, with the pattern rule met WHEN filing runs THEN the finding is recorded `not_attributed`

### FFD-B3 A finding below the count is recorded `below_count` or `few_answers`

WHEN a friction finding of a cause that files by its judge's answers, which its judge attributed at this exit at a confidence below `friction.file_confidence`, is not filed THE loop SHALL record it `below_count` when its fingerprint does not meet the pattern rule of [SIL-B3](self-improvement.spec.md), and `few_answers` when it meets the rule on one recorded answer.

- GIVEN a finding attributed at 0.5 whose fingerprint is recorded in two runs WHEN filing runs THEN it is recorded `below_count`
- GIVEN a finding attributed at 0.5 whose fingerprint meets the pattern rule on one recorded answer WHEN filing runs THEN it is recorded `few_answers` and no issue is filed
- GIVEN that fingerprint with its one recorded answer attributed at 0.8 WHEN filing runs THEN one issue is filed

### FFD-B4 A decision's record holds the numbers the pattern rule counted

WHEN the loop writes a `loop_result` record for a friction finding of class `fault` that its judge answered for THE loop SHALL put in it the numbers `runs`, `requests` and `machines` that the pattern rule of [SIL-B3](self-improvement.spec.md) counted for its fingerprint.

- GIVEN a finding attributed at 0.5 whose fingerprint is recorded in the exit's run and one earlier run, each under its own request, on two machines WHEN the loop child ends THEN the finding's `loop_result` record holds `runs` 2, `requests` 2 and `machines` 2 as numbers
- GIVEN a dry run in which a finding would file by the pattern rule on three runs, three requests and one machine WHEN the loop child ends THEN its `would_file` record holds `runs` 3, `requests` 3 and `machines` 1

### FFD-B5 A filed or commented record holds the reason

WHEN the loop opens an issue or adds a comment for a finding THE loop SHALL write in its `issue_filed` or `issue_commented` record the reason of the decision: `pattern_met` when the finding filed by the pattern rule of [SIL-B3](self-improvement.spec.md), `recurring` when it filed on its recurrence ([ENC-B3](environment-causes.spec.md)) and `fault` when it filed otherwise.

- GIVEN a friction finding that files by the pattern rule WHEN its issue opens THEN the `issue_filed` record holds the reason `pattern_met`
- GIVEN a friction finding attributed at 0.9 whose fingerprint is recorded in 2 runs WHEN its issue opens THEN the `issue_filed` record holds the reason `fault`
- GIVEN that issue open WHEN the cause files at a later exit by the pattern rule THEN the `issue_commented` record holds the reason `pattern_met`

### FFD-B6 The judge is told that attribution can file by the count

WHEN the loop child asks the friction judge about findings THE loop child SHALL tell it in the prompt that an answer `attributed: true` can file a finding by the count whatever its confidence.

- GIVEN a ticket with one friction finding WHEN the friction judge's session starts THEN its prompt tells it that an answer `attributed: true` can file the finding by the count whatever its confidence

### FFD-B7 A finding of a retry that passed unchanged is decided by the pattern rule alone

WHEN a finding of class `fault` and of cause `retry_passed_unchanged` ([FRC-B10](friction-causes.spec.md)) would file THE loop SHALL decide it by the pattern rule of [SIL-B3](self-improvement.spec.md) on its fingerprint alone, whatever its judge answered and whether it answered, and file it only if it names a failing thing (FFD-B17).

- GIVEN `retry_passed_unchanged:blocked` findings that name a failing thing, at one unit of three runs with three distinct requests in 30 days WHEN filing runs THEN one issue is filed
- GIVEN a fixture loop child handed a `retry_passed_unchanged:blocked` finding WHEN the friction judge's session starts THEN its prompt lists the finding with its cause, unit and count

### FFD-B8 A finding of a resume that went nowhere is decided on its count in the thread

WHEN a thread reaches a final exit THE loop SHALL decide to file its findings of cause `resume_no_progress` ([FRC-B12](friction-causes.spec.md)) as a fault of the engine when they count 2 or more together over the thread and name a failing thing (FFD-B17), and record them `below_count` when they count fewer.

- GIVEN a thread whose two segments each made `resume_no_progress` with the id of a failed check finding after another thread made it WHEN its final exit is recorded THEN one issue is filed to the engine's repository
- GIVEN a thread with one such segment WHEN its final exit is recorded THEN the finding is recorded `below_count` and nothing is filed
- GIVEN two threads with one such segment each WHEN their final exits are recorded THEN each finding is recorded `below_count`

### FFD-B9 The record of such a decision holds the reason and the counted numbers

WHEN the loop writes a `loop_result` record for a finding of FFD-B7 that is recorded below the count, or that would file in a dry run, THE loop SHALL put in it the reason `below_count` or `pattern_met` and the numbers `runs`, `requests` and `machines` that the pattern rule counted.

- GIVEN `retry_passed_unchanged:blocked` findings of the exit's run and one earlier run, each under its own request, on two machines WHEN the loop child ends THEN the finding's `loop_result` record holds the reason `below_count`, `runs` 2, `requests` 2 and `machines` 2 as numbers
- GIVEN a dry run in which such a finding would file by the pattern rule on three runs, three requests and one machine WHEN the loop child ends THEN its `would_file` record holds the reason `pattern_met`, `runs` 3, `requests` 3 and `machines` 1

### FFD-B10 A finding of a `rate` cause files by the count only under a share of the workflow's threads

WHEN a friction finding of a cause marked `rate` ([FRC-B16](friction-causes.spec.md)) has a fingerprint that meets the pattern rule on a majority of its recorded answers (FFD-B1) THE loop SHALL file it by the count only if at least `base_rate.min_threads` (6) threads of its workflow reached a final exit (FFD-B14) and the runs counted for its fingerprint (FFD-B4) are less than `base_rate.max_share` (0.5) of those threads, as an exact ratio.

- GIVEN a `rate` finding that names a failing thing (FFD-B17) and that its judge attributed at 0.5 in each of three runs under three distinct requests, 3 of the 8 threads of its workflow that reached a final exit having recorded its fingerprint WHEN filing runs THEN one issue is filed
- GIVEN that finding recorded by 4 of those 8 threads, in four runs under four distinct requests WHEN filing runs THEN it is recorded `base_rate` and no issue is filed
- GIVEN a finding of a cause not marked `rate` that names a failing thing and that its judge attributed at 0.5 in each of 8 runs under distinct requests, all 8 threads of its workflow that reached a final exit having recorded its fingerprint WHEN filing runs THEN one issue is filed

### FFD-B11 A polish or undecided finding is recorded and not filed

WHEN a friction finding's `repeat_class` is `polish` or `undecided` ([RPC-B1](repeat-classes.spec.md)) THE loop SHALL record it with that word as its reason and file nothing for it, by the count or by attribution, whatever its judge answered and whether it answered.

- GIVEN a `judge_blocked:c1` finding of repeat class `polish` that its judge attributed at 0.9 in each of three runs under three distinct requests WHEN filing runs THEN it is recorded `polish` and no issue is filed
- GIVEN that finding of repeat class `undecided` WHEN filing runs THEN it is recorded `undecided` and no issue is filed
- GIVEN that finding of repeat class `avoidable` WHEN filing runs THEN one issue is filed

### FFD-B12 A `rate` finding that does not file by the count is recorded `base_rate_unknown` or `base_rate`

WHEN a finding of FFD-B10 that its judge attributed at this exit is not filed THE loop SHALL record it with the first reason that fits: `base_rate_unknown` when fewer than `base_rate.min_threads` threads of its workflow reached a final exit (FFD-B14), `base_rate` when the runs counted for its fingerprint (FFD-B4) are `base_rate.max_share` or more of those threads, and `no_failing_thing` when none of these fits (FFD-B17).

- GIVEN a finding of FFD-B10 attributed at 0.5, with 5 threads of its workflow that reached a final exit, all of which recorded its fingerprint WHEN filing runs THEN it is recorded `base_rate_unknown`
- GIVEN a `rate` finding that its judge attributed at 0.5, whose fingerprint meets the pattern rule on two recorded answers of which one is attributed WHEN filing runs THEN it is recorded `not_attributed`, whatever the threads of its workflow

### FFD-B13 A `rate` finding attributed at or above `friction.file_confidence` files whatever its share

WHEN a finding of FFD-B10 that its judge attributed at a confidence at or above `friction.file_confidence` does not file by the count THE loop SHALL file it with the reason `fault`, whatever the threads of its workflow.

- GIVEN a `rate` finding that names a failing thing, attributed at 0.8, whose fingerprint meets the pattern rule on a majority of its recorded answers, all 8 threads of its workflow that reached a final exit having recorded it WHEN filing runs THEN one issue is filed with the reason `fault`
- GIVEN that finding attributed at 0.7 WHEN filing runs THEN it is recorded `base_rate` and no issue is filed

### FFD-B14 The threads that reached a final exit are counted from the loop's summaries

WHEN the loop counts the threads of a workflow that reached a final exit inside `pattern_rule.window_days` THE loop SHALL count each thread once: the thread of the exit and every thread with a `loop_summary` record in the state root ([SIL-B22](loop-summary-and-review-retries.spec.md)) dated inside the window, except a thread whose every segment the engine started as a trial, a scenario or an eval ([PRO-B8](promotion-check.spec.md)).

- GIVEN a thread with two `loop_summary` records inside the window and the thread of the exit, which has none WHEN the threads are counted THEN the count is 2
- GIVEN a thread whose newest `loop_summary` record is 31 days old WHEN the threads are counted THEN it does not count
- GIVEN a thread whose every segment started as a trial and a thread with one trial segment and one other, each with a `loop_summary` record inside the window WHEN the threads are counted THEN the first does not count and the second counts

### FFD-B15 A polish or undecided finding is not counted by the pattern rule

WHEN the pattern rule of [SIL-B3](self-improvement.spec.md) counts the runs, the distinct requests and the machines that recorded a fingerprint THE loop SHALL leave out each earlier finding of it whose `repeat_class` is `polish` or `undecided`.

- GIVEN the exit's run and two earlier runs under two other requests, one of whose findings of the fingerprint is of repeat class `polish` WHEN the rule counts THEN it counts two runs and two requests and is not met
- GIVEN the exit's run and three earlier runs under three other requests, one of whose findings is of repeat class `undecided` WHEN the rule counts THEN it counts three runs and three requests and is met
- GIVEN an earlier finding of the fingerprint with no `repeat_class` WHEN the rule counts THEN it is counted

### FFD-B16 A `rate` finding's record holds the share

WHEN the loop writes a `loop_result` record for a friction finding of a cause marked `rate` that its judge answered for THE loop SHALL put in it, beside the numbers of FFD-B4, `threads_with` (the runs that the pattern rule counted), `threads_final` (the threads of FFD-B14) and `share` (`threads_with` over `threads_final`, rounded to two places).

- GIVEN a `rate` finding recorded `base_rate` whose fingerprint 4 of 8 threads recorded WHEN the loop child ends THEN its `loop_result` record holds `threads_with` 4, `threads_final` 8 and `share` 0.5 as numbers
- GIVEN a `rate` finding recorded `below_count` whose fingerprint 2 of 9 threads recorded WHEN the loop child ends THEN its record holds `threads_with` 2, `threads_final` 9 and `share` 0.22
- GIVEN a dry run in which a `rate` finding would file by the count, 124 of 250 threads having recorded its fingerprint WHEN the loop child ends THEN its `would_file` record holds the reason `pattern_met`, `threads_with` 124, `threads_final` 250 and `share` 0.5

### FFD-B17 A friction finding files only when it names a failing thing at one unit

WHEN a friction finding would file by any rule (SIL-B18, FFD-B7, FFD-B8, ENC-B3), THE loop SHALL file it only if it names a unit and a failing thing, and SHALL record it `no_failing_thing` otherwise; it names one when its cause is `judge_blocked:<criterion id>`, `tool_access:<refusal class>`, `unknown_tool_name:<tool name>`, `grant_missing:<capability>` or `infra:<infra cause>`, or when it holds the id of a failed criterion or check finding (FFD-B20) or an error class (LFF-B1).

- GIVEN a `judge_blocked:c1` finding, an `engine_error` finding that holds an error class or a `check_fail` finding whose failed id no declaration names, at a unit that its judge attributed at 0.9 in two runs WHEN filing runs THEN one issue is filed
- GIVEN a `gap_escalation` finding, which carries no id, or an `engine_error` finding that holds no error class, at a unit that its judge attributed at 0.9 WHEN filing runs THEN it is recorded `no_failing_thing` and no issue is filed
- GIVEN a `retry_passed_unchanged:blocked` finding that names no criterion, at one unit of three runs with three distinct requests WHEN filing runs THEN it is recorded `no_failing_thing` and no issue is filed

### FFD-B18 A finding that records the system working is recorded `designed`

WHEN a friction finding has class `designed` ([SIL-B11](self-improvement.spec.md)) THE loop SHALL record it `designed` and file nothing for it, whatever its judge answered and whether it answered.

- GIVEN an `input` finding of class `designed`, whose fingerprint is recorded in three runs under three distinct requests and which its judge attributed at 0.9 WHEN filing runs THEN it is recorded `designed` and no issue is filed
- GIVEN `agent_decided:escalation` findings of class `designed` (FRC-B6) at one unit of three runs with three distinct requests in 30 days WHEN filing runs THEN each is recorded `designed` and no issue is filed
- GIVEN a `trip_back:a` finding of class `fault` (FRC-B1) and an `answer_overrode:environment` finding of class `infra` (FRC-B14) WHEN filing runs THEN neither is recorded `designed`

### FFD-B19 A finding recorded without filing writes nothing, in a filing and in a dry run

WHEN the loop records a finding with a reason instead of filing it THE loop SHALL write nothing for it: no issue, no comment and no outbox entry, though an open loop issue holds its cause, and in a dry run no `would_file`, `would_comment` or `would_bind` record and no draft ([LFS-B8, LFS-B9](loop-filing-state.spec.md)).

- GIVEN a finding recorded `no_failing_thing` whose cause an open loop issue holds WHEN filing runs THEN no comment is added to that issue and nothing waits in the outbox
- GIVEN that finding WHEN the loop child of a dry run ends THEN its `loop_result` record holds the reason `no_failing_thing`, and no `would_file`, `would_comment` or `would_bind` record and no draft names it
- GIVEN a finding recorded with a reason WHEN the loop child ends THEN the thread's findings hold it with the class, count, repeat class and signals it had

### FFD-B20 A finding holds the ids of what failed

WHEN the loop makes a finding `check_fail:<unit>`, `retries_spent` or one of FRC-B9 to FRC-B12 THE loop SHALL give it `failed`: the criterion ids that the unit's failing checks name as failed (CHK-B26), with the blockers of its last judgement for `retries_spent`, or the ids that the answered facts of its decisions name as failed or as a blocker (HUM-B19), each when it is an id (ISS-B10) whether or not the workflow declares it, at most 20, and no field when there is none.

- GIVEN a unit whose check failed the criteria `a` and `b` that the workflow declares and whose run then paused WHEN the segment exits THEN one `check_fail:<unit>` finding holds `failed` `a` and another `b`
- GIVEN a unit whose check failed with no criterion id WHEN the segment exits THEN `check_fail:<unit>` holds no `failed`
- GIVEN a unit whose check failed the declared criterion `a`, a word `x` that no declaration names and a value with a space or an `@` WHEN the segment exits THEN one `check_fail:<unit>` finding holds `failed` `a` and another `x`

## Acceptance criteria

- FFD-AC1 (FFD-B1): Against a fake code host and the answers that earlier fixture runs recorded, a finding at 0.5 whose fingerprint meets the pattern rule files one issue on the answers attributed, not attributed, attributed (this exit's last), and files none on not attributed then attributed, and on one attributed answer recorded outside `pattern_rule.window_days`
- FFD-AC2 (FFD-B2): Against a fixture loop child, a finding whose fingerprint meets the pattern rule is recorded `not_attributed`, with no issue and no comment, when its judge answered not attributed at 0.9, when the answers are attributed then not attributed, and when they are not attributed then attributed at 0.5
- FFD-AC3 (FFD-B3): Against a fixture loop child, a finding attributed at 0.5 in two runs is recorded `below_count`, one attributed at 0.5 whose fingerprint meets the pattern rule on one recorded answer is recorded `few_answers`, and one attributed at 0.8 on one recorded answer files one issue
- FFD-AC4 (FFD-B4): The `loop_result` records of a fixture loop child for a recorded finding, for a finding that would file in a dry run and for a muted finding each hold `runs`, `requests` and `machines` as numbers equal to what the pattern rule counted
- FFD-AC5 (FFD-B5): Against a fake code host, the `issue_filed` record of a friction finding that files by the pattern rule holds `pattern_met`, that of a finding attributed at 0.9 in 2 runs holds `fault`, that of an environment finding recorded on two machines holds `recurring`, and the `issue_commented` record of a later comment holds the reason of the decision that commented
- FFD-AC6 (FFD-B6): The prompt that a fixture friction judge session receives holds the sentence that an answer `attributed: true` can file a finding by the count whatever its confidence
- FFD-AC7 (FFD-B7): Against a fake code host, fixture `retry_passed_unchanged:blocked` findings that name a failing thing, at one unit of three runs with three distinct requests, file one issue whether the friction judge answered not attributed for them or its session failed, the same findings of two runs file none, and the prompt of a fixture friction judge session lists the finding with its cause, unit and count
- FFD-AC8 (FFD-B8): Against a fake code host, a fixture thread whose two segments each made `resume_no_progress` with the id of a failed check finding files one issue to the engine's repository at its final exit after another thread made it, and a thread of one such segment and two threads of one each are recorded `below_count` and file none
- FFD-AC9 (FFD-B9): The `loop_result` record of a fixture loop child for a `retry_passed_unchanged:blocked` finding of two runs holds the reason `below_count` and `runs`, `requests` and `machines` as numbers, and the `would_file` record of one that would file in a dry run holds the reason `pattern_met` and those numbers
- FFD-AC10 (FFD-B10): Against a fake code host, a fixture finding of a `rate` cause that names a failing thing, whose fingerprint meets the pattern rule on a majority of its recorded answers, files one issue when 3 of the 8 threads that reached a final exit recorded it and none when 4 of the 8 did, a finding of a cause without the mark that names a failing thing and one of `retry_passed_unchanged:blocked` each file one issue when all 8 recorded theirs, and a replay of 18 fixture threads under distinct requests, in which two `rate` fingerprints are recorded in 15 threads and a third in 4, files nothing for the first two and one issue for the third
- FFD-AC11 (FFD-B11): Against a fake code host, fixture findings of repeat class `polish` and `undecided`, each attributed at 0.9 in three runs under three distinct requests, are recorded `polish` and `undecided` and file no issue and no comment, and one of repeat class `avoidable` files one issue
- FFD-AC12 (FFD-B12): The `loop_result` records of fixture findings of FFD-B10 that do not file hold the reason `base_rate_unknown` for one with 5 threads that reached a final exit, all of which recorded its fingerprint, and `base_rate` for one with 4 of 8 such threads having recorded its fingerprint, and the record of a `rate` finding that meets the pattern rule on two recorded answers of which one is attributed holds `not_attributed`
- FFD-AC13 (FFD-B13): Against a fake code host, a fixture `rate` finding that names a failing thing, whose fingerprint meets the pattern rule on a majority of its recorded answers, files one issue with the reason `fault` when its judge attributed it at 0.8 and all 8 threads that reached a final exit recorded it, and is recorded `base_rate` when attributed at 0.7
- FFD-AC14 (FFD-B14): Against fixture `loop_summary` records, the count of the threads of a workflow that reached a final exit counts a thread with two records once, adds the thread of the exit when it has none, leaves out a thread whose newest record is 31 days old and a thread all of whose segments started as trials, and counts a thread with one trial segment and one other
- FFD-AC15 (FFD-B15): Against a fixture history, the pattern rule counts two runs and two requests and is not met when one of two earlier findings is of repeat class `polish`, counts three runs and three requests and is met when one of three is of repeat class `undecided`, and counts an earlier finding that has no `repeat_class`; a replay of three fixture threads under three requests, each with a `check_fail` finding that holds the id of a failed check finding, files nothing when the finding is of repeat class `polish` and one issue when the check failure ended in a pause and the share allows
- FFD-AC16 (FFD-B16): The `loop_result` records of a fixture loop child for `rate` findings hold `threads_with`, `threads_final` and `share` as numbers beside `runs`, `requests` and `machines`, with the share rounded to two places, and the `would_file` record of a dry run holds them and the reason when the finding files at a share of 0.496
- FFD-AC17 (FFD-B17): Against a fake code host, a fixture friction finding `judge_blocked:c1` that its judge attributed at 0.9 in two runs files one issue, as do a `tool_access`, an `unknown_tool_name` and a `grant_missing` finding, an `infra:<infra cause>` finding recorded on two machines, a finding that holds the id of a failed check finding, one that no declaration names included, and an `engine_error` finding that holds an error class; the same `judge_blocked:c1` finding with no unit, a `gap_escalation` finding, a `retries_spent` finding, a `check_fail` finding that holds no such id and an `engine_error` finding that holds no error class, each attributed at 0.9, a `retry_passed_unchanged:blocked` finding that names no criterion, in three runs under three requests, and a `resume_no_progress` finding of count 2 that holds no id are recorded `no_failing_thing` with no issue and no comment; a `gap_escalation` finding attributed at 0.5 in two runs is recorded `below_count`
- FFD-AC18 (FFD-B18): Against a fake code host, fixture findings `input` and `agent_decided:escalation` of class `designed`, each recorded in three runs under three distinct requests and attributed by their judge at 0.9, are each recorded `designed` and file no issue and no comment, and a `trip_back` finding of class `fault` and an `answer_overrode:environment` finding of class `infra` are not recorded `designed`
- FFD-AC19 (FFD-B19): Against a fake code host that holds an open loop issue of a cause, a fixture finding of that cause recorded `no_failing_thing` gets no comment and leaves nothing in the outbox, a dry run of it leaves a `loop_result` record with that reason and no `would_file`, `would_comment` or `would_bind` record and no draft, and the thread's findings hold it with its class and count
- FFD-AC20 (FFD-B11, FFD-B17, FFD-B18, FFD-B19): A replay through the loop child of fixture records of two threads, each holding a pause at an ask unit, a judge block whose retry changed files and passed, a judge block at the end of a segment with no later judgement, a judge block whose next judgement blocks on the same criterion and an infrastructure failure on one machine, with its judge attributing each finding at 0.9, files one issue, for the judge block whose next judgement blocks on the same criterion, and records the other four `designed`, `polish`, `undecided` and `local`, and the same replay in a dry run leaves one `would_file` record and writes nothing to the host
- FFD-AC21 (FFD-B20, FFD-B17): Fixture run records of a workflow that declares the criteria `a`, `b`, `c` and `d`, of a unit whose check fails `a` and `b` then pauses, of a unit whose check fails with no criterion id, and of a spent retry budget over a failed check of `c` and a judgement blocking `d`, run through the loop in two threads with its judge attributing each at 0.9, leave `failed` `a` and `b` in two findings, none, and `c`, `d` in one, hold no message, place or fix of a finding, file one issue for the first and the third and record the second `no_failing_thing`; a `retry` whose answered facts name `a`, followed by a pause at its unit, leaves `retry_same_failure` with `failed` `a`; and a fixture run whose check fails `a`, a word that no declaration names and two values that hold a space and an `@` leaves `failed` `a` and that word, with no part of the two values in a finding, a draft, an issue or a comment, and the word in no draft, issue or comment (LRF-B3)
