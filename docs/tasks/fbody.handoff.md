# Hand-off: fbody

## Problem

A loop issue and its "seen again" comment drop facts that the finding or the run's records already hold: the ids a check failed, the error class of an engine error, the status of each criterion of a judgement, the item of a mapped unit, the session and figures of a digest finding, and the record that made the finding when the excerpt is full. An `engine_error` finding names no failing thing, so the filing rule never files it. Discovery wrote one new capability spec for these facts, edited the excerpt rule and the failing-thing rule in place, and left the code to the plan.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/loop-failure-facts.spec.md` (LFF-B4 failed ids, LFF-B5 error classes, LFF-B6 sessions and figures on the evidence line, LFF-B7 the words `not recorded`, LFF-B8 only ids, enums and numbers, LFF-B9 `failed`, `error` and `item` on an excerpt line, LFF-B10 each criterion with its status). The body sections stay as `loop-issues.spec.md` ISS-B2 states them; the evidence line already exists (ISS-B12).
- G2: `plugins/tempergraph/docs/specs/loop-failure-facts.spec.md` (LFF-B11, which records the excerpt keeps first) and `plugins/tempergraph/docs/specs/loop-issues.spec.md` (ISS-B10 and ISS-AC10 edited so that "the last 40" holds only when no record made the cause).
- G3: `plugins/tempergraph/docs/specs/loop-failure-facts.spec.md` (LFF-B2 sessions, LFF-B3 figures, LFF-B6 shown on the line). No existing behaviour needed extracting: the digest causes stay as SRV-B12 and SRV-B31 state them (read in `digest.py` 412-472, which returns `unit`, `cause` and `count` only), and no spec stated what a digest finding carries. The owner named in the note, `friction-causes.spec.md`, holds about 1 KB of room, so the new fields are in the new spec and `friction-causes.spec.md` points to it from `Does not own`.
- G4: `plugins/tempergraph/docs/specs/loop-failure-facts.spec.md` (LFF-B1 `errors` on the finding, LFF-B5 shown on the line) and `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B17 counts an error class as a failing thing; FFD-AC17).

## Uncertainties closed

- U1: Answered: the records a cause is made from are the ones `causes.derive` reads: `check` FAIL records that are not environmental for `check_fail` (`causes.py` 357-365), `judgement` records that hold the blocker and the gate or pause that followed for `judge_blocked` (366-370, 309-316), the unit's last failed `check`, last `judgement` and the budget `pause` for `retries_spent` (386-391), `engine_error` records for `engine_error` (375-376), and the digests of the segment's sessions for the digest causes (`digest.py` 412-472). LFF-B11 states the rule by reference to those causes, with the finding's `sessions` for a digest cause, and does not list kinds; the plan derives the mapping from what `derive` reads. When the records that made the cause are themselves more than 40, the latest of them show.
- U2: Answered: the class is a finding field, `errors`, and the cause key stays `engine_error`. The fingerprint is a hash of side, workflow, cause and unit (`record.py` 128-129, 294), so a detail on the cause would change every `engine_error` fingerprint and stop matching open issues (SIL-B2); a field changes none. The field needs `ANSWER_FIELDS` (`record.py` 159-160) and the row assembly of `causes.py` 451-457. Assumption A2 holds. LFF-B1 states it; FFD-B17 counts it.
- U3: Assumed: the figures are those the task's own table names, `changed_read` and `changed_total` for `judge_unread_pass` and `judge_partial_read` and `prior_overlap` for `retry_same_path` (`digest.py` 308-319, 452-462), and every other digest cause that a segment's session made names its session key and no figure; `declared_unused` is made from earlier runs, names no session and gets none. If wrong: the owner wants the numbers of the other digest causes too (turns over 200k, peak context, the shell-for-files count); each adds a name to LFF-B3 and one test.
- U4: Answered: one fixed phrase, `not recorded`, in the body and in a comment alike. The repository already uses it as the word for a missing fact: CON-B1 (`contracts.spec.md` 135-138), HUM-B19 (`gate-and-human.spec.md` 166), and the code of `improve/child.py` 336-345. LFF-B7 states it for the evidence line and for a judgement line; it is never zero and never an empty list. Assumption A4 holds. FRC-B15 treats a missing fact the other way (no finding is made); that is the finding layer and stays as it is.
- U5: Assumed: the shown ids stay bounded by the caps of the facts themselves: `failed` at most 20 (FFD-B20, CHK-B26), `errors` at most 20, `sessions` at most 20 entries, a judgement line at most 20 criteria with the blockers first (LFF-B10), and the excerpt at most 40 lines (ISS-B10). No spec or code bounds the size of a whole body or comment (searched `improve/` for 65536 and body limits: nothing), and a write the code host refuses already goes back to the outbox (LIT-B5), so no size rule is written. If wrong: a body over the host's limit is refused and waits in the outbox; the plan adds a bound and a behaviour. The old clip of `_safe` to 10 list items and 12 map pairs (`issue_context.py` 38, 42) is in no spec.
- U6: Answered: ISS-B10's first and third scenarios stay true; the second ("55 records, the last 40, 16 left out") stays true only for records none of which made the cause, which is the fixture of `tests/test_loop_issue_context.py` 138-145 (`attempt_start` records only). The scenario gained that premise, the sentence dropped "earlier" from the count of what was left out, and ISS-AC10 was reworded; LFF-B11 holds the new choice of lines. The excerpt code is `issue_context.py` 64-99.
- U7: Answered: the byte sizes were measured by probing each file (the specs may not exceed 30,720 bytes, `tests/test_spec_budget.py` 45-52). Before this change `loop-issues.spec.md` held between 29,560 and 29,624 bytes, `session-review.spec.md` 30,700 to 30,719 (no room), `friction-causes.spec.md` 29,500 to 29,749 and `friction-filing-decisions.spec.md` 29,250 to 29,499, and `overview.spec.md` 30,680 to 30,719. The new behaviours therefore went into one new spec, `loop-failure-facts.spec.md`, and only ISS-B10, ISS-AC10, FFD-B17 and FFD-AC17 were edited in place. `tests/test_spec_form.py` 83-87 requires the overview to link every spec, so the overview gained a line, and its `friction-causes.spec.md` line was shortened to stay under the cap; every edited spec was probed again and stays under 30,720 bytes.

## Changed documents

- `plugins/tempergraph/docs/specs/loop-failure-facts.spec.md`: new (LFF-B1 to LFF-B11, LFF-AC1 to LFF-AC11)
- `plugins/tempergraph/docs/specs/loop-issues.spec.md`: ISS-B10 (count wording), its second scenario, ISS-AC10, and a `Depends on` row for the new spec
- `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md`: FFD-B17 (an error class names a failing thing; the sentence now cites SIL-B18 by id and says "it names one"), its first two scenarios, FFD-AC17, and a `Depends on` row for the new spec
- `plugins/tempergraph/docs/specs/friction-causes.spec.md`: one `Does not own` row that points to the new spec; no behaviour changed (collateral, reported)
- `plugins/tempergraph/docs/specs/overview.spec.md`: a line for the new spec (required by `tests/test_spec_form.py` 83-87); the line of `friction-causes.spec.md` shortened to keep the overview under 30,720 bytes (collateral, reported)

## Decisions

- The triage note lists no owner decision (`Owner decisions`: None), so none was asked or defaulted.
- The error class is a finding field, not a detail of the cause, so the cause key and the fingerprint stay (assumption A2 of the note).
- The new facts live in one new capability spec because the three owner specs have no room and the engine's overview must name every spec (U7); no decision record was written, because nothing here is costly to change or contradicts an accepted record.
- The fixed words for a missing fact are `not recorded` everywhere (assumption A4 of the note).
- Assumption A5 of the note holds: no spec of the capability list is marked `Kind: architecture`, and no accepted record or spec behaviour is contradicted.

## Inferred behaviours

- LFF-B1 (each class once, in alphabetical order, at most 20, no field when none): read in `causes.py` 250 and 454, the shape of `failed`, and FFD-B20; the task asks only that the finding carries the class.
- LFF-B2 (every digest cause except `declared_unused`, at most 20 entries): read in `digest.py` 412-472, where each cause but `declared_unused` counts one digest; the task names the session only for a digest finding.
- LFF-B8 (a status word is allowed although `N/A` holds a slash that ISS-B10's shape refuses): read in `run/judging.py` 21 and `issue_context.py` 20.
- LFF-B10 (at most 20 criteria, blockers first, the count of those left out): the cap follows CHK-B26 and FFD-B20; the task asks for each criterion with its status.
- LFF-B11 (the latest of the records that made the cause when they alone are more than the excerpt holds): no source; a closed order needs it.
- ISS-B10 scenario 2 (the premise that no record made the cause): tested in `tests/test_loop_issue_context.py` 138-145.

## Open questions

- None

## Left to the plan

- U8 (Detail): the key that names the item is `item` in the run log (`run/nodes.py` 605, 1610, 2082, 2219); LFF-B9 uses the run log's own key names for the excerpt line (`failed`, `error`, `item`); the plan confirms the `key=value` form of the line and the form of the evidence line.
- The shape of a `sessions` entry (its key and the digest's own figure names, as LFF-B2 and LFF-B3 state) and how the evidence line writes it.
- The mapping from each cause to the records that made it (U1), derived from what `causes.derive` reads; a digest cause is mapped to the run-log records that carry its session's key.
- A judgement record's `statuses` is a list of `{n, id, status}` in the engine (`run/judging.py` 327, `run/nodes.py` 2082), while the fixture of `tests/test_loop_issue_context.py` 32-33 writes a map; `_safe` drops the list today. The plan decides whether the map shape stays accepted.
- `N/A` holds a slash, which the id shape refuses; the five status words of JDG-B13 are an allow-list in LFF-B8.
- A criterion id of 65 to 80 characters passes `causes._id` (80) and fails the 64-character shape of ISS-B10; the plan decides whether it is cut when the finding is made or left out and shown as `not recorded` when it is shown.
- A finding made before this change holds no `failed`, `errors` or `sessions` and shows `not recorded`; no backfill is written (assumption A3, out of scope).
- The thread-level merge of `failed` across segments for `resume_no_progress` (`child.py` 583-586) has no counterpart for `errors` or `sessions`; the issue shows the segment's finding.
- A scope-level `engine_error` record (`run/runner.py` 506-666) names no unit: its finding holds `errors` but files nothing, because FFD-B17 needs a unit.
- Each new test carries the id of its criterion (LFF-AC1 to LFF-AC11, ISS-AC10, FFD-AC17); the existing 55-record test pins the old wording and is brought to the new scenario.
- Versions and change-note ids are assigned at merge, as the task says.

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (569-596): builds the candidates with the run's records and facts, and merges `failed` over segments; the context reaches the issue and the comment through it.
- `plugins/tempergraph/engine/src/tempergraph/improve/prebinding.py` (4): its comment holds ids and numbers only, in ISS-B10's words.
- `plugins/tempergraph/engine/src/tempergraph/improve/review.py` (587, 591): reads `prior_overlap`, `changed_total` and `changed_read` from the digests too.
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (1985): writes `changed_read` into the judge's digest source (`_judge_count`).
- `plugins/tempergraph/docs/specs/cause-bindings.spec.md` (9, 54), `cause-prebinding.spec.md` (12, 50), `loop-filing-state.spec.md` (15, 118, 157) and `loop-issue-text.spec.md` (11, 47): cite ISS-B10 as the guard against free text; unchanged, and ISS-B10 keeps its id.
- `plugins/tempergraph/engine/tests/test_filing.py` (19-23, 51, 172) and `tests/test_loop_issues.py` (88, 103): use `cause="engine_error"` findings that file because the shared fixture holds `failed`; they do not assert a class.

## Reading list

- `plugins/tempergraph/docs/specs/loop-failure-facts.spec.md` (LFF-B1 to LFF-B11, LFF-AC1 to LFF-AC11): the behaviours and criteria the plan implements and the tests carry
- `plugins/tempergraph/docs/specs/loop-issues.spec.md` (ISS-B10, ISS-AC10, ISS-B12): the excerpt rule and the evidence line the new facts join
- `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B17, FFD-B20, FFD-AC17, FFD-AC21): the failing-thing rule and the shape of `failed`
- `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B11 line 18, SRV-B12 line 30): the digest fields and the digest causes
- `plugins/tempergraph/docs/specs/judge-read-share.spec.md` (SRV-B31 lines 100-107): the judge causes
- `plugins/tempergraph/engine/src/tempergraph/improve/issue_context.py` (LOG_KEYS 22-25, `_safe` 29-47, `log_lines` 64-99, `build` 181-192): the allow-list, the clip and the excerpt choice
- `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (NAMING_CAUSES 32, `_names_failing_thing` 253-261, `_context` 340-346, `_log_rows` 401-406, `_figures` 433-442, `body` 479-499, `comment_body` 502-513): where the evidence line, the excerpt and the failing-thing rule are written
- `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` (`_id` 158-160, `add` 281-285, check 357-365, judgement 366-370, engine error 375-376, row assembly 451-458): where the finding gets `failed` and would get `errors`
- `plugins/tempergraph/engine/src/tempergraph/improve/record.py` (`fingerprint` 128-129, `ANSWER_FIELDS` 159-160, `record_exit` 265-299): the fields that reach a finding and the digest causes' join
- `plugins/tempergraph/engine/src/tempergraph/improve/digest.py` (`build` 243-330, `causes` 412-472): where the session key and the figures are known and dropped
- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (569-596): the context and candidates the filing reads
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (`check` record 1199 and 1610, `judgement` record 2082, `engine_error` records 314, 605, 924, 1153, 1329): the records and keys the excerpt shows
- `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (STATUSES 21, statuses 327): the status words and the shape of `statuses`
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (`failed_ids` 607-613): the cap of 20 on a check's `failed`
- `plugins/tempergraph/engine/src/tempergraph/run/mapping.py` (ITEM_ID 26): an item id is a slug of at most 40 characters
- `plugins/tempergraph/engine/tests/test_loop_issue_context.py` (RECORDS 19-38, body test 105-125, 55-record test 138-145): the fixture and the tests to bring to the new shape
- `plugins/tempergraph/engine/tests/test_spec_form.py` (83-87) and `tests/test_spec_budget.py` (45-52): the overview and budget checks the specs must keep passing
