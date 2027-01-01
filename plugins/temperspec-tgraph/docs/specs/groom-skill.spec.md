# Groom skill

## Purpose

The groom skill brings existing specs up to the rules in force for a person, or an agent asked by a person, without losing a requirement: it changes how a spec says what it says, never what the system does. This spec holds what the skill finds about values and the order it works in: where a value stands, what a criterion states, and which values are rules and which only tune. The people who keep specs, and whoever reads a spec to learn what a system guarantees, depend on it.

## Depends on

- `rule-files.spec.md`: where each kind of value stands and what a criterion states (RLF-B1 to RLF-B8)

## Behaviours

### GRM-B1 A value stated outside its owner's place is a finding

WHEN a person or an agent follows the groom skill THE skill SHALL have the session report as a finding each value that a spec states outside the place of its owner ([RLF-B1](rule-files.spec.md), [RLF-B3](rule-files.spec.md)): in more than one spec, in a behaviour and in its criteria, or restated from another owner.

- GIVEN a limit that two specs both state WHEN the session grooms them THEN it reports one finding that names both specs
- GIVEN a limit that a behaviour states and a criterion of the same spec repeats WHEN the session grooms the spec THEN it reports the criterion's line as a finding
- GIVEN a limit that one spec states once and every other line names by the limit's name WHEN the session grooms the spec THEN it reports no finding for the limit

### GRM-B2 A criterion that copies a scenario is a finding

WHEN a person or an agent follows the groom skill THE skill SHALL have the session report as a finding each criterion that copies one of its behaviour's scenarios ([RLF-B6](rule-files.spec.md)).

- GIVEN a criterion that repeats the numbers and the outcome of one of its behaviour's scenarios WHEN the session grooms the spec THEN it reports the criterion as a finding
- GIVEN a criterion that states the property its behaviour guarantees and holds no number of a scenario WHEN the session grooms the spec THEN it reports no finding for it

### GRM-B3 A sample stated as the rule is a finding

WHEN a person or an agent follows the groom skill THE skill SHALL have the session report as a finding each value that a behaviour or criterion states as the rule and that only illustrates it ([RLF-B4](rule-files.spec.md)).

- GIVEN a behaviour sentence that states the value a test fixture uses as if it were the limit WHEN the session grooms the spec THEN it reports the sentence as a finding
- GIVEN a behaviour sentence that states a limit the capability defines WHEN the session grooms the spec THEN it reports no finding for it

### GRM-B4 A tolerance or a list of tuning values in a behaviour sentence is a finding

WHEN a person or an agent follows the groom skill THE skill SHALL have the session report as a finding each behaviour sentence that states a measuring tolerance or lists an algorithm's tuning values ([RLF-B8](rule-files.spec.md), [RLF-B5](rule-files.spec.md)).

- GIVEN a behaviour sentence that states the margin within which a test measures its result WHEN the session grooms the spec THEN it reports the sentence as a finding
- GIVEN a behaviour sentence that lists the weights of a ranking WHEN the session grooms the spec THEN it reports the sentence as a finding

### GRM-B5 The owner of each value is found before an edit is proposed

WHEN a person or an agent follows the groom skill THE skill SHALL have the session find the owner of each value it reports before it proposes an edit for the value.

- GIVEN a value that two specs state WHEN the session proposes an edit THEN the proposal names the spec or other owner that holds the value
- GIVEN a value whose owner the session has not found WHEN the session would propose an edit for it THEN the session finds the owner first

### GRM-B6 The owner's spec is groomed first

WHEN a person or an agent follows the groom skill and a round holds several specs that state the same value THE skill SHALL have the session groom the spec that owns the value before the others.

- GIVEN two specs that state a limit, one of which owns it WHEN the session plans the round THEN it grooms the owner's spec first

### GRM-B7 The person is asked which values are a rule and which are tuning

WHEN a person or an agent follows the groom skill and its findings hold values THE skill SHALL have the session ask the person which of those values are a rule and which are tuning, before it edits them.

- GIVEN a behaviour sentence that lists several numbers of an algorithm WHEN the session prepares its proposals THEN it asks the person which numbers are a rule and which are tuning
- GIVEN the person's answer that a number is a rule WHEN the session proposes the edit THEN the number stands where its owner holds it and is not dropped
- GIVEN findings that hold no value WHEN the session prepares its proposals THEN it asks no such question

## Acceptance criteria

- GRM-AC1 (GRM-B1): The groom skill lists, among the findings it reports, a value stated in more than one spec, a value stated in a behaviour and in its criteria, and a value restated from another owner
- GRM-AC2 (GRM-B2): The groom skill lists a criterion that copies one of its behaviour's scenarios among the findings it reports
- GRM-AC3 (GRM-B3): The groom skill lists a value stated as the rule that only illustrates it among the findings it reports
- GRM-AC4 (GRM-B4): The groom skill lists a measuring tolerance and a list of tuning values in a behaviour sentence among the findings it reports
- GRM-AC5 (GRM-B5): The groom skill tells the session to find the owner of each value before it proposes an edit for the value
- GRM-AC6 (GRM-B6): The groom skill tells the session to groom the spec that owns a value before the specs that state it
- GRM-AC7 (GRM-B7): The groom skill tells the session to ask the person which values are a rule and which are tuning
