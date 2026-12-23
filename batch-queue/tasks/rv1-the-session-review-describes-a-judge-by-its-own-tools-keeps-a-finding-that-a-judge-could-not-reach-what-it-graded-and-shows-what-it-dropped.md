The session review describes a judge's session by the judge's own tools, keeps the finding that a judge could not reach what a grade rests on, and shows every observation it drops with the reason, so that this cause reaches the loop and a dropped signal is never invisible (issue: #655; related #172, #653)

Ready (2026-12-23), medium, one run, target 25 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-23). The issue was verified against the code and against the reporting run's records; the facts are under Measured. The spec today says what the code does (SRV-B19's fact for `judge_unread`, SRV-B51 "the unit's declared tools" for a judge's session), so those behaviours are what this task changes: spec first, then code. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record; a changed accepted record takes the form "a new record, pointer in the old one". No other stop is expected. Do not comment on or change the GitHub issue: the operator has claimed it.

Known to bear on it, read before the plan: `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B17 the view, SRV-B19 the catalog, SRV-B20 the citation check, the behaviours of `improve review show` and `summary`), `review-unit-declaration.spec.md` (SRV-B51, SRV-AC56), `judge-read-share.spec.md` (SRV-B31), `session-digest` behaviours wherever they live (search the specs for `declared_unused` and `outside_workspace`), `security.spec.md` (SEC-B8, SEC-B9: what a review may show), and the code: `engine/src/tempergraph/improve/review.py` (`CATALOG`, `PRODUCER`, `GRADER`, `view`, `check`, the summary of a review), `improve/record.py` (`unit_decls`), `improve/digest.py` (`build`: `declared_unused`, the count of refused calls), `cli/improve_review.py`, `executors/claude.py` (`JUDGE_TOOLS`, the views a judge is started with), and the session records that hold the tools a session really had (the first record of a session's raw stream, `session_opened`, `agent_run.tools`).

## Measured

In the reporting run (another repository, 2026-12-23, engine 0.12.1; ids and counts only):
- Three judges of a reading step each graded one blocker UNVERIFIABLE and set the gap flag, because the step's findings rested on places the judge could not open: public web pages in two cases, source files outside the repository in two (one finding cited no web address). Each judge had only the three file tools; none tried a web tool; each had one call refused and a digest with `outside_workspace: 1`. The run paused three times.
- The reviewer reported `judge_unread` for all three; all three were `unsupported`, because the check's fact needs `changed_total` above 0 and a judge of a step that changes no file has 0. With `changed_total` set to 1 the same check keeps them.
- The header of each judge's view listed the STEP's tools (web tools among them), and each judge's digest listed those web tools under `declared_unused`. In 3 of 3 reviews the reviewer blamed the judge for not using a tool it never had.
- `improve review show` printed the dropped observations only as a count per session. One refused call was counted as `refused: 2`.

On the operator's machine, over every stored review (187 threads, 10,316 reviewed sessions, 16,791 observations; counted from the records with no model call):
- 9,037 observations (54 percent) were dropped as `unsupported`: 4,164 of 6,876 on judge sessions, 4,873 of 9,915 on step sessions.
- `judge_unread`: 306 kept, 3,117 dropped. `judge_trusts_report`: 88 kept, 642 dropped. Of the judge sessions with such a dropped observation, 2,357 had no changed file: in 347 of them the judgement itself holds PARTIAL, UNVERIFIABLE or the gap flag; in 2,009 every criterion was graded MET or not applicable.
- `judge_shallow`, the one judge category with no fact to check: 2,318 kept, 0 dropped.
- `environment_fault`: 0 kept, 767 dropped; `request_ambiguous`: 0 kept, 376 dropped: both because the reviewer named a remedy and the category takes none (#172 covers the first).
- Of 4,853 reviewed judge sessions, 4,686 have a digest that lists declared-but-unused tools, 4,683 of them a tool no judge has (write, edit, shell or a web tool).
- No listing, report or summary shows these dropped observations by category or reason; the loop's funnel as printed starts after them.

## Acceptance criteria

1. A judge's session is described by its own tools. The header of the view and the digest of a session that is a judge, a re-read or a reader take the tools that session really had, from the session's own record where the store holds it and from the gate's declaration otherwise (the spec says which and what happens when neither is known); a step session is unchanged. A judge's digest no longer lists a step's tool as declared and unused. SRV-B51 and its acceptance criterion are restated.
2. The catalog can say that a judge could not reach what a grade rests on: one new category for a judge-side session, with a remedy class that points at what the gate gives its judge (its tools and what it is given to read), not at the brief, a criterion or the model. Its fact is decided with no model call and asks for no changed file: the judgement that session gave holds a grade of UNVERIFIABLE or the gap flag, and the session's record shows the limit (a call of it was refused, it reached outside its workspace, or it had no tool of the kind a place it cites needs; the spec says exactly which facts are read and why they suffice). The same observation on a judge that had the tool and did not use it is not kept under this category.
3. The existing judge categories keep their present facts for a judge that had changed files to read: nothing about `judge_unread` or `judge_trusts_report` is loosened, and the spec says in one sentence what a reviewer's claim of an unread change means for a judge of a step that changes no file (it is not that category's case).
4. Every dropped observation is shown. `improve review show` lists each observation the check dropped with its category, its turns and a closed reason word (the category is unknown; a turn is not in the view; the remedy is not allowed for the side or the category takes none; the category's fact did not hold), in the text form and in `--json`; the counts stay. No text of a session is shown beyond what a kept observation shows today.
5. The drop is countable across runs. `improve review summary` (or the reading verb the spec names) prints, for a workflow over a stated window and with no model call, per category and side: observations made, kept, and dropped by reason; and the share of reviewed judge sessions and of step sessions with no kept observation. It reads stored reviews only and takes a few seconds on a store of the size measured above.
6. Stored reviews can be checked again. A reading verb applies the current rules to the observations already stored, with no model call and without rewriting any stored record, and prints for each category how many observations change from dropped to kept and from kept to dropped; so the effect of this change, and of any later change to the catalog, is measured on real records before it is trusted. A test shows the three observations of the reporting run's shape moving to the new category's "kept" only when the reviewer names that category, and staying dropped under `judge_unread`.
7. One refused call counts once in a digest. The cause of the double count is found (two `denied` events for one refused call) and fixed where it is; an older stored session with the doubled events is read as one refusal where the two events can be told to be one call, and the spec says how.
8. Tests, generic and model-free, each failing at the base: a judge with file tools only that grades a blocker UNVERIFIABLE over a web source (kept under the new category and shown); the same over a path outside the workspace with one refused call; a judge that had the web tool and did not use it (not kept under the new category); a judge with changed files and a low read share (`judge_unread` kept as before); a judge of a step with no changed file reported as `judge_unread` (dropped and now listed with its reason); the header and digest of a judge session name the judge's tools and of a step session the step's; one refused call gives one refusal. No test starts a live model session, calls a code host or pins a fixed change note id.
9. What reaches the loop is said, not widened: the report states which existing path turns a kept observation of the new category into a finding, that no filing rule is added, and that the loop's cause codes are unchanged.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base. No criterion asks for a whole-suite measurement beyond the repository's declared commands.

Version and notes: the integration branch holds the unreleased engine 0.13.0; one note of kind `added` in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`, next free id read at the run's base, written for a user (what the review now tells them and that nothing it drops is hidden).

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Proposed design (not binding)

- `unit_decls` gains the judge's tools beside the step's; the view and the digest pick by session kind; where a session's own first record lists its tools, that list wins.
- The new category's fact joins the session's digest with the judgement record of the same unit, item and attempt.
- The reason word is decided where the check returns today, and stored on the observation.

## Out of scope

Giving a judge more tools or sources (#653); the loop's cause codes and the rule that drops an `environment_fault` or a `request_ambiguous` that names a remedy (#172); whether `judge_shallow` needs a fact (reported by criterion 5's counts, decided later); the reviewer's brief; any workflow package; `run/judging.py`, `improve/causes.py`, `improve/filing.py`, `improve/lenses.py` (a run in flight edits them).

Likely files: `improve/review.py`, `improve/record.py`, `improve/digest.py`, `cli/improve_review.py`, the three specs, tests, one change note.

Must not run beside: a run that edits `improve/review.py`, `improve/record.py` or `improve/digest.py`.
