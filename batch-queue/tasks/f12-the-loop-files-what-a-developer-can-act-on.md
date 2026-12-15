The improvement loop files a finding only when it is seen in more than one run or a fixed remedy rule names its remedy, holds the rest on the machine where a read verb lists it, and a repeated sighting updates one comment (reads #435, #436, #453, #456, #458, #519, #532)

Ready (2026-12-15), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-15, operator): the owner decided the direction of this request on 2026-12-15 (queue documents, the decisions of that day). Where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run; inside the run the report says, by reading the base code, why each new test would fail there, and a missing base run is not a blocker for any gate. Operator note (2026-12-15), two points the draft left open, decided by the operator and open to the owner's correction: (1) a clear ENGINE fault (the class the spec behaviour SIL-B3 names, where one sighting is enough) is still filed at its first sighting; the hold applies to everything else that is seen in one run and has no remedy rule. (2) The never-filed causes are those that record a person's or an agent's answer at a pause and a spent budget with no criterion or check named, as the draft lists them from the code; a cause the list would add beyond the reviewed examples is named in the report with its reason.

Owner's decision, 2026-12-15: "The loop files only a cause that is seen in more than one run OR has a remedy rule; operator answers and generic budget buckets are never filed; everything else is kept locally and shown by a command. The one-issue-per-cause record stays." Operator's addition under delegation: fixed remedy rules for the cost and rare-arm findings, so their caution is published in closed wording.

Known to bear on it, read before the plan:

- `loop-filing-state.spec.md` (30,404 bytes), `friction-filing-decisions.spec.md` (30,696), `loop-issues.spec.md` (30,685; ISS-B7, ISS-B13), `loop-issue-cap.spec.md` (30,558): pointer lines only. `loop-remedy-rules.spec.md` (9,473; LRR-B1 to LRR-B7), `loop-cost-rules.spec.md` (LCR-B5, B6), `route-arm-share.spec.md` (RAS-B4). Record `loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate`, point 6 "What is filed" ("a repeat with a cause that can be avoided is filed"): a single-run repeat no longer files, so a NEW record with a one-line pointer in the old one is asked for; its body is not edited. ISS-B7 (one issue per cause) stays as built.
- Landing review `land-prs-c-review.md`: the cost and rare-arm remedy sentences stay on the finding, unpublished, as LRR-B1 allows only a rule's words or "not determined".

## Measured

