temperspec's plan gate and every other check that reads files of a commit start a number of commands that does not grow with the repository's spec files and decision records, and `ts-plan-scope` stops flagging a test row's stand-in (follow-up of pull request #584; related #189, #425)

Ready (2026-12-14), standard. PACKAGE (temperspec), `plugins/temperspec-tgraph`: it changes one workflow's own checks and specs and asks nothing of the engine. Where this request needs something the engine does not do, it stops and states the need in workflow-neutral terms.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-14, operator): where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run. Inside the run it is enough that the report says, by reading the base code, why each new test would fail there. The missing base run is not a blocker for any gate.

Known to bear on it, read before the plan:

- Package: `architectural-behaviours.spec.md` (ABH-B23, ABH-B25), `file-spec-index.spec.md` (FSI-B1 to FSI-B8), `discovery.spec.md` (decision-record criteria), `kept-marks.spec.md`, `traceability-matrix.spec.md`, `plan.spec.md`, `expand.spec.md`.
- Engine: `check-contract-and-command-runs.spec.md` (CHK-B10 to CHK-B13, CHK-B20) and `command-run-reuse.spec.md` (CRR-B1, CRR-B2, `leave_out`), with the decisions `a-stored-command-run-is-keyed-on-the-trees-content` and `a-result-at-the-base-commit-is-shared-by-the-units-of-a-thread`.
- Nothing names a spec, record or folder of a particular repository (`tests/test_package_neutrality.py`).

## Measured

Base: trunk `1a0ff5c3f`. Paths under `plugins/temperspec-tgraph/`. Three finished threads (A, B, C), `check` records of unit `plan`:

| Thread | Plan check attempt | Commands in the record | Seconds | Result |
|---|---|---|---|---|
| A | 2 | 4,678 | 899 | FAIL |
| B | 2 | 1,692 | 168 | FAIL |
| B | 3 | 1,691 | 372 | PASS |
| C | 1 | 4,865 | 1,086 | FAIL |
| C | 2 | 3,577, 81 not started | 1,805 | MAYBE; the gate's limit of 1,800 s was reached and the run paused as environmental |

- Cause: `_architecture` (`workflow/temperspec/checks.py`, near line 2174) calls `_accepted_records` (near line 1114, called near line 2192) once for each spec that owns a file of the plan's rows and names at least one decision record. Each call lists the base commit's tree (`git ls-tree`, near line 1127) and reads every `*.adr.md` of that commit with its own `git show <base>:<path>` through `_at_ref` (near line 3158) to learn which records another record replaces. The base holds 184 records: 1 listing plus 183 to 192 reads for each such spec. Commands = S x about 186, S the owner specs naming a record: 25 in A and C, 9 in B.
- What decides S: the index (`fileindex.py`) makes a spec an owner of a file through a plan row's ids and through every test that reads the file and carries the spec's ids. A plan on engine files many tests read has dozens of owners; plans on files no such spec reaches make none. The `Kind: architecture` marking only shapes the evidence text. Attempts differ because their rows, and so the owners, differ.
- Nothing is reused: `_at_ref` and `_git_lines` call `ctx.run` without `reuse=True`, so the same 184 reads start again within a check and in the next attempt. With `reuse=True` the key holds the tree's content (CRR-B1), so a change to the plan file alone changes every key.
- Cost: the processes took 22 s of A's 899 s; the other 0.1 to 0.5 s per command is outside the process and varies with load.
- Same pattern elsewhere: `_decisions` (near line 1245, discovery) calls `_accepted_records` when the run changes a record; `_kept_marks` (near line 1904) reads the plan at each commit of the run; `_traced` (near lines 3232, 3270) and `_fresh` (near line 3214) read one or two files per changed spec or test. Other checks of A, B, C held at most 30 `git show`.
- The check context offers `read_text` (workspace only), `git` facts (paths, no content), `run` and `resolve`; no read of many files at a commit. Declared git prefixes: `git status`, `git diff`, `git log`, `git show`; `git show a:p1 a:p2` prints blobs with no separator, but one `git diff` from the empty tree to the base, limited to a pathspec, prints each file under its own header. The package can meet the need; the engine needs nothing.
- `ts-plan-scope`: `SCOPE_CUT` (`workflow/temperspec/specfmt.py`, near line 42) matches `stub`, `stubbed`, `for now`, `placeholder`, `mock(ed) out`, `TODO` and others in the `Change` text of a row of any kind; `scope_cuts` (near line 951) feeds `ts-plan-scope` and `ts-exp-scope`. In C, test rows 1.1, 1.2, 1.4, 1.5 were flagged for "stub" and "stubbed" where a test replaces a model call with a fixed result. `plan.spec.md` and `expand.spec.md` give the words only as examples.

