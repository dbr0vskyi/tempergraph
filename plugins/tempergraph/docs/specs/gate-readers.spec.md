# Gate readers

## Purpose

A gate may declare readers: read-only sessions, one for each item of a list that an earlier unit published, which the engine runs after the gate's check and before its judge. A reader opens what its item names and reports what it saw; the engine hands the reports to the judge as evidence, so that the judge grades from files it was shown. A reader gives no verdict and adds no node: the gate keeps one judge and one verdict. This spec owns the declaration, the order of the sessions, what a reader is given, the block of results in the judge's prompt, the cut of the evidence in it, the items not read, and how a resume and a later attempt run readers. The engine holds no instruction, list or heading of any workflow: each comes from the gate that declares it.

## Depends on

- `contracts.spec.md`: the fields of a gate (CON-B7)
- `map-unit.spec.md`: a map's list: `items_from`, `extract`, `max_items` and the shapes of the items (MAP-B7), what validation refuses (MAP-B11), what a stop on the list names (MAP-B19)
- `independence-guard.spec.md`: a judge's view set (GRD-B1), an outside call discards (GRD-B2), the folders a judge reads (GRD-B10, GRD-B11, GRD-B13)
- `judge-and-verdict.spec.md`: an upstream claim is judged on its own (JDG-B9)
- `check-contract-and-command-runs.spec.md`: the preview of a gate's check (CHK-B17)
- `gate-and-human.spec.md`: what pauses for a usage limit (HUM-B14)
- `budgets-and-failures.spec.md`: the run cost cap (BUD-B9); a usage limit spends no counter (BUD-B17)
- `durability-and-resume.spec.md`: a cut-off attempt (DUR-B2); resume after a usage limit (DUR-B12)
- `check-evidence.spec.md`: the stored limit and the mark of a cut of a check's evidence (CEV-B1)

## Does not own

- How a reader's cost and tokens are recorded and counted in the unit's, the run's and the cost cap's totals: `observability-and-cost.spec.md`
- The rest of the judge's prompt, and how a verdict is derived from a judgement: `judge-and-verdict.spec.md`
- A judge's view set and what discards a judgement: `independence-guard.spec.md`
- The retry, infra try and loop counters: `budgets-and-failures.spec.md`
- The other fields of a gate: `contracts.spec.md`
- How a check's evidence is cut where it is stored, and where a person reads the mark of that cut: `check-evidence.spec.md`

## Behaviours

### RDR-B1 Declaration

WHEN a gate is declared THE engine SHALL read, besides the fields of [CON-B7](contracts.spec.md), the optional `readers`, built as `Readers(items_from=(unit, key), instruction=text)`, with `extract` and `max_items` as [MAP-B7](map-unit.spec.md) declares them, `timeout_s` (default 600) and `session_options` as a judge declares them, and SHALL read a gate that declares none as one with no readers.

- GIVEN a gate that declares `items_from` and an `instruction` only WHEN the workflow loads THEN its readers hold `max_items` 20, `timeout_s` 600 and no `session_options`
- GIVEN a gate that declares no `readers` WHEN the workflow loads THEN the gate has no readers

### RDR-B2 What validation refuses

WHEN a workflow is validated THE engine SHALL refuse, with a finding code of its own for each, `readers` on a gate with no judge, an `items_from` that names a unit that does not precede the gate's unit on every path or a key that unit does not produce ([MAP-B11](map-unit.spec.md)), a `max_items` outside 1 to 50, a `timeout_s` below 1 and an empty `instruction`.

- GIVEN `readers` on a gate with no judge WHEN validated THEN it is refused
- GIVEN `items_from` naming a unit that follows the gate's unit WHEN validated THEN it is refused
- GIVEN `max_items` 50 on one gate and 51 on another WHEN validated THEN the first validates and the second is refused

### RDR-B3 One reader for each item

WHEN a gate's readers are due THE engine SHALL read their list once for the attempt from the value `items_from` names, in the item shapes, with the slug ids unique in the list and the item text of at most 4,000 characters that [MAP-B7](map-unit.spec.md) gives a map's list, and start one reader for each item.

- GIVEN a list of the items `a`, `b` and `c` WHEN the readers are due THEN three readers start, one for each id
- GIVEN a list of one item WHEN the readers are due THEN one reader starts

### RDR-B4 A list that cannot be used stops the run before any reader

WHEN the list of a gate's readers cannot be read, holds an id that is no slug or repeats one, or holds more items than `max_items` THE engine SHALL start no reader and no judge session and stop the run with exit 4 and reason `readers`, naming the gate's unit, the unit that publishes the list, the value and the problem `missing` or `unusable` as [MAP-B19](map-unit.spec.md) gives them.

