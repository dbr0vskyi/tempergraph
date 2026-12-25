---
task: dc1
complexity: complex
status: in-progress
specs: [plugins/tempergraph/docs/specs/loop-event-reports.spec.md, plugins/tempergraph/docs/specs/loop-cause-identity.spec.md, plugins/tempergraph/docs/specs/loop-issues.spec.md, plugins/tempergraph/docs/specs/cause-bindings.spec.md, plugins/tempergraph/docs/specs/cause-prebinding.spec.md, plugins/tempergraph/docs/specs/loop-seen-again-comment.spec.md, plugins/tempergraph/docs/specs/loop-overlapping-filings.spec.md, plugins/tempergraph/docs/specs/loop-mute-listing.spec.md, plugins/tempergraph/docs/specs/loop-filing-preview.spec.md, plugins/tempergraph/docs/specs/loop-own-proposals.spec.md, plugins/tempergraph/docs/specs/loop-filing-state.spec.md, plugins/tempergraph/docs/specs/loop-issue-cap.spec.md, plugins/tempergraph/docs/specs/loop-analysis-result.spec.md, plugins/tempergraph/docs/specs/loop-report-fields.spec.md, plugins/tempergraph/docs/specs/loop-report-conditions.spec.md, plugins/tempergraph/docs/specs/loop-held-findings.spec.md, plugins/tempergraph/docs/specs/artifact-lens.spec.md, plugins/tempergraph/docs/specs/self-improvement.spec.md, plugins/tempergraph/docs/specs/judge-fault-findings.spec.md, plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md, plugins/tempergraph/docs/specs/runs-without-a-final-exit.spec.md, plugins/tempergraph/docs/specs/environment-causes.spec.md]
---

# Plan: one report for one event, a cause named by what failed, no sighting held back

## 0. Hand-off

