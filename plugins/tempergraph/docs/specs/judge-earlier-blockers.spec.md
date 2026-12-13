# Judge's earlier blockers

## Purpose

A judge that grades a retried attempt is told what it blocked on earlier. The blockers a judge raised on the latest earlier attempt of the same visit, and of the same item for a map, are named in the prompt of the next judge to re-check first, while the full rubric is still graded. They stay the judge's own across attempts that no judge graded and across a pause, and each new visit and each new item starts with none.

## Depends on

- `judge-and-verdict.spec.md`: the judge's prompt (JDG-B12); the failing blockers of a judgement (JDG-B13); the judgement a re-read gives (JDG-B19)
- `compiler-and-flow.spec.md`: a trip back starts a new visit and clears the judgements of the units it reruns (CMP-B12)
- `durability-and-resume.spec.md`: resume by thread state (DUR-B9); the session a usage limit ended (DUR-B12)
- `map-unit.spec.md`: the items of a map and their attempts (MAP-B9)

## Does not own

- What a step is told of the reason of its visit and of the blockers of its previous attempt: `prompt-rendering.spec.md`
- The extra blockers that a person's ruling and the reason of a visit add to a judge's rubric: `judge-and-verdict.spec.md`
- How a judge weighs the blockers it re-checks, and the verdict the grades give: `judge-and-verdict.spec.md`
- The criteria that earlier visits ended blocked on, and the pause for a repeated block: `repeated-block-pause.spec.md`
- The remarks of a judgement that reach the next attempt as notes: `judge-remarks.spec.md`

## Behaviours

### JEB-B1 A judge re-checks its own latest earlier blockers first

WHEN a judge grades an attempt and an earlier attempt of the same visit, and of the same item for a map, was graded by a judge against the gate's criteria THE engine SHALL give the judge, ahead of the criteria, a section naming the criterion and the problem of each blocker behind the verdict of the latest such attempt ([JDG-B19](judge-and-verdict.spec.md)), whatever ended the attempts since, and telling it to re-check them first and then grade the full rubric.

- GIVEN an attempt whose judge blocked on `a` with a problem WHEN the next attempt of the visit is judged THEN the prompt holds the section naming `a` and that problem, and the criteria follow it as for any attempt
- GIVEN an attempt blocked on `a` and a second whose judge blocked on `b` alone WHEN the third is judged THEN the section names `b` and not `a`
- GIVEN an attempt blocked on `a` and a second whose check failed, so that no judge ran, WHEN the third is judged THEN the section names `a` with the judge's problem and holds no finding of the check

### JEB-B2 No earlier judged attempt, no section

WHEN a judge grades an attempt and no earlier attempt of the same visit, and of the same item for a map, was graded by a judge against the gate's criteria THE engine SHALL put no section of blockers to re-check in the judge's prompt, whatever an earlier visit or another item was blocked on.

- GIVEN a unit sent back ([CMP-B12](compiler-and-flow.spec.md)) after its judge blocked on `a` in its earlier visit WHEN the first attempt of the new visit is judged THEN the prompt holds no such section
- GIVEN a map whose first item's judge blocked on `a` and then passed WHEN the first attempt of the second item is judged ([MAP-B9](map-unit.spec.md)) THEN the prompt holds no such section
- GIVEN a first attempt whose step failed, so that no judge graded it, WHEN the second attempt is judged THEN the prompt holds no such section

### JEB-B3 A pause and a resume keep the blockers

WHEN a run resumes after a pause or a stop and the next attempt of the unit is of the same visit as the attempt before it, and of the same item for a map, THE engine SHALL give the judge of that attempt the section it would have had with no pause or stop ([DUR-B9](durability-and-resume.spec.md)).

- GIVEN a judge that blocked on `a` at the attempt that spent the retry budget, a pause for a person and `resume --decision retry` WHEN the retried attempt is judged THEN its prompt holds the section naming `a`
- GIVEN an attempt blocked on `a` and a judge session of the next attempt that the usage limit ended WHEN `resume` reruns that session ([DUR-B12](durability-and-resume.spec.md)) THEN its prompt holds the section naming `a`
- GIVEN a pause answered with `rewind:` to the unit WHEN the first attempt of its new visit is judged THEN the prompt holds no such section

## Acceptance criteria

- JEB-AC1 (JEB-B1): A fixture unit whose scripted judge blocks on a criterion at its first attempt gets, for its second attempt, a judge prompt with the section that names that criterion and its problem, followed by the criteria of the gate; a fixture whose second judge blocks on another criterion gets a third prompt whose section names that criterion alone; and a fixture whose second attempt fails its check, so that no judge runs, gets a third prompt whose section names the first attempt's blocker with the judge's problem and holds no finding of the check
- JEB-AC2 (JEB-B2): The first judge prompt of a fixture unit sent back after its judge blocked, the first judge prompt of the second item of a fixture map whose first item's judge blocked, and the judge prompt of the second attempt of a fixture unit whose first attempt failed its step hold no section of blockers to re-check
- JEB-AC3 (JEB-B3): A fixture run that pauses at a spent retry budget after a blocking judgement and resumes with `retry` gives the judge of the retried attempt the section naming that blocker, a fixture whose judge session the usage limit ended gives the session its section when `resume` reruns it, and a pause answered with `rewind:` gives the judge of the unit's next first attempt no section
