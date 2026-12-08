# Triage: rn1

## Task

`batch-queue/tasks/rn1-release-notes-a-person-can-read.md`: a published release of the engine or of any workflow package reads for a person (summary, highlights, upgrade steps, one line per change). Part of this landed on trunk before the run (the engine's written release content files, VRL-B15, SBD-B8); this run extends it: the short line and topic written in the change note, a pre-merge check, the same for workflow packages, a skill for writing the notes, and an unreleased version that must not turn the site build red (#504).

## Acceptance criteria

1. A release published for any plugin, the engine included, has a body that, from the top, holds a summary, highlights, the things to do when upgrading (with an explicit "none" when no note asks one), one line per change note that ends with the note's id, and a link to the full notes at the tag; every note appears once, and the same generator makes it for every plugin.
2. A change note carries the short line a reader sees, and the release carries its summary and highlights; a deterministic check run before the merge fails a raised version whose line or summary is missing or over its length, naming the file, and a note marked `breaking` or with a migrate action other than `none` that carries no statement of what to do.
3. The site's release entry (title and intro) is taken from the same source as the release's summary, and a release without them fails the site build or the versions check on the pull request, before the merge.
4. A person or an agent can ask for the notes of a release to be written or improved from its change notes and gets lines, summary and highlights that pass the checks of criteria 2 and 3, and that cite no capability the note does not state.
5. The automation never rewrites a published release unless a person runs an explicit command that names the tag; the bodies of `tempergraph--v0.11.0` and `temperspec-tgraph--v0.8.0` as written by hand are kept.

## Intent

- Goal: a person who reads any release (to upgrade, evaluate or contribute) gets a readable summary and one line per change without reading the dense paragraphs, and a contributor cannot merge a version raise that lacks the readable parts.
- In scope: the short line and topic in the change note (a schema extension that keeps old notes readable); a pre-merge check of line, summary and the upgrade statement; release bodies of the same shape for workflow packages; the site's title and intro from the same source as the summary; an unreleased version with change notes and no date not failing the site build or tests on trunk (#504); a skill that writes or improves a release's notes; an explicit rewrite command that names a tag; `CONTRIBUTING.md` where it describes change notes and releases.
- Out of scope: rewriting any already published release except by the explicit command; a model call in the publish job; the PyPI publish; the format of the site's pages; changing what a change note's `note` says; translating notes; rebuilding the engine content file and renderer that already exist.
- Assumptions:
  - A1: the written content file for the engine (`site/blog/releases/<version>.json`) stays the source of the summary, highlights and upgrade steps, and packages get an equivalent source. If wrong: the gaps on the source and the schema are written for another location.
  - A2: the proposed design (optional `line` and `group` in a change note, a `release` block) is not binding, and discovery may choose another place. If wrong: the names in the specs change.
  - A3: the skill goes into the engine plugin's `skills/` as the task proposes, which the task says must not run beside another run that adds an engine skill. If wrong: it goes to a package and the engine-boundary rules apply.
  - A4: the hand-written bodies of v0.11.0 and v0.8.0 are applied by the operator, not by this run. If wrong: the run would have to edit published releases, which VRL-B9 forbids for the tag job.

## Existing documents

- `plugins/tempergraph/docs/specs/version-releases.spec.md`: VRL-B1 to VRL-B15 cover the release, its title, first line, the dense body (VRL-B4, B5), the rule that an existing release is left as is (VRL-B9) and the engine-only body from written content with a fallback (VRL-B15). It says nothing about a package's readable body, a body check at publish, or an explicit rewrite.
- `plugins/tempergraph/docs/specs/version-metadata.spec.md`: VER-B9 holds the change-note fields (no line, topic or release summary), VER-B17 workflow change notes, VER-B20, B21, B29 the pre-merge presence checks (a raised version has notes with an entry). It states no check of a line, a length, a summary or an upgrade statement.
- `plugins/tempergraph/docs/specs/site-build.spec.md`: SBD-B8 renders a release post from the written content file and fails a release from 0.11.1 on that has none. It states no title or intro source, and says nothing about an unreleased version without a date.
- `plugins/tempergraph/docs/specs/version-tags.spec.md` (listed in the capability list, not read): the tag job that VRL-B1 depends on.
- `plugins/release-notes-tgraph/docs/specs/overview.spec.md`: the example package; the task keeps it as it is.
- No spec of the repository is marked `Kind: architecture` (searched the capability list for the line: none), so there is no `Architectural behaviours` section. No accepted decision record was found that states "a release is never changed or removed" (searched `plugins/tempergraph/docs` for the phrase: nothing); the constraint is VRL-B9, a behaviour of an ordinary spec.

## Uncertainties

- U1 existing behaviour: VRL-B9 says the tag job leaves an existing release as it is; criterion 5 adds a person's explicit rewrite command. VRL-B9 binds the tag job only, and its stated reason (a published release is not changed behind a reader's back) is kept by a command that names the tag. Whether the rewrite command is a new behaviour beside VRL-B9, or VRL-B9 must be reworded, is open. Shapes which behaviours are written. Route: docs
- U2 limits: criterion 2 says a line is "over its length" and a summary is "over its length"; the task proposes "about 25 words" for a line and gives no limit for a summary, highlights or title and intro. Two readers would measure differently. Shapes the numbers in the check behaviours. Route: owner
- U3 data: where a workflow package's summary, highlights and upgrade steps live (no content files exist for packages), and whether the site and the release read one file. Criterion 1 requires the same generator for every plugin. Shapes which spec holds the schema. Route: docs
- U4 life cycle: how a version already released or already raised with notes that lack the new fields stays valid ("start version" in the task's proposal), and what that start version is. The task requires old notes to stay readable. Shapes the check's scope. Route: code
- U5 failures: what the publish does when the body fails the check (VRL-B15 falls back to the dense body with a warning and never fails the tag). Criterion 1 says every release has the readable body, and it is open whether a package's failing release falls back or fails the tag. Shapes the failure behaviour written in VRL-B15 and for packages. Route: owner
- U6 terms: "what to do" statement for a `breaking` note or a migrate action other than `none`: whether it is the `migrate` block already there (`action`, `reason`) or a new field. Shapes the schema. Route: code
- U7 existing behaviour: how an unreleased version without a date (#504) is told from a released one in the site build and its tests. Shapes SBD-B8. Route: code
- U8 actors: how "ask for the notes to be written" in criterion 4 starts (a skill a person invokes, or a verb) and what "cite no capability the note does not state" is checked by without a model. Shapes whether the check is deterministic. Route: docs
- U9 side effects: the form of the explicit rewrite command (name, whether it needs a flag to confirm, which releases it may touch, what it does to the Latest mark). Detail. Route: plan

## Gaps

- G1 spec gap: the readable fields of a change note (line, topic) and the check that fails a raised version whose line is missing or over its length. Owner: `version-metadata.spec.md` (VER). Searched `plugins/tempergraph/docs/specs/` for "line", "highlights", "summary" in change-note behaviours: VER-B9 lists the fields and has none. Findable
- G2 spec gap: the release's summary and highlights as the source for the release body, the site's title and intro, and a package release. Owner: `version-releases.spec.md` (VRL) for the body, `version-metadata.spec.md` for the source. Searched "summary", "highlights", "intro": only VRL-B15 and SBD-B8 for the engine. Findable
- G3 spec update: the check that a note marked `breaking`, or with a migrate action other than `none`, states what to do. VER-B9 and VER-B12 define the fields; no behaviour checks it. Owner: `version-metadata.spec.md`. Findable
- G4 spec update: a release body for a workflow package in the readable shape. VRL-B15 says "for every other plugin, the dense form" and VRL-AC16 pins it, which criterion 1 changes. Owner: `version-releases.spec.md`. Findable
- G5 spec update: the title and intro of the site's release entry from the same source as the summary, and a release without them failing the site build or the pre-merge check. Owner: `site-build.spec.md` (SBD-B8). Findable
- G6 spec gap: the explicit command that rewrites a published release by naming its tag, and the rule that the automation does not otherwise. VRL-B9 states the second half for the tag job only. Searched "rewrite" in `version-releases.spec.md`: nothing. Owner: `version-releases.spec.md`. Findable
- G7 spec gap: an unreleased version with change notes and no date does not fail the site build or its tests. Searched `site-build.spec.md` for "date", "unreleased": nothing. Owner: `site-build.spec.md`. Findable
- G8 existing behaviour: the code of `.github/release-versions.py` and `.github/check-versions.py` and `site/build.py` on dated and undated versions, the dense body and the content file reader, partly stated by VRL-B4, B5, B15 and SBD-B8. Searched the three files for "line", "group", "breaking": the engine content file reader and the fallback exist; the rest is read in discovery. Owner: `version-releases.spec.md`. Findable
- G9 spec gap: the skill for writing or improving a release's notes from its change notes, and the deterministic check that its output passes. No spec of the plugin's skills covers release notes (searched the capability list for "release notes": only the example package). Owner: none yet; `version-releases.spec.md` for the checked output. Findable

## Owner decisions

- U2: What lengths does the check enforce?
  - Options: a) line at most 25 words, summary at most 80 words, title at most 12 words, intro at most 60 words; b) line at most 25 words and summary at most 50 words, no limit on title and intro; c) the engine's existing 200-character limit for a line of SBD-B8 and the same for the summary
  - Default: a
  - If wrong: the check refuses text a person finds fine, or lets a long one through; the numbers are rewritten in the specs and the tests
- U5: What does the publish do when a raised version's body fails the check?
  - Options: a) keep VRL-B15: fall back to the dense body with one warning, and the tag does not fail (the pre-merge check is the guard); b) fail the tag and create no release, as VRL-B10 does for unreadable notes
  - Default: a
  - If wrong: with a, a bad body reaches readers when the pre-merge check is bypassed; with b, one bad file stops a release and the tag job ends as failed

## Route

- Deliver: code
- Route: discovery
