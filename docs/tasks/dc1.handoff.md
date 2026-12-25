# Hand-off: dc1

## Problem

The engine's loop can file several reports for one event, keys a cause without what failed, honours a named duplicate on one close reason only, can open two issues when two filings of one cause overlap, holds later sightings back by a daily bound and shows nothing of what a mute holds; candidates and proposals look at other causes than filing does. The documents below state the rules under which a fault has one tracked item, found by matching causes, and no sighting is lost.

## Gaps closed

- G1: `plugins/tempergraph/docs/adr/a-named-duplicate-binds-on-any-close-and-no-count-holds-a-sighting.adr.md` (new, proposed), with `plugins/tempergraph/docs/specs/cause-bindings.spec.md` (BND-B1, BND-B17) and `plugins/tempergraph/docs/specs/loop-issues.spec.md` (ISS-B13)
- G2: the same record, with `plugins/tempergraph/docs/specs/cause-bindings.spec.md` (BND-B1) and `plugins/tempergraph/docs/specs/loop-issues.spec.md` (ISS-B3 to ISS-B5)
- G3: `plugins/tempergraph/docs/specs/loop-event-reports.spec.md` (OEV-B1 to OEV-B14), `plugins/tempergraph/docs/specs/judge-fault-findings.spec.md` (JFF-B11), `plugins/tempergraph/docs/specs/loop-report-conditions.spec.md` (LRC-B14), `plugins/tempergraph/docs/specs/self-improvement.spec.md` (SIL-B2); the rules that route a finding on its own leave out the followers and the later findings of a reported event: `loop-issues.spec.md` (ISS-B4 to ISS-B7), `cause-bindings.spec.md` (BND-B3, BND-B5), `cause-prebinding.spec.md` (PBD-B4, PBD-B9), `loop-overlapping-filings.spec.md` (OVL-B1), `loop-held-findings.spec.md` (HLF-B7), `loop-filing-preview.spec.md` (PVW-B2), all under `plugins/tempergraph/docs/specs/`
- G4: `plugins/tempergraph/docs/specs/loop-cause-identity.spec.md` (CID-B1, CID-B2, CID-B4, CID-B6), `plugins/tempergraph/docs/specs/artifact-lens.spec.md` (ALN-B34 to ALN-B36), `plugins/tempergraph/docs/specs/loop-issues.spec.md` (ISS-B7)
- G5: `plugins/tempergraph/docs/specs/loop-cause-identity.spec.md` (CID-B3, CID-B5, CID-B7)
- G6: `plugins/tempergraph/docs/specs/cause-bindings.spec.md` (BND-B1, BND-B17), `plugins/tempergraph/docs/specs/loop-issues.spec.md` (ISS-B3); whose standing is taken as write access rests on `plugins/tempergraph/docs/research/dc1-commenter-write-access.rsrch.md` and the new record
- G7: `plugins/tempergraph/docs/specs/loop-overlapping-filings.spec.md` (ICAP-B17, OVL-B1, OVL-B2; its Purpose says why a hold alone fails), split from `loop-issue-cap.spec.md`. Why the hold did not hold for the two issues: a hold not got within 60 s is skipped without a record (`plugins/tempergraph/engine/src/tempergraph/improve/filing.py`, lines 2161-2162; `plugins/tempergraph/engine/src/tempergraph/durability/lock.py`, lines 96-113) while a filing keeps its holds across code host calls of up to 60 s each (`plugins/tempergraph/engine/src/tempergraph/improve/codehost.py`, lines 135-148), so the second can read before the first one's creates and create later, and filings with engine home folders of their own share no lock file (`plugins/tempergraph/engine/src/tempergraph/store/layout.py`, lines 66-67); which of the two happened is not recorded here
- G8: `plugins/tempergraph/docs/specs/loop-seen-again-comment.spec.md` (SAC-B1 to SAC-B11), with `loop-issues.spec.md` (ISS-B13, ISS-B16), `cause-bindings.spec.md` (BND-B3, BND-B4, BND-B11), `cause-prebinding.spec.md` (PBD-B4), `loop-filing-state.spec.md` (LFS-B14, LFS-B17), `loop-issue-cap.spec.md` (ICAP-B9), `loop-analysis-result.spec.md` (LAR-B6), all under `plugins/tempergraph/docs/specs/`
- G9: `plugins/tempergraph/docs/specs/loop-mute-listing.spec.md` (MUT-B1 to MUT-B4)
- G10: `plugins/tempergraph/docs/specs/cause-prebinding.spec.md` (PBD-B7, PBD-B10 to PBD-B16)
- G11: `plugins/tempergraph/docs/specs/loop-own-proposals.spec.md` (PRP-B23, LOP-B6, LOP-B17, LOP-B19 to LOP-B21)
- G12: `plugins/tempergraph/docs/specs/loop-report-fields.spec.md` (LRF-B13, LRF-B15, LRF-B24)
- G13: `plugins/tempergraph/docs/specs/loop-filing-preview.spec.md` (PVW-B1 to PVW-B5)