## Acceptance criteria

1. A fixture repository with at least 300 spec files, 150 decision records and a plan whose rows name files owned by at least 20 specs that each name a record: the plan check's record holds at most `10 + F` commands, F the number of distinct files the plan's rows name, whatever the number of owner specs or records. A test asserts the record's `command_count` against that formula, also on a fixture of twice the size. Verdicts, findings and evidence text are byte for byte what the base gives for the fixture (expected text recorded from the base). Must fail: reading the records once for each owner spec.
2. In a second attempt of the same gate in which only the plan file changed, no command starts for a file whose content at the commit did not change; the check's record lists what was asked, each entry `reused`, and the `commands` list stays truthful (fewer entries because fewer commands were asked, none hidden). Must fail: a second attempt that starts the reads again.
3. Every other check of the package that reads files of a commit, the decision-record criteria of the discovery and outcome checks, `_kept_marks`, `_traced`, `_fresh` included, starts a number of commands that does not depend on the records or specs of the repository the run did not change. Proof: a fixture run that changes one record in a repository of 150 records: the discovery check's record holds at most `10 + C` commands, C the changed files, with the base's verdicts and evidence. Must fail: a path that reads every record of the base.
4. `ts-plan-scope` and `ts-exp-scope` do not flag the words of the scope list in a row of kind `test` that describes a stand-in inside a test (a model call replaced with a fixed result); a row of kind `code`, `spec` or `docs`, and a requirement, that says the work itself is stubbed, skipped or left for later is still flagged. Fixtures both ways, each failing on a version that ignores the row kind.
5. Every verdict of every check is as on the base, proven by the existing tests unchanged. Existing tests that change: only a test that pins the number or the list of commands a check starts, each named in the report with its reason.

Specs stay within their 30,720-byte budgets (`wc -c`); `architectural-behaviours.spec.md` is 26,734 bytes. Generated files (stamps, `authoring.json`, the diagram, the outcome revision) are renewed by regeneration or at merge. One change note, a human `line` of at most 25 words and a `group` in use in `changes/0.9.0.json` (`Plans`). No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_plan_architecture.py tests/test_file_spec_index.py tests/test_decision_accepted.py tests/test_decision_pairs.py tests/test_kept_marks.py tests/test_temperspec.py tests/test_package_neutrality.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

- Read the base commit's decision records once per check (the base cannot change in a run) from one `git diff` from the empty tree to the base limited to `*.adr.md`, and let `_accepted_records` use that copy; no `ls-tree` and no read per record.
- Criterion 2: `reuse=True` with `leave_out=[<the plan file>]`, or a run at the base (CHK-B20).
- Criterion 4: pass the row's kind to the scope rule.

## Out of scope

- The engine, the index's owner rules, the judged criteria, the gate's time limit.

Likely files: `workflow/temperspec/checks.py` (`_accepted_records`, `_architecture`, `_at_ref`, `_git_lines`, `_scope`), `workflow/temperspec/specfmt.py` (`scope_cuts`), `docs/specs/architectural-behaviours.spec.md`, `plan.spec.md`, `expand.spec.md`, `discovery.spec.md`, tests, one change note.

Must not run beside a request that edits the package's `workflow/temperspec/checks.py`, `__init__.py` or `outcome.json`.
