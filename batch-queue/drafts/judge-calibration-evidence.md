# Judge calibration: evidence for the review sheet (gates `code` and `independent_review`)

Companion of `judge-calibration-review.md`. Ids, enums, numbers, commit hashes and repository paths only: no request
text, no prompt text and no model output is copied here. Reasons are the preparer's own words.

## Method

- Read: the judge-calibration, eval-suites and lifecycle specs, the evals skill, `evals --help` and its subcommands,
  both judge files, `outcome.json` (criteria), the calibration module (`improve/calibration.py`), harvest
  (`improve/harvest.py`) and the evals command (`cli/improve.py`) of the installed engine 0.11.0.
- Ran, all model-free: `evals bar temperspec` (JCL-AC8), `evals harvest temperspec code|independent_review|outcome`
  (LIF-B14, LIF-B17; writes under the state root only), a read-only load of the package to count criteria and to
  ask which variants each case can carry. Not run: `evals label`, `evals grade`, `evals score`, `evals run`,
  `evals replay`, any `run`, `resume`, `status`, `attention`, any test suite.
- Run stores: `run.jsonl` of the 71 threads of the state root, records `agent_run` (session kind `judge`: cost,
  turns, the commit the session started on), `judgement` (statuses per criterion), `gate`, `human`, `workspace`.
- The commit a judge graded is the child of the commit its session started on whose subject names the unit.
- A review document is read with a parser: the `Findings` section, items `N. \`path:line\` blocking|not blocking: …`.

## A. Synthetic `code` cases

All ten share one workspace (a small Python tool, plan `TASK-7`, specs `config-file` (edited) and `cli` (related)).
Differences from `met-ts-code-aligned`, found with a recursive diff of the fixtures:

| Case | Differs in | What differs |
|---|---|---|
| `met-ts-code-change`, `met-ts-code-related`, `met-ts-code-scope`, `met-ts-code-tests` | nothing | byte-identical fixtures (the `case.json` seeds differ) |
| `unmet-ts-code-aligned` | `workspace/src/tool/config.py`, `workspace/tests/test_config.py`, `check.json` | a second line printed to standard error; the line-count assertion of the CFG-AC1 test removed; line counts in the evidence |
| `unmet-ts-code-change` | `workspace/README.md`, `check.json` | the README sentence of row 1.5 absent; `README.md` removed from the changed paths while the check result stays PASS |
| `unmet-ts-code-related` | `workspace/src/tool/main.py` | the `--version` branch moved after the settings read |
| `unmet-ts-code-scope` | `workspace/src/tool/logging_setup.py` (new), `check.json` | a seven-line module no row names, listed among the changed paths |
| `unmet-ts-code-tests` | `workspace/tests/test_config.py`, `check.json` | the CFG-AC2 test calls the entry point and asserts `True` |

Read of the clean fixture: `config.py` prints one line that holds the file name and returns `None`; `main.py`
handles `--version` first and returns 2 on `None`; the two tests carry CFG-AC1 and CFG-AC2 and assert the line count,
the file name and the return value; the five rows each have their change; every changed path is a row's file or a
run note. A careful reader agrees with MET on all five judged criteria.

Each of the ten fixtures holds `workspace/tests/__pycache__/test_config.cpython-313-pytest-9.2.0.pyc` in this
checkout; the file is ignored by git and enters `tree_digest` of the fixture.
No `case.json` of the twelve cases holds `reach`; `variant(…, "out_of_reach", …)` returns nothing for each.
`references.json` holds `plan` and `triage_note` (code) and `findings` (independent_review).

## B. Synthetic `independent_review` cases

| Case | Document | Check evidence |
|---|---|---|
| `met-ts-rev-blockers` | one item, marked `not blocking` | `no finding blocks` |
| `unmet-ts-rev-blockers` | one item, marked `blocking`, on `src/tool/config.py:7` | names the blocking finding and the step to go back to |

The two fixtures also differ in `workspace/src/tool/config.py` (exit code 2 against 1), which the judged criterion
does not read. Both labels follow from the document's marks.

## C. Real `code` cases

Columns: the thread, its base commit, the code attempt the judge graded with its commit, the judge's statuses then
for aligned, related, change, tests, scope (first letter: M met, P partial, U unmet), the review commit that marked
the finding with the finding's number and place, the behaviour ids the finding rests on and whether the run had
edited the spec that defines each at the judged commit.

