# Review unit declaration

## Purpose

Split from [session review](session-review.spec.md) by capability, keeping its ids: what a session reviewer is told of the unit whose session it reads, so it can see what the unit is for and which final criterion of the workflow its work serves. The declaration is built from what the workflow already declares: its tools, its gate criteria and the unit's intermediate outcome in `outcome.json` with each criterion's `serves` links ([run outcome](run-outcome.spec.md)). The artifact reviewer's view shows the same links beside each criterion it lists ([ALN-B33](artifact-review-view.spec.md)).

## Depends on

- `improvement-data.spec.md`: parameters with provenance (IMD-B23)
- `run-outcome.spec.md`: intermediate outcomes, final criteria and `serves` (OUT-B8)

## Behaviours

### SRV-B51 The view holds the unit's declaration

WHEN the view of a session is built (SRV-B17) THE engine SHALL give its header the unit's declaration: the unit's declared tools, skills and subagent types, its lessons digest, and for a judge its criteria ids and statements.

- GIVEN a judge session of a unit whose gate has two criteria WHEN its view is built THEN the header lists the two criteria ids and statements
- GIVEN a step session WHEN its view is built THEN the header lists the unit's declared tools

### SRV-B52 The declaration says what the unit serves

WHEN the unit of a reviewed session has an intermediate outcome ([OUT-B8](run-outcome.spec.md)) THE engine SHALL add to the view a part, datamarked and fenced as the intent is (SRV-B17), that holds the outcome's statement, each of its criteria's id and statement with the ids of the final criteria it serves, and the id and statement of each final criterion served.

- GIVEN a unit with two intermediate criteria, one serving final criterion `f1` WHEN a session of it is reviewed THEN the part holds both criteria, the first marked as serving `f1`, and the statement of `f1`
- GIVEN a workflow with no outcome file WHEN a session is reviewed THEN the view holds no such part and its header is the declaration of SRV-B51
- GIVEN a criterion statement that tells the reader to ignore its instructions WHEN the view is built THEN the line is inside the fenced part and datamarked

### SRV-B53 The part is cut to its budget

WHEN the part of SRV-B52 would pass `review.declaration_chars` characters (8,000, provenance `default_no_data`, [IMD-B23](improvement-data.spec.md)) THE engine SHALL keep the whole lines that fit in that many characters, the outcome statement and criteria first and the final criteria served after them, and end the part with a line that says how many of its lines are shown.

- GIVEN a unit whose part would be 12,000 characters WHEN the view is built THEN the part holds at most 8,000 characters of whole lines and says how many of its lines it shows
- GIVEN a part of 2,000 characters WHEN the view is built THEN it is held whole with no such line

## Acceptance criteria

- SRV-AC56 (SRV-B51): The view of a fixture judge session lists its unit's declared tools and its criteria ids and statements, and the view of a fixture step session lists the unit's declared tools
- SRV-AC57 (SRV-B52): The reviewer prompt of a fixture review of a workflow with an outcome file holds the unit's outcome statement, its intermediate criteria with the ids they serve and the statements of the final criteria served, and a canary placed in a criterion's statement is inside the fenced part with every line datamarked; a fixture workflow with no outcome file gives a view with no such part
- SRV-AC58 (SRV-B53): A fixture unit whose part is over `review.declaration_chars` gives a part within it, of whole lines, that names how many lines it shows, and the parameter record has provenance `default_no_data`
