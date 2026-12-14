---
task: n3c
complexity: complex
status: in-progress
specs: [plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md, plugins/tempergraph/docs/specs/improvement-proposals.spec.md, plugins/tempergraph/docs/specs/judge-calibration.spec.md]
---

# Plan: a grader trial keeps its case set and says what it lost

## 0. Hand-off

- Triage note: `docs/tasks/n3c.triage.md`; hand-off: `docs/tasks/n3c.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B1, PCI-B4, PCI-B9 to PCI-B13, PCI-AC1, PCI-AC4, PCI-AC10 to PCI-AC14), `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B5, PRP-B18, PRP-B19; read through the hand-off, not edited), `plugins/tempergraph/docs/specs/judge-calibration.spec.md` (JCL-B9, JCL-B12, JCL-B14; read through the hand-off, not edited), ADR `plugins/tempergraph/docs/adr/paired-trial-on-a-fixed-case-set.adr.md` (the count rule stays; PCI-B11 only says what is counted)
- Extra files opened beyond the reading list, and why: `plugins/tempergraph/engine/tests/fixtures/packages.py` (the fixture gate has two criteria, `rn-sections` and `rn-faithful`, which decides how the fixture gets a case that holds no label of a changed criterion), `plugins/tempergraph/engine/tests/test_cli.py` lines 36-49 (the `cli` helper registers the executor passed to it, so `improve trial` of a grader proposal runs with a stand-in registered), `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` lines 1040-1064 (the shape and the next id of a note), `tempergraph.commands.json` (declared commands), and a search of the tests for what names the files the rows change.
- Why this design: the listing and the digest are read from `cal.usable` of arm A's and arm B's specs and `cal.case_set_digest` of arm A's usable cases, which `trial_grader` already reads for its labels. A test that replaces the scoring call `cal.score` with a fixed result that holds neither field (as the n3 tests do) then leaves them alone, and the digest is the one `score` records because it is the same function over the same list. The decision call `decide(pairs, [])` is not touched, so a listed case is counted nowhere (PCI-B11, owner answer a). The restore of `evals/` becomes one helper in `proposals.py` that puts the held folder back by rename and merges entry by entry where the session wrote its own `evals/`; no mechanism is fixed by the spec (A4).
- Left to the plan, settled:
  - U4, no case lost: the record holds no `unscorable` key and the output line is as on the base (R1, R6; row 1.3 pins it as AC 4).
  - U4, arm B scores no case at all: `cal.score` raises and `trial_grader` refuses as on the base; the refusal, its message and "no record" stay (R6). No row changes it; the fixtures keep a third criterion so that no fixture patch leaves arm B with nothing.
  - U5: the digest and the listing cover the cases arm A scores only; a case unusable before the patch (`candidate`, `fixture_changed`, `invalid`, `labels_stale` for arm A) is in neither (rows 1.1, 1.4).
  - U3: the output line adds `, <n> unscorable: <case> (<why>), …` after the counts, only when `unscorable` is in the record (R2, rows 1.5, 1.7). Entries hold `case` and `why` only, sorted by case id as `pairs` are; `criteria` is not carried (R1).
  - Where listing and digest are read: from `cal.usable`, as above (R1, R4). Existing tests that pin the absence of a field: a search of the tests for `trial_grader`, `label_agreement(` and `tg-trial` finds only `tests/test_proposal_case_isolation.py` (reads `pairs`, `a`, `b`); no existing test changes.
  - The fixture of criterion 3: git tracks no empty folder, so row 2.1 wraps `tempergraph.git.git` (imported inside `propose` at call time) to make the empty folder in the worktree's package folder right after `worktree add`; links and the executable bit are committed.
  - A session that makes `evals` a file or a link: row 2.1 pins a recorded `refused` with `evals_touched` and no write outside the worktree; row 2.2 makes the helper skip a destination that is no real folder (R5).
  - A case that only arm B scores, a case with some stale labels (suspected inconsistency of arm A's share over all labels against arm B's over current ones), a folder spelled `Evals`, and `result_text` (PRP-B25): no criterion or behaviour asks for a change, so no row; the inconsistency is a candidate issue for the owner and is reported by the code step, not fixed.
  - The base-commit proof of the MUST-FAIL clauses is made at the landing review (triage out of scope); the code report says by reading the base code why each new test fails there: no `unscorable` and no `case_set_digest` key is written (`trials.py` lines 412-449), and the restore copies `is_file()` entries only (`proposals.py` lines 815-820).
