ENGINE and CI scripts (generic): a published release reads for a person, with a summary, highlights, what to do when upgrading and one line per change, the same for the engine and every workflow package (issue: to be filed)

Ready (2026-12-06), standard. ENGINE (generic), `plugins/tempergraph`, and the CI scripts under `.github/` (`release-versions.py`, `check-versions.py`) and `site/build.py`; plugins other than the engine are touched only through their change-note files. Owner decision of 2026-12-06 (D52): release notes follow the template of the practices note (`release-notes-practices.md`, the operator's drafts folder). The hand-written bodies of `tempergraph--v0.11.0` and `temperspec-tgraph--v0.8.0` and the entry for 0.11.0 in `site/blog/releases.json` are drafts in the same folder; the operator applies them by hand.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: the releases specs (`version-releases.spec.md`, VRL-B1 to VRL-B14: "a release is never changed or removed") and `version-metadata.spec.md` (the change-note schema, VER).

## The need

A person who reads a release (to decide on an upgrade, to upgrade, to contribute or to evaluate the project) gets, today, every change note as one dense paragraph. They need a summary, the few things that matter, anything to do when upgrading, one readable line per change, and a link to the detail, without reading the paragraphs.

## Measured

On 2026-12-06, trunk, read from `.github/release-versions.py`, the published release and the files named (nothing run):

- `release-versions.py` builds a body in `body()`: one first line (`Commit <8 characters>. Change notes from <path>.`), then, for each `kind` in `added`, `behaviour`, `changed`, `tightened`, `executor` that has entries, a heading `### <Kind>` and one list item `- **<id>** <subject>: <note>` per entry. It adds nothing else; the same function builds the body for the engine and for every workflow package, and a release that exists is never edited.
- The body of `tempergraph--v0.11.0` is 5,678 words and 33,689 characters for 22 entries (`E0.11.0-1` to `-22`); the longest, `E0.11.0-16`, has about 500 words in its note; 8 entries have more than 250. The body of `temperspec-tgraph--v0.8.0` is 1,727 words and 9,759 characters for 11 entries.
- The body has no summary, no highlights, and no place for what to do when upgrading: `E0.11.0-14` (a changed default, `breaking` true) sits 14th, inside the dense text, between a behaviour and an addition.
- A change note holds `id`, `kind`, `subject`, `note`, `audience`, `breaking`, `surface`, `detect`, `migrate` (with `action` and `reason`) and `proof`; nothing in it is a one-line text for a reader, a topic, or a release summary.
- The entry for 0.11.0 in `site/blog/releases.json` held only `date`, no `title` and no `intro`, where the entries of 0.2.0 to 0.10.0 carry an intro and, but for 0.8.0, a title; `site/build.py` fails a release without a date only, so the entry published without them.
- `plugins/release-notes-tgraph` writes `notes.md` for the changes merged since the last tag, checked for four headings and by a judge; it is a minimal example package of the engine (PKG-B25), reads no change note and runs on a branch, not at the publish.

## Acceptance criteria

1. A release published for any plugin, the engine included, has a body that, from the top, holds a summary, highlights, the things to do when upgrading (with an explicit "none" when no note asks one), one line per change note that ends with the note's id, and a link to the full notes at the tag; every note appears once, and the same generator makes it for every plugin.
2. A change note carries the short line a reader sees, and the release carries its summary and highlights; a deterministic check run before the merge fails a raised version whose line or summary is missing or over its length, naming the file, and a note marked `breaking` or with a migrate action other than `none` that carries no statement of what to do.
3. The site's release entry (title and intro) is taken from the same source as the release's summary, and a release without them fails the site build or the versions check on the pull request, before the merge.
4. A person or an agent can ask for the notes of a release to be written or improved from its change notes and gets lines, summary and highlights that pass the checks of criteria 2 and 3, and that cite no capability the note does not state.
5. The automation never rewrites a published release unless a person runs an explicit command that names the tag; the bodies of `tempergraph--v0.11.0` and `temperspec-tgraph--v0.8.0` as written by hand are kept.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`. A change that touches the schema of the change notes keeps every note already written readable (notes of earlier releases have none of the new fields).

Verify: `cd plugins/tempergraph/engine && python -m pytest` over the test files the run creates and the tests of `.github/` scripts, `ruff check src tests` and `mypy` in the same folder, and `python site/build.py`; the full engine suite is not a command of this run.

## Proposed design (not binding)

Checked, after reading the packages: `plugins/release-notes-tgraph` writes notes for merged changes of a repository on a branch and has a judge that compares them with the changes; the source here is different (change notes at a tag, a fixed template, a presence-and-length check at the merge, no model at the publish), so it fits less well than a skill. A skill `release-notes` in `plugins/tempergraph/skills/` (one `SKILL.md` with frontmatter, as its neighbours) that reads the change notes of a version, drafts the lines, summary and highlights with the template of the practices note, and runs the check, fits better; the package can stay the example it is. Discovery may choose otherwise and says why.

- Add optional `line` (at most about 25 words) and `group` fields to a change note, and a `release` block (`summary`, `highlights`, `title`, `intro`) to the version's notes file; `check-versions.py` requires them for a raised version, with a start version so older files stay valid.
- `release-versions.py` builds the body from the template and refuses to publish a body that fails the same check; a command `release-versions.py --rewrite <tag>` is the only way to change an existing release.
- `site/build.py` reads title and intro from the same `release` block when `releases.json` has none.

## Out of scope

Rewriting any release already published except by the explicit command; a model call in the publish job; the PyPI publish; the format of the site's pages; changing what a change note's `note` says (the dense text stays, for contributors); translating notes.

Likely files: `.github/release-versions.py`, `.github/check-versions.py`, `site/build.py`, `site/blog/releases.json`, `plugins/tempergraph/skills/release-notes/SKILL.md`, `version-metadata.spec.md`, `version-releases.spec.md`, `CONTRIBUTING.md` (the section on change notes and releases), tests of the three scripts and one change note.

Must not run beside: a request that edits `.github/check-versions.py`, `.github/release-versions.py`, `version-metadata.spec.md` or `version-releases.spec.md`, or that adds a skill to the engine plugin. May run beside a package-only run. Expected lane: standard.

Order: slot 1 (ENGINE and CI scripts), at the front of the order (D52).

## State on 2026-12-08 (added by the operator before the start; holds over "Measured" where they differ)

Since this request was written, part of it has landed on `main` and trunk: the site build renders a release post from a written content file `site/blog/releases/<version>.json` (summary, terms, highlights, upgrade, groups of one line per note) and fails when a release from 0.11.1 on has none or when the file is inconsistent with the change notes (`site/build.py`, `site/tests/test_release_posts.py`, SBD-B8); the release script `.github/release-versions.py` builds an engine release body from that file and falls back to the old body without it (VRL-B15, `tests/test_repository_releases.py`). Still open, and the subject of this run: the short human line and topic of each change are written when the change lands (in the change note itself, so the content file's lines are generated or checked from it and not written a second time at release); a pre-merge check that fails when a note lacks them or a breaking note lacks what to do; the same for workflow package releases (no content files exist for packages yet); a skill for writing or improving a release's notes; an unreleased version with change notes and no date must not turn the site build and the site tests red on trunk between releases (#504). Do not rebuild what exists; extend it.
