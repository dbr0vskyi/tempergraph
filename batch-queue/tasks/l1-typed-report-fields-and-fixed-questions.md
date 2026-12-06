A loop report holds only fields of a declared type and answers a fixed set of questions about the finding, saying `not recorded` for what the records lack (issue: #473; related #210, #367, #368, #370, #389; owner direction D46, 2026-12-05)

Ready (2026-12-05). Slot 2, after `g4b` and the live requests, AHEAD of `q8`, `j1b`, `j1c`, `m7` and the leftovers (owner: loop reporting is "one of the most important features we have"). First of five: `l1` to `l5` (#473 to #477) run one at a time, `l1` first, because the later four add facts to the table of fields this request creates. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture workflow that names no workflow; the engine names no workflow, no criterion and no check of a package. Owner direction of 2026-12-05 (D46, `HANDOVER.md`, "Decided 2026-12-05, loop reports that can be fixed from"): the test of success is that a maintainer with no access to the reporter's machine can understand what went wrong and decide where the fix belongs.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- The record `loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate` (D2 to D4, `d2-loop-reporting-record`): reporting is on by default, the machine id, the thread id and the operating system release string stay in every report, and one cause sentence may be published behind a deny-scan (`f2a`, not built). This request weakens none of it and adds no consent step.
- `loop-issues.spec.md` (ISS-B2, ISS-B8, ISS-B10, ISS-B11: the sections of a body, which form holds which fields, the one free-text rule, the excerpt) has little room: a new spec for the table of fields, with a pointer from ISS-B10. `security.spec.md` (SEC-B9) keeps request text, prompts, step output and a person's feedback in local evidence. The record `the-engine-names-no-workflow` (accepted) and `engine-workflow-boundary.spec.md` (EWB-B1).
- `f-body-dropped-facts` (landed; FFD-B20, the failed ids, the statuses, the item, an excerpt that holds the records the finding came from) and `f2a-publish-check` (queued: the check reads a list of fields per form). This request makes that list one table with types; it does not build the check, the scan of a cause sentence or the modes.

## Measured

Over the 31 issues the loop filed itself (#114 to #472) and their 53 comments; engine 0.11.0, trunk `113c7a51` (read-only analysis of 2026-12-05, ten points per issue):

| Fact | Count |
|---|---|
| Bodies whose excerpt holds the record that made the cause | 19 of 31 (12 partly) |
| Bodies that give unit, item, attempt or visit and the verdict sequence | 2 of 31 (19 partly, 10 not at all) |
| Bodies that give the requirement's id and its wording | ids 23 of 31, wording 0 |
| Bodies that say what differed between attempts | 0 of 31 |
| Bodies that give a frequency with a denominator and versions | 0 of 31 (a bare count in 26) |
| Bodies whose canned remedy is wrong or half wrong on the records read | 9 of 31 (19 undecided, 3 fit) |
| Issues on which an agent wrote a comment listing the facts the body lacks | 12 |
| Fields typed distinctly (id, enum, version, model alias, path) | 0: one shape check (`SAFE`, `improve/issue_context.py`) serves every field |
| Where a field gets into a body | by hand, in the writers of `improve/filing.py` and `improve/issue_context.py`; no table of fields exists |
| Why the facts were missing | the records held them and the writers did not take them: 31 of 31; the privacy rule explains the loss of input and of model text only |

The weakness of one shape check: any word of 1 to 64 safe characters passes where a field is an id, and an id, a version and a model alias cannot be told apart by a test.

## Acceptance criteria

1. Every field of a loop report body and of a "seen again" comment has a declared type from a closed list stated in a spec; none of the types admits free text of a run (a request, a prompt, a step output, a judge's answer, a review remark). A field with no declared type cannot be put in a report: the report is not built and is recorded as not filed with the field's name. A fixture lists every field of every section of a filed body with its type; a fixture that adds an undeclared field fails.
2. A fixture run whose request, prompts, step outputs, judge answers and review remarks carry canary strings, some of them shaped like an id (a short word of letters and digits), gives bodies, comments, titles and labels with no canary, for each cause class the loop files today; the test needs no model.
3. Every report answers, from typed facts, these questions, or states `not recorded` for each it cannot: what happened (the event and the verdict sequence); where (unit, item, attempt, visit); against which requirement (its id); under which conditions (versions, executor, model); what it cost; what answered it (the decision, the reason, whether feedback was given). A fixture for each cause class shows each question answered or marked.
4. A report for a cause code the engine has never seen is filed, answers every question its record kinds allow, and lists the questions it cannot answer.
5. A report for a judge block shows the blocking judgement's line (criterion, status, attempt, item, visit) inside the excerpt whatever the segment's length, and says how many records were left out and from which end; a fixture with 200 records before the block proves it.

The specs state the behaviour within their byte budgets, each new test carries the id of the criterion it proves, the fields that exist today keep their values in a fixture report (de-duplication, the hidden fingerprint and cause lines are unchanged), nothing in the engine names a workflow, and the engine test files named below, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge, never by a task row; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_filing.py tests/test_loop_issues.py tests/test_loop_issue_context.py tests/test_loop_filing_state.py tests/test_loop_summary.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked on trunk: `improve/filing.py`, `improve/issue_context.py`, `improve/causes.py`, `loop-issues.spec.md`, `security.spec.md`. Discovery may choose otherwise and says why.

- One table in the engine, keyed by section, each entry (name, type, source record kind and field); the writers read it, and the publish check of `f2a` reads the same table, so the two share one list.
- A closed list of types, for example id, enum, integer, number with unit, timestamp, version, commit hash, repository-relative path with an optional line, digest, text owned by the workflow package, text owned by the engine.
- An id is checked against the names the run declares (unit, criterion, check), not only by shape, so a free word that fits today's `SAFE` is refused; a tool name the executor reports is a type of its own. Open for discovery: how an unknown tool name is typed.
- The package-text type reads wording from the package's own declaration (filled by `l2`); a package that declares none gives `not recorded`.
- The questions are rows of the table; the later requests add facts to the rows (`l2` what differed, `l3` conditions and frequency, `l4` which side the facts point to), not new questions.
- An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

New facts: digests, deltas, the requirement's wording, conditions, rates, remedy lines, one report per pause and levels of disclosure (`l2` to `l5`); the publish check and the scan of a cause sentence (`f2a`); the modes (`f1a`); the review outbox (`f5`); the environment and failure blocks (`i210b`); request text, prompt text, model output, file contents, home paths, user names, tokens and machine names stay out. `Machine id` and `Request digest` stay as D2 left them.

Likely files: a new `improve/report_fields.py` (the table), `improve/issue_context.py`, `improve/filing.py`, `improve/causes.py`, `improve/loop_summary.py` (the count of reports not filed for an undeclared field), `loop-issues.spec.md`, `security.spec.md`, a new spec for the table, tests beside them, the version files and one change note.

Must not run beside: a request that edits `improve/filing.py`, `improve/issue_context.py`, `improve/causes.py` or `improve/loop_summary.py` (`f1a`, `f2a`, `f2b`, `f5`, `i210b`, `i-filing-baserate`, `i-filing-cap`, `i196c`, `i301b`, `i255b`, `i228a`, #466, `l2`, `l3`, `l4`, `l5`), `settings.py` (`i208b`), `cli/improve.py` where it prints a body (`f4b`, `j1a`, `j1b`, `j1c`, `i296`), `security.spec.md` (`i301a`); a request that adds an engine spec or decision record (`d1`, `a3`, `i283`, `i280`, `g2` if it writes a record, `p1`). May run beside a package-only run (`q5`, `q6`, `q7`, `q8`, `h1`, `h2a2`) and `m7`. Expected lane: standard. Cost class: standard.

After it lands: the table of fields is the list `f2a` and `i210b` are read against (their field lists become entries; their criteria stay); the 10 loop reports that follow are read against the table of questions and the share of `not recorded` per question is stated on #473.

Order: slot 2, after `g4b`; ahead of `q8`, `j1b`, `j1c`, `m7` and the leftovers; then `l2`.
