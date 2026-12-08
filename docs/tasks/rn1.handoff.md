# Hand-off: rn1

## Problem

A published release of the engine or of a workflow package holds each change note as one long paragraph, so a reader cannot see what changed or what to do when upgrading. The engine's written content file already gives the engine a readable release body and site post (VRL-B15, SBD-B8). The task moves that content into each version's change notes, next to a short line and a topic for every note, so that one source and one generator serve every plugin; it adds a check that holds the content before a version is raised, a skill that writes it, an explicit command that rewrites one release, and a rule that an undated version does not fail the site build.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/release-content.spec.md` (RLC-B1, RLC-B3, RLC-B4, RLC-B5; RLC-AC1, RLC-AC3 to RLC-AC5). `version-metadata.spec.md` stands at about 30.2 KB of its 30.72 KB and cannot take behaviours, so the fields and the check stand in a new spec beside it; VER gains one `Does not own` row.
- G2: `release-content.spec.md` (RLC-B1 the source in the notes of every plugin, RLC-B2 the engine's written file as a source where the notes hold none, RLC-B6 and RLC-B7 summary, highlights, title, intro) and `version-releases.spec.md` (VRL-B15 to VRL-B17, the body made from it); the site side is SBD-B8 and SBD-B10.
- G3: `release-content.spec.md` (RLC-B8, RLC-AC8). Consequence in `version-metadata.spec.md`: the third scenario of VER-B29 and VER-AC15 said a raised version with one entry passes, which the check no longer allows, so both say the plugin is not failed for lacking an entry.
- G4: `version-releases.spec.md` (VRL-B15 for any plugin, VRL-B18, VRL-B19; VRL-AC14 to VRL-AC16). The clause "for every other plugin, the dense form" is gone.
- G5: `site-build.spec.md` (SBD-B9 reports a missing title or intro, SBD-B10 takes title and intro from the same content as the summary; SBD-AC8, SBD-AC9).
- G6: `version-releases.spec.md` (VRL-B20 the rewrite command, VRL-B21 its refusals, VRL-B22 no job of CI edits or deletes a release; VRL-AC17 to VRL-AC19). VRL-B9 is kept as it is.
- G7: `site-build.spec.md` (SBD-B12, SBD-AC11).
- G8: the code's rules were extracted into the consistency definition in the Purpose of `release-content.spec.md`, VRL-B16 to VRL-B19, SBD-B8, SBD-B9 and SBD-B11; each is listed under Inferred behaviours with its lines.
- G9: `release-content.spec.md` (RLC-B10 to RLC-B12 the skill, RLC-B9 the deterministic test that a written line cites nothing the notes do not state; RLC-AC9 to RLC-AC12).

## Uncertainties closed

- U1: Answered: VRL-B9 and VRL-AC9 bind the runs of the tag job only, and `.github/release-versions.py` (lines 10-11, 221-228) has one write, `release create`. The rewrite command is a new behaviour beside VRL-B9 (VRL-B20 to VRL-B22); VRL-B9 is not reworded.
- U2: Owner: a. A line at most 25 words, a summary at most 80, a title at most 12, an intro at most 60; the limits bind a raised version only (RLC-B4 to RLC-B7), the files already published are not re-read, and the 200-character limit of a line stays for every version (the consistency definition in the Purpose of `release-content.spec.md`).
- U3: Answered: release content is written in the notes of every plugin (RLC-B1). `.github/check-versions.py` (lines 75-88) lists only files under `plugins/`, so it can read notes and not `site/blog/releases/<version>.json`; `.github/release-versions.py` (lines 170-176, 225) already reads the notes of every plugin at the tagged commit and `site/build.py` (lines 221-225) already reads the engine's notes; the task's proposal (task file lines 38-40) and A2 put the object in the notes; a file beside a package's notes would be read as notes by `releases()` (`plugins/tempergraph/engine/src/tempergraph/package/changelog.py`, lines 72-80). The engine's written file stays a source only where the notes hold none (RLC-B2), so 0.11.0 and 0.11.1 keep their posts.
- U4: Answered: the check reads a notes file only for a raised version (`.github/check-versions.py`, lines 311-316) and `entry_problems` ignores keys it does not know (`plugins/tempergraph/engine/src/tempergraph/package/changelog.py`, lines 45-69), so no start version number is needed (RLC-B3, RLC-B4). The site keeps its own start, 0.11.1 (SBD-B9).
- U5: Owner: a. VRL-B19 keeps the fallback: the body of VRL-B4 and VRL-B5, one warning line, the tag does not fail; the check of RLC-B5 to RLC-B9 is the guard.
- U6: Answered: the statement of what to do is a step of the release content that names the note and has a text. Both scripts already fail a breaking or action note that no step names (`site/build.py` lines 168-176, `.github/release-versions.py` lines 113-125); the strings of `migrate` feed the upgrade workflow's question (`plugins/tempergraph/engine/src/tempergraph/package/upgrade.py`, lines 201-211) and stay as they are (RLC-B8).
- U7: Assumed: a version is unreleased for the site exactly when `site/blog/releases.json` holds no date for it, the only marker the build reads (`site/build.py`, lines 226-229); such a version is left out of the blog with no problem (SBD-B12). If wrong: #504 asks for an explicit mark or another kind of report, and SBD-B12 and its tests are rewritten; one behaviour.
- U8: Assumed: a person or an agent starts the writing through a skill of the engine plugin (the task's proposal, task file lines 36-37, and A3; no verb exists in `plugins/tempergraph/engine/src/tempergraph/cli/`), and "cite no capability the note does not state" is a text test: every code span of the written content occurs in the texts of the notes (RLC-B9, run by the repository check and by the skill). If wrong: a capability named without a code span passes the test; the owner adds a judge in the skill's session or a person's review, and RLC-B9 is widened or dropped.

## Changed documents

- `plugins/tempergraph/docs/specs/release-content.spec.md`: new (RLC-B1 to RLC-B12, RLC-AC1 to RLC-AC12)
- `plugins/tempergraph/docs/specs/version-releases.spec.md`: Purpose, `Depends on` and `Does not own` rows; the opening of VRL-B4 and VRL-B5 now names a body made from the change notes alone (VRL-B18, VRL-B19), since a body made from release content has no section by kind (collateral, reported here); VRL-B15 rewritten; VRL-B16 to VRL-B22 new; VRL-AC14 to VRL-AC16 rewritten; VRL-AC17 to VRL-AC19 new
- `plugins/tempergraph/docs/specs/site-build.spec.md`: `Depends on` added; SBD-B8 rewritten and its problems and its older-release clause moved to SBD-B9 and SBD-B11; SBD-B10 and SBD-B12 new; SBD-AC8 rewritten; SBD-AC9 to SBD-AC11 new
- `plugins/tempergraph/docs/specs/version-metadata.spec.md`: one `Does not own` row; the third scenario of VER-B29 and VER-AC15 reworded (collateral of RLC-B5 to RLC-B8, reported here)
- `plugins/tempergraph/docs/specs/README.md`: one index line for RLC

## Decisions

- U2: answered a (25, 80, 12 and 60 words; raised versions only; the 200-character limit stays)
- U5: answered a (the tag falls back to the body of VRL-B4 and VRL-B5 with one warning and never fails)
- Release content is written in the version's change notes for every plugin; the engine's written file is read only where the notes hold none (task proposal, A2; U3)
- The statement of what to do is an upgrade step that names the note (existing rule of both scripts; U6)
- The rewrite command changes the body of one release and nothing else, and no job of CI runs it (criterion 5; VRL-B20 to VRL-B22)

## Inferred behaviours

- RLC-B2: read in `.github/release-versions.py` (lines 41, 154-167, 225-226) and `site/build.py` (lines 234-240); the task says not to rebuild the written file, so it stays a source
- RLC-B3: the task's rule that notes already written stay readable; read in `plugins/tempergraph/engine/src/tempergraph/package/changelog.py` (lines 45-69, 96-114)
- RLC-B4: read in `.github/check-versions.py` (lines 311-316), where a notes file is read only for a raised version
- RLC-B9: criterion 4 asks the skill's output to cite no capability the note does not state; running the test in the repository check as well is inferred (U8)
- Consistency definition (Purpose of `release-content.spec.md`): read in `.github/release-versions.py` (lines 94-126) and `site/build.py` (lines 150-177); "a step that has a text" and the shapes of RLC-B1 are the only additions
- VRL-B16, VRL-B17: read in `.github/release-versions.py` (lines 129-148)
- VRL-B18, VRL-B19: read in `.github/release-versions.py` (lines 151-167) and tested in `plugins/tempergraph/engine/tests/test_repository_releases.py` (lines 338-353)
- VRL-B21: the refusals are inferred from criterion 5 ("names the tag"); form left to the plan (U9)
- VRL-B22: criterion 5, VRL-B9, and the text scan of `plugins/tempergraph/engine/tests/test_repository_releases.py` (lines 454-458)
- SBD-B9 (its 0.11.1 start) and SBD-B11: read in `site/build.py` (lines 141, 242-269) and tested in `site/tests/test_release_posts.py` (lines 70-74, 134-139)
- SBD-B10 (the fallback to the record for a written file): read in `site/build.py` (lines 278-279)
- SBD-B12: the task's scope names the undated version (#504); read in `site/build.py` (lines 226-229), where it is a problem today

## Open questions

- None

## Left to the plan

- U9, the rewrite command: its name, its flags, whether it asks for a confirmation, and whether it refuses when the body it would write is that of VRL-B4 and VRL-B5 (the spec says it writes the body the tag job would make). The text scan of `plugins/tempergraph/engine/tests/test_repository_releases.py` (lines 454-458) forbids edit verbs in `.github/release-versions.py`, so the command stands in a script of its own that no workflow runs (VRL-B22).
- The skill's name and text: no file of an engine skill may hold the name of a package or of a workflow of the repository, in the hyphen or the underscore spelling (EWB-B2, `plugins/tempergraph/engine/tests/test_source_rules.py` lines 124-133), and one of those is the name the task proposes. "release notes" with a space is already used in a skill reference.
- The repository check reads revisions through git only, so the skill's written files must be committed, or the check given a way to read the working tree, before the skill can run it (RLC-B12).
- Every fixture that raises a version with minimal notes (`seed_engine`, `seed_package`, `seed_other`, `bump` in `test_repository_versions.py`; `plugin` in `test_repository_tags.py`; `entry` in `test_repository_releases.py`) now fails the check; they need the readable parts, and one fixture without them keeps RLC-AC4 and VER-AC15.
- The three scripts keep their own copy of the consistency rules (`.github/release-versions.py` line 42 says so for the first two); a test that feeds one set of fixtures to all three keeps them equal.
- No owner limit exists for a highlight, a step, a topic, the terms or the number of lines; RLC-B5 to RLC-B7 state none.
- A body made while `GITHUB_REPOSITORY` is unset has no `Full notes:` line in the code (`.github/release-versions.py` line 146); VRL-B15 states the link only.
- A date that is an empty string passes the key test of `site/build.py` (line 227) and fails in `dt.date.fromisoformat` (line 280); SBD-B12 says "holds no date".
- `site/tests/test_stats_page_site.py` (line 67) hides every `blog: engine ` problem; with SBD-B12 the hiding can go.
- This change's own notes (the engine's changelog file of the version it raises) are checked by the rules it adds, so they carry `line`, `group` and `release`; version numbers and ids are assigned at merge.
- Text to bring in line: `CONTRIBUTING.md` (lines 99, 101, 212, 218), `.claude/rules/site.md` (lines 45-51), the docstrings of `.github/release-versions.py` (lines 2-12, which cite VRL-B1 to VRL-B14) and `.github/check-versions.py` (lines 2-15).
- `version-metadata.spec.md` is within about 500 bytes of its limit; the next change to it needs a split by capability first.
- A new package's first change note, written by the scaffold, holds none of the readable parts (see Reach); it passes only where the repository check does not read it.

## Reach

- `plugins/tempergraph/engine/src/tempergraph/package/changelog.py` (lines 72-80, 96-114): `releases()` takes a file's version from the start of its stem with `semver`, so any second file beside a version's notes would be read as notes; `child_notes` drops an entry that `entry_problems` rejects, so `line` and `group` must never become required there
- `plugins/tempergraph/engine/src/tempergraph/package/upgrade.py` (lines 201-211): reads the strings of `migrate` as the upgrade question; the statement of what to do is not read from it
- `plugins/tempergraph/engine/src/tempergraph/author/scaffold.py` (lines 412-416): writes a package's first change note with none of the readable parts (SCF-B26 in `plugins/tempergraph/docs/specs/blueprint-and-scaffold.spec.md`)
- `.github/tag-versions.py` (lines 27-29, 116-118): the notes paths the tag script and the release script share; the tag script is not changed
- `.github/workflows/ci.yml` (lines 89-151): the jobs that run the check, the tags and the releases; `.github/workflows/pages.yml` (line 33) runs the site build
- `plugins/tempergraph/docs/specs/plugin-shell.spec.md` (SHL-B5, lines 26-31): lists the skills the plugin ships and does not list the new one; it is not edited

## Reading list

- `plugins/tempergraph/docs/specs/release-content.spec.md` (RLC-B1 to RLC-B12, RLC-AC1 to RLC-AC12): the fields, the checks and the skill the plan builds
- `plugins/tempergraph/docs/specs/version-releases.spec.md` (VRL-B9, VRL-B15 to VRL-B22, VRL-AC14 to VRL-AC19): the body for every plugin, the fallback, the rewrite command, the rule for CI
- `plugins/tempergraph/docs/specs/site-build.spec.md` (SBD-B7 to SBD-B12, SBD-AC8 to SBD-AC11): the post, its title and intro, the version without a date
- `plugins/tempergraph/docs/specs/version-metadata.spec.md` (VER-B20, VER-B21, VER-B29, VER-AC15): the raised version, where notes live, the reworded scenario
- `.github/check-versions.py` (lines 27-38, 75-105, 278-326): where RLC-B4 to RLC-B9 are checked; it lists only files under `plugins/`
- `.github/release-versions.py` (lines 39-42, 83-176, 219-229): the body builder, the written reader, the `if engine` branch and the repeated rules
- `site/build.py` (lines 141-205, 218-282): the written reader, the renderer, the date test and the use of title and intro
- `site/blog/releases.json` (lines 56-65): the records the build keeps reading for 0.11.0 and 0.11.1
- `site/blog/releases/0.11.1.json` (lines 1-18) and `site/blog/releases/0.11.0.json` (lines 1-184): the written file's shape and what hand-written lines, steps and highlights look like
- `plugins/tempergraph/engine/src/tempergraph/package/changelog.py` (lines 45-114): the entry check and the readers of notes
- `plugins/tempergraph/engine/tests/test_repository_releases.py` (lines 293-365, 427-458): the written-content tests, the test that a package keeps the form of its notes, the script text scan
- `plugins/tempergraph/engine/tests/test_repository_versions.py` (lines 51-120, 275-324): the fixtures that raise versions and the VER-AC15 tests
- `plugins/tempergraph/engine/tests/test_repository_tags.py` (lines 32-63): the shared helpers that write minimal notes
- `site/tests/test_release_posts.py` (lines 1-139): the tests of SBD-B8 and its problems
- `plugins/tempergraph/engine/tests/test_source_rules.py` (lines 116-133) and `plugins/tempergraph/engine/tests/conftest.py` (lines 38-46): the rule that no engine skill names a package or a workflow
- `plugins/tempergraph/docs/specs/lifecycle-skills.spec.md` (LSK-B6, LSK-B8): how a skill of the plugin is specified
- `plugins/tempergraph/skills/upgrade/SKILL.md` (lines 1-24): the frontmatter, the `Never` list and the numbered steps a skill of the plugin has
- `CONTRIBUTING.md` (lines 99, 101, 212, 218): the text on change notes and releases to bring in line
- `.claude/rules/site.md` (lines 45-51): the rule "When the engine is released", which the date and the title and intro change
