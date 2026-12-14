# Hand-off: n3c

## Problem

A grader trial of the improvement loop keeps no trace of the cases it lost: a patch that rewords a criterion or renames its id leaves the cases that label it unscorable for arm B, and they drop out of the pairs unseen. Its record holds no case-set digest, and the proposer's session gets the withheld `evals/` back as copied files only, so a link to a folder and an empty folder are lost, a link to a file comes back as a plain file, and a proposal is refused `evals_touched` for a change the session did not make. The spec now states the listing (count, case ids, reasons) in the record and in the output of `improve trial`, that the decision counts the pairs that exist and nothing else (the owner's answer), the digest of the cases arm A scores, and the faithful restore of `evals/` after the session.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B9, PCI-B10, PCI-AC10, PCI-AC11); the listing in the trial record and in the output of `improve trial` and its `--json`, with the reasons of JCL-B9 and JCL-B12, in the spec that owns the cases of a grader trial (PCI-B4)
- G2: `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B12, PCI-AC13); the digest is the one a calibration score records (JCL-B14) for the cases arm A scores; PRP-B18 names `case_set_digest` for a trial in general and stays as it is
- G3: `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B13, PCI-AC14); the rules the code already has (restore in failure too, restore before the patch is taken and before the proposal judge starts, a session's own file kept) are `tested` and the task adds links, empty folders and modes
- G4: `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B11, PCI-AC12); closed on the owner's answer a, with no decision record and no edit of `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B19 holds as it is)

## Uncertainties closed

- U1: Owner: a) listed, not counted. PCI-B11 states that a trial counts the pairs that exist and nothing else, so a listed case is no win, no loss and no tie and bars no decision; PRP-B19 is not edited
- U2: Answered: a path the session wrote under `evals/` keeps what the session wrote and the proposal is `refused` with `evals_touched` (PCI-B13, third scenario). Read in `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py`: lines 815-820 copy a held file back only where the destination does not exist ("never over a file the session wrote") and lines 599-601 refuse a proposal of the proposer or the loop that holds a path whose first part is `evals` in any letter case. Tested in `plugins/tempergraph/engine/tests/test_proposal_case_isolation.py`: lines 212-224 (a session writes a new path and a held path under `evals/`, both end `refused` with `evals_touched`) and lines 248-258 (a session that fails leaves every held file in place and no `.evals` folder beside the worktree)
- U3: Assumed: the listing is `unscorable` holding `count` and `cases`, each entry with `case` and `why`, the two keys that `pairs[]` and the calibration score's `skipped[]` already use (`plugins/tempergraph/engine/src/tempergraph/improve/trials.py` line 444, `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` lines 227 and 244); `why` is `invalid` or `labels_stale`, the two reasons that a patch to criteria can produce; the output of `improve trial` gives the number and each id with its reason and its wording is the plan's; `--json` prints the record as it does today (`plugins/tempergraph/engine/src/tempergraph/cli/improve.py` lines 922-928). No file states these names: a search of the whole repository for "unscorable" finds only the triage note, and the reading findings of this run found no listing field of a trial in `docs/specs` or in `improve/*.py`. If wrong: the names change in PCI-B9, PCI-B10, PCI-AC10 and PCI-AC11, in the writer of the record and in the tests that read them; no other document names them

## Changed documents

- `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md`: new behaviours PCI-B9 to PCI-B13 and criteria PCI-AC10 to PCI-AC14; the Purpose gains one clause that names them, `Depends on` gains PRP-B19, JCL-B12 and JCL-B14 in its two existing rows, and `Does not own` gains two rows (how a trial counts pairs, and when a case is invalid or a label stale and what a case-set digest covers). PCI-B1 to PCI-B8 and PCI-AC1 to PCI-AC9 are not edited
- `docs/tasks/n3c.handoff.md`: this note

## Decisions

