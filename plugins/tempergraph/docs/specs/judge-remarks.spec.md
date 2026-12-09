# Judge remarks

## Purpose

A judge may add remarks to its answer: observations that no criterion asks about and that are not grades. A remark is kept with the judgement and reaches the next attempt or the next unit as a note. It decides nothing: no verdict, retry, pause or count of unmet warnings changes with it.

## Depends on

- `judge-and-verdict.spec.md`: the verdict from the grades (JDG-B13); the judgement a re-read gives (JDG-B19)
- `prompt-rendering.spec.md`: the notes of a step prompt (PRM-B6)
- `run-events.spec.md`: the `judgement` record (EVT-B12)
- `security.spec.md`: scrubbing (SEC-B8)
- `session-contract.spec.md`: the judgement block (SSN-B8)

## Does not own

- Criteria of severity warning and the notes they leave when unmet: `judge-and-verdict.spec.md`
- A person's feedback that reaches the next unit as notes: `gate-and-human.spec.md`

## Behaviours

### RMK-B1 Remarks are read from the answer

WHEN a judge's answer holds `remarks` beside its criteria ([SSN-B8](session-contract.spec.md)) THE engine SHALL keep the first 10 that are non-blank text, each as one line passed through the scrubber ([SEC-B8](security.spec.md)) and cut to 300 characters, and read a `remarks` that is not a list, and an item that is not text, as no remark.

- GIVEN `remarks` of 12 texts WHEN the answer is read THEN the first 10 are kept
- GIVEN a remark of 400 characters that holds a token matching an API key pattern WHEN the answer is read THEN one line of 300 characters is kept and it holds no part of the token
- GIVEN `remarks` that is one string, and `remarks` whose items are a blank text and a number WHEN the answer is read THEN no remark is kept

### RMK-B2 A remark decides nothing

WHEN a judgement holds remarks THE engine SHALL give the verdict and its reason ([JDG-B13](judge-and-verdict.spec.md)), the retries spent, the pauses and the count of unmet warnings that the same grades give with no remarks.

- GIVEN every criterion MET with evidence and three remarks WHEN the verdict is derived THEN it is PROCEED, no pause follows and no unmet warning is counted
- GIVEN a blocker graded UNMET and a remark WHEN the verdict is derived THEN it is RETRY with the reason `blockers`, as it is with no remark
- GIVEN grades that give PROCEED and a `remarks` that is not a list WHEN the answer is read THEN the judgement is read and the verdict is PROCEED

### RMK-B3 Remarks are kept with the judgement

WHEN the engine writes a `judgement` record ([EVT-B12](run-events.spec.md)) THE engine SHALL put in it `remarks`, the remarks kept from the judgement the verdict is derived from ([JDG-B19](judge-and-verdict.spec.md)), and no `remarks` when that judgement holds none.

- GIVEN a judgement with two remarks WHEN its record is written THEN `remarks` holds the two lines
- GIVEN an attempt whose first judgement held a remark and whose re-read held another WHEN its record is written THEN `remarks` holds the re-read's remark only
- GIVEN a judgement with no remark, and one the engine could not read or the guard discarded WHEN their records are written THEN neither has `remarks`

### RMK-B4 Remarks reach the next attempt or the next unit as notes

WHEN a step starts an attempt THE engine SHALL give its prompt as notes ([PRM-B6](prompt-rendering.spec.md)) the remarks of the judgement of the unit's previous attempt in the same visit or, for the unit's first attempt of a visit, of the judgement of the unit before it on the path, and no other remark.

- GIVEN a judgement that holds the remark "the table repeats row 2" and ends in RETRY WHEN the unit's next attempt starts THEN the prompt's notes hold that remark
- GIVEN a unit that passes with a remark WHEN the next unit's first attempt starts THEN the prompt's notes hold that remark
- GIVEN the next unit's own retry WHEN it starts THEN the prompt's notes hold the remarks of that unit's own judgement and none of the first unit's

### RMK-B5 The answer format asks for remarks

WHEN a judge prompt is rendered THE engine SHALL tell the judge in its answer format that `remarks` takes one line for each observation that no criterion asks about, that a remark is not a grade and decides nothing, and show a template whose `remarks` is empty.

- GIVEN any judged gate WHEN its prompt, its re-ask prompt and its re-read prompt are rendered THEN each carries that instruction and a template whose `remarks` is empty

## Acceptance criteria

- RMK-AC1 (RMK-B1): A scripted judge answer with 12 remarks leaves 10 on the `judgement` record, one with a 400-character remark that holds a planted API key pattern leaves one line of at most 300 characters with no part of the key, and one whose `remarks` is a string, or whose items are a blank text and a number, leaves none
- RMK-AC2 (RMK-B2): A fixture judge whose answers differ only in `remarks` (none, three, a value that is not a list) gets the same verdict, reason, retry counters, pauses and count of unmet warnings for grades that give PROCEED and for grades that give RETRY
- RMK-AC3 (RMK-B3): The `judgement` record of a fixture attempt holds its remarks, that of an attempt whose judge was re-read holds the re-read's remarks only, and that of an attempt with no remark, with a judgement the engine could not read or with one the guard discarded has no `remarks`
- RMK-AC4 (RMK-B4): In a fixture run whose first unit's judge answers RETRY with a remark and then PROCEED with another, and whose next unit is retried once, the first unit's retry prompt holds the first remark as a note, the next unit's first prompt holds the second, the next unit's retry prompt holds the remarks of its own judgement, and no prompt holds a remark of any other judgement
- RMK-AC5 (RMK-B5): The prompt of every judged gate, its re-ask prompt and its re-read prompt tell the judge to put observations in `remarks`, say that a remark decides nothing and show a template whose `remarks` is empty