## Uncertainties closed

- U1: Assumed: only findings that would file and share side, workflow and target repository are joined, a held or recorded finding keeps its own result, and a muted leader is treated as OEV-B12 and OEV-B13 say (OEV-B4; a create goes to one repository, `plugins/tempergraph/engine/src/tempergraph/improve/filing.py`, lines 1655-1772). If wrong: an engine report and a workflow report of one pause stay two, or a follower that should be named is not
- U2: Answered: the fields are read from the loop's issues open and closed, other open issues, open pull requests and earlier proposal records; the code host today reads no open pull request list and no closed issue the loop did not write (`plugins/tempergraph/engine/src/tempergraph/improve/codehost.py`, lines 33-60), so those reads are new (PBD-B15); matched fields and their order are PBD-B11 to PBD-B13 (proposal fields: `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py`, lines 667-679; fix commits: `plugins/tempergraph/engine/src/tempergraph/improve/fixes.py`, lines 93-94, and `plugins/tempergraph/engine/src/tempergraph/improve/defects.py`, lines 150-153)
- U3: Answered: comments per sighting are the edit on the loop's own issue and the added comments on a bound target, a pre-bound issue and a waiting create (`plugins/tempergraph/engine/src/tempergraph/improve/filing.py`, lines 1655-1772 and 2003-2052); all become the one running comment (SAC-B1, SAC-B2), and the comment of an analysis result stays apart (LAR-B6)
- U4: Owner: a), the newest comment that holds the words decides, as the closing words are read today (`plugins/tempergraph/engine/src/tempergraph/improve/bindings.py`, lines 162-173; BND-B1); no closed form takes a naming back today
- U5: Owner: a), only the daily comment bound goes; a cap a person sets stays as it is, and what it holds back is still kept and shown (ICAP-B5, ICAP-B6, ICAP-B10)
- U6: Owner: a), a live proposal, an open pull request or an open issue that the loop did not write stops a draft, and the loop's own issue is recorded and linked (LOP-B17, LOP-B19, LOP-B20)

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
- `plugins/tempergraph/docs/specs/README.md`: edited

## Decisions

- G1: answered a): the criteria are followed and the new proposed record states what changes, with a pointer paragraph in each old record
- G2: answered a): a named duplicate binds under any close reason, stated in the same record
- U4: answered a): the newest comment that holds the words decides
- U5: answered a): only the daily comment bound goes; the cap on new issues stays
- U6: answered a): the loop's own issue of a cause is recorded and linked and stops no draft
- Taken by this step, to see when accepting the new record: "write access" in criterion 3 is read as the standing the loop already trusts, so an owner, member or collaborator who holds read only also binds a cause (BND-B17). If wrong: such an account steers where sightings go, and the loop has to read each naming account's permission, a read that may be refused where the machine has no push access

## Architectural behaviours

- EWB-B2: met. No spec, record or example names a workflow package or a unit, setting or criterion of one; examples use `a`, `b` and `c1`
- EWB-B6: met. Every change is a general mechanism of the loop, stated without a workflow, with criteria that run on fixtures a test makes against a fake code host

## Inferred behaviours

