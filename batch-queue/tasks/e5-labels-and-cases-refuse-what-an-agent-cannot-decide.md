An agent cannot record a gold label as a person's on the strength of a person turn about something else, a person's turn counts as naming a decision only when it came after what was shown and does not negate it, and a calibration case refuses a copied line split inside a word and a short secret by a stated rule (issues: #520, #500; related #447, #446, #490)

Ready (2026-12-09), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- `caller-provenance.spec.md`: PRV-B14 (the decider of a deciding call), PRV-B24 (`evals confirm` needs every word and refuses `turn_only`); `label-proposals-and-bulk-confirmation.spec.md`: LPC-B13; `calibration-case-intake.spec.md` and `calibration-case-comparison.spec.md`: CCI-B9 and CCI-B20 (lines under 20 plain characters are not compared), CCI-B15, CCI-AC11 to CCI-AC19.
- The provenance rule says it is accounting and not a security boundary (the spec's introduction). The request does not change that: a forged journal line and a terminal under a pty stay out of scope and the spec keeps saying so.

## Measured

- `provenance.py` `decide` (lines 153 to 182): an agent that passes `--relayed` and finds the person's turns in the host journal gets `relay = turn_named` when the wanted words are among the `names` of any turn after `since`, else `turn_only` when there is any turn, else `claimed`. Both `turn_named` and `turn_only` give `decided_by = person`. The words are matched anywhere in the prompt: order, negation and meaning are ignored.
- `cli/improve.py`: `evals confirm` (line 372) calls `decide` with both words and refuses `turn_only` with exit 2 (since #447; change note `E0.12.0-4`). `evals label` (line 326) calls `decide` with `words=("evals", "label")` and no level check: it writes `by_person = True` on `turn_only`. `decide` is called without `since` by `evals label` and `evals confirm`; the other verbs that relay at `turn_named` (`stamp promote`, line 810) have none either.
- Landing review of `j1b2` (#447, 2026-12-08), finding 4: with a journal holding one person turn about something else, an agent wrote a gold label `by_person: true` with `evals label --relayed` (exit 0, a throwaway run). Finding 2: the message says "the last message of the person" but the code looks at any person turn of the session. In the trust matrix, the journal with a turn naming `evals` and `confirm` gave exit 0 and six labels `by_person: true`, relay `turn_named`, for `--relayed` and for `--relayed --as-agent`.
- The same review: "Please confirm that the evals ran green before you merge", "please do not run evals confirm yet" and "what does evals confirm do?" each stored `names [confirm, evals]` and made a later `--relayed` confirm write labels as a person's. The label stores `caller.relay` (the level) but not the turn that decided it.
- Landing review of `j1a2` (#446), 90 inputs tried against a fixture thread: `evals add` (`evals/intake.py`) admits a line split in the middle of a word, and a 15-character e-mail address and a 16-character token alone on a line; lines under 20 plain characters are not compared (CCI-B9, CCI-B20) and the spec names the reviewing person as the control. The tests CCI-AC11 to CCI-AC19 pass and cover neither form. Refusals so far print file and line and never the text.

## Acceptance criteria

1. `evals label --relayed` records a label as a person's only at the relay level `evals confirm` requires (`turn_named` or `direct`); at `turn_only` it exits 2, writes nothing and says what to ask the person. A fixture drives the real command in a subprocess with a journal that has no turn, one turn about something else, and one turn that names the decision, and shows the stored label and the exit code for each.
2. For every verb that relays at `turn_named`, a person's turn counts as naming the decision only when it came after the command that showed what is decided and does not negate it: a turn before the command, and a turn such as "please do not run evals confirm yet", do not count. The request lets the run choose the rule and the spec states it and what it costs in false refusals; it tests one verb per rule form.
3. Each label written through a relay records the decided block: the level, who decided and the time of the turn that named it; a label written before the change still loads and scores.
4. `evals add` refuses a copied line of the thread's text that is split inside a word (one break, or two), with file and line and no text printed, and states the cost of a false refusal in the spec; a neutral rewrite of a fixture thread is still admitted.
5. A short secret below the compared unit (an e-mail address, a long mixed token, a known credential prefix) alone on a line is refused by a rule the spec states, whatever the line length, with file and line and no text printed; the existing intake tests pass unchanged.

The specs state the behaviour within their byte budgets, each new test carries the id it proves, and the engine test files named below, `ruff check src tests` and `mypy` pass.

The generated files stay as the generators write them. Version numbers and change-note ids are assigned at merge; the engine on trunk is 0.12.0 and unreleased, so the change adds one note, with a short human `line` and a `group`, to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_provenance.py tests/test_label_proposals.py tests/test_calibration.py tests/test_calibration_case_intake.py tests/test_supervision_cost.py tests/test_cli_help.py tests/test_spec_budget.py tests/test_spec_form.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked on trunk: `provenance.py` (`decide`), `cli/improve.py` (`evals label`, `evals confirm`, `stamp promote`), `evals/intake.py`, `supervision_cost.py` (`_names`); discovery may choose otherwise and says why.

- The level check of `evals confirm` moves into one helper that `evals label` also calls; `decide` takes the time the command printed what is decided and ignores earlier turns.
- The hook that stores a turn's `names` keeps the prompt's order, or the verb is matched as a phrase; a negation word before the phrase removes the name. The spec states the rule.
- The comparison of an offered file also runs on the thread's text with line breaks removed; a pattern rule runs on every offered fixture file, on the words of the spec's list.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

A forged journal line and a terminal under a pty (the provenance spec calls itself accounting); the follow-ups of `j1b` that are not about the relay (unchecked `--digest`, case-by-case writing, stale gate, unpruned sheet records, a bare `--except`); a paraphrase, one word replaced, reordered words and look-alike letters in a case (CCI-B15 and the sentence on what the comparison cannot see stay); the supervision-cost side effect of the new hook rule beyond the test that it still counts.

Likely files: `provenance.py`, `cli/improve.py`, `evals/intake.py`, `supervision_cost.py` (the stored names), `caller-provenance.spec.md`, `label-proposals-and-bulk-confirmation.spec.md`, `calibration-case-intake.spec.md`, the evals skill (its wording of "your last message"), engine tests; the version files and one change note.

Must not run beside: a request that edits `cli/improve.py` or `improve/calibration.py` (`j1c`, `l1` to `l5` where they edit `cli/improve.py`, #467), `evals/intake.py` or `calibration-case-intake.spec.md` (#490), `caller-provenance.spec.md`; no engine decision record is added. May run beside a package-only run, `q1` to `q6`, `o1b` and `o2` (no shared file). Cost class: standard.

After it lands: `evals label --relayed` with a journal of one unrelated turn is tried once on trunk and stated on #520; #520 and #500 are closed when both hold.
