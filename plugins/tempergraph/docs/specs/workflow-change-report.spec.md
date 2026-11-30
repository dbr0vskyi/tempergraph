# Workflow change report

## Purpose

The change report of a registered workflow says what changed in its package between the version the registry saw before its latest change and the version it sees now: the change-note entries the package keeps for each version in between, the revisions its outcome file went through, and the note files that could not be read. It is built from the registry entry and the package's own files, never from a copy of an older package, and building it reads files and writes nothing. Package owners and the people who run a workflow depend on it to read what a new version holds without another tool.

## Depends on

- `engine-update.spec.md`: the registry entry's `previous` (UPD-B25)
- `run-outcome.spec.md`: the revisions of `outcome.json` (OUT-B20)
- `version-metadata.spec.md`: the shape of a change-note entry (VER-B9)
- `workflow-package.spec.md`: a package's change notes (PKG-B27)

## Does not own

- What the registry records and when it records it: `engine-update.spec.md`
- What the upgrade check prints besides the report: `workflow-upgrade.spec.md`

## Behaviours

### WCR-B1 Change-note entries between two versions

WHEN the change report is built for a registry entry whose `previous.version` ([UPD-B25](engine-update.spec.md)) is lower than its `version` THE engine SHALL list the change-note entries of [VER-B9](version-metadata.spec.md)'s shape in the `changes/<version>.json` files ([PKG-B27](workflow-package.spec.md)) of the folder the entry's `path` names, for each version above `previous.version` and not above `version`, oldest version first and in file order within a version.

- GIVEN `previous.version` 0.1.0, `version` 0.3.0 and files for 0.1.0, 0.2.0, 0.3.0 and 0.4.0 WHEN the report is built THEN it lists the entries of 0.2.0 and then those of 0.3.0, and none of 0.1.0 or 0.4.0
- GIVEN `previous.version` 0.8.0, `version` 0.10.0 and files for 0.9.0 and 0.10.0 WHEN the report is built THEN the entries of 0.9.0 come first
- GIVEN a file of the range that holds an object with no `id` among its entries WHEN the report is built THEN that object is not listed and the other entries are

### WCR-B2 Outcome revision notes between two revisions

WHEN the change report lists the change-note entries of a range (WCR-B1) THE engine SHALL also list, oldest first, the `revisions` entries of the `outcome.json` in that folder ([OUT-B20](run-outcome.spec.md)) whose `revision` is above `previous.outcome_revision` and not above the registry entry's `outcome_revision`, each with its `note`, and SHALL list none when `previous.outcome_revision` is null.

- GIVEN `previous.outcome_revision` 31, `outcome_revision` 34 and revisions 30 to 35 WHEN the report is built THEN it lists revisions 32, 33 and 34 with their notes
- GIVEN `previous.outcome_revision` null WHEN the report is built THEN it lists no revision
- GIVEN a revision entry with no `note` WHEN the report is built THEN it is listed with `note` null

### WCR-B3 Note files that could not be read are named

WHEN the change report lists the change-note entries of a range (WCR-B1) and the file `changes/<version>.json` of the registry entry's `version` does not exist, or a file of the range is not valid JSON, THE engine SHALL name each such file under `missing` by its path in the folder, list what it could read and leave the exit code of the verb that shows the report as it would be without the report.

- GIVEN `previous.version` 0.1.0, `version` 0.3.0 and only `changes/0.2.0.json` WHEN the report is built THEN `missing` names `changes/0.3.0.json` and the entries of 0.2.0 are listed
- GIVEN a `changes/0.2.0.json` in the range that is not valid JSON WHEN the report is built THEN `missing` names it and the entries of the other files are listed

### WCR-B4 A version that did not rise lists no notes

WHEN the change report is built for a registry entry whose `previous.version` is equal to its `version`, or higher, THE engine SHALL list no change-note entry and no revision and give the `reason` `version-not-moved` for equal versions, whatever the `workflow_version` says, and `version-lowered` for a higher `previous.version`.

- GIVEN `previous.version` 0.2.0, `version` 0.2.0 and another `workflow_version` WHEN the report is built THEN nothing is listed and `reason` is `version-not-moved`
- GIVEN `previous.version` 0.3.0 and `version` 0.2.0 WHEN the report is built THEN nothing is listed and `reason` is `version-lowered`

### WCR-B5 The report as JSON

WHEN a verb prints the change report as JSON THE verb SHALL print one object with the keys `previous_version`, `version`, `entries`, `revisions`, `missing` and `reason`, each element of `entries` with the keys `version`, `id`, `kind`, `breaking` and `subject`, each of `revisions` with `revision`, `at`, `origin` and `note`, `missing` a list of paths and `reason` null when notes could be listed.

- GIVEN a report with two entries, one revision and no missing file WHEN it is printed as JSON THEN the object holds exactly those six keys and `reason` is null

### WCR-B6 The report as text

WHEN a verb prints the change report as text THE verb SHALL print the previous and the current version, one line for each entry with its `id`, `kind`, whether it is `breaking` and its `subject`, one line for each revision with its number and `note`, one line for each path in `missing`, and, when `reason` is set, one line saying that no notes are listed because the version did not move, or went down.

- GIVEN a report whose `reason` is `version-not-moved` WHEN it is printed as text THEN a line says that no notes exist because the version did not move
- GIVEN a report with one entry WHEN it is printed as text THEN a line names the entry's `id`, `kind`, `breaking` and `subject`

## Acceptance criteria

- WCR-AC1 (WCR-B1): A fixture registry entry with `previous.version` 0.1.0 and `version` 0.3.0 over a package with change-note files for 0.1.0, 0.2.0, 0.3.0 and 0.4.0 gives a report that lists the entries of 0.2.0 and then those of 0.3.0 and none of the others, and a range from 0.8.0 to 0.10.0 lists the entries of 0.9.0 before those of 0.10.0
- WCR-AC2 (WCR-B2): With revisions 30 to 35, `previous.outcome_revision` 31 and `outcome_revision` 34 the report lists revisions 32, 33 and 34 with their notes, and with a null `previous.outcome_revision` it lists none
- WCR-AC3 (WCR-B3): A range whose file for `version` is absent, and a range with a file that is not valid JSON, each name the file under `missing`, list the entries of the other files and leave the exit code of the verb unchanged
- WCR-AC4 (WCR-B4): Equal versions under another `workflow_version` give `version-not-moved` and a higher `previous.version` gives `version-lowered`, each with no entry and no revision listed
- WCR-AC5 (WCR-B5, WCR-B6): The JSON form is tested against a schema with the keys of WCR-B5, and the text form of a report with entries, revisions, a missing file and a reason holds the lines of WCR-B6
- WCR-AC6 (WCR-B1, WCR-B2): A package registered at one version and then replaced by a copy two versions later, with two change-note files and three new outcome revisions, gives a report that lists the entries of both files and the three revision notes
