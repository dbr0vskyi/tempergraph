# Hand-off: s3b

## Problem

With `run.outside_results` on, the declaration of an outside source and the program that answers are read from the workspace, the tree a step edits and commits, so a step can declare a source of its own and have its own gate accept the answer. The rule written here is that the source is the run's base commit's declaration and program: a run with no base commit asks no source, a program the base commit holds starts only unchanged, a program outside the repository starts only under a folder the operator names, and a workspace declaration that is not the base commit's is named in the check's entry. `outside-command-results.spec.md` has about 1 KB of room, so the rules are a new spec and the old one gets small edits.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/outside-source-origin.spec.md` (OSO-B1, OSO-AC1); OCR-B1 in `plugins/tempergraph/docs/specs/outside-command-results.spec.md` now takes the file from OSO-B1
- G2: `plugins/tempergraph/docs/specs/outside-source-origin.spec.md` (OSO-B4, OSO-B5, OSO-B6, OSO-B7, OSO-AC4 to OSO-AC7); in `plugins/tempergraph/docs/specs/outside-command-results.spec.md`, OCR-B1 lets the first word of a `command` be an absolute path, OCR-B5 starts only a source that OSO-B4 and OSO-B5 admit, and the second scenario of OCR-B8 names OSO-B5 in place of CHK-B11
- G3: `plugins/tempergraph/docs/specs/outside-source-origin.spec.md` (OSO-B2, OSO-AC2); OCR-B6 and OCR-AC3 lose the cases of a workspace outside git and a repository with no commit, which are now the case of OSO-B2, and OCR-B3 states the two entry fields of OSO-B2 and OSO-B3 as its one exception
- G4: `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B16: the words `no base commit` and `source program changed`, first in the list) and `plugins/tempergraph/docs/specs/outside-source-origin.spec.md` (OSO-B3, OSO-AC3: the field `declaration_differs`); OCR-B17 stays as it is, since the field is none of its four
- G5: no document of its own. The engine has no reader of a file at a commit to extract (`git show` occurs once, for the carry file, in `plugins/tempergraph/engine/src/tempergraph/durability/carry.py` line 271, and `git.py` holds none), so what the new read means to a person is OSO-B1 and OSO-B2. How a base commit reaches a check is already stated: CHK-B10 (`git.base`), CHK-B19 (no base commit: outside git or in place), CHK-B22 and WTR-B24, and `check-contract-and-command-runs.spec.md` is not edited (it has no room, and its Purpose pointer stays as it is)

## Uncertainties closed