- No production code is replaced by a placeholder and no requirement is cut down: rows 1.6, 1.7 and 2.2 build the whole behaviour of R1 to R5 in the engine's own code. Where a test row says that the scoring call is replaced by a fixed result, only the model call is replaced inside the test, and the test drives the real `trial_grader`, `improve trial` and `propose` code around it (the engine's tests run offline, so no test reaches a model).
- Tests that name a file a row changes or carry a spec id and are not listed by name run in the full suite named under Verification: `tests/test_answer_docs.py`, `tests/test_hold_filing_guide.py`, `tests/test_improving_guide_reports.py`, `tests/test_loop_issue_cap_guide.py`, `tests/test_loop_issues.py`, `tests/test_pause_findings_at_final_exit.py` (the guide), `tests/test_proposal_case_isolation.py`, `tests/test_analysis_case_isolation.py`, `tests/test_propose_caller_kind.py` (PCI ids), `tests/test_spec_budget.py`, `tests/test_spec_form.py`, `tests/test_contract_tables.py` (specs folder), and the change-note tests (`tests/test_release_content.py`, `tests/test_version_places.py`). The full suite is the one pytest command so that none is left out.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A grader trial's record holds `unscorable` (`count`, and `cases` each with `case` and `why` of `invalid` or `labels_stale`) for each case arm A scores and the patch leaves arm B unable to score; the pairs are the cases both arms score, from the package before the patch | PCI-B9, PCI-AC10, PCI-B4 |
| R2 | AC 1 | `improve trial` shows the number of listed cases and each case id with its reason, `--json` prints the record with `unscorable`, and a trial that lists none names none | PCI-B10, PCI-AC11 |
| R3 | AC 1 | The decision counts the pairs that exist and nothing else: a listed case is no win, loss or tie and bars no decision (listed, not counted, owner answer a) | PCI-B11, PCI-AC12 |
| R4 | AC 2 | A grader trial's record holds `case_set_digest` of the cases arm A scores before the patch, equal to the digest a score of the gate records for them, equal across patches of one package state and different after a relabel | PCI-B12, PCI-AC13 |
| R5 | AC 3 | After the proposer's session, finished or failed, the package's `evals/` in the worktree is as before the session (bytes, mode, links as links, empty folders), and a path the session wrote keeps what the session wrote | PCI-B13, PCI-AC14 |
| R6 | AC 4 | Everything else is as on the base: a trial whose cases all stay scorable has the record and output it had, producer trials and refusals are unchanged, and no existing assertion changes | PCI-B1, PCI-B4, PCI-AC1, PCI-AC4 |
| R7 | AC 1, AC 2, AC 3 | The guide of the improvement loop and the release's change note state the listing, the digest and the restored `evals/` | PCI-B9, PCI-B10, PCI-B12, PCI-B13 |

## 2. Phases

### Phase 1: A grader trial lists what it lost and records its case set

