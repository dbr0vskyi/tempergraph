# Releases of plugin versions

## Purpose

Each plugin version that CI tags on the main branch also has a release on the repository's code host, with the version's change notes as its body, so that a released version can be found and read without opening its tag. This spec owns that release: when it exists, its title, its body, its kind, the Latest mark, and what the tag job does when it cannot give a tag its release. In this spec a version tag is a tag of the remote named `<name>--v<version>` ([VTG-B1](version-tags.spec.md)), where `<name>` is the name of a plugin at the head and `<version>` is `MAJOR.MINOR.PATCH` ([VER-B22](version-metadata.spec.md)); the head, its history and the tag job are as that spec has them. An engine version tag is the version tag of the engine plugin ([VER-B19](version-metadata.spec.md)), and the highest engine version tag is the one whose version is highest when its parts are compared as numbers. A release is the code host's release of one tag, and the Latest mark is the code host's mark on the one release it shows as the repository's latest. The tag job fails a tag when it cannot give the tag its release.

## Depends on

- `version-tags.spec.md`: the version tag (VTG-B1), the head and its history, the tag script and the tag job (VTG-B7, VTG-B25)
- `version-metadata.spec.md`: the engine plugin (VER-B19), where change notes live (VER-B21), semantic versions (VER-B22), what makes change notes empty (VER-B29)
- Outside: the repository's code host, which holds the releases, shows at most one of them as Latest, gives that mark to a release created with it and may refuse a request
- Outside: git, which holds the tags and the files of each commit

## Does not own

- The tag, its message, the tag script and the tag job's access to the repository: `version-tags.spec.md`
- Where change notes live and what makes them empty: `version-metadata.spec.md`
- The publication of the engine to PyPI: `engine-pypi-publication.spec.md`

## Behaviours

### VRL-B1 A version tag without a release gets one

WHEN the tag job runs and a version tag that is in the head's history has no release, and the job does not fail that tag, THE tag job SHALL create a release for that tag.

- GIVEN a version tag that the job created WHEN the job ends THEN the code host holds a release for that tag
- GIVEN a version tag from an earlier run that has no release WHEN the job runs THEN the job creates its release
- GIVEN a version tag that points to a commit outside the head's history WHEN the job runs THEN the job creates no release for it

### VRL-B2 The title of a release

WHEN the tag job creates the release of a version tag THE tag job SHALL give it a title made of the plugin's name, a space and the version.

- GIVEN the version tag `a--v1.2.0` WHEN its release is created THEN the title is `a 1.2.0`

### VRL-B3 The first line of a release's body

WHEN the tag job creates the release of a version tag THE tag job SHALL begin its body with one line that holds the first eight characters of the id of the commit the tag points to and the path of the change notes file it read.

- GIVEN the tag `a--v1.2.0` that points to the commit `0123456789abcdef0123456789abcdef01234567` and notes read from `plugins/a/changes/1.2.0.json` WHEN its release is created THEN the body begins ``Commit `01234567`. Change notes from `plugins/a/changes/1.2.0.json`.``

### VRL-B4 The sections of a release's body

WHEN the tag job creates the release of a version tag THE tag job SHALL follow the first line with one section for each of the kinds `added`, `behaviour`, `changed`, `tightened` and `executor` that the entries of its change notes hold, in that order, each headed by `###`, a space and the kind with a capital first letter.

- GIVEN notes with an entry of kind `changed` before one of kind `added` WHEN the release is created THEN the section `### Added` comes before the section `### Changed`
- GIVEN notes with no entry of kind `executor` WHEN the release is created THEN the body has no section `### Executor`

### VRL-B5 The entries of a release's body

WHEN the tag job creates the release of a version tag THE tag job SHALL list each entry of its change notes under the section of its kind as a line made of a dash, the entry's `id` in bold, its `subject`, a colon and its `note`, the entries of a kind in the order of the notes file.

- GIVEN an entry with the `id` `E1-1`, the `subject` `x` and the `note` `y` WHEN the release is created THEN its section holds the line `- **E1-1** x: y`
- GIVEN two entries of one kind whose ids are not in order in the notes file WHEN the release is created THEN the section lists them in the file's order

