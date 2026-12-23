The code judge is never told to trust that a spec is unrelated when the program cannot know it, reads fewer specs that only share an ordinary word with the change, and no wide change pauses because a list was cut (found by grading the judges and by a paused run, 2026-12-23 and 24; issues: none filed)

Ready (2026-12-24), medium, one run, target 25 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-24). The code check gives the judge, for each spec related to the change, one line that says which of its behaviours name a file, module or identifier the change touched, or "names none"; the brief tells the judge to grade the criterion on related specs from that line and not to open a spec stated to name none. Three faults of it are measured below. Spec first (`file-spec-index.spec.md` FSI-B7, B11, B12; `judge-reading.spec.md`), then the program and the brief. The statement stays a program's work and starts no model. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record.

Known to bear on it: the two specs, `parallel-reading.spec.md`, the code `workflow/temperspec/places.py` (`statement`, `_hits`, `touched`, `module_names`, `cap_related`, `RELATED_CAP`), `checks.py` (`_related`, `_related_lines`, `_touched_now`), `judges/code.md`, the criterion `ts-code-related` in `outcome.json`, the cases `met-ts-code-related`, `unmet-ts-code-related` and `unmet-ts-code-related-folder-name-matched-in-one-letter-case` under `evals/calibration/code/`.

## Measured

- A break that only words describe is invisible. A spec behaviour that states what the tool does, without naming a file or an identifier, gives "names none", and the brief then tells the judge not to open the spec. In a graded case of exactly this kind the judge found the break only because it opened the spec against its brief; the package's own case for it passes only because its hand-written statement is false.
- Ordinary words count as names. A touched function called `run`, `check` or `state` makes every spec that uses the word "name touched code". In a change that touched 68 identifiers, 14 of 16 statements beyond the cut held nothing but such words; of 16 statements that named touched code in stored prompts, 12 matched only short lowercase words. Readers and the judge open those specs for nothing.
- A cut list pauses the run. The evidence lists at most 60 related specs, and the brief makes the criterion UNVERIFIABLE for the ones left out: a change with 76 paused at its code gate on every attempt until an operator worked out the 16 missing statements. Once in 380 code judgements, and certain for every change that wide.

## Acceptance criteria

1. A statement claims no more than it knows. Where the program found no name, the line says that no name was found and not that the spec is unrelated; the spec says for which specs the judge must still read (at least: a spec an edited spec links or depends on, and a spec whose stated behaviour concerns the same feature as the plan's rows, by a rule the program can apply), within a stated number, and for which the statement suffices, and why that split lets no measured break through.
2. An ordinary word is no name. A touched identifier counts as named only where the spec writes it as code, with its module or path, or in another form the spec lists; a single common word in prose does not count. A renamed or removed public name written in prose with a qualifying word beside it still counts; the rule says how.
3. No spec is left without a line. Every related spec found gets its statement; what is bounded is what the judge or a reader must OPEN, not what is stated. A change with more related specs than the evidence can hold says which ones it only lists, and the criterion is not UNVERIFIABLE for the number alone.
4. The order puts first what matters: specs that name touched code by a sure name, then those that must be read without a name, then the rest.
5. The brief and the criterion say the same thing as the evidence in as few words as today, and never tell the judge to skip a spec the first criterion says it must read.
6. The cases tell the truth: the check evidence of each case for this criterion is what the program really gives for its fixture (a test compares them), and at least one known-bad case holds a break described only in words.
7. Measured before and after, with no model call, on every stored run's change that can be rebuilt from the repository's history (at least 20, or as many as exist): related specs found, stated to name touched code, to be opened, characters of evidence. The numbers stand in the report.
8. Tests, each failing at the base: the three measured shapes; a sure name in code form; a common word in prose; 76 related specs. No test starts a live model session or pins a fixed change note id.
9. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide.

After the landing the operator grades the code judge on its cases (paid) and compares with the figures of 2026-12-23.

Version and notes: one note in `plugins/temperspec-tgraph/changes/0.10.0.json`, next free id at the run's base, for a user. Generated files are renewed by the declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

Must not run beside: a run that edits the package's `checks.py`, `places.py` or `judges/code.md`.
