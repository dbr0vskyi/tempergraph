# Gate design rules, version 1

## check-criterion-states-its-consumer

- Rule: A check criterion states the consumer that reads its result, so a check no one reads is not kept.
- Test: A criterion that is `mechanical` or declares `verified_by: check` has a `consumer` that holds text other than spaces.
- Audit rule: check-criterion-no-consumer

## check-criterion-reads-a-field

- Rule: A check criterion reads a structured field where one exists and does not match prose.
- Test: A check criterion that declares `check_reads: prose` breaks the rule; one that declares `check_reads: field` or none does not.
- Audit rule: check-criterion-matches-prose

## judge-decides-few-criteria

- Rule: A judge decides at most 5 criteria of its own, blockers and warnings alike.
- Test: Count the criteria of a gate with a judge that are no check criterion and do not declare `verified_by: person` or `verified_by: none`; more than 5 breaks the rule.
- Audit rule: judge-own-criteria-over-limit

## judge-is-shown-only-what-it-decides

- Rule: A judge is not listed a check criterion, because the check decides it and the judge can only repeat the check's finding.
- Test: A gate that has a judge and lists a check criterion breaks the rule; a gate with a check and no judge does not.
- Audit rule: judge-shown-check-criterion

## criterion-is-about-the-work

- Rule: A criterion states something a run can meet or miss and is not about the package that holds the workflow.
- Test: A criterion that declares `about_package: true` breaks the rule; one that declares none does not.
- Audit rule: criterion-about-the-package
