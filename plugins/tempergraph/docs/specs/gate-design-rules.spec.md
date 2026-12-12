# Gate design rules

## Purpose

The gate design rules are the versioned rules of how a gate is built: what a check criterion is for, how many criteria one judge decides, which criteria a judge is shown, and which criteria state something no run can meet or miss. The engine keeps them as data, one record for each rule under one version of the set, renders them for the authoring skill and for the improvement loop's proposer, and tests the five that a program can decide in the [workflow audit](workflow-audit.spec.md), each as a rule of the audit's [catalog](audit-rule-catalog.spec.md) reported at `info`. A rule that only a reader can decide stays in the set as guidance and is no audit rule. A workflow can ignore an audit rule with a reason and cannot add or change one.

## Depends on

- `audit-rule-catalog.spec.md`: the rule record (ARC-B6)
- `check-contract-and-command-runs.spec.md`: a mechanical criterion that the check decides is not graded by the judge (CHK-B2)
- `contracts.spec.md`: a criterion's fields (CON-B7, CON-B16)
- `engine-workflow-boundary.spec.md`: the identifiers a package declares (EWB-B2, EWB-B3)
- `judge-and-verdict.spec.md`: the criteria a judge's prompt lists (JDG-B12)
- `run-outcome.spec.md`: verifier classes (OUT-B10); the outcome gate (OUT-B15)
- `workflow-audit.spec.md`: the exit code (AUD-B9); ignores (AUD-B14); the promote check (AUD-B16)
- `workflow-authoring.spec.md`: the authoring skill (AUT-B17)
- `workflow-upgrade.spec.md`: the upgrade stamp's audit check (WUP-B12)

## Does not own

- The fields of a criterion and their values: `contracts.spec.md`
- The fields of a criterion in the outcome file: `run-outcome.spec.md`
- The audit's rule record, rank and order: `audit-rule-catalog.spec.md`
- The audit report, its exit code and its ignores: `workflow-audit.spec.md`
- How a judge's prompt lists criteria: `judge-and-verdict.spec.md`
- What the proposer's prompt holds besides the rules, and the proposal record's other fields: `proposer-brief.spec.md`

## Behaviours

### GDR-B1 A rule is one record

WHEN the engine holds the gate design rules THE engine SHALL keep each rule as one record with `id` (a stable kebab-case slug), `sentence` (the rule in one sentence), `test` (one sentence saying how to tell that a gate breaks the rule) and, for a rule a program can decide, `audit_rule` (the id of the audit rule that applies the test).

- GIVEN a rule that only a reader can decide WHEN its record is read THEN it holds `id`, `sentence` and `test` and no `audit_rule`
- GIVEN a rule that the audit decides WHEN its record is read THEN `audit_rule` is the id of a rule of the audit's rule catalog ([ARC-B6](audit-rule-catalog.spec.md))

### GDR-B2 The set has one version

WHEN the engine holds the gate design rules THE engine SHALL give the set one `version`, a whole number from 1.

- GIVEN the shipped set WHEN it is read THEN it holds one version, a whole number of at least 1

### GDR-B3 An id is never reused

WHEN a record of the set holds an id that another record holds, or that the set lists as retired (the id of a rule that left the set), THE engine's suite SHALL fail and name the id.

- GIVEN two records that hold one id WHEN the suite checks the set THEN it fails and names the id
- GIVEN a set that lists an id as retired and a record that holds that id WHEN the suite checks the set THEN it fails and names the id
- GIVEN a set whose records hold different ids and none retired WHEN the suite checks the set THEN it passes

### GDR-B4 A change of rules needs a new version

WHEN the records of the set differ from the records that its version was given for THE engine's suite SHALL fail and name the set.

- GIVEN a set at version 3 whose rule sentence was reworded and whose version is still 3 WHEN the suite checks the set THEN it fails and names the set
- GIVEN the same rewording and the version 4 given to the reworded records WHEN the suite checks the set THEN it passes

### GDR-B5 No record names a package's thing

WHEN a record of the set holds a name that a package found in the repository declares for a workflow, a unit, a criterion or an artifact THE engine's suite SHALL fail and name the record and the name ([EWB-B2](engine-workflow-boundary.spec.md), [EWB-B3](engine-workflow-boundary.spec.md)).

- GIVEN a package that declares a unit under a made-up name and a record whose sentence holds that name WHEN the suite checks the set THEN it fails and names the record and the name
- GIVEN the same package and records that hold none of its declared names WHEN the suite checks the set THEN it passes

### GDR-B6 The rules are rendered from the records

WHEN the engine renders the gate design rules THE engine SHALL produce one text from the records alone: the set's version, then for each rule in record order its id, sentence and test and, when it has one, its audit rule.