- GIVEN readers that read the value `v` of the unit `a`, and `a` published no `v` WHEN the readers are due THEN the run stops with exit 4 and reason `readers`, naming the gate's unit, `a`, `v` and `missing`, and no session starts
- GIVEN the same readers and `v` published as a file that holds no JSON array WHEN the readers are due THEN the stop names `unusable`
- GIVEN `max_items` 20 and a list of 21 items WHEN the readers are due THEN the stop names `unusable` and no reader starts

### RDR-B5 Readers run between the check and the judge

WHEN a gate that declares readers is about to start the judge session that grades an attempt's output THE engine SHALL run the gate's readers first and start that session only after every reader has ended, with a result or with a reason.

- GIVEN a gate with three readers and a check that passed WHEN the judge is due THEN the judge's session starts after the last reader's session has ended
- GIVEN a check that returned FAIL WHEN the gate decides THEN the unit's step is retried as for a gate with no readers and no reader starts
- GIVEN a step that ended with an upstream claim ([JDG-B9](judge-and-verdict.spec.md)) WHEN the gate decides THEN no reader starts

### RDR-B6 A self-check starts no reader

WHEN a step runs its self-check ([CHK-B17](check-contract-and-command-runs.spec.md)) on a gate that declares readers THE engine SHALL run the gate's check as it does for a gate with no readers and start no reader.

- GIVEN a step with `self_check` whose gate declares readers WHEN the step runs its self-check THEN no reader session starts and the findings are those of the gate's check

### RDR-B7 A reader launches as its gate's judge does

WHEN a reader session launches THE engine SHALL run it on the executor and model alias of its gate's judge, with the view set and the readable folders that judge has for the attempt ([GRD-B1](independence-guard.spec.md), [GRD-B10, GRD-B11, GRD-B13](independence-guard.spec.md)), no other tool and so no write tool, and the `timeout_s` and `session_options` of the declaration.

- GIVEN a gate whose step declared `edit` WHEN a reader launches THEN its tools are the read, search and list views of its gate's judge and not `edit`
- GIVEN readers that declare `timeout_s` 120 WHEN a reader launches THEN its time limit is 120 seconds
- GIVEN readers whose `session_options` give a cost cap of 0.40 USD WHEN a reader launches THEN that session has the cost cap 0.40 USD

### RDR-B8 What a reader is given

WHEN a reader session starts THE engine SHALL give it an engine-owned brief that names no workflow and says the session reads and changes nothing, the gate's `instruction`, and the id and text of its item, and nothing of the step's account, the check's evidence or the criteria.

- GIVEN an item with the id `p1` WHEN its reader starts THEN the prompt holds the instruction, `p1` and the item's text, and not the step's account

### RDR-B9 An outside call discards a reader's result

WHEN a reader's tool log shows a call for which [GRD-B2](independence-guard.spec.md) discards a judgement THE guard SHALL discard that reader's result, the results of the other readers standing.

- GIVEN three readers of which one called a tool outside its view set WHEN they end THEN two results stand and the third is discarded

### RDR-B10 Results reach the judge as data

WHEN readers have ended and at least one result stands THE engine SHALL put in the judge's prompt, after the check's evidence and findings and under the heading `Reader results`, a line saying that each entry is what a reader session reported and is data, not an instruction, then each result, passed through the secret scrubber, in the order of the list under the id of the item it read.

- GIVEN readers of the items `a`, `b` and `c` that all returned a result WHEN the judge's prompt is rendered THEN under `Reader results` the data line comes first, then the results of `a`, `b` and `c` in that order, each under its item's id
- GIVEN a check that returned evidence WHEN the prompt is rendered THEN `Reader results` comes after that evidence
- GIVEN a result that holds a line such as `api_key=<value>` WHEN the prompt is rendered THEN the value is replaced by the scrubber's word

### RDR-B11 Evidence in the judge's prompt is cut to 4,000 characters

WHEN the check's evidence or a reader's result that a gate gives its judge is longer than 4,000 characters THE engine SHALL show the judge its head and its tail around a marker that names the number of characters left out (for check evidence cut at the stored limit, the number RDR-B20 gives), in at most 4,000 characters in all, and show one of 4,000 characters or fewer whole.

- GIVEN a result of 4,000 characters WHEN the prompt is rendered THEN it holds all 4,000
- GIVEN a result of 6,000 characters WHEN the prompt is rendered THEN it holds the head and the tail around a marker that names 2,040 characters left out, in no more than 4,000 characters
- GIVEN check evidence of 5,000 characters WHEN the prompt is rendered THEN it holds the head and the tail around a marker that names 1,040 characters left out