### VRL-B6 A release is neither a draft nor a prerelease

WHEN the tag job creates the release of a version tag THE tag job SHALL create it as neither a draft nor a prerelease.

- GIVEN a release the job created WHEN the code host shows it THEN it is published and not marked as a prerelease

### VRL-B7 The notes are those of the tagged commit

WHEN the tag job builds the body of a release THE tag job SHALL read the change notes of the tag's version, located as [VER-B21](version-metadata.spec.md) says, in the commit the tag points to.

- GIVEN a tag on an earlier commit of the head's history, whose notes file differs from the one at the head WHEN its release is created THEN the body is made from the notes at the tagged commit
- GIVEN a tag the job created, which points to the head WHEN its release is created THEN the body is made from the notes at the head

### VRL-B8 Only the highest engine version is marked Latest

WHEN the tag job creates the release of a version tag THE tag job SHALL mark it as the Latest release if and only if its tag is the highest engine version tag that the remote holds.

- GIVEN the engine tags 0.10.0, whose release is marked Latest, and 0.11.0, with no release WHEN the job creates the release of 0.11.0 THEN that release is marked Latest, the code host having taken the mark from the release of 0.10.0
- GIVEN the version tag of a plugin other than the engine plugin WHEN the job creates its release THEN the release is not marked Latest and the mark stays where it was
- GIVEN the engine tags 0.10.0, with no release, and 0.11.0, whose release is marked Latest WHEN the job creates the release of 0.10.0 THEN it is not marked Latest

### VRL-B9 A release that exists is left as it is

WHEN the tag job runs and a version tag already has a release THE tag job SHALL leave the releases of that tag exactly as they are.

- GIVEN a version tag whose release a person wrote WHEN the job runs THEN the release's title, body and marks are unchanged
- GIVEN a second run of the job for the same head WHEN it ends THEN it created no release and every existing release is unchanged
- GIVEN the tag jobs of two pushes that run one at a time as [VTG-B25](version-tags.spec.md) says WHEN both have run THEN the tag of the first push has one release

### VRL-B10 Change notes that cannot be read fail the tag

WHEN a version tag has no release and its change notes are missing at the tagged commit, or are empty, not valid JSON or without an entry ([VER-B29](version-metadata.spec.md)), THE tag job SHALL fail that tag with a line that names the tag and the notes file.

- GIVEN a version tag whose commit holds no notes file for its version WHEN the job runs THEN the job fails the tag with a line that names the tag and the file looked for
- GIVEN notes whose `entries` list holds no object WHEN the job runs THEN the job fails the tag with a line that names the tag and the file
- GIVEN a version tag that has a release and whose commit holds no notes file WHEN the job runs THEN the job does not fail the tag

### VRL-B11 A refusal by the code host fails the tag

WHEN the code host does not create the release that the tag job asked for THE tag job SHALL fail that tag with a line that names the tag and the reason the host gave.

- GIVEN a code host that refuses the request WHEN the job runs THEN the job fails the tag with a line that names the tag and the refusal
- GIVEN a code host that creates the release WHEN the job runs THEN the job does not fail the tag

### VRL-B12 A failed tag gets no release

WHEN the tag job fails a tag THE tag job SHALL create no release for that tag.

- GIVEN a version tag whose notes cannot be read WHEN the job ends THEN the code host holds no release for it

### VRL-B13 One failure leaves the other tags their releases

WHEN the tag script fails a plugin ([VTG-B7](version-tags.spec.md)) or the tag job fails a tag THE tag job SHALL create the releases that VRL-B1 calls for in the version tags that did not fail.

- GIVEN two version tags of which the code host refuses the release of one WHEN the job runs THEN the other has its release
- GIVEN a plugin whose raised version has no change notes and another plugin whose raised version has its notes WHEN the job runs THEN the second has its tag and its release

### VRL-B14 A failed tag fails the job

WHEN the tag job has failed a tag THE tag job SHALL end as failed.

