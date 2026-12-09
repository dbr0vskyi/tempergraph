# Gate criteria

## Purpose

What a gate of the temperspec workflow holds as a criterion, so that a gate's check, a gate's judge and the retry of a step are spent on what a run writes and not on the package that runs it. A *criterion* states something about the artifacts a run writes or the change it makes, which one run can meet while another run misses it. A *package fact* states what the package does whatever the run: what a prompt or a judge's brief tells a session or a judge, or how a gate's check treats a finding or a command. The maintainers of the package and the owner who reads a run's gates depend on it. Part of the [overview](overview.spec.md).

## Does not own

- What a judge is told to read, to cite and to mark before it grades a criterion: `judge-reading.spec.md`

## Behaviours

### GCR-B1 A gate holds no package fact

WHEN the package declares the criteria of the gate of a step or of the final gate THE package SHALL declare no package fact among them, so that no gate's check grades one and no gate's judge is shown one.

- GIVEN a statement of what a step's prompt tells the session WHEN the criteria of every gate are listed THEN the statement is in none of them
- GIVEN a statement that the hand-off names the document that closes each gap WHEN the criteria of every gate are listed THEN the statement is in the criteria of the discovery gate

### GCR-B2 A package fact is a row of its step's package facts

WHEN a spec in the earlier layout states a package fact of its step THE spec SHALL state it as one row, holding the fact's id and text, in a section headed `7. Package facts` that is apart from its acceptance criteria.

- GIVEN the spec of a step that states two package facts WHEN the spec is read THEN each is a row of its section `7. Package facts` and neither is a row of its acceptance criteria
- GIVEN the spec of a step that states no package fact WHEN the spec is read THEN it has no section `7. Package facts`

### GCR-B3 A package fact is proven by a test of the package

WHEN the package's tests run THE tests SHALL hold, for each row of a section `7. Package facts` of a spec of the package, a test that carries the row's id and fails when the fact does not hold.

- GIVEN a row that says a prompt tells the session to read at most 10 files WHEN the prompt loses that instruction and the package's tests run THEN a test that carries the row's id fails
- GIVEN a row whose id no test that runs carries WHEN the package's tests run THEN the tests fail and name the id

## Acceptance criteria

- GCR-AC1 (GCR-B1): The criteria that the package declares for the gate of each step and for the final gate include no id that a row of a section `7. Package facts` holds
- GCR-AC2 (GCR-B2): No id that a row of a section `7. Package facts` holds is also the id of a row of the acceptance criteria of the same spec, and a spec of a step that states no package fact has no such section
- GCR-AC3 (GCR-B3): The package's tests fail, naming the id, for a row of a section `7. Package facts` that no test which runs and is not skipped carries
