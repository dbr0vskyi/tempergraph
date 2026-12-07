# Triage: f4a

## Task

`batch-queue/tasks/f4a-dry-run-record.md` (issue #369, part 1): a dry run records the whole would-be write (new issue or comment, target, title, body) so later steps can be measured on stored drafts. Engine only; writes nothing to a code host.

## Acceptance criteria

1. A dry-run record of a group that a filing would send as a new issue says so and holds the target repository, title, labels and body; one that a filing would send as a comment on an open loop issue says so and holds the repository, the issue number and the comment text. A pre-bind record holds the comment text as well.
2. For one fixture, the title and body of the dry-run record equal, byte for byte, what a filing sends to a memory code host; the draft is kept on the machine where the thread's owner can read it and is written to no code host.
3. The records hold ids, enums and numbers only: the canary test for free text (ISS-B10) covers them. Existing readers of `would_file` and `would_bind` (the loop's summary, the cap count of ICAP-B11) give the same figures as before, with new issues and comments counted apart.
4. The behaviour is stated in the engine's specs within their byte budgets (`self-improvement.spec.md` has no room: `cause-prebinding.spec.md` or `loop-filing-state.spec.md`), each new test carries the id of the criterion it proves, and the engine suite, `ruff check src tests` and `mypy` pass.

## Intent

- Goal: stored dry-run drafts that are exactly what a filing would send, so that every later step of the loop reporting sequence (grading, publish check) can be measured on them without touching a code host.
- In scope: the dry-run record of a would-be new issue, a would-be comment on an open loop issue and a pre-bind (comment text); the draft kept on the machine; the readers of `would_file` / `would_bind` keeping their figures; the spec statement and tests.
- Out of scope: the grading verb (`f4b`); the publish check (`f2a`); the token rule of a pre-bind (`i196c-0`); any workflow package; any write to a code host; rewriting an accepted decision record.
- Assumptions:
  - A1: the "Proposed design" of the task (payload stored owner-only in the run's folder, record names it, matched group written as `would_comment`) is not binding and discovery may choose otherwise. If wrong: the spec wording and record shape change, the criteria stay.
  - A2: the dry-run draft is built by the same code path a filing uses for its title, body and comment text, so that byte equality (criterion 2) holds by construction. If wrong: a second builder must be kept equal by test and the change exceeds the quick lane.
  - A3: no accepted decision record is contradicted (the task names `the-engine-names-no-workflow` and says none moves). If wrong: an owner decision is added at discovery.
  - A4: the labels of a new issue are the label list of ISS-B9 as a filing sends it. If wrong: criterion 1's "labels" needs another source.

## Existing documents

- `plugins/tempergraph/docs/specs/cause-prebinding.spec.md`: PBD-B9 (dry run shows the pre-bind as `would_bind` with cause key, number and rule, no text), PBD-B10 (a dry run reads and writes nothing); its open question about closed issues is unrelated
- `plugins/tempergraph/docs/specs/loop-filing-state.spec.md`: LFS-B2 (a dry run's findings are `would_file` records, except a pre-bind's `would_bind`), LFS-B5 (the loop summary's `filing`), LFS-AC7 (title of each finding in `would_file`)
- `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md`: ICAP-B11 / ICAP-AC11 (a dry run gives `would_file` for each finding, `capped`, `count_unreadable`; a cause a filing would mute takes no place)
- `plugins/tempergraph/docs/specs/loop-issues.spec.md`: ISS-B2 (body sections), ISS-B7 (the "seen again" comment), ISS-B9 (labels), ISS-B10 (run-log excerpt with no free text), ISS-AC10 (canary)
- `plugins/tempergraph/docs/specs/self-improvement.spec.md`: SIL-B6 (dry run files nothing); no room per the task
- `plugins/tempergraph/docs/specs/security.spec.md`: SEC-B9 (named by the task; to be read at discovery for owner-only storage)
- Code: `improve/filing.py` `_dry_group` (lines 815-870) records `would_bind` (cause key, repo, number, rule) and `would_file` (op, repo, title, fingerprint, reason, capped, note); a group matched to an open loop issue (`_match_open`) is recorded as `would_file` although a filing would comment. No body, labels or comment text are stored.

## Uncertainties

- U1 data: criterion 1 says the record "holds" the body and comment text, criterion 3 says the records hold ids, enums and numbers only. Which holds the free-text-bearing draft, the record or a file the record names, and does the existing `title` in `would_file` stay in the record? Shapes the behaviours written and the canary test. Route: docs
- U2 names: what the op of a would-be comment is (the design proposes `would_comment`) and what a would-be new issue's record is called; existing readers and ICAP-AC11 / LFS-B2 say `would_file` for each finding. Shapes which spec behaviours change. Route: code
- U3 existing behaviour: which readers count `would_file` and `would_bind` (loop summary, cap count) and how "counted apart" is shown without changing existing figures; a matched group today is counted as `would_file` (30 of 156 records on one machine). Shapes the summary behaviour and which spec states it. Route: code
- U4 data: where the draft is stored (the run's folder), its file name and format, and what "owner-only" means for permissions. Shapes the storage behaviour. Route: docs
- U5 life cycle: what happens to the stored draft on a resumed or repeated dry run of the same thread (overwritten, appended, kept per exit). Shapes the behaviour. Route: code
- U6 limits: the byte budgets of `cause-prebinding.spec.md` and `loop-filing-state.spec.md` against the text to add; which of them owns the rule. Detail the plan can settle. Route: plan
- U7 failures: what a dry-run draft holds for a group capped (`capped`) or whose read failed (`note`); whether a draft is stored for it. Detail of the record. Route: plan

## Gaps

- G1 spec gap: a dry-run draft (new issue with repository, title, labels, body; comment with repository, number and text; pre-bind comment text) equal to what a filing sends. Owner: dry-run filing in `loop-filing-state.spec.md` (alongside `cause-prebinding.spec.md` PBD-B9). Searched `plugins/tempergraph/docs/specs/` for "would_file", "would_comment", "draft", "body" with "dry": only title, `would_bind` without text and `capped`. Findable
- G2 existing behaviour: a group that matches an open loop issue is recorded as `would_file` in a dry run although a filing would comment. Owner: `loop-filing-state.spec.md` (LFS-B2, which says `would_file` for each finding). Read `filing.py:833-834` and `868-870`; no spec states it. Findable
- G3 spec gap: the draft is kept on the machine, readable by the thread's owner, and written to no code host. Owner: `loop-filing-state.spec.md`; `security.spec.md` (SEC-B9) to be read for the storage rule. Searched specs for "owner-only" and dry-run storage: nothing for drafts. Findable
- G4 spec update: counting the would-be comments apart from new issues in the loop summary and the cap count. Owner: `loop-filing-state.spec.md` (LFS-B5) and `loop-issue-cap.spec.md` (ICAP-B11). They state `would_file` counts only. Findable
- G5 spec update: the canary for free text (ISS-B10, ISS-AC10) covering dry-run records. Owner: `loop-issues.spec.md`. It covers issues and comments, not dry-run records. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
