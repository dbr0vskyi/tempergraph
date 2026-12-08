---
task: rn2
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/version-releases.spec.md, plugins/tempergraph/docs/specs/site-build.spec.md, plugins/tempergraph/docs/specs/release-content.spec.md, plugins/tempergraph/docs/specs/version-metadata.spec.md]
---

# Plan: finish the release notes (refusal, readable build failure, notes in 0.12.0, true texts)

## 0. Hand-off

- Triage note: `plugins/tempergraph/docs/tasks/rn2.triage.md`; hand-off: `plugins/tempergraph/docs/tasks/rn2.handoff.md`.
- Specs read: `plugins/tempergraph/docs/specs/version-releases.spec.md`, `plugins/tempergraph/docs/specs/site-build.spec.md`, `plugins/tempergraph/docs/specs/release-content.spec.md`, `plugins/tempergraph/docs/specs/version-metadata.spec.md` (VER-B30, VER-B32 and the rise test, read through `plugins/tempergraph/engine/tests/test_version_places.py`).
- Extra files opened, beyond the hand-off's reading list: `tempergraph.commands.json` and `tempergraph.regenerations.json` (the declared commands; which files are regeneration outputs), `plugins/tempergraph/engine/tests/test_release_content.py` (lines 1-62, 284-297: the existing test that runs the repository check on the engine notes of the current version), `plugins/temperspec-tgraph/tests/conftest.py` and `plugins/tempergraph/engine/tests/conftest.py` (lines 286-294: how a package's own test runs), `plugins/tempergraph/engine/src/tempergraph/package/changelog.py` (lines 20-90: the entry check), `plugins/tempergraph/engine/src/tempergraph/data/release.json`, and `.github/check-versions.py` lines 51-68 and 119-161 (the limits and the code-span rule). A search for `0.13.0` found it only in the four version places, `0.13.0.json` and the three package stamps; a search for `E0.12.0-3` found it in no file of this worktree.
- Why this design: the owner chose to follow criterion 2 (G1: b), so the command marks the body it writes (VRL-B24) and refuses any other body unless `--replace-hand-written` is given (VRL-B23); the tag job's bodies stay as they are because the rn1 tests pin them byte for byte (criterion 1). The site build already guards the notes branch (`site/build.py` lines 315-325), so its remaining crash paths are the written-content branch (lines 153-181, 328-333, 245-262); the fix keeps the post of a version with a problem rendered from its well-formed parts, as the notes branch does, because the rn1 tests assert it (`site/tests/test_release_posts.py` lines 262-275). The notes of the branch move into the unreleased 0.12.0 and every version place goes back to 0.12.0.

