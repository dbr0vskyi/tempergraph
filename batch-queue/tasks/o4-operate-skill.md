The operate skill and the running guide state the read order for a stop, the answer policy and the post-run digest; a fresh session per batch (issue: #TBD)

Owner request of 2026-12-01 (P1). Engine plugin text only (`plugins/tempergraph/skills`, `docs/guides`) and the repository's `CLAUDE.md`; no engine source. The engine names no workflow. In one week of supervising 42 runs no skill was invoked: the session had started before the plugins were installed (2026-11-27), and skills are listed at session start. The skill text was read as a file twice. Its rules would have avoided part of the waste (wait instead of exit files, verbs instead of the run log), and it is silent on the three things that cost most.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

Measured against `skills/operate/SKILL.md` (3,775 bytes), `skills/run/SKILL.md`, `docs/guides/running-workflows.guide.md` (9,388 bytes) and `CLAUDE.md`, section "Operating runs":

- The skill names four reads at a pause (`status --detail --unit`, `attention`, `logs --kind check`, `events`) with no order, no sizes and no stop rule. Measured sizes: `status <t> --detail` 181 k to 302 k characters, with `--unit` 15 k to 55 k; `logs <t> --kind check` 123 k to 3.1 M, with `--session <unit>.<attempt>` 4 k to 18 k; `facts` 743. Nothing warns that the forms without `--unit` and `--session` are 10 to 200 times larger. 2.4 reads per stop were made, each through an inline filter.
- It says "decide from the repository's documents" and gives no policy for pauses that recur. Of 90 answered pauses, 30 had one answer nearly every time: an ask whose questions all had defaults (7 of 7 the defaults), a refused tool access (9 of 12 retry with feedback), a spent loop budget at a review step (4 of 4 back to the step before it), an unresolved gap with no blocker that names a fix (7 of 9 proceed). 41 of 90 decisions carried no reason word although the skill requires one for an agent.
- It says "wait, do not poll" and does not say that `wait` exits 5 at its own timeout (default 3600 s) while the run is alive, nor that a thread already ended returns at once: 23 waits were wrapped in shell loops, 20 sleep loops ran.
- Step 4 (exit 0) names `improve review show` and nothing else; `report --supervision` covers a window, not a run. No text says what to report after a run: cost by unit, repeats, pauses and answers, long checks. 3 of 27 finished runs had their review read.
- Feedback: `--feedback '…'` inline is the only form shown; `--feedback-file` exists (6 uses against 85 inline).
- It does not say that `status` and `attention` record a lost runner and may start its loop once (they write and can spend), while `facts`, `events`, `logs` and `wait` write nothing.
- Landing a finished run's branch is not mentioned in any skill or guide; request #322 covers the script.
- `CLAUDE.md` "Operating runs" lists verbs and skills; it does not say when a session can use the skills or how long a session should supervise. The median context re-read per call grew from 151 k tokens on day one to 830 k on day six.

## Acceptance criteria

1. The operate skill states one read order for a stop, cheapest first, with the form of each read that is safe to read whole and a rule for when to stop reading; it names the two forms that must not be read whole.
2. The skill states which reads write or can spend, and which never do.
3. The skill holds an answer policy: for each pause kind and reason the engine has, either a standing answer with its condition and its reason word, or the statement that the pause is decided by reading or goes to the person. The policy names no workflow, unit or criterion of a package; a package may add its own rows in its own docs and the skill says where an operator looks for them.
4. The skill says how to wait: one wait over all live threads, what a timeout looks like and what to do then, and that a thread already ended returns at once.
5. The skill says what to report after a run ends (outcome, cost by unit, repeats, pauses with the answers and reason words, the loop's review counts) and with which verbs, and that feedback is passed as a file.
6. The guide `running-workflows.guide.md` holds the same read order and exit meanings as the skill, stated once and linked, not copied.
7. `CLAUDE.md` "Operating runs" says to start a fresh session for each batch of runs and why (skills are listed at session start; the context a call re-reads), and where the hand-over for the next session is kept.
8. Every command in the changed texts exists in the engine at the merge base (`tempergraph <verb> --help`), proved by the repository's existing check of skill and guide commands or by a new test with the criterion's id.
9. The skill stays within the size the plugin's skill rules allow; the engine suite passes. Ids and version numbers are assigned at merge.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; no criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

## Proposed design (not binding)

Checked: `skills/operate/SKILL.md`, `skills/run/SKILL.md` and its `references/pauses.md`, `skills/troubleshoot/SKILL.md`, the guide, `engine-workflow-boundary.spec.md`, `decision-reasons.spec.md` (the `--reason` rule, CLI-B24, CLI-B30). Discovery may choose otherwise and says why.

- Read order today: (1) what the exit or `wait` printed; (2) `facts <thread>`; (3) `status <thread> --detail --unit <unit>`, the `pause` block and the unit's last attempt only; (4) `logs <thread> --kind check --session <unit>.<attempt>`; (5) `events <thread> --since <seq>`. When `o1-stop-document` lands, steps 1 to 3 become the stop document.
- The policy as a table in `skills/operate/references/answers.md` (kind, reason, condition, answer, reason word), with the four standing rows measured above and "never proceed at exit 5".
- A short "after a run" section; landing stays one line that points to #322.

## Out of scope

- Engine source; the stop document, `wait` and detach (`o1` to `o3`); the landing script (#322).
- An automatic answer by the engine (`--auto-reopen` exists; a policy file the engine applies is a later request).
- Skills of any workflow package.

## Later slices

- A policy the engine applies itself to named pause kinds, with the answers counted as designed touches.

Likely files: `plugins/tempergraph/skills/operate/SKILL.md`, a new `skills/operate/references/answers.md`, `docs/guides/running-workflows.guide.md`, `CLAUDE.md`, the engine plugin's version files and one change note.

Order: can run now, alone; reworded after `o1` and `o2` land. Not beside a run that edits `CLAUDE.md` or the running guide.
