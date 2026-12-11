# Package neutrality

Kind: architecture

## Purpose

A workflow package is installed on repositories other than the one it was written in, so the text it gives a model and the checks it runs hold no name from any one of them. The package's own documents may name the package's own specs. What no prompt, judge brief, rule file, check or test fixture of the package names is a spec, a decision record, a behaviour id or a folder of a repository the workflow runs on. Whoever installs the package on a repository, and whoever builds it inside one, depend on it. Part of the [overview](overview.spec.md).

## Behaviours

### PNT-B1 The package's prompts, briefs, rule files, checks and fixtures name no repository's documents

WHEN a prompt, a judge brief, a rule file, a check or a test fixture of the package is read THE package SHALL name in it no spec, decision record, behaviour id or folder that belongs to a repository the workflow runs on and not to the package, other than the overview spec's path and the document folders the documents rule names.

- GIVEN a prompt that names docs/specs/overview.spec.md, a file that every repository using the workflow holds WHEN the package's suite runs THEN the suite does not fail for the prompt
- GIVEN a prompt, brief, rule file, check or fixture that names a spec path or a behaviour id that belongs to a repository outside the package WHEN the suite runs THEN the suite fails and names the file

## Acceptance criteria

- PNT-AC1 (PNT-B1): The package's suite fails and names the file for a prompt, judge brief, rule file, check or test fixture that names a spec path or a behaviour id of a repository outside the package, and does not fail for a file that names only the overview spec's path or the document folders the documents rule names