Goal: `trial_grader` writes `unscorable` and `case_set_digest`, and `improve trial` shows the listing.
Weight: heavy (large-context)

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `plugins/tempergraph/engine/tests/test_grader_trial_case_set.py` | PCI-AC10 | New file. A fixture package whose gate holds a third criterion (outcome.json written before the trial, uncommitted as `write_cases` does) and reviewed cases with labels that carry `criterion_digest`: one whose every label names `rn-faithful`, one whose label names `rn-sections`, one whose label names the third criterion, and one in state `candidate`. `trial_grader` of a person's patch that (a) rewords `rn-faithful`, (b) renames the id `rn-sections` (with the matching `docs/specs/draft.spec.md` line if `record` needs it to draft), (c) does both, lists the first case `labels_stale`, the second `invalid`, both in (c), with `count` and entries holding `case` and `why` only, sorted by case id; the case of the third criterion is in a pair in each, the candidate case is in no pair and not listed, and the pair set equals that of a patch that edits only the judge brief and lists nothing. The test replaces the scoring call `cal.score` with a fixed result that holds neither `skipped` nor a digest (as `judge_says_met` does), so the listing is read from `cal.usable`; the real `trial_grader` runs around it. No existing test pins a field of a grader record. | ✓ 2026-12-14 |
| 1.2 | test | R3 | `plugins/tempergraph/engine/tests/test_grader_trial_case_set.py` | PCI-AC12 | Same file. The test replaces the scoring call `cal.score` with a function whose judged statuses follow the arm's own `judges/draft.md` (the patch adds a marker line, so arm A judges against the label and arm B with it). With 10 reviewed labelled cases and a patch that rewords the criterion two of them label, the trial ends `shown_better` with `counts` of 8 wins and no loss or tie, the two cases listed and in no count; with 10 cases of which 3 are lost and 7 are won pairs it ends `not_shown` with `too_few_pairs`. | ✓ 2026-12-14 |
| 1.3 | test | R6 | `plugins/tempergraph/engine/tests/test_grader_trial_case_set.py` | AC 4 | Same file, test named and commented `AC 4`: a grader trial of a patch that changes neither a criterion text nor an id has no `unscorable` key, the pairs of every case arm A scores, `kind`, `noise_floor` `unknown` and the keys it had on the base plus `case_set_digest` only; a producer trial's record (`trl.trial` with `fake_runner`) holds no `unscorable` and no new key; the arm that scores no case at all still ends in `TrialRefused` with no record. | ✓ 2026-12-14 |
| 1.4 | test | R4 | `plugins/tempergraph/engine/tests/test_grader_trial_case_set.py` | PCI-AC13 | Same file. Two person patches to one package state, one of which edits a case under `evals/`, write the same `case_set_digest`; after one case is relabelled the next record's digest differs; each equals the `case_set_digest` that the replaced scoring call records over the same cases (the replacement returns `cal.case_set_digest` of `cal.usable`, as `score` does, for the unpatched package) and `cal.case_set_digest(cal.usable(spec, gate)[0])`; a `candidate` case is in none. | ✓ 2026-12-14 |
| 1.5 | test | R2 | `plugins/tempergraph/engine/tests/test_grader_trial_case_set.py` | PCI-AC11 | Same file. Through the `cli` helper of `tests/test_cli.py` with a registered test executor, `cli_improve._host` replaced by a `MemoryCodeHost` and the scoring call replaced by a fixed result as in row 1.1: `improve trial <proposal>` of the patch that lists two cases prints the number 2 and each case id with its reason, `--json` prints the record with `unscorable` of `count` 2 and both cases, and the same command on the patch that lists none prints no case as unscorable. | ✓ 2026-12-14 |
| 1.6 | code | R1, R3, R4, R6 | `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` | | In `trial_grader`, keep both lists of `cal.usable(arm_spec, gate)` for each arm. Write `case_set_digest` (`cal.case_set_digest` of arm A's usable cases) in every recorded grader trial. When a case of arm A's usable list is in arm B's skipped list with `why` `invalid` or `labels_stale`, write `unscorable` `{"count": n, "cases": [{"case", "why"}, …]}` sorted by case id; write no key when none. Pairs, `decide(pairs, [])`, the refusal on `CalibrationError`, producer trials, `noise_floor` and `aa` stay as they are. No other test constructs a grader record by position. | ✓ 2026-12-14 |
| 1.7 | code | R2 | `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` | | In the `trial` action, append `, <n> unscorable: <case> (<why>), …` to the human line after the counts when the record holds `unscorable`; the line is unchanged otherwise. `--json` already prints the whole record through `_out`. | ✓ 2026-12-14 |

### Phase 2: The proposer's session leaves `evals/` as it found it

Goal: the worktree's `evals/` holds every file, link, empty folder and mode it held before the session, in failure too.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 2.1 | test | R5 | `plugins/tempergraph/engine/tests/test_proposer_evals_restore.py` | PCI-AC14 | New file reusing `session`, `add_cases`, `judge_block` and the `repo`/`pkg` fixtures of the nearest tests. A package whose committed `evals/` holds a link to a file, a link to a folder and a file with its executable bit, and an empty folder made in the worktree by a wrapper of `tempergraph.git.git` right after `worktree add`. (1) `prp.propose` with a session that edits only a brief: `drafted`, the patch holds no path under `evals/`, and the package folder the proposal judge is given and the worktree after the session hold the same entries (links read with `readlink`, mode, bytes, empty folder). (2) A session that raises: every entry is back and no `*.evals` folder is left beside the worktree. (3) A session that writes a file under `evals/` and one that overwrites a held file: the session's bytes stay and the proposal is `refused` with `evals_touched`. (4) A session that replaces `evals` with a link to a folder outside the worktree: the proposal is recorded `refused` with `evals_touched` and nothing is written in that folder. | ✓ 2026-12-14 |
| 2.2 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` | | Replace the `is_file()`/`copy2` loop in the `finally` of `propose` with a helper that puts the held folder back: when the worktree's `evals` does not exist the held folder is renamed into place whole (links, empty folders and modes kept); when it exists as a real folder the helper merges entry by entry without following links, moves each held entry where nothing exists and recurses into a folder present on both sides; where the session wrote a path, or `evals` or a part of its path is a link or a file, the session's path is left as it is and nothing is written through a link. A held folder that is missing (a failed move) is tolerated, and the held folder, the reading folder and the judgements folder are removed as before. Refusals, the diff, the judge and `package_digest` are unchanged; no existing test pins the old loop (the tests of `test_proposal_case_isolation.py` assert end states only). | ✓ 2026-12-14 |

### Phase 3: The guide and the change note

Goal: the guide and the release's change note say what Phases 1 and 2 build.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 3.1 | docs | R7 | `plugins/tempergraph/docs/guides/improving-workflows.guide.md` | | In the paragraph on `improve trial` (line 142) say that a grader trial scores both arms on the cases the package held before the patch, records `case_set_digest` and `unscorable` (the number and each case id with `invalid` or `labels_stale`), shows them in its output and `--json`, and counts the pairs that exist only; in the `improve propose` paragraph (line 136) say that the proposer's session is given no `evals/` and that the folder is put back as it was, links, empty folders and modes included, in failure too. The sentences are true to the CLI and keep the lines the guide tests read. | ✓ 2026-12-14 |
| 3.2 | docs | R7 | `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` | | Add the note `E0.12.0-48` after `E0.12.0-47`: audience `operator`, kind `changed`, surface `cli`, a `subject`, `detect` empty, `migrate` action `none` with a reason (no setting or declaration changes; trials recorded before have no new key), `proof` PCI-AC10 to PCI-AC14, a human `line` of at most 25 words, group `Improvement loop`, and a `note` that states the listing, the digest and the restored `evals/` (PCI-B9 to PCI-B13). | ✓ 2026-12-14 |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_grader_trial_case_set.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 2 | `plugins/tempergraph/engine/tests/test_grader_trial_case_set.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 3 | `plugins/tempergraph/engine/tests/test_proposer_evals_restore.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 4 | `plugins/tempergraph/engine/tests/test_grader_trial_case_set.py` | `cd plugins/tempergraph/engine && python -m pytest` |

## 4. Docs to update

- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: it describes `improve trial` (line 129, 142) and `improve propose` without the listing of unscorable cases, the digest or what the proposer's session leaves of `evals/`; the guide is kept true to the CLI
