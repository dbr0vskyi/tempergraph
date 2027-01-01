# Discovery value handling

## Purpose

What the discovery prompt tells the session to do with each value that a behaviour or criterion it writes or edits would state: a limit, a default, a name or a fixed wording. A spec states each value once, by the owner that holds it, so the session finds that owner before it writes the value, and records what it found in the hand-off for the plan step and the judge to check. The kinds of value and where each stands are the spec rule's ([rule files](rule-files.spec.md)). The plan step, and every later task that trusts the specs the step leaves, depend on it. Part of the [overview](overview.spec.md); the step is [discovery](discovery.spec.md).

## Depends on

- `rule-files.spec.md`: the kinds of value, where each stands, and the hand-off's `Values` section (RLF-B1 to RLF-B5, RLF-B10)
- `discovery.spec.md`: replacing an illustration and keeping a defined value (DIS-B3, DIS-B4)
- `conversation.spec.md`: what a step does with a question only a person can answer (CONV-B5)

## Does not own

- Replacing an example value copied from the task and keeping a value the capability defines: `discovery.spec.md`
- The line form of a value in the hand-off: `rule-files.spec.md`
- How a run asks the owner, or goes on with a default: `conversation.spec.md`

## Behaviours

### DVH-B1 The prompt tells the session to look for each value's owner in the repository

WHEN the discovery step is prompted THE workflow SHALL have the prompt tell the session to look, for each value that a behaviour or criterion it writes or edits would state, for the owner of the value in the repository: in code, configuration and specs, in any language, by the value in each unit it may be written in and by the name of the concept.

- GIVEN a limit that the task states in minutes and that a configuration file holds in seconds WHEN the session follows the prompt THEN the session finds the file as the owner by searching for the value in both units
- GIVEN a default that a script in another language holds under a name that describes the concept and not the number WHEN the session follows the prompt THEN the session finds the script as the owner by the name of the concept
- GIVEN a value that no code, configuration or spec of the repository holds WHEN the session has searched THEN the session has found no owner for it and DVH-B4 applies

### DVH-B2 The prompt tells the session to say what makes each value right

WHEN the discovery step is prompted THE workflow SHALL have the prompt tell the session to say, for each such value, what makes the value right, taking it from the task's intent and not from the number that the task or the code happens to give.

- GIVEN a task whose intent is that an abandoned session cannot be used by another person WHEN the session handles the limit after which a session ends THEN it says that the limit is right when it ends an abandoned session and leaves a session in use running
- GIVEN a value with no owner in the repository and nothing in the task's intent that makes one number right WHEN the session handles it THEN DVH-B4 applies

### DVH-B3 The prompt tells the session to write each value by its kind

WHEN the discovery step is prompted THE workflow SHALL have the prompt tell the session to write each such value by its kind, naming each kind of the spec rule ([RLF-B1](rule-files.spec.md) to [RLF-B5](rule-files.spec.md)), with an illustration replaced and a defined value kept as [DIS-B3](discovery.spec.md) and [DIS-B4](discovery.spec.md) say.

- GIVEN a limit that another spec defines WHEN the session writes a behaviour that depends on it THEN the behaviour names that spec and gives no number for the limit
- GIVEN a list of values that only tune how an algorithm reaches its result WHEN the session writes the behaviour THEN the behaviour states what the algorithm guarantees and lists none of the values

### DVH-B4 The prompt tells the session what to do with a value nobody owns

WHEN the discovery step is prompted THE workflow SHALL have the prompt tell the session that a value with no owner that the task does not fix is written once, under a name, and asked of the owner as the conversation setting allows ([CONV-B5](conversation.spec.md)).

- GIVEN a value that the task's criterion fixes as the rule WHEN the session writes the behaviour THEN the session asks nothing of the owner for it
- GIVEN a value with no owner that the task does not fix WHEN the session writes the behaviour THEN the behaviour holds the value once, under a name, and every other line names it

### DVH-B5 The prompt tells the session to record each value's kind and owner in the hand-off

WHEN the discovery step is prompted THE workflow SHALL have the prompt tell the session to record, for each such value, its kind and where its owner was found, in the `Values` section that the hand-off part of the task-notes rule describes ([RLF-B10](rule-files.spec.md)).

- GIVEN a behaviour that names a setting held by a configuration file WHEN the session writes the hand-off THEN the `Values` section has a line for the setting with its kind and the file and lines where the owner was found
- GIVEN a value with no owner WHEN the session writes the hand-off THEN the line for it says that no owner was found
- GIVEN a value that stands only in a scenario WHEN the session writes the hand-off THEN the `Values` section has no line for it

## Acceptance criteria

- DVH-AC1 (DVH-B1): The discovery prompt tells the session to look for the owner of each value in code, configuration and specs, in any language, by the value in each unit it may be written in and by the name of the concept
- DVH-AC2 (DVH-B2): The discovery prompt tells the session to say what makes each value right and to take it from the task's intent
- DVH-AC3 (DVH-B3): The discovery prompt names each kind of value of the spec rule and tells the session to write each value by its kind
- DVH-AC4 (DVH-B4): The discovery prompt tells the session that a value with no owner that the task does not fix is written once, under a name, and asked of the owner under the conversation setting
- DVH-AC5 (DVH-B5): The discovery prompt tells the session to record, for each value, its kind and where its owner was found, in the hand-off's `Values` section
