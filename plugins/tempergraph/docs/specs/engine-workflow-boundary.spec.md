# Engine and workflow package boundary

Kind: architecture

## Purpose

The engine runs workflows it has never seen: it learns about a workflow package only from what the package declares, holds no identifier a package declares, and takes a workflow's need only as a mechanism any other workflow can use. The reasons are in [ADR `the-engine-names-no-workflow`](../adr/the-engine-names-no-workflow.adr.md). A package declares itself in its manifests, its workflow declaration and the files of its layout ([PKG](workflow-package.spec.md)); a found package is a folder under the repository's `plugins` folder that holds an engine manifest ([PKG-B13](workflow-package.spec.md)). An identifier is a name or word that those declarations introduce. This spec owns what the engine may know of a package, the identifiers it holds none of, the checks that prove it, and the approaches the engine follows when a workflow asks for a change (a mechanism that reads declarations and that a second workflow can use; a package's own check, script, prompt or rule file for what only that package needs) and avoids (a copy of a declared identifier, a list of packages typed in a check, a branch or hook behind a name check, an option, field or key named for a declared identifier).

## Depends on

- `durability-and-resume.spec.md`: the fields of the status document (DUR-B11)
- `finalizer-contract.spec.md`: the settings a finalizer receives (FIN-B12)
- `run-settings-and-overrides.spec.md`: the option that sets a declared setting (RST-B7)
- `workflow-package.spec.md`: layout (PKG-B11); engine manifest (PKG-B13); build (PKG-B17); callables (PKG-B20)

## Does not own

- What a workflow may declare and what is refused before a run: `workflow-model.spec.md`
- The layout of a package, how the engine loads it and what a package may import of the engine: `workflow-package.spec.md`
- How a declared setting is set, resolved and read: `run-settings-and-overrides.spec.md`

## Behaviours

### EWB-B1 Only declarations tell the engine about a package

WHEN the engine needs to know what a workflow package is or does THE engine SHALL take it only from what the package declares ([PKG-B11](workflow-package.spec.md), [PKG-B13](workflow-package.spec.md), [PKG-B17](workflow-package.spec.md)).

- GIVEN a package whose workflow name, settings, units, outcome words and artifact names no engine file holds WHEN it is listed, validated and started THEN the engine reads each of them from the package's declarations
- GIVEN a manifest field that no spec defines WHEN the package loads THEN the engine takes nothing from the field and warns `manifest-field-unknown`

### EWB-B2 The engine holds no identifier a package declares

WHEN a found package declares an identifier (a package or workflow name, a setting name, an outcome word, a unit name or an artifact name) THE engine SHALL hold no copy of it: no source file, skill or test contains the package's or workflow's name, no string literal of its source equals another identifier of the package or a setting's key (`settings.` and its name), and no option of its command line equals one once its leading dashes are dropped, `-` and `_` read alike.

- GIVEN a source file that branches on the name of a found package WHEN the engine's source is read THEN the engine holds a copy of that name
- GIVEN a string literal of a source file, or an option of the command line without its leading dashes, equal to a setting name that a found package declares WHEN the source is read THEN the engine holds a copy of it
- GIVEN a declared setting name that occurs only as a word of a comment or of a longer docstring in a source file WHEN the source is read THEN the engine holds no copy of it

### EWB-B3 Checks read identifiers from the packages found

WHEN the engine's suite checks the engine against the identifiers that packages declare THE suite SHALL take them from the packages found in the repository when it runs, never from a list typed in a test.

- GIVEN a package added under the `plugins` folder that declares a setting WHEN the suite runs THEN the engine is checked against that setting and no test is edited
- GIVEN a package removed from the `plugins` folder WHEN the suite runs THEN its identifiers are not checked

### EWB-B4 A copy of a setting fails the suite

WHEN a string literal of the engine's source, or an option of its command line, is a copy of a setting that a found package declares THE engine's suite SHALL fail the check and name the file, the line and the setting of each such site.

- GIVEN a folder of source files holding a string literal equal to a declared setting's name, a literal equal to its key and an option of that name WHEN the suite checks it as the engine's source THEN the check fails and names each of the three sites with its file, its line and the setting
- GIVEN the same folder without those three WHEN the suite checks it THEN the check passes

### EWB-B5 A package that cannot be loaded fails the check

WHEN a package found in the repository cannot be loaded THE engine's suite SHALL fail the check of the engine's source against the settings that packages declare and name the package.

- GIVEN a found package whose declaration raises when it is imported WHEN the suite runs the check THEN the check fails and names that package
- GIVEN the same package after its declaration is repaired WHEN the suite runs the check THEN the check reads the package's settings

### EWB-B6 A need becomes a mechanism any workflow can use

WHEN a workflow needs the engine to do something it does not do THE engine SHALL add it as a mechanism that reads what packages declare, so that a second workflow gets the same behaviour by declaring the same kind of thing under names of its own, with no edit of the engine.

- GIVEN a workflow whose finalizer needs a value chosen when a run starts WHEN the engine takes the need THEN the value is a setting the package declares, set with `--set` ([RST-B7](run-settings-and-overrides.spec.md)) and read from the finalizer's context ([FIN-B12](finalizer-contract.spec.md)), and the start command and the status document ([DUR-B11](durability-and-resume.spec.md)) gain no option or field named for it
- GIVEN a second workflow that declares a setting under another name WHEN a run of it starts THEN `--set` sets it and its finalizer reads it, with no change to the engine
- GIVEN a need that a branch on one package's name would meet WHEN the engine takes it THEN it is met by a declaration that every package can make

### EWB-B7 A need only one workflow could use stays in its package

WHEN a need cannot be stated without naming one workflow, or only one workflow could use it, THE engine SHALL leave it to that package's own check, script, prompt or rule file.

- GIVEN a workflow that needs a rule only its own artifacts can meet WHEN the engine takes the need THEN the rule is a check the package declares ([PKG-B20](workflow-package.spec.md)) and no engine file holds it
- GIVEN a second workflow with artifacts of its own and a rule of its own WHEN the engine takes the need THEN that package declares its own check and the engine is unchanged

## Acceptance criteria

- EWB-AC1 (EWB-B1): A fixture package whose workflow name, settings, units, outcome words and artifact names no engine file holds is listed, validated and started by the engine, which reads each of them from the package's declarations
- EWB-AC2 (EWB-B2): No source file or skill of the engine contains the name of a package found in the repository or of its workflow, `-` and `_` read alike
- EWB-AC3 (EWB-B2): No string literal of an engine source file equals the name or the key of a setting that a package found in the repository declares, and no option of the engine's command line, once its leading dashes are dropped, equals the name
- EWB-AC4 (EWB-B4): A fixture folder of source files that holds a string literal equal to a fixture package's setting name, a literal equal to its key and an option of that name fails the check and names the file, the line and the setting of each of the three, and the same folder without them passes the check, whatever the repository's own packages declare
- EWB-AC5 (EWB-B3): On a fixture `plugins` folder that holds one package and then two, the check reads the identifiers of the one and then of the two, with no edit of any test
- EWB-AC6 (EWB-B5): On a fixture `plugins` folder that holds a package that cannot be loaded, the check fails and names that package
- EWB-AC7 (EWB-B6): Two fixture workflows that declare a setting under different names each have their value set with `--set` and read by their finalizers
- EWB-AC8 (EWB-B7): Two fixture workflows, one that declares a check of its own for a rule the other lacks and one that declares none, each decide their gates by their own declarations on the same engine

## Open questions

- Not built yet: a check that the engine holds no outcome word a package declares. The loop's reading of a finalizer's recorded outcome compares it with a word that packages declare, beside the engine's own `error` and `invalid` (`plugins/tempergraph/engine/src/tempergraph/improve/causes.py` line 384; FRC-B3, FIN-B8). Tracked in issue #308. Owner: engine owner.
- Not built yet: a check that the engine holds no unit name a package declares. No test compares the engine with unit names, and no place that holds one is known. Tracked in issue #309. Owner: engine owner.
- Not built yet: a check that the engine holds no artifact name a package declares. No test scans for artifact names, and no place that holds one is known. Tracked in issue #310. Owner: engine owner.
- Not met yet: EWB-B2 for the engine's tests. EWB-AC2 and the tests that carry its id reach every source file and every skill file of the engine; no criterion reaches its tests. `plugins/tempergraph/engine/tests/test_version_places.py` (lines 183-185 and 203) and `plugins/tempergraph/engine/tests/test_spec_form.py` (line 99) type the names of packages and workflows, and other test files use them as sample data. Tracked in issue #311. Owner: engine owner.
