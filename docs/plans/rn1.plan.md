---
task: rn1
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/release-content.spec.md, plugins/tempergraph/docs/specs/version-releases.spec.md, plugins/tempergraph/docs/specs/site-build.spec.md, plugins/tempergraph/docs/specs/version-metadata.spec.md]
---

# Plan: release notes a person can read, for every plugin

## 0. Hand-off

- Triage note: `docs/tasks/rn1.triage.md`; hand-off: `docs/tasks/rn1.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/release-content.spec.md` (RLC-B1 to RLC-B12), `plugins/tempergraph/docs/specs/version-releases.spec.md` (VRL-B9, VRL-B15 to VRL-B22), `plugins/tempergraph/docs/specs/site-build.spec.md` (SBD-B8 to SBD-B12), `plugins/tempergraph/docs/specs/version-metadata.spec.md` (VER-B20, VER-B21, VER-B29, VER-AC15)
- Other files opened beyond the hand-off's reading list, each for what the list did not answer: `tempergraph.commands.json` (which commands a verification line may start with); `tempergraph.regenerations.json` (its `bookkeeping` list holds the version files and the change notes, so the version rows are bookkeeping, and no listed output is touched by this change); `plugins/tempergraph/engine/tests/test_shell_skills.py` (a skill's structure test: every `tempergraph <verb>` call in a skill must exist and no skill names a package); `site/tests/conftest.py` and `site/tests/test_stats_page_site.py` (how site tests are run and the line that hides the undated-version problem); `plugins/tempergraph/.claude-plugin/plugin.json` and the head of `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` (the engine is at 0.12.0, which has notes and no date on trunk, so this change raises it to 0.13.0 as VER-B32 asks for an `added` entry); `site/blog/releases.json` (the records of 0.11.0 and 0.11.1).
- Why this design: the three scripts that read release content (`.github/check-versions.py`, `.github/release-versions.py`, `site/build.py`) each keep their own copy of the consistency rules, as the scripts already do, and one parity test feeds the same fixtures to all three so they stay equal. The rewrite command is a script of its own that reuses the body builder of the tag job, because a text test forbids edit verbs in `.github/release-versions.py` (VRL-B22). The check is built first because every fixture that raises a version must hold the readable parts before the other phases can pass.
- Settled from "Left to the plan" and the triage `Detail` row:
  - U9, the rewrite command: `.github/rewrite-release.py <tag>`; the tag is the explicit act, so no confirmation flag exists; it runs `release edit <tag> --notes-file -` and passes no option that touches title, kind or the Latest mark; it writes the body the tag job would make, including the body of VRL-B4 and VRL-B5 with the one warning when content is not consistent; it exits with a failure naming what it was given when the tag is missing or has no release (R10, R11).
  - The skill is named `release-content` (no package or workflow name in either spelling; EWB-B2) (R9).
  - The check reads revisions through git, so the skill commits the files it wrote (one local commit of the notes file, after the person's yes) before it runs `python .github/check-versions.py` on that commit; the check gains no option (R9).
  - Fixtures that raise a version (`seed_engine`, `seed_package`, `seed_other`, `bump`, `plugin`, `entry`) gain the readable parts, and the tests of RLC-AC4 and VER-AC15 keep one fixture without them (R3, R12).
  - The three copies of the rules are kept equal by one parity test (R1, R7).
  - No owner limit exists for a highlight, a step or a topic: none is added (RLC-B5 to RLC-B7 state none).
  - A body made with `GITHUB_REPOSITORY` unset: VRL-B15 states the link only, so the code keeps its existing behaviour and no row changes it.
  - An empty-string date: SBD-B12 says "holds no date", so a date that is not a non-empty string counts as no date in the build (R8).
  - `site/tests/test_stats_page_site.py` loses its hiding of `blog: engine ` problems (R8).
  - The scaffold's first change note for a new package holds none of the readable parts and is not changed (SCF-B26): a package's first version is read by the check only when raised, and its author runs the skill (R9).
  - The hand-written bodies of `tempergraph--v0.11.0` and `temperspec-tgraph--v0.8.0` are applied by the operator, outside this run (assumption A4); nothing here edits them.
- A person makes this change in a file no row may name: `.claude/rules/site.md`, section "When the engine is released": the date in `site/blog/releases.json` is added when the release is published and is not needed while a version is unreleased, and the title and intro come from the `release` object of the change notes (a `title` and `intro` in the record apply only to a version whose content is a written file).

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The tag job makes the body of every plugin's release from release content in the notes (summary, terms, highlights, steps or the line `Nothing to do when you upgrade.`, one line per note ending with its id under its topic, every note once, and the link to the notes at the tag), with one generator; an engine version whose notes hold no `release` reads the written file | VRL-B15, VRL-B16, VRL-B17, RLC-B2, VRL-AC14, VRL-AC16 |
| R2 | AC 1 | A version with no release content gets the body of its change notes with no warning, and one whose content is not consistent gets that body, one warning, and its tag is not failed | VRL-B18, VRL-B19, VRL-AC15 |
| R3 | AC 2 | The change notes of a raised version hold in each entry a `line` and a `group`, and the check fails a raised version whose entry has none, or a line over 25 words or 200 characters, naming the file and the entry's `id`; a version that is not raised is not read | RLC-B1, RLC-B4, RLC-B5, RLC-AC4, RLC-AC5 |
| R4 | AC 2, AC 3 | The check fails a raised version whose notes hold no `release`, no summary, a summary over 80 words, no highlight, and for the engine no title, a title over 12 words, no intro or an intro over 60 words, naming the file | RLC-B6, RLC-B7, RLC-AC6, RLC-AC7 |
| R5 | AC 2 | The check fails a raised version in which a `breaking` note or a note with a migrate action other than `none` is named by no step that has a text, or a step names an id no note has, naming the file and the id | RLC-B8, RLC-AC8, VER-B29, VER-AC15 |
| R6 | AC 2, AC 4 | The check fails a raised version whose line holds a code span that its note's texts do not hold, or whose summary, highlight, step, terms, title or intro holds one that no note's texts hold, naming the file and the span | RLC-B9, RLC-AC9 |
| R7 | AC 3 | The site's release post takes its title and intro from the same release content as the summary, from the record only for a written file, and reports a version with a date whose content lacks them or is not consistent, or that is from 0.11.1 on and has none, before the merge; older releases render as before | SBD-B8, SBD-B9, SBD-B10, SBD-B11, SBD-AC8, SBD-AC9, SBD-AC10 |
| R8 | AC 3 | An engine version with change notes and no date leaves the blog and the build reports no problem about it, so trunk and its tests do not fail on an unreleased version | SBD-B12, SBD-AC11 |
| R9 | AC 4 | A person or an agent asks the `release-content` skill to write or improve the release content of a version; it changes only the `line`, the `group` and `release`, names a verb, option, field or key only in a code span that the notes' texts hold, and ends with the repository check, mending what it reports or naming each fault it could not mend | RLC-B10, RLC-B11, RLC-B12, RLC-AC10, RLC-AC11, RLC-AC12 |
| R10 | AC 5 | The rewrite command, run with the name of a version tag that has a release, changes that release's body to the body the tag job would make and nothing else of it or of another release; with no name or a tag with no release it changes nothing and exits with a failure naming what it was given | VRL-B20, VRL-B21, VRL-AC17, VRL-AC18 |
| R11 | AC 5 | The tag job leaves a release that exists as it is, and no workflow of the repository's CI runs the rewrite command or sends a request that edits or deletes a release | VRL-B9, VRL-B22, VRL-AC9, VRL-AC19 |
| R12 | AC 2 | Notes with no `line`, no `group` or no `release` stay readable by the upgrade check, the tag job and the site build | RLC-B3, RLC-AC3 |
| R13 | AC 1, AC 2, AC 3 | The engine version this change raises carries notes with a `line` and `group` per entry and a `release` with a summary, highlights, a title and an intro, so that the repository check passes them | RLC-AC1, VER-B20 |

## 2. Phases

### Phase 1: The check before the merge

Goal: `python .github/check-versions.py` fails a raised version whose notes lack or exceed what RLC-B5 to RLC-B9 state, naming the file and the id or span, reads nothing of a version that is not raised, and every fixture that raises a version holds the readable parts except the ones that prove RLC-AC4 and VER-AC15.
Weight: medium

### Phase 2: One release body for every plugin

Goal: `.github/release-versions.py` makes the body of VRL-B15 to VRL-B17 from the release content of any plugin's notes (the engine's written file only where the notes hold none), the body of VRL-B4 and VRL-B5 with no warning when there is none, and that body with one warning and an unfailed tag when the content is not consistent.
Weight: medium

