# temperspec

## 1. Overview

Every acceptance criterion in the task's triage_note is met on the run's own branch: by tested code that follows specs which agree with each other, or by those specs alone in a docs-only run.

Units:

- [prepare](prepare.spec.md): Install rules and the project note; see if setup is due
- [setup_route](setup-route.spec.md): a repository with no overview spec goes to setup
- [list_components](list-components.spec.md): List the component folders to read
- [read_component](read-component.spec.md): Read one component folder; report findings
- [setup](setup.spec.md): Write the overview and a spec per component in scope
- [triage](triage.spec.md): Read the task, find the gaps, pick the route
- [discovery_short](discovery-short.spec.md): Confirm the cited behaviours; write the hand-off
- [read_gap](read-gap.spec.md): Read one gap's documents and code; report findings
- [owner_questions](owner-questions.spec.md): List the questions the one pause asks the owner
- [ask_route](ask-route.spec.md): Pause when there is a question; otherwise go on to the writing session
- [ask_owner](ask-owner.spec.md): Pause once for the owner's answers; defaults at the deadline
- [discovery](discovery.spec.md): Close each gap with a spec, record or research note
- [plan](plan.spec.md): Design requirements and phases; state complexity
- [code_mode](code-mode.spec.md): Pick one code session or the expand step from the plan check's facts
- [expand](expand.spec.md): Write task rows and verification for a complex plan
- [phase](phase.spec.md): Build one phase of the plan, tests first, and commit it
- [code](code.spec.md): Build the plan test first in one session
- [regeneration](regeneration.spec.md): Refresh the generated files the repository declares when their inputs changed, and commit them; send a failure back to the code step once
- [code_join](code-join.spec.md): Where both arms meet after the code step
- [independent_review](independent-review.spec.md): Read the change and the task's criteria with no sight of the run's reasoning; send a blocking finding back once; a quick-lane run is read too, with its note's scope, and a blocking finding sends it to the code step

Beside the units: [judge reading](judge-reading.spec.md), what each judge is told to read and to cite before it grades; [outcome gate](outcome-gate.spec.md), the documents the final gate requires of a run and what it reports about the push; [kept marks](kept-marks.spec.md), which completed marks of a plan survive a trip back to plan; [project note](project-note.spec.md), the rule files and the project-context block that prepare puts in a repository; [runs side by side](side-by-side-runs.spec.md), what the outcome check does when the base branch has changed a spec the run edited; [session record checks](session-record-checks.spec.md), what the gates confirm from the record of a step's session: the rule files opened, the files the expand rows name opened, and each phase's tests written before its source; [conversation](conversation.spec.md), what the conversation setting changes with its three values `never`, `blocking` and `always`: how triage sorts gaps and takes a default for each owner decision, that under `never` no step or gate stops on one, and what the pull request lists as decided and as assumptions; [owner questions](owner-questions.spec.md), the one pause that a run on `blocking` or `always` makes after triage: its questions, its deadline, and how discovery closes each owner decision on its answer; [parallel reading](parallel-reading.spec.md), the read-only reading sessions that go before the writing session of discovery and of setup; [code mode](code-mode.spec.md), what chooses after the plan between building it at once in the one code session and building it one phase at a time after the expand step has written its task rows; [phase coding](phase-coding.spec.md), how a plan that took the arm `phases` is built one phase at a time, each phase in a session of its own and committed, and checked as a whole at the code step; [repository commands](repository-commands.spec.md), where the verification commands of a run come from: the repository's `tempergraph.commands.json`, which prepare writes for a Python repository that has none, and read-only git; [regeneration failures](regeneration-failures.spec.md), how a regeneration that fails goes back to the code step once, with numbered findings, and when it pauses the run instead; [capability list](capability-list.spec.md), the list of every spec's capability that prepare writes for triage and discovery to find the spec that owns a rule; [review findings](review-findings.spec.md), the document in which the review states what it found, numbered, each finding with its file, line and mark, and the check that refuses an incomplete finding; [pull request description](pull-request-description.spec.md), what the draft pull request's description holds and how it reaches the pull request; [plan rows](plan-rows.spec.md), what a task row of a plan may be and what the plan and expand checks refuse about it, among them a row for a file under `.claude/` and a removal row whose file the base commit does not hold; [file removal](file-removal.spec.md), how the file of a removal row goes away: the workflow removes it after the session that marked the row and before the step's check, starts no model session for it and commits it with the session's files; [delivery level](delivery-level.spec.md), how far the last stage takes a run's work at each of the levels `pull_request`, `push`, `commit` and `none`, and the outcome it ends with at each; [architectural behaviours](architectural-behaviours.spec.md), how a repository's marking of a spec architectural makes triage list the behaviours a task touches, puts a criterion that conflicts with one of them, or with an accepted decision record, to the owner, and what discovery does with that list; [package neutrality](package-neutrality.spec.md), that the package's prompts, judge briefs, rule files, checks and test fixtures name nothing of a repository the workflow runs on; [criterion tests](criterion-tests.spec.md), what the code gate asks of the tests that prove a change's acceptance criteria: each criterion is proved by a test that runs, names a test through a public entry point or says why none exists, and a test that bypasses the entry point is flagged to the code step's retry; [traceability matrix](traceability-matrix.spec.md), the table that the phase, code and outcome checks build from the repository's own test collection to tell which collected test proves each criterion and how the test enters the code, and what they do where the collection cannot be read; [plan document list](plan-document-list.spec.md), which lines of a plan's Docs to update section list a document, and what the plan and expand checks do with a listed document that no `docs` row changes; [gate criteria](gate-criteria.spec.md), what a gate holds as a criterion, and where a statement about the package itself, such as what a prompt tells a session, is stated and proven; [verification commands](verification-commands.spec.md), what the code gate and the outcome gate do with a run's verification commands beyond starting them: the run's notes that do not count when the tree is compared, the reuse of a command at the outcome gate, the list of commands the outcome gate accepts and the starts and seconds the run spends in them; [proving tests at the base](proving-tests-at-the-base.spec.md), what the code gate does with the test files that prove a change's criteria: it runs each at the run's base commit with only the change's test files laid over it, fails the check for one that passes there unless the plan marks it a guard, and reports as not verified a file whose base run cannot tell; [check reads of a commit](check-commit-reads.spec.md), how many commands a check asks for to read files of a commit: a count that does not follow the specs and decision records the run left unchanged, a ceiling for the plan check, and the reads that a later attempt of the plan or expand gate takes from the earlier attempt.

