# Stop document bound

## Purpose

Split from [stop-document](stop-document.spec.md) by capability, keeping its ids: how many characters the text form of a stop document may take, which items of a list the document leaves out to stay within that number and in which order, and how it counts them. The rules hold for every list of the stop document, whichever spec defines the list.

## Depends on

- `budgets-and-failures.spec.md`: the retry, loop and infrastructure counters (BUD-B8); the run cost cap (BUD-B9); causes that escalate at once (BUD-B11); the same check failure twice (BUD-B16)
- `compiler-and-flow.spec.md`: the attempt cap (CMP-B5)
- `gate-and-human.spec.md`: the pause kinds (HUM-B7 to HUM-B10, HUM-B14); decisions (HUM-B12); blockers and their bound (HUM-B21, HUM-B22); a refused tool (HUM-B23)
- `killed-commands.spec.md`: a killed command pauses the gate (KIL-B4)
- `run-control.spec.md`: a drain stop (RCT-B1)
- `runs-without-a-final-exit.spec.md`: a lost runner is a final exit (SIL-B29)

## Behaviours

### STD-B21 What is left out is counted

WHEN the document does not show every item of a list THE engine SHALL give in `left_out`, under the list's name (`resume`, `failed`, `unmet`, `blockers`, `tool_access`, `questions`, `block_repeat`, `cannot_be_met`, `budgets`, `earlier`, `units` or `events`), the number of items it does not show, counting among the blockers those the pause itself left out ([HUM-B22](gate-and-human.spec.md)), and end the text form with one line that gives the same counts.

- GIVEN a pause whose payload lists 20 blockers and left 5 out, and a text form that holds all 20 WHEN built THEN `left_out.blockers` is 5 and the last line of the text says so
- GIVEN a document that shows every item of every list WHEN built THEN `left_out` is empty and the text has no such line
- GIVEN six units that ran sessions and a unit with four attempts in its newest visit WHEN built THEN `left_out.units` is 2, `left_out.earlier` is 1 and the last line of the text says so

### STD-B22 The text form stays within 4,000 characters

WHEN the text form would take more than 4,000 characters THE engine SHALL leave items out of both forms, one at a time from the end of the list whose items then take the most characters in the text form (the one named last in STD-B21 among equals), until the text form takes at most 4,000 characters.

- GIVEN a pause of 20 blockers of 200 characters each WHEN built THEN the text form has at most 4,000 characters, shows the first blockers and `left_out.blockers` is the number not shown
- GIVEN 12 blockers and 12 refused tool accesses that each take 200 characters in the text form WHEN built THEN items are left out of the two lists in turn, the refused tool accesses first
- GIVEN a document of 1,500 characters WHEN built THEN no item is left out

## Acceptance criteria

- STD-AC11 (STD-B22): The text form of a fixture thread paused at an escalation of each reason that HUM-B7, HUM-B14, HUM-B21, HUM-B23, BUD-B11, BUD-B16 and KIL-B4 give, at a budget (HUM-B8), an approval (HUM-B9), an event wait, an ask and a breakpoint (HUM-B10) has at most 4,000 characters, also when its pause holds 20 blockers of 1,000 characters, or 20 questions of 500 characters
- STD-AC12 (STD-B22): The text form of a fixture thread stopped by a person (HUM-B12), at a spent retry or loop budget or after spent infrastructure tries (BUD-B8), at the attempt cap (CMP-B5) or at the run cost cap (BUD-B9), left unfinished by a stop request (RCT-B1), lost (SIL-B29) or finished has at most 4,000 characters, also when its run holds 12 used budgets, six units that ran sessions, three attempts before the newest of its unit and last records of 300 characters each
- STD-AC13 (STD-B21, STD-B22): For a fixture pause of 25 blockers of 1,000 characters, of which the gate lists 20, and for a fixture ask of 20 questions of 500 characters, `left_out` plus the items shown equals the items the pause holds and the last line of the text form gives the counts; a fixture thread of six units that ran sessions whose unit has four attempts in its newest visit gives `left_out.units` 2 and `left_out.earlier` 1; and a fixture document that fits has no `left_out` entry and no such line
