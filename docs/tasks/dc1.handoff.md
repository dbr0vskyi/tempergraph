# Hand-off: dc1

## Problem

The engine's loop can file several reports for one event, keys a cause without what failed, honours a named duplicate on one close reason only, can open two issues when two filings of one cause overlap, holds later sightings back by a daily bound and shows nothing of what a mute holds; candidates and proposals look at other causes than filing does. The documents below state the rules under which a fault has one tracked item, found by matching causes, and no sighting is lost.

## Gaps closed

- G1: `plugins/tempergraph/docs/adr/a-named-duplicate-binds-on-any-close-and-no-count-holds-a-sighting.adr.md` (new, proposed), with `plugins/tempergraph/docs/specs/cause-bindings.spec.md` (BND-B1, BND-B17) and `plugins/tempergraph/docs/specs/loop-issues.spec.md` (ISS-B13)
- G2: the same record, with `plugins/tempergraph/docs/specs/cause-bindings.spec.md` (BND-B1) and `plugins/tempergraph/docs/specs/loop-issues.spec.md` (ISS-B3 to ISS-B5)
- G3: `plugins/tempergraph/docs/specs/loop-event-reports.spec.md` (OEV-B1 to OEV-B15), `plugins/tempergraph/docs/specs/judge-fault-findings.spec.md` (JFF-B11, JFF-B13), `plugins/tempergraph/docs/specs/loop-report-conditions.spec.md` (LRC-B14). OEV-B15 is the one ordered list of the questions that decide where a finding goes; each other rule of a destination answers one of its questions or points at it: `loop-issues.spec.md` (ISS-B3 to ISS-B7, ISS-B16, ISS-B17), `cause-bindings.spec.md` (BND-B1, BND-B3, BND-B5, BND-B11), `cause-prebinding.spec.md` (PBD-B4, PBD-B6 to PBD-B8), `self-improvement.spec.md` (SIL-B2), `loop-filing-state.spec.md` (LFS-B8, LFS-B14), `loop-filing-preview.spec.md` (PVW-B1, PVW-B2), `loop-held-findings.spec.md` (HLF-B7), `loop-mute-listing.spec.md` (MUT-B1), `loop-seen-again-comment.spec.md` (SAC-B1), `loop-overlapping-filings.spec.md` (OVL-B1), all under `plugins/tempergraph/docs/specs/`
- G4: `plugins/tempergraph/docs/specs/loop-cause-identity.spec.md` (CID-B1, CID-B2, CID-B4, CID-B6), `plugins/tempergraph/docs/specs/artifact-lens.spec.md` (ALN-B34 to ALN-B36), `plugins/tempergraph/docs/specs/loop-issues.spec.md` (ISS-B7). CID-B4 is the one rule of what a count takes, and each count points to it: `plugins/tempergraph/docs/specs/self-improvement.spec.md` (SIL-B3), `plugins/tempergraph/docs/specs/loop-held-findings.spec.md` (HLF-B3, and the held list in HLF-B9 and HLF-B12), `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B1, FFD-B7, FFD-B8), `plugins/tempergraph/docs/specs/runs-without-a-final-exit.spec.md` (SIL-B49), `plugins/tempergraph/docs/specs/environment-causes.spec.md` (ENC-B4)
- G5: `plugins/tempergraph/docs/specs/loop-cause-identity.spec.md` (CID-B3, CID-B5, CID-B7)
- G6: `plugins/tempergraph/docs/specs/cause-bindings.spec.md` (BND-B1, BND-B17), `plugins/tempergraph/docs/specs/loop-issues.spec.md` (ISS-B3); whose standing is taken as write access rests on `plugins/tempergraph/docs/research/dc1-commenter-write-access.rsrch.md` and the new record
- G7: `plugins/tempergraph/docs/specs/loop-overlapping-filings.spec.md` (ICAP-B17, OVL-B1, OVL-B2; its Purpose says why a hold alone fails), split from `loop-issue-cap.spec.md`. Why the hold did not hold for the two issues: a hold not got within 60 s is skipped without a record (`plugins/tempergraph/engine/src/tempergraph/improve/filing.py`, lines 2161-2162; `plugins/tempergraph/engine/src/tempergraph/durability/lock.py`, lines 96-113) while a filing keeps its holds across code host calls of up to 60 s each (`plugins/tempergraph/engine/src/tempergraph/improve/codehost.py`, lines 135-148), so the second can read before the first one's creates and create later, and filings with engine home folders of their own share no lock file (`plugins/tempergraph/engine/src/tempergraph/store/layout.py`, lines 66-67); which of the two happened is not recorded here
- G8: `plugins/tempergraph/docs/specs/loop-seen-again-comment.spec.md` (SAC-B1 to SAC-B11), with `loop-issues.spec.md` (ISS-B13, ISS-B16), `cause-bindings.spec.md` (BND-B3, BND-B4), `cause-prebinding.spec.md` (PBD-B4, PBD-B17), `loop-filing-state.spec.md` (LFS-B14, LFS-B17), `loop-issue-cap.spec.md` (ICAP-B9), `loop-analysis-result.spec.md` (LAR-B6), all under `plugins/tempergraph/docs/specs/`
- G9: `plugins/tempergraph/docs/specs/loop-mute-listing.spec.md` (MUT-B1 to MUT-B4)
- G10: `plugins/tempergraph/docs/specs/cause-prebinding.spec.md` (PBD-B7, PBD-B10 to PBD-B16)
- G11: `plugins/tempergraph/docs/specs/loop-own-proposals.spec.md` (PRP-B23, LOP-B6, LOP-B17, LOP-B19 to LOP-B21)
- G12: `plugins/tempergraph/docs/specs/loop-report-fields.spec.md` (LRF-B13, LRF-B15, LRF-B24)
- G13: `plugins/tempergraph/docs/specs/loop-filing-preview.spec.md` (PVW-B1 to PVW-B5)

## Uncertainties closed

- U1: Assumed: only findings that would file and share side, workflow and target repository are joined, a held or recorded finding keeps its own result, and a muted leader is treated as OEV-B12 and OEV-B13 say (OEV-B4; a create goes to one repository, `plugins/tempergraph/engine/src/tempergraph/improve/filing.py`, lines 1655-1772). If wrong: an engine report and a workflow report of one pause stay two, or a follower that should be named is not
- U2: Answered: the fields are read from the loop's issues open and closed, other open issues, open pull requests and earlier proposal records; the code host today reads no open pull request list and no closed issue the loop did not write (`plugins/tempergraph/engine/src/tempergraph/improve/codehost.py`, lines 33-60), so those reads are new (PBD-B15); matched fields and their order are PBD-B11 to PBD-B13 (proposal fields: `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py`, lines 667-679; fix commits: `plugins/tempergraph/engine/src/tempergraph/improve/fixes.py`, lines 93-94, and `plugins/tempergraph/engine/src/tempergraph/improve/defects.py`, lines 150-153)
- U3: Answered: comments per sighting are the edit on the loop's own issue and the added comments on a bound target, a pre-bound issue and a waiting create (`plugins/tempergraph/engine/src/tempergraph/improve/filing.py`, lines 1655-1772 and 2003-2052); all become the one running comment (SAC-B1, SAC-B2), and the comment of an analysis result stays apart (LAR-B6)
- U4: Answered with the default a), by the run's pause and not by the owner: the newest comment that holds the words decides, as the closing words are read today (`plugins/tempergraph/engine/src/tempergraph/improve/bindings.py`, lines 162-173; BND-B1); no closed form takes a naming back today
- U5: Answered with the default a), by the run's pause and not by the owner: only the daily comment bound goes; a cap a person sets stays as it is, and what it holds back is still kept and shown (ICAP-B5, ICAP-B6, ICAP-B10)
- U6: Answered with the default a), by the run's pause and not by the owner: a live proposal, an open pull request or an open issue that the loop did not write stops a draft, and the loop's own issue is recorded and linked (LOP-B17, LOP-B19, LOP-B20)

## Changed documents

- `plugins/tempergraph/docs/adr/a-named-duplicate-binds-on-any-close-and-no-count-holds-a-sighting.adr.md`: new
- `plugins/tempergraph/docs/research/dc1-commenter-write-access.rsrch.md`: new
- `plugins/tempergraph/docs/adr/a-closed-loop-issue-mutes-its-fingerprint-or-links-a-regression.adr.md`: pointer line only
- `plugins/tempergraph/docs/adr/a-close-as-a-duplicate-mutes-a-loop-issues-cause.adr.md`: pointer line only
- `plugins/tempergraph/docs/adr/a-duplicate-close-binds-a-cause-to-the-issue-its-comment-names.adr.md`: pointer line only
- `plugins/tempergraph/docs/adr/loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md`: pointer line only
- `plugins/tempergraph/docs/specs/loop-event-reports.spec.md`: new
- `plugins/tempergraph/docs/specs/loop-cause-identity.spec.md`: new
- `plugins/tempergraph/docs/specs/loop-mute-listing.spec.md`: new
- `plugins/tempergraph/docs/specs/loop-filing-preview.spec.md`: new
- `plugins/tempergraph/docs/specs/loop-seen-again-comment.spec.md`: rewritten
- `plugins/tempergraph/docs/specs/loop-issues.spec.md`: edited
- `plugins/tempergraph/docs/specs/cause-bindings.spec.md`: edited
- `plugins/tempergraph/docs/specs/cause-prebinding.spec.md`: edited
- `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md`: edited
- `plugins/tempergraph/docs/specs/loop-overlapping-filings.spec.md`: new (split from `loop-issue-cap.spec.md`)
- `plugins/tempergraph/docs/specs/loop-filing-state.spec.md`: edited
- `plugins/tempergraph/docs/specs/loop-analysis-result.spec.md`: edited
- `plugins/tempergraph/docs/specs/loop-cost-rules.spec.md`: edited
- `plugins/tempergraph/docs/specs/loop-own-proposals.spec.md`: edited
- `plugins/tempergraph/docs/specs/loop-report-fields.spec.md`: edited
- `plugins/tempergraph/docs/specs/loop-report-conditions.spec.md`: edited
- `plugins/tempergraph/docs/specs/loop-held-findings.spec.md`: edited
- `plugins/tempergraph/docs/specs/artifact-lens.spec.md`: edited
- `plugins/tempergraph/docs/specs/self-improvement.spec.md`: edited
- `plugins/tempergraph/docs/specs/judge-fault-findings.spec.md`: edited
- `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md`: edited
- `plugins/tempergraph/docs/specs/runs-without-a-final-exit.spec.md`: edited
- `plugins/tempergraph/docs/specs/environment-causes.spec.md`: edited
- `plugins/tempergraph/docs/specs/README.md`: edited

## Decisions

- G1: answered a): the criteria are followed and the new proposed record states what changes, with a pointer paragraph in each old record
- G2: answered a): a named duplicate binds under any close reason, stated in the same record
- U4: answered a): the newest comment that holds the words decides
- U5: answered a): only the daily comment bound goes; the cap on new issues stays
- U6: answered a): the loop's own issue of a cause is recorded and linked and stops no draft

## Architectural behaviours

- EWB-B2: met. No spec, record or example names a workflow package or a unit, setting or criterion of one; examples use `a`, `b` and `c1`
- EWB-B6: met. Every change is a general mechanism of the loop, stated without a workflow, with criteria that run on fixtures a test makes against a fake code host

## Inferred behaviours

- OEV-B15: one order of the questions (event, open issue, named duplicate, mute, person's issue, new issue); from criteria 1 and 3 and the order the filing has today, an open issue before a closed one and a binding or mute before a pre-bind (`plugins/tempergraph/engine/src/tempergraph/improve/filing.py`, lines 1927-2070)
- OEV-B5: a later finding of a reported event follows that report, on an open issue or waiting, whatever its own cause's issue, target or mute; from criterion 1 read across filings (today each filing groups its own findings only, `filing.py` line 2265 on)
- OEV-B14: a follower and a member of a muted group are routed by no question of their own cause; from criterion 1
- OEV-B7: among equal leaders, the first in text order of those whose cause has an open issue leads, else the first of all; from ISS-B7
- SAC-B2: the findings of one report add one to the running comment's count; from criteria 1 and 5 and today's filing, which counts one sighting for each cause group (`plugins/tempergraph/engine/src/tempergraph/improve/filing.py`, lines 2025-2028 and 2298)
- OEV-B9: only the leading cause's hidden lines are written; from ISS-B7's matching on those lines
- OEV-B10: a follower is recorded `muted` when a report of its cause alone would be; from ISS-B3
- OEV-B11, OEV-B12, OEV-B13: a group goes where its leading cause goes, a muted leader gives way when the report is made (a waiting create keeps its leader) and a muted group is recorded whole; from criterion 1, ISS-B3 and JFF-B11
- ISS-B7: a waiting create and a new report of one cause make one issue between them; tested (`plugins/tempergraph/engine/tests/test_outbox_delivery.py`, lines 111-128)
- ISS-B16: a waiting create is also asked the person's-issue question, so that it and a new report of its cause end on one issue; from OEV-B15 and ISS-B7. Today no waiting create is pre-bound (`filing.py`, lines 1726-1835)
- CID-B3: the fingerprint line stays ahead of the cause line, as ISS-B7 orders them and as the accepted record `plugins/tempergraph/docs/adr/loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md` restates (line 70); only an issue of other key ids is passed over, being another cause's. The kind of line decides before the age or close time, so that the issue of the cause with these key ids comes ahead of a later-closed one without
- HLF-B9, HLF-B12: the held list takes a finding off, and merges holds, only for the same key ids; from criterion 2 and CID-B4. Today both go by fingerprint
- SIL-B49: an earlier answer of the thread is used only where it counts for the finding's key ids; from FFD-B1's count of answers and criterion 2. Today answers are kept and read by fingerprint (`plugins/tempergraph/engine/src/tempergraph/improve/child.py`, lines 369-384)
- OVL-B1: a cause of a waiting create that cannot be held waits too; read (`filing.py`, lines 2153-2162)
- PBD-B7: every new issue lists candidates, also one opened after a closed target, which today lists none (`filing.py`, line 1981); from criterion 7
- PBD-B16: an event is shared only through the machine's records, since a free text holds no event; from criterion 7 and OEV-B1
- SAC-B7, SAC-B9, BND-B4, PBD-B17: the loop keeps what sent each cause and writes the sentence of each at every edit of the one comment; from criterion 5 (one comment for every sighting) and the sentence that a comment on a target or a pre-bound issue already holds (`plugins/tempergraph/engine/src/tempergraph/improve/filing.py`, lines 2036-2045)
- SAC-B3: the comment names the following findings of its latest sighting alone, as its sections show the latest sighting; from OEV-B8
- CID-B1: a cited standard's key id is its file with the text of the cited line, so that a moved line keeps its id; from criterion 2 and the `file` and `line` that an observation records (`plugins/tempergraph/engine/src/tempergraph/improve/artifact.py`, line 505)
- JFF-B13: the named and the catch-all cause of a pause share an issue across threads, tested (`plugins/tempergraph/engine/tests/test_judge_fault_matching.py`, lines 135-173); that the catch-all must be of the same criterion, or of none, comes from criterion 2, since the catch-all holds the criteria its pause names (`plugins/tempergraph/engine/src/tempergraph/improve/causes.py`, line 595) and all share one fingerprint
- MUT-B1: a report counts one sighting for each muting cause, a waiting create dropped as `muted` counts, and a member of a muted group with no mute of its own counts under the leading cause; from SAC-B2, ISS-B17 and OEV-B13
- CID-B7: a proposal made for a cause without key ids counts as the latest for its key ids; from LOP-B15 (a finished proposal is not drafted again with nothing new)
- SAC-B11: a sighting that waits is counted by the next; from SAC-B5 and SAC-B10
- LOP-B18: a defect record's cluster is open to every final exit; tested, existing behaviour that LOP-AC22 named and the spec did not state (`plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py`, lines 144-148; `plugins/tempergraph/engine/tests/test_loop_own_proposals.py::test_lop_ac22_the_cause_of_a_defect_record_is_proposed_for_by_the_next_ordinary_run`)
- LOP-B21: a failed look stops the draft; from ISS-B6 (a failed read keeps a create waiting)
- PVW-B4: a cause whose reads fail is reported as not decided; from ISS-B6

## Where a finding goes

Each cell is one outcome and the id that decides it. A row is the state of the cause (for a group, of its leading cause). "Named" is the `duplicate of #<n>` of its closed issue; "line" is one person's open issue that holds the bind line; 30 days is `mute.days`.

