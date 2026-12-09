# Place and owner of a judge's block

## Purpose

A judge's block says where the defect it found lies: in this step's artifact, at a `place`, or in an earlier unit's artifact, named in `defect_in`. A judge says too when it could not tell whose artifact holds the defect, and when its grade rests on a place it did not open. A block whose grade rests on an unopened place, or whose owner the judge could not tell, names no place in the step's artifact and does not retry the step: after at most one re-read a person is asked.

## Depends on

- `gate-and-human.spec.md`: what pauses as an escalation (HUM-B7)
- `judge-and-verdict.spec.md`: the verdict (JDG-B13); the mark of a grade that rests on an unopened place (JDG-B15); the one re-read (JDG-B17)
- `session-contract.spec.md`: the judgement block (SSN-B8)

## Does not own

- The marks of an unopened place, the re-read and the verdict taken from it: `judge-and-verdict.spec.md`
- The verdict of a blocker that carries `no_change`: `judge-and-verdict.spec.md`
- The pause payload and its decision words: `gate-and-human.spec.md`

## Behaviours

### JBP-B1 The answer format asks for the place and the owner

WHEN a judge prompt is rendered THE engine SHALL tell the judge in its answer format to give the `place` of the defect for each criterion it grades PARTIAL or UNMET, to name an earlier output in `defect_in` when the defect lies there, and to set `owner_unknown` when it cannot tell whether the defect lies in this step's output or in an earlier one.

- GIVEN any judged gate WHEN its prompt, its re-ask prompt and its re-read prompt are rendered THEN each carries that instruction and a template row whose `owner_unknown` is false

### JBP-B2 A defect named in an earlier output

WHEN the engine reads a criterion's `defect_in` ([SSN-B8](session-contract.spec.md)) THE engine SHALL take it as naming an earlier output only when it is text, with its surrounding blanks dropped, and read a list, an object, a number, a boolean and blank text as not given.

- GIVEN a blocker graded UNMET whose `defect_in` is `charter` with a blank on each side and an allowed back target that produces `charter` WHEN the verdict is derived THEN it is BACK to that target
- GIVEN a blocker graded UNMET whose `defect_in` is a list WHEN the answer is read THEN the blocker names no earlier output and the verdict is RETRY
- GIVEN a blocker graded UNMET whose `defect_in` names an output that no allowed back target produces WHEN the verdict is derived THEN it is RETRY

### JBP-B3 The judge's mark that it could not tell

WHEN the engine reads a criterion's `owner_unknown` ([SSN-B8](session-contract.spec.md)) THE engine SHALL read it as the judge's mark that it could not tell whose artifact holds the defect, and count it only on a failing blocker that [JDG-B13](judge-and-verdict.spec.md) reads as PARTIAL or UNMET and that names no `defect_in`, an absent or false field being not marked.

- GIVEN `owner_unknown` true on a blocker graded PARTIAL and on one graded UNMET WHEN the judgement is read THEN both blockers are marked
- GIVEN `owner_unknown` true on a criterion graded MET, and on a blocker that also names a `defect_in` WHEN the judgement is read THEN neither is marked
- GIVEN a judgement whose criteria carry no `owner_unknown` WHEN it is read THEN no blocker is marked

### JBP-B4 Only the marks say that a block names no place

WHEN the engine derives a verdict from a failing blocker THE engine SHALL take the blocker as naming a place in the step's artifact unless it is marked `unread` ([JDG-B15](judge-and-verdict.spec.md)) or `owner_unknown` (JBP-B3), whatever the text of its `place` says.

- GIVEN a blocker graded UNMET with an empty `place` and no mark WHEN the verdict is derived THEN the verdict is RETRY
- GIVEN a blocker graded UNMET whose `place` names a file of an earlier unit and that carries no mark WHEN the verdict is derived THEN the verdict is RETRY
- GIVEN a blocker graded PARTIAL with `unread` whose `place` names a file of this step WHEN the verdict is derived THEN it names no place in the step's artifact

### JBP-B5 A block that names no place does not retry the step

WHEN [JDG-B13](judge-and-verdict.spec.md) would derive RETRY and no failing blocker of the judgement names a place in the step's artifact (JBP-B4) THE engine SHALL derive ESCALATE with the reason `no_place`, leave the retry budget unchanged and show each failing blocker in the pause payload ([HUM-B7](gate-and-human.spec.md)).

- GIVEN a judgement whose only failing blocker is UNMET with `owner_unknown` WHEN the verdict is derived THEN it is ESCALATE with the reason `no_place`, no re-read ran and the retry budget is unchanged
- GIVEN a first judgement whose only failing blocker is PARTIAL with `unread` and a re-read whose judgement marks that blocker `unread` too WHEN the verdict is derived THEN exactly one re-read ran and the verdict is ESCALATE with the reason `no_place`
- GIVEN a judgement whose failing blockers are one PARTIAL with `unread` and one UNMET with no mark WHEN the verdict is derived THEN it is RETRY

## Acceptance criteria

- JBP-AC1 (JBP-B1): The prompt of every judged gate, its re-ask prompt and its re-read prompt tell the judge to give the place of each PARTIAL or UNMET grade, to name an earlier output in `defect_in` and to set `owner_unknown` when it cannot tell, and show a template row whose `owner_unknown` is false
- JBP-AC2 (JBP-B2): A fixture judge whose `defect_in` is `charter` with a blank on each side is sent BACK to the unit that produces `charter`; one whose `defect_in` is a list, an object, a number, a boolean or blank text is retried and its blocker carries no `defect_in`; one whose `defect_in` names no allowed back target is retried
- JBP-AC3 (JBP-B3): A scripted judge answer with `owner_unknown` true on a PARTIAL and on an UNMET blocker marks both and leaves a `judgement` record whose `marks` holds `owner_unknown` true for each, one with it on a MET criterion or on a blocker that names `defect_in` marks neither, and one without the field marks none
- JBP-AC4 (JBP-B4): A fixture blocker graded UNMET with an empty `place` and no mark, and one graded UNMET whose `place` names a file of an earlier unit and no mark, are each retried, and one graded PARTIAL with `unread` whose `place` names a file of the step is read as naming no place in the step's artifact
- JBP-AC5 (JBP-B5): A fixture whose only failing blocker is UNMET with `owner_unknown`, and one whose only failing blocker is PARTIAL with `unread` that its one re-read ([JDG-B17](judge-and-verdict.spec.md)) marks `unread` too, each pause with kind `escalation` and reason `no_place`, run at most one re-read, retry nothing and leave the retry budget unchanged, one that holds an unmarked UNMET blocker beside the PARTIAL one is retried, and one whose only failing blocker is UNVERIFIABLE with `unread` pauses with the reason `unresolved_gap`

## Open questions

- Which verdict does a block take when its defect lies in the criterion itself, a third owner besides this step's artifact and an earlier unit's? Until answered: the answer format names no such owner, and a block that carries none of the marks above is derived as JDG-B13 says. Owner: engine owner.