Decisions the rows follow (the hand-off's "Left to the plan", each settled):

- U3 (first use and message): a body with no mark is refused until the person adds the option once; that is what criterion 2 asks for the three bodies of 2026-12-06. The refusal exits with status 1 (the status of the failures of VRL-B21), is decided right after the release is read and before the notes are read, prints the tag, that the body was not made by this command or was changed after it made it, that nothing was changed, and the option's name. Covered by R2.
- The mark and its digest (VRL-B24; the hand-off's question on line endings): the last line of the body is `<!-- rewrite-release sha256:<64 hex digits> -->`; the digest is the SHA-256 of the lines before it, each ending in `\n`, after `\r\n` is read as `\n`, so a host that changes line endings does not make a marked body look edited; trailing blank lines after the mark are ignored when the mark is looked for. The mark and its check live in `.github/rewrite-release.py`, never in `body` of `.github/release-versions.py`, which the tag job also calls. Covered by R2, R3, R4.
- The read of the release: the command reads `body` from the JSON of `release view` it already calls; a failure of that call keeps its present report and status (no criterion asks to change it). Covered by R2.
- U4 (the engine suite without a 0.13.0 file): `0.12.0` over `0.11.1` with entries of kind `added` satisfies the rise test (VER-B32, `test_version_places.py` lines 111-131), and the four places of VER-B30 all become 0.12.0. The branch's five entries join `0.12.0.json` as `E0.12.0-4` to `E0.12.0-8`, in order, with their other fields unchanged: trunk's `E0.12.0-3` takes the id between them when trunk is merged, and nothing in the engine's tests needs ids without a gap. They carry no `proof` list now and need none (`changelog.py` lines 45-69).
- E0.12.0-3 is not in this worktree. The code step reads trunk's file with the read-only command `git show origin/main:plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` and writes `E0.12.0-3` into this branch's `0.12.0.json` exactly as trunk has it, adding its `line` and `group`; the merge with trunk then adds no difference to that entry but its two fields. If `origin/main` cannot be read, the code report says so and the row stays unmarked.
- U5 (what "short line and group" and "nothing more" mean): each entry gets a `line` of at most 25 words and 200 characters and a `group`; every code span of a line occurs in the `subject`, `note` or `migrate` strings of its own entry, and every code span of the summary, a highlight, a step, the title or the intro occurs in those strings of some entry (RLC-B5 to RLC-B9, RLC-B11). The engine's `release` needs a title of at most 12 words, an intro of at most 60, a summary of at most 80 words and at least one highlight, written from the notes' own texts and covering the entries of both files, with the rewrite note and the release text saying the refusal and `--replace-hand-written`. The plugin's `release` needs a summary and a highlight and no title or intro (RLC-B7). No step is needed: no entry is breaking or has a migrate action other than `none`.
- Entry shapes the consistency check does not report (an entry that is not an object, with no `id`, `kind` or `subject`, a `migrate` that is not an object): no requirement. Criterion 3 counts only what the check knows (U1 of the hand-off lists the faults), and SBD-B13 is about release content.
- The post of a version that has a problem: still rendered from its well-formed parts, in the written branch as in the notes branch (SBD-B13 fixes only the report, the status and no stack trace).
- The window between the command's read of a release and its edit, the empty, draft and other-plugin bodies, the exit status 2 of the command and the failure of the read of the release: no requirement; the hand-off says no behaviour closes or states them.
- Generated files: the stamps (`stamp.json`) of the three packages say engine 0.13.0 and `test_a_package_is_stamped_on_the_new_engine` in `test_version_places.py` compares them with the engine version, so that one test passes only after the regeneration the operator runs at merge writes the stamps again. No row edits a stamp, `authoring.json`, a diagram or a rules copy.

A person makes this change, which no row may (a file under `.claude/`): in `.claude/rules/site.md`, section "When the engine is released", first bullet, replace "the build fails while the date is missing" with a sentence that says that a version with no date in `site/blog/releases.json` is left out of the blog with no problem until its date is added (SBD-B12), and that the post goes live once the date is there. R9 names this edit.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | Every test that rn1 delivered for the release scripts, the site build, the release content check and the version places passes unchanged, except the one test of the rewrite command whose first run replaces a body a person wrote with the tag's name alone (VRL-B20 as reworded): its first run names `--replace-hand-written` | VRL-B15, VRL-B21, VRL-B22, SBD-B8, SBD-B12, RLC-B1, RLC-B9, VER-B30 |
| R2 | AC 2 | WHEN the rewrite command is run with the name of a tag whose release body is not a marked body (a body a person wrote, a marked body a person edited, a body the tag job made) and without `--replace-hand-written`, it changes no release, exits with status 1 and prints the tag, that the body was not made by the command or was changed after the command made it, and the option's name | VRL-B23, VRL-AC21 |
| R3 | AC 2 | WHEN the command is run with the name of a tag whose body is a marked body, or with `--replace-hand-written`, it changes the body of that release to the body the tag job would make (the dense body and one warning when the release content is not consistent) followed by the mark, and changes no other part of that release or any other release | VRL-B20, VRL-AC17, VRL-AC20 |
| R4 | AC 2 | The body the command writes ends with one HTML comment line that holds the digest of the lines before it, and a second run with the same name and no option leaves the release as the first run left it | VRL-B24, VRL-AC22 |
| R5 | AC 3 | For each fault that makes the release content in a version's change notes not consistent (the list of U1 in the hand-off, among them a step with no `text`, an upgrade item that is not an object, no summary, no highlight and a note with no line), the site build prints a problem that names the version and the fault, exits with status 1 and prints no stack trace | SBD-B13, SBD-AC12, SBD-B7, SBD-B9 |
| R6 | AC 3 | For each such fault in a written content file (a file that is not valid JSON or not an object, a step that is not an object or has no `text`, no summary, a part that has not its shape), the build prints a problem that names the version and the fault, exits with status 1 and prints no stack trace, and a consistent file gives no problem | SBD-B13, SBD-AC12, SBD-B9 |
| R7 | AC 4 | The changes of this branch are notes of the unreleased engine 0.12.0: its five entries are in `0.12.0.json` and `0.13.0.json` is gone, and the engine version is 0.12.0 in `constants.py`, `pyproject.toml`, `release.json` and the plugin manifest | VER-B30, VER-AC16, VER-B32, VER-AC18, VER-B21 |
| R8 | AC 4 | The notes of the engine 0.12.0 (E0.12.0-1 to E0.12.0-3 included) and of temperspec-tgraph 0.9.0 each hold a `line` and a `group` on every entry and a `release`, written from what the notes say and nothing more, so that the repository check finds no fault in either | RLC-B1, RLC-B5, RLC-B6, RLC-B7, RLC-B9, RLC-B11, RLC-AC1 |
| R9 | AC 5 | The `release-content` skill runs the repository check only in a repository that holds `.github/check-versions.py` and, in one that holds none, ends by saying that the check cannot run there and that the content has not been checked, never that it passed; the rule text of the site says that a missing release date skips the version (the edit a person makes, section 0) | RLC-B12, RLC-B13, RLC-AC12, RLC-AC13, SBD-B12, SBD-AC11 |

## 2. Phases

### Phase 1: The rewrite command refuses a body it did not make

Goal: the command, run with a tag whose body is not a marked body and without `--replace-hand-written`, changes nothing and exits 1 with the reason; run with the option or on a marked body it writes the body followed by its mark, and CONTRIBUTING.md says so.
Weight: medium

### Phase 2: The site build reports every fault of release content

Goal: a content file that the consistency check reports as inconsistent, in the notes or as a written file, makes the build print the problem and exit 1 with no stack trace, tested for each fault.
Weight: medium

### Phase 3: The branch's notes go into 0.12.0 with their release content

Goal: `0.13.0.json` is merged into `0.12.0.json` and removed, the four version places say 0.12.0, and the engine's 0.12.0 notes and temperspec-tgraph's 0.9.0 notes hold their lines, groups and release content.
Weight: medium

### Phase 4: The skill says what is true

Goal: the `release-content` skill runs the repository check only where its script exists and otherwise ends by saying that the check cannot run there and that the content has not been checked.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_release_content.py tests/test_release_content_parity.py tests/test_release_content_skill.py tests/test_release_rewrite.py tests/test_repository_releases.py tests/test_version_places.py -n 0`
- `python -m pytest site/tests -q`
- `cd plugins/temperspec-tgraph && python -m pytest -o addopts= tests/test_change_notes_content.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The expand step writes the proof table: AC 1 to AC 5, each with a test file of a `test` row and the command above that runs it. The rows it writes include: in Phase 1 `tests/test_release_rewrite.py` (the first test names the option; tests for the refusal of a hand-written body, of an edited marked body and of a tag job body, each with the stand-in host; the mark and the second run; the dense body with a warning); in Phase 2 `site/tests/test_release_posts.py` (a parametrized test of each fault in the notes and in a written file, and one that runs `build.main` with the stage `blog` and reads status 1 and the error stream); in Phase 3 a test in `plugins/tempergraph/engine/tests/test_version_places.py` that no changelog file is above the engine version and a new `plugins/temperspec-tgraph/tests/test_change_notes_content.py` that loads `.github/check-versions.py` and finds no fault in the package's notes of its manifest version; in Phase 4 `plugins/tempergraph/engine/tests/test_release_content_skill.py`.

## 4. Docs to update

- `CONTRIBUTING.md`: the paragraph on the release (line 218) says a person changes a published body only with `python .github/rewrite-release.py <tag>`; it must say that the command refuses a body it did not make or that was changed after it made it unless `--replace-hand-written` is given, and that the bodies the tag job makes are refused the same way.
- `plugins/tempergraph/skills/release-content/SKILL.md`: steps 6 to 8 run the check and say whether it passed; they must say that the check runs only where `.github/check-versions.py` exists and what the skill says where it does not.