- U1: answered a (listed, not counted)
- G4: answered a (listed, not counted)
- No decision record is written: the one owner decision of the note is closed on the owner's answer in PCI-B11, and no other gap is `decision needed`. Whether a listed case should count as a loss or bar `shown_better` stays the owner's later question (Q67 of the review note); it is not built, asked again or graded in this run
- The triage note's A1 to A4 are taken as written. A3: the digest is the calibration digest (PCI-B12). A4: the design is not binding, so PCI-B13 states the end state of `evals/` only and no mechanism
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (199 bytes free), `plugins/tempergraph/docs/specs/judge-calibration.spec.md` and `plugins/tempergraph/docs/specs/README.md` are not edited: PRP-B18 names `case_set_digest` for a trial and PRP-B19 counts pairs, and neither is false once PCI-B9 to PCI-B12 are stated; JCL-B9, JCL-B12 and JCL-B14 are linked and not changed; the index line of the PCI spec (README line 42) is still true
- PCI-B4 is not edited: it fixes the labels and the fixture both arms are scored against, and PCI-B9 states what is listed when the patched gate cannot use those labels
- The listing is stated for a trial that is recorded; a trial refused for want of any scorable case is left to the plan (see Left to the plan)

## Architectural behaviours

- EWB-B2: met. The new and changed lines name no workflow, package, setting or unit of any package; `unscorable`, `count`, `cases`, `case` and `why` are fields of an engine record, and none of the manifests under `plugins/` holds one of them as a key
- EWB-B6: met. The need is stated as two mechanisms of the improvement loop for every package that has an `evals/` folder, what a grader trial records of the cases it scored and what the proposer's session leaves of the folder, with no declaration of one workflow

## Inferred behaviours