| State of the cause | Finding, its event not reported | Same, and a create of the cause waits | Event reported, on an open issue | Event reported, by a waiting report | The waiting create, delivered |
|---|---|---|---|---|---|
| 1. An open issue | on it, ISS-B7 | on it, ISS-B7 | follows, OEV-B5 | follows, OEV-B5 | on it, ISS-B7 |
| 2. Closed, any reason, names an open issue (bound) | on the named one, BND-B3 | BND-B3 | follows, OEV-B5 | follows, OEV-B5 | BND-B3 |
| 3. Names a closed issue whose close mutes | muted, ISS-B3 | muted, ISS-B3 | muted, OEV-B10 | muted, OEV-B10 | dropped, ISS-B17 |
| 4. Names a closed issue closed as completed | new with link, ISS-B4 | ISS-B4 | follows, OEV-B5 | follows, OEV-B5 | as queued, ISS-B16 |
| 5. Names a closed issue closed otherwise | new, no link, ISS-B5 | ISS-B5 | follows, OEV-B5 | follows, OEV-B5 | as queued, ISS-B16 |
| 6. Not planned or duplicate, under 30 days, names none (muted) | muted, ISS-B3 | muted, ISS-B3 | muted, OEV-B10 | muted, OEV-B10 | dropped, ISS-B17 |
| 7. Not planned or duplicate, 30 days or more, names none, no line | new, no link, ISS-B5 | ISS-B5 | follows, OEV-B5 | follows, OEV-B5 | as queued, ISS-B16 |
| 8. As 7, with a line | on that issue, PBD-B4 | PBD-B4 | follows, OEV-B5 | follows, OEV-B5 | PBD-B4 |
| 9. Completed, names none, no line | new with link, ISS-B4 | ISS-B4 | follows, OEV-B5 | follows, OEV-B5 | as queued, ISS-B16 |
| 10. As 9, with a line | PBD-B4 | PBD-B4 | follows, OEV-B5 | follows, OEV-B5 | PBD-B4 |
| 11. No close reason, names none, no line | new, no link, ISS-B5 | ISS-B5 | follows, OEV-B5 | follows, OEV-B5 | as queued, ISS-B16 |
| 12. As 11, with a line | PBD-B4 | PBD-B4 | follows, OEV-B5 | follows, OEV-B5 | PBD-B4 |
| 13. No issue of the cause, no line | new, no link, ISS-B5 | ISS-B5 | follows, OEV-B5 | follows, OEV-B5 | as queued, ISS-B16 |
| 14. No issue of the cause, a line | PBD-B4 | PBD-B4 | follows, OEV-B5 | follows, OEV-B5 | PBD-B4 |