### Phase 3: The explicit rewrite of one release

Goal: `.github/rewrite-release.py <tag>` changes the body of one existing release to the body the tag job would make and nothing else, refuses no name and a tag with no release, and no workflow of the repository's CI runs it.
Weight: light

### Phase 4: The site build from the same content

Goal: `site/build.py` renders a release post from the notes' release content (title and intro from it, the record only for a written file), reports the faults of SBD-B9, leaves an undated engine version out with no problem, and one parity test shows that the three scripts judge the same fixtures alike.
Weight: medium

### Phase 5: The skill, this change's own notes and the text

Goal: the `release-content` skill exists with its structure and text tests and a live check, the engine's version is raised to 0.13.0 in its four places and its manifest with notes that pass the check, and `CONTRIBUTING.md` and the docstrings of the scripts say what the check, the body and the rewrite command now do.
Weight: medium

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_release_content.py tests/test_repository_versions.py tests/test_repository_tags.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_repository_releases.py tests/test_release_rewrite.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_release_content_skill.py tests/test_shell_skills.py tests/test_source_rules.py`
- `python -m pytest site/tests`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `cd plugins/tempergraph/engine && python -m pytest`

## 4. Docs to update

- `CONTRIBUTING.md`: the lines on change notes and releases (where change notes live, what the repository check refuses, what a release body holds, and that a published release changes only by the rewrite command that names its tag) describe the notes as entries only, the body as the dense form for every plugin but the engine, and the check as one that tests presence only
