A value a loop report publishes as an enum, a model name or a tool name comes from a closed set that the engine or the workflow declares or the executor reports, never from a string a run or a model produced, and the publish gate checks what the writers emit (issue: #473; continues thread `temperspec/l1`)

Ready (2026-12-06), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture workflow that names no workflow; the engine names no workflow, no criterion and no check of a package. Owner direction D46 (`HANDOVER.md`, "Decided 2026-12-05, loop reports that can be fixed from"): a maintainer with no access to the reporter's machine can understand what went wrong; and the owner's rule that safety sits in the report, not in consent.

This request CONTINUES the thread `temperspec/l1` (D43, `HANDOVER.md`, "Decided 2026-12-05, after the task is adjusted", and D53, "Decided 2026-12-06, report values come from closed sets (D53)"): the run starts from this adjusted request on top of the branch `tg/temperspec/l1`, head `796ad66d`. The earlier thread is not re-opened or resumed; it ended with its task as written (`l1-typed-report-fields-and-fixed-questions.md`, 5 criteria, 30.2 USD) and was not landed. The adjustment was made OUTSIDE the run, by the operator acting as an agent under the owner's mandate (the owner may overrule: Q54), for this reason: the landing review of that branch (`drafts/l1-landing-review.md` of the operator's folder) found that the field types `enum`, `model name` and `tool name` are checked for SHAPE only (1 to 64 characters of a safe alphabet), so one word or token taken from a run is published in an issue's title and body. The adjustment: all five criteria of `l1` stay as built and nothing of `l1` is removed; what is added is criteria 2 to 5 below. The records of the new thread name the earlier thread, this adjustment, who made it and why.

Cost: the earlier thread's 30.2 USD counts toward the task's total (D43). The standard class has its decision point at 40 USD (D45) and the earlier thread is already near it, so this continuation gets 25 USD and is stopped and reported beyond it.

