# Antigravity usage limit

## Purpose

What the `antigravity` executor gives when `agy` ends a session because the account's usage allowance is spent: the two signs it reads, the marks and the class word of the outcome, and the instant the allowance resets. `agy` 1.6.7 reports it as a `result` line of the status ERROR whose text begins `Individual quota reached.` and may end with `Resets in` and a duration, and as a structured error line of the status `RESOURCE_EXHAUSTED` and the code 429, whether the session ended at once or after it had worked. Split from [executor-antigravity-outcome](executor-antigravity-outcome.spec.md) by capability, keeping the id of AGO-B18.

## Depends on

- `executor-antigravity-outcome.spec.md`: the inputs of an outcome and its structured error line (AGO-B1), the class of an error text no listed wording names (AGO-B10, AGO-B14), which outcomes are marked assumed (AGO-B19)
- `executor-antigravity.spec.md`: the table of shapes says what was seen (EAG-B35)
- `session-contract.spec.md`: a spent usage allowance and its reset instant (SSN-B11)
- `budgets-and-failures.spec.md`: a usage limit spends no counter (BUD-B17)
- `gate-and-human.spec.md`: what pauses for a usage limit (HUM-B14)
- Outside: the `agy` command-line tool, whose result text and structured error line are the facts read

## Does not own

- The inputs of an outcome, the class words and the marks of every other outcome: `executor-antigravity-outcome.spec.md`
- The fields of a session result and what a spent usage allowance means there: `session-contract.spec.md`
- What a usage limit spends: `budgets-and-failures.spec.md`
- The pause for a usage limit and what its payload holds: `gate-and-human.spec.md`

## Behaviours

### AGU-B1 The reset of a spent usage allowance

WHEN a session ends on a spent usage allowance (AGO-B18) THE executor SHALL give as the reset instant the instant the process ended plus the duration that the first line of the text of its `result` line gives after `Resets in`, written as whole hours, minutes and seconds, each a number and its unit letter `h`, `m` or `s` in that order and a part of zero possibly left out, or null when that line gives no such duration or no end instant is given.

- GIVEN a process that ended at 2027-03-05T08:00:00Z and the text `Individual quota reached. Try again later. Resets in 2h5m9s.` WHEN the outcome is given THEN the reset instant is 2027-03-05T10:05:09Z
- GIVEN the same end and the text `Individual quota reached. Resets in 45m10s.` WHEN the outcome is given THEN the reset instant is 2027-03-05T08:45:10Z
- GIVEN the same end and the text `Individual quota reached.`, or `Individual quota reached. Resets in a while.` WHEN the outcome is given THEN the reset instant is null and `usage_limit` is true

### AGO-B18 A spent usage allowance

WHEN a `result` line of the status ERROR and the finished reason `error` has a text whose first line begins with `Individual quota reached.` and the structured error line has the status `RESOURCE_EXHAUSTED` or the code 429, as `agy` 1.6.7 gives them, THE executor SHALL give `ok` false, `usage_limit` true, `error_kind` `model`, no infra cause and the class `allowance_spent` ([SSN-B11](session-contract.spec.md)), whatever the exit code and the response.

- GIVEN a `result` line of the status ERROR and the finished reason `error` whose text is `Individual quota reached. Try again later.`, with an empty response, and a structured error line of the status `RESOURCE_EXHAUSTED` WHEN the outcome is given THEN `usage_limit` is true, `ok` is false and the class is `allowance_spent`
- GIVEN the same text with a response of some text, token counts above zero and a structured error line of the code 429 and the status `UNAVAILABLE` WHEN the outcome is given THEN the outcome is the same
- GIVEN the same text, exit code 1 and a structured error line of the status `INTERNAL` and the code 500 WHEN the outcome is given THEN `usage_limit` is false and the class is `unlisted_error`

## Acceptance criteria

- AGU-AC1 (AGO-B18): The observed session that ended on the usage allowance at once, and the same session given a response of text and token counts above zero, are each named `allowance_spent` with `ok` false, `usage_limit` true, `error_kind` `model`, no infra cause and no assumed mark (AGO-B19), whatever exit code is given
- AGU-AC2 (AGO-B18): The result of the observed session with only one of the two signs, that is with no structured error line, with a structured error line of another status and another code, or with a text no listed wording names, is named `unlisted_error` ([AGO-B10](executor-antigravity-outcome.spec.md)) with `usage_limit` false when given exit code 1 and `unrecognised` (AGO-B14) with `usage_limit` false when given another exit code
- AGU-AC3 (AGO-B18): A session that ends with a SUCCESS `result` line and exit code 0 and is given the structured error line of the usage allowance is named `success` with `ok` true and `usage_limit` false
- AGU-AC4 (AGU-B1): A process that ended at a chosen instant and whose text ends `Resets in 2h5m9s.`, `Resets in 45m10s.` or `Resets in 7s.` is given a reset instant 7,509, 2,710 and 7 seconds after that instant, and one whose text has no `Resets in`, has `Resets in a while` or is given no end instant is given a null reset instant with `usage_limit` true
- AGU-AC5 (AGO-B18, AGU-B1): A session result built from the outcome of the observed session, once with a reset instant and once with none, and given to the gate's decision pauses with the reason `usage_limit`, spends no retry and no infra try, is not rerun, and carries that instant, or null, as the pause's `usage_limit_resets_at` beside a resume command with no `--decision` (BUD-B17, HUM-B14)
- AGU-AC6 (AGO-B18): The table of shapes kept with the fixtures holds a row of the class `allowance_spent` marked observed with the tool version 1.6.7, a date and the recorded lines of the result and of the structured error line (EAG-B35)
