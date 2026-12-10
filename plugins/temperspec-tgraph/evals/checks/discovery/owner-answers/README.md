# Hand-offs read against the owner's answers

Fixtures of the discovery check's `ts-dis-answered`. `triage_note.md` is the note a run's triage writes; the answers
record is not kept here: `tests/test_owner_answers_given.py` makes it with a stand-in run that pauses on this note, is
answered `g2=b` and `u1=b`, and takes the default of `g1` at the deadline. Each folder holds one hand-off, read
against that run's answers. The folder sits beside `must-pass/` and `must-fail/` of the discovery check, not in
them, because an ask's answers are no file a step or script produces, so the fixture runner cannot hand them to the
check.
