# What repeated answers at one unit show was missing is a fault of the workflow that files on its second run, whoever answered

Ready (2027-01-01), stream A (loop and engine), ENGINE (generic), `plugins/tempergraph`. Every criterion is stated for any workflow and proven with an engine fixture that names none. Medium; one run, target 35 USD. The owner answered the question of issue #784 on 2027-01-01 (quoted below): the new decision record stands beside the accepted ones.

Start note (operator, written by an agent).

The two rulings:
- The owner, 2026-12-15: "The loop files only a cause that is seen in more than one run OR has a remedy rule; operator answers and generic budget buckets are never filed; everything else is kept locally and shown by a command." This is the ADR `a-loop-finding-files-on-a-second-run-or-a-remedy-rule`, point 2, HLF-B5.
- The owner, 2026-12-24: "We should treat orchestration (one which above runs) guidance, comments as feedback, are we doing it already?"
- The owner, 2027-01-01, on the questions of the analysis behind #784: "Go with recommended what is related to analysis". The recommendations so accepted: a cause that names what repeated answers at one unit show files by the second-run rule, under a new decision record that stands beside the accepted records and replaces none of them; that cause is a fault of the workflow's side even when the caller that started the run gave the answers; the answers' words stay on the machine, only the loop's own sessions read them, and every filing stays free of text.

Evidence:
- In the 36 `temperspec` threads with an event since 2026-12-28, all 56 answers came from the agent that started the run. This makes every `agent_decided` finding `designed` (FRC-B6, `improve/causes.py:670-678`). The budget and answer findings are `never_filed` (`improve/hold.py:19-21`).
- Over the whole store, by the operator's reading, 174 answers in 97 runs show one of five things at a unit. For 69 of them the recorded facts alone show it. The kinds are:
  - a spent budget that the answer's retry cleared;
  - a `proceed` or unchanged retry after which the gate passed;
  - a send-back to an earlier unit;
  - a judge that graded places it had not opened;
  - a gap pause with nothing unmet.
- The loop filed #453, #519 and #456 for such causes before 2026-12-15. None has had a sighting since 2026-12-16.
- The facts needed are recorded without text: the decision, the reason word, whether the workspace changed, the back target, and the next gate's verdict of the same unit and item (`improve/pause_facts.py:94-121`).

Known to bear on it, read before the plan:
- the decision records `a-loop-finding-files-on-a-second-run-or-a-remedy-rule`, `a-decision-by-the-caller-that-started-a-run-is-designed`, `supervision-is-a-promotion-and-improvement-measure`, and the decision rule of the temperspec package (a record that stands beside another, or replaces it whole);
- the specs of held findings (`loop-held-findings`, HLF-B5), friction causes (`friction-causes`, FRC-B6), cause identity (`loop-cause-identity`), the remedy table, pause facts, supervision metrics, and security (SEC-B9);
- the code `improve/causes.py`, `improve/hold.py`, `improve/filing.py`, `improve/pause_facts.py`, `improve/remedy_rules.py`;
- #255, #700, #749, #453, #519, #456;
- the read command that request `tw1` adds (this run starts from a base that holds it).

## Acceptance criteria

1. When answers at one unit show the same thing in more than one run, the loop records one cause that names what they show, as a fault of the workflow's side for that unit. What they can show is a closed list the spec defines, read from recorded facts only: at least the five kinds of the start note, and a ruling asked for again on a question or criterion already ruled on in the same thread. Who answered (a person, the starting agent or another) does not change the class.
2. That cause is decided by the filing rules every fault follows, by its count of runs. It is not held back because an answer made it. The answer causes that HLF-B5 lists, and the class of the starting agent's single decision (FRC-B6), stay as they are.
3. An answer counts as having cleared its pause only when the recorded facts show that the work went on: after a retry or a send-back, the same unit and item's next gate passed; after a `proceed`, the run passed the next gate it reached. Otherwise it is not counted as cleared. It may still count for a kind that does not need clearing, such as a send-back to the same earlier unit.
4. The cause reads no answer text. Its issue names the unit, what the answers show, the runs, and the pause kinds and reasons. It holds no text of an answer (SEC-B9).
5. One answered pause gives this cause at most once. Its other findings (the pause's own cause, `agent_decided`, `retry_*`, `retries_spent`) keep their own identity. A pause that joins this cause says so in the loop's record.
6. Supervision counts and levels are unchanged.
7. The decision the owner gave on issue #784 is written as a new decision record in the form the decision rule sets. If it stands beside the accepted records, each of them gains a pointer line under its title and no other change.
8. For a recorded thread, the read command of `tw1` shows the new cause where the thread's stored answers make one.
9. Tests, model-free, each failing at the base:
   - two runs with the same kind at one unit (files on the second run);
   - one run (held, with its reason word);
   - the same kind at two different units (two causes);
   - a person's answer and the starting agent's (one cause);
   - an answer whose next gate failed again (no "cleared");
   - a ruling asked for again;
   - the HLF-B5 causes unchanged.
10. No number appears in code without a spec behaviour that names it. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide. Ids are numbered on with each spec's own prefix, and each spec stays within the spec rule's size limit; `friction-causes` and `loop-held-findings` are near it, so new behaviours go to a new spec.

The fails-on-the-base proof is made at the landing review.

Version and notes: one note in the engine's changelog file of the unreleased version (`src/tempergraph/data/changelog/`, next free id read at the run's base), written for a user. It says that when you or your agent keep answering a pause the same way at the same step, the loop now reports it as a fault of the workflow, the second time it happens. The line stays within the limit the release-content rule sets.

Verify: the repository's declared commands for the engine, each whole-suite command written exactly as `tempergraph.commands.json` declares it (no added option); the test files the run adds or touches may also be run alone with `-n 0`; `ruff check src tests`; `mypy` on the changed source files.

## Out of scope

- The words of answers (`sg3`).
- Classing them by a model (`of1`).
- Same-root-cause joins across symptoms (#689, `dc2`).
- Remedy-table rules for budget causes.
- The supervision ladder.

Must not run beside:
- `op2` (live);
- any other stream A run that edits `improve/*.py` (`ob1`, `tw1`, `sg3`, `lx1`, `of1`, `dc2`, `sg1`, `rc1`);
- `en1` (both change `improve/filing.py` or `improve/hold.py`).

`dr1`, `aq1`, `vo1` and `s6` touch other files.

Likely files (under `plugins/tempergraph/engine/` unless noted): `src/tempergraph/improve/causes.py` or a new cause module beside it, `improve/pause_facts.py`, `improve/hold.py`, `improve/filing.py`, their tests, a new spec and a new decision record under `../docs/`, pointer lines in the two accepted records, and the changelog file.
