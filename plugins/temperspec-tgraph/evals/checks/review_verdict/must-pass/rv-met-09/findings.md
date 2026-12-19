# Review: TASK-25

## Findings

1. `docs/specs/paused-surveys.spec.md:12` not blocking: three cases belong in this behaviour according to criterion 3 (an answer stored but not yet passed on, a stored answer being used, a queued ticket covering its questions); the line has the first, and the two behaviours after it have the others along with the scenario
2. `src/polltally/tally.py:21` not blocking: `stored_answers` is consulted for all rows of a ticket, including rows of the last session that were never paused, so an older answer of the respondent decides them; the criterion talks about paused answers, and this case has no test
3. `src/polltally/roundup.py:21` not blocking: `reason_of_pause` returns `-` for a session that exited with code 4 without a pause record; the roundup used to fall back on the reason in the exit record and no longer does
4. `src/polltally/publish.py:21` not blocking: `drop_entry` rewrites the queue file from what it read a moment earlier and takes no lock, so an entry appended by a background publisher in that moment disappears; the gap is tiny, and the take function is written the same way

## Earlier review

1. `src/polltally/tally.py:16` blocking: criterion 5 allows one answer per respondent and question, and `count_question` lets a stored answer in twice. First the reader of earlier answers scans all answer files of the survey inside the window, the respondent's own previous record among them. Then the reader of stored answers adds that same record to the current set. Since the verdict is computed over "earlier plus current", a question with a single stored answer shows up with two votes. The majority test can now succeed where confidence alone would have held the result back, and the outcome "not enough answers" has become unreachable. The accompanying test stores its answer under a date far outside the window, so its earlier list is empty, unlike in any real survey. Visit: built
2. `src/polltally/publish.py:16` blocking: `open_polls` is now called ahead of the queue being redelivered, and its answer is reused until the call ends. Redelivery may publish a queued poll as a new one, which the cached list does not know about. If the same call also has a fresh result for that question, the lookup finds nothing open and a second poll is created. Reading after redelivery, as before, avoided this. Criterion 4 breaks whenever a queued entry and a new result concern one question; there is no test for it. Visit: built
3. `src/polltally/tally.py:21` not blocking: `stored_answers` returns a respondent's answers regardless of age. A question that comes around again gets the old answer, however long ago it was given. The earlier-answers reader respects the window, and the spec does not settle whether this one should.