- OEV-B5: a later finding of a reported event joins its open issue (the earliest such report's), of the same side, workflow and target repository, unless its cause is muted or bound; from criterion 1 read across filings, OEV-B4, ISS-B3 and BND-B3 (`plugins/tempergraph/engine/src/tempergraph/improve/filing.py`, lines 2265 on, each filing groups its own findings only)
- OEV-B14: a follower and a later finding of a reported event get no issue, binding target or pre-bind of their own; from criterion 1 and OEV-B5
- OEV-B11: the lines of the catch-all and the named finding are matched only where one of the two leads; from JFF-B11 and criterion 1, a report going where the finding nearest to what failed goes
- CID-B3: the fingerprint line stays ahead of the cause line, as ISS-B7 orders them and as the accepted record `plugins/tempergraph/docs/adr/loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md` restates (line 70); only an issue of another failing thing is passed over, being another cause's
- OEV-B7: the tie between equal leaders goes to an open issue's cause, else text order; from ISS-B7 (an open issue takes the sighting)
- OEV-B9: only the leading cause's hidden lines are written; from ISS-B7's matching on those lines
- OEV-B10: a follower goes with the report whatever its own cause's issue or target, and is recorded `muted` when its cause is muted; from criterion 1, ISS-B3 and BND-B5
- OEV-B12, OEV-B13: how a mute of the leading cause treats its group, a finding muted by its own cause keeping its own issue; from ISS-B3 and JFF-B11
- OVL-B1: a cause of a waiting create that cannot be held waits too; read (`plugins/tempergraph/engine/src/tempergraph/improve/filing.py`, lines 2153-2162)
- PBD-B11, PBD-B12, PBD-B16: the thread is a shared field of its own, and an event is shared only through the machine's records, since a free text holds no event; from criterion 7 and OEV-B1
- MUT-B1: a waiting create dropped as `muted` counts among the sightings held back; from ISS-B17
- CID-B7: a proposal made for a cause without a failing thing counts as the latest for its failing things; from LOP-B15 (a finished proposal is not drafted again with nothing new)
- SAC-B11: a sighting that waits is counted by the next; from SAC-B5 and SAC-B10
- LOP-B18: a defect record's cluster is open to every final exit; tested, existing behaviour that LOP-AC22 named and the spec did not state (`plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py`, lines 144-148; `plugins/tempergraph/engine/tests/test_loop_own_proposals.py::test_lop_ac22_the_cause_of_a_defect_record_is_proposed_for_by_the_next_ordinary_run`)
- LOP-B21: a failed look stops the draft; from ISS-B6 (a failed read keeps a create waiting)
- PVW-B4: a cause whose reads fail is reported as not decided; from ISS-B6

## Open questions

- None

## Left to the plan

- The verb that lists the mutes, its output and where the since-when and versions are kept (U7); MUT-B1 and MUT-B4 state the facts kept and the rule for a newer version
- The verb or option that runs the preview, and how its counts print (PVW)
- A comment that takes a naming back has no closed form today, so `not a duplicate of #<n>` reads as a naming of `<n>` (`plugins/tempergraph/engine/src/tempergraph/improve/bindings.py`, lines 55-57); left to the next slice
- Two machines share no hold: ICAP-B17 covers one machine, whatever its state roots and engine home folders
- The hold of a cause cannot live in the engine home, where it lies today and the cap's lock stays (ICAP-B12; `filing.py` lines 2158-2162), since ICAP-B17 covers engine home folders of their own
- Which events each report covered has to be kept or rebuilt from the machine's records (OEV-B5, PBD-B16)
- How the following findings of a report are recorded when the leading finding's create waits or its binding cannot be read: OEV-B10 gives them the report's URL, and there is none yet
- How a dry run records a following finding: LFS-B8 and LFS-B14 speak of causes, and OEV-B14 routes no follower by its own cause
- PBD-B2's candidates by token are listed in no new issue (PBD-B7, PBD-B11); they only decide whose comments PBD-B3 reads
- A waiting create is delivered today to an open issue that holds any of its lines (`filing.py`, lines 1726-1835), which ISS-B16 changes to the matching of CID-B3
- An issue whose comments cannot be read keeps no sighting today (`comments_unreadable`, `filing.py` line 2012); whether it should wait is not asked
- Old waiting entries, comment records and `comment_capped` report rows of a state root: ISS-B16 delivers an old waiting entry as a sighting; how old report rows are read is the plan's
- The change note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` (next free id at the run's base, `line` within 25 words and 200 characters)
- The guide `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (lines 42-72) and its test `plugins/tempergraph/engine/tests/test_hold_filing_guide.py` (lines 85-92, and lines 117-122 that pin the parameter `seen_again.max_per_issue_per_day` and its source) tell of the bound and of the duplicate close
- Tests that assert the bound change with it: `test_loop_issues.py` (lines 471-472), `test_cause_bindings_run.py` (lines 248-281), `test_cause_prebinding.py` (lines 377-379), `test_dry_run_drafts.py` (lines 334-372), `test_friction_replay.py` (lines 52-62), `test_loop_issue_cap_lock.py` (lines 122-163), all in `plugins/tempergraph/engine/tests/`

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 715-834): calls the filing and records its results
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

