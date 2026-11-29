# Engine commits read for i274

Read: `git log --no-merges b12f71c4..HEAD -- plugins/tempergraph` (about 670 commits), in groups by area, with `git diff --stat` of `engine/src`, `skills`, `bin`, `hooks` and `.claude-plugin` over the range, and the diffs of `cli/`, `contracts.py`, `model/`, `constants.py`, `store/layout.py`, `data/` and `hooks/hooks.json`. Entries are in `engine/src/tempergraph/data/changelog/0.3.0.json` (`E0.3.0-<n>`).

Run-step commits (`docs(temperspec): triage|discovery|plan|expand|independent_review for <task>`) carry only the run's task notes, plans and specs under `docs/`: no entry (documents, no surface a consumer acts on). Run-code commits (`feat(temperspec): code|phase for <task>`) carry the code of the task named; each is placed under the entry its change gave, or the reason it needs none.

## Entries by change

| Entry | Change | Commits |
|---|---|---|
| E0.3.0-1 | council unit | code and phase commits of r3-t3-1, r3-t3-2 (`a0e2a43d`, `e4f1b48a`, `d16be02a`, `07a171f0`, `33473041`, `f6ed5a39`) |
| E0.3.0-2 | contest unit | code of r3-t4-1b, r3-t4-2 (`1ff53e04`, `0b30b356`, `917af2b0`, `dbe68646`, `b3761b25`, `e0885192`) |
| E0.3.0-3 | sub-workflow unit | code of r3-t2-1a, r3-t2-2, r3-t2-3 (`28eb01ae`, `b2c03867`, `4c0be374`, `ab88a800`, `e6745de9`, `ee0988ff`), `545a36e7`, `d246cdb8` |
| E0.3.0-4 | concurrent map | code of r3-t8-1 to r3-t8-4 (`ba9f9a15`, `934104cb`, `2f303823`, `20e55713`, `2fdc82b5`), `5067171d`, `235994e3` |
| E0.3.0-5 | gate `back`, `judge_may_skip` | code of r3-t1-1b, r3-t1-2 (`e69c34f4`, `faf4f5c8`, `8e254d4f`, `e16fb098`, `44a39357`, `1553f993`) |
| E0.3.0-6 | ask deadline `defaults` | code of r3-t5-1, r3-t5-2 (`f9904c81`, `46bee480`, `af6953dd`) |
| E0.3.0-7 | `step_files`, `text_budgets` | `355a56ca`, `451be750`, code of i170b (`0803ad1d`, `83b64b1c`, `5f368483`) |
| E0.3.0-8 | `loop_dry_run` | code of loop-fixes (`bebfebd8`), i196 (`c2ab905e`, `f99bff7a`, `7e3459b4`, `42f558fd`) |
| E0.3.0-9 | step skills declared, isolated session | `cb4d0dad`, `b5788f34` |
| E0.3.0-10 | workspace paths, reads inside workspace | `4bd55c14`, `f64b509c` |
| E0.3.0-11 | judge views and prompts | `d1c71711`, `053c9ac5`, `8a6315a3`, `3726bc35`, code of i205 (`a8f4843a`, `0679f7c3`) |
| E0.3.0-12 | schedules | code of i189a, i270, i275 (`22fcd30c`, `56a4a163`, `34bb5806`, `31e45209`, `3a6e4193`, `171525f3`, `a0fa9a62`), `c3e0b9cd` |
| E0.3.0-13 | `wait` several, `resume --reason`, `help`, `worktree prune` | `6b68e7b2`, code of i7, i9, i16, i17-18, i6-8, i58, i59, i61 |
| E0.3.0-14 | svg graph, audit tools and history, stats forget, outbox | `9ac36937`, `c7fbbe01`, `f564dff3`, `6a239c4a`, code of i170, i170c, i171, i171b, i172, i201, i203a |
| E0.3.0-15 | status, attention, store prune | `f653bb3d`, `64fd7195`, `e2b8582a`, `a44c9fbd` |
| E0.3.0-16 | user-scope isolation | `b5788f34` |
| E0.3.0-17 | new state files | code of i123, i123b, i21, i21b, i144, i144b, i148, i153 |
| E0.3.0-18 | claude range, MCP proxy | `545a36e7`, `e77aab7d`, `b80c335b`, `72dc9e1f` |