## 6. Acceptance criteria

- [ ] ts-committed Every file the run changed is committed on the run's own branch
- [ ] ts-spec-form Every spec the run edited passes the spec rule's structure check
- [ ] ts-spec-cap No spec the run edited is over 400 lines
- [ ] ts-spec-links Every id that a spec the run edited links to resolves to exactly one definition
- [ ] ts-spec-moved An acceptance criterion that a split left in a spec may name a behaviour the split moved to another spec, where it keeps its id: the spec rule's structure check reads the id as defined in the spec it moved to, in the run that made the split and in any later run
- [ ] ts-spec-parent An acceptance criterion of a spec split from another may name an id of the spec it was split from: the spec rule's structure check reads the id as defined there, in the run that made the split and in any later run
- [ ] ts-spec-fresh No spec the run edited has changed on the base branch since the run started
- [ ] ts-traced Every acceptance criterion the run added or reworded in a spec, and every criterion that proves a behaviour the run added or changed, is named by at least one test that is not skipped and, where the repository's test collection can be read, that the collection lists (TRM-B6), except an existing gap, which is reported as a warning (SBS-B7)
- [ ] ts-verify Every verification command the plan lists exits 0 on the branch head
- [ ] ts-collateral No spec file is edited without a change to a behaviour or an acceptance criterion
- [ ] ts-spec-sync No behaviour in a spec the run edited contradicts a behaviour in a spec it links to
- [ ] ts-accepted Each acceptance criterion of the task is achieved by the run's commits

## 7. Package layout and authoring classification

temperspec ships its rule sets as skills (one per artifact type), its agents as `agents/*.md`, its checks in `workflow/temperspec/checks.py`, its finalizer in `workflow/temperspec/finalizer.py`, its outcome in `outcome.json`, and one spec per unit in its `docs/specs/` folder; its plugin is named `temperspec-tgraph` and its workflow name is `temperspec`.

When temperspec is authored from its own blueprint as the solution, its mechanical review rules are `check` criteria with `existing:review_rule`, its reading judgements are `judge` criteria, and a judgement only a reviewer outside the run can make is `none` with the reason naming where it is reviewed.

## Open questions

- No step or judge uses the large model tier; each states its effort and the reason ([`model-and-effort-per-unit`](../adr/model-and-effort-per-unit.adr.md)).
- Whether the code agrees with the specs by meaning is judged once, at the code gate (ts-code-aligned, ts-code-related), not again at the outcome gate.
- The release step and a work-tracker start are left out of the first version.
- A judge sees a step's output and its references, never the step's prompt or the gate's command runs, so what a step's prompt tells its session and how a gate's check treats a finding or a command are package facts, proven by the package's tests and held by no gate ([gate criteria](gate-criteria.spec.md)). What a code session actually ran is read by the engine's session review in the improvement loop, not graded at the gate.
- The short discovery visit (discovery_short) is a second step beside discovery, chosen by the route after triage; every return to discovery from a later gate goes to the full visit ([`short-discovery-visit`](../adr/short-discovery-visit.adr.md)).
- Specs written by the setup step describe behaviour that exists already, so the outcome gate does not ask for a test that names each of their acceptance criteria; a task that later touches such a behaviour adds the id to its test.
- Repository setup is a conditional first step of this workflow because release 1 of the engine has no sub-workflows; it moves into one when the engine has them.