- `plugins/tempergraph/docs/specs/loop-event-reports.spec.md` (OEV-B1 to OEV-B14): one report for one event, and which findings are routed on their own
- `plugins/tempergraph/docs/specs/loop-held-findings.spec.md` (HLF-B7): a held finding that files later goes the same path
- `plugins/tempergraph/docs/specs/loop-cause-identity.spec.md` (CID-B1 to CID-B7): the failing thing in the cause and the older issues
- `plugins/tempergraph/docs/specs/cause-bindings.spec.md` (BND-B1, BND-B3, BND-B4, BND-B11, BND-B15, BND-B17): the named duplicate
- `plugins/tempergraph/docs/specs/loop-seen-again-comment.spec.md` (SAC-B1 to SAC-B11): the running comment
- `plugins/tempergraph/docs/specs/loop-issues.spec.md` (ISS-B3 to ISS-B7, ISS-B13, ISS-B16): match, mute, bound and waiting
- `plugins/tempergraph/docs/specs/loop-overlapping-filings.spec.md` (ICAP-B17, OVL-B1, OVL-B2): overlapping filings
- `plugins/tempergraph/docs/specs/loop-mute-listing.spec.md` (MUT-B1 to MUT-B4): the listing
- `plugins/tempergraph/docs/specs/cause-prebinding.spec.md` (PBD-B3, PBD-B7, PBD-B8, PBD-B10 to PBD-B16): candidates
- `plugins/tempergraph/docs/specs/loop-own-proposals.spec.md` (LOP-B17, LOP-B19 to LOP-B21): the proposals
- `plugins/tempergraph/docs/specs/loop-filing-preview.spec.md` (PVW-B1 to PVW-B5): the preview
- `plugins/tempergraph/docs/adr/a-named-duplicate-binds-on-any-close-and-no-count-holds-a-sighting.adr.md` (lines 55-81): why a named duplicate binds on any close and what is taken as write access
- `plugins/tempergraph/docs/specs/loop-report-fields.spec.md` (LRF-B13, LRF-B15, LRF-B24): sentences of a defect report
- `plugins/tempergraph/docs/specs/artifact-lens.spec.md` (ALN-B34 to ALN-B36): one finding per cited criterion or standard
- `plugins/tempergraph/docs/specs/judge-fault-findings.spec.md` (JFF-B10, JFF-B11): the catch-all finding as one case of the event rule
- `plugins/tempergraph/docs/specs/self-improvement.spec.md` (SIL-B2): de-duplication by cause
- `plugins/tempergraph/docs/specs/loop-report-conditions.spec.md` (LRC-B14): the other causes of a pause
- `plugins/tempergraph/docs/specs/loop-filing-state.spec.md` (LFS-B14, LFS-B17): dry runs and withheld reasons without the bound
- `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (lines 232, 1492, 1655-1801, 1920-2052, 2128-2182): deciding, reading issues, comments, close reasons and holds
- `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` (lines 452-460, 518-700): failed ids and how findings are derived
- `plugins/tempergraph/engine/src/tempergraph/improve/codehost.py` (lines 33-60, 158-200): the reads a code host offers
- `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (lines 130-170): the loop's choice of what to draft
- `plugins/tempergraph/engine/src/tempergraph/improve/bindings.py` (lines 38-57, 140-185): whose words bind a cause
- `plugins/tempergraph/engine/src/tempergraph/improve/prebinding.py` (lines 83-140): candidates of a new issue
- `plugins/tempergraph/engine/src/tempergraph/improve/issue_context.py` (lines 806-849): requirement and cost of a report
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` (lines 113-175): where the mutes of a workflow are listed
- `plugins/tempergraph/engine/src/tempergraph/improve/reports.py` (lines 31, 285-300): the `comment_capped` reason
