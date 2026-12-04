DRAFT. The merge-time duties of a landing are done by one declared step or verb, each step repeatable, with only the owner's acts left outside (issues: #322, #313, #315)

DRAFT (2026-12-04): not launched. Slice (c) of `tasks/h2-landing-as-a-unit.md`. It waits on the open questions below.

## Measured

`HAND-CHANGES.md`: 15 of 89 rows are merge work, most of them one row for many commits: run branches merged (4 rows, 23 commits), versions, change-note ids, stamps and authoring records (4 rows, 34 commits), the queue folder copied in, removed and restored (4 rows, 14 commits); the ledger's group also holds three rows of other merge work. #322: 23 near-identical merge prompts, `upgrade-check` called 48 times and `author verify` 57 times by sub-agents over 42 runs. A run may not raise a version or number a change note (#313), and a stopped run merged by hand skips the review and the outcome gate with no record (#315).

## Acceptance criteria (need form; to be settled with the questions)

1. One command lands a finished run on a named shared branch: a dry check of the merge, the merge, the version and change-note ids, the stamps, the suite, the push and the issue's release. It calls no model except on a conflict it names.
2. Each duty can be run again alone; a failure stops at a named duty and leaves the branch as it was before that duty; the end prints one result row.
3. A run with no passed outcome gate is refused unless a review record exists for it, and the record is named in the result (#315).
4. Version numbers and change-note ids are assigned by the command at the merge and never by a run; a run's change that raised one is reported, not merged as it is (#313).
5. What only the owner does is listed and left undone: the release date, the merge of a stage pull request, an accepted audit finding.

## Open questions

1. Where it lives: an engine verb, a finalizer step a workflow declares (`finalizer-contract.spec.md`), or a repository script as #322 says ("as a landing script and not a unit")? The duties name this repository's version files, so a general engine verb would need them declared.
2. The queue folder: 4 rows only copy `batch-queue/` into the trunk and keep it out of `main`. Is the copy needed at all, or do runs read request files from the queue branch? If not needed, those rows go without code.
3. Two landings at once: the stamps must not be renewed under a live run (rule 14). Does the command refuse while a run is live, or land on a side branch as the operator does?
4. The second Python version (`h3`, #419): a duty of this command, or the code gate's?

## Proposed design (not binding)

Checked: `finalizer-contract.spec.md`, `version-metadata.spec.md`, `version-tags.spec.md`, `regeneration.spec.md`, `regeneration-failures.spec.md`, `pull-request-description.spec.md`, `.github/check-versions.py`, `CONTRIBUTING.md` (sections 3 and 4); records `the-regenerations-of-a-repository-are-declared-beside-its-commands`, `promotion-is-a-model-free-stamp-per-workflow-version`. Not designed until the questions are answered.

Must not run beside: `rel1-releases-follow-tags`, a request that edits `CONTRIBUTING.md` section 4 or `.github/check-versions.py`. Expected lane: standard.