Take from the branch as it is: `improve/report_fields.py` (the table), the changes to `improve/issue_context.py`, `improve/filing.py`, `improve/causes.py`, `improve/loop_summary.py`, the specs and the tests. The documents of the earlier thread on the branch are the earlier thread's, not this one's: this thread writes its own.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: `security.spec.md` (SEC-B9, request text, a person's feedback and step outputs stay in local evidence), `loop-issue-text.spec.md` and the table spec of the branch (LRF-B3, LRF-B18).

## Measured

Thread `temperspec/l1` (#473), branch `tg/temperspec/l1`, head `796ad66d`: finished, 30.2 USD; landing review of 2026-12-06 (`drafts/l1-landing-review.md`), trunk `7f2cd728e`: do not land as built. The 12 test files of the branch pass (339 tests). The same shape-only check exists on trunk (the old `SAFE` check) and in the released engine 0.11.0, so the branch is not a loosening; criteria 1 and 2 of `l1` ("no type admits free text; id-shaped canaries stay out") are not met for three types.

- Finding 1 (blocking). `improve/report_fields.py`, `admit`: `enum`, `model name` and `tool name` pass any one word of 1 to 64 characters of `A-Za-z0-9_.:+-`. A cause whose detail is a word chosen by a run (a tool name a model chose after `unknown_tool_name`, a detail after a grant cause, an `error_kind` or an exit reason) appears in the title, in the Summary "Cause" and "What happened" lines, in the Run section and in the run log. A token shaped like a credential is a legal tool name.
- Finding 2. The canary test in `test_loop_report_fields.py` never puts an id-shaped canary in an enum, model-name or tool-name position, and puts canaries only in keys the report never reads, so it cannot see finding 1.
- Finding 3. `improve/issue_context.py`, `record_names`, admits as an `id` any value of a check record's `failed`, `statuses`, `blockers` and item keys (an item value with one `/`, such as a path, is admitted), so ids are not only names the workflow declares; a thread alias a user chose is shown.
- Finding 4. `os` is declared `enum` but written with a space (`<system> <release>`): the declared type does not describe the written value.
- Finding 5. The publish gate (`first_undeclared`, `filing.py` `fields_of`) checks a parallel list of declared field names, not the body the writers produce; a writer that adds a field without editing the list is not caught. `remedy` is declared `engine text` and written through the `@` filter only.
- Finding 6. The three fixture reports say `verdicts not recorded` although the run log in the same report holds a check with `result=fail` and a judgement with statuses: the verdict sequence is read from a key the fixture records lack.
- Held: criteria 3 to 5 of `l1` (six lines with `not recorded`, an unknown cause code filed, a judge block excerpt) are met.

## Acceptance criteria

1. Everything `l1` required still holds (criteria 1 to 5 of `l1-typed-report-fields-and-fixed-questions.md`) and the tests of the branch pass unchanged, none weakened.
2. A value published as an enum, a model name or a tool name comes from a CLOSED set that the engine or the workflow declares or that the executor reports for the run, never from a string a run or a model produced. A value outside its set is shown as `not recorded` (or by a stable digest) and the report still goes out. Proven for EVERY such field of the table, with a canary that is a single word of the safe alphabet, put in that field's position and absent from the report.
3. An id is a name the workflow declares or the engine assigns. A name a user chose (a thread alias) and a name found only in a run's records (an item, a failed entry, a blocker) are not published as they are. Proven with a canary in each such place.
4. A value shaped like a credential is refused whatever its field, as a backstop, and the publish gate checks the values the writers actually emit (the built body), not only the names of declared fields. Proven by a writer that emits a field the table does not declare, and by a credential-shaped value in each type of field; the table's declared type of each field describes what is written (the `os` value).
5. The fixed lines are filled from real records where the records hold the fact, the verdict sequence first: proven with a fixture built from a real-shaped run log (check results and judgement statuses as an engine run writes them), which shows the sequence and not `verdicts not recorded`; a record that lacks the fact still gives `not recorded`.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a model call or a live issue.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_loop_report_fields.py tests/test_filing.py tests/test_loop_issues.py tests/test_loop_issue_context.py tests/test_loop_filing_state.py tests/test_loop_summary.py tests/test_loop_child.py tests/test_loop_failure_facts.py tests/test_loop_issue_text.py tests/test_report_withheld.py tests/test_answer_issue_section.py tests/test_spec_budget.py tests/test_spec_form.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: the landing review; `improve/report_fields.py` (`admit`, the types, `LOG_TYPES`), `improve/causes.py` (`DETAIL_TYPES`), `improve/issue_context.py` (`record_names`), `improve/filing.py` (`fields_of`, the gate), the table spec. Discovery may choose otherwise and says why.

- Criterion 2: give each enum field a list the engine owns (cause codes and their detail sets, `error_kind`, exit reasons, executor, effort, os and arch families); a model name from the executor's reported model for the run; a tool name from the executor's reported tool list for the run (or the grants the workflow declares); anything else `not recorded`.
- Criterion 3: ids come from the declared names of the workflow (units, criteria, checks) and the engine's own assignment (thread, session, attempt); an alias and a name seen only in records are replaced by `not recorded` or a short digest.
- Criterion 4: a shape refusal for long mixed alphanumeric runs and known prefixes; the gate reads the finished body and refuses a line whose key is not in the table, instead of a list kept by hand beside the writers.
- Criterion 5: read the verdict sequence from the keys a real run log carries; build the fixture from a real run's log shape, with identifiers replaced.

## Out of scope

New facts: digests, deltas, the requirement's wording, conditions, rates, remedy lines, one report per pause and levels of disclosure (`l2` to `l5`, which wait for this request); a repository-path type (needed by `l2` to `l5`, not here); the publish check and the scan of a cause sentence (`f2a`); the modes (`f1a`); the review outbox (`f5`). The released engine 0.11.0 is not patched by this request (the fix lands with the next release).

Likely files: `improve/report_fields.py`, `improve/issue_context.py`, `improve/filing.py`, `improve/causes.py`, `improve/loop_summary.py`, `loop-issues.spec.md`, the table spec of the branch, `security.spec.md`, tests beside them, one change note.

Must not run beside: a request that edits `improve/filing.py`, `improve/issue_context.py`, `improve/causes.py` or `improve/loop_summary.py` (`f1a`, `f2a`, `f2b`, `f5`, `i210b`, #466, `l2` to `l5`), `settings.py`, `security.spec.md`; a request that adds an engine spec or decision record. May run beside a package-only run. Expected lane: standard. Cost class: standard; the earlier thread's 30.2 USD counts, this run has 25 USD and is stopped and reported beyond it.

Order: slot 2, FRONT, ahead of `l2` to `l5`, `j1b`, `j1c`, `m7` and the leftovers; starts from a local base branch `tg/temperspec/l1` holding this request file as one commit added by the operator, with `--worktree-base ref:tg/temperspec/l1` (`HANDOVER.md`, D47).
