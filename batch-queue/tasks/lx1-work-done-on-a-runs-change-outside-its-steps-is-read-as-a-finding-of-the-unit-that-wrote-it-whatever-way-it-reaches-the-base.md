# Work done on a run's change outside its steps is read as a finding of the unit that wrote it, whatever way the change reaches the base

Draft (2027-01-01), stream A (loop and engine), ENGINE (generic), `plugins/tempergraph`. Every criterion is stated for any workflow and proven with an engine fixture that names none. Medium to large; one run, target 50 USD.

Start note (operator, written by an agent). The owner's words quoted are "things you're constantly finding on landing review - should be transformed in improvements of criteria, judges, prompts etc. … our self-improvement loop should be able to find such things on his own" (2026-12-22) and, on changes made outside a run, "it needs to be tracked and reported - we should analyze what we need to improve to make it possible in future" (2026-12-04). The request covers new issue #783, with the comments on #737 and #322. It is the loop-side reading that #737's join and #315, #395 also need.

Evidence, from 2026-11-25 to 2027-01-01 on this machine:
- The operator changed 149 `temperspec` runs' work after their gates had passed: 413 acts (538 commits or edits), 209 of them to code and 57 to tests.
- 39 hand commits were made in live runs' worktrees.
- 13 stopped runs' branches were finished and landed by hand.
- The loop recorded 0 `outcome_escape` clusters. An escape is read only at a read of a run's pull request (`improve/escape.py:1-8`, OUT-B26), and 189 starts set `settings.delivery=push`, so no pull request exists.
- The only landing evidence is 119 defect records that an agent wrote by hand with `improve defect`. 94 of them name no criterion.
- `improve defect` refuses a thread whose latest segment paused or stopped (PPD-B3, `improve/defects.py:126-131`).
- The workspace record keeps only how many outside commits there were and how many files changed (`workspace.py:572-586`).

Known to bear on it, read before the plan:
- the specs of the pull request read (`pull-request-read`), run outcome (`run-outcome`, OUT-B26), post-pass defect records (`post-pass-defect-records`, PPD), delivery (`settings.delivery` and the push route), the run workspace and its bootstrap record, friction causes, and the filing rules (`loop-held-findings`, `loop-cause-identity`);
- the decision records on the loop's findings from the outcome and on reading git;
- the code `improve/escape.py`, `improve/defects.py`, `workspace.py`, `run/runner.py` (where the pushed head is recorded);
- #737, #315, #395, #322, and #418 (closed).

## Acceptance criteria

1. A commit that changes a run's files and was not made by one of its steps is read with no model. The routes are:
   - in the run's worktree, between its steps or between a pause and its resume;
   - on the way from the run's last pushed head to the base: a branch, a hand merge or a pull request;
   - a stopped or paused thread's branch reaching the base.

   For each such commit the reading gives the files, the unit whose step last wrote each file, and the gates that passed that unit's work.
2. A merge that only brings the base's own commits into the run's branch, and a change to a file no step of the run wrote, are not such commits; the reading counts them apart.
3. Each such change is a finding of the workflow's side for that unit and the gate that passed it. It is decided by the filing rules every finding follows. One change found on two routes is one finding.
4. When a run's work reaches the base through a pull request, the pull request's findings of today and these findings are one reading, not two counts of the same change.
5. A defect record is accepted for a thread whose work is contained in the base, however its latest segment ended. A thread whose work is not in the base is refused as today.
6. An operator can give one reason word for such a change, from the closed words the engine keeps for answers' reasons. No text of the change or of a commit message leaves the machine (SEC-B9).
7. Which route a repository lands by is read from git and the run's own records, not declared per workflow. The engine names no workflow, branch name or repository.
8. Tests, model-free, on a fixture repository, each failing at the base:
   - a fix commit on a branch between the run's head and the base;
   - a hand commit in the worktree between a pause and its resume;
   - a stopped thread merged by hand;
   - a merge of the base only (no finding);
   - the pull-request route (the findings of today, not a second count);
   - a defect record for a stopped thread whose work is in the base (accepted), and one whose work is not (refused).
9. For a recorded thread whose work is in the base, the read command that `tw1` adds shows these findings, reading git and the stored records without writing anything and without a model call.
10. No number appears in code without a spec behaviour that names it. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide. Ids are numbered on with each spec's own prefix, and each spec stays within the spec rule's size limit.

The fails-on-the-base proof is made at the landing review.

Version and notes: one note in the engine's changelog file of the unreleased version (`src/tempergraph/data/changelog/`, next free id read at the run's base), written for a user. It says that fixes made by hand after a run's gates passed now count against the step and gate that let the defect through, with or without a pull request. The line stays within the limit the release-content rule sets.

Verify: the repository's declared commands for the engine, each whole-suite command written exactly as `tempergraph.commands.json` declares it (no added option); the test files the run adds or touches may also be run alone with `-n 0`; `ruff check src tests`; `mypy` on the changed source files.

## Out of scope

- Why a change was made, read from a model (cause analysis of these findings).
- The landing script (#322).
- The verdict table and landed-clean rate (#737).
- The defect class (#418, closed).
- Any change to how a run pushes or to `settings.delivery`.

This run starts from a base that holds `tw1` (criterion 9).

Must not run beside:
- `op2` (live): it edits `run/runner.py` and stop and resume.
- Any other stream A run that edits `improve/*.py` (`tw1`, `sg3`, `la1`, `of1`, `dc2`, `sg1`, `rc1`, `ob1`).
- `en1` (both read the filing rules).

`dr1`, `aq1`, `vo1` and `s6` touch other files.

Likely files (under `plugins/tempergraph/engine/` unless noted): `src/tempergraph/improve/escape.py`, `improve/defects.py`, `workspace.py`, a reader of git beside them, their tests, `../docs/specs/` (a new spec where `post-pass-defect-records` is near its limit), and the changelog file.
