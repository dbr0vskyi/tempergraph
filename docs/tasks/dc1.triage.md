# Triage: dc1

## Task

`batch-queue/tasks/dc1-one-event-is-reported-once-a-cause-is-named-by-what-failed-and-no-sighting-is-held-back-by-a-count.md` (issues #389, parts of #390 and #411): the engine's loop files one report for one event, names what failed, honours "duplicate of", makes no second issue under concurrency, holds no sighting back by a count, and shows what a mute holds. First of two slices; no model call in this one.

## Acceptance criteria

1. One event, one report. Findings of one thread that come from the same event (the same pause, exit or send-back, as the run's records say) are filed as one issue or one comment: under the finding nearest to what failed, with the others named in it as what followed from it. The spec states by which record fields two findings are one event and which of them leads (a failing check or blocking criterion before the send-back, the spent budget and the pause it led to). The findings themselves, their fingerprints and every count stay as they are; only what is published is joined.
2. The cause names what failed. Where a finding holds a structured field that names the failing thing (a check id, a criterion, a standard), the cause holds it: findings of different failing checks are different causes with their own count, mute, binding and issue; findings with no such field stay as today. An open issue made under the old key keeps its sightings: the spec says how an old issue and the new causes meet, so that the change of the key opens no wave of new issues for faults that are already tracked, and nothing is closed by the program.
3. A named duplicate is honoured. A closed loop issue whose latest comment by a person or an agent with write access names the issue it duplicates, in the words the duplicate close already accepts, binds the cause to that issue whatever the close reason is. A close with no such words mutes as today.
4. Two loop children filing the same cause at the same moment make one issue. The spec says why the existing lock did not hold for #647 and #648 (find it: the reads before the lock, the list read by the code host, two lock homes) and a test reproduces that order of events.
5. No sighting is held back by a count. The bound of one "seen again" comment a day goes. In its place an issue has one running comment of the loop that is edited with each sighting (the edit exists) and shows since when, how often, in which versions and units; when the code host refuses the edit, the sighting waits like any refused payload. Nothing is recorded `comment_capped` any more.
6. What a mute holds is visible. A reading verb and the loop report list, for each muted cause, the issue, since when, how many sightings it held back since, and in which versions, so that a person can see a new fault under an old mute; a sighting in a workflow version newer than the close says so there.
7. Candidates by fields. The candidates shown in a new issue, and handed to the next slice, are found by shared fields (criterion, check id, standard, unit, the event, the commit of a recorded fix) among open and closed issues of the loop AND issues written by people or agents, open pull requests and earlier proposals, with the shared fields named; a match by a common symptom word alone is not listed. The spec gives the order and says what was searched and what could not be read.
8. Proposals use the same causes: before the loop drafts a change for a cause it looks for a live proposal, an open pull request and an open issue with the same cause at any unit, and joins instead of drafting a second one; the record says what it found.
9. Tests, generic and model-free, each failing at the base, against a memory code host: one test for each measured case above; the change of the key with an old open issue, an old muted one and an old binding; a run with one pause and four findings; two children at once; a refused edit; the privacy canary over every new line that is published. No test starts a live model session, calls a code host or pins a fixed change note id.
10. Checked on the real store without writing: a dry run over this machine's stored threads (the operator runs it at the landing) prints, for the 66 issues' findings, how many issues the new rules would have made and which old issue each cause meets; the verb or script for it is part of the change if the existing dry run cannot do it.
11. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

## Intent

- Goal: a maintainer's triage queue holds one tracked item for each fault, found by matching causes and not by numeric limits, and no sighting of a fault is silently lost
- In scope: criteria 1 to 11 in the engine (`plugins/tempergraph`); correcting the friction-style sentences in the issue of a `defect:<kind>:<criterion>` cause that no judge blocked ("Blocked by the judge", "Against which requirement: not recorded", a run cost printed as raw data; the task's start note); a change note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` (next free id at the run's base, for a user, `line` within 25 words and 200 characters) saying the loop files one issue for one event, names what failed, honours "duplicate of" and no longer holds sightings back; a changed accepted decision record as a new proposed record with a pointer paragraph in the old one; verification by the engine's commands in `tempergraph.commands.json` and `python .github/check-versions.py --base origin/main --head HEAD`
- Out of scope: judging whether two causes have the same root cause (slice `dc2`); any new numeric limit; closing, reopening or relabelling issues by the program; the texts of remedies; naming any workflow package, unit or criterion in engine source or tests; running the tests at the base (made at the landing review)
- Assumptions:
  - A1: `pa1`, `le1` and `jm1` are in this base (trunk `30d2e7db1`) and no other run edits `improve/filing.py`, `improve/causes.py` or `improve/proposals.py`. If wrong: the change conflicts at landing
  - A2: the JFF-B11 companion match of `jm1` becomes one case of criterion 1's rule and no second mechanism stays beside it (the task's start note). If wrong: two joining rules disagree on which issue a pause goes to
  - A3: a new spec behaviour that needs room goes into a spec split by capability, not into a spec already near 30,720 bytes. If wrong: the spec budget check fails

## Existing documents

- `plugins/tempergraph/docs/specs/loop-issues.spec.md`: one issue per cause key without the unit (ISS-B7), mute and regression (ISS-B3, ISS-B4), one comment a day (ISS-B13), waiting entries (ISS-B16, ISS-B17)
- `plugins/tempergraph/docs/specs/loop-seen-again-comment.spec.md`: one edited comment per cause on a loop issue, with count and units from the state root's record (SAC-B1 to SAC-B10); no since-when, no versions
- `plugins/tempergraph/docs/specs/cause-bindings.spec.md`: a duplicate close binds a cause by a person's `duplicate of #<n>` (BND-B1), agent comments excluded (BND-B15), bound targets get bounded comments (BND-B3, BND-B11)
- `plugins/tempergraph/docs/specs/cause-prebinding.spec.md`: candidates by token and by line, and `## Possibly related` (PBD-B2, PBD-B7)
- `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md`: the lock per cause for overlapping filings (ICAP-B17) and the opt-in cap on new issues
- `plugins/tempergraph/docs/specs/self-improvement.spec.md`: de-duplication by fingerprint or cause line (SIL-B2), what a friction finding carries (SIL-B12)
- `plugins/tempergraph/docs/specs/judge-fault-findings.spec.md`: a named finding matches the issue of its pause's catch-all cause (JFF-B10, JFF-B11)
- `plugins/tempergraph/docs/specs/check-failure-findings.spec.md`: one `check_fail:<unit>` finding per failed criterion id, with its own fingerprint (CFF-B1)
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` and `loop-own-proposals.spec.md`: clusters, proposals and when the loop proposes again (PRP-B9, PRP-B10, LOP-B2, LOP-B15)
- `plugins/tempergraph/docs/specs/loop-filing-state.spec.md`: dry runs of one exit (LFS-B9, LFS-B14) and `comment_capped` as a withheld reason (LFS-B17)
- `plugins/tempergraph/docs/adr/a-duplicate-close-binds-a-cause-to-the-issue-its-comment-names.adr.md`: the target is read on a duplicate close only, comments at most one a day
- `plugins/tempergraph/docs/adr/a-closed-loop-issue-mutes-its-fingerprint-or-links-a-regression.adr.md`: the mapping of close reasons to mute or regression link
- `plugins/tempergraph/docs/adr/one-loop-issue-per-cause-read-from-the-label-list.adr.md`: the cause key and the label list
- `plugins/tempergraph/docs/adr/loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md`: names the daily comment bound among what limits one fault filing many times
- `plugins/tempergraph/docs/adr/the-loop-proposes-for-each-cause-it-finds-in-every-mode.adr.md`: the loop proposes for each cause

## Architectural behaviours

- EWB-B2: meets. The task asks that engine source and tests name no package, unit or criterion of a package
- EWB-B6: meets. Every change is a general mechanism of the loop, tested with fixtures the tests make

## Uncertainties

- U1 scope: may one event join findings that differ in side or target repository (an engine finding and a workflow finding go to different repositories), or in filing outcome (the leading finding held, muted or not filed while a follower would file)? Shapes which findings are joined and what is published where. Route: code
- U2 data: which sources can criterion 7's shared fields be read from (issues people or agents wrote, open pull requests, earlier proposals, recorded fix commits), given that a free-text body holds no fields, what can the code host read, and how are they ordered? Shapes the candidate behaviours. Route: code
- U3 existing behaviour: which comments besides the one on a loop issue are written per sighting (bound target, pre-bound issue, waiting entries, analysis result), and must each become a running comment? Shapes the running-comment behaviours. Route: code
- U4 terms: does "latest comment by a person or an agent with write access" mean the newest such comment only, or the newest one that holds the words (today BND-B1 takes the newest that names a number)? Shapes when a close binds and when it mutes. Route: owner
- U5 limits: does "no sighting is held back by a count" also remove the opt-in cap on new issues, under which a create waits (ICAP-B5)? Shapes whether ICAP changes. Route: owner
- U6 terms: in criterion 8, does the loop's own open issue of the cause count as "an open issue with the same cause" that stops a draft? Nearly every filed cause has one. Shapes whether the loop still proposes for filed causes. Route: owner
- U7 names: the name and output of the reading verb of criterion 6, how "since when" and versions are stored, and how a version "newer than the close" is told. Detail of the listing. Route: plan

## Gaps

- G1 decision needed: criteria 3 and 5 contradict the accepted record `a-duplicate-close-binds-a-cause-to-the-issue-its-comment-names.adr.md` (target read only on a duplicate close; at most one comment a day); its bound on comments is also named by `loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md`, which criterion 5 contradicts. Searched `plugins/tempergraph/docs/adr/`: no record replaces either. Owner decision
- G2 decision needed: criterion 3 contradicts the accepted record `a-closed-loop-issue-mutes-its-fingerprint-or-links-a-regression.adr.md` (a close as not planned mutes) where the closing comment names a duplicate. Its later pointer replaces only the choice of how closed issues are read. Owner decision
- G3 spec gap: one event, one report (criterion 1): which record fields make findings of one thread one event, which leads, how followers are named; capability `loop-issues` (ISS-B7), absorbing JFF-B11. Searched `plugins/tempergraph/docs/specs/` for "same pause", "same segment": only JFF-B11 and LRC-B14 (other causes of a pause are named), neither general. Findable
- G4 spec update: the cause holds the failing thing (check id, criterion, standard; several or none), and what that does to cause key, fingerprint (which criterion 1 keeps), count, mute, binding and cluster key; capability `loop-issues` (ISS-B7) with SIL-B2. CFF-B1 splits findings by id but leaves the cause `check_fail:<unit>`. Findable
- G5 spec gap: how an issue, mute, binding record, comment record, waiting entry or cluster made under the old key meets the new causes, with no wave of new issues; capability `loop-issues`. Searched `plugins/tempergraph/docs/specs/` for "old key", "cause key": no rule of a changed key. Findable
- G6 spec update: a named duplicate binds under any close reason and from an agent's comment; `cause-bindings.spec.md` owns it (BND-B1, BND-B15 excludes agents, BND-B14 counts members who may lack write access) with ISS-B3. Findable
- G7 spec update: one issue for two filings at once, and why it failed for #647 and #648 (the lock waits 60 s and a hold not got is skipped; lock files lie in the engine home; reads of the label list); `loop-issue-cap.spec.md` (ICAP-B17) states only the case where the wait does not run out. Findable
- G8 spec update: no daily comment bound; one running comment with since-when, count, versions and units; a refused edit waits. `loop-seen-again-comment.spec.md` owns the comment; ISS-B13, ISS-B16, BND-B3, BND-B11, PBD-B4, LFS-B17 and the `comment_capped` records change with it. Findable
- G9 spec gap: listing what each mute holds, by a reading verb and in the loop report; the mute's capability is `loop-issues` (ISS-B3). Searched `plugins/tempergraph/docs/specs/` for "muted": the word is recorded and counted, no listing. Findable
- G10 spec update: candidates by shared fields with a stated order and what was searched and unreadable, no match by symptom word alone; `cause-prebinding.spec.md` owns candidates (PBD-B2 matches the cause code as a word; PBD-B7). Findable
- G11 spec update: before drafting, the loop looks for a live proposal, open pull request and open issue of the cause at any unit, joins, and records what it found; `loop-own-proposals.spec.md` with PRP (clusters hold the unit). Findable
- G12 spec update: the report of a cause that no judge blocked uses fitting sentences and formats its cost; `loop-report-fields.spec.md` (LRF-B13, LRF-B15) with `post-pass-defect-records.spec.md`. Findable
- G13 spec gap: a dry run over stored threads that writes nothing and prints the issues the rules would make and the old issue each cause meets (criterion 10); capability `loop-filing-state` (LFS-B9, LFS-B14 cover one exit only). Searched `plugins/tempergraph/docs/specs/` for "stored threads", "dry run": no such run. Findable

## Owner decisions

- G1: Criteria 3 and 5 go against `a-duplicate-close-binds-a-cause-to-the-issue-its-comment-names.adr.md` (and criterion 5 against the comment bound named in `loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md`). Which wins?
  - Options: a) follow the criteria and, in the same run, write a new proposed record that replaces what they change, with a pointer paragraph in each old record; b) keep the records and stop for a changed request
  - Default: b
  - If wrong: the run stops although the task states that a new proposed record with a pointer paragraph is how a record is changed, and must be started again with answer a
- G2: Criterion 3 goes against `a-closed-loop-issue-mutes-its-fingerprint-or-links-a-regression.adr.md` for a close as not planned whose comment names a duplicate. Which wins?
  - Options: a) follow the criterion and, in the same run, write a new proposed record with a pointer paragraph in the old one; b) keep the record and stop for a changed request
  - Default: b
  - If wrong: the run stops and must be started again with answer a
- U4: A closed loop issue has an older comment that names a duplicate and a newer comment by a person or agent with write access that names none. Does it bind?
  - Options: a) yes, the newest comment that holds the words decides, as today; b) no, only the very latest such comment counts, so the cause mutes
  - Default: a
  - If wrong: a later remark that withdrew the duplicate is ignored and sightings go to the named issue
- U5: Does "no sighting is held back by a count" also remove the opt-in cap on new issues?
  - Options: a) no, only the daily comment bound goes and the cap stays as it is; b) yes, the cap goes too
  - Default: a
  - If wrong: an operator who set a cap still sees creates wait in the outbox
- U6: Does the loop's own open issue of a cause stop the loop from drafting a change for it?
  - Options: a) no, a live proposal, an open pull request or an open issue that the loop did not write does, and the loop's own issue is recorded and linked; b) yes, any open issue of the cause does
  - Default: a
  - If wrong: the loop drafts a change for a cause its owner wanted left to the tracked issue

## Route

- Deliver: code
- Route: discovery