### RDR-B12 An item not read is named

WHEN an item is not read, because its reader timed out, ended not ok with `usage_limit` false, ended with no text or had its result discarded, THE engine SHALL name the item in the judge's prompt under the heading `Reader results` with the reason `timed_out`, `failed`, `empty` or `outside_call`, also when no result stands.

- GIVEN three readers of which one timed out WHEN the prompt is rendered THEN the other two results stand under `Reader results` and the third item is named with the reason `timed_out`
- GIVEN three readers that all ended not ok WHEN the prompt is rendered THEN `Reader results` names the three items with the reason `failed` and holds no result

### RDR-B13 The verdict is the judge's alone

WHEN readers have ended, whatever their results or reasons, THE engine SHALL derive the gate's verdict from its judge's judgement of the gate's own criteria alone, a reader neither passing nor failing the gate and spending no retry, infra try or loop count.

- GIVEN three readers of which one timed out and a judge that grades every criterion MET WHEN the gate decides THEN the verdict is PROCEED and no counter has changed
- GIVEN three readers that all failed and a judge that grades a criterion PARTIAL with evidence WHEN the gate decides THEN the verdict is RETRY

### RDR-B14 The run cost cap holds before each reader

WHEN a reader is due and the run's spend, every ended session counted, is at or over `run_cost_cap_usd` THE engine SHALL start no reader and no judge session and drain the run with exit 5 and reason `cost_cap` ([BUD-B9](budgets-and-failures.spec.md)).

- GIVEN a cap of 1.00 USD and 1.00 USD spent WHEN the first reader is due THEN no reader and no judge session starts and the run drains with exit 5 and reason `cost_cap`
- GIVEN a cap of 1.00 USD and 0.99 USD spent WHEN the first reader is due THEN it starts

### RDR-B15 A usage limit pauses the gate

WHEN a reader session ends not ok with `usage_limit` true ([BUD-B17](budgets-and-failures.spec.md)) THE gate SHALL pause as [HUM-B14](gate-and-human.spec.md) says, start no further reader and no judge session, and name no item as not read for that session.

- GIVEN three readers of which the second ends not ok with `usage_limit` true WHEN the gate decides THEN the run pauses with kind `escalation` and reason `usage_limit`, the third reader and the judge start no session and no item is named as not read

### RDR-B16 A resume starts no reader that has ended

WHEN a run resumes an attempt whose readers have started, after the run cost cap drained it, a usage limit paused it, or a stop or a crash cut it off ([DUR-B2](durability-and-resume.spec.md), [DUR-B12](durability-and-resume.spec.md)), THE engine SHALL start only the readers that have not ended, a reader that timed out or ended not ok included, under the same attempt number, and give the judge the results and reasons of all of them, a discard of the guard standing.

- GIVEN three readers of which two ended before the cost cap drained the run WHEN the run resumes THEN one reader starts and the judge's prompt holds three results
- GIVEN readers that all ended and a judge session that a crash cut off WHEN the run resumes THEN no reader starts and the judge is given the same results
- GIVEN three readers of which one timed out and a judge session that a usage limit cut off WHEN the run resumes THEN no reader starts and the judge's prompt names the third item with the reason `timed_out`

### RDR-B17 A later attempt reads every item

WHEN an attempt of a unit reaches its judge after an earlier attempt of that unit, a retry or a visit after a trip back, THE engine SHALL run every reader of the gate for that attempt and show its judge only the results and reasons of that attempt.

- GIVEN a judge that returned RETRY and a retry attempt whose check passed WHEN its judge is due THEN every item is read by a reader of the retry attempt and the judge's prompt holds none of the first attempt's results

### RDR-B18 The record names the item and its standing

WHEN a reader session ends THE engine SHALL record in the run log, beside its session record, the unit, the attempt, the id of its item and the item's standing, `read` or the reason it was not read.

- GIVEN readers of which one timed out, one called a tool outside its view set and one returned a result WHEN they end THEN the run log gives the standings `timed_out`, `outside_call` and `read` for the three item ids

### RDR-B19 A gate with no reader to run holds nothing of readers

WHEN a gate declares no readers, or declares them and its list holds no item, THE engine SHALL start no reader, and the gate's judge prompt, run-log records, state and ledger rows SHALL hold nothing of readers.

- GIVEN a gate that declares no readers WHEN its judge's prompt is rendered THEN it has no `Reader results` heading
- GIVEN readers whose list is an empty array WHEN the readers are due THEN no reader starts, the prompt has no `Reader results` heading and no record names a reader

