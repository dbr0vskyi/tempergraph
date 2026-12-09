# Triage: l1c

## Task

`batch-queue/tasks/l1c-publish-boundary-closed-sets.md` (issue #473, related #506). Third continuation of `l1` and `l1b`: the loop records what it records today (as trunk does), and values are restricted at one place, between the records and what is published. The run starts from `tg/temperspec/l1b2` and undoes the record-side cuts of that branch. Engine work (`plugins/tempergraph`), generic, no workflow named. The earlier threads `temperspec/l1` and `temperspec/l1b2` were stopped and not landed; the operator adjusted the request outside the run under the owner's mandate, and the new thread's records name those threads, the adjustment, who made it and why. Budget: 25 USD for this run, stopped and reported at the ceiling.

## Acceptance criteria

1. What the loop records is the same as on trunk for the same run, and every existing test on trunk passes unchanged. Proven by a test that records a fixture run with trunk's code and with this branch and compares the findings files and cause records, or by keeping the existing recording tests byte-identical to trunk's; every test file named under "Existing tests edited" that differs from trunk's version is restored, and a remaining edit is listed with its reason.
2. A value published as an enum, a model name or a tool name comes from a closed set (an engine-owned list, the executor's reported model or tools for the run, or a name the workflow declares); outside it the report shows `not recorded` and still goes out. Proven for every such field of the table with a single-word canary in that field's position that is absent from the report.
3. An id published is a name the workflow declares or the engine assigns. A name found only in records, and a name a user chose (a thread alias), is not published as it is. Proven with a canary in each such place, and the restriction is applied where the report is built, not where the record is written.
4. A value shaped like a credential is refused whatever its field, and the publish gate checks the values the writers emit (the built body), not a list of declared field names; the declared type of each field describes what is written (the `os` value). Proven by a writer that emits an undeclared field and a credential-shaped value in each type of field.
5. Every word the engine writes for `entered_from` (`join` included) and for a decision (`event` included) is in its closed list, proven by a test that reads the engine's own word sets and fails when the engine adds a word the list lacks.

## Intent

- Goal: a maintainer with no access to the reporter's machine can understand what went wrong from a published loop report, and no value that only a run holds (a one-word tool name, model name, enum, item, alias or credential) reaches an issue or comment, while the loop's local records stay exactly as trunk writes them.
- In scope: removing the record-side cut (`cut_to_declared`) and restoring the edited existing tests to trunk's version (or listing each remaining edit with its reason); closed sets for enum, model name and tool name fields applied where the report is built; declared-or-assigned ids applied at the build, including aliases and record-only names; the gate reading the built values and refusing credential shapes whatever the field, and the declared type of each field describing what is written; the two missing engine words (`join` for `entered_from`, `event` for a decision) and the test that reads the engine's own word sets; separate ledger keys for `refused_value` and `undeclared_field`; one change note in `0.12.0.json`; the spec changes these need (loop-report-fields, loop-report-gate, friction-filing-decisions, loop-issues, security as far as a behaviour changes).
- Out of scope: new facts in reports (digests, deltas, requirement wording, conditions, rates, remedy lines, one report per pause, disclosure levels `l2` to `l5`); a repository-path type; the publish check and the scan of a cause sentence (`f2a`); modes (`f1a`); the review outbox (`f5`); the verdict sequence of a check-only unit (finding 7), unless the same change settles it and the request says so; patching the released engine 0.11.0; any new engine spec or decision record (the task says a run that adds one must not run beside it); the cost figures beyond the 25 USD ceiling.
- Assumptions:
  - A1: the engine's source on this branch is `tg/temperspec/l1b2` plus the request file, so the files and line numbers named under "Measured" are what the code holds. If wrong: the closed sets, the gate and the cut sit elsewhere and the plan's reading list is wrong.
  - A2: "trunk" for criterion 1 means `dbr0vskyi/trunk` at `d84d2654`, as the task states. If wrong: the byte-for-byte comparison of tests and records uses the wrong base.
  - A3: ids no declaration names are kept in the local findings and cause records, as on trunk, and the id restriction lives at the report build (criterion 3). If wrong: the record side changes again and criterion 1 fails.
  - A4: a finding whose failed ids no declaration names is filed again as on trunk (not `no_failing_thing`), and the report then shows `not recorded` for the requirement (LRF-B13). If wrong: FFD-B17 and FFD-B20 are rewritten the other way.
  - A5: the spec edits that follow from the new rules fit in the existing specs, with no new spec and no new decision record, as the task requires. If wrong: the run needs a record and cannot run beside the requests that forbid it.
  - A6: criterion 2's "the executor's reported model or tools for the run" means what LRF-B5 and LRF-B22 already say. If wrong: LRF-B5 and LRF-B22 change.

## Existing documents

- `plugins/tempergraph/docs/specs/loop-report-fields.spec.md`: the types and closed lists (LRF-B2 to LRF-B7), ids by declaration or engine assignment (LRF-B3, LRF-B21), the six answers (LRF-B10 to LRF-B17), the withheld `undeclared_field` report (LRF-B8). It states "each only when an id" at the report build and also depends on FFD-B20, which states the same restriction at the record.
- `plugins/tempergraph/docs/specs/loop-report-gate.spec.md`: credential shapes in every string type (LRG-B1), the gate reads the built values (LRG-B2), forms of digest and the like (LRG-B3). It names no word set for `entered_from` or decisions and no ledger keys.
- `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md`: FFD-B17 (a finding with no failing thing is recorded `no_failing_thing`) and FFD-B20 (a finding holds only the failed ids LRF-B3 admits, at the record). FFD-B20's third scenario states the record-side cut that criteria 1 and 3 remove.
- `plugins/tempergraph/docs/specs/security.spec.md`: SEC-B9 (publish boundary is a file boundary; only fields of declared type checked on the built report) and SEC-B2 (canary). Its open question says SEC-B9's fuller wording waits for `f2a`.
- `plugins/tempergraph/docs/specs/loop-issue-text.spec.md` and `loop-issues.spec.md`: the text and sections of issues; LIT-B3 gives the fixed word shown for a detail that is no id.
- `plugins/tempergraph/docs/specs/loop-filing-state.spec.md`: LFS-B17 (withheld reasons), where `refused_value` and `undeclared_field` appear as ledger reasons.
- `docs/tasks/l1.triage.md`, `l1.handoff.md`, `l1.report.md`, `l1.review.md`: records of the earlier thread; they belong to it and this thread writes its own.

## Uncertainties

- U1 existing behaviour: FFD-B20 and its scenario (and FFD-B17) state the record-side cut that criterion 1 and criterion 3 remove; which spec states what is recorded, and does the record keep every id? Shapes which behaviours of FFD-B20, FFD-B17 and LRF-B3 are rewritten. Route: owner
- U2 existing behaviour: what do the engine's `entered_from` and decision word sets hold on this branch (`run/nodes.py` `_entered_from` writes `back:<unit>` and `rewind:<unit>` forms; `Decision.word` in `contracts.py`)? Shapes whether the closed list admits a prefix form and how criterion 5's test reads the sets. Route: code
- U3 terms: "every such field of the table" in criterion 2 and "the table spec of the branch" (LRF-B3, LRF-B18 are named, but the branch's table spec is not in this tree's capability list). Which fields are enum, model name and tool name, and where is the table? Shapes the set of canaries in AC 2. Route: code
- U4 failures: criterion 4 says the gate "checks the values the writers emit (the built body)". Is a value that is neither declared nor a credential, in an undeclared field, withheld as `undeclared_field` or refused as `refused_value`, and which ledger key does each take (the task proposes two keys)? Shapes LRF-B8, LRG-B2 and LFS-B17. Route: code
- U5 data: criterion 4 says "the declared type of each field describes what is written (the `os` value)". Which type should the `os` field carry, and does an enum word the machine reports belong to a closed list? Shapes LRF-B4. Route: code
- U6 goal: criterion 1 offers two proofs (a comparison of trunk and branch records, or byte-identical existing tests); which one counts, and may a test file edit by `l1` stay if it only adds? Detail of how the criterion is proved. Route: plan
- U7 limits: the cost ceiling (25 USD for this run) against a large task over about 15 test files; what is dropped first at the ceiling? Detail of ordering. Route: plan
- U8 existing behaviour: `_emit` gives an id its own value as its names (`frozenset({value})`), and the thread alias path (`record_names`) shows aliases; do these remain after the fix, and where is the one place? Detail of where the restriction sits; the plan can settle it once U1 is answered. Route: plan

## Gaps

- G1 spec update: the record keeps every id; the restriction to declared or assigned ids applies only where the report is built. FFD-B20 and its third scenario state the cut at the record, and a criterion contradicts them. Owner spec `friction-filing-decisions.spec.md`. Searched `docs/specs/` for "cut", "declared", "FFD-B20", "LRF-B3". Owner decision
- G2 spec update: a finding whose failed ids no declaration names is still filed (not `no_failing_thing`) when the record holds an id; the report shows `not recorded` for the requirement. FFD-B17 and LRF-B13 state parts of it. Owner spec `friction-filing-decisions.spec.md`. Searched for "no_failing_thing", "FFD-B17". Owner decision
- G3 spec update: the closed set of each enum, model name and tool name field, including which words the engine writes for `entered_from` (`join`, `back:<unit>`, `rewind:<unit>`) and for a decision (`event`). LRF-B4 states closed lists without naming them. Owner spec `loop-report-fields.spec.md`. Searched for "entered_from", "join", "event" in the spec: nothing. Findable
- G4 spec update: the gate reads the built text, so a credential-shaped value in a field the writer emits without declaring it is refused whatever the field, and the declared type of a field (the `os` value) matches what is written. Owner spec `loop-report-gate.spec.md`. Searched `loop-report-gate.spec.md` for "undeclared", "declared type" and "os": nothing, so LRG-B1 and LRG-B2 state the credential shapes and the built values only in part. Findable
- G5 existing behaviour: the engine's own word sets for `entered_from` and decisions are the source of the closed lists, and a test fails when the engine adds a word. No spec states it. Owner spec `loop-report-fields.spec.md`. Searched for "word set", "closed list of the engine" in `loop-report-fields.spec.md`: LRF-B4 only. Findable
- G6 existing behaviour: `refused_value` and `undeclared_field` hold separate ledger keys, so a second withheld report of the same cause in one repository is not dropped from the ledger. No spec states the keys. Owner spec `loop-filing-state.spec.md`. Searched for "once", "ledger key" in `loop-filing-state.spec.md`, `loop-report-gate.spec.md`: nothing. Findable
- G7 spec update: a thread alias or a name that only a record holds is not published as an id, and the restriction is applied at the build. LRF-B3 and LRF-B21 state both; the id from `_emit` is the writer's own value. Covered by LRF-B21 and LRF-AC10
- G8 spec update: the engine's own change note for the release (`0.12.0.json`). It is a data file of the engine, not a spec; no spec states it. Owner spec `none`. Searched `docs/specs/` for "changelog": nothing relevant to this task. Findable

## Owner decisions

- G1: Criteria 1 and 3 require that the record holds every id, while FFD-B20 (accepted spec) states that a finding holds only the failed ids that LRF-B3 admits. Does the criterion win and FFD-B20 change in this run? Stated reason of FFD-B20: a record that holds a value no declaration names is itself unsafe; this reason does not apply, since the task's own rule is that the local findings file is never published and the report restricts the value. SEC-B9 states the same boundary at the built report.
  - Options: a) follow the criteria: change FFD-B20 (and its third scenario) in this run so the record keeps the ids and LRF-B3 restricts them at the report build; b) keep FFD-B20 and stop for a changed request
  - Default: b
  - If wrong: with the default the run ends blocked and a person re-requests; with a) a wrong choice puts undeclared ids into local files that are never published, with the cut that `l1b2` made undone.
- G2: Criterion 1 and the proposed design restore a finding with failed ids no declaration names to the trunk behaviour (filed, not `no_failing_thing`), which changes FFD-B17's scenarios in the branch. Does the run restore it?
  - Options: a) restore trunk's behaviour and rewrite the FFD-B17 and FFD-B20 scenarios the branch changed; b) keep the branch's behaviour and stop for a changed request
  - Default: b
  - If wrong: with b) the run stops although the criteria already ask for trunk's behaviour; with a) a wrongly restored finding files an issue where the owner wanted none.
- U1: The same question as G1 from the side of what is recorded: should the spec for what a finding records say that every id is kept, and where? (Decided with G1.)
  - Options: a) write it in `friction-filing-decisions.spec.md` beside FFD-B20; b) do not state it and leave the record unspecified
  - Default: b
  - If wrong: the record side stays unspecified and a later change can cut ids again unnoticed.

## Route

- Deliver: code
- Route: discovery