Base: trunk `238876cc1`, engine 0.12.1 (unreleased); figures from the review of the 50 open loop issues of 2026-12-14. Paths under `plugins/tempergraph/engine/src/tempergraph/`.
- Filing today. `improve/filing.py` `decide` near lines 226 to 276: review and artifact findings file at once (near 250), a cost finding when its rule says (near 254), a judged friction finding at confidence above the floor from one run (`_judged`, near 309), the four `COUNT_CAUSES` (near line 41) on 3 runs and 3 requests (`_pattern`, near 109). 14 of 50 issues read "not determined"; 9 filed in three hours (#620 to #628) on first sighting.
- Held today. A decision `record` leaves `loop_result` op `recorded` with a reason (`filing.py` near 2120), counted by reason in the loop summary (SIL-B54). `improve reports` (`cli/improve.py` near 214) and `improve backlog` (near 164) list none.
- Runs seen. `improve/child.py` `_history` near 413 reads the findings of the workflow's other threads on the state root and excludes the exit's thread.
- Remedy. `improve/remedy_rules.py` `RULES` near 56 holds three rules; cost and rare-arm causes (`improve/causes.py` near 165 to 197) have none.
- Noise. 7 of 50 issues are causes that record a person's answer or a generic budget: cause keys `answer_overrode:check` (#436), `answer_overrode:gap` (#458), `answer_overrode:budget` (#532), `retries_spent` (#435), `loop_budget_spent` (#453), `retry_same_failure` (#456), `retry_passed_unchanged:retry_budget` (#519).
- Comments. `improve/codehost.py` near 33 to 41 has `create`, `comment`, `reopen` and no edit. `comment_body` (`filing.py` near 1235) repeats Environment, Run, Steps and Run log; one issue holds 15 comments of 2 to 4 KB.

## Acceptance criteria

1. A finding that `decide` would file files only when it is seen in more than one run, or when a rule of the remedy table names its remedy for it. Otherwise it is HELD: recorded locally with one reason word of a closed list that says why, and filed by the normal path at the first exit where it meets the rule (once, never twice). "More than one run" is counted from the findings of the workflow's threads on this state root inside `pattern_rule.window_days`: distinct thread ids with the finding's fingerprint, a thread resumed over several segments once, a rerun counted with the thread it reran, so a rerun of a thread is never a second run; another machine's runs are not seen. MUST-FAIL, through fixture runs: one thread with two segments and a rerun hold it; a second thread files it; a review, a cost and a judged friction finding of one run with no rule are held; the plan names each existing behaviour this narrows.
2. Never filed, whatever the count: causes that record a person's or an agent's answer at a pause, by base code `answer_overrode`, `upstream_confirmed`, `retry_same_failure`, `agent_decided`, `pushback`, and `retry_passed_unchanged` with detail `retry_budget`; and `retries_spent` and `loop_budget_spent` unless a rule of the table (LRR-B5, LRR-B6) holds, that is, a criterion or check id is named. The list is closed, written in the spec, and held findings of it carry the reason `never_filed`. Fixed rules are added for each cost cause of `causes.py` and `route_rare_arm`: id, words within the table's limit that keep the caution (the share may be right, measure before any change, do not remove on this count alone), each resting on a typed figure the report shows (LRR-B2, LRR-B4); with the figure not recorded the line reads "not determined". MUST-FAIL: a fixture issue of each such cause shows its rule's words, one without the figure does not.
3. A read-only verb (`improve reports --held` or a verb of its own; `--json` too) lists the held findings with workflow, thread, cause, unit, reason word and runs seen, and their count first; it prints no run text and writes nothing. MUST-FAIL: the fixtures of criterion 1 and 2 show their counts and reasons, and a finding that later files leaves the list.
4. A repeated sighting of a cause that has an open loop issue adds no new comment each time: the engine's one "seen again" comment of that issue, marked by a hidden line, is edited to hold a counter, the last run's id and the new units, and the full Environment, Run and Steps text once. An issue filed before this change is not closed or edited by the engine; its next sighting adds at most one comment of the new kind and edits it afterwards. A failed edit adds no second comment. MUST-FAIL: against a fake host, five sightings leave one such comment, count 5.

Everything else is as on the base, proven by the existing tests unchanged. Existing tests that change are, by rule, only one that pins a first-sighting filing of a finding that has no rule, or one "seen again" comment for each sighting; each is listed in the report with its reason, and any other changed assertion is a finding.

New behaviour goes to a spec of its own (`loop-held-findings.spec.md`); the near-budget specs above get a pointer line, measured with `wc -c` within 30,720 bytes; generated files as the generators write them; `loop-remedy-rules.spec.md` is edited in place for LRR-B1. One change note, with a human `line` of at most 25 words and the `group` `Improvement loop`, goes to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json`. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_filing.py tests/test_filing_rule_from_runs.py tests/test_loop_child.py tests/test_loop_remedy_rules.py tests/test_loop_cost_rules.py tests/test_loop_filing_state.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- A last step in `decide` over the history and `remedy_rules.choose`; new reason words on the `loop_result` record; `edit_comment` on `CodeHost`.

## Out of scope

Closing or refreshing the filed issues; one issue for one pause (Q59); the dict form of cost in the six answers; machine and thread ids (`f13`).

Likely files: `improve/filing.py`, `child.py`, `remedy_rules.py`, `causes.py`, `codehost.py`, `loop_summary.py`, `cli/improve.py`, a new spec, `loop-remedy-rules.spec.md`, a new record, tests, one change note.

Must not run beside a request that edits `improve/filing.py`, `improve/issue_context.py`, `improve/child.py` or `improve/remedy_rules.py`: `f13` goes after this one.