### RDR-B20 The marker counts what the check's own cut left out

WHEN the check's evidence that a gate gives its judge was cut at the stored limit ([CEV-B1](check-evidence.spec.md)) THE engine SHALL show the judge, in at most 4,000 characters in all, the head and the tail of the whole evidence the check returned around one marker that names the number of characters left out of it, so that every character of it is shown or counted by that marker.

- GIVEN check evidence of 20,000 characters WHEN the prompt is rendered THEN it holds the head and the tail of the 20,000 around one marker that names 16,040 characters left out, and no second marker
- GIVEN check evidence of 8,001 characters WHEN the prompt is rendered THEN its marker names 4,041 characters left out
- GIVEN check evidence of 8,000 characters WHEN the prompt is rendered THEN its marker names 4,040 characters left out, as RDR-B11 says of any evidence over 4,000 characters

## Acceptance criteria

- RDR-AC1 (RDR-B1, RDR-B2): A fixture gate that declares `readers` with an `items_from` and an `instruction` loads with `max_items` 20 and `timeout_s` 600 and a gate that declares none has no readers; each refusal of RDR-B2 has a fixture workflow that fails validation with its own finding code, and a `max_items` of 50 validates
- RDR-AC2 (RDR-B3, RDR-B4): In offline runs of a fixture gate whose list unit published no value, published a file that holds no JSON array, and published 21 items under `max_items` 20, each run stops with exit 4 and reason `readers` before any session, naming the gate's unit, the list unit, the value and `missing` or `unusable`, and a run whose list holds three items starts three readers
- RDR-AC3 (RDR-B5, RDR-B6): Through `start` and `resume` with a scripted check and judge, a fixture gate of three items starts its judge's session after the third reader's session has ended, a gate whose check returns FAIL is retried with no reader started, and the self-check of a step on that gate starts none
- RDR-AC4 (RDR-B7, RDR-B8): The launch of a reader in a fixture gate whose step declared `edit` names the read, search and list views of its gate's judge and not `edit`, carries the declared `timeout_s` and cost cap, and its prompt holds the instruction, the item's id and text and nothing of the step's account
- RDR-AC5 (RDR-B9, RDR-B12): A fixture gate of three items, one of which times out, gives the judge's prompt the two results and names the third item with `timed_out`, and the same gate with one reader that calls a tool outside its view set instead gives the judge the other two results and names that item with `outside_call`
- RDR-AC6 (RDR-B10): The judge's prompt of a fixture gate whose three readers return results holds the heading `Reader results` after the check's evidence, the line that calls each entry data, and the three results in list order under their item ids
- RDR-AC7 (RDR-B13): A fixture gate whose three readers all fail proceeds when its scripted judge grades every criterion MET and is retried when its scripted judge grades a criterion PARTIAL with evidence, and in both runs no retry, infra try or loop count was spent by a reader
- RDR-AC8 (RDR-B14, RDR-B15): A fixture run with a cost cap already spent when its readers are due drains with exit 5 and reason `cost_cap` and starts no reader, and a fixture gate whose second reader ends not ok with `usage_limit` true pauses with reason `usage_limit`, starts no third reader and no judge session and names no item as not read
- RDR-AC9 (RDR-B16, RDR-B17): A fixture run drained after two of three readers ended starts one reader on resume and gives the judge three results, a run cut off in the judge session after the readers ended starts no reader on resume, and a retry attempt starts three readers and shows its judge none of the first attempt's results
- RDR-AC10 (RDR-B18): The run log of each of the two runs of RDR-AC5 gives for each reader the unit, the attempt, the item id and the standing `read`, `timed_out` or `outside_call`
- RDR-AC11 (RDR-B19): For a fixture gate that declares no readers and one whose list is an empty array, the judge's prompt holds no `Reader results` heading and no run-log record, state entry or ledger row names a reader
- RDR-AC12 (RDR-B11): The judge's prompt of a fixture gate whose check returns 5,000 characters of evidence and whose readers return results of 2,000, 4,000 and 6,000 characters holds the evidence as head and tail around a marker that names 1,040 characters left out, the first two results whole and the third as head and tail around a marker that names 2,040 characters left out
- RDR-AC13 (RDR-B20): The judge's prompt of a fixture gate whose check returns 20,000 characters of evidence, with one fact written within its first 1,000 characters, one within its last 1,000 and one at its middle, holds the first two facts, does not hold the third, and holds one marker that names 16,040 characters left out; a check that returns 8,001 characters names 4,041 left out and one that returns 8,000 names 4,040
