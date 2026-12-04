# Hand changes: the ledger

A change made by a sub-agent outside a workflow run is allowed, and it is tracked here and reported to the owner with the run results. Each row says why a run could not make the change and what would have to improve for a run to make it, or that it stays by hand for a reason of principle (owner, 2026-12-04: "You can run yourself changes with sub agents, but it needs to be tracked and reported - we should analyze what we need to improve to make it possible in future and if we really need to do it or it's conceptual constraint").

## How a row is added

- The agent that makes the change adds its row at the time of the change, in the same piece of work. A landing adds one row per fix; versions, change notes and stamps of a day are one row, as are the day's run merges, queue-folder commits and merges of `main`.
- Newest first. A change outside the repository (an operator tool, a GitHub action that changed project state) gets a row with `none` under commits.
- A row is not edited to look better later; a verdict that changes is edited with the date in the cell.
- When rows are added, the counts under "What the ledger shows" are computed again.

## Columns

| Column | Holds |
| --- | --- |
| Date | the day of the change |
| What | what was changed, one line |
| Commits | short hashes on `dbr0vskyi/trunk`, or `none` |
| Issue | the issue or the request |
| Kind | `landing fix` (a defect of a run's change found by the landing review), `regression fix`, `ci fix`, `merge work` (versions, change notes, stamps, conflict resolution, queue folder), `record or doc`, `operator tool`, `direct change` (a change no run was asked to make) |
| Why outside a run | one clause |
| What the workflow or the loop lacked | one clause: what would have caught or made the change; `not analysed` where it is not known |
| Verdict | `make possible in a run` (with the issue or queued request that would do it, or "none yet"), `conceptual: keep` (with the reason), or `undecided` |

## Ledger

Backfilled on 2026-12-04 for 2026-12-01 to 2026-12-04 from the trunk's history and the stage pull requests #323, #327 and #385. Commits made by other sessions on `main` are not hand changes of this ledger.

| Date | What | Commits | Issue | Kind | Why outside a run | What the workflow or the loop lacked | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-04 | Change notes E0.11.0-10 and E0.11.0-11, `temperspec-tgraph` E0.8.0-4 and E0.8.0-5, three package stamps renewed after the landings of `f10` and `m2` | ca7fe3b4, 28eb36f9, 36bd95cc | #371, #392 | `merge work` | ids and versions are assigned at merge | a run may not raise a version or number a note (#313) | conceptual: keep (version numbers and change-note ids are assigned at merge by rule; #322 would script it) |
| 2026-12-04 | Run branches merged: `f10`, `m2` | 50de63b1, 19bd77c5 | #371, #392 | `merge work` | a run ends at its branch; the trunk is shared | no landing step merges a finished run | make possible in a run (#322, as a landing script and not a unit) |
| 2026-12-04 | `m2`: the engine fixture of MAP-AC15 has three items with the second at fault, and reads the judge's finding in the visit's reason | 60605750 | #392 | `landing fix` | found by the landing review after the run ended | no check holds a test's cited criterion to what it asserts (the run's report named the deviation and the gates passed) | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-04 | `m2`: the README row and the module description say a phase may send the run back to `expand` or `plan` | 0950ac01 | #392 | `landing fix` | found by the landing review after the run ended | no review reads the documents that describe a unit whose gate changed | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-04 | `f10`: the record's test no longer asks for the mark of LIT-B1 the run removed from the spec | 01be7620 | #371 | `landing fix` | found by the landing review after the run ended: the test failed on the branch | the run's verification named ten test files and not the one that reads the spec it edited; the review found nothing | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-04 | `f10`: the `temperspec-tgraph` README states the first line a loop issue now begins with | 7220815e | #371 | `landing fix` | the request was engine only; the file is another package's | no check holds a document's quoted line to the text the engine prints | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-04 | `diagram/model.json`, `diagram/workflow.md`, `stamp.json` and `authoring.json` of `plugins/temperspec-tgraph` regenerated in the worktree of run `m2` with the engine's own commands (`upgrade-check --stamp`, then `author verify`, exit 0) | 77f7e0ce (on `tg/temperspec/m2`) | #392, #430 | `merge work` | the run's code step may not run `upgrade-check`, and `author verify` fails before the rung that rewrites the diagram | a regeneration command that renews the diagram | make possible in a run (#430) |
| 2026-12-04 | `launch.sh` retired from the operator's tools (kept under `retired/`) | none | #321 | `operator tool` | an operator's file outside the repository | nothing: `run --detach` and `resume --detach` (#321) replaced it | conceptual: keep (operator tool outside the repository; no run can reach it) |
| 2026-12-04 | Loop issues #405, #406, #409 closed as not planned (cause muted for 30 days) | none | #405, #406, #409 | `direct change` | grading a loop report is done after the run | no verb grades a sent report and closes it | undecided (`f4b-report-grades`, #369, covers dry-run records only) |
| 2026-12-04 | Queue folder refreshed on the trunk (3 commits) | efd86cc5, fda0da95, 3d645c33 | none | `merge work` | the queue lives on its own branch and is copied in | nothing syncs the queue branch into the trunk | undecided (#322 names the queue folder as a script step; the copy may not be needed) |
| 2026-12-04 | Run branches merged: `d2`, `m3`, `m4b`, `i325`, then `f1b` and `m1`, through side branches | 91c4952c, 705c5642, a86013c2, 79c09476, e7082eae, 731ff104 | #399, #394, #396, #325, #367, #391 | `merge work` | a run ends at its branch; the trunk is shared | no landing step merges a finished run | make possible in a run (#322, as a landing script and not a unit) |
| 2026-12-04 | Trunk merged into the side branch `land/d2m3` | a0e7819d | #391 | `merge work` | the regression fix landed on the trunk while the side branch was open | no unit may merge the base | conceptual: keep (joining two lines of history is the lander's work; #207 is research) |
| 2026-12-04 | Change notes E0.11.0-6 to E0.11.0-9 and `temperspec-tgraph` E0.8.0-3, three package stamps, the version places test | d34780f1, 95bf6b8f, eddc64d7, 6fae2f9a, 8f2fa2a8, 09e261e6 | #399, #394, #396, #325, #391 | `merge work` | ids and versions are assigned at merge | a run may not raise a version or number a note (#313) | conceptual: keep (version numbers and change-note ids are assigned at merge by rule; #322 would script it) |
| 2026-12-04 | Landing note of `m1` in the task notes | 94cb351f | #391 | `record or doc` | written after the landing | no landing record is written by the workflow | make possible in a run (#322) |
| 2026-12-04 | `m3`: a proposal whose judge folder cannot be written is refused, not left drafted | b66ef9c0 | #394 | `landing fix` | found by the landing review after the run ended | the error path had no test and no review asked for one | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-04 | `m3`: the judge's summary is kept as one scrubbed line | 58f544c7 | #394 | `landing fix` | found by the landing review after the run ended | no gate reads model text for the scrubbing rule (SEC-B8) | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-04 | `m4b`: a `defect_in` that is not a string no longer ends the run | 8b9f266d | #396 | `landing fix` | the run was stopped at its fourth review visit | the review has no way to say fix at landing | make possible in a run (#402) |
| 2026-12-04 | `m4b`: a pause for a spent loop budget leaves no second finding | 2431a677 | #396 | `landing fix` | the run was stopped at its fourth review visit | the review has no way to say fix at landing | make possible in a run (#402) |
| 2026-12-04 | `m4b`: a sentence in `defect_in` never reaches the judgement record | 34cf67cb | #396 | `landing fix` | the run was stopped at its fourth review visit | the review has no way to say fix at landing | make possible in a run (#402) |
| 2026-12-04 | `m4b`: an `unread` mark on an UNMET block is no mark | 4e9c129b | #396 | `landing fix` | the run was stopped at its fourth review visit | a test of the run pinned the wrong result and passed the gate | make possible in a run (#402) |
| 2026-12-04 | `m4b`: the repeat rule classifies a recorded run log (test added) | 8bfa395b | #396 | `landing fix` | found by the landing review after the run ended | tests on hand-built records passed the gate | make possible in a run (#206, #344; none queued) |
| 2026-12-04 | `d2`: the record states two owner decisions and the rules its restatement dropped | f8ca9000 | #399 | `landing fix` | found by the landing review after the run ended | no check compares a replacing record with the record it replaces | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-04 | `d2`: the record's test asks for marks of requests not built yet | 2ea34638 | #399 | `landing fix` | the test failed only on the side branch with #396 | the base moved under the run | conceptual: keep (two landings meet only at the merge) |
| 2026-12-04 | `i325`: a pointer line is a sentence that names the path, as runs write it | 707400ef | #325 | `landing fix` | found by the landing review after the run ended | the run's tests used hand-written pointer lines, not the lines threads wrote | make possible in a run (#206, #344; none queued) |
| 2026-12-04 | `i325`: a run that removes or renames an accepted record fails the check | daaf70a2 | #325 | `landing fix` | found by the landing review after the run ended | the reviews did not ask what the check does for a record that is gone | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-04 | `i325`: stand-in runs put records through the discovery gate (test added) | 93b76e12 | #325 | `landing fix` | found by the landing review after the run ended | tests called the check by hand, not through a run | make possible in a run (#206, #344; none queued) |
| 2026-12-04 | `i325`: a bare `pytest` in the package folder collects its tests only | 9b0d0655 | #325 | `landing fix` | the run paused on it as environmental | a verification command that verified nothing was accepted (#416, #417) | make possible in a run (#416, #417) |
| 2026-12-04 | A reading finding over its size is kept whole, with a test of the spent budget | 2f297bb5, 16042fdc | #391 | `regression fix` | the first run after `m1` ended with exit 5 and a run was waiting | the size limit was never tried on recorded values of real sessions | make possible in a run (none yet) |
| 2026-12-04 | The words after a bare `--` join the request on Python 3.11 | 0e8be28e | #321 | `ci fix` | CI on the trunk failed after the landing | the code gate runs one Python version | make possible in a run (none yet) |
| 2026-12-03 | The operator's `gh` shim no longer holds `gh api` writes | none | #208 | `operator tool` | an operator's file outside the repository, on the owner's decision | nothing: the hold was the operator's own | conceptual: keep (operator tool outside the repository; the owner's decision) |
| 2026-12-03 | GitHub Releases created for the nine tags that had none | none | #276 | `direct change` | the owner asked for them at once | CI creates tags only | make possible in a run (#276, `rel1-releases-follow-tags`) |
| 2026-12-03 | `needs-triage` removed from 21 issues in bulk (D27) | none | #352 to #388 | `direct change` | the owner accepted the suggested priorities in bulk | nothing: triage is the owner's decision | conceptual: keep (a label follows the owner's decision) |
| 2026-12-03 | The loop files for the temperspec workflow; the declared dry run is removed | 55c76ae7 | #208, #369 | `direct change` | the owner's decision of the day, wanted before the next run | no request was written | make possible in a run (none yet; a quick-size request) |
| 2026-12-03 | Release date of engine 0.10.0 in the site's blog | a0689304 | none | `merge work` | the stage pull request needed it | the date is the owner's and is known at the merge | conceptual: keep (a stage merge and its date need the owner) |
| 2026-12-03 | Queue folder removed before the stage 8 merge, restored after, refreshed (4 commits) | ae7a3bb1, 0edacbc2, 0e69912e, 4fee2c41 | none | `merge work` | the queue must not reach `main` | nothing syncs or keeps out the queue folder | undecided (#322 names the queue folder as a script step; the copy may not be needed) |
| 2026-12-03 | Run branches merged: `frule`, `flens`, `f8`, then `d1`, `fbody`, `o3`; stage 9 opened as #385 | e67157c4, 80e5f4cf, f844ce21, 9f86b2ca, 20cc0a04, 4314940f, cca48b20 | #372, #373, #371, #363, #210, #321 | `merge work` | a run ends at its branch; the trunk is shared | no landing step merges a finished run | make possible in a run (#322, as a landing script and not a unit) |
| 2026-12-03 | Engine 0.11.0, change notes E0.10.0-6 to -8 and E0.11.0-4, -5, `temperspec-tgraph` 0.8.0, stamps and authoring records | f00b1588, 3481d942, af7475c0, 10005134, 143e8f10, f115e5f6, 9b1e6fd2, 3756285b, cab79201, e3bf5ec7, 92e6de61 | #372, #373, #371, #208, #321, #210, #367, #391 | `merge work` | ids and versions are assigned at merge | a run may not raise a version or number a note (#313) | conceptual: keep (version numbers and change-note ids are assigned at merge by rule; #322 would script it) |
| 2026-12-03 | `m1`: `ruff check .` on the package leaves the eval fixtures out | d4e83e6f | #391 | `landing fix` | found by the landing review after the run ended | the request's own verification command failed at the base and nothing ran it first (#417) | make possible in a run (#417) |
| 2026-12-03 | `m1`: a step's prompt states the size of a value where it asks for it | 655d59fd | #391 | `landing fix` | found by the landing review after the run ended | no review asked how a session learns the limit before it fails | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-03 | `f1b`: a final exit says in one line that the loop files after it (criterion 3 as amended) | 65a90951 | #367 | `landing fix` | the run was stopped at its seventh review visit | a criterion the run cannot meet cannot be amended or deferred | make possible in a run (#402) |
| 2026-12-03 | `f1b`: the listing orders by the parsed time | 8426ba41 | #367 | `landing fix` | the run was stopped; landed with a review | stopped run: the review and outcome gates never passed (#315) | make possible in a run (#402) |
| 2026-12-03 | `f1b`: a dry run records that a cause is muted | e7360cdf | #367 | `landing fix` | the run was stopped; landed with a review | stopped run: the review and outcome gates never passed (#315) | make possible in a run (#402) |
| 2026-12-03 | `f1b`: a ticket with no own repository reads it from the checkout | 7c3c49b6 | #367 | `landing fix` | the run was stopped; landed with a review | stopped run: the review and outcome gates never passed (#315) | make possible in a run (#402) |
| 2026-12-03 | `f1b`: a trial's result comment is a report | 39d61614 | #367 | `landing fix` | the run was stopped; landed with a review | stopped run: the review and outcome gates never passed (#315) | make possible in a run (#402) |
| 2026-12-03 | `f1b`: the listing shows unit, thread and numbers | b1e0ccde | #367 | `landing fix` | the run was stopped; landed with a review | stopped run: the review and outcome gates never passed (#315) | make possible in a run (#402) |
| 2026-12-03 | `f1b`: the listing shows a send that only a loop log holds | dd6fbc4f | #367 | `landing fix` | the run was stopped; landed with a review | stopped run: the review and outcome gates never passed (#315) | make possible in a run (#402) |
| 2026-12-03 | `o3`: a detached process refuses a ticket its own environment contradicts | bd6124f3 | #321 | `landing fix` | found by the landing review after the run ended | no review tried a hand-written ticket | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-03 | `o3`: a secret written in two parts is scrubbed in `process.log` | 6df0340c | #321 | `landing fix` | found by the landing review after the run ended | no review tried a split write | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-03 | `o3`: `--detach --json` leaves standard error empty | 59726727 | #321 | `landing fix` | found by the landing review after the run ended | no test read standard error of the JSON form | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-03 | `o3`: the run folder's layout names `process.log` | 57c042c0 | #321 | `landing fix` | found by the landing review after the run ended | no check holds a spec's file list to the files written | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-03 | `fbody`: a failed id that is no id is left out of a finding | 9d8525d6 | #210 | `landing fix` | found by the landing review after the run ended | the run's test used a hand-built finding | make possible in a run (#206, #344; none queued) |
| 2026-12-03 | `d1`: the relay value is `interface`, as the owner answered | f7dfe12d | #363 | `landing fix` | found by the landing review after the run ended | the session could not read the answers file and the check took the default (#287) | make possible in a run (#287, `i287`) |
| 2026-12-03 | `d1`: the restated rule keeps "in the first release" | b7fbef90 | #363 | `landing fix` | found by the landing review after the run ended | no check compares a replacing record with the record it replaces | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-03 | `flens`: a real run's own ticket goes through the loop child (test added) | 8e00bebd | #373 | `landing fix` | found by the landing review after the run ended | tests on hand-built records passed the gate | make possible in a run (#206, #344; none queued) |
| 2026-12-03 | `flens`: the fixture names no setting a package declares | d3861670 | #373 | `landing fix` | the engine's boundary test failed after the merge | not analysed | undecided |
| 2026-12-03 | `f8`: a queued comment gets the visible line when sent | cc4d5172 | #371 | `landing fix` | found by the landing review after the run ended | no review asked about entries queued before the change | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-03 | `f8`: `CONTRIBUTING.md` says what the loop's issues carry | 2ac1da6d | #371 | `landing fix` | found by the landing review after the run ended | not analysed | undecided |
| 2026-12-03 | `frule`: a judge block that met the spent loop budget is recorded, not filed | 171022b2 | #372 | `landing fix` | found by the landing review after the run ended | the run's tests built the gate record by hand, not as a spent budget writes it | make possible in a run (#206, #344; none queued) |
| 2026-12-03 | `frule`: failed ids of an answered decision pass the word filter | 7dc19a83 | #372 | `landing fix` | found by the landing review after the run ended | no review held the second source of ids to the first one's filter | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-03 | `frule`: comments cite FFD-B20, the behaviour that exists | aad95946 | #372 | `landing fix` | found by the landing review after the run ended | no check resolves a behaviour id cited in a code comment | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-02 | `main` merged into the trunk twice; the overview spec's index cut back to its budget | 1f50d786, 4bc7ba5a, a3ab9232 | #361 | `merge work` | another session merges to `main` between stages | no unit may merge the base | conceptual: keep (joining two lines of history is the lander's work; #207 is research) |
| 2026-12-02 | The oversized-step audit finding accepted at triage, stamp renewed | 361d5f35 | #307 | `merge work` | the acceptance is the owner's, given after the landing | nothing: the stamp waits for a person by design | conceptual: keep (an audit finding is accepted by the owner) |
| 2026-12-02 | Queue folder refreshed on the trunk (2 commits) | b2e525c2, 34d49003 | none | `merge work` | the queue lives on its own branch and is copied in | nothing syncs the queue branch into the trunk | undecided (#322 names the queue folder as a script step; the copy may not be needed) |
| 2026-12-02 | Run branches merged: `i189c`, `i300`, `i307a`, `i134`, `f4a`, `i196c0` | 97d08d04, 72445f59, 67645485, c68d820d, 9aff961c, b6376a44 | #189, #300, #307, #134, #369, #196 | `merge work` | a run ends at its branch; the trunk is shared | no landing step merges a finished run | make possible in a run (#322, as a landing script and not a unit) |
| 2026-12-02 | Change notes E0.10.0-4, -5, versions folded and pinned, stamps and authoring records, the installed copy of the rule files | dcedfdc4, 113b48be, 307e6b7a, ebf69c44, 4747ed0d, 03505529, d7a6ce5e, 7f6c7f78, 265c7f99 | #189, #300, #307, #134, #369, #196 | `merge work` | ids and versions are assigned at merge | a run may not raise a version or number a note (#313) | conceptual: keep (version numbers and change-note ids are assigned at merge by rule; #322 would script it) |
| 2026-12-02 | The package gets the engine's lint rules of its own | e888dc28 | none | `direct change` | `ruff check` on the package exited 1 on the trunk | the code gate does not lint the package folder | make possible in a run (none yet) |
| 2026-12-02 | The killed-command tests no longer rest on seconds of a loaded machine | 0d8e7e79 | #326 | `ci fix` | the tests failed gates of other runs | tests with a wall-clock limit pass alone and fail beside another run | make possible in a run (#288; `g1`, #400) |
| 2026-12-02 | `i196c0`: a token candidate is never written on, through the loop child (test added) | fdb37c77 | #196 | `landing fix` | found by the landing review after the run ended | tests on hand-built records passed the gate | make possible in a run (#206, #344; none queued) |
| 2026-12-02 | `f4a`: a dry run and a filing are compared through the loop child (test added) | 88504c87 | #369 | `landing fix` | found by the landing review after the run ended | tests on hand-built records passed the gate | make possible in a run (#206, #344; none queued) |
| 2026-12-02 | `f4a`: a dry-run record says when its draft was not written | 0ec9b3bb | #369 | `landing fix` | found by the landing review after the run ended | no review asked about a draft that fails to write | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-02 | `i134`: a preview reads the documents the hand-off lists | ff9e74da | #134 | `landing fix` | found by the landing review after the run ended | the run's tests built the changed paths by hand | make possible in a run (#206, #344; none queued) |
| 2026-12-02 | `i134`: the gate records the four test-proved preview criteria not applicable | 4680bfe1 | #134 | `landing fix` | found by the landing review after the run ended | no check holds a criterion's `check_method` text to what the check does | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-02 | `i134`: the untracked-file read takes a path with a space | 284714ea | #134 | `landing fix` | found by the landing review after the run ended | no test used a path with a space | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-02 | `i134`: the outcome record takes revision 35 for the new criteria | e5fce63a | #134 | `landing fix` | found by the landing review after the run ended | no check raises an outcome's revision with its criteria | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-02 | `i307a`: the triage check fails an architectural row it cannot read | de6a3b5b, 12cd118d | #307 | `landing fix` | found by the landing review after the run ended | a test of the run pinned the defect and passed the gate | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-02 | `i307a`: a conflicting criterion goes through the package's prepare, check and route (test added) | d0c8ab2e | #307 | `landing fix` | found by the landing review after the run ended | tests called the check and the question list by hand | make possible in a run (#206, #344; none queued) |
| 2026-12-02 | `i307a`: the live replay of criterion 11 in the code report | d65ac429 | #307 | `landing fix` | a live check spends on a model | a run does not run a live check | make possible in a run (#348 is research; none queued) |
| 2026-12-02 | `i300`: a judge's granted web views stay allowed under `dontAsk` | 4f30dce0 | #300 | `landing fix` | seen only when the check was run live at the landing | a run does not run a live check | make possible in a run (#348 is research; none queued) |
| 2026-12-02 | `i300`: the live check asserts the three refusals and reads a stream with text messages | b40d1324, 87f8e211 | #300 | `landing fix` | seen only when the check was run live at the landing | the live check asserted no refusal and passed a session that skipped the calls | make possible in a run (#348 is research; none queued) |
| 2026-12-02 | `i300`: a judge is given no folder that is or holds the state root | 6b899b08 | #300 | `landing fix` | found by the landing review after the run ended | no review tried a package folder that holds the state root | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-02 | `i300`: the re-read judge's folders are pinned and tests cite the right criteria | 0fbd8abb | #300 | `landing fix` | found by the landing review after the run ended | no check holds a test's cited criterion to what it asserts | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-02 | `i189c`: the preview's line says "left to the gate", as the prompt does | 718eb551, 01806cb1 | #189 | `landing fix` | found by the landing review after the run ended | no check holds a prompt's quoted words to the text the engine prints | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-02 | `i189c`: a declared slow script on the whole path, engine and package (2 tests added) | d4f81d3b, 87c8cdeb | #189 | `landing fix` | found by the landing review after the run ended | the run's tests wrote rows by hand or replaced the process start | make possible in a run (#206, #344; none queued) |
| 2026-12-01 | `main` merged into the trunk after stage 7 | d322e2e2 | none | `merge work` | the stage merge moved `main` | no unit may merge the base | conceptual: keep (joining two lines of history is the lander's work; #207 is research) |
| 2026-12-01 | Queue folder restored after stage 6, refreshed twice, removed before stage 7, restored after (5 commits) | 9192d755, e81af021, 44778b8a, a1703a3a, ff89ebd6 | none | `merge work` | the queue must not reach `main` | nothing syncs or keeps out the queue folder | undecided (#322 names the queue folder as a script step; the copy may not be needed) |
| 2026-12-01 | Run branches merged: `i306a`, `i304`, `i189b`, `o1`; stage 7 opened as #323, stage 8 as #327 | af1bb787, c6c1b2f5, bc5d9a20, 5a892519 | #306, #304, #189, #319 | `merge work` | a run ends at its branch; the trunk is shared | no landing step merges a finished run | make possible in a run (#322, as a landing script and not a unit) |
| 2026-12-01 | Loop proposal `c5cd99849caf` applied to the code prompt | 46b24ce3 | #279 | `merge work` | an approved proposal is a branch that a person applies | no verb applies an approved proposal | make possible in a run (#397, `p1`; #282) |
| 2026-12-01 | Engine 0.7.0 and 0.8.0 notes, `temperspec-tgraph` 0.6.0, stamps and authoring records, the version test | 4b23f85f, 2317507b, 2df50060, b4ba47ca, ddeb4e2e, 50600999, cdda6399, 216a02fc | #304, #279, #306, #189, #319 | `merge work` | ids and versions are assigned at merge | a run may not raise a version or number a note (#313) | conceptual: keep (version numbers and change-note ids are assigned at merge by rule; #322 would script it) |
| 2026-12-01 | The accepted record `the-engine-names-no-workflow` restored; the decision rule says an accepted body is not edited | 77e8ab51, 259187aa | #306 | `record or doc` | the owner's rule, given after the run had rewritten the record | the discovery form check pushed the run to rewrite an accepted record | make possible in a run (#325, landed 2026-12-04 as `i325`) |
| 2026-12-01 | `o1`: the stop document gives the check of a gate that has no attempt | e28ce0b7 | #319 | `landing fix` | found by the landing review after the run ended | no review tried a gate with no step attempt | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-01 | `i189b`: a retry at a killed-command pause of a concurrent map item starts no step session | e1ed851f | #189 | `landing fix` | found by the landing review after the run ended | no test took the path through a concurrent map item (KIL-B9) | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-01 | `i304`: the stored prompt, the judge's brief and the request reach the views whole | adc0aef0, bf1ff9a8, b5cdcc28 | #304 | `landing fix` | found by the landing review after the run ended | the tests built a view from whole text; the record had clipped it before | make possible in a run (#206, #344; none queued) |
| 2026-12-01 | `i306a`: WFM-AC4 links the right check and the name scan reads every engine skill | e63f82e7 | #306 | `landing fix` | found by the landing review after the run ended | no check holds a criterion's link to the check it means | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-01 | `i306a`: two checks the run dropped are back; the test reads the fixture's name | 7484cab3, f63f3cad | #306 | `landing fix` | found by the landing review after the run ended | no gate sees a test that a run removes | make possible in a run (#322: the review as a unit of the workflow) |
| 2026-12-01 | `i306a`: each known gap of the boundary spec names its own issue | 4babe6c7 | #306 | `landing fix` | the issues were opened at the landing | a run cannot open an issue for a gap it leaves | make possible in a run (none yet) |
| 2026-12-01 | `i306a`: the boundary record keeps the three rules no spec states | b02c34c8 | #306 | `landing fix` | found by the landing review after the run ended | no check compares a rewritten record with the rules it held | make possible in a run (#322: the review as a unit of the workflow) |

## What the ledger shows

Computed on 2026-12-04 over 96 rows (164 commits; 5 rows with no commit).

By kind:

- `landing fix`: 63
- `merge work`: 21
- `direct change`: 5
- `ci fix`: 2
- `record or doc`: 2
- `operator tool`: 2
- `regression fix`: 1

What the workflow or the loop lacked, grouped:

| Reason | Rows | Addressed by |
| --- | --- | --- |
| the loop's reviews did not see it (every gate and the independent review passed) | 30 | #322, #124 |
| tests bypass the real path (hand-built records, stand-ins, no live or recorded run) | 16 | #206, #344; no queued request |
| generated files and versions at merge (ids, change notes, stamps, run merges, the queue folder) | 17 | #322, #313 |
| a criterion the run cannot meet, or a review that cannot say "fix at landing" (stopped runs) | 11 | #402, #315 |
| no request was made (an owner's decision or operator work applied directly) | 8 | #276 (`rel1-releases-follow-tags`), #397; else none yet |
| a judge or check defect | 5 | #325 (landed), #287 (`i287`), #416, #417 |
| the base moved | 4 | #207, #291 |
| not analysed | 2 | - |
| a declared regeneration command that cannot renew its output (a stale diagram) | 1 | #430 |
| a second Python version | 1 | none yet |
| tests that depend on the machine's load | 1 | #288, #400 (`g1`) |

Requests written from this table on 2026-12-04 (the rows above are as they were; no verdict is changed; the counts in this paragraph are those of that day, 90 rows): `h2a-unmeetable-criterion` (#402) for the 11 rows of the stopped runs; `h1-tests-through-the-real-path` (#418, new) for the 16 rows of tests that bypass the real path; `h3-second-python-version` (#419, new) for the row of the second Python version; the umbrella `tasks/h2-landing-as-a-unit.md` (#322) with the drafts `h2b` (the 26 rows the reviews did not see) and `h2c` (the 15 rows of merge work); `h4-discovery-proposes-capability` (#420, new) from the analysis of MAP-B11.

Verdicts: `make possible in a run` 75, `conceptual: keep` 14, `undecided` 7.

`conceptual: keep`, 14 rows:

- 5: version numbers and change-note ids are assigned at merge by rule (one row a day or a landing); #322 would script the work, not move it into a run.
- 3: merging `main` or the trunk into a branch joins two lines of history, which no unit may do.
- 1: a test that fails only where two landings meet.
- 3: the owner's own acts (a release date, an accepted audit finding, triage labels).
- 2: operator tools outside the repository.

The three improvements that would remove the most hand changes:

1. The landing review as a unit of the workflow, with a way to say "fix at landing" and to amend or defer a criterion the run cannot meet (#322, #402): 41 rows (30 the reviews did not see, 11 from the two stopped runs).
2. A gate that asks for a test on the whole path (a real or recorded run, the loop child, a live check where one is declared) and refuses tests on hand-built records alone (#206, #344; no request queued): 16 rows.
3. One landing script for the merge-time duties (#322, with #313): 17 rows of merge work, most of them one row for many commits; the ids stay assigned at merge.

Each of the 63 landing fixes is input for the loop (#277): a finding the landing review made, to be compared with what the loop recorded for the same run.
