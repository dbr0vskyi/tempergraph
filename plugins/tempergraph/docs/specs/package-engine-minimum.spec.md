# Lowest engine of a workflow package

## Purpose

A workflow package may state the lowest engine version it needs, so that an engine older than that refuses to register, run or resume it before any spend, and the operator learns at once which engine is needed and how to get it. This spec owns the field `min_engine`, the refusal and its message, what `workflows list` and `update --check` show of a registered package whose need is above the engine's own version, and the limit that an engine which does not define the field cannot refuse on it.

## Depends on

- `durability-and-resume.spec.md`: a workflow that does not load refuses the resume (DUR-B23)
- `engine-cli.spec.md`: check before spend (CLI-B1)
- `engine-update.spec.md`: check is read-only (UPD-B6); report (UPD-B15); reconcile (UPD-B21); pin on breakage (UPD-B23); workflows verbs (UPD-B24)
- `engine-workflow-boundary.spec.md`: only declarations tell the engine about a package (EWB-B1)
- `overview.spec.md`: read-only verbs call no model (OVR-B15)
- `version-metadata.spec.md`: versions are semantic and compared as numbers (VER-B22)
- `workflow-package.spec.md`: interface levels (PKG-B6); engine manifest (PKG-B13); loading manifests and levels (PKG-B15)

## Does not own

- The compatibility state of a workflow against the engine (its range and its stamp), which never refuses a run: `version-metadata.spec.md`
- The interface level a package declares and the refusal of a level above the engine's: `workflow-package.spec.md`
- How a registered workflow is pinned to an older engine and when its pin clears: `engine-update.spec.md`
- The exit code of the refusal at `run`: `engine-cli.spec.md`
- The exit code of the refusal at `resume` and what `resume` reads before it: `durability-and-resume.spec.md`

## Behaviours

### PEM-B1 The field and its form

WHEN a package's `tempergraph.json` holds `min_engine`, the lowest engine version the package needs, THE engine SHALL refuse the package as `not_loaded: manifest`, naming the field, unless the value is a version of three whole numbers separated by dots with nothing else ([VER-B22](version-metadata.spec.md)).

- GIVEN `min_engine` `1.5.0` WHEN the package loads on an engine at 1.5.0 or above THEN it loads
- GIVEN `min_engine` `1.5`, `v1.5.0`, `1.5.0-rc1`, `>=1.5.0` or a number instead of a string WHEN the package loads THEN it is `not_loaded: manifest` and the finding names `min_engine`
- GIVEN a package whose `tempergraph.json` holds no `min_engine` WHEN it loads THEN it loads as a package that states no lowest engine

### PEM-B2 An older engine refuses the package

WHEN a package states `min_engine` above the engine's own version, the three parts compared as numbers, THE engine SHALL refuse to load it as `not_loaded: engine_too_old`, naming the stated version, the engine's version and the command `tempergraph update`, after the interface level check ([PKG-B6](workflow-package.spec.md)) and before importing anything ([PKG-B15](workflow-package.spec.md)).

- GIVEN an engine at 1.9.0 and a package stating 1.10.0 WHEN it loads THEN it is `not_loaded: engine_too_old`, the message names 1.10.0, 1.9.0 and `tempergraph update`, and nothing of the package was imported
- GIVEN an engine at 1.9.0 and a package stating 1.9.0 or 1.8.12 WHEN it loads THEN the engine's version refuses nothing
- GIVEN a package that states no `min_engine` WHEN it loads on any engine THEN the engine's version refuses nothing

### PEM-B3 Registration refuses it

WHEN `workflows register` is given a package that states `min_engine` above the engine's own version THE engine SHALL refuse it with exit 2 as `not-valid`, whose finding `engine_too_old` names the stated version, the engine's version and `tempergraph update`, and write no registry entry ([UPD-B24](engine-update.spec.md)).

- GIVEN a package stating a version above the engine's WHEN `workflows register` runs on it THEN it exits 2, the finding names both versions and `tempergraph update`, and the registry is as it was
- GIVEN a package stating the engine's own version WHEN `workflows register` runs on it THEN it is registered