- U1: Assumed: the key is `outside_program_folders` at scope `run`, a list of absolute folder paths with no `..` segment, default the empty list, set by the same layers as `outside_results` (OSO-B7); nothing in the catalog names a folder list (`plugins/tempergraph/engine/src/tempergraph/settings.py`, lines 190-249, where `outside_results` is line 210 and `_list`, line 256, is the nearest list shape). If wrong: the key's name, scope or value shape changes in OSO-B7, OSO-AC7, the catalog and its fixtures; no repository sets it yet, and an operator-only scope would also change the layering of RST-B22.
- U2: Assumed: a word of the declared `command` that, read as a path relative to the workspace, names a file the base commit holds is a program of the repository, and every such file must hold the base commit's bytes (OSO-B4); a command that begins with an absolute path, or names no such file, must begin with an absolute path under an operator-named folder, outside the workspace and the main checkout (OSO-B5). So `python3 fake.py` is a repository program and `make outside` is refused. No file states the test: `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 318-344) picks no program word and compares no bytes. If wrong: the WHEN clauses of OSO-B4 and OSO-B5 and their scenarios change, and so may the fixtures that declare `python3 fake.py`.
- U3: Assumed: "base declaration differs" is a field of the `check` entry, `declaration_differs` `true` (OSO-B3), and not a word of the closed list, because a source may still answer when it differs; the two reasons a source is not used, `no base commit` and `source program changed`, are words (OCR-B16, OSO-B2, OSO-B4). The part about `status --detail` is answered in a file: `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (lines 325-327) copies the check record's `commands` whole, so an entry's field shows there with no change to RDD-B25. If wrong: a word replaces the field in OSO-B3 and OCR-B16, or a second place shows it.
- U4: Assumed: a base commit that is empty or is no commit the repository holds (a shallow clone, a missing object) is a run with no base commit (OSO-B2), the nearest case in the specs being CHK-B19, which treats a base commit that cannot be checked out as no base to run at. A declaration file that the base commit lacks is no declaration (OSO-B1). If wrong: an unreadable base would need a word of its own in OCR-B16 or a quiet fall to the machine, one more behaviour and one more word.

## Changed documents

- `plugins/tempergraph/docs/specs/outside-source-origin.spec.md`: new (OSO-B1 to OSO-B7, OSO-AC1 to OSO-AC7); under 14 KB
- `plugins/tempergraph/docs/specs/outside-command-results.spec.md`: OCR-B1 (the file is the one OSO-B1 names; an absolute first word of `command`), OCR-B3 (the exception), OCR-B5 (a source that is admitted), OCR-B6 (the outside-git and no-commit case and its scenario leave), OCR-B8 (second scenario), OCR-B16 (two words and their place), OCR-AC1, OCR-AC3; one `Depends on` row and one `Does not own` row added; the mention of CHK-B11 leaves the `check-contract-and-command-runs.spec.md` row, since no behaviour of the spec links it any more; between 29,500 and 29,750 bytes, no behaviour sentence over 500 characters
- `plugins/tempergraph/docs/specs/README.md`: the one line for the new spec, which the index test requires
- `docs/tasks/s3b.handoff.md`: new

## Decisions

- The triage note lists no owner decision (`Owner decisions: None`): no answer was needed and no default was taken.
- No decision record. The accepted record `a-command-result-from-an-outside-source-must-be-tied-to-the-tree.adr.md` decides the tie of an answer and not where a declaration is read (triage A2), so its body stays and no pointer line is added; the reason of the new rule is the first sentence of the Purpose of `outside-source-origin.spec.md`, where criterion 7 asks for it, and not inside a behaviour (the spec rule).
- The new rules are a new spec named for the capability, because `outside-command-results.spec.md` stood at about 29,450 bytes of its 30,720.
- The source's command is admitted by the base commit's declaration and the checks of OSO-B4 and OSO-B5 alone, so a narrow allow list no longer refuses a declared source (OSO-B6); this follows criterion 2 ("never by a bare interpreter prefix", "never through a `commands` entry the workspace holds") and the task's proposed resolver of its own.
- Order of the closed list: `no base commit`, `source program changed`, then `not asked`. A script that is edited and left uncommitted is therefore `source program changed`, as criterion 2 says for a step that edits the script, and not `not asked`.

## Architectural behaviours

- EWB-B2: met. The key `outside_program_folders`, the field `declaration_differs` and the words `no base commit` and `source program changed` occur in no package under `plugins` (searched), and the new spec names no workflow.
- EWB-B6: met. The need, a source's trust root, is stated as a mechanism without a workflow; the package-side readers of the same file stay out of scope.

## Inferred behaviours

- OSO-B2, the condition that the workspace's file declares a source for the command: criterion 5 says the record says why; limiting it to commands that have a declaration keeps OCR-B3 true for a repository that declares none. The workspace's entry then only names the source in the record and decides nothing.
- OSO-B2, "names no commit that the repository holds": CHK-B19 (a base commit that cannot be checked out is no base) and `plugins/tempergraph/engine/src/tempergraph/git.py` (lines 244-252, `readable_commit`: an empty or unknown id and any git failure give False); the task names an empty base only.
- OSO-B3, the comparison of the entry OCR-B1 selects for the command, not of the whole file: criterion 1 says "the workspace's declaration" and OCR-B1 defines a declaration as that entry.
- OSO-B4, a word that names a file of the base commit: triage A3 and `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 36-39 and 334-335, where a word that starts with `/` or holds `..` is refused today); the task's "program" has to be found among the words of a command such as `python3 fake.py`.
- OSO-B5, "outside the workspace and the main checkout, symbolic links followed", and the rule that a command that begins with an absolute path is always held to it: the quality bar; the same technique as the `cd` folder check in `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 322-328). Without it an operator folder that is a parent of the run's worktree would admit a step's own file.
- OSO-B6, that the allow list also does not refuse a declared source: the task's proposed design (no allow-list prefix match, no `@repository`); today the source's command goes through the allow list (`plugins/tempergraph/engine/src/tempergraph/run/checks.py`, lines 210-211 and 333).
- OSO-B7, the value shape (absolute folders, no `..`): `plugins/tempergraph/engine/src/tempergraph/settings.py` (lines 170-176, `_root`, a path setting that must be absolute) and the `cd` rule above.
- OCR-B6, the removal of the outside-git and no-commit case: it is OSO-B2 now (criterion 5 names a run outside git and an in-place run as `no base commit` cases).

## Open questions

- Should a source program's integrity cover more than the files its command names? A script can import modules and read files beside it, and a module that a step adds next to the script (one named like a standard-library module, for example) is found by the interpreter before the standard library, so a step could still decide what the declared script does; and a bare program such as `make outside` counts as a repository program when the base commit holds a file named `outside`, though the program reads other files. OSO-B4 compares only the files the command names, as criterion 2 says. Options: a) the files the command names (as written); b) also every file of the script's folder; c) allow no program of the repository as a source, only programs under an operator folder (OSO-B5). Until answered: a.

## Left to the plan

- U5 (Detail): the bound of the read of the declaration and of each program file at the base commit, what a read over the bound counts as, and the timeout of the git read (`git_bytes` has a fixed 120 s and no size bound, `plugins/tempergraph/engine/src/tempergraph/git.py` lines 48-56).
- A git read at a base commit the repository holds that fails for a reason other than the file's absence (a timeout, a corrupt object): OSO-B2 states only a base commit that is empty or not held; the plan picks the safe reading (no source) and what the entry says.
- What "the same bytes" means for a file git converts (line endings, `core.autocrlf`, `.gitattributes`), for the executable bit, for a symbolic link and for a folder named by a word; OSO-B4 says "file", so a symbolic link or a folder that no word reads as a file falls to OSO-B5.
- The entry check: `_plain` (`plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 36-39) refuses a word that starts with `/`; only the first word of a `command` is relaxed, `..` and shell metacharacters stay refused, and `prefix` stays as it is. The source's words are used as declared, with none added.
- The base commit's declaration is read once for a check context and the workspace's entry once for each open call; the reuse lookup (`plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 314-316) must take its `outside` flag from the base's declaration, and `outside_source` should take the text it is given so that a caller cannot pass the wrong tree.
- The program check comes before the cleanliness check, so that an uncommitted edit of the script reads `source program changed` (order of OCR-B16); `outside.ask` may keep its own `not asked` for a git error, which no spec text now states.
- Where the mark is carried: OSO-B3 names the `check` entry only. `command_entries` gates the outside fields on `source` (`plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 1130-1136), so `declaration_differs` needs a gate of its own; whether the run and its stored row hold it is the plan's. A run answered from a stored run carries no mark (OCR-B4).
- The new setting reaches the check worker as `outside_results` does (`plugins/tempergraph/engine/src/tempergraph/run/check_worker.py` lines 61 and 100, `nodes.py` line 2173, `runner.py` line 359); a list must survive the worker's JSON round trip, and `--set` takes a JSON list (`parse_value`).
- Tests: every fixture that builds a `CheckContext` with the default `GitFacts()` has no base commit and must give `git=GitFacts(base=...)` the id of the commit that holds the declaration (`plugins/tempergraph/engine/tests/test_outside_calls.py` lines 96-102 and the files that share it); each such change is listed in the report as "the fixture now commits the declaration at the base". Two assertions are not fixtures: `test_outside_fallback.py` (lines 155-168) expects `not asked` in a folder outside git and in a repository with no commit, which is `no base commit` under OSO-B2 (a changed expectation, to be named in the report), and `test_outside_answer.py` (lines 295-306) calls `outside.ask` directly and may stay. The local `WORDS` sets in three test files are only used for membership, so the two new words break none of them.
- `python3 fake.py` in the shared fixture stays valid (the word `fake.py` names a file of the base commit); `make outside` in `test_outside_declaration.py` and `test_outside_fields.py` names none and reads `unavailable`, which those tests do not start.
- The documents the new specs make false: `plugins/tempergraph/docs/guides/running-workflows.guide.md` (line 103: the declaration is read from the workspace's file; no word on the program check, the folders setting or the new words; `test_outside_neutral.py` reads the paragraphs that hold `outside_sources`), the change note of the slice in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json` (extend its text; the tests select it by proof ids and pin no id), and `docs/plans/s3.plan.md` as a record.
- The wording of SEC-B7 (`plugins/tempergraph/docs/specs/security.spec.md`, line 43) says the workflow command runner starts "allow-listed commands" and CHK-B11 says a check resolves a command through one public function; a source's command is started at the same site but admitted by OSO-B6. The triage names SEC-B7 as unchanged and no new launch site exists, so neither is edited; if the owner reads SEC-B7 as "the check's allow list only", that is a conflict to ask.
- The package-side readers of the same file (the same defect class, out of scope): the report lists them again as the follow-up request.

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 210-211, 298-350, 415-426, 793-829, 1111-1143): `resolve` is the allow-list resolver that `ask` receives; `_run_here` reads the declaration for the lookup and for the ask and builds the marks; `_stored` returns a stored answer only when a source is declared; `command_entries` writes the outside fields
- `plugins/tempergraph/engine/src/tempergraph/run/outside.py` (lines 31-32, 132-189): the closed list `WORDS` and `ask`, which resolves the source's command through the injected resolver and reads `HEAD` and the cleanliness of the workspace
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 36-39, 111-154, 179-236, 318-344): `_plain`, the declaration reader, the run's fields and `resolve_command` (allow-list prefix match, `@repository`)
- `plugins/tempergraph/engine/src/tempergraph/git.py` (lines 35-56, 239-275, 320-366): the git readers; none reads a file at a commit
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1431-1432, 1668, 2146, 2173, 2683), `check_worker.py` (lines 61, 75, 100, 109-110) and `runner.py` (lines 347-363): where `GitFacts.base` comes from the workspace record's `base_commit` (empty for an in-place run and a run outside git) and how a run setting reaches the worker
- `plugins/tempergraph/engine/src/tempergraph/run/recorded.py` (lines 67-70): `answered_by_source` reads `source` and `outside_result` `answered`; the new words do not change it
- `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (lines 319-327): the detail copies the check record's `commands` whole
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py`: the reading session's finding G5 names a reader of a file at the base there (`_base_object`, lines 1925-1931); discovery did not open it, and it is out of scope

