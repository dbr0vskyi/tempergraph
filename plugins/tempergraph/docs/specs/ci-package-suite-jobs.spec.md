# CI jobs for a workflow package's suite

## Purpose

The repository's CI runs each workflow package's whole-suite command as a run on the machine does, so that the CI's result for it can stand for the machine's. Such a command is an entry of `test_file_commands` in the repository's file of commands whose folder is a workflow package. This spec owns what a job of such a command runs and imports, on which events and Python versions it runs, how the command's tests are shared out between jobs, and the agreement of these jobs with the file of commands. Contributors depend on it.

## Depends on

- Outside: pytest, whose command line and configuration files the jobs use
- Outside: the code host's CI service, which runs the repository's CI workflow file on a push, a pull request or a manual dispatch

## Does not own

- Which commands the CI answers, the jobs it reads for them and what it answers: `ci-suite-results.spec.md`
- How `--shard` splits the engine's suite: `test-suite.spec.md`

## Behaviours

### CPJ-B1 A job runs the command the machine runs

WHEN a CI job runs a workflow package's whole-suite command THE repository's CI SHALL run `python -m pytest` in the package's folder with the options of the pytest configuration found there and no other option but those that give the job its share of the tests.

- GIVEN a package whose pytest configuration adds an option WHEN its job runs THEN that option applies, and the job's command line is `python -m pytest` with at most the options of its share

### CPJ-B2 A job imports what a run on the machine imports

WHEN a CI job runs a workflow package's whole-suite command THE repository's CI SHALL run it with the folders of the `python_path` list of the repository's file of commands first on the Python path, in their order, and with the engine, its development dependencies and the package's declared dependencies installed.

- GIVEN a `python_path` list of two folders WHEN the job runs THEN its Python path starts with those two folders of the checkout, in that order

### CPJ-B3 The jobs run wherever the engine's suite runs

WHEN the CI's workflow runs for a pull request, a push to the main branch or a manual dispatch THE repository's CI SHALL run each workflow package's whole-suite command on each Python version on which it runs the engine's suite, whatever the commit changes.

- GIVEN a commit that changes no file of a package WHEN a manual run of the CI is asked on it THEN that package's command runs on each of those versions

### CPJ-B4 Shares run every test once

WHEN the jobs of a workflow package's command share out its tests on one Python version THE repository's CI SHALL run each test of the command in exactly one of those jobs.

- GIVEN a command run in three shares WHEN the three jobs have run THEN each of its tests ran in one of the three and in no other

### CPJ-B5 The jobs agree with the file of commands

WHEN the repository's tests run THE repository SHALL fail them when a package's whole-suite command that the file of commands lists has no job on a Python version of the engine's suite, when such a job differs from CPJ-B1 or CPJ-B2 in folder, options or Python path, or when the CI file holds a job that runs a package's suite and the file of commands does not list that package's command.

- GIVEN a package command added to the file of commands and a CI file unchanged WHEN the repository's tests run THEN one of them fails
- GIVEN a package job that gains an option which selects tests WHEN the repository's tests run THEN one of them fails
- GIVEN a package command removed from the file of commands while its job stays WHEN the repository's tests run THEN one of them fails

## Acceptance criteria

- CPJ-AC1 (CPJ-B1): Each job of a workflow package's command in the CI file runs in the package's folder and runs `python -m pytest` with no further option but those of its share
- CPJ-AC2 (CPJ-B2): Each job of a workflow package's command puts the folders of `python_path` first on `PYTHONPATH` in their order and installs the engine with its development dependencies and the dependencies the package declares
- CPJ-AC3 (CPJ-B3): The CI file holds a job for each workflow package's command that the file of commands lists on each Python version of the engine's suite jobs, run for a pull request, a push to the main branch and a manual dispatch, with no path filter and no condition
- CPJ-AC4 (CPJ-B4): For a command whose tests the CI file shares out, its jobs of each Python version are the shares 1 to N of one N, and on a fixture folder of tests the N shares run each test exactly once
- CPJ-AC5 (CPJ-B5): A CI file that lacks a package command's job on one Python version, one whose package job has another folder, one with another option, one with another Python path and a file of commands without a package command whose job stays each fail a test of the repository, and the repository as it is passes
