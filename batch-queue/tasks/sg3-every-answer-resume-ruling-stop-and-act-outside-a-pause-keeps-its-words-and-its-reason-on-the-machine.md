# Every answer, plain resume, ruling, stop and act outside a pause keeps its words and its reason on the machine, where the loop's own sessions can read them

Draft (2027-01-01), stream A (loop and engine), ENGINE (generic), `plugins/tempergraph`. Every criterion is stated for any workflow and proven with an engine fixture that names none. Medium to large; one run, target 50 USD. **This request replaces the draft `sg2` whole.** It also takes criterion 6 of `of1`, which then keeps only its model-side criteria.

Start note (operator, written by an agent). The owner's words quoted:
- "we should make sure our engine and workflows provide all the data needed for self-improvement; we should not loose signals" (2026-12-23);
- "We should treat orchestration (one which above runs) guidance, comments as feedback, are we doing it already?" (2026-12-24).

The owner has also allowed run text to reach a receiver the operator names on their own network. Filings stay text-free (ADR `trace-export-may-carry-text-to-the-operators-own-network`, its C3; SEC-B9, SEC-B14). Issues: #692, #700 (criterion 6), and the comments of 2027-01-01 on both.

What has landed since `sg2` was written:
- `jm1` keeps every grade that is not met and the first grades a re-read replaced (GJF-B1, GJF-B10 to GJF-B12). `sg2`'s criteria 4 and 5 are met there and are not restated.
- `op2` (live) gives a stop a reason and a text "like those of an answer". This run starts from a base that holds `op2` and stores a stop's text the same way as an answer's, not a second way.

Evidence, from 2026-11-25 to 2027-01-01 on this machine (`temperspec` runs of this repository):
- The engine kept the words of none of the 395 answers the records flag as carrying guidance: 358 feedback texts, 29 rulings and 67 answers files. 346 were found only in the operator's own files; 49 were found nowhere.
- 279 of 469 decisions carry no reason word.
- A resume with no decision writes no decision record (after an exit 5, a stop or a cap). 27 of 44 such resumes carried a text that the operator's files still hold.
- The evidence file holds only the feedback still in a thread's state at its last exit (`improve/record.py:268-278`, rewritten at `:430`). The one-time channel is cleared after its gate (`run/nodes.py:2905-2906`).
- Outside pauses, the operator made 79 hand commits in live runs, added 55 start notes and corrected 20 requests. The engine keeps a commit count only.

Known to bear on it, read before the plan:
- the specs of gate and human (`gate-and-human`, HUM-B19), reruns and feedback (`reruns-and-feedback`, RRN-B2, RRN-B14, RRN-B15), supervision metrics (the intervention row), caller provenance, improvement data (IMD-B10), session review (what a reviewer is shown), runs without a final exit (SIL-B38), supervision cost (SCO-B17), security (SEC-B8, SEC-B9, SEC-B14), and the store's rules on private files and retention;
- the decision records `improvement-data-is-a-requirement-on-the-run-store`, `loop-sessions-read-a-scrubbed-reading-folder-with-confined-read-tools` and `trace-export-may-carry-text-to-the-operators-own-network`;
- the code `run/runner.py` (`intervention`), `run/nodes.py`, `improve/record.py` (`evidence`), `improve/child.py` (what the friction judge is told);
- the operate skill.

SIL-B38 and SCO-B17 stay true. The friction judge's prompt, `loop.jsonl` and the supervision journal hold no text after this run. If a criterion cannot be met without changing one of them, the run stops and asks, naming it.

## Acceptance criteria