## Reading list

- `plugins/tempergraph/docs/specs/outside-source-origin.spec.md` (OSO-B1 to OSO-B7, OSO-AC1 to OSO-AC7): the behaviours the plan implements and the criteria the new tests carry
- `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B1, OCR-B3, OCR-B5, OCR-B6, OCR-B8, OCR-B16, OCR-AC1, OCR-AC3): the edited behaviours, which the existing tests prove
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 47-71, 210-211, 298-350, 415-426, 793-829, 1111-1143): `GitFacts`, the call path, the stored-row lookup and the entries
- `plugins/tempergraph/engine/src/tempergraph/run/outside.py` (lines 31-32, 132-189): the closed list and the ask
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 36-39, 111-154, 179-236, 318-344): the entry check, the declaration reader and the resolver to keep out of the source's path
- `plugins/tempergraph/engine/src/tempergraph/git.py` (lines 35-56, 239-275, 320-366): the helpers a read of a file at a commit builds on
- `plugins/tempergraph/engine/src/tempergraph/settings.py` (lines 38-42, 111-122, 186-249, 256-284): the layers, the `bool` and list validators and the catalog where the new key joins `outside_results`
- `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py` (lines 55-115) and `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 347-363): how a run setting and `GitFacts` reach the check
- `plugins/tempergraph/engine/tests/test_outside_calls.py` (lines 19-118): the shared fixture whose context has no base commit
- `plugins/tempergraph/engine/tests/test_outside_fallback.py` (lines 155-168) and `plugins/tempergraph/engine/tests/test_outside_answer.py` (lines 295-306): the two cases of a workspace outside git and with no commit
- `plugins/tempergraph/engine/tests/test_outside_fields.py` (lines 37-66): the entry fields and the word set a new field and two new words extend
- `plugins/tempergraph/docs/guides/running-workflows.guide.md` (line 103): the paragraph on outside sources that the change makes false
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json` (the outside-sources entry): the change note to extend
- `plugins/tempergraph/docs/specs/security.spec.md` (SEC-B7, line 43): the launch-site wording the open reading of OSO-B6 touches
- `plugins/tempergraph/docs/adr/a-command-result-from-an-outside-source-must-be-tied-to-the-tree.adr.md` (Forces C1, C4, C6): the accepted record, whose body stays