- GIVEN a set at version 3 of two rules WHEN it is rendered THEN the text states version 3 and lists both rules with id, sentence and test in record order
- GIVEN a record that holds an `audit_rule` WHEN the set is rendered THEN that rule's entry names the audit rule
- GIVEN one set WHEN it is rendered twice THEN the two texts are equal

### GDR-B7 The authoring skill is given the rules

WHEN the authoring skill ([AUT-B17](workflow-authoring.spec.md)) reads its reference of the gate design rules THE engine SHALL keep that reference equal to the text that GDR-B6 renders for the set in force.

- GIVEN a set at version 3 WHEN the skill's reference is read THEN it states version 3 and lists every rule of the set
- GIVEN a rule sentence reworded and the reference not rendered again WHEN the engine's suite runs THEN it fails and names the reference

### GDR-B8 The gates the rules read

WHEN the audit applies a gate design rule THE audit SHALL read the gate of each unit, and the outcome gate ([OUT-B15](run-outcome.spec.md)) as the gate of the unit `outcome` with the outcome's final criteria and with a judge when a final criterion declares `verified_by: judge`.

- GIVEN a final criterion that declares `about_package: true` WHEN the audit applies the rules THEN its finding is on the unit `outcome`
- GIVEN a unit whose gate lists a criterion that declares `about_package: true` WHEN the audit applies the rules THEN its finding is on that unit

### GDR-B9 A check criterion

WHEN the audit reads a criterion of a gate THE audit SHALL count it a check criterion when it is `mechanical` ([CON-B7](contracts.spec.md)) or declares `verified_by: check` ([OUT-B10](run-outcome.spec.md)).

- GIVEN a criterion that is `mechanical` and one that declares `verified_by: check` WHEN the audit reads them THEN both are check criteria
- GIVEN a criterion that is not `mechanical` and declares `verified_by: judge` WHEN the audit reads it THEN it is no check criterion

### GDR-B10 A criterion of the judge's own

WHEN the audit reads the criteria of a gate that has a judge THE audit SHALL count as the judge's own each criterion that is no check criterion and does not declare `verified_by: person` or `verified_by: none`.

- GIVEN a gate with a judge and criteria that declare `verified_by: judge`, `verified_by: person`, `verified_by: none` and `verified_by: check` WHEN the audit reads them THEN only the first is the judge's own
- GIVEN a criterion that declares no `verified_by` and is not `mechanical` WHEN the audit reads it in a gate with a judge THEN it is the judge's own

### GDR-B11 A check criterion with no consumer

WHEN the definition layer runs THE audit SHALL fire `check-criterion-no-consumer` (C1, info/high, `check_no_consumer`) on the unit of each gate that lists a check criterion whose `consumer` ([CON-B16](contracts.spec.md)) is absent or made only of spaces, naming the criterion.

- GIVEN a `mechanical` criterion that declares no `consumer` WHEN the audit runs THEN the rule fires on its unit naming the criterion
- GIVEN a `mechanical` criterion that declares `consumer` as a text that names a later step WHEN the audit runs THEN the rule does not fire
- GIVEN a criterion that declares `verified_by: judge` and no `consumer` WHEN the audit runs THEN the rule does not fire

### GDR-B12 A check criterion that matches prose

WHEN the definition layer runs THE audit SHALL fire `check-criterion-matches-prose` (C1, info/medium, `check_matches_prose`) on the unit of each gate that lists a check criterion that declares `check_reads: prose`, naming the criterion.

- GIVEN a check criterion that declares `check_reads: prose` WHEN the audit runs THEN the rule fires on its unit naming the criterion
- GIVEN a check criterion that declares `check_reads: field` WHEN the audit runs THEN the rule does not fire
- GIVEN a check criterion that declares no `check_reads` WHEN the audit runs THEN the rule does not fire

### GDR-B13 A judge with too many criteria of its own

WHEN the definition layer runs THE audit SHALL fire `judge-own-criteria-over-limit` (C1, info/high, `judge_overloaded`) once on the unit of each gate whose judge has more than 5 criteria of its own, blockers and warnings alike, with their number and ids in its evidence.

- GIVEN a judge with 6 criteria of its own WHEN the audit runs THEN the rule fires once on its unit with the number 6 in its evidence
- GIVEN a judge with 5 criteria of its own and 4 check criteria WHEN the audit runs THEN the rule does not fire

### GDR-B14 A judge shown a criterion it cannot decide

WHEN the definition layer runs THE audit SHALL fire `judge-shown-check-criterion` (C1, info/high, `judge_shown_check_criterion`) on the unit of each gate that has a judge and lists a check criterion, naming the criterion.

- GIVEN a gate with a judge and a `mechanical` criterion, which the judge's prompt lists only when the check does not decide it ([JDG-B12](judge-and-verdict.spec.md), [CHK-B2](check-contract-and-command-runs.spec.md)) WHEN the audit runs THEN the rule fires on its unit naming the criterion
- GIVEN a gate with a check, no judge and a `mechanical` criterion WHEN the audit runs THEN the rule does not fire
- GIVEN a gate with a judge whose criteria all declare `verified_by: judge` WHEN the audit runs THEN the rule does not fire

