---
task: dc1
complexity: complex
status: planned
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

### Phase 2: One running comment and no daily bound

Goal: every sighting on an open issue is counted on the loop's one comment there, a refused write waits, and nothing is held back by a count (R7).
Weight: heavy (many-tests)

### Phase 3: A named duplicate is honoured

Goal: a cause follows `duplicate of #<n>` after any close reason, from a person's or a marked agent's comment with standing (R5).
Weight: light

### Phase 4: One report for one event

Goal: the findings of one event are published as one issue or one comment, in this filing and later ones (R1, R2).
Weight: heavy (refactor)

### Phase 5: Overlapping filings

Goal: two filings of one cause on one machine leave one issue (R6).
Weight: light

### Phase 6: What a mute holds

Goal: a person lists each running mute with what it held back and in which versions (R8).
Weight: light

### Phase 7: Candidates by shared fields

Goal: a new issue lists what shares a field with its cause and says what was searched (R9).
Weight: heavy (large-context)

### Phase 8: Proposals join existing work

Goal: the loop drafts no second change for a cause that live work already covers (R10).
Weight: light

### Phase 9: Sentences of a defect report

Goal: a report of a defect record's finding that holds no failed id says of no check or judge that it failed or blocked it (R11).
Weight: light

### Phase 10: The preview

Goal: an operator sees, with no write, what the rules would do with the stored findings (R12).
Weight: light

### Phase 11: Proofs across phases, guide and change note

Goal: the measured cases and the canary pass end to end, and the guide and the change note say the new rules (R13, R14).
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `python .github/check-versions.py --base origin/main --head HEAD`

## 4. Docs to update

- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: it states the comment a day, binds on a duplicate close only, lists `comment_capped`, and names neither the mute listing nor the preview
