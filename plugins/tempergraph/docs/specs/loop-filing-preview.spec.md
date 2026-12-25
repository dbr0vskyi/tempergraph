# A preview of the filing of stored findings

## Purpose

Before the loop's rules run on a machine, a person can ask what they would do with the findings it already holds: how many issues they would open and which issue each cause meets. This spec states that read-only preview. Maintainers who change the rules of filing and operators of a machine with stored findings depend on it.

## Depends on

- `loop-issues.spec.md`: the issue a finding goes to and the mute (ISS-B3, ISS-B7)
- `loop-cause-identity.spec.md`: the issue of a finding with key ids (CID-B3)
- `loop-event-reports.spec.md`: the reports of one event, the findings that follow in one and the questions that route a finding (OEV-B4, OEV-B5, OEV-B10, OEV-B15)
- `cause-bindings.spec.md`: the target of a bound cause (BND-B1)
- `cause-prebinding.spec.md`: the open issue a cause is sent to (PBD-B4)
- `self-improvement.spec.md`: whether a finding files (SIL-B18)
- Outside: the code host's lists of a repository's issues

## Does not own

- The dry run of one final exit and its drafts: `loop-filing-state.spec.md`

## Behaviours

### PVW-B1 The preview decides stored findings as a filing would

WHEN the preview of stored findings runs THE engine CLI SHALL decide the stored findings of every thread of the state root by the rules a filing applies to them (SIL-B18, OEV-B4, OEV-B15) over the code host's issues, and print how many issues those rules would open.

- GIVEN stored findings of two threads with one cause, no issue of it and each meeting the filing rules WHEN the preview runs THEN it prints one issue to open
- GIVEN a thread whose findings cannot be read WHEN the preview runs THEN it names the thread as not read and decides the others

### PVW-B2 The preview names the issue each cause meets

WHEN the preview decides a cause THE engine CLI SHALL print for it the number of the issue it meets and by which rule (cause or fingerprint line (ISS-B7), line of the cause without key ids (CID-B3), binding (BND-B1), pre-bind (PBD-B4) or mute (ISS-B3)), that it would open a new one, or, when all its findings follow in reports (OEV-B5, OEV-B10), the causes that lead them.

- GIVEN an open issue that holds only the line of a cause and stored findings of that cause with two different key ids, of separate events, WHEN the preview runs THEN both are printed with its number and the line of the cause without key ids, and no issue to open
- GIVEN a muted cause WHEN the preview runs THEN it is printed with the closed issue's number and `mute`
- GIVEN a failed check and a trip back of one pause WHEN the preview runs THEN the trip back's cause is printed with the check's cause as the one that leads it

### PVW-B3 The preview writes nothing

WHEN the preview runs THE engine CLI SHALL write no file of the state root and send the code host no create, comment, edit, reopen or label.

- GIVEN a state root and a code host that records every request WHEN the preview runs THEN only read requests were made and the state root holds the same files with the same content

### PVW-B4 A read that fails is said

WHEN a read of the code host fails twice for a cause the preview decides THE engine CLI SHALL print that cause as not decided, with what it could not read, and count it in no number of issues.

- GIVEN a code host whose read of closed issues fails twice WHEN the preview runs THEN a cause that matches no open issue is printed as not decided

### PVW-B5 The preview counts the issues the rules would have made

WHEN the preview of stored findings runs THE engine CLI SHALL print, beside the number of PVW-B1, how many issues the same rules would make of those findings if the repositories held none of the loop's own issues.

- GIVEN stored findings of one cause that each meet the filing rules and an open loop issue of the cause WHEN the preview runs THEN it prints none to open and one that the rules would have made

### PVW-B6 The preview reads what a filing reads from the state root

WHEN the preview of stored findings runs THE engine CLI SHALL give each filing it simulates the proposal records, the recorded fixes and, while the loop's own issues are shown, the running comments' records of the state root, read and never written, so that the candidates of those kinds and the running comments a filing finds are found and the sources reported searched are those searched.

- GIVEN a state root with a proposal record and a recorded fix of a finding WHEN the preview runs THEN the filing it simulates reads both, and the root is unchanged
- GIVEN a recorded running comment of an open loop issue WHEN the preview runs THEN the sighting is previewed as an edit or an added comment as a filing would make it

### PVW-B7 The preview computes what does not change once

WHEN the preview of stored findings runs over many threads THE engine CLI SHALL compute the clusters of each workflow once for the whole run and use them for every thread, with the same result as computing them each time, and write to standard error, for each thread, `preview: thread <n> of <m>`; a filing keeps computing them as it did.

- GIVEN a state root of four threads of one workflow WHEN the preview runs THEN the clusters of the workflow are computed once and the document equals the one made with no memo
- GIVEN the preview WHEN it runs THEN standard error names each thread with its place in the run

## Acceptance criteria

- PVW-AC1 (PVW-B1): Over a fixture state root with stored findings of several threads against a fake code host, the preview prints a number of issues to open that equals the number a filing of the same findings opens under no cap, counts one issue for one cause seen in two threads, and names a thread it could not read
- PVW-AC5 (PVW-B5): Over the same fixture against a fake code host that holds open and closed loop issues of its causes, the preview also prints the number that a filing of the findings under no cap opens against a host that holds none of them
- PVW-AC2 (PVW-B2): Against a fake code host with open, closed and person-written issues, the preview prints for each cause the issue number and the rule it met, that it would open one, or the causes that lead the reports its findings follow in
- PVW-AC3 (PVW-B3): Against a fake code host that records every request, the preview makes no write request and leaves every file of the fixture state root unchanged
- PVW-AC4 (PVW-B4): Against a fake code host whose read of closed issues fails twice, the preview prints each cause that needs that read as not decided and does not count it
- PVW-AC6 (PVW-B6): Over a fixture state root with a proposal record, a recorded fix and a running comment's record, the preview's simulated filings read each of them, the root's files are unchanged and a code host that records its calls gets no write
- PVW-AC7 (PVW-B7): Over a fixture state root of several threads, the clusters of the workflow are computed once in a preview and the document equals that of a run with no memo, standard error shows each thread's place, and a filing computes the clusters as before
