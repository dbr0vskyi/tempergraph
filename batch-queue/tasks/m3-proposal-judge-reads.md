The proposal judge can open everything its criteria name, with its reads held to named folders, is asked again once when it could not read, and a refused proposal records why (issue: #394)

Ready (2026-12-03). Slot 2, second: it is what refused the loop's first proposal on a machine-filed issue. Engine only (`plugins/tempergraph`); the engine names no workflow.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

Engine 0.11.0, trunk `0edacbc2`; proposal `bb082eefa41a` (cluster `762f46222d8a7663`, #384):

- Class `brief`, one changed line, engine checks passed; the judge's verdict was ESCALATE and the proposal was refused `judge_not_met`. 1.55 USD.
- `improve/proposals.py`, `propose`: the judge's working folder is the package folder inside the proposal's worktree; its views come from `view_set(StepSpec(), [], ...)`; since `i300` its reads are held to that folder (`executors/claude.py`, `judge_argv`). The judge's 2 read and 2 search calls addressed the worktree's root and were refused. The prompt holds the diff with package-relative paths and does not say the working folder is the changed package.
- `JUDGE_CRITERIA`, `replaces-before-adding`: its method names "the record's measures"; the prompt's references are `diff` (cut at 20,000 characters, unmarked) and `rule`.
- The record keeps `{"verdict": ...}` only. `propose` calls the judge once: the re-read of JDG-B17 (`run/judging.py`, `reread_needed`) is not used.

## Acceptance criteria

1. The proposal judge can open every file its criteria's methods name: the changed files as they are after the change, the package's other files, the measures of the change and the whole diff. Its prompt says where each is, and its reads cannot leave the folders named for it.
2. A verdict that rests on a grade the judge marked unread is asked again once before the proposal is refused; the second answer decides.
3. A refused proposal's record holds each criterion's status, the judge's one-line summary and each read or search the judge was refused, and the verb that shows a proposal prints them.
4. Fixtures with the stand-in CLI and no model call: a judge whose first answer is unread after a refused read and whose second passes; a judge that reads only inside its folders; the launch-site test pins the judge's folders. The spec states criteria 1 to 3; each new test carries the id it proves.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_proposals.py tests/test_proposals_step_files.py tests/test_judge_reread.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `improvement-proposals.spec.md` (PRP-B4; 30,521 of 30,720 bytes, so new behaviours go to a spec of their own, as `i282` and `i283` plan), `judge-and-verdict.spec.md` (JDG-B17), `independence-guard.spec.md` (GRD-B10 to GRD-B13); decision record `loop-sessions-read-a-scrubbed-reading-folder-with-confined-read-tools` (the proposal judge is one of its six readers). Discovery may choose otherwise and says why.

- The whole diff and the measures are written as files in the judge's working folder or a read root; the prompt names the working folder as the changed package.
- `propose` reuses `reread_needed` and `reread_prompt`.
- The record gains `statuses`, `summary` and `denied` under `judge`.

## Out of scope

The proposer's inputs (`i283`, `m6`); what a refused run leaves and the resubmit route (`i282`); the judge's criteria themselves.

Likely files: `improve/proposals.py`, `cli/improve.py` (the print of criterion 3 only), a new spec or one line of `improvement-proposals.spec.md`, `tests/test_proposals.py`, a new test file; the version files and one change note.

Must not run beside: a request that edits `improve/proposals.py` (`i283`, `i282`, `i228a`, `m6`) or `cli/improve.py` (`f1b`, `f5`, `f4b`, `i295b`, `i296`, `i256`, `m5`): beside `f1b` only if the print of criterion 3 is left to the landing. Expected lane: standard (4 criteria; a spec and a launch-site test).

After it lands (operator, on the owner's word): proposal `bb082eefa41a`'s change is submitted again and its verdict recorded on #384.

Order: slot 2, after `m1`.
