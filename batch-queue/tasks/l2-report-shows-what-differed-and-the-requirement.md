A loop report shows the requirement that blocked as its package words it, where each blocking finding is, and what differed between consecutive attempts, with no finding text (issue: #474; related #210, #389, #471, #368; owner direction D46, 2026-12-05)

Ready once `l1-typed-report-fields-and-fixed-questions` has merged (the typed table of fields it creates; shared files). Slot 2, second of five (`l1` to `l5`, #473 to #477), after `j1b` (the line is in `NEXT-ORDER.md`). ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture workflow that names no workflow. Owner direction of 2026-12-05 (D46, `HANDOVER.md`): reports must give enough to fix, without exposing sensitive details; a digest, a count and a place let a reader reason about content it cannot see.

Note of 2026-12-10 (start of the run): the order condition holds. The typed table of report fields and its closed sets are on trunk (`l1`, `l1b2` and `l1c` landed; trunk `8c8388e8d`, engine 0.12.0 unreleased), and `j1b` has landed. Since this request was written the engine gained pause reasons and judgement fields (`not_decided`, `no_place`, `unread_place`, `cited`, `reread_trigger`, remarks) and the stop document's second slice: facts under "Measured" are measured again at discovery on the base, line numbers have moved, and a criterion already met on the base is shown met by a test, not built again. A value this request publishes goes through the publish boundary and the closed sets of `l1c`: no free text from a run leaves the machine. The change adds one note to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` with a human `line` of at most 25 words and a `group`; its id is assigned at merge. Existing assertions change only where a criterion of this request changes what a report holds; each is listed in the report with its reason, and a change to any other existing assertion is a finding.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- The table of fields and its types (`l1`): each fact below is a field of a declared type (id, enum, integer, path with a line, digest, text owned by the package). No free text of a run is a type.
- `security.spec.md` (SEC-B9) and `loop-issues.spec.md` (ISS-B10): a judge's evidence and fix, a check's evidence text and a review's remarks stay in local evidence; this request publishes a digest of such a text and never the text.
- `f1a-safe-form-and-modes` criterion 2: outside the run's repository a report names the workflow package's version only when the package is a published one. The wording of a criterion is package text; it follows the same rule.
- `judge-and-verdict.spec.md` and `improve/judgement_files.py`: where a judgement record holds `statuses`, `marks` (`defect_in`, `no_change`, `unread`), `place`, `confidence`.
- The record `the-engine-names-no-workflow`: the engine reads wording a package declares and names none itself.

## Measured

Over the 31 loop-filed issues (#114 to #472), engine 0.11.0, trunk `113c7a51`, and the run stores of six threads (`o3`, `g1`, `f9`, `m6`, `i325`, `h2a`) read for ids, enums, numbers and digests only:

| Fact | Count |
|---|---|
| Bodies that hold a criterion's wording, a check's finding message or a judge's reason | 0 of 31 (the id: 23) |
| Bodies that say what differed between attempts | 0 of 31 |
| Bodies that show `defect_in`, `no_change` or `unread` | 0 of 31 (`marks` is not among the log keys of `improve/issue_context.py`) |
| Judge and trip-back issues that depend on these facts | 15: #382, #383, #384, #405, #407, #409, #410, #432, #433, #434, #449, #451, #453, #454, #472 |
| Newer judgement files that hold `place` | 25 of the files read: 12 path-and-line shaped, the others free strings |

Case #453 (thread `f9`, unit `independent_review`): the body shows `ts-rev-blockers:UNMET` at attempt 1 and at attempt 3 and nothing says they differ. The records hold: the digests of the two blocking findings differ, so do the digests of their fixes; the unit's head commit differs between the visits (three visits, three heads); `defect_in` is `code_report` at both; `no_change` is not set; the loop budget (limit 1, used 1) was spent on the second. The remedy sentence says to tighten the criterion; #471 reached "progress, not repeat" by hand. Case #435: the retries were spent by check failures of one id and the judge blocked another.

## Acceptance criteria

1. For each blocking criterion and each failed check a report gives its id and, where the workflow package declares the wording, that wording; where the package declares none, or the report goes to a repository other than the run's and the package is not a published one, the field reads `not recorded` or `withheld`.
2. A report gives each blocking finding's place as a repository-relative path with a line where the judgement record holds a place of that shape and the path is a tracked file of the repository; any other place is not published and the field reads `not recorded`.
3. For each pair of consecutive attempts of one unit, and of consecutive visits, a report states: the blocking finding same or different (by digest), the judged artifact same or different (by digest or commit), the criteria whose status changed (id, from, to), the number of files the step changed, and the judge's `defect_in`, `no_change`, `unread` and confidence.
4. Two fixture runs with the same verdict sequence, one repeating a finding and one with two different findings on one criterion, give bodies that differ in exactly the fields of criterion 3 and in nothing else.
5. A canary in a finding's text, a check's evidence, a fix or a reason appears nowhere in a body, comment, title or label; a digest names what it digests, and is published only for a text of at least a minimum length that the spec states.

The specs state the behaviour within their byte budgets, each new test carries the id of the criterion it proves, "seen again" comments carry the same fields, a thread that predates a record shows `not recorded` and still files, nothing in the engine names a workflow, and the engine test files named below, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_loop_issue_context.py tests/test_loop_issues.py tests/test_filing.py tests/test_gate_judgement_files.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `improve/issue_context.py`, `improve/judgement_files.py`, `improve/filing.py`, `loop-issues.spec.md`, `judge-and-verdict.spec.md`. Discovery may choose otherwise and says why.

- Hash the finding text when the judgement record is read; the field carries the first 10 to 16 hex characters, and one of `same`, `different`, `no earlier finding`. The minimum length stops a dictionary guess at a short text.
- The artifact is the unit's head commit at each visit (`unit_entered`) or the digest of the subject the judge was given.
- The statuses over attempts come from the judgement records of the unit's visit; `changed_paths` gives the count of files.
- The package's wording comes from its declaration of the criterion or the check; a package that declares none gives `not recorded`. A check's fixed message with its parameters as ids may be published as package text; the check's evidence text with an index in it is not, unless the package marks the fixed part.
- An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The typed table itself (`l1`); the settings, sizes and rates (`l3`); the remedy rule that reads these facts and one report per pause (`l4`); a fuller local report with the finding's text (`l5`); a judge's evidence and fix text; the cause analysis' sentence. How the judgement records get `place` in the path-and-line form (a package's judge is its own business; this request publishes the shape that exists).

Likely files: `improve/issue_context.py`, `improve/judgement_files.py`, `improve/filing.py`, `improve/report_fields.py` (from `l1`), `contracts.py` or `package/manifest.py` where a package declares wording, `loop-issues.spec.md`, a spec, tests, the version files and one change note.

Must not run beside: `l1`, `l3`, `l4`, `l5`; a request that edits `improve/filing.py`, `improve/issue_context.py` or `improve/judgement_files.py` (`f1a`, `f2a`, `f2b`, `f5`, `i210b`, `i-filing-baserate`, `i-filing-cap`, `i196c`, `i301b`, `i255b`, `i228a`, #466), `contracts.py` (`q1`, `q2`, `q3`, `q4`, `e1`, `i301a`), `judge-and-verdict.spec.md` (`m7`, `i303`, `i204b`); `q1` and `p1` where they add a rule home. May run beside a package-only run, `j1b` and `m7` where neither edits the files above. Expected lane: standard. Cost class: standard.

After it lands: the 15 judge and trip-back cases are re-read against a rebuilt body for each of #453, #435 and #382, and the count of cases a body now settles is stated on #474.

Order: slot 2, after `l1` and `j1b`; before `j1c`.