- A create that waits is not an issue, so it takes no question: "create of the cause waits" equals "event not reported". The waiting one is delivered first (ICAP-B8), and two creates of one cause end as one issue (ISS-B7).
- A number that cannot be a target (BND-B2) and a binding given up (BND-B16) are "names none". A closed target is asked no line (BND-B5), and two issues with the line count as no line.
- A follower inside one filing (OEV-B4) reads as the "event reported" columns. A report that was muted or dropped, or whose issue is closed, covers no later finding: it reads as "event not reported".
- A group with a muted leading cause (rows 3 and 6) is led by another failure that is not muted (OEV-B12), else it is recorded muted whole (OEV-B13). A waiting create is not led again.
- A waiting create whose event another report covers, which happens only when a list could not be read as it was queued, reads as the "event reported" columns.
- Not destinations: a read that fails (ISS-B6, BND-B6), a cap (ICAP-B5), a held cause (OVL-B1) and a refused write (SIL-B19) delay a write, and a failed candidate search drops the pre-bind (PBD-B8).

## Open questions

- Is the "write access" of criterion 3 the standing the loop trusts, or the host's write permission? a) Standing, as written (BND-B17): an owner, member or collaborator, also one with read only, can name a duplicate; no read is added. b) Write or admin permission only (option D of the new record): the loop reads each naming account's permission, which the host may refuse where the machine has no push access. Until answered: a. Owner: owner, when accepting the record
- Should the loop-reports record be replaced? Its restated rules (`plugins/tempergraph/docs/adr/loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md`, line 70) key a cause by side, workflow and cause and send a finding to the open issue that holds its fingerprint line, else its cause line. The specs now send a follower to its event's report (OEV-B5, OEV-B15) and key a cause by its key ids too (CID-B2, CID-B3). a) Keep it: its rule is read for a finding no report of its event covers, the key ids being part of the cause; its new pointer line names only the comment bound. b) Replace it whole with a record that restates its rules with these two, and name that record in each spec that names this one. Until answered: a. Owner: owner, when accepting the new record

