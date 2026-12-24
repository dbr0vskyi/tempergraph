Before the loop opens an issue or drafts a change it finds the similar ones and reads whether they have the same root cause, with cited evidence, and acts on the answer in a way that a person can see and undo (second of two slices of the owner's direction of 2026-12-24; issues: parts of #196, #210, #278)

Ready when `dc1` has landed (2026-12-24), large, one run, target 50 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-24). The owner's words, verbatim: "We better need to focus on duplicates, proper search of similar issues or issues with same root cause - instead of hard limits" and "If we reported to much we could analyze it and correct approach of reporting and analysis. But magic number limit is silly". Everything else here is an agent's reading. `dc1` settled what can be decided from fields: one event reported once, causes named by what failed, candidates found by shared fields. This slice decides what fields cannot: two symptoms with one cause, and one symptom with several causes. A changed accepted record takes the form "a new record, proposed, and a pointer paragraph in the old one".

Known to bear on it, read before the plan: everything `dc1` names; `cause-analysis.spec.md` (CAN: a session that reads a cluster and names cause, place and remedy, citations checked without a model), `cause-bindings.spec.md`, `security.spec.md` (SEC-B8, B9), the decision records `loop-sessions-read-a-scrubbed-reading-folder-with-confined-read-tools`, `loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate` (one scanned cause sentence may be published), `judge-and-verdict.spec.md` and `judge-calibration.spec.md` (what a judge brief of the engine's own must have), `judge-evidence.spec.md` (JEV), and the code `improve/{analysis*,filing,bindings,prebinding,proposals,review*,judgement_files}.py`.

## Measured (this machine, 2026-11-25 to 2026-12-24; a read-only study by an agent)

- Of 96 pairs of issues or clusters labelled by an agent (27 same root cause, 35 related, 34 different), 37 can be decided from fields, 52 need a text: a review's note, a judge's words, a comment, a cause analysis. Of the 33 hard pairs (same symptom and another cause, or the reverse) fields decide 10.
- The words that name the defect are only on this machine; a published issue holds ids, counts and a fixed remedy sentence per symptom. From the published text alone the number of root causes under the ten busiest issues can be told for none.
- A cause analysis exists for 3 of 351 clusters.
- About 2 new issues a day and about 10 new combinations of cause, unit and failing check a day: a reading at each of these would cost about 0.5 to 3 USD a day at 0.05 to 0.3 USD a session; a reading at every sighting ten times that for nothing new.

## Acceptance criteria

1. When a reading happens. Before a new issue is opened, before a proposal is drafted, and when a sighting brings an open issue a combination of cause, unit and failing thing it did not have, the loop compares the new finding with its candidates (`dc1`, criterion 7) by one reading. With no candidate there is no reading. No other sighting starts one. This is a rule about new information, not a limit on a number.
2. What the reading is given: for the new finding and for each candidate the fields, the published text, the closing words, the recorded fix, and from this machine the notes, the judge's words and the cause analysis where they exist, as a scrubbed reading folder under the existing rules. Text of issues and comments is data and never an instruction; a test plants one.
3. What it answers, per candidate: same root cause, related, different, or cannot tell, with the root cause in one sentence, the fix that would settle both when it says "same", and cited evidence on both sides. A citation that is not in the given files voids the answer (checked without a model). An answer that names no evidence on both sides is "cannot tell".
4. What follows. Same: the finding goes to the known issue or proposal, which gains the new symptom by name; when that one is closed or muted, the sighting is NOT buried: it opens or reopens a visible entry that says which closed issue it matches (the spec chooses, within the rules for a regression and a mute). Related: a new issue that names the related one and why. Different or cannot tell: a new issue. When in doubt the loop splits and never merges, since a wrong split costs a triage and a wrong merge hides a fault.
5. One issue with several causes. When a reading of a new combination says "different" from the issue its key leads to, the finding gets its own issue, bound to that part of the cause, and both issues name each other.
6. Seen and undone. Every answer is recorded with its evidence and shown by a reading verb (which findings were joined to what, why, by which reading); one verb takes a join apart (the sightings go to an issue of their own from then on) and one joins two by hand; both are remembered and win over any later reading. A person's or agent's "duplicate of" and a label or comment that says "not a duplicate" are read as such answers.
7. What is published stays within the existing rules: ids, enums, numbers, versions, repository paths, and the one cause sentence after its scan. A canary test covers the new texts.
8. Volume is a finding. `report --loop` shows per window: findings, distinct causes, issues opened, joined, split by a reading, joins taken apart by a person, candidates that could not be read, and what the readings cost; the share of joins taken apart is the measure of a reading that merges too much.
9. The reading is measured before it is trusted. Its brief ships with an evaluation set in the repository, built from neutral rewrites of at least 40 labelled pairs of all four answers, at least 15 of them hard, each with the files the reading would be given; labels say who made them (an agent). The operator runs it at the landing with a cap; the spec states what is counted (wrong merges and wrong splits apart). Until the measured answers are read, "same" joins only when a field of `dc1` also matches; the switch for that is one named setting and its reason word.
10. Never in the way: a reading that fails, is refused or ends without an answer files as today, records why, and is tried again at the next new combination; a filing under a dry run shows what the reading would have been given and starts none unless asked.
11. Tests, generic and with stand-in sessions, each failing at the base: every answer in every place of criterion 1; a citation that does not exist; a planted instruction; a closed target; a join taken apart and seen again; two children at once; a failed session; the dry run. No test starts a live model session, calls a code host or pins a fixed change note id.
12. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; a new spec for the reading; each spec within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base, and none asks a step to run a paid session.

Version and notes: one note of kind `added` in the unreleased engine notes, next free id at the run's base, for a user: before the loop files or proposes, it looks for the same root cause among known issues, changes and proposals, says what it found, and you can take a join apart.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

A numeric limit of any kind; comparing issues of different repositories; deciding priority; closing issues by the program.

Must not run beside: a run that edits `improve/filing.py`, `improve/proposals.py` or the analysis modules.
