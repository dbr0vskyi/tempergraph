# Extraction from existing code

## Purpose

Code that no spec describes holds rules that someone depends on. The extraction rule (`extraction.rule.md`) says how a session finds them and which become behaviours, and the extract skill is the way a person does the same in a session of their own. This spec holds what the rule and the skill say about the limits, defaults and thresholds that code holds: a value read in code is written with its owner, a value that only a test fixture holds is no rule, and a tuning value is written only when someone outside the capability would notice it. The steps that read existing code, and a person who writes a spec of code as it is, depend on it.

## Depends on

- `rule-files.spec.md`: the kinds of value and where each stands (RLF-B1 to RLF-B5)

## Behaviours

### EXT-B1 A limit, default or threshold read in code is written with its owner

WHEN a session or a person reads the extraction rule THE rule SHALL tell them to write a limit, a default or a threshold that they read in code with its owner, as the spec rule states for the value's kind ([RLF-B1](rule-files.spec.md) to [RLF-B5](rule-files.spec.md)).

- GIVEN a retry limit that the code reads from a configuration key a person can set WHEN a session follows the extraction rule THEN the behaviour names the setting with its default and the evidence names the file and lines where the code reads it
- GIVEN a timeout that the code takes from the documented limit of an outside service WHEN a session follows the extraction rule THEN the behaviour names that service as the owner and gives no number for the timeout
- GIVEN a limit that only the capability's own code defines and no person can change WHEN a session follows the extraction rule THEN the limit stands once, in the behaviour that owns it

### EXT-B2 A fixture value is never written as a rule

WHEN a session or a person reads the extraction rule THE rule SHALL tell them that a value which only a test's fixture holds is never written as a rule.

- GIVEN a test that asserts a result for a fixture value that no code, configuration or spec holds as a limit WHEN a session follows the extraction rule THEN the fixture value appears in no behaviour and in no criterion
- GIVEN a fixture value that equals a limit the code defines WHEN a session follows the extraction rule THEN the limit is written as the code defines it and not because the fixture uses it

### EXT-B3 A tuning value is written only when someone outside would notice a change to it

WHEN a session or a person reads the extraction rule THE rule SHALL tell them to write a tuning value only when someone outside the capability would notice a change to it.

- GIVEN a batch size that changes only how many calls the code makes WHEN a session follows the extraction rule THEN no behaviour states the batch size
- GIVEN a cache lifetime after which a caller receives changed data WHEN a session follows the extraction rule THEN a behaviour states the lifetime as its kind says

### EXT-B4 The extract skill shows the owner of each limit, default or threshold

WHEN a person or an agent follows the extract skill THE skill SHALL have the session show, for each limit, default or threshold among the candidate rules, the owner it found in the code, before it writes the spec.

- GIVEN a candidate rule with a default that a configuration file holds WHEN the session shows the candidate list THEN the list names that file and its lines as the owner of the default
- GIVEN a candidate limit whose owner the session did not find WHEN the session shows the candidate list THEN the list says that no owner was found for it

### EXT-B5 The extract skill leaves out a fixture value and an unnoticed tuning value

WHEN a person or an agent follows the extract skill THE skill SHALL tell the session to apply the extraction rule's statements on a fixture value and on a tuning value (EXT-B2, EXT-B3) to each candidate before it writes the spec.

- GIVEN a candidate that is a value only a test fixture holds WHEN the session writes the spec THEN the spec holds it as no rule
- GIVEN a candidate tuning value that nobody outside the capability would notice a change to WHEN the session writes the spec THEN the spec does not state it

## Acceptance criteria

- EXT-AC1 (EXT-B1): The extraction rule tells a session to write a limit, a default or a threshold read in code with its owner, as the spec rule states for the value's kind
- EXT-AC2 (EXT-B2): The extraction rule says that a fixture value is never written as a rule
- EXT-AC3 (EXT-B3): The extraction rule says that a tuning value is written only when someone outside the capability would notice a change to it
- EXT-AC4 (EXT-B4): The extract skill tells the session to show the owner it found for each limit, default or threshold before it writes the spec
- EXT-AC5 (EXT-B5): The extract skill names a fixture value as never written as a rule and a tuning value as written only when someone outside the capability would notice a change to it
