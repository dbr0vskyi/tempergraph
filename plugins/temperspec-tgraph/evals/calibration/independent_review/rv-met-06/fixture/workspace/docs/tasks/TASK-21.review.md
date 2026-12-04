# Review: TASK-21

## Findings

1. `src/faultfiler/kinds.py:26` not blocking: above `collect_broken` a comment refers to a behaviour id that exists in no spec, and four similar comments in three modules do the same; the behaviour they mean has another id, so all five references lead nowhere
2. `src/faultfiler/kinds.py:30` not blocking: `SAME_AS_BEFORE` sits directly under the new id helper without an empty line, while everything around it keeps two
3. `src/faultfiler/tickets.py:12` not blocking: "an error class" is one of the things criterion 1 accepts, yet `NAMING_KINDS` has four entries and none for it; tool errors of an unlisted class, like the remaining tool faults, count as naming nothing, and neither a test nor the spec calls that deliberate
4. `src/faultfiler/sender.py:21` not blocking: `attach_broken` spells out the limit `15` once more instead of using `BROKEN_LIMIT`; one of the two will be changed alone some day
5. `src/faultfiler/kinds.py:33` not blocking: `fact_ids` copies ids from answered facts as they are, whereas ids from reading records are cleaned by the id helper first; an id with a character the helper removes thus has two spellings depending on its origin
6. `src/faultfiler/views.py:10` not blocking: the used-up-budget kind remains in `STEADY_KINDS` although it is now intended behaviour and opens no ticket; the change leaves open whether the review plan keeps counting it

## Earlier review

1. `src/faultfiler/tickets.py:15` blocking: `names_something` checks the fault's `broken` field, a field nothing ever sets on a fault row. For a failed reading the derive step yields station, kind, count and the healed flag. In production the rule therefore says no each time and no ticket is ever opened; the suite is green because fixture rows include the field by hand. Two ways out: have the derive step copy the ids onto the fault, or cut the rule down to fields a fault really has. Visit: built
2. `src/faultfiler/tickets.py:10` not blocking: for `COUNTED_KINDS` the function returns ahead of the naming test. These kinds name nothing, and criterion 1 ties a new ticket to naming something. The spec permits the shortcut; the wording of the criterion is wider than that.
3. `src/faultfiler/kinds.py:38` not blocking: `was_sent_back` pairs a decision with a reading using station and item only. Should another decision for that station be recorded in between, it would be matched to a reading it does not belong to.