1. Every answer at a pause keeps its words. The feedback text given with a resume, a ruling's text and an answers file's answers are each stored once per answer. They are joined to that answer's intervention row by the row's id, for every pause of a thread and not only the last, scrubbed and clipped as the evidence file's feedback is today, in a private file of the run's folder. A ruling is marked as one. The spec names the file, the clip and the join key.
2. A resume with no decision that carries a text, a ruling or settings writes a record of its own: what it resumed from (the exit or the stop), the text stored as in criterion 1, and the settings it changed. A resume with none of these is counted as such.
3. A stop keeps its reason and its text the same way as an answer (after `op2`).
4. An act outside a pause can be recorded by one command: what was done, from a closed set the spec defines (at least a hand commit, a stop and another way to finish, a changed request, an answer given elsewhere), to which thread, with a reason word and an optional text stored as in criterion 1. The operate skill says when to use it. The engine never reads an agent's own chat.
5. Every answer has a reason word or says that it has none. A person may answer without one, and is recorded with one closed word for "not given". An agent's answer without a reason is refused as today. Rows written before the change are read as "not recorded", never as "not given".
6. The loop's own analysis sessions can read these texts as the reading-folder record decides: scrubbed, marked as data, no path outside the folder. Each answer, resume, stop or act is listed with its pause or exit (unit, item, kind, cause), its decision and reason word, and the stored text, in order.
7. No text of criteria 1 to 4 reaches the friction judge's prompt, `loop.jsonl`, the supervision journal, an issue, a comment, a pull request, a report or a ledger row. A trace carries it only to a receiver the operator named, as SEC-B14 allows. A canary test proves this for each of these outputs.
8. A judge's session, a re-read, a re-ask and a reader session keep their rendered prompt where a step's is kept, scrubbed and in private mode, under the same retention. A part the store already keeps is held as a reference and digest, not twice. Check against the code first: if the session review already keeps it, nothing is built.
9. Storage is bounded and stated. From the counts of the store at the run's base, the spec gives an estimate of the added bytes per run and for a store of that size, and names the clips that bound it. A run-log line gains only ids, closed words and small fields.
10. Tests, model-free, each failing at the base:
    - a thread with three pauses answered with three texts (three stored, joined, in order; at the base one survives);
    - a ruling;
    - a resume with no decision after a stop, with a text;
    - a stop with a reason and a text;
    - an act outside a pause;
    - a person's answer with no reason word, and an agent's (refused);
    - an old row (read as not recorded);
    - a judge's session prompt, if criterion 8 builds anything;
    - the canary proofs of criterion 7.
11. No number appears in code without a spec behaviour that names it. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide. Ids are numbered on with each spec's own prefix, and each spec stays within the spec rule's size limit; a spec near it is not grown.

The fails-on-the-base proof is made at the landing review.

Version and notes: one note in the engine's changelog file of the unreleased version (`src/tempergraph/data/changelog/`, next free id read at the run's base), written for a user. It says that what you or your agent tell a run, at a pause, on a resume, at a stop or outside the run, is now kept with its reason on your machine, for the loop to learn from. The line stays within the limit the release-content rule sets.

Verify: the repository's declared commands for the engine, each whole-suite command written exactly as `tempergraph.commands.json` declares it (no added option); the test files the run adds or touches may also be run alone with `-n 0`; `ruff check src tests`; `mypy` on the changed source files.

## Out of scope

- Reading or classing the texts by a model (`of1`).
- Causes made from repeated answers (`la1`).
- Reading commits made outside a run (`lx1`).
- What a pause offers.
- Retention rules.
- The friction judge's prompt.
- Any workflow package.

Must not run beside:
- `op2` (live; this run starts from a base that holds it);
- any other stream A run that edits `run/runner.py`, `run/nodes.py`, `cli/main.py` or `improve/*.py` (`ob1`, `tw1`, `lx1`, `la1`, `of1`, `dc2`, `sg1`, `rc1`).

`dr1`, `aq1`, `vo1` and `s6` touch other files.

Likely files (under `plugins/tempergraph/engine/` unless noted): `src/tempergraph/run/runner.py`, `run/nodes.py`, `improve/record.py`, the reading-folder builder, `cli/main.py` (one command), their tests, the operate skill (`plugins/tempergraph/skills/operate/`), specs under `../docs/specs/`, and the changelog file.
