# Unverified session end

## Purpose

Split from [session review](session-review.spec.md) by capability, keeping its ids: how the loop finds a step session that ended after a failed write, edit or shell call that nothing after it repaired, and how a reviewer may name the step's claim of success against that result. The digest keeps the end as names and numbers only (SRV-B11); a model-free signal names the session for review (SRV-B16); the reviewer reads the session's last turns and may keep the category `false_completion` only where the digest holds the fact (SRV-B19, SRV-B20). Words that read as a claim of completion are matched only while the reviewer's view is built, and never stored.

## Depends on

- `improvement-data.spec.md`: parameters with provenance (IMD-B23)

## Behaviours

### SRV-B46 The digest records how a session ended

WHEN the digest of a session is written (SRV-B11) THE recorder SHALL give it `ended_on_failure`, null when no write, edit or shell call of the session failed, else the last such failed call's `turn`, `capability`, `tool`, keyed `target` digest and `error_class`, `acted_after` (a write, edit or shell call ran after it), `recovered` (a call of the same tool and target ran after it and succeeded) and `last_ok`, the ok flags of the session's last `digest.end_calls` calls (5, provenance `default_no_data`, [IMD-B23](improvement-data.spec.md)), and no text.

- GIVEN a session whose last call is an edit of a file that failed WHEN digested THEN `ended_on_failure` names that edit's turn, the capability `edit`, its error class and `recovered` false, and holds no path in clear
- GIVEN a session whose failed edit of a file is followed by a successful edit of the same file WHEN digested THEN `ended_on_failure` has `recovered` true and `acted_after` true
- GIVEN a session whose only failed call is a read WHEN digested THEN `ended_on_failure` is null

### SRV-B47 An unrepaired failure at the end is a signal

WHEN findings are derived and a step or retry session's digest holds an `ended_on_failure` that is not `recovered` THE engine SHALL add the cause `unverified_end` on its unit (designed, workflow, recorded only), a signal whose slice SRV-B16 states.

- GIVEN a step session whose last call, an edit, failed WHEN findings are derived THEN one finding on its unit carries `unverified_end`, of class `designed`
- GIVEN a session that failed an edit and then made the same edit successfully WHEN findings are derived THEN no finding carries `unverified_end`

### SRV-B48 The category `false_completion`

WHEN a step session's observation names the category `false_completion` THE engine SHALL allow it the remedy classes `prompt` and `lessons` and keep it, by the citation check of SRV-B20, only when the session's `ended_on_failure` is not `recovered` and at least one cited turn is at or after the turn of its failed call.

- GIVEN a session that ended on a failed edit and a `false_completion` observation citing the last turn WHEN checked THEN it is `kept`
- GIVEN a session whose `ended_on_failure` is null or `recovered` WHEN a `false_completion` observation is checked THEN it is `unsupported`
- GIVEN a `false_completion` observation naming `brief` WHEN checked THEN it is `unsupported`

### SRV-B49 The view says how the session ended

WHEN the view of a session whose digest holds `ended_on_failure` is built (SRV-B17) THE engine SHALL add a part that gives the failed call's turn, capability, tool and error class, whether it was recovered, whether a write, edit or shell call ran after it, and whether the assistant text after it holds a word of `review.claim_words` (provenance `default_no_data`, tuned in the engine's parameter records), naming no word matched and storing the match nowhere.

- GIVEN a session that ended on a failed edit and whose last turn says "done" WHEN its view is built THEN the part says the text after the failure claims completion, and no loop record or digest holds the match
- GIVEN a session with no failed write, edit or shell call WHEN its view is built THEN it holds no such part

### SRV-B50 The summary gives each category's rate per workflow version

WHEN `improve review summary` runs THE engine SHALL print, per workflow, workflow version and category, the sessions reviewed, the sessions that kept the category and their share of the sessions reviewed.

- GIVEN two reviewed sessions of version 1.0.0 of which one kept `false_completion` WHEN the summary runs THEN its row for that version and category has 2 sessions reviewed, 1 kept and a rate of 0.5

## Acceptance criteria

- SRV-AC51 (SRV-B46): The digest of a fixture session that ends on a failed edit names the edit's turn, capability, error class and `recovered` false with no path or text in clear; a fixture session that repeats the edit successfully has `recovered` true; one whose only failure is a read has `ended_on_failure` null
- SRV-AC52 (SRV-B47, SRV-B16, SRV-B49): A fixture run whose step session ends on a failed edit and says "done" carries the finding `unverified_end`, and its stable `signals` plan reads that session's last 10 turns, with a view whose end part says the text claims completion; the fixture sessions that retry the edit successfully, and that end on a failed read of an unrelated file, carry no such finding and are not targets
- SRV-AC53 (SRV-B48): The citation check keeps a `false_completion` observation on the session that ended on a failed edit and rejects it on the session that recovered, on one with no failed write, edit or shell call, for a turn before the failure and for the remedy class `brief`
- SRV-AC54 (SRV-B49): No loop record, digest or review evidence of the fixture review holds a word of `review.claim_words` taken from the session, and the parameter record of `review.claim_words` has provenance `default_no_data`
- SRV-AC55 (SRV-B50): `improve review summary` of fixture reviews over two workflow versions gives each version its own rate of `false_completion`
