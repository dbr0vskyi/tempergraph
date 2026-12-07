# Engine identity in reports

## Purpose

The reports that the engine's verification commands print as JSON say which engine made them: its build and the folder it was imported from. A reader of a report can then tell a result of the engine that a repository carries from a result of an engine installed elsewhere. Workflow owners and the programs that read these reports depend on it.

## Depends on

- `version-metadata.spec.md`: the engine version and the engine source digest (VER-B7)
- `command-run-environment.spec.md`: the folders a command run puts first on the Python import path (CRE-B3)
- `blueprint-and-scaffold.spec.md`: the verb `author verify` and its JSON report (SCF-B18)
- `workflow-upgrade.spec.md`: the verb `upgrade-check` and its alias (WUP-B10)

## Does not own

- The rungs, findings and other fields of the report of `author verify`: `blueprint-and-scaffold.spec.md`
- The plan, the checks and the other fields of the report of `upgrade-check`: `workflow-upgrade.spec.md`
- The engine and build that a thread's status row names: `durability-and-resume.spec.md`

## Behaviours

### EID-B1 The build label names the code that runs

WHEN a report of the engine names the build that made it THE engine SHALL write the build label: the engine's version, a hyphen and the first 12 hexadecimal characters of the digest of the source that the running engine was imported from ([VER-B7](version-metadata.spec.md)), or the version alone when that digest cannot be computed.

- GIVEN an engine of version `1.2.3` whose source digest begins `0123456789ab` WHEN a report names its build THEN the label is `1.2.3-0123456789ab`
- GIVEN an installed engine whose Python import path has a copy of the engine's source in front WHEN a report names its build THEN the label holds the copy's version and digest, not the installed engine's
- GIVEN an engine whose source digest cannot be computed WHEN a report names its build THEN the label is its version alone

### EID-B2 The source names the folder the engine was imported from

WHEN a report of the engine names where the running engine was imported from THE engine SHALL write the folder that holds its `tempergraph` package: relative to the folder the command was started in, with `/` as separator and no leading `./` or trailing `/`, when it lies inside that folder, and `installed` otherwise.

- GIVEN a command started in a workspace whose engine is imported from the folder `vendor/engine/src` of the workspace WHEN a report names the source THEN it reads `vendor/engine/src`
- GIVEN a command started in a workspace whose engine is installed outside the workspace WHEN a report names the source THEN it reads `installed`

### EID-B3 The reports of `author verify` and `upgrade-check` carry both

WHEN `tempergraph author verify` ([SCF-B18](blueprint-and-scaffold.spec.md)) with `--json`, or `tempergraph upgrade-check`, the same as `upgrade --check` ([WUP-B10](workflow-upgrade.spec.md)), prints its JSON report THE engine SHALL include in the report `engine`, the build label (EID-B1), and `source` (EID-B2), whether the report passes, fails or is refused.

- GIVEN a workflow that passes WHEN `author verify --json` runs THEN the report holds `engine` and `source`
- GIVEN a workflow that `upgrade-check` fails or refuses WHEN it prints its JSON report THEN the report holds `engine` and `source`
- GIVEN `author verify --json` started by a command run whose `python_path` ([CRE-B3](command-run-environment.spec.md)) names a folder of the workspace that holds a copy of the engine's source WHEN it prints its report THEN `source` is that folder, written relative to the workspace

## Acceptance criteria

- EID-AC1 (EID-B1): In an offline test, the build label of an engine whose source digest is known is its version, a hyphen and the first 12 hexadecimal characters of the digest, that of an installed engine with a copy of the engine's source first on its Python import path is the copy's version and digest and not the installed engine's, and that of an engine whose digest cannot be computed is its version alone
- EID-AC2 (EID-B2): The source of an engine imported from a folder inside the working folder reads that folder relative to it, with `/` as separator and no leading `./` or trailing `/`, and the source of an engine imported from a folder outside the working folder reads `installed`
- EID-AC3 (EID-B3): An engine fixture runs `author verify --json` with `python_path` set to a copy of the engine's source in the workspace and reads that folder back from `source`, and `author verify --json` and `upgrade-check` print `engine` and `source` for a passing workflow, a failing one and a refused one