### PEM-B4 A reconcile records it and keeps the entry

WHEN a reconcile or a `workflows reinstall` checks a registered package that states `min_engine` above the engine's own version THE engine SHALL record its entry as `not_loaded` with the reason `engine_too_old` and keep the entry ([UPD-B21](engine-update.spec.md)).

- GIVEN a cached plugin whose package states a version above the engine's WHEN the registry is reconciled THEN its entry is `not_loaded` with the reason `engine_too_old`
- GIVEN an entry recorded `ok` by a newer engine WHEN the registry is reconciled on this engine THEN it is `not_loaded` with the reason `engine_too_old` and is still in the registry
- GIVEN that entry WHEN the engine is updated to the stated version and the registry is reconciled THEN the entry is `ok`

### PEM-B5 Run and check refuse before spend

WHEN `run` or `run --check` is given a registered workflow whose package states `min_engine` above the engine's own version THE engine SHALL refuse the start before any session starts or file under the state root is written, naming the workflow, the stated version, the engine's version and `tempergraph update`, `run --check` printing the status `broken` with the reason `engine_too_old` ([CLI-B1](engine-cli.spec.md)).

- GIVEN a registered package stating a version above the engine's WHEN `run` is given a request for it THEN it refuses, names the workflow, both versions and `tempergraph update`, no session starts and no file under the state root is written
- GIVEN the same package WHEN `run --check` runs THEN it prints `broken` with the reason `engine_too_old` and a message that names both versions and `tempergraph update`, and creates nothing
- GIVEN a registered package stating the engine's own version WHEN `run --check` runs THEN the engine's version refuses nothing

### PEM-B6 The list shows the mismatch

