A defect that a later review finds in a run that passed all its gates can be recorded against that run, naming the gate and criterion that should have caught it, and the loop reads such records as findings, counts them and clusters them, so that what reviews keep finding becomes input for improving criteria, judges, prompts and checks (owner's direction of 2026-12-22; issues: none filed)

Ready (2026-12-22), medium, one run, target 25 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-22). If a criterion conflicts with an accepted decision record or spec, the run stops and asks, naming it; a changed accepted record takes the form "a new record, pointer in the old one". Where the specs already own a neighbouring behaviour (escapes read from a pull request, labels, harvest), the new behaviour is written beside it and changes none of it. No other stop is expected.

Known to bear on it, read before the plan: the specs that own escapes, labels, lenses, findings, clusters, the backlog, filing and the loop report (`improvement-data.spec.md`, `improvement-proposals.spec.md`, `lifecycle-and-evals.spec.md`, `caller-provenance.spec.md`, `security.spec.md` SEC-B9, the specs of the loop's filing and of held findings), and the code: `run/outcome_record.py` (what makes a `met` run an escape today), `improve/escape.py`, `improve/lenses.py`, `improve/proposals.py` (clusters), `improve/filing.py`, `improve/loop_report.py`, `observe/labels.py` (the nearest existing verb), `improve/fixes.py` (a small append-only record with a writing verb, as a model of form).

## Measured (a read-only survey of the engine and this machine's records, 2026-12-22)

- The engine writes an escape finding only from a pull request it has read (a review asking for changes, a follow-up commit on a file the run wrote, a rerun). On a machine where runs are landed by a review outside a pull request this path has no input: 589 run rows, none with a pull request, no escape finding.
- No verb records "the run passed; a review found defect X; gate G or criterion C should have caught it". The nearest, `label --value disagree --criterion`, has no defect identity, is refused for a gate with only a check, and an agent's label counts in no figure.
- Outside the engine, the operator's reviews of 106 finished runs hold 393 such findings (69 blocking, 62 fixed before merging); about half of those acted on are decidable by a program. The loop has seen none of them.
- Clusters take every fault finding with no threshold, so a finding of this kind would reach the backlog and the cause analysis with no new filing rule.

## Acceptance criteria

1. A record of a defect found after a run passed can be written against a finished thread by one verb, with no model call: the thread; the unit and, when known, the criterion that should have caught it (the id must be one the thread's workflow version declares, else the verb refuses with exit 2; "none" is a legal value and means no criterion covers it); a kind from a closed set of words the spec lists (it covers at least: a defect of the built thing, a hole in a trust boundary, a test that does not prove its criterion, a weakened existing assertion, a gap or contradiction between documents, a check of the repository the run did not run, a stray file, a fault of the task's own text); a severity from a closed set (blocked the merge, fixed before the merge, noted); whether a program could have decided it (yes, partly, no); and optionally the commit that fixed it. Records are append-only; one can be withdrawn by a second record, never edited.
2. Who wrote it is recorded by the engine from the caller's provenance, not from an argument. A person's and an agent's record are both kept and both counted, and every figure and listing shows the two counts apart.
3. Privacy: the record holds ids, closed words, numbers and commit hashes only. A free-text note may be given; it is kept under the state root, shown only by the local reading verb, and reaches no finding, issue text, pull request text, report sent upstream or cluster name. A canary test proves it.
4. Many records can be given at once from a file (one record per line in the form the spec states), all checked before any is written: one bad line refuses the whole file with exit 2 naming the line, and nothing is written. A second import of the same file adds nothing.
5. The loop reads the records as findings with no model call: one fault finding per record, with a cause word that names the kind and the criterion (or "none"), a fingerprint that is the same for the same workflow, kind and criterion across threads and different otherwise, and the thread as its sighting. The existing escape path from a pull request keeps working and the two are told apart in every listing.
6. The findings reach the cluster backlog as any fault finding does and can be given to the existing cause analysis. Whether they are FILED as issues: findings from a person's records follow the existing filing rules; findings from an agent's records are reported and clustered and, by default, not filed (one named parameter, default off, with its reason: the owner decides whether an agent's review may file).
7. Counted for a person to read, with no model call and in under a few seconds on a store of this size: per workflow, records per finished run over a stated window; and per criterion, how many records name it, split by severity and by "a program could have decided it". The loop report shows the per-run figure beside its existing figures; a reading verb lists the per-criterion table, largest first, and the records of one thread.
8. A fix recorded with the existing fix verb for such a fingerprint is followed as for any fingerprint (runs since, sightings since).
9. Every behaviour has a spec behaviour with an acceptance criterion a test can decide and a test that fails at the base; no test starts a live model session, calls a code host or pins a fixed change note id. The skills that tell an operator or a reviewer what to do after a run (operate, and the package-neutral review guidance if one exists) say in two sentences when and how to record such a defect.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased engine 0.13.0; one note of kind `added` in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`, next free id read at the run's base, written for a user (what they can now do and why it matters to them).

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`).

## Proposed design (not binding)

- An append-only file under the improvement data, in the manner of the fix record, and a verb beside `improve fix` / `improve filed`.
- A lens that maps each record to a finding; the fingerprint from workflow, kind and criterion.

## Out of scope

Reading a code host for reviews (exists); any workflow's criteria, checks, briefs or prompts; proposing or trying a change from these findings (the loop's switches are the owner's); judge measures from ordinary runs (a separate request).

Likely files: a new module under `improve/`, `improve/lenses.py`, `improve/loop_report.py`, the command line, specs, tests, the operate skill, the command reference, one change note.

Must not run beside: a run that edits `improve/lenses.py` or the loop report's figures (lr2 is in its last step: if it lands first, merge at the landing review).
