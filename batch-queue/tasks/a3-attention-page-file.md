One command writes one self-contained page of everything that waits on a person, with the command to answer each item (issue: #354, part 1)

Ready (2026-12-02), to start once `a1-attention-document.md` and `a2-question-shape.md` have merged and `overview.spec.md` has room for one index line. Engine only (`plugins/tempergraph`); the engine names no workflow. The page in this request answers nothing itself: each item gives the exact command, filled from the person's choices, to copy. Serving the page and answering on it is #355 (not queued). The counts and the running line of #354 are `a3b-attention-page-progress.md`: #354 has five dense criteria and the file is split before launch (hand-over rules 4 and 16).

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Owner decision of 2026-12-02

- Engine verbs under `attention`, not a separate plugin. This answers the question of #251; no part of the monitor mod changes.
- The engine may serve the page on loopback from an explicit command, recorded in a new decision record (#355). The file page goes first and needs no decision record: writing a file opens no socket.
- Order: after `a1` and `a2`, before `i307b` and `r3-suite-reuse`.

## Measured

- 90 pauses were answered in six days (2026-11-25 to 12-01, 42 runs); one run of 2026-12-02 needed 14 answers. 41 of the 90 answers carried no reason word, and 30 of 90 had one answer nearly every time.
- A pause is read today as terminal text or as JSON through an agent; the monitor shows pauses only inside Claude Code.

## Acceptance criteria

1. One command writes one HTML file that opens from disk with no network request and no other file, and shows every item of the attention document, oldest first.
2. Each item shows its workflow, thread, unit, item and state root (and its schedule or orchestration parent when it has one), its age, its reason or question with the explanation and blockers the document holds, and a control that fits what the item declares: one choice, several choices, text, number, yes or no, decision words with a feedback text and a reason word, approve or reject with the listed artifacts named.
3. For each item the page builds the exact `resume` command, or an answers file with its command, from the person's choices; text a person types can never change the command's structure.
4. The page holds no workflow-specific part: the template has no name a package declares (the boundary scan covers it), an item of a kind the template does not know is shown as its reason and command, and every text is the scrubbed, bounded text of the document; writing the page changes nothing under the state root or the home store (file hashes).
5. A spec states the behaviour within its byte budget and is named in the overview spec; the tests read the written file, at least one of them for a thread a real run paused, and each carries the id of the criterion it proves; the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_schedule_attention.py tests/test_read_only_contract.py tests/test_operator_surface.py tests/test_engine_workflow_boundary.py tests/test_source_rules.py tests/test_cli.py` (add each test file the run creates; the full suite runs at the code gate), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked at drafting of the issue: `engine-cli.spec.md` (CLI-B6, CLI-B12, CLI-B28), `stop-document.spec.md`, `security.spec.md` (SEC-B5, SEC-B8, SEC-B9), `engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6), the monitor's `actions-and-safety.spec.md` (MAC-B1, MAC-B4: the same "the person sends, typed text never reaches a command" rules); decision records `observers-read-files-not-sockets`, the monitor's `a-claude-code-mod-that-observes` and `actions-fill-the-prompt` (none edited). Discovery may choose otherwise and says why.

- Name: `tempergraph attention --html <file>` beside `--json` and `--all-roots`: a third form of the same list. No hyphenated verb.
- Template: one HTML file with inline CSS and plain JavaScript under `engine/src/tempergraph/data/`, the document embedded as one JSON block escaped for a script context. Standard library only; no build step, no CDN, no new dependency.
- Components are keyed on engine vocabulary only: the pause kinds, the question kinds, and the non-run kinds of the list.
- Evidence is shown as paths and commands; no artifact content (default taken, owner may overrule).
- New spec `attention-page`: a new spec needs room in `overview.spec.md`'s index (request `s1-overview-index.md`, #361). If the index has no room when discovery runs, stop and ask.
- An accepted decision record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The answered-against-waiting count and the running line (`a3b-attention-page-progress.md`); a listening socket, a submit, any write of run state (#355); remote use (#356); questions that are not run pauses (#357); the monitor mod; any workflow package.

Likely files: `engine/src/tempergraph/cli/observe_cli.py`, `cli/main.py` (the option only), a new module under `observe/`, one template under `data/`, `docs/specs/attention-page.spec.md` (new), `overview.spec.md` (one index line), `engine-cli.spec.md`, tests beside them, the version files and one change note. Not `run/`.

Must not run beside: `o1b`, `o1c`, `o2`, `o2b`, `o3`, `a1-attention-document.md`, `a2-question-shape.md`, `a3b-attention-page-progress.md` (`cli/`, `observe/`, `engine-cli.spec.md`); `i295b`, `i296`, `i277c-cost-signal.md`, `i256`, `i282` (`cli/main.py`, `engine-cli.spec.md`); any request that adds a spec to the engine (`overview.spec.md`). May run beside `i307b` (package only), `i134`, `i303` and `r3-suite-reuse.md`. Expected lane: standard.

Order: after `a1` and `a2` have merged and the overview index has room; before `a3b`.
