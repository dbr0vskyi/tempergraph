The operate skill states the read order for a stop, an answer policy, how to start and wait, and what to report after a run; a fresh session per batch (issue: #TBD)

Ready (2026-12-01) but for its issue: none exists (#257 asked for the skill and the `CLAUDE.md` section, which are built). The orchestrator files one and its number replaces the first line's note before the launch. Fourth of the four operator requests (owner decision of 2026-12-01, third round); it runs after `o1-stop-document.md`, `o3-detach.md` and `o2-wait-for-agents.md` have merged and writes the skill for the engine as it then is. Engine plugin text only (`plugins/tempergraph/skills`, `docs/guides`) and the repository's `CLAUDE.md`; no engine source. The engine names no workflow. In one week of supervising 42 runs no skill was invoked: the session had started before the plugins were installed (2026-11-27), and skills are listed at session start. Its rules would have avoided part of the waste, and it is silent on the three things that cost most. When this lands, the operator script `after.sh` and the one-page loop in the tools folder's `OPERATING.md` are deleted, but for the facts no verb prints yet (see criterion 3 and Later slices).

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

Against `skills/operate/SKILL.md` (3,775 bytes), `skills/run/SKILL.md`, `docs/guides/running-workflows.guide.md` (9,388 bytes) and `CLAUDE.md`, section "Operating runs":

- The skill names four reads at a pause (`status --detail --unit`, `attention`, `logs --kind check`, `events`) with no order, no sizes and no stop rule. Measured sizes: `status <t> --detail` 181 k to 302 k characters, with `--unit` 15 k to 55 k; `logs <t> --kind check` 123 k to 3.1 M, with `--session <unit>.<attempt>` 4 k to 18 k; `facts` 743. Nothing warns that the forms without `--unit` and `--session` are 10 to 200 times larger. 2.4 reads per stop were made, each through an inline filter.
- It says "decide from the repository's documents" and gives no policy for pauses that recur. Of 90 answered pauses, 30 had one answer nearly every time: an ask whose questions all had defaults (7 of 7 the defaults), a refused tool access (9 of 12 retry with feedback), a spent loop budget at a review step (4 of 4 back to the step before it), an unresolved gap with no blocker that names a fix (7 of 9 proceed). 41 of 90 decisions carried no reason word although the skill requires one for an agent.
- It says "wait, do not poll" and does not say that `wait` exits 5 at its own timeout (default 3600 s) while the run is alive, nor that a thread already ended returns at once: 23 waits were wrapped in shell loops, 20 sleep loops ran.
- Step 4 (exit 0) names `improve review show` and nothing else; `report --supervision` covers a window, not a run. No text says what to report after a run: cost by unit, repeats, pauses and answers, long checks. 3 of 27 finished runs had their review read.
- Feedback: `--feedback '…'` inline is the only form shown; `--feedback-file` exists (6 uses against 85 inline).
- It does not say that `status` and `attention` record a lost runner and may start its loop once (they write and can spend), while `facts`, `events`, `logs` and `wait` write nothing.
- Landing a finished run's branch is not mentioned in any skill or guide; request #322 covers the script.
- `CLAUDE.md` "Operating runs" lists verbs and skills; it does not say when a session can use the skills or how long a session should supervise. The median context re-read per call grew from 151 k tokens on day one to 830 k on day six.

Already built, not asked again (engine 0.6.1): the `tempergraph:operate` skill itself with its mandate rule, `--as-agent`, check before spend, "never `proceed` after exit 5" and the exit-code table; one `wait <thread> <thread> --any` for several live threads; the `--reason` rule for an agent (CLI-B30); `CLAUDE.md` "Operating runs" with the selector form, the verbs and the three skills; the grouped `--help`.

## Acceptance criteria

1. The operate skill states one read order for a stop, cheapest first, with the form of each read that is safe to read whole and a rule for when to stop reading. It names the forms that must not be read whole, and says which reads write or can spend and which never do.
2. The skill holds an answer policy: for each pause kind and reason the engine has, either a standing answer with its condition and its reason word, or the statement that the pause is decided by reading or goes to the person. The policy names no workflow, unit or criterion of a package; a package may add its own rows in its own docs, and the skill says where an operator looks for them.
3. The skill says how to start a run that outlives the session, how to wait (one wait over all live threads, what a time limit looks like and what to do then, that a thread already ended returns at once), and what to report after a run ends (outcome, cost by unit, repeats, pauses with the answers and reason words, the loop's review counts) with the verb for each. A fact that no verb prints in a form safe to read whole is left out of the skill and listed in the run's report as an engine gap. Feedback is passed as a file.
4. The guide `running-workflows.guide.md` holds the same read order and exit meanings as the skill, stated once and linked, not copied. `CLAUDE.md` "Operating runs" says to start a fresh session for each batch of runs and why (skills are listed at session start; the context a call re-reads), and where the hand-over for the next session is kept.
5. Every command and option in the changed texts exists in the engine at the merge base, proved by the repository's existing check of skill commands (`tests/test_run_skills.py`) or by a new test with the criterion's id. The skill stays within the size the skill rules allow (SHL-B7, SHL-B8); the engine suite passes.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_run_skills.py tests/test_shell_skills.py tests/test_docs.py tests/test_skill_grants.py tests/test_source_rules.py` (add each test file the run creates).

## Proposed design (not binding)

Checked: `engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6: the engine holds no identifier a package declares; a need becomes a mechanism any workflow can use) and decision record `the-engine-names-no-workflow` (accepted): this is why the policy speaks of "the step before the review step" and never of a unit by name; `skills/operate/SKILL.md` (3,775 bytes), `skills/run/SKILL.md` and its `references/pauses.md`, `skills/troubleshoot/SKILL.md`, the guide, `lifecycle-skills.spec.md`, `orchestrator-skill.spec.md` (specified, not built, #38: not this skill), `decision-reasons.spec.md` (the `--reason` rule, CLI-B24, CLI-B30), `engine-cli.spec.md` (CLI-B12, CLI-B27); decision records `lifecycle-skills-drive-plugin-commands-then-engine-verbs` and `skills-are-a-declared-tool-capability`. Discovery may choose otherwise and says why.

- Read order once `o1` to `o3` are merged: (1) the stop document that `wait` or the stop verb printed; (2) `logs <thread> --kind check --session <unit>.<attempt>`; (3) `status <thread> --detail --unit <unit>`; (4) `events <thread> --since <seq>`. Never whole: `status --detail` without `--unit`, `logs --kind check` without `--session`. If a request of the three has not merged, the skill states the order for the verbs that exist (today: what the exit printed, `facts`, then 3, 2, 4).
- The policy as a table in `skills/operate/references/answers.md` (kind, reason, condition, answer, reason word), with the four standing rows measured above and "never proceed at exit 5".
- A short "after a run" section: `report --by unit`, `supervision show <thread>`, `improve review show <thread>`. Landing a finished run's branch is the repository's own process (#322): one line that says so and names no script.
- No accepted decision record is moved by this. An accepted record is never rewritten: if discovery finds one in the way, it adds a pointer or a superseding record, or asks the owner.

## Out of scope

- Engine source; the stop document, `wait` and detach (`o1` to `o3`); the landing script (#322).
- An automatic answer by the engine (`--auto-reopen` exists; a policy file the engine applies is a later request).
- Skills of any workflow package.

## Later slices

- The post-run digest as one document a verb prints (cost by unit of one thread, repeats, the pauses with their answers and reason words, how long each check ran): it needs the records of `o1-stop-document.md` slice 2. Until then the reason words and check durations of a finished run are read as the script `after.sh` reads them, or left out.
- A policy the engine applies itself to named pause kinds, with the answers counted as designed touches.

Likely files: `plugins/tempergraph/skills/operate/SKILL.md`, a new `skills/operate/references/answers.md`, `skills/run/SKILL.md` (only where it would be false), `docs/guides/running-workflows.guide.md`, `CLAUDE.md`, the engine plugin's version files and one change note.

Must not run beside: `o1-stop-document.md`, `o2-wait-for-agents.md`, `o3-detach.md` (it needs their merges: criterion 5 checks every command at the merge base); `i295b`, `i282` (the running guide). May run beside `i134`, `i300`, `i303`, `i189c-previews.md`, `r3-suite-reuse.md` and every package-only request (no shared file; no queued request edits `CLAUDE.md` or the operate skill). Expected lane: quick if triage finds it within the limits, else standard.

Order: last of the four operator requests, before or beside `r3-suite-reuse.md`.