- Does the running comment's count, and its since when, take in the sighting that opened a loop issue? a) As written (SAC-B1, SAC-B2): the comment counts the sightings written in it and the issue body holds the one that opened it, as the count is kept today (`plugins/tempergraph/engine/src/tempergraph/improve/filing.py`, lines 2025-2029). b) Both include the opening sighting, which the loop then records when it opens the issue. Until answered: a. Owner: owner

## Left to the plan

- The verb that lists the mutes, its output and where the since-when and versions are kept (U7); MUT-B1 and MUT-B4 state the facts kept and the rule for a newer version
- The verb or option that runs the preview, and how its counts print (PVW)
- A comment that takes a naming back has no closed form today, so `not a duplicate of #<n>` reads as a naming of `<n>` (`plugins/tempergraph/engine/src/tempergraph/improve/bindings.py`, lines 55-57); left to the next slice
- Two machines share no hold: ICAP-B17 covers one machine, whatever its state roots and engine home folders
- Filings of different causes that send to one issue at overlapping times hold different causes, so each may find no running comment there and add one (SAC-B1); ICAP-B17 speaks of one cause, and no criterion asks for a hold by issue
- A cause bound by a closed issue that is later reopened or closed anew keeps what the old target's comment says of it at later edits of that comment (BND-B4, SAC-B7); no criterion asks to take it out
- A source that names only the run's thread shares no field with a cause (PBD-B11): criterion 7 lists no thread
- An `answers[]` entry of `loop_judged` holds no key id (SIL-B36), and the history lines a count reads are matched by fingerprint: the counts of CID-B4 and the reuse of SIL-B49 need the key ids of each finding and of the finding each answer is about, also for records written before key ids existed
- Two rows of `improve held` that differ only in key ids show the same columns (HLF-B8 lists no key id)
- `improve filed` and `improve fix` stay by fingerprint (FFR-B7 to FFR-B12): a fingerprint whose key ids open two issues is listed once, with the issue of its earliest filing
- `improve reports show` names a finding by thread and fingerprint (LFR-B1), so findings of one thread that differ only in key ids share the command
- `_companions` (`plugins/tempergraph/engine/src/tempergraph/improve/filing.py`, lines 1575-1603) stays only as the match of JFF-B13: findings of one pause are joined by OEV-B4 and OEV-B5 alone, so no second rule joins them (triage assumption A2)
- A catch-all cause with several criteria as key ids (CID-B1) shares its issue with no named cause across threads (JFF-B13); within one thread they are one event
- A comment read gives the author's kind (BND-B12), and BND-B17 also needs the standing of an account that is classed as a bot
- The hold of a cause cannot live in the engine home, where it lies today and the cap's lock stays (ICAP-B12; `filing.py` lines 2158-2162), since ICAP-B17 covers engine home folders of their own
- Which events each report covered has to be kept or rebuilt from the machine's records (OEV-B5, PBD-B16), and whether a follower adds its events to the report's
- A follower of a report whose create waits: what its record holds before there is a URL, how the issue that opens later names it (OEV-B8), and what becomes of it when that create is dropped (ISS-B17, ISS-B18)
- A follower of a report whose binding cannot be read (BND-B6): what it records
- How a dry run records a follower of a report that would open a new issue; LFS-B8 covers one of an open issue
- A waiting entry has to keep what delivery asks of it: its events (OEV-B5) and what a person's-issue comment holds (PBD-B4)
- A waiting create is opened as queued: a close made or first read after it was queued adds no regression link, and its body lists only the candidates it was queued with (ISS-B16, ISS-B4, PBD-B7)
- PBD-B2's candidates by token are listed in no new issue (PBD-B7, PBD-B11); they only decide whose comments PBD-B3 reads
- A waiting create is delivered today to an open issue that holds any of its lines (`filing.py`, lines 1726-1835), which ISS-B16 changes to the matching of CID-B3
- An issue whose comments cannot be read keeps no sighting today (`comments_unreadable`, `filing.py` line 2012); whether it should wait is not asked
- Old waiting entries, comment records and `comment_capped` report rows of a state root: ISS-B16 delivers an old waiting entry; how old report rows are read is the plan's
- The change note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` (next free id at the run's base, `line` within 25 words and 200 characters)
- The guide `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (lines 42-72) and its test `plugins/tempergraph/engine/tests/test_hold_filing_guide.py` (lines 85-92, and lines 117-122 that pin the parameter `seen_again.max_per_issue_per_day` and its source) tell of the bound and of the duplicate close
- Tests that assert the bound change with it: `test_loop_issues.py` (lines 471-472), `test_cause_bindings_run.py` (lines 248-281), `test_cause_prebinding.py` (lines 377-379), `test_dry_run_drafts.py` (lines 334-372), `test_friction_replay.py` (lines 52-62), `test_loop_issue_cap_lock.py` (lines 122-163), all in `plugins/tempergraph/engine/tests/`
- `filing.py` line 1657 names the day bound in its docstring for BND-B11, which now states only when a waiting create's target is read
- `plugins/tempergraph/engine/tests/test_loop_reporting_record.py` (lines 131-142) pins the decision records that name the loop-reports record; the new record names it, so the list gains it

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 369-384, 634-649, 715-834): reads the thread's and the workflow's earlier answers by fingerprint, calls the filing and records its results
- `plugins/tempergraph/engine/src/tempergraph/improve/bindings.py` (lines 38-57, 140-185): reads closing comments for the words
- `plugins/tempergraph/engine/src/tempergraph/improve/prebinding.py` (lines 83-137): finds candidates from the open issues
- `plugins/tempergraph/engine/src/tempergraph/improve/codehost.py` (lines 86-94, 135-200): standing of an author and the reads of issues
- `plugins/tempergraph/engine/src/tempergraph/improve/reports.py` (lines 31, 292-294): withheld reasons include `comment_capped`
- `plugins/tempergraph/engine/src/tempergraph/improve/params.py` (line 36): the parameter of the bound
- `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (lines 130-170): picks the cluster the loop proposes for
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` (lines 113-175): `report --loop` per workflow
- `plugins/tempergraph/engine/src/tempergraph/improve/issue_context.py` (lines 806-849): the requirement and cost lines of a report
- `plugins/tempergraph/engine/src/tempergraph/durability/lock.py` (lines 96-113): the wait of a hold
- `plugins/tempergraph/engine/src/tempergraph/store/layout.py` (lines 66-67): the home folder where holds lie
- `plugins/tempergraph/engine/src/tempergraph/cli/improve.py`: the improve verbs, where the listing and preview may go

