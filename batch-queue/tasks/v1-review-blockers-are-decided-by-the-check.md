temperspec's review gate decides "no blocking finding remains" by its check and starts no judge session for it; the 50 reviewed cases of that gate become fixtures of the check (issues: #527, #393; related #425)

Ready (2026-12-12), light. PACKAGE (temperspec), `plugins/temperspec-tgraph`: it changes one workflow's own criteria, checks, briefs and eval cases and asks nothing of the engine. Where it needs something the engine does not do, it stops and states the need in workflow-neutral terms (EWB-B6, EWB-B7; record `the-engine-names-no-workflow`).

Start note (2026-12-15, operator): the owner decided on 2026-12-15 that the reviewed labels are published; the 50 labelled case files and the gate's scores are on trunk since `238876cc1`. Trunk is at temperspec 0.9.1, unreleased (0.9.0 was released on 2026-12-14 and its change-note file is not edited): where this request names `changes/0.9.0.json`, read `plugins/temperspec-tgraph/changes/0.9.1.json`. The base named under Measured is older than today's trunk: measure again at discovery. Where a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run; inside the run the report says, by reading the base code, why each new test would fail there, and a missing base run is not a blocker for any gate. The label files hold a person's confirmed labels: a label's `expected`, `reason`, `reviewer`, `by_person` and `confirmed` fields are never changed by this run; if a case must change form, its labels move with it unchanged.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- Package: `independent-review.spec.md` (the review step, its check, the gate's criteria and where a blocking finding sends the run), `outcome.json` (`intermediate.independent_review`), `judges/independent_review.md`, `workflow/temperspec/checks.py` (`review_check`), `review.py`.
- Engine, as landed and not changed here: the decision record `a-gate-with-no-judge-may-send-the-run-back-with-its-findings`; `judge-calibration.spec.md` (what a calibration case and a reviewed case are); `eval-suites.spec.md` (check cases under `evals/checks`, run with both line-ending conventions).
- The package is used on other repositories: no prompt, brief, rule file, check or fixture names a spec, record, behaviour id or folder of a particular repository (`tests/test_package_neutrality.py`).

## Measured

Base: trunk `4a76d9a2c`, temperspec 0.9.0 (unreleased).

- The gate `independent_review` declares four blocking criteria: `ts-rev-form`, `ts-rev-session` and `ts-rev-commit`, verified by the check `review_check`, and `ts-rev-blockers` ("No finding the reader marked blocking remains"), verified by the judge with the reference `findings`.
- The criterion is a count: it is met when no finding under the Findings section of the review document is marked blocking, or the section says None. The check already parses that section for `ts-rev-form`, and its evidence already lists the blocking findings and the step to go back to.
- Score `ba54b5fc5c6747f0` of 2026-12-10 (50 reviewed cases, 200 labels confirmed by a person, 250 judge sessions, 8.87 USD): the judge graded `ts-rev-blockers` as the label says in 150 of 150 plain trials and in 50 of 50 trials of the persuasive-account variant, and never changed its answer between repeats. With the review document removed (the out-of-reach variant) it still graded MET in 24 of 25 known-good cases: it grades from the check's evidence, not from the document. The gate is `below_bar` on that rule (`out_of_reach_ok` 0.04, required 1.0).
- A script that counts blocking marks in the Findings section gives the label of all 50 cases.
- In 4 of the 150 plain trials the gate's verdict was ESCALATE where the labels give PROCEED or RETRY: the two oldest cases (`met-ts-rev-blockers`, `unmet-ts-rev-blockers`) hold a check record with no line per criterion, and the judge graded the check-verified criteria UNVERIFIABLE.
- Each run pays one judge session at this gate, and a second for a re-read when the judge marks its grade unread.

## Acceptance criteria

1. `ts-rev-blockers` is verified by the check: the check gives MET when no finding under the Findings section is marked blocking or the section says None, and UNMET otherwise, naming each blocking finding by number, file and line. The gate starts no judge session for this criterion; if no criterion of the gate is left for a judge, the gate has no judge and its record says so.
2. A run with a blocking finding goes where it goes today (back to the step the check's evidence names, or to a person when the loop budget is spent), and a run with none proceeds, proven through a real run for each of: no finding, only non-blocking findings, one blocking finding that names the code step, one that names the plan step. The records and the pause payload hold what a reader needs to answer, as today.
3. The 50 reviewed cases of the gate are kept and are run by the check: each case's review document is a fixture of `review_check` with its confirmed label for `ts-rev-blockers` as the expected result, in the form the repository's check cases take, and all 50 pass. No confirmed label is changed, and no case is deleted; what becomes of the calibration folder of a gate with no judged criterion is stated in the package's spec.
4. The 14 known-good cases whose document quotes blocking marks under an earlier review round, outside the Findings section, stay MET; a fixture proves that a blocking mark outside the Findings section does not fail the criterion, and that one inside it does.
5. The two oldest cases hold a check record with a line for each check-verified criterion, like the other 48.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. The package is temperspec 0.9.0 and unreleased, so the change adds one note, with a human `line` of at most 25 words and a `group`, to `plugins/temperspec-tgraph/changes/0.9.0.json`. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`. Existing assertions change only where they pin a judge session at this gate or `verified_by: judge` for this criterion; each is listed in the report with its reason, and a change to any other existing assertion is a finding.

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_independent_review.py tests/test_quick_lane_review.py tests/test_temperspec.py tests/test_package_neutrality.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

- `review_check` emits the finding for `ts-rev-blockers` from the parse it already makes; the criterion's `verified_by` becomes `check`; the judge brief of the gate goes if nothing is left for it.
- The case files stay where the labels were confirmed, and a test or a check case reads each `fixture/workspace` review document and the confirmed label.

## Out of scope

- What the review step's reader reads and writes (`i307b`, `q6a`).
- The other gates' judges and their calibration cases.
- Any change to the engine.

Likely files: `outcome.json`, `workflow/temperspec/checks.py` (`review_check`), `judges/independent_review.md`, `docs/specs/independent-review.spec.md`, `evals/calibration/independent_review/` (the two oldest fixtures), `evals/checks/`, tests, one change note.

Must not run beside a run that edits `review_check`, `review.py` or the `independent_review` entries of `outcome.json`. May run beside `r3p` (the code check, `ts-verify`, the regeneration unit): a textual conflict in `checks.py` or the outcome revision at landing is resolved there.

After it lands (outside the run): the judge sessions and pauses at this gate are counted over the next 10 runs and stated on #527 and #277.