- PCI-B13, third scenario (a path the session wrote under `evals/` keeps its bytes and the proposal is `refused` with `evals_touched`): criterion 3 says only that nothing the session wrote is overwritten; tested in `plugins/tempergraph/engine/tests/test_proposal_case_isolation.py` (lines 212-224), read in `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 599-601, 815-820)
- PCI-B9, the two reasons and their first two scenarios (`invalid` when a label names a criterion the patched gate no longer declares, `labels_stale` when every label of the case is stale): the criterion names the reasons and not their conditions; read in `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 218-247: the check for an undeclared criterion runs first, a stale label leaves its case's other labels current, and only a case with no current label is `labels_stale`), stated by JCL-B9 and JCL-B12
- PCI-B10, third scenario (a trial that lists no case gives an output that names none): derived from criterion 4, which keeps the output of a trial whose cases all stay scorable as it is
- PCI-B11, second scenario (7 pairs and 3 listed cases end `not_shown` with `too_few_pairs`): PRP-B19 (the minimum of 8 non-tied pairs), read in `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 119-122)

## Open questions

- None

## Left to the plan

- U4 (Detail), a trial in which no case is lost: PCI-B9 is stated for a trial that lists a case, and its third scenario says only that no case is listed when the patch changes no criterion text and no id; whether the record then holds no `unscorable`, an empty one or a `count` of 0 is the plan's to choose and pin. Criterion 4 keeps the record and the output of a trial whose cases all stay scorable "as on the base", which reads as no key and an unchanged line (`plugins/tempergraph/engine/src/tempergraph/cli/improve.py` lines 761-763)
- U4 (Detail), a trial with no case to score: `cal.score` raises `CalibrationError` when `usable` returns no case (`plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` lines 575-576) and `trial_grader` turns it into `TrialRefused` (`plugins/tempergraph/engine/src/tempergraph/improve/trials.py` lines 428-429), for arm A and for arm B alike. A patch that leaves arm B no scorable case (it renames the only criterion the labels name) is therefore refused with the gate's "no reviewed calibration case" message, no record is written and nothing is listed. PCI-B9 covers a trial that is recorded; the plan decides whether that refusal names the cases and their reasons or a record with no pair is written, and pins it
- U5 (Detail), the cases "it used": PCI-B12 says "the cases arm A scores", the first list that `usable` returns (`calibration.py` lines 218-247); a case already unusable before the patch (`candidate`, `invalid`, `fixture_changed` or `labels_stale` for arm A's own gate) is in no digest and is not listed under PCI-B9, as it is in no score either
- U3 (Detail of the output): the spec requires that the output of `improve trial` gives the number of listed cases and each case id with its reason; the wording and the place on the line (`cli/improve.py` lines 761-763) are the plan's. `--json` prints the whole record (`_out`, lines 922-928), so it carries `unscorable` once the record does
- The shape of an entry: a skipped entry of `usable` also holds `criteria`, the label criterion ids, for `invalid` and `labels_stale` (`calibration.py` lines 227 and 244); PCI-B9 names `case` and `why` only, so whether `criteria` is carried is the plan's. The order of `cases` is not stated (`pairs` are in case id order, `trials.py` line 446)
- Where the listing and the digest are read: the n3 tests replace `cal.score` with a stub that returns neither `case_set_digest` nor `skipped` (`plugins/tempergraph/engine/tests/test_proposal_case_isolation.py` lines 281-289) and must pass unchanged (criterion 4). Reading both from `cal.usable` and `cal.case_set_digest` of arm A's and arm B's specs, the calls `score` makes itself (`calibration.py` lines 574 and 616), leaves them alone. Arm B's `registered_root` is its own temporary copy (`plugins/tempergraph/engine/src/tempergraph/package/held.py` lines 205-218), into which the live `evals/` is copied (`trials.py` lines 417-421)
- Existing tests that pin the absence of a field (criterion 4): a search of `plugins/tempergraph/engine/tests/` for `trial_grader` and `label_agreement(` finds only `test_proposal_case_isolation.py` (lines 296 and 316-330), which reads `pairs`, `a` and `b`; the plan searches again for a test that pins the key set of a grader record, and lists each test it changes in the report with its reason
- The same pair set as for a patch that changes neither (criterion 1): read as the cases arm A scores that arm B can also score being paired and the cases the patch makes unscorable being listed; PCI-AC10 pins it for the cases that hold no label of a changed criterion, and the next line says why a case with some stale labels is not in that claim. The plan may sharpen the fixture
- A case with some stale labels stays scorable for arm B on its current labels only (`calibration.py` lines 235-246) while arm A's share is over all its labels (`trials.py` lines 427 and 439-440), so its pair compares shares over different label sets; it is not listed and no behaviour is written, since JCL-B12 leaves the case's other labels current. A suspected inconsistency, a candidate issue for the owner and no part of this request
- A case that only arm B scores (a patch that declares a criterion a label names, or restores a text a label's digest holds) is in no pair (`set(a) & set(b)`, `trials.py` line 446) and PCI-B9 does not list it, since arm A does not score it
- The fixture of criterion 3: the proposer's worktree is made from `HEAD` (`plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` line 787) and git tracks no empty folder, so a worktree made from `HEAD` holds none unless something other than the checkout makes it; the plan decides how the fixture gets an empty folder into the worktree before the session ends, or says in the report why none can exist. PCI-B13 states the rule for every entry; a link and an executable bit are tracked by git and can be committed, as `add_cases` commits its cases (`test_proposal_case_isolation.py` lines 152-164)
- A session that makes `evals` a regular file or a link: the base `finally` would raise on `dst.parent.mkdir` or copy the held files through the link (`docs/tasks/n3.review.md` finding 2). PCI-B13 says a path the session wrote keeps what the session wrote and PCI-B1 refuses a patch that holds it, so the outcome to pin is a recorded `refused` with `evals_touched`, not an exception, and no write outside the worktree. A move of `evals/` that fails partway is the same family (the `try` now covers it, `proposals.py` lines 809-812)
- A package folder spelled `Evals` or `EVALS`: the proposer's hold tests the lowercase name (`proposals.py` line 808) and `package_digest` compares the first part exactly (line 544), while PCI-B1 reads it in any letter case (lines 599-601) and PCI-B5 covers the analysis only; PCI-B13 is stated for the package's `evals/` and no behaviour is written for another spelling in the proposer's session
- Other surfaces of the trial: `result_text` (`trials.py` lines 460-477) builds the PRP-B25 comment with no listing, and no criterion asks for one; the guide `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (lines 129 and 142) describes `improve trial` and the result comment, and the plan checks it against the CLI after the change
- The change note and the report: one note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` (group `Improvement loop`, a human `line` of at most 25 words, `proof` PCI-AC10 to PCI-AC14); each new test names the id of the behaviour it proves; the base-commit proof of the MUST-FAIL clauses is made at the landing review (start note of the task, 2026-12-14), so the report says by reading the base code why each new test fails there

## Reach

- `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 742-764, 922-928): prints the line of `improve trial` and its `--json`; the task's likely files do not name it, and criterion 1 asks the output to show the listing, so the human line changes here
- `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (lines 174-193): the loop trials a drafted grader proposal through `trl.trial`, sets the author, saves the record again and posts the result comment, so the new keys reach a record the loop saves with no change there
- `plugins/tempergraph/engine/src/tempergraph/improve/bench.py` (lines 384-403) and `plugins/tempergraph/docs/specs/eval-suites.spec.md` (line 186, EVS-B28): `evals bench report` decides with the same `decide` and no guard on the cases both setups completed; this request leaves the count rule as it is, so both are untouched, and a later change to how a listed case counts would reach them only if `decide` itself changes
- `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 266-269, 460-477): `noise_floor` matches `aa` records by `kind`, workflow and digest only, and a grader trial keeps its fixed `unknown`; `result_text` builds the PRP-B25 comment from the record
- `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 897-918): the staleness of an accepted state compares the same `case_set_digest`; unchanged
- `plugins/tempergraph/engine/src/tempergraph/package/held.py` (lines 205-218): `registered_root` of a spec that is no held copy is its own folder, which is why arm B's `usable` reads the `evals/` copied into its temporary copy

## Reading list

- `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B1, PCI-B4, PCI-B9 to PCI-B13, PCI-AC4, PCI-AC10 to PCI-AC14): the behaviours the plan implements and tests
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B5, PRP-B18, PRP-B19, lines 100-125): the grader trial, the record and the decision rule; not edited, 199 bytes free
- `plugins/tempergraph/docs/specs/judge-calibration.spec.md` (JCL-B9, JCL-B12, JCL-B14, lines 26-30, 50-54, 74-78): invalid cases, stale labels, the score and its digest
- `plugins/tempergraph/docs/adr/paired-trial-on-a-fixed-case-set.adr.md` (Decision): the rule on out-of-sample non-tied pairs that PCI-B11 leaves as it is
- `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 101-125, 324-356, 399-453, 460-477): `decide`, the dispatch of a grader trial, `trial_grader` and the comment text
- `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 211-252, 563-622, 637-638): `usable`, the digest, `score` and `_klass`
- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 524-547, 595-601, 779-830): `apply_patch`, the digest, the `evals_touched` refusal and the proposer's hold and restore of `evals/`
- `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 742-764, 922-928): the `improve trial` verb and its output
- `plugins/tempergraph/engine/src/tempergraph/package/held.py` (lines 205-218): the root a case is read from
- `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (lines 174-193): the loop's trial call
- `plugins/tempergraph/engine/tests/test_proposal_case_isolation.py` (lines 152-258, 261-330, 351-368): the nearest tests and fixture helpers (`add_cases`, `evals_bytes`, `write_cases`, `judge_says_met`, `grader_trial`) and the CLI-driven refusal
- `plugins/tempergraph/engine/tests/test_proposals.py` (lines 29-71, 450): the fixtures `CLUSTER`, `RULE`, `git`, `pkg`, `patch`, `PROMPT` and `fake_runner`
- `plugins/tempergraph/engine/tests/test_loop_issues.py` (lines 738-766): a test that runs `improve trial --json` through the CLI with the arm runner replaced
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` (lines 284-290): the shape of an `Improvement loop` note
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (lines 129, 142): the guide to keep true to the CLI
- `docs/tasks/n3.review.md` (finding 2, line 6): the hazard of a session that makes `evals` a file or a link
- `docs/tasks/n3.handoff.md` (Left to the plan, line 56): the earlier note that a reworded criterion can leave a case out of the pairs