- GIVEN three version tags of which one fails WHEN the job ends THEN it has ended as failed
- GIVEN every version tag has its release WHEN the job ends THEN it has ended as passed

### VRL-B15 A release body from written release content

WHEN the tag job creates the release of an engine version whose tagged commit holds the written content `site/blog/releases/<version>.json` that names each note id in exactly one line, names no unknown id and has a summary THE tag job SHALL make the body of the first line of VRL-B3, the summary, the terms line when present, `## Highlights` as bullets, `## Things to do when you upgrade` as a numbered list whose items end with their ids in parentheses (the line `Nothing to do when you upgrade.` instead when there is none), `## All changes` with one `###` group per topic and one bullet per line ending with its id in parentheses, and the line `Full notes: ` and the link to the change notes file at the tag in `GITHUB_REPOSITORY`; otherwise, and for every other plugin, THE tag job SHALL make the body of VRL-B4 and VRL-B5, and for a content file that fails these rules also write one warning line to the error output naming the reason, and SHALL NOT fail the tag.

- GIVEN content with two upgrade items and two lines WHEN the release is created THEN the sections come in the order above, each id is once under `## All changes` and the last line is the link
- GIVEN content with `upgrade` empty WHEN the release is created THEN the body has the line `Nothing to do when you upgrade.` and no upgrade section
- GIVEN no content file, or a content file that names an id twice WHEN the release is created THEN the body is that of VRL-B4 and VRL-B5, and in the second case a warning line is written and the release is created

## Acceptance criteria

- VRL-AC1 (VRL-B1): In a scratch repository with a stand-in for the code host, a version tag that the run created and a version tag from an earlier run that has no release each get a release, and a version tag on a commit outside the head's history gets none
- VRL-AC2 (VRL-B2): The release of the version tag `a--v1.2.0` has the title `a 1.2.0`
- VRL-AC3 (VRL-B3): The first line of a body holds the first eight characters of the tagged commit's id and the path of the notes file read
- VRL-AC4 (VRL-B4): A body made from notes that hold entries of the five kinds in mixed order has the sections Added, Behaviour, Changed, Tightened and Executor in that order, and no section for a kind the notes do not hold
- VRL-AC5 (VRL-B5): Each entry of the notes is a line `- **id** subject: note` under the section of its kind, in the order of the notes file
- VRL-AC6 (VRL-B6): The stand-in for the code host records each release the job creates as published and not as a prerelease
- VRL-AC7 (VRL-B7): For a tag on an earlier commit whose notes differ from those at the head, the body is made from the notes at the tagged commit
- VRL-AC8 (VRL-B8): The release of a higher engine version that the job creates is marked Latest, and the releases of another plugin and of an older engine version that it creates are not
- VRL-AC9 (VRL-B9): A second run for the same head, and a run for a tag whose release a person wrote, create no release and send the code host no request that edits or deletes one
- VRL-AC10 (VRL-B10, VRL-B12): Change notes that are missing, empty, not valid JSON or without an entry fail the tag with a line that names the tag and the notes file, and the tag has no release afterwards
- VRL-AC11 (VRL-B11, VRL-B12): A refusal by the stand-in for the code host fails the tag with a line that names the tag and the refusal, and the tag has no release afterwards
- VRL-AC12 (VRL-B13): With one plugin whose raised version has no notes and two whose versions have, the two have their tags and their releases, and with the code host refusing the release of one of two tags, the other has its release
- VRL-AC13 (VRL-B14): A run in which a tag failed ends as failed, and a run in which no tag failed ends as passed
- VRL-AC14 (VRL-B15): The body of an engine release with consistent written content has the sections in the order of VRL-B15, each note id once under `## All changes`, the numbered upgrade list, the link, and with `upgrade` empty the line `Nothing to do when you upgrade.`
- VRL-AC15 (VRL-B15): With no content file, or with one that is not valid JSON, has no summary or names an id twice, the body is the dense form, and the invalid file adds one warning line and does not fail the tag
- VRL-AC16 (VRL-B15): The release of another plugin has the dense form though a content file of its version exists