- Triage note: `docs/tasks/dc1.triage.md`; hand-off: `docs/tasks/dc1.handoff.md`
- Specs read: the reading list of the hand-off. Code is under `plugins/tempergraph/engine/src/tempergraph/`, tests under `plugins/tempergraph/engine/tests/`.
- Opened beyond the reading list, and why: `improve/kept_findings.py` and `improve/artifact.py` (where a cited standard can get its key id), `improve/child.py` and `improve/held.py` (callers that key by fingerprint), `engine/tests/conftest.py` (where a test can point the cause hold's folder), `durability/lock.py` (how a hold opens its file), `.github/check-versions.py` (the version command), the guide and the tests that pin its words.
- Why this design: the rules get small modules of their own beside `improve/filing.py`, which stays the one decision of a filing, a dry run and the preview. What can be derived from stored findings and run logs is derived, so findings, entries and records made before the change keep their meaning.

**Design by phase** (module paths under `improve/`):

- Phase 1. New `cause_ids.py`: key ids, cause key, issue matching, the count filter. Key ids are the union of `failed`, `check_id`, the keys of `criteria`, `named`, `criterion` and `standard`; none when the cause's detail already names each (the criterion causes and `defect:<kind>:<criterion>`). `filing.cause_key` keeps its name and gives the old digest for a finding with none. Fingerprints are unchanged, so result rows, outbox entries and the report ledger tell reports apart by fingerprint and `cause_key` (a digest; no id or path is added to a record). A keyed entry also keeps its keyless cause key. CID-B3's three tiers apply to keyed findings alone; a finding with none keeps ISS-B7 (its fingerprint line first, whatever cause line the issue holds). `filing._companions` stays only as the JFF-B13 match: a catch-all's key ids are its `named` criteria.
- Phase 1, counts. Key ids are computed from stored finding fields, so old lines need no migration. A `loop_judged` answer gets the key ids of its thread's latest finding of that fingerprint at or before it; its record format stays. `child.py` merges a thread's `resume_no_progress` ids only within one set of key ids. `held.py` compares cause keys.
- Phase 1, artifacts. `artifact.observations` adds to a cited standard a digest of the cited line's text (no text kept); its key id is `<file>#<digest>`. `kept_findings` records one finding per unit, category and cited criterion or standard. Corroboration stays per unit and category (ALN-B35), so observations that cite different standards corroborate each other.
- Phase 2. New `running_comment.py`: the record, the figures and the body. The record is read by repository and issue number; an entry of the old shape (keyed by cause key, holding `number`) is read as that issue's, with since when taken from the next sighting. Comments are read when the record names one for the issue. A waiting write holds the whole state; a new sighting starts from the highest count among the record and waiting writes, and a waiting first comment whose issue has since got one becomes an edit (SAC-B10 applies). `comments_by_day`, `comments_today`, the parameter `seen_again.max_per_issue_per_day` and every `comment_capped` write go; old report rows with that reason are still listed. A dry run records an edit as `would_comment` (LFS-B8) with a `comment` draft (LFS-B12), in place of `would_edit`. A waiting create that becomes a comment uses the same comment. When the read of a recorded comment fails, the sighting waits as an edit of that comment and delivery decides it (SAC-B5, SAC-B8, SAC-B10): it stays while the comment cannot be read and becomes an added comment when the comment is gone. The `comments_unreadable` record goes.
- Phase 3. A comment read also says whether the account has standing (owner, member or collaborator), a bot-classed one included; `codehost.py` and its memory host give it.
- Phase 4. New `events.py`: events, ranks, groups. `causes.derive` puts the event `seq` numbers on each finding (a session review finding takes those of its sessions' attempts) and `record.py` keeps them; a stored finding without them gets them by deriving its segment again from the run log. Artifact, cost, outcome, defect and escape findings have none. Every result row and waiting entry of a report keeps its events, side, workflow, repository and cause key; a follower adds its events. OEV-B5 reads them from the thread's loop logs and the outbox, and reads the state of the report's issue by number.
- Phase 4, followers. A follower of a waiting create is recorded `grouped` with no URL, its line added to the queued body and comment; a dropped create drops it. An unreadable binding leaves the group its one `binding_unreadable` record. In a dry run a follower of a would-be issue is a `would_file` record with the leader's draft.
- Phase 5. All causes are held before any read, in one folder of the machine that no user account, `HOME` or `TEMPERGRAPH_HOME` moves: `/tmp/tempergraph-loop-issue-cause` (on Windows the same name under `C:\ProgramData`). The folder is world-writable with the sticky bit; each lock file is empty, made readable by every account and opened read-only without following a link, so filings of two accounts share it. A new module constant names the folder, and an autouse fixture of `conftest.py` points it at a temporary one. The cap's locks stay where they are. A cause not held within the wait is queued as a create with `cause_held`, with no candidates. Why the hold failed for the two issues is in the Purpose of `loop-overlapping-filings.spec.md`.
- Phase 6 (U7). New `mutes.py`; sightings in `improve/muted-sightings.jsonl` of the state root (cause, repository, issue, close time, workflow version, units, time); the verb is `improve mutes [--json]`. A version is newer when no finding of the workflow recorded before the close holds it. A dry run keeps none.
- Phase 7. `prebinding.py` holds the field matching and order; `codehost.py` gains reads of closed issues without the loop's label and of open pull requests. `related` becomes a list of reference, source kind and field names; `searched` and `unread` join the record; `report_fields.py` declares every new published field.
- Phase 8. New `existing_work.py`, called by `autonomy.act`; a bound target is learned as filing learns it, with its kept binding and its `bound` record (BND-B7, BND-B8). Proposal records gain `cause_key` and what was found; a record without a key counts as the keyless one.
- Phase 9. `issue_context.py`, `filing.py` and `report_fields.py`.
- Phase 10. New `preview.py` and `improve preview [--json]`: the filing itself runs twice, over a code host overlay that reads through and keeps writes in memory (the second pass hides the loop's own issues) and over a temporary state root that starts with a copy of the bindings; no hold is taken. Threads go in time order, with recorded judge answers and no session. An old artifact finding is split by the kept observations of its thread's review (criterion, else standard file and line). The repository is the finding's, else the resolved workflow's, else the one the thread's loop log names; a thread that cannot be read is named.
- Phase 11. The next free note id in `data/changelog/0.14.0.json` at the base, for a user, `line` within 25 words and 200 characters.

**Tests that pin what changes** (each needs a row when the plan is expanded): `test_loop_issues.py`, `test_cause_bindings_run.py`, `test_cause_bindings_outbox.py`, `test_cause_prebinding.py`, `test_dry_run_drafts.py`, `test_dry_run_matches_filing.py`, `test_friction_replay.py`, `test_outbox_delivery.py`, `test_report_withheld.py`, `test_report_ledger.py`, `test_seen_again_comment.py` (also pins `would_edit`), `test_loop_child.py`, `test_loop_analysis_result.py`, `test_improve.py`, `test_loop_issue_cap_lock.py`, `conftest.py` (the hold's folder), `test_hold_filing_guide.py` (the guide's words and the parameter) and `test_loop_reporting_record.py` (the list of records gains the new one). The whole engine suite is run, so no test that globs the specs or names a changed file is left out.

**Left to the plan, with no requirement:** a `not a duplicate of #<n>` comment (next slice); two machines share no hold (ICAP-B17 is one machine); filings of different causes may each add a comment to one issue at once; a sentence about a bound cause stays after its closed issue is reopened; a source naming only a thread shares no field; held rows and `reports show` commands that differ only in key ids look alike (HLF-B8, LFR-B1); `improve filed` and `improve fix` stay by fingerprint; a waiting create is opened as queued; token candidates only choose whose comments are read. The open questions keep the answers the hand-off took.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A segment's send-backs, pauses and bare exit are events known by `seq`; a finding holds the events of the attempts, pause or exit it was made from, a spent budget joins its send-backs with its pause, and the named and catch-all findings of a pause are of one event | OEV-B1, OEV-B2, OEV-B3, JFF-B11 |
| R2 | AC 1 | Findings of one event that have the same side, workflow and target repository make one report under the leading finding, the others recorded `grouped` and named under `## Summary` or in the sighting; later findings follow it; a finding is routed by the questions in their one order, waiting creates included; findings, fingerprints and counts stay | OEV-B4 to OEV-B15, ISS-B16, ISS-B17, LRC-B14 |
| R3 | AC 2 | A finding's key ids are part of its cause key, its cluster and each count, held listing and reused judge answer; an artifact observation gives one finding per cited criterion or standard | CID-B1, CID-B2, CID-B4, CID-B6, ALN-B34, ALN-B35, ALN-B36, SIL-B2, SIL-B3, HLF-B3, HLF-B9, HLF-B12, FFD-B1, FFD-B7, FFD-B8, SIL-B49, ENC-B4 |
| R4 | AC 2 | Issues, mutes, bindings and proposals made without key ids meet the keyed causes, the two causes of a pause share an issue, and no issue is closed or rewritten | CID-B3, CID-B5, CID-B7, ISS-B7, JFF-B13 |
| R5 | AC 3 | A closed issue's newest counting comment that names a duplicate binds on any close reason, agents' marked comments included; a close that names none is read by its reason | BND-B1, BND-B2, BND-B5, BND-B14, BND-B15, BND-B17, ISS-B3, ISS-B4, ISS-B5 |
| R6 | AC 4 | Two filings of one cause on one machine leave one issue whatever their state roots and engine home folders; a cause that cannot be held waits, and issues are read after the holds | ICAP-B17, OVL-B1, OVL-B2 |
| R7 | AC 5 | Every sighting on any open issue is written on one edited running comment with since when, count, versions and units; a refused write waits; nothing is recorded `comment_capped` and the bound's parameter is gone | SAC-B1 to SAC-B11, ISS-B13, BND-B3, BND-B4, BND-B11, PBD-B4, PBD-B17, LFS-B8, LFS-B14, LFS-B17, ICAP-B9, LAR-B6 |
| R8 | AC 6 | Each sighting a mute holds back is kept; `improve mutes` and `report --loop` list each running mute and mark a newer version | MUT-B1, MUT-B2, MUT-B3, MUT-B4 |
| R9 | AC 7 | A new issue lists candidates by shared field from loop and other issues, open and closed, open pull requests and proposals, in order, with the fields, and says what was searched and not read | PBD-B2, PBD-B7, PBD-B10 to PBD-B16 |
| R10 | AC 8 | Before the loop drafts, a live proposal, an open pull request or another's open issue of the cause stops the draft, the loop's own issue is linked, the record says what was found, and a failed look drafts nothing | PRP-B23, LOP-B6, LOP-B17, LOP-B19, LOP-B20, LOP-B21 |
| R11 | AC 9, AC 11 | A report of a defect record's finding that holds no failed id writes no line that says a check failed it or a judge blocked it, names the criterion its cause names and writes its costs in USD with their words | LRF-B13, LRF-B15, LRF-B24 |
| R12 | AC 10 | `improve preview` decides the stored findings by the filing's own rules, writes nothing and prints the issues it would open, the issues it would have made and the issue each cause meets | PVW-B1 to PVW-B5 |
| R13 | AC 9 | Model-free tests against a memory code host cover each measured case, the change of the key with an old open issue, muted issue and binding, one pause with four findings, two filings at once, a refused edit and a canary over every new published line; none pins a change note id | OEV-AC2, CID-AC2, CID-AC3, BND-AC1, OVL-AC1, SAC-AC3, ISS-B10, BND-B4, OEV-B8 |
| R14 | AC 11 | The guide states the new rules, a change note says them to a user, and the specs stay within their budget | ISS-B13, BND-B1, MUT-B2, PVW-B1 |

## 2. Phases

### Phase 1: Key ids name the cause

Goal: two failing checks are two causes with their own count, mute, binding, issue and cluster, and an old issue still takes their sightings (R3, R4).
Weight: heavy (refactor)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R3, R4 | `plugins/tempergraph/engine/tests/test_loop_cause_identity.py` | CID-AC1, CID-AC2, CID-AC3, CID-AC5 | New file, memory code host: the key ids of each source and none when the cause names them; failed `a` and `b` open two issues that mute alone; a standard line keeps its id when moved; the three tiers of an issue without key ids, its mute and duplicate binding; a keyless finding unchanged; no close, reopen or body edit | ✓ 2026-12-25 | |
| 1.2 | test | R3 | `plugins/tempergraph/engine/tests/test_loop_cause_counts.py` | CID-AC4, CID-AC6 | New file: the pattern count, hold runs, judge answers (old `loop_judged` lines included), the reused answer of a thread, the thread count, the environment's machines and the held listing take the same key ids or none; backlog has one cluster for each; a keyless proposal counts as the latest | ✓ 2026-12-25 | |
| 1.3 | test | R3 | `plugins/tempergraph/engine/tests/test_artifact_cited_findings.py` | ALN-AC24 | New file: kept observations give one finding per unit, category and cited criterion or standard; a standard's id is its file with a digest of the cited line and holds no text; observations citing different standards corroborate each other | ✓ 2026-12-25 | |
| 1.4 | test | R4 | `plugins/tempergraph/engine/tests/test_judge_fault_matching.py` | JFF-AC8 | A catch-all whose key id is the named criterion alone, or none, shares the issue of either; one of another criterion does not; findings of one pause share an issue as before | ✓ 2026-12-25 | |
| 1.5 | code | R3, R4 | `plugins/tempergraph/engine/src/tempergraph/improve/cause_ids.py` | | New module: key ids from `failed`, `check_id`, keys of `criteria`, `named`, `criterion`, `standard` (none when the cause's detail names each), the cause key with and without them, the three-tier issue match of CID-B3, and the filter a count applies (CID-B4) | ✓ 2026-12-25 | |
| 1.6 | code | R3, R4 | `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` | | `cause_key` takes key ids (old digest for none); keyed findings match open and closed issues by CID-B3 and keep the keyless key, a binding kept under their own key; keyless ones keep ISS-B7; `_companions` stays only as the JFF-B13 match by key ids; `_pattern`, `_machines`, the thread count and `recorded_answers` (answers joined to the thread's latest finding of the fingerprint at or before them) count by key ids | ✓ 2026-12-25 | |
| 1.7 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/improve/artifact.py` | | `observations` adds to a cited standard a digest of the cited line's text, no text kept | ✓ 2026-12-25 | |
| 1.8 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/improve/kept_findings.py` | | `kept` and `record_artifact` record one finding per unit, category and cited criterion or standard, with `criterion` or `standard` on the finding; corroboration stays per unit and category | ✓ 2026-12-25 | |
| 1.9 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/improve/hold.py` | | `runs_seen` counts the findings of the same key ids or none | ✓ 2026-12-25 | |
| 1.10 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/improve/held.py` | | A held row is taken off, and holds merged, only for the same cause key | ✓ 2026-12-25 | |
| 1.11 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/improve/child.py` | | `recorded_judgements` reuses an answer only where it counts for the finding's key ids; `resume_no_progress` ids merge only within one set of key ids; `_latest` and the answers keep findings of one fingerprint with other key ids apart | ✓ 2026-12-25 | |
| 1.12 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` | | Key ids are part of a cluster's leading cause (CID-B6); a cluster with key ids and no proposal takes the latest one without them (CID-B7) | ✓ 2026-12-25 | |
| 1.13 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` | | `pick` reads a keyless proposal as the latest of a keyed cluster that has none | ✓ 2026-12-25 | |

### Phase 2: One running comment and no daily bound

Goal: every sighting on an open issue is counted on the loop's one comment there, a refused write waits, and nothing is held back by a count (R7).
Weight: heavy (many-tests)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R7 | `plugins/tempergraph/engine/tests/test_seen_again_comment.py` | SAC-AC1, SAC-AC2, SAC-AC3, SAC-AC5, SAC-AC6, SAC-AC7, SAC-AC8, SAC-AC9 | Restate for one comment on any open issue: since when, count, versions, units, causes; one added per report; record by repository and issue, old-shape entries read; refused, waiting and unreadable cases; `would_comment` with draft in place of `would_edit`; canary | ✓ 2026-12-25 | |
| 2.2 | test | R7 | `plugins/tempergraph/engine/tests/test_loop_issues.py` | ISS-AC12 | Five sightings on one day are all on the one comment and nothing says a comment was held back; the bound's parameter is not set anywhere | ✓ 2026-12-25 | |
| 2.3 | test | R7 | `plugins/tempergraph/engine/tests/test_cause_bindings_run.py` | BND-AC6 | Two causes on one target leave one running comment; drop the `comments_by_day` assertions; later sightings edit | ✓ 2026-12-25 | |
| 2.4 | test | R7 | `plugins/tempergraph/engine/tests/test_cause_bindings_outbox.py` | BND-AC10 | A waiting create of a bound cause is counted on the target's running comment, with no `comment_capped` | ✓ 2026-12-25 | |
| 2.5 | test | R7 | `plugins/tempergraph/engine/tests/test_cause_prebinding.py` | PBD-AC4, PBD-AC5 | Two causes pre-bound to one issue leave one comment counting both, with each cause's sentence at every edit | ✓ 2026-12-25 | |
| 2.6 | test | R7 | `plugins/tempergraph/engine/tests/test_dry_run_drafts.py` | LFS-AC8, LFS-AC14 | Drop the bound cases: a second cause and a duplicate target give `would_comment` with a `comment` draft, as the filing | ✓ 2026-12-25 | |
| 2.7 | test | R7 | `plugins/tempergraph/engine/tests/test_dry_run_matches_filing.py` | LFS-AC14 | An edit is a `would_comment` whose draft equals the text the filing sends; no `would_edit`, no bound | ✓ 2026-12-25 | |
| 2.8 | test | R7 | `plugins/tempergraph/engine/tests/test_friction_replay.py` | ISS-AC12 | The fourth exit comments, the fifth edits; the parameter is not read | ✓ 2026-12-25 | |
| 2.9 | test | R7 | `plugins/tempergraph/engine/tests/test_outbox_delivery.py` | ISS-AC15 | A waiting create that meets an open issue is counted on its running comment, within no bound; a second adds no comment | ✓ 2026-12-25 | |
| 2.10 | test | R7 | `plugins/tempergraph/engine/tests/test_report_withheld.py` | LFS-AC17 | No filing writes `comment_capped`; an old row with that reason is still listed | ✓ 2026-12-25 | |
| 2.11 | test | R7 | `plugins/tempergraph/engine/tests/test_report_ledger.py` | LFS-AC16 | Edited running comments leave `comment` rows on bound and pre-bound issues too | ✓ 2026-12-25 | |
| 2.12 | test | R7 | `plugins/tempergraph/engine/tests/test_loop_analysis_result.py` | LAR-AC4 | The analysis comment stays beside the running comment and is not counted, with no bound | ✓ 2026-12-25 | |
| 2.13 | test | R7 | `plugins/tempergraph/engine/tests/test_loop_issue_cap_lock.py` | ICAP-AC9 | Overlapping filings expect one issue and one comment with no bound involved | ✓ 2026-12-25 | ICAP-B17's one issue and one comment |
| 2.14 | test | R7 | `plugins/tempergraph/engine/tests/test_improve.py` | ISS-AC12 | Replace the parameter record test of the bound: `params.PARAMS` holds no `seen_again.max_per_issue_per_day` | ✓ 2026-12-25 | |
| 2.15 | test | R7 | `plugins/tempergraph/engine/tests/test_loop_child.py` | ISS-AC12 | Restate the three-exits test: one comment added and then edited, no `comment_capped` row, and `filing` has no `comments_by_day`, in place of the two day-count assertions | ✓ 2026-12-25 | |
| 2.16 | code | R7 | `plugins/tempergraph/engine/src/tempergraph/improve/running_comment.py` | | New module: the record by repository and issue number (old entries read, since when from the next sighting), the figures from record, waiting writes and this sighting, and the comment's body with each cause's sentence | ✓ 2026-12-25 | |
| 2.17 | code | R7 | `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` | | All sightings (own, bound, pre-bound, waiting create) use the running comment; comments read when the record names one; an unreadable recorded comment queues an edit that becomes an added comment when gone; a waiting first comment becomes an edit; remove `comments_by_day`, `comments_today`, `_comment_bound`'s bound, `comment_capped`, `comments_unreadable`; dry run writes `would_comment` with a `comment` draft | ✓ 2026-12-25 | |
| 2.18 | code | R7 | `plugins/tempergraph/engine/src/tempergraph/improve/child.py` | | Pass no `comments_today` to the filing | ✓ 2026-12-25 | |
| 2.19 | code | R7 | `plugins/tempergraph/engine/src/tempergraph/improve/params.py` | | Remove `seen_again.max_per_issue_per_day` | ✓ 2026-12-25 | |
| 2.20 | code | R7 | `plugins/tempergraph/engine/src/tempergraph/improve/reports.py` | | `comment_capped` stays only as a reason old rows are read with; no new row gets it | ✓ 2026-12-25 | |

### Phase 3: A named duplicate is honoured

Goal: a cause follows `duplicate of #<n>` after any close reason, from a person's or a marked agent's comment with standing (R5).
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 3.1 | test | R5 | `plugins/tempergraph/engine/tests/test_cause_bindings_host.py` | BND-AC11 | Each comment read also gives the author's standing (owner, member, collaborator), a bot-classed account included, from both hosts | ✓ 2026-12-25 | |
| 3.2 | test | R5 | `plugins/tempergraph/engine/tests/test_cause_bindings_run.py` | BND-AC1, BND-AC2, BND-AC13 | A naming comment binds on duplicate, not planned, completed and no reason; a marked agent's comment with standing binds; a loop comment or an unmarked bot does not; a close naming none is read by its reason | ✓ 2026-12-25 | |
| 3.3 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/improve/codehost.py` | | `issue_comments` of `GhCodeHost` and `MemoryCodeHost` give `standing` for each author | ✓ 2026-12-25 | |
| 3.4 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/improve/bindings.py` | | The newest counting comment that names binds: a person's, or a marker-line comment of an account with standing; a comment holding a loop line never counts | ✓ 2026-12-25 | |
| 3.5 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` | | The decision and the waiting create read the binding for every close reason, then the reason when none is named | ✓ 2026-12-25 | |

### Phase 4: One report for one event

Goal: the findings of one event are published as one issue or one comment, in this filing and later ones (R1, R2).
Weight: heavy (refactor)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 4.1 | test | R1 | `plugins/tempergraph/engine/tests/test_loop_events.py` | OEV-AC1, OEV-AC8 | New file over fixture run logs and groups: events by `seq`, each finding's events, a spent budget with its send-backs, rebuilding for a stored finding with none, the rank order | ✓ 2026-12-25 | |
| 4.2 | test | R2 | `plugins/tempergraph/engine/tests/test_loop_event_reports.py` | OEV-AC2, OEV-AC3, OEV-AC4, OEV-AC5, OEV-AC6, OEV-AC7, OEV-AC9, OEV-AC10 | New file, memory code host: one report per event, side and repository; leader and muted leader; followers in `## Summary` or the sighting; later and waiting followers; dropped create; unreadable binding; dry run; canary | ✓ 2026-12-25 | |
| 4.3 | test | R2 | `plugins/tempergraph/engine/tests/test_loop_pause_causes.py` | LRC-AC8 | Two reports of one pause name each other's cause key; findings that make one report say `none` | ✓ 2026-12-25 | |
| 4.4 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/improve/events.py` | | New module: a segment's events, a finding's events (rebuilt from the run log when not stored), ranks and groups of OEV-B1 to OEV-B7 | ✓ 2026-12-25 | |
| 4.5 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` | | `derive` puts the event `seq` numbers on each finding; artifact, cost, outcome, defect and escape findings get none | ✓ 2026-12-25 | |
| 4.6 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/improve/record.py` | | `record_exit` keeps the events on each stored finding; a session review finding takes those of its sessions' attempts | ✓ 2026-12-25 | |
| 4.7 | code | R2 | `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` | | Group by event, side and repository in the order of OEV-B15; one report under the leader's cause; followers recorded `grouped` or `muted`; later findings follow from loop logs and outbox, the report's issue read by number; rows and entries keep events, side, workflow, repository and cause key; only the leader's hidden lines; `## Summary` and sighting name followers; `_other_causes` counts reports | ✓ 2026-12-25 | |
| 4.8 | code | R2 | `plugins/tempergraph/engine/src/tempergraph/improve/running_comment.py` | | A sighting names its report's following findings and counts one for the report | ✓ 2026-12-25 | |
| 4.9 | code | R2 | `plugins/tempergraph/engine/src/tempergraph/improve/child.py` | | Write events, side, workflow, repository and cause key into the loop log rows of the results | ✓ 2026-12-25 | |
| 4.10 | code | R2 | `plugins/tempergraph/engine/src/tempergraph/improve/report_fields.py` | | Declare the fields of the line that names a following finding | ✓ 2026-12-25 | |

### Phase 5: Overlapping filings

Goal: two filings of one cause on one machine leave one issue (R6).
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 5.1 | test | R6 | `plugins/tempergraph/engine/tests/conftest.py` | ICAP-AC17 | Autouse fixture points the hold's folder constant at a temporary one (`raising=False`, so the suite loads where the constant is missing) | ✓ 2026-12-25 | no test writes the machine's hold folder |
| 5.2 | test | R6 | `plugins/tempergraph/engine/tests/test_loop_issue_cap_lock.py` | ICAP-AC17, OVL-AC1, OVL-AC2 | The order of #647 and #648 (wait runs out between read and create) leaves one issue and a `cause_held` entry; separate engine home folders share the hold; a waiting create's cause that cannot be held waits; issues read after the holds; lock files readable by all and not followed through a link | ✓ 2026-12-25 | |
| 5.3 | code | R6 | `plugins/tempergraph/engine/src/tempergraph/durability/lock.py` | | A hold on an empty lock file opened read-only without following a link, made readable by every account | ✓ 2026-12-25 | |
| 5.4 | code | R6 | `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` | | Module constant for the machine folder (`/tmp/tempergraph-loop-issue-cause`, `C:\ProgramData` on Windows; world-writable with sticky bit); hold all causes before any read; a cause not held sends nothing and queues with `cause_held` and no candidates; others go on | ✓ 2026-12-25 | |

### Phase 6: What a mute holds

Goal: a person lists each running mute with what it held back and in which versions (R8).
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 6.1 | test | R8 | `plugins/tempergraph/engine/tests/test_loop_mute_listing.py` | MUT-AC1, MUT-AC2, MUT-AC3, MUT-AC4 | New file: sightings kept without text, a dropped waiting create, a muted group under its leader, `improve mutes` and `report --loop` in text and JSON with no code host call, the newer-version mark, none kept by a dry run | ✓ 2026-12-25 | |
| 6.2 | test | R8 | `plugins/tempergraph/engine/tests/test_loop_report_reads.py` | MUT-AC3 | The expected entry of each workflow holds `mutes` | ✓ 2026-12-25 | |
| 6.3 | chore | R8 | `plugins/tempergraph/engine/tests/golden/loop_report_reads.json` | | Each workflow entry of the committed golden holds `"mutes": []`, the expectation that row 6.2's test (`test_loop_report_reads.py`, where the `"mutes": []` line carries MUT-AC3) reads; the golden is data, so it proves nothing itself | ✓ 2026-12-25 | |
| 6.4 | code | R8 | `plugins/tempergraph/engine/src/tempergraph/improve/mutes.py` | | New module: sightings in `improve/muted-sightings.jsonl`, the running mutes (`mute.days`), their counts, versions and newer-version mark, as text and document | ✓ 2026-12-25 | |
| 6.5 | code | R8 | `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` | | Keep one sighting per report and muting cause for `muted` results and dropped creates, not in a dry run | ✓ 2026-12-25 | |
| 6.6 | code | R8 | `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` | | `workflow_figures` gives the workflow's mutes and the text lists them, with no line for a workflow that has none | ✓ 2026-12-25 | |
| 6.7 | code | R8 | `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` | | Read-only verb `improve mutes [--json]` with help text | ✓ 2026-12-25 | |

### Phase 7: Candidates by shared fields

Goal: a new issue lists what shares a field with its cause and says what was searched (R9).
Weight: heavy (large-context)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 7.1 | test | R9 | `plugins/tempergraph/engine/tests/test_cause_candidates.py` | PBD-AC11, PBD-AC12, PBD-AC13 | New file: matches by field only (a symptom word lists nothing), sources open and closed, loop and others, pull requests, proposals, order, five shown and all in `related`, unread sources named, paged read-only REST reads | ✓ 2026-12-25 | |
| 7.2 | test | R9 | `plugins/tempergraph/engine/tests/test_cause_prebinding.py` | PBD-AC7, PBD-AC9 | `related` is a list of reference, source kind and fields; token-only candidates are not listed; a new issue after a closed target lists candidates | ✓ 2026-12-25 | |
| 7.3 | code | R9 | `plugins/tempergraph/engine/src/tempergraph/improve/codehost.py` | | Reads of closed issues without the loop's label and of open pull requests, on both hosts | ✓ 2026-12-25 | |
| 7.4 | code | R9 | `plugins/tempergraph/engine/src/tempergraph/improve/prebinding.py` | | Field matching and order of PBD-B11 to PBD-B16 and the `## Possibly related` lines; token matches only choose whose comments are read | ✓ 2026-12-25 | |
| 7.5 | code | R9 | `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` | | Every new issue lists candidates; `related`, `searched` and `unread` join the result | ✓ 2026-12-25 | |
| 7.6 | code | R9 | `plugins/tempergraph/engine/src/tempergraph/improve/report_fields.py` | | Declare each new published field of the candidate lines | ✓ 2026-12-25 | |

### Phase 8: Proposals join existing work

Goal: the loop drafts no second change for a cause that live work already covers (R10).
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 8.1 | test | R10 | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py` | LOP-AC23, LOP-AC24, LOP-AC25, LOP-AC26 | A live proposal at another unit, an open pull request or another's open issue stops the proposer with `work_exists`; the loop's own issue is linked; the record names what was found; a failed read drafts nothing; a bound target is learned | ✓ 2026-12-25 | |
| 8.2 | code | R10 | `plugins/tempergraph/engine/src/tempergraph/improve/existing_work.py` | | New module: looks for a live proposal, open pull request and open issue of the cause at any unit, learning a bound target as filing does | ✓ 2026-12-25 | |
| 8.3 | code | R10 | `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` | | `act` looks before drafting and skips or drafts with what was found | ✓ 2026-12-25 | |
| 8.4 | code | R10 | `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` | | Proposal records gain `cause_key` and what was found; a record with no key counts as the keyless one | ✓ 2026-12-25 | |

### Phase 9: Sentences of a defect report

Goal: a report of a defect record's finding that holds no failed id says of no check or judge that it failed or blocked it (R11).
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 9.1 | test | R11 | `plugins/tempergraph/engine/tests/test_defect_report_sentences.py` | LRF-AC13 | New file: the issue of a `defect:<kind>:<criterion>` finding with no judge block names the criterion as requirement, has no judge-block or failed-check line and shows costs in USD with their words | ✓ 2026-12-25 | |
| 9.2 | code | R11 | `plugins/tempergraph/engine/src/tempergraph/improve/issue_context.py` | | The requirement takes the criterion the defect cause names; costs are formatted as figures in USD with words | ✓ 2026-12-25 | |
| 9.3 | code | R11 | `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` | | No "Blocked by the judge" or failed-check line for a defect finding with no failed id | ✓ 2026-12-25 | |
| 9.4 | code | R11 | `plugins/tempergraph/engine/src/tempergraph/improve/report_fields.py` | | Field table admits the cost figures and their words | ✓ 2026-12-25 | |

### Phase 10: The preview

Goal: an operator sees, with no write, what the rules would do with the stored findings (R12).
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 10.1 | test | R12 | `plugins/tempergraph/engine/tests/test_loop_filing_preview.py` | PVW-AC1, PVW-AC2, PVW-AC3, PVW-AC4, PVW-AC5 | New file: counts equal a filing's, the issue and rule of each cause, no write request and unchanged state root, failed reads not decided, unread thread named, the count without the loop's issues, old artifact findings split | ✓ 2026-12-25 | |
| 10.2 | code | R12 | `plugins/tempergraph/engine/src/tempergraph/improve/preview.py` | | New module: two filing passes over a read-through host overlay and a temporary state root with the copied bindings, no hold, threads in time order with recorded answers and no session, the second pass hiding the loop's issues | ✓ 2026-12-25 | |
| 10.3 | code | R12 | `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` | | The filing can run with no hold, for the preview | ✓ 2026-12-25 | |
| 10.4 | code | R12 | `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` | | Verb `improve preview [--json]` with help text | ✓ 2026-12-25 | |

### Phase 11: Proofs across phases, guide and change note

Goal: the measured cases and the canary pass end to end, and the guide and the change note say the new rules (R13, R14).
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 11.1 | test | R13 | `plugins/tempergraph/engine/tests/test_loop_measured_cases.py` | AC 9 | New file, model-free, memory code host: one test per measured case (one pause with four findings, a changed key with old open, muted and bound issues, two filings at once, a refused edit) and a canary over every new published line; no change note id | ✓ 2026-12-25 | |
| 11.2 | test | R14 | `plugins/tempergraph/engine/tests/test_hold_filing_guide.py` | AC 11 | The guide's words for the named duplicate, the running comment, `improve mutes` and `improve preview`; no daily bound or its parameter; the specs of the change keep within 30,720 bytes and 400 lines and name each behaviour in a criterion | ✓ 2026-12-25 | |
| 11.3 | test | R14 | `plugins/tempergraph/engine/tests/test_loop_reporting_record.py` | AC 11 | The records naming the loop-reports record gain `a-named-duplicate-binds-on-any-close-and-no-count-holds-a-sighting.adr.md` | ✓ 2026-12-25 | the replaced records stay byte for byte and the list of naming records is exact |
| 11.4 | docs | R14 | `plugins/tempergraph/docs/guides/improving-workflows.guide.md` | | State one report per event, key ids, the named duplicate on any close, the running comment with no daily bound, the hold, old `comment_capped` rows, the candidates and proposals, `improve mutes` and `improve preview` | ✓ 2026-12-25 | |
| 11.5 | chore | R14 | `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` | | Add the next free id at the base, for a user, `line` within 25 words and 200 characters: one issue for one event, names what failed, honours "duplicate of", holds no sighting back | ✓ 2026-12-25 | |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `python .github/check-versions.py --base origin/main --head HEAD`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_loop_event_reports.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 2 | `plugins/tempergraph/engine/tests/test_loop_cause_identity.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 3 | `plugins/tempergraph/engine/tests/test_cause_bindings_run.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 4 | `plugins/tempergraph/engine/tests/test_loop_issue_cap_lock.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 5 | `plugins/tempergraph/engine/tests/test_seen_again_comment.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 6 | `plugins/tempergraph/engine/tests/test_loop_mute_listing.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 7 | `plugins/tempergraph/engine/tests/test_cause_candidates.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 8 | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 9 | `plugins/tempergraph/engine/tests/test_loop_measured_cases.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 10 | `plugins/tempergraph/engine/tests/test_loop_filing_preview.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 11 | `plugins/tempergraph/engine/tests/test_hold_filing_guide.py` | `cd plugins/tempergraph/engine && python -m pytest` |

## 4. Docs to update

- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: it states the comment a day, binds on a duplicate close only, lists `comment_capped`, and names neither the mute listing nor the preview