WHEN `workflows list` prints a registered package THE engine SHALL give its row `min_engine` (the version the package states, null when it states none) and `engine_too_old` (true when that version is above the engine's own), and show in text, for a row whose `engine_too_old` is true, the stated version and the engine's own, reading only the registry and the manifest ([OVR-B15](overview.spec.md)).

- GIVEN an entry whose package states 1.6.0 on an engine at 1.5.0 WHEN `workflows list --json` runs THEN its row holds `min_engine` "1.6.0" and `engine_too_old` true, whatever `state` the entry last recorded
- GIVEN the same entry WHEN `workflows list` runs THEN its line names 1.6.0 and 1.5.0
- GIVEN an entry whose package states nothing, or states a version at or below the engine's WHEN `workflows list --json` runs THEN its row holds `engine_too_old` false

### PEM-B7 The update check shows what the update gives

WHEN `update --check` runs THE engine SHALL print, for each registered package that states `min_engine` above the engine's own version, a `workflow` line ([UPD-B15](engine-update.spec.md)) whose `min_engine` holds the stated version and whose `engine_update` is `gives` when the update would install an engine at or above it and `does_not_give` otherwise, the text saying the same in words, reading only the registry, the manifest and the plan ([UPD-B6](engine-update.spec.md)).

- GIVEN a registered package stating 1.6.0, an engine at 1.5.0 and an update that installs 1.6.0 WHEN `update --check --json` runs THEN its `workflow` line holds `min_engine` "1.6.0" and `engine_update` `gives`, and the text says the update gives the engine this package needs
- GIVEN the same package and an update that installs 1.5.2, or an engine already up to date WHEN `update --check` runs THEN the line holds `engine_update` `does_not_give` and the text says the update does not give it
- GIVEN a `workflow` line of any update report for a package that states nothing WHEN it is printed THEN its `min_engine` and `engine_update` are null

### PEM-B8 A pin stays

WHEN a registered package whose entry holds an engine pin ([UPD-B23](engine-update.spec.md)) states `min_engine` above the engine's own version THE engine SHALL leave the pin unchanged by a reconcile, the list and the update check, which show it beside the mismatch.

- GIVEN an entry pinned to engine 1.3.0 whose package states 1.6.0 on an engine at 1.5.0 WHEN the registry is reconciled THEN the entry still holds the pin to 1.3.0
- GIVEN that entry WHEN `workflows list --json` runs THEN its row holds the pin and `engine_too_old` true
- GIVEN that entry WHEN `update --check --json` runs THEN its `workflow` line holds the pin and `min_engine` "1.6.0"

### PEM-B9 An engine without the field only warns

WHEN an engine that does not define `min_engine` loads a package that states it THE engine SHALL load the package, take nothing from the field and warn `manifest-field-unknown`, as for any field no spec defines ([PKG-B13](workflow-package.spec.md), [EWB-B1](engine-workflow-boundary.spec.md)).

- GIVEN an engine that does not define `min_engine` and a package stating a version above that engine's own WHEN the package loads there THEN it loads and the engine warns `manifest-field-unknown`

### PEM-B10 Resume refuses it and says the thread is unchanged

WHEN `resume` names a thread of a workflow whose registered package states `min_engine` above the engine's own version THE engine SHALL refuse it as DUR-B23 says, naming the workflow, the stated version, the engine's version and `tempergraph update`, and saying that the thread is unchanged and can be resumed once the engine is updated.

- GIVEN a thread paused at a gate of a registered workflow whose package states a version above the engine's WHEN `resume` names it with a decision THEN it refuses, the message names the workflow, both versions and `tempergraph update` and says that the thread is unchanged, no session starts and the thread's files are as they were
- GIVEN that thread WHEN the engine's version reaches the stated one and `resume` names it with the same decision THEN the thread resumes as it would have before the refusal
- GIVEN a thread of a registered workflow whose package states the engine's own version, or none, WHEN `resume` names it THEN the engine's version refuses nothing

## Acceptance criteria

- PEM-AC1 (PEM-B1): A fixture package stating `min_engine` as a three-part version loads, a package with no `min_engine` loads, and each of `1.5`, `v1.5.0`, `1.5.0-rc1`, `>=1.5.0` and a number is `not_loaded: manifest` with a finding that names `min_engine`
- PEM-AC2 (PEM-B2): Fixture packages stating a version above the engine's, the engine's own and none are loaded: the first is `not_loaded: engine_too_old` with a message that names both versions and `tempergraph update` and with nothing imported, and the other two load
- PEM-AC3 (PEM-B3): `workflows register` on the above-version fixture exits 2 as `not-valid` with the finding `engine_too_old` and leaves the registry as it was, and on the equal-version fixture writes the entry
- PEM-AC4 (PEM-B4): A reconcile and a `workflows reinstall` over a registry that holds an entry for the above-version fixture record `not_loaded` with the reason `engine_too_old` and keep the entry, and a reconcile on an engine at the stated version records it `ok`
- PEM-AC5 (PEM-B5): `run` and `run --check` on a registered above-version fixture refuse with a message that names the workflow, both versions and `tempergraph update`, start no session and write no file under the state root, and `run --check` prints `broken` with the reason `engine_too_old` and creates nothing
- PEM-AC6 (PEM-B6): `workflows list` and `workflows list --json` over a fixture registry of a package above the engine's version, one at it and one with none give `engine_too_old` true for the first only, and the first's text line names both versions
- PEM-AC7 (PEM-B7): `update --check` and `update --check --json` over that registry give the above-version package a `workflow` line whose `engine_update` is `gives` for an update at or above its stated version and `does_not_give` for one below, the lines of a package that states nothing hold null in both keys, and the hash test of UPD-AC3 holds
- PEM-AC8 (PEM-B8): A fixture entry pinned to an older engine whose package states a version above the engine's keeps its pin through a reconcile, `workflows list` and `update --check`, each of which shows it
- PEM-AC9 (PEM-B9): A package manifest that holds a field no spec defines loads and is reported with `manifest-field-unknown`, which is how an engine without `min_engine` reads that field
- PEM-AC10 (PEM-B10): `resume` with a decision on a thread paused at a gate of a registered above-version fixture refuses with a message that names the workflow, both versions and `tempergraph update` and says that the thread is unchanged, starts no session and leaves the hash of the state root as it was; after the fixture states the engine's own version the same `resume` continues the thread, and a fixture that states the engine's own version or none refuses nothing
