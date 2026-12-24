# Review unit declaration

## Purpose

Split from [session review](session-review.spec.md) by capability, keeping its ids: what a session reviewer is told of the unit whose session it reads, so it can see what the unit is for and which final criterion of the workflow its work serves. The declaration is built from what the workflow already declares: a step's tools, its gate criteria and the unit's intermediate outcome in `outcome.json` with each criterion's `serves` links ([run outcome](run-outcome.spec.md)); a judge session is described by the tools it had (SRV-B54). The artifact reviewer's view shows the same links beside each criterion it lists ([ALN-B33](artifact-review-view.spec.md)).

## Depends on

- `improvement-data.spec.md`: parameters with provenance (IMD-B23)
- `run-outcome.spec.md`: intermediate outcomes, final criteria and `serves` (OUT-B8)
- `session-review.spec.md`: the view of a session (SRV-B17)
- `independence-guard.spec.md`: a judge's view set and its record in the run log (GRD-B1, GRD-B9)

## Behaviours

### SRV-B51 The view holds the unit's declaration

WHEN the view of a session is built ([SRV-B17](session-review.spec.md)) THE engine SHALL give its header the unit's declaration: for a step session the unit's declared tools, skills and subagent types and its lessons digest, and for a judge session the tools that session had (SRV-B54) and the unit's criteria ids and statements.

- GIVEN a judge session of a unit whose gate has two criteria WHEN its view is built THEN the header lists the two criteria ids and statements
- GIVEN a step session WHEN its view is built THEN the header lists the unit's declared tools

### SRV-B54 A judge session has its own tools

WHEN the engine gives the tools a judge, re-ask, re-read or reader session had, in its view or its digest, THE engine SHALL name them as capabilities from the first of these that lists any, and otherwise say that they are not known: the session's own record of its start; the view set the run recorded for the judgement of its attempt (GRD-B9); the views the workflow's gate gives its judge (GRD-B1).

- GIVEN a judge whose start record lists read and search, of a unit whose step declares `web_fetch` WHEN its view is built THEN the header lists read and search and not `web_fetch`
- GIVEN a judge session whose start record lists no tool and whose judgement record holds a view set WHEN its view is built THEN the header lists the tools of that view set
- GIVEN a judge session for which none of the three lists a tool WHEN its view is built THEN the header says that its tools are not known

### SRV-B55 A judge's unused tools are its own

WHEN `declared_unused[]` of a judge, re-ask, re-read or reader session is given, in its digest or in a view that shows it, THE engine SHALL list only tools of SRV-B54 that the session did not call, and no tool, skill or subagent of the judged step.

- GIVEN a judge with read, search and list that only read a file, of a step that declares `web_search` WHEN it is digested THEN `declared_unused[]` holds search and list and not `web_search`
- GIVEN a stored digest of that judge that lists `web_search` as unused WHEN a view is built from it THEN the view does not list it
- GIVEN a judge session whose tools are not known WHEN it is digested THEN `declared_unused[]` lists none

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

- SRV-AC56 (SRV-B51): The view of a fixture judge session lists the tools that session had and the unit's criteria ids and statements, and the view of a fixture step session lists the unit's declared tools
- SRV-AC64 (SRV-B54, SRV-B55): For fixture judge, re-read and reader sessions of a step that declares `web_fetch`, the view header and the digest give the judge's own tools, `declared_unused[]` holds none but those it did not call, and no `web_fetch`, and a session with no tool list in any record says that its tools are not known
- SRV-AC57 (SRV-B52): The reviewer prompt of a fixture review of a workflow with an outcome file holds the unit's outcome statement, its intermediate criteria with the ids they serve and the statements of the final criteria served, and a canary placed in a criterion's statement is inside the fenced part with every line datamarked; a fixture workflow with no outcome file gives a view with no such part
- SRV-AC58 (SRV-B53): A fixture unit whose part is over `review.declaration_chars` gives a part within it, of whole lines, that names how many lines it shows, and the parameter record has provenance `default_no_data`
