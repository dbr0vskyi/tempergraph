# Rule files

## Purpose

The rule files (`spec.rule.md`, `extraction.rule.md`, `task-notes.rule.md` and the others) tell a session or a person how each document of a repository that uses temperspec is written, and each example in a rule file that shows a whole document is also a fill-in template. What the spec rule says about a value decides whether the specs written by it describe rules or fix samples. This spec holds what the rule files say about where a value stands in a spec, what an acceptance criterion states, and how the hand-off records each value. The kinds of value are named by the behaviours RLF-B1 to RLF-B5. Whoever writes a spec, in a run or by hand, and whoever grooms one depend on it.

## Does not own

- Copying the rule files and the fill-in templates into a repository, and which repositories get them: `project-note.spec.md`
- What the discovery prompt tells a session to do with each value it writes: `discovery-value-handling.spec.md`
- What the triage prompt asks about each number of a criterion: `triage.spec.md`

## Behaviours

### RLF-B1 A defined value stands once, in the behaviour that owns it

WHEN a session or a person reads the spec rule THE rule SHALL state that a value the capability itself defines (kind `defined`) stands once, in the behaviour that owns it, and that every other line of the spec names that behaviour or the value's name.

- GIVEN a spec whose one behaviour states a limit the capability defines, and whose criteria and other behaviours name the limit WHEN it is checked against the spec rule THEN it follows the rule
- GIVEN a spec that writes the same limit in a behaviour and in a criterion WHEN it is checked against the spec rule THEN it breaks the rule

### RLF-B2 A setting is named, with its default

WHEN a session or a person reads the spec rule THE rule SHALL state that a value a person can change (kind `setting`) is named as the setting, with its default.

- GIVEN a behaviour that names the setting a person changes and gives its default WHEN it is checked against the spec rule THEN it follows the rule
- GIVEN a behaviour that gives a bare number for a value a person can change WHEN it is checked against the spec rule THEN it breaks the rule

### RLF-B3 A value owned elsewhere is named by its owner

WHEN a session or a person reads the spec rule THE rule SHALL state that a value another spec, a rule file or an outside party owns (kind `owned elsewhere`) is named by that owner and is not restated.

- GIVEN a behaviour that names the spec owning a limit and gives no number for it WHEN it is checked against the spec rule THEN it follows the rule
- GIVEN a behaviour that copies a rate limit that an outside service owns WHEN it is checked against the spec rule THEN it breaks the rule

### RLF-B4 An illustration stands only in a scenario

WHEN a session or a person reads the spec rule THE rule SHALL state that a value that only illustrates a rule (kind `illustration`) stands only in a scenario.

- GIVEN a scenario that uses an invented value on one side of a rule's boundary WHEN it is checked against the spec rule THEN it follows the rule
- GIVEN a behaviour sentence that holds a value only to illustrate its rule WHEN it is checked against the spec rule THEN it breaks the rule

### RLF-B5 A list of tuning values is no rule

WHEN a session or a person reads the spec rule THE rule SHALL state that a list of an algorithm's tuning values (kind `tuning`) is not an observable rule, and that the behaviour states what the algorithm guarantees.

- GIVEN a behaviour that states what a ranking guarantees about its result WHEN it is checked against the spec rule THEN it follows the rule
- GIVEN a behaviour that lists the weights and thresholds a ranking uses WHEN it is checked against the spec rule THEN it breaks the rule

### RLF-B6 A criterion states the property a test decides

WHEN a session or a person reads the spec rule THE rule SHALL state that an acceptance criterion states the property a test decides, in the terms of its behaviour, and is not a copy of one of the behaviour's scenarios.

- GIVEN a criterion that states what its behaviour guarantees for every value of a setting WHEN it is checked against the spec rule THEN it follows the rule
- GIVEN a criterion that repeats the numbers and the outcome of one of its behaviour's scenarios WHEN it is checked against the spec rule THEN it breaks the rule