### GDR-B15 A criterion about the package itself

WHEN the definition layer runs THE audit SHALL fire `criterion-about-the-package` (C1, info/high, `criterion_about_package`) on the unit of each gate that lists a criterion that declares `about_package: true`, naming the criterion.

- GIVEN a criterion that declares `about_package: true` WHEN the audit runs THEN the rule fires on its unit naming the criterion
- GIVEN a final criterion of the outcome that declares `about_package: true` WHEN the audit runs THEN the rule fires on the unit `outcome`
- GIVEN criteria that declare no `about_package` WHEN the audit runs THEN the rule does not fire

### GDR-B16 A finding of these rules is only information

WHEN the audit reports a finding of an audit rule that a record of the set names THE audit SHALL give it severity `info`, below every `--fail-on` level ([AUD-B9](workflow-audit.spec.md)), the promote check ([AUD-B16](workflow-audit.spec.md)) and the upgrade stamp's audit check ([WUP-B12](workflow-upgrade.spec.md)).

- GIVEN a workflow whose criteria break all five rules WHEN `audit --fail-on warning` runs THEN it exits 0 and each of those findings has severity `info`
- GIVEN the same workflow WHEN `audit --all` runs THEN the findings are listed, ranked after every `error` and `warning` ([AUD-B12](workflow-audit.spec.md))

### GDR-B17 A package can ignore one of these rules

WHEN a package's `audit.ignore` names an audit rule that a record of the set names, with a reason, THE audit SHALL count that rule's findings as ignored and show them only under `--all` ([AUD-B14](workflow-audit.spec.md)).

- GIVEN an entry that names `judge-own-criteria-over-limit` with a reason WHEN the audit runs THEN its finding is counted as ignored and is shown only under `--all`
- GIVEN an entry whose `until` was yesterday WHEN the audit runs THEN the finding shows again

### GDR-B18 No rule of the set refuses a workflow

WHEN a workflow breaks a rule of the set THE engine SHALL validate the workflow and start its runs as it would if it broke none.

- GIVEN a valid workflow whose criteria break all five rules WHEN it is validated THEN validation reports nothing that the same workflow with its criteria mended would not report
- GIVEN the same workflow WHEN a run is started with a scripted check and judge and resumed at its pause THEN the run ends in the same state as a run of the mended workflow

## Acceptance criteria

- GDR-AC1 (GDR-B1, GDR-B2, GDR-B3): A schema test over the shipped set finds in every record an `id`, a `sentence` and a `test`, in every `audit_rule` the id of a rule of the audit's catalog, and one version of at least 1; a set with two records of one id and a set with a record that holds a retired id each fail the suite's check and name the id
- GDR-AC2 (GDR-B4): A set whose rule sentence was reworded with its version left as it was fails the suite's check and names the set, and the same set with a new version given to the reworded records passes
- GDR-AC3 (GDR-B5): Against a plugins folder whose package declares a workflow, a unit, a criterion and an artifact under made-up names, a set whose records hold those names fails the check and names each record and name, a set that holds none passes, and the shipped set passes against the packages found in the repository
- GDR-AC4 (GDR-B6, GDR-B7): The rendering of a set at version 3 states the version and lists each rule in record order with its id, sentence, test and audit rule, two renderings of one set are equal, and the authoring skill's reference of the rules is equal to the rendering of the shipped set
- GDR-AC5 (GDR-B9, GDR-B10): A gate whose judge has six judged criteria, one `mechanical` criterion, one that declares `verified_by: check`, one that declares `verified_by: person` and one that declares `verified_by: none` leaves `check-criterion-no-consumer` on exactly the two check criteria and `judge-own-criteria-over-limit` with the number 6 in its evidence
- GDR-AC6 (GDR-B8): An outcome whose final criteria include one that declares `verified_by: check` with no `consumer` and one that declares `about_package: true` leaves `check-criterion-no-consumer` and `criterion-about-the-package`, each on the unit `outcome`, while a unit's gate leaves its findings on that unit
- GDR-AC7 (GDR-B11, GDR-B12, GDR-B13, GDR-B14, GDR-B15): One workflow that breaks each of the five rules and one that breaks none, audited on the definition layer, leave exactly one finding of each rule on the unit and the criterion that break it (the judge's count on the judge's unit) and no finding of the five, respectively
- GDR-AC8 (GDR-B16, GDR-B17, GDR-B18): The workflow that breaks all five rules, audited with `--fail-on warning` and with `--fail-on error`, exits 0 and gives each of those findings severity `info`; an `audit.ignore` entry with a reason for each of the five marks that rule's findings ignored; and the workflow validates, starts and resumes through the engine's start and resume verbs with a scripted check and judge to the same final state as the workflow that breaks none