## Reading list

- `plugins/tempergraph/docs/specs/loop-event-reports.spec.md` (OEV-B1 to OEV-B15): the order of the questions, one report for one event and its followers
- `plugins/tempergraph/docs/specs/loop-issues.spec.md` (ISS-B3 to ISS-B7, ISS-B13, ISS-B16, ISS-B17): the answers the open issue, the mute and a new issue give, and waiting creates
- `plugins/tempergraph/docs/specs/cause-bindings.spec.md` (BND-B1, BND-B3 to BND-B6, BND-B11, BND-B15, BND-B17): the named duplicate
- `plugins/tempergraph/docs/specs/cause-prebinding.spec.md` (PBD-B3, PBD-B4, PBD-B6 to PBD-B8, PBD-B10 to PBD-B17): the person's issue, its sentence and the candidates
- `plugins/tempergraph/docs/specs/loop-cause-identity.spec.md` (CID-B1 to CID-B7): the key ids of a cause and how older issues meet them
- `plugins/tempergraph/docs/specs/loop-seen-again-comment.spec.md` (SAC-B1 to SAC-B11): the running comment
- `plugins/tempergraph/docs/specs/loop-overlapping-filings.spec.md` (ICAP-B17, OVL-B1, OVL-B2): overlapping filings
- `plugins/tempergraph/docs/specs/loop-mute-listing.spec.md` (MUT-B1 to MUT-B4): the listing
- `plugins/tempergraph/docs/specs/loop-filing-preview.spec.md` (PVW-B1 to PVW-B5): the preview
- `plugins/tempergraph/docs/specs/loop-filing-state.spec.md` (LFS-B8, LFS-B14, LFS-B17): dry runs and withheld reasons
- `plugins/tempergraph/docs/specs/judge-fault-findings.spec.md` (JFF-B10, JFF-B11, JFF-B13): the catch-all finding and the named one are of one event and share an issue
- `plugins/tempergraph/docs/specs/loop-held-findings.spec.md` (HLF-B3, HLF-B7, HLF-B9, HLF-B12): the count and the list of the hold by key ids, and a held finding that files later goes the same way
- `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B1, FFD-B7, FFD-B8): the answers and the thread count a friction finding files by
- `plugins/tempergraph/docs/specs/runs-without-a-final-exit.spec.md` (SIL-B49): when an earlier answer of the thread is used
- `plugins/tempergraph/docs/specs/environment-causes.spec.md` (ENC-B4): the count of machines
- `plugins/tempergraph/engine/src/tempergraph/improve/hold.py` (lines 54-66): the hold counts runs by fingerprint and class today, which CID-B4 narrows to the same key ids
- `plugins/tempergraph/docs/specs/self-improvement.spec.md` (SIL-B2, SIL-B3): the fingerprint and its match, and the pattern rule by key ids
- `plugins/tempergraph/docs/specs/loop-own-proposals.spec.md` (LOP-B17, LOP-B19 to LOP-B21): the proposals
- `plugins/tempergraph/docs/specs/loop-report-fields.spec.md` (LRF-B13, LRF-B15, LRF-B24): sentences of a defect report
- `plugins/tempergraph/docs/specs/artifact-lens.spec.md` (ALN-B34 to ALN-B36): one finding per cited criterion or standard
- `plugins/tempergraph/docs/specs/loop-report-conditions.spec.md` (LRC-B14): the other causes of a pause
- `plugins/tempergraph/docs/adr/a-named-duplicate-binds-on-any-close-and-no-count-holds-a-sighting.adr.md` (lines 55-81): why a named duplicate binds on any close and what is taken as write access
- `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (lines 115-183, 232-303, 1492, 1655-1801, 1920-2052, 2128-2182): the counts and recorded answers (all by fingerprint today), deciding, reading issues, comments, close reasons and holds
- `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` (lines 452-460, 518-700): failed ids and how findings are derived
- `plugins/tempergraph/engine/src/tempergraph/improve/codehost.py` (lines 33-60, 158-200): the reads a code host offers
- `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (lines 130-170): the loop's choice of what to draft
- `plugins/tempergraph/engine/src/tempergraph/improve/bindings.py` (lines 38-57, 140-185): whose words bind a cause
- `plugins/tempergraph/engine/src/tempergraph/improve/prebinding.py` (lines 83-140): candidates of a new issue
- `plugins/tempergraph/engine/src/tempergraph/improve/issue_context.py` (lines 806-849): requirement and cost of a report
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` (lines 113-175): where the mutes of a workflow are listed
- `plugins/tempergraph/engine/src/tempergraph/improve/reports.py` (lines 31, 285-300): the `comment_capped` reason
- `plugins/tempergraph/engine/tests/test_judge_fault_matching.py` (lines 135-182): the match of a named and a catch-all cause across threads that JFF-B13 states
- `plugins/tempergraph/engine/tests/test_cause_bindings.py` (lines 202-212): pins the words of the sentence on a target (BND-AC5)