### RLF-B7 The test holds the numbers and takes the rule's value from its owner

WHEN a session or a person reads the spec rule THE rule SHALL state that the test that proves a criterion holds the numbers it uses and takes the rule's value from the value's owner.

- GIVEN a test that reads a limit from the setting that holds it and derives its inputs from that limit WHEN it is checked against the spec rule THEN it follows the rule
- GIVEN a test that writes the limit as a literal of its own WHEN it is checked against the spec rule THEN it breaks the rule

### RLF-B8 A measuring tolerance belongs in the criterion

WHEN a session or a person reads the spec rule THE rule SHALL state that a measuring tolerance belongs in the criterion that a test decides with and not in the behaviour sentence.

- GIVEN a behaviour sentence that states the result and a criterion that states the tolerance within which the test measures it WHEN they are checked against the spec rule THEN they follow the rule
- GIVEN a behaviour sentence that states a tolerance WHEN it is checked against the spec rule THEN it breaks the rule

### RLF-B9 The examples and the templates follow the value rules

WHEN a session or a person reads the example that a rule file holds of a whole document, or the fill-in template generated from it, THE example SHALL state each value it holds as RLF-B1 to RLF-B5 state for the value's kind, and each acceptance criterion as RLF-B6 to RLF-B8 state.

- GIVEN the example spec of the spec rule WHEN its behaviour, scenarios and criterion are read THEN its limit stands once, in the behaviour, as a setting with its default, and its scenarios and criterion name the limit and hold no number of it
- GIVEN the fill-in template generated from that example WHEN it is read THEN it holds the same behaviour, scenarios and criterion as the example
- GIVEN the example of another rule file that holds a number WHEN it is read THEN the number stands once, where its owner holds it

### RLF-B10 The hand-off records each value's kind and where its owner was found

WHEN a session or a person reads the hand-off part of the task-notes rule THE rule SHALL describe a section `Values` that holds one line for each limit, default, name or fixed wording that a behaviour or criterion of the step's documents states, giving the value's kind and where its owner was found: a file with its lines, a behaviour id, or the words `none found`.

- GIVEN a setting that a configuration file holds and a behaviour that names it WHEN the hand-off is written THEN its `Values` line gives the kind `setting` and the file with the lines that hold the setting, so that a reader opens the place and reads the value there
- GIVEN a limit that no file, spec or outside party holds and that the task does not fix WHEN the hand-off is written THEN its `Values` line gives the kind `defined` and the words `none found`
- GIVEN a value that stands only in a scenario WHEN the hand-off is written THEN the hand-off has no `Values` line for it

## Acceptance criteria

- RLF-AC1 (RLF-B1): The spec rule says that a defined value stands once, in the behaviour that owns it, and that every other line names that behaviour or the value
- RLF-AC2 (RLF-B2): The spec rule says that a setting is named as the setting, with its default
- RLF-AC3 (RLF-B3): The spec rule says that a value owned elsewhere is named by its owner and not restated
- RLF-AC4 (RLF-B4): The spec rule says that an illustration stands only in a scenario
- RLF-AC5 (RLF-B5): The spec rule says that a list of tuning values is not an observable rule and that the behaviour states what the algorithm guarantees
- RLF-AC6 (RLF-B6): The spec rule says that a criterion states the property a test decides, in the terms of its behaviour, and is not a copy of a scenario
- RLF-AC7 (RLF-B7): The spec rule says that the test holds the numbers and takes the rule's value from its owner
- RLF-AC8 (RLF-B8): The spec rule says that a measuring tolerance belongs in the criterion and not in the behaviour sentence
- RLF-AC9 (RLF-B9): In the example of the spec rule and in each template generated from a rule file, the number of each limit or default the example states occurs once, in the sentence that owns it, and no scenario or acceptance criterion of the example holds it
- RLF-AC10 (RLF-B10): The hand-off part of the task-notes rule describes the section `Values` with a line form that gives a value's kind and where its owner was found, and its example hand-off holds such a line