## Commits that need no entry, with the reason

Fixes, internals and tests with no surface a workflow, operator or integration acts on:

- `a49d0e23` fix: MIG-B15 key check skips cleared units (internal check)
- `bcb04bf0`, `ecd9c07d`, `7bc586aa`, `d2c3e089`, `f934c691`, `a1bbe8a5`, `5917fc0e`, `66086463`, `02a2a198`, `4d0e40be`, `72dc9e1f`: tests and style only
- `739ba0e2` fix: warnings in `run --check` counted (output wording only, not a documented field)
- `c1b0bc01`, `f15cfa1d`, `685fc407`, `a880075b`: suite isolation fixtures
- `fa2707e6` fix: repeated-text audit finding is advisory (audit finding severity, already advisory by default)
- `19ac3d42`, `6a38f146`: fixes for git 2.39 and Python 3.11, restoring intended behaviour
- `723b3cbc`, `bebec64e`: type annotations
- `42a9552d`, `02b768f8`: improvement-loop filing and proposer text (internal to the loop)
- `7f16dda1`: the loop thinks at max effort (internal)
- `5949e876`, `9af137be`, `b4f2cc76`, `19f9cff5`, `66268317`, `c771fd5e`, `5d86a3a6`, `b926d672`, `db677b82`: fixes of behaviour the specs already stated, no documented surface changed
- `d018eb57`: temperspec package change, belongs to that package's notes
- `ec2f31fd`, `709b14fa`: temperspec package change, belongs to that package's notes
- `84ce2e4b`: monitor change, belongs to the monitor's notes
- `048aed50`, `a2a9a238`, `97f9cff8`, `838fed9b`, `f827cd0e`, `4ee2aa9b`, `aede50ff`, `fa823c73`, `e96ea8e6`, `2165d0ae`, `5cde5d3a`, `04d3bc4e`, `0a25c393`, `851be750`, `af473ae3`, `1703d769`, `e36195af`, `676094b4`, `2c4e572c`, `a8fcd2bf`, `790bd25c`, `2233eed0`, `b3ebe65f`, `df378d9e`, `7b2f58b0`, `24a9701b`: docs and renames of documents only
- `1df479f1`, `d035a56b`, `dfaa82f6`, `325d815c`, `fd4f18ee`, `dacf4f3f`: research and decision notes: documents only
- `f824385b` to `c6557f44` (the spec migration series, 40 commits `docs(tempergraph): migrate ...`), `dd3d959c`, `c2c80881`, `23cde6d6`, `15cc6efe`, `d8c2bfae`, `d0fb075d`, `fc4223c5`, `51afafd6`, `d2df782c`, `e8971e7e`, `47869c0d`, `a3b3e7eb`, `f322143b`, `d49c0033`, `887b6391`, `83af8646`, `edea60e8`, `1733a27b`, `e6372d76`, `b80c335b`, `a6da7154`, `97abaeee`, `11dfc3ea`, `72c4e3ba`, `e77aab7d`, `fa8b869a`: specs, plans, live-check records
- `be4dccb5`: speedup-runs code: run speed inside the engine, no surface changed
- Run-code commits of tasks that changed only specs, tests or internals: i111b, i124, i126, i129, i132, i63-64, i65, t-30e1f2509b, i169, i144 and i144b parts not named above (`aacde4ad`, `7b3e402d`, `32d11271`, `e8aaa766`, `107829ea`, `60255834`, `47636acf`, `3fc62010`, `9ab25bdc`, `118fac09`, `321162da`, `e263c6e0`, `158898fc`, `3bbc6895`, `4900fb61`, `8c93b14d`, `65c1cbf4`)
- Run-code commits of i196b, i204, i206, i208, i255, i148: monitor, temperspec package and internal run facts (`b8e87d46`, `5c712bec`, `0644e448`, `4b836a58`, `4eef6060`, `de5290b1`)
- Run-step commits (`docs(temperspec): ...`): documents only
- Run-phase commits (`feat(temperspec): phase for <task>`): the phase sessions of the code commits above, placed with the same task
