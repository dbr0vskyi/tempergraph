# Task skill

## Purpose

The task skill is the way a person, or an agent asked by a person, writes a task that a run can take: numbered acceptance criteria that someone outside can observe and a test can prove, then the start of the run. It designs nothing beyond the criteria, which are the person's decision. This spec holds what the skill asks about each number a criterion states and how it shows an example, so that a criterion states a rule and the run does not take a sample or another part's number for the rule. The people who start runs depend on it.

## Depends on

- `rule-files.spec.md`: the kinds of value the skill's questions tell apart (RLF-B1 to RLF-B4)

## Behaviours

### TSK-B1 The skill asks what kind each number of a criterion is

WHEN a person or an agent follows the task skill and an acceptance criterion holds a number THE skill SHALL have the session ask, for each number, whether it is a rule the person decided, a value someone may change, a value another part owns or an example (the kinds of [RLF-B1](rule-files.spec.md) to [RLF-B4](rule-files.spec.md)), and ask for the setting's name when someone may change it and for the owner's name when another part owns it.

- GIVEN a criterion with a number that someone may change WHEN the session asks about the number THEN the session asks for the name of the setting
- GIVEN a criterion with a number that another part owns WHEN the session asks about the number THEN the session asks for the name of the owner
- GIVEN a criterion with a number that the person decided as a rule WHEN the session asks about the number THEN the session asks for no name

### TSK-B2 The skill shows an example written as the property first, then the example

WHEN a person or an agent follows the task skill and a number in a criterion is an example THE skill SHALL show how to write it: the property first, then the example.

- GIVEN a number that is an example WHEN the session writes the criterion THEN the criterion states the property first and gives the example after it
- GIVEN a criterion that opens with the example and states no property WHEN it is checked against the skill THEN it breaks the skill's form

## Acceptance criteria

- TSK-AC1 (TSK-B1): The task skill tells the session to ask, for each number in a criterion, whether it is a rule the person decided, a value someone may change, a value another part owns or an example, and to ask for the setting's name in the second case and for the owner's name in the third
- TSK-AC2 (TSK-B2): The task skill shows a criterion written as the property first and the example after it
