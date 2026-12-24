What an operator tells a run is read as evidence of what the workflow was missing: every answer, correction and rescue from the session above a run becomes loop input with its source, its class and whether it helped, and guidance that repeats becomes a proposal instead of being given again (owner, 2026-12-24; issues: none filed)

Ready (2026-12-24), medium to large, one run, target 40 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-24). The owner's words: "We should treat orchestration (one which above runs) guidance, comments as feedback, are we doing it already?" and, the day before, "our goal is to build self-improved workflows which could be better just by running them". Today the engine records THAT somebody answered; it does not read WHAT was said. Two requests land before this one and are its ground: the one that keeps the words of every answer with its reason (private files of the run), and the one that counts evidence about a judge by kind and decider. This task USES those words. Spec first, one new decision record (proposed). If a criterion conflicts with an accepted record, the run stops and asks, naming it.

Known to bear on it: `gate-and-human.spec.md`, `reruns-and-feedback.spec.md` (feedback, rulings), `supervision-metrics.spec.md` (touches by class, the ladder of supervision levels), `caller-provenance.spec.md`, `cause-analysis.spec.md` (the causes `agent_decided`, `pushback`), `loop-own-proposals` and `improvement-proposals.spec.md`, `workflow-lessons.spec.md`, `post-pass-defect-records.spec.md`, `security.spec.md` (SEC-B9), the decision records on supervision and on reading folders, the code `improve/pause_facts.py`, `improve/causes.py`, `improve/record.py`, `improve/child.py`, `improve/proposals.py`.

## Measured (the operator's machine, 2026-12-24, about 200 runs of one workflow)

- 396 answers at pauses, every one by an operating agent. 295 carried a text; 24 texts were still readable afterwards. The loop's reader of a pause sees the word "given" in the place of the text.
- 279 answers have no reason word. The only cause made from an answer is "an agent decided at a pause of this kind": it says nothing of what was missing.
- In the last 24 hours the operator gave about 20 texts. By hand they were turned into requests: the same correction to two runs (a list over its limit) became a check; the same document fault in three runs is still found hours late by a test suite; a wrong word about who had decided something became a rule; two pauses were an overloaded machine and nobody's fault. The loop proposed none of it.
- Guidance can be wrong: one correction given to two runs stated a rule the engine does not have. A later review found it.
- What an operator does OUTSIDE a pause leaves no trace at all: a commit into a run's branch, a run stopped and finished by another way, a request rewritten after a run failed on it.

## Acceptance criteria

1. Every piece of guidance is one record: the text's place (private, never copied), who gave it (person or agent, by the engine's provenance), when (an answer, a ruling, a correction outside a pause), the pause and the gate it answers, and the run, unit, attempt and prompt, check and brief versions it met.
2. It is classed by what it shows was missing, in a closed set the specification defines, each with one example and the side it points at: the prompt did not say it; the prompt said it and the step did not follow; a program could have checked it; the judge or its brief was wrong; the task itself was wrong; the machine or a service failed; an engine defect; a decision only a person could make (no defect). One loop session classes the guidance of a run from its text and the pause's facts, with "cannot tell" as an answer; a program checks what it can (a claim that a check failed for the machine's load is compared with the records).
3. Whether it helped is read from what followed, with no model call: the next attempt passed the gate that had stopped it, the same blocker came again, or a later gate, review or recorded defect contradicted what the guidance said. Guidance that was contradicted counts AGAINST itself and never becomes a proposal.
4. Guidance that says the same thing in two runs or more is one cluster, however it is worded, with its runs, its class and how often it helped. It ranks in the backlog beside the other clusters, and above a cluster of equal count that no operator had to step in for.
5. A cluster of the first three classes leads to a proposal by the ways that exist (prompt text, a lesson, or for a check an issue that says what to check), written as a rule in the workflow's own words: no sentence of an operator is copied, no name, path or task of a run stands in it, and the literal rules hold.
6. An operator can record what was done outside a pause in one command: what was done (a closed set: a hand commit, a stop and another way to finish, a changed request, an answer given elsewhere), to which run, and why in a sentence; the operate skill says when. An agent's own chat is not read by the engine, ever.
7. Rules are not learned from authority. A person's guidance and an agent's are shown apart and both need the evidence of criterion 3; a decision of a person that settles a question of taste or scope is recorded as a decision and proposed as a rule only if the person said it is one.
8. A reading verb and the loop report show, over a window: guidance given, with its class, helped or contradicted, by person and by agent; the five that repeat most; and how much operator time and cost they stand for, so that "fewer rescues of the same kind" can be seen from version to version.
9. Nothing of a text leaves the machine (SEC-B9): canary tests for issues, comments, pull requests, reports and traces.
10. Tests, generic and model-free with stand-in sessions, each failing at the base: the same correction in two runs in other words; one that helped, one that was contradicted later; a machine fault; a person's decision; a record made outside a pause; an old store with no texts (counted as not readable, never guessed). Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide.

The fails-on-the-base proof is made at the landing review.

Version and notes: one note of kind `added` in the engine's unreleased change notes, next free id at the run's base, for a user: what you or your agent tell a run is now counted as evidence, and advice you keep repeating becomes a proposed fix.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

Must not run beside: a run that edits `improve/causes.py`, `improve/record.py`, `improve/child.py` or `improve/proposals.py`. It starts after the request that keeps every answer's words has landed.