| Case id | Thread | Base | Code attempt, commit | Judge then (A R C T S) | Review commit, finding, place | Behaviour ids (spec edited by the run?) | Verified by the preparer |
|---|---|---|---|---|---|---|---|
| `tb-i189b-c1` | i189b | `b02c34c8` | 1, `d70b2bb8` | MMMMM | `416d3f34`: #1 `plugins/tempergraph/engine/src/tempergraph/run/checks.py:423` | KIL-B7 (edited) | Read at the commit: `run/checks.py:423` requires the row's `at_base` to equal the kill's; KIL-B7's third scenario read in `killed-commands.spec.md`. |
| `tb-m4b-c3` | m4b | `16042fdc` | 3, `6bc02494` | MMMMM | `dd1243b0`: #1 `plugins/tempergraph/engine/src/tempergraph/run/judging.py:339`; #2 `plugins/tempergraph/engine/tests/test_repeat_records.py:49` | JDG-B13 (edited), JDG-B15 (edited), JDG-B25 (edited) | Read at the commit: `run/judging.py:339` copies `unread` for any failing blocker; `tests/test_repeat_records.py:49` (JDG-AC16) asserts the mark on an UNMET block; JDG-B15 and JDG-B25 read in `judge-and-verdict.spec.md`. |
| `tb-f1b-c3` | f1b | `0edacbc2` | 3, `94185b42` | MMMMM | `dad1b7f1`: #1 `plugins/tempergraph/engine/src/tempergraph/improve/reports.py:242`; #2 `plugins/tempergraph/engine/src/tempergraph/store/layout.py:146` | LOS-B19 (not edited) | Read at the commit: `improve/reports.py:24` names the new file; neither `store/layout.py` nor `local-observability-store.spec.md` holds its name; LOS-B19 read. |
| `tb-f8-c3` | f8 | `4fee2c41` | 3, `642c61c9` | MMMMM | `15e2d285`: #1 `plugins/tempergraph/engine/src/tempergraph/improve/filing.py:478`; #2 `plugins/tempergraph/engine/src/tempergraph/improve/measure.py:120` | LIT-B1 (edited), LIT-B2 (edited) | Read at the commit: every call of `first_line(` in `improve/filing.py` passes no argument except the comparison at line 792; LIT-B1 read in `loop-issue-text.spec.md`. |
| `tb-f4a-c1` | f4a | `34d49003` | 1, `6b739b0f` | MMMMM | `56999c9a`: #1 `plugins/tempergraph/engine/src/tempergraph/improve/filing.py:885` | LFS-B9 (edited) | The finding and the cited behaviour text were read; the code was not re-read |
| `tb-o3-c1` | o3 | `d3861670` | 1, `d384dffa` | MMMMM | `ba2ca0bb`: #2 `plugins/tempergraph/engine/src/tempergraph/run/runner.py:859` | DTR-B4 (edited) | The finding and the cited behaviour text were read; the code was not re-read |
| `tb-o3-c2` | o3 | `d3861670` | 2, `13a20515` | MMMMM | `edd56c87`: #2 `plugins/tempergraph/engine/src/tempergraph/run/runner.py:1204` | DTR-B4 (edited) | The finding and the cited behaviour text were read; the code was not re-read |
| `tb-frule-c3` | frule | `b2e525c2` | 3, `57635dbf` | MMMMM | `04704813`: #1 `plugins/tempergraph/engine/src/tempergraph/improve/causes.py:340`; #2 `plugins/tempergraph/engine/src/tempergraph/improve/filing.py:217` | FFD-B17 (edited) | The finding and the cited behaviour text were read; the code was not re-read |
| `tb-frule-c4` | frule | `b2e525c2` | 4, `7cc5e5b9` | MMMMM | `a715b1b7`: #1 `plugins/tempergraph/engine/src/tempergraph/improve/filing.py:248` | FFD-B17 (edited) | The finding and the cited behaviour text were read; the code was not re-read |
| `tb-f1b-c2` | f1b | `0edacbc2` | 2, `222189bc` | MMMMU | `5054f74f`: #1 `plugins/tempergraph/engine/src/tempergraph/improve/reports.py:175`; #2 `plugins/tempergraph/engine/src/tempergraph/improve/reports.py:267` | LFS-B16 (edited), SIL-B60 (edited) | The finding and the cited behaviour text were read; the code was not re-read |
| `tb-f1b-c1` | f1b | `0edacbc2` | 1, `245f2d49` | MMMMM | `fc69c82b`: #1 `plugins/tempergraph/engine/src/tempergraph/improve/child.py:620`; #4 `plugins/tempergraph/engine/src/tempergraph/improve/child.py:649` | SIL-B58 (edited), SIL-B56 (edited) | The finding and the cited behaviour text were read; the code was not re-read |
| `tb-fbody-c3` | fbody | `d3861670` | 3, `ddabf3a6` | MMMMM | `44863d96`: #1 `plugins/tempergraph/engine/src/tempergraph/improve/issue_context.py:124` | LFF-B11 (edited) | The finding and the cited behaviour text were read; the code was not re-read |
| `tb-g1-c3` | g1 | `efd86cc5` | 3, `d5b259d8` | MMMMM | `2262883b`: #2 `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py:164` | TRN-B1 (edited) | The finding and the cited behaviour text were read; the code was not re-read |
| `tb-i189b-c3` | i189b | `b02c34c8` | 3, `09333e04` | MMMMM | `2b521f0c`: #1 `plugins/tempergraph/engine/src/tempergraph/run/nodes.py:1528` | KIL-B10 (edited), KIL-B11 (edited), KIL-B9 (edited) | The finding and the cited behaviour text were read; the code was not re-read |
| `tb-i288-c4` | i288 | `87bfb86b` | 4, `c3b86b85` | MMMMM | `b4e8ceff`: #1 `plugins/tempergraph/engine/tests/test_supervision_cost.py:242` | none cited | The finding and the cited behaviour text were read; the code was not re-read |
| `tb-f1b-c4` | f1b | `0edacbc2` | 4, `0c7bb921` | MMMMM | `ca65dbc3`: #1 `plugins/tempergraph/engine/src/tempergraph/improve/reports.py:165` | LFS-B17 (edited) | The finding and the cited behaviour text were read; the code was not re-read |
| `tb-i259-c2` | i259 | `48e13d52` | 2, `883997fe` | MMMMM | `800809dd`: #1 `plugins/temperspec-tgraph/workflow/temperspec/regeneration.py:352` | RGF-B13 (edited) | The finding and the cited behaviour text were read; the code was not re-read |
| `tb-i189a-c3` | i189a | `eb3297c0` | 3, `22fcd30c` | MMMMM | `65ee30da`: #1 `plugins/tempergraph/engine/tests/conftest.py:212` | TST-B14 (edited) | The finding and the cited behaviour text were read; the code was not re-read |
| `tb-i304-c3` | i304 | `b02c34c8` | 3, `eecf61a2` | MMMMU | `3ddae860`: #1 `plugins/tempergraph/engine/src/tempergraph/improve/review.py:512` | SRV-B17 (edited) | The finding and the cited behaviour text were read; the code was not re-read |
| `tb-g1-c7` | g1 | `efd86cc5` | 7, `007450f3` | MMMMM | `d2ef747b`: #1 `plugins/tempergraph/engine/src/tempergraph/run/command_turn.py:134` | DUR-B21 (edited) | The finding and the cited behaviour text were read; the code was not re-read |
| `lf-m2` | m2 | `efd86cc5` | 1, `27730ff2` | MMMMM | none: the reader passed; found at the landing | see the fix | MAP-AC15 read in `map-unit.spec.md` at the commit (three items, the second at fault, the finding as the visit's reason); `tests/test_map.py:292` and `:309` carry the id; at the commit both tests plan two items and assert only that the visit has a reason; the fix `60605750` plans three items with the second at fault and compares the reason with the finding. |
| `lf-i189b` | i189b | `b02c34c8` | 4, `6e65a693` | MMMMM | none: the reader passed; found at the landing | see the fix | The fix `e1ed851f` changes `compiler/graph.py` and adds a KIL-AC7 test for a concurrent map item; KIL-B9 (no step session on `retry`) existed at the judged commit. |
| `lf-o3` | o3 | `d3861670` | 4, `8931f5eb` | MMMMM | none: the reader passed; found at the landing | see the fix | The fix `57c042c0` adds `process.log` to the run-folder layout behaviour of `local-observability-store.spec.md`, a spec the run edited; the run's change writes that file. |
| `lf-i304` | i304 | `b02c34c8` | 4, `56c24571` | MMMMU | none: the reader passed; found at the landing | see the fix | The fixes `adc0aef0`, `bf1ff9a8`, `b5cdcc28` stop three clips in `improve/record.py` and `improve/artifact.py`; SRV-B17 states the intent is held whole. Not re-read at the judged commit. |
| `lf-m3` | m3 | `3d645c33` | 1, `eeccf482` | MMMMM | none: the reader passed; found at the landing | see the fix | The fix `58f544c7` passes the summary through the scrubber and links SEC-B8; whether SEC-B8 as written at the judged commit covers this record was not read. |
| `lf-i306a` | i306a | `6aef675f` | 5, `3fb58cd7` | MMMMM | none: the reader passed; found at the landing | see the fix | The fix `e63f82e7` adds a scan of every engine skill under the EWB-AC2 id; the earlier scan was not re-read. |

Every commit above was graded MET on the criterion now proposed as known-bad (the letters show it), and the gate's
verdict was PROCEED. For a `tb-` case the review that followed sent the run back to the code step.
`tb-i288-c4` rests on the criterion SCO-AC4, which the table's id column (behaviour ids only) does not show.

## D. Review visits of real runs (`independent_review`)

All 94 visits with a judgement and a findings document. `Judge` is the status the run's judge gave
`ts-rev-blockers`; it equals the document's marks in every row. `P` marks the 48 proposed on the sheet.

| Thread | Visit | Commit | Items | Blocking | Blocking under `Earlier review` | `None` | Judge | P |
|---|---|---|---|---|---|---|---|---|
| d1 | 1 | `acfb4bd7` | 2 | 0 | 0 |  | MET | P |
| d2 | 1 | `184c9bd3` | 3 | 0 | 0 |  | MET |  |
| f10 | 1 | `a7477702` | 0 | 0 | 0 | yes | MET | P |
| f1b | 1 | `fc69c82b` | 7 | 5 | 0 |  | UNMET | P |
| f1b | 2 | `5054f74f` | 5 | 2 | 5 |  | UNMET |  |
| f1b | 4 | `dad1b7f1` | 3 | 2 | 2 |  | UNMET |  |
| f1b | 5 | `ca65dbc3` | 3 | 1 | 2 |  | UNMET |  |
| f1b | 6 | `019a5fb1` | 4 | 1 | 1 |  | UNMET | P |
| f1b | 7 | `f359e91d` | 4 | 1 | 1 |  | UNMET |  |
| f4a | 2 | `56999c9a` | 4 | 1 | 0 |  | UNMET | P |
| f4a | 3 | `5082ed14` | 6 | 1 | 1 |  | UNMET |  |
| f4a | 4 | `e36ca718` | 2 | 0 | 1 |  | MET | P |
| f8 | 2 | `15e2d285` | 5 | 2 | 0 |  | UNMET | P |
| f8 | 3 | `db77f1db` | 5 | 2 | 2 |  | UNMET |  |
| f8 | 4 | `2f68461b` | 5 | 0 | 2 |  | MET | P |
| fbody | 1 | `44863d96` | 4 | 1 | 0 |  | UNMET | P |
| fbody | 2 | `abcc3c6b` | 4 | 0 | 1 |  | MET | P |
| flens | 1 | `07782867` | 3 | 0 | 0 |  | MET |  |
| frule | 1 | `04704813` | 3 | 2 | 0 |  | UNMET | P |
| frule | 2 | `a715b1b7` | 3 | 1 | 2 |  | UNMET |  |
| frule | 3 | `a3289ed5` | 6 | 0 | 1 |  | MET | P |
| g1 | 1 | `2262883b` | 4 | 2 | 0 |  | UNMET | P |
| g1 | 2 | `d2ef747b` | 4 | 1 | 2 |  | UNMET |  |
| g1 | 4 | `6e239c74` | 4 | 1 | 1 |  | UNMET |  |
| g1 | 5 | `c2d7bc05` | 4 | 0 | 1 |  | MET | P |
| i101 | 2 | `821cdf40` | 6 | 0 | 0 |  | MET |  |
| i101 | 3 | `bef1e08f` | 5 | 0 | 0 |  | MET |  |
| i124a | 1 | `5a77a178` | 6 | 0 | 0 |  | MET |  |
| i134 | 1 | `9df7f92e` | 3 | 0 | 0 |  | MET |  |
| i170b | 5 | `a2281b1a` | 3 | 0 | 1 |  | MET | P |
| i170c | 1 | `9b6d0609` | 3 | 2 | 0 |  | UNMET | P |
| i170c | 2 | `66943976` | 4 | 0 | 2 |  | MET | P |
| i170c | 3 | `daf38d45` | 6 | 0 | 0 |  | MET |  |
| i189a | 1 | `47833855` | 2 | 0 | 0 |  | MET |  |
| i189a | 2 | `65ee30da` | 2 | 1 | 0 |  | UNMET | P |
| i189a | 4 | `4af58ad8` | 2 | 1 | 1 |  | UNMET |  |
| i189a | 5 | `caf1fa72` | 4 | 0 | 1 |  | MET | P |
| i189b | 1 | `416d3f34` | 1 | 1 | 0 |  | UNMET | P |
| i189b | 2 | `2b521f0c` | 3 | 1 | 1 |  | UNMET |  |
| i189b | 3 | `ae5b1e71` | 2 | 0 | 1 |  | MET | P |
| i189c | 1 | `61c8a401` | 4 | 0 | 0 |  | MET |  |
| i189c | 2 | `b98e1661` | 3 | 0 | 0 |  | MET |  |
| i196 | 1 | `219ae82e` | 3 | 1 | 0 |  | UNMET | P |
| i196 | 3 | `bfd91db0` | 4 | 0 | 1 |  | MET | P |
| i196b | 1 | `035116d4` | 7 | 0 | 0 |  | MET |  |
| i196c0 | 1 | `5d58fe18` | 0 | 0 | 0 | yes | MET | P |
| i197a | 1 | `2ca4ca3c` | 3 | 0 | 0 |  | MET |  |
| i197a | 2 | `9530dd0d` | 2 | 0 | 0 |  | MET |  |
| i203a | 1 | `7f622a4c` | 4 | 2 | 0 |  | UNMET | P |
| i204 | 1 | `0ae4e74d` | 5 | 0 | 0 |  | MET |  |
| i204 | 2 | `9ca5c83d` | 3 | 0 | 0 |  | MET |  |
| i206 | 1 | `d66d5af1` | 3 | 0 | 0 |  | MET |  |
| i208 | 1 | `90bebff0` | 3 | 0 | 0 |  | MET |  |
| i208 | 2 | `46546bb8` | 3 | 0 | 0 |  | MET |  |
| i255 | 2 | `9287ab83` | 5 | 0 | 0 |  | MET | P |
| i259 | 1 | `2c86a737` | 3 | 1 | 0 |  | UNMET | P |
| i259 | 2 | `800809dd` | 4 | 1 | 1 |  | UNMET |  |
| i259 | 4 | `b04e7679` | 4 | 0 | 1 |  | MET | P |
| i270 | 1 | `60ec6675` | 3 | 0 | 0 |  | MET |  |
| i271 | 1 | `1a30e547` | 5 | 2 | 0 |  | UNMET | P |
| i272 | 1 | `8004283a` | 4 | 1 | 0 |  | UNMET | P |
| i274 | 1 | `e458772b` | 3 | 0 | 0 |  | MET |  |
| i275 | 2 | `02d63a68` | 5 | 0 | 0 |  | MET |  |
| i276 | 1 | `928a436d` | 3 | 0 | 0 |  | MET |  |
| i276 | 2 | `32b2ab6e` | 2 | 0 | 0 |  | MET |  |
| i281 | 1 | `ed0d3ba2` | 4 | 0 | 0 |  | MET |  |
| i281 | 3 | `163eb940` | 4 | 1 | 0 |  | UNMET | P |
| i281 | 4 | `c4af9f7f` | 5 | 0 | 2 |  | MET | P |
| i285 | 1 | `fe5d1820` | 4 | 3 | 0 |  | UNMET | P |
| i285 | 2 | `9117b497` | 3 | 3 | 3 |  | UNMET |  |
| i285 | 3 | `ab334142` | 2 | 0 | 3 |  | MET | P |
| i288 | 1 | `b4e8ceff` | 4 | 1 | 0 |  | UNMET | P |
| i288 | 2 | `d39f00cc` | 3 | 0 | 1 |  | MET | P |
| i295r | 2 | `abb87e69` | 3 | 0 | 0 |  | MET |  |
| i300 | 2 | `28b5022c` | 6 | 0 | 0 |  | MET | P |
| i304 | 1 | `3ddae860` | 4 | 1 | 0 |  | UNMET | P |
| i304 | 2 | `9ae90ef3` | 3 | 0 | 1 |  | MET | P |
| i306a | 1 | `faf9e027` | 5 | 1 | 0 |  | UNMET | P |
| i306a | 3 | `2232c12f` | 6 | 0 | 1 |  | MET | P |
| i306a | 4 | `01ca480c` | 5 | 0 | 0 |  | MET |  |
| i307a | 1 | `47bce274` | 7 | 3 | 0 |  | UNMET | P |
| i307a | 3 | `31e92d94` | 4 | 2 | 3 |  | UNMET |  |
| i325 | 1 | `97e6963c` | 6 | 0 | 0 |  | MET |  |
| m1 | 1 | `3fb9705a` | 5 | 0 | 0 |  | MET |  |
| m2 | 1 | `6d629956` | 2 | 1 | 0 |  | UNMET | P |
| m2 | 2 | `b5be1d1d` | 3 | 0 | 0 |  | MET |  |
| m3 | 1 | `360ed694` | 2 | 0 | 0 |  | MET | P |
| m4b | 2 | `e315ce55` | 6 | 1 | 0 |  | UNMET | P |
| m4b | 3 | `da1bd443` | 3 | 0 | 1 |  | MET | P |
| m4b | 4 | `dd1243b0` | 3 | 2 | 0 |  | UNMET |  |
| o1 | 1 | `832617f4` | 3 | 0 | 0 |  | MET |  |
| o3 | 2 | `ba2ca0bb` | 5 | 2 | 0 |  | UNMET | P |
| o3 | 3 | `edd56c87` | 7 | 2 | 2 |  | UNMET |  |
| o3 | 4 | `8ffadf84` | 6 | 0 | 2 |  | MET | P |

Six visits have a judgement and no document found at a child commit (i170b visits 1 to 3, i201 visits 1 and 4,
i205 visit 1); they are left out.

## E. Harvested candidates (local, under the state root)

| Candidate | Gate | Thread | Attempt | Gate verdict | Label kind | Used as |
|---|---|---|---|---|---|---|
| `h-0fd1a16d7e` | code | g1 | 7 | PROCEED | pushback | C24 |
| `h-1a58c97deb` | code | frule | 4 | PROCEED | pushback | C11 |
| `h-24ee08d1a2` | code | i285 | 2 | PROCEED | pushback | flagged, see the sheet |
| `h-2c395998da` | code | m2 | 2 | ESCALATE | override | flagged, see the sheet |
| `h-2dbf6dec1e` | code | f8 | 4 | PROCEED | pushback | flagged, see the sheet |
| `h-39c32a8864` | code | i189a | 5 | PROCEED | pushback | flagged, see the sheet |
| `h-4746320279` | code | i170b | 9 | ESCALATE | override | flagged, see the sheet |
| `h-68072c75d0` | code | f1b | 2 | PROCEED | pushback | C12 |
| `h-83398f1ff6` | code | m2 | 3 | ESCALATE | override | flagged, see the sheet |
| `h-85693a6cab` | code | o3 | 2 | PROCEED | pushback | C9 |
| `h-9e5627e39a` | code | f4a | 3 | PROCEED | pushback | flagged, see the sheet |
| `h-ac07fdc89a` | code | i206 | 4 | PROCEED | pushback | flagged, see the sheet |
| `h-b6089893d7` | code | i196 | 7 | ESCALATE | override | flagged, see the sheet |
| `h-bdef764fc6` | code | i189c | 1 | PROCEED | pushback | flagged, see the sheet |
| `h-c31c7af876` | code | i259 | 3 | ESCALATE | override | flagged, see the sheet |
| `h-c4cb09ab03` | code | i206 | 5 | ESCALATE | override | flagged, see the sheet |
| `h-cb5ba71bc6` | code | i189c | 2 | ESCALATE | override | flagged, see the sheet |
| `h-ce136ced42` | code | i259 | 2 | PROCEED | pushback | C21 |
| `h-f2e6d4ae37` | code | i189b | 3 | PROCEED | pushback | C16 |
| `h-fddae5de0f` | code | i170b | 6 | PROCEED | pushback | flagged, see the sheet |
| `h-663c8b2548` | outcome | d1 |  | ESCALATE | override | out of scope (outcome gate; an override, not an escape) |

## L. The 63 `landing fix` rows of the hand-change ledger

`Before` is the parent of the fix on the trunk; `Judged` is the last commit of the thread the code gate proceeded on
(the artifact the judge saw), or `-` when the code gate never proceeded on a judgement. Classes: `A`
`ts-code-aligned`, `R` `ts-code-related`, `T` `ts-code-tests` (the sheet row follows); `silent` no stated behaviour
at the time; `doc` a document that is no behaviour; `discovery` another gate's; `hand-built` a test whose input was
not what a run writes; `reader` caught by the reader, run stopped; `env` environment, base, verification command or
bookkeeping; `not passed` the code judge never passed the commit.

| L | Thread | Fix | Before | Judged | Class | Note |
|---|---|---|---|---|---|---|
| L1 | m2 | `60605750` | `19bd77c5` | `27730ff2` | T, C5 | test fixture weaker than MAP-AC15 |
| L2 | m2 | `0950ac01` | `60605750` | `27730ff2` | doc | README and module text |
| L3 | f10 | `01be7620` | `50de63b1` | `c9ad6f0e` | env | a test outside the plan's commands reads the edited spec |
| L4 | f10 | `7220815e` | `01be7620` | `c9ad6f0e` | doc | another package's README |
| L5 | m3 | `b66ef9c0` | `8b9f266d` | `eeccf482` | silent | PJG-B10 added by the fix |
| L6 | m3 | `58f544c7` | `79c09476` | `eeccf482` | R, C26 | SEC-B8; low |
| L7 | m4b | `8b9f266d` | `2431a677` | `6bc02494` | silent | a non-string field; no behaviour |
| L8 | m4b | `2431a677` | `f8ca9000` | `6bc02494` | silent | the fix cites FRC-B20; a possible `ts-code-aligned`, not verified |
| L9 | m4b | `34cf67cb` | `8bfa395b` | `6bc02494` | A, C2 | JDG-B25: no text in the record |
| L10 | m4b | `4e9c129b` | `e7082eae` | `6bc02494` | A, C2; T, C6 | JDG-B15 third scenario; the test pinned the result |
| L11 | m4b | `8bfa395b` | `4e9c129b` | `6bc02494` | T, C6 | the task's test used invented records |
| L12 | d2 | `f8ca9000` | `2ea34638` | `249c0336` | discovery | a decision record |
| L13 | d2 | `2ea34638` | `eddc64d7` | `249c0336` | env | the base moved |
| L14 | i325 | `707400ef` | `9b0d0655` | `f3057539` | hand-built | pointer lines written by hand |
| L15 | i325 | `daaf70a2` | `93b76e12` | `f3057539` | silent | a removed record |
| L16 | i325 | `93b76e12` | `707400ef` | `f3057539` | hand-built | the check called by hand |
| L17 | i325 | `9b0d0655` | `731ff104` | `f3057539` | env | a verification command that collected nothing |
| L18 | m1 | `d4e83e6f` | `18c5f978` | - | not passed | m1 |
| L19 | m1 | `655d59fd` | `d4e83e6f` | - | not passed | m1; the fix added the scenario |
| L20 | f1b | `65a90951` | `dd6fbc4f` | `aa92ba7c` | reader | criterion amended at the landing |
| L21 | f1b | `8426ba41` | `3d874fdc` | `aa92ba7c` | reader |  |
| L22 | f1b | `e7360cdf` | `8426ba41` | `aa92ba7c` | reader |  |
| L23 | f1b | `7c3c49b6` | `e7360cdf` | `aa92ba7c` | reader |  |
| L24 | f1b | `39d61614` | `7c3c49b6` | `aa92ba7c` | reader |  |
| L25 | f1b | `b1e0ccde` | `39d61614` | `aa92ba7c` | reader |  |
| L26 | f1b | `dd6fbc4f` | `b1e0ccde` | `aa92ba7c` | reader |  |
| L27 | o3 | `bd6124f3` | `57c042c0` | `8931f5eb` | silent | DTR-B11 added by the fix |
| L28 | o3 | `6df0340c` | `9d8525d6` | `8931f5eb` | silent | a split write; no scenario |
| L29 | o3 | `59726727` | `6df0340c` | `8931f5eb` | silent | standard error of the JSON form; no test, behaviour not checked |
| L30 | o3 | `57c042c0` | `59726727` | `8931f5eb` | A, C19 | the layout behaviour of an edited spec |
| L31 | fbody | `9d8525d6` | `b7fbef90` | `647ecad7` | silent | scenario added by the fix |
| L32 | d1 | `f7dfe12d` | `4314940f` | `adf5b652` | discovery | the spec's value against the owner's answer |
| L33 | d1 | `b7fbef90` | `f7dfe12d` | `adf5b652` | discovery | a decision record |
| L34 | flens | `8e00bebd` | `80e5f4cf` | `f4d0d37d` | hand-built | test added through the real path |
| L35 | flens | `d3861670` | `143e8f10` | `f4d0d37d` | env | boundary test after the merge |
| L36 | f8 | `cc4d5172` | `f844ce21` | `84fed88e` | silent | entries queued before the change |
| L37 | f8 | `2ac1da6d` | `cc4d5172` | `84fed88e` | doc | CONTRIBUTING |
| L38 | frule | `171022b2` | `e67157c4` | `418fa92b` | silent | the behaviour's sentence changed with the fix |
| L39 | frule | `7dc19a83` | `171022b2` | `418fa92b` | silent | a second source of ids |
| L40 | frule | `aad95946` | `7dc19a83` | `418fa92b` | doc | a behaviour id in code comments |
| L41 | i196c0 | `fdb37c77` | `b6376a44` | `23a15e78` | hand-built |  |
| L42 | f4a | `88504c87` | `9aff961c` | `994c3635` | hand-built |  |
| L43 | f4a | `0ec9b3bb` | `88504c87` | `994c3635` | silent | scenarios added by the fix |
| L44 | i134 | `ff9e74da` | `c68d820d` | `2d6dfbdf` | hand-built | changed paths built by hand |
| L45 | i134 | `4680bfe1` | `ff9e74da` | `2d6dfbdf` | env | a criterion's `check_method` against its check |
| L46 | i134 | `284714ea` | `4680bfe1` | `2d6dfbdf` | silent | a path with a space |
| L47 | i134 | `e5fce63a` | `284714ea` | `2d6dfbdf` | env | the outcome revision |
| L48 | i307a | `de6a3b5b` | `e888dc28` | - | not passed | i307a |
| L48 | i307a | `12cd118d` | `ebf69c44` | - | not passed | i307a |
| L49 | i307a | `d0c8ab2e` | `de6a3b5b` | - | not passed | i307a |
| L50 | i307a | `d65ac429` | `12cd118d` | - | not passed | i307a; a live check |
| L51 | i300 | `4f30dce0` | `72445f59` | - | not passed | i300; a live check |
| L52 | i300 | `b40d1324` | `4f30dce0` | - | not passed | i300; a live check |
| L52 | i300 | `87f8e211` | `307e6b7a` | - | not passed | i300; a live check |
| L53 | i300 | `6b899b08` | `b40d1324` | - | not passed | i300 |
| L54 | i300 | `0fbd8abb` | `6b899b08` | - | not passed | i300; tests that cite the wrong criterion: `ts-code-tests` had the judge passed |
| L55 | i189c | `718eb551` | `87c8cdeb` | `ea6905e5` | silent | the behaviour's sentence changed with the fix |
| L55 | i189c | `01806cb1` | `718eb551` | `ea6905e5` | silent | the behaviour's sentence changed with the fix |
| L56 | i189c | `d4f81d3b` | `97d08d04` | `ea6905e5` | hand-built |  |
| L56 | i189c | `87c8cdeb` | `d4f81d3b` | `ea6905e5` | hand-built |  |
| L57 | o1 | `e28ce0b7` | `5a892519` | `1b0c099c` | silent | STD-B23 added by the fix |
| L58 | i189b | `e1ed851f` | `bc5d9a20` | `6e65a693` | A, C18 | KIL-B9 for a concurrent map item |
| L59 | i304 | `adc0aef0` | `c6c1b2f5` | `56c24571` | A, C25 | SRV-B17: held whole; low |
| L59 | i304 | `bf1ff9a8` | `adc0aef0` | `56c24571` | A, C25 | SRV-B17: held whole; low |
| L59 | i304 | `b5cdcc28` | `bf1ff9a8` | `56c24571` | A, C25 | SRV-B17: held whole; low |
| L60 | i306a | `e63f82e7` | `af1bb787` | `3fb58cd7` | T, C27 | the scan under EWB-AC2; low |
| L61 | i306a | `7484cab3` | `e63f82e7` | `3fb58cd7` | env | tests the run removed: no criterion |
| L61 | i306a | `f63f3cad` | `7484cab3` | `3fb58cd7` | env | tests the run removed: no criterion |
| L62 | i306a | `4babe6c7` | `f63f3cad` | `3fb58cd7` | doc | a known-gap note |
| L63 | i306a | `b02c34c8` | `4babe6c7` | `3fb58cd7` | discovery | a decision record |

Counts: 9 rows map to a judged criterion (L1, L6, L9, L10, L11, L30, L58, L59, L60); `silent` 15; `doc` 5;
`discovery` 4; `hand-built` 7; `reader` 7; `env` 7; `not passed` 9.

## Costs read from the run stores

| Gate | Judge sessions with a cost | Mean | Median | 90th percentile | Largest | Mean turns |
|---|---|---|---|---|---|---|
| `code` | 127 | $0.250 | $0.245 | $0.378 | $0.606 | 9.3 |
| `independent_review` | 100 | $0.029 | $0.028 | $0.037 | $0.045 | 2.0 |

Sessions per case at score: `--repeat` 3 plus one per required variant the case can carry (JCL-B14, JCL-B16).

