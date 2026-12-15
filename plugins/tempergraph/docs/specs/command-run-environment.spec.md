# Environment of a command run

## Purpose

A command that the engine starts for a check or a script runs in an environment the engine builds, and its caller may name the folders of the workspace that the command's Python imports from first. This spec states that environment and that import path, so that a workflow can have a command use the workspace's own code in place of a copy installed elsewhere. Workflow authors depend on it.

## Depends on

- `check-contract-and-command-runs.spec.md`: the context's `run` (CHK-B10), the refusal of a command text (CHK-B11), the record of a run (CHK-B14), the reuse of a run (CHK-B13) and a command at the base (CHK-B18)
- `security.spec.md`: the workflow command runner (SEC-B7)
- Outside: Python, whose import path reads `PYTHONPATH`

## Does not own

- Command resolution, launch, limits, output files, reuse and the fields of a run other than `python_path`: `check-contract-and-command-runs.spec.md`
- What a finalizer's commands may run and how long they take: `finalizer-contract.spec.md`

## Behaviours

### CRE-B1 Credentials are left out of a command's environment

WHEN the workflow command runner ([SEC-B7](security.spec.md)) starts a command THE engine SHALL start it with the engine's own environment less every variable whose name contains `TOKEN`, `SECRET`, `PASSWORD`, `API_KEY`, `CREDENTIAL` or `_AUTH`, in any letter case.

- GIVEN an engine environment that holds `GITHUB_TOKEN`, `db_password` and `HOME` WHEN a command that lists its environment runs THEN it lists `HOME` and neither of the other two
- GIVEN an engine environment that holds `PATH` and `PYTHONPATH` WHEN the same command runs THEN it lists both

### CRE-B2 Terminal prompts are switched off

WHEN the workflow command runner starts a command THE engine SHALL set `GIT_TERMINAL_PROMPT` to `0` and `GH_PROMPT_DISABLED` to `1` in its environment, whatever the engine's own environment holds for them.

- GIVEN an engine environment that holds `GIT_TERMINAL_PROMPT=1` WHEN a command that lists its environment runs THEN it lists `GIT_TERMINAL_PROMPT=0`
- GIVEN an engine environment that holds neither variable WHEN the same command runs THEN it lists `GIT_TERMINAL_PROMPT=0` and `GH_PROMPT_DISABLED=1`

### CRE-B3 The folders of a python path come first on the import path

WHEN `run` ([CHK-B10](check-contract-and-command-runs.spec.md)) is called with `python_path`, a list of folders written relative to the workspace, THE engine SHALL start the command with `PYTHONPATH` holding the absolute path of each of those folders, in the order listed and ahead of every entry of the `PYTHONPATH` that the engine's own environment holds.

- GIVEN `python_path` `["a", "b"]` and an engine environment with no `PYTHONPATH` WHEN a command that prints its `PYTHONPATH` runs THEN it prints the absolute path of `a`, then that of `b`, joined by the separator the platform uses between paths
- GIVEN the same call and an engine environment whose `PYTHONPATH` is `/opt/lib` WHEN the command runs THEN the printed `PYTHONPATH` lists `/opt/lib` after the two folders
- GIVEN a Python command that imports a module which both `a` of the workspace and a copy installed elsewhere hold WHEN `run` is called with `python_path` `["a"]` THEN it imports the one in `a`

### CRE-B4 A python path outside the workspace refuses the command

WHEN `run` is called with a `python_path` that holds an absolute path, a parent path (`..`) or a folder that is not an existing folder inside the workspace, a symbolic link that leads out of it included, THE engine SHALL start nothing and return a run with `not_started: true` whose `extra` holds `refused` with the reason `python path outside the workspace`, as for a command text that [CHK-B11](check-contract-and-command-runs.spec.md) refuses.

- GIVEN `python_path` `["/usr/lib"]` WHEN `run` is called THEN no process starts and the run reads `not_started` with the reason `python path outside the workspace`
- GIVEN `python_path` `["../other"]`, one that names a folder the workspace does not hold, or one that names a symbolic link of the workspace that leads outside it WHEN `run` is called THEN the same holds for each
- GIVEN `python_path` `["lib"]` and a workspace that holds the folder `lib` WHEN `run` is called THEN the command starts

### CRE-B5 A run holds its python path

WHEN `run` returns a run, whether it made the run or reused an earlier one, THE engine SHALL hold the `python_path` of the call in the run's record, the `CommandRun` that the `runs` of the check's record list ([CHK-B14](check-contract-and-command-runs.spec.md)), in the order given and as an empty list for a call that gave none.

- GIVEN a call with `python_path` `["a", "b"]` WHEN `run` returns THEN the run's `python_path` is `["a", "b"]`
- GIVEN a call with no `python_path` WHEN `run` returns THEN the run's `python_path` is an empty list
- GIVEN a finished run made with `python_path` `["a"]` WHEN a second call with the same command, the same `python_path` and `reuse=True` is made THEN the run returned is `reused: true` and its `python_path` is `["a"]`

### CRE-B6 A run is reused only with the same python path

WHEN `run` is called with `reuse=True` THE engine SHALL return an earlier run only when that run was made with the same `python_path` in the same order, a call with none matching only runs made with none ([CHK-B13](check-contract-and-command-runs.spec.md)).

- GIVEN a finished run made with `python_path` `["a"]` WHEN the same command runs with `reuse=True` and `["a"]` THEN it is reused
- GIVEN the same earlier run WHEN the same command is called with `reuse=True` and no `python_path`, or with `["a", "b"]` THEN the command starts
- GIVEN a finished run made with no `python_path` WHEN the same command is called with `reuse=True` and `["a"]` THEN the command starts

### CRE-B7 A run at the base takes its python path from the base checkout

WHEN `run` is called with `at_base=True` ([CHK-B18](check-contract-and-command-runs.spec.md)) and a `python_path` THE engine SHALL put on `PYTHONPATH` the folders of that name in the base checkout and never those of the workspace, and SHALL refuse the command as CRE-B4 says when the base checkout does not hold one of them as a folder, whether or not the workspace holds it.

- GIVEN a module in folder `lib` that reads `base` at the base commit and `head` in the workspace WHEN a Python command that prints it runs at the base with `python_path` `["lib"]` THEN it prints `base`
- GIVEN a folder that the workspace holds and the base commit does not WHEN a command runs at the base with that folder as `python_path` THEN no process starts and the run reads `not_started` with the reason `python path outside the workspace`
- GIVEN a folder that the base commit holds and the workspace no longer does WHEN a command runs at the base with that folder as `python_path` THEN the command starts

### CRE-B8 A command not run at the base keeps the engine's environment

WHEN the workflow command runner ([SEC-B7](security.spec.md)) starts a command other than at the base ([CHK-B18](check-contract-and-command-runs.spec.md)) THE engine SHALL start it with the environment that CRE-B1 to CRE-B3 give, `PYTHONPATH` included, whether or not a command of the same check ran at the base before it.

- GIVEN an engine environment whose `PYTHONPATH` names a folder of the workspace and a check that runs a command that prints its `PYTHONPATH` in the workspace, then one at the base, then the same command in the workspace WHEN the check returns THEN both runs in the workspace print the `PYTHONPATH` the engine holds
- GIVEN a check that makes no call at the base WHEN it runs the same command in the workspace THEN the command prints the same `PYTHONPATH`

## Acceptance criteria

- CRE-AC1 (CRE-B1, CRE-B2): In an offline test whose engine environment holds variables named with `TOKEN`, `SECRET` and `PASSWORD` in two letter cases and one variable whose name holds none of the words of CRE-B1, a command that lists its environment lists that one variable and none of the others, and lists `GIT_TERMINAL_PROMPT` as `0` and `GH_PROMPT_DISABLED` as `1` whatever values the engine's environment held for them
- CRE-AC2 (CRE-B3): A command run with `python_path` `["a", "b"]` prints a `PYTHONPATH` that starts with the absolute paths of `a` and `b` in that order and keeps the entries of the engine's own `PYTHONPATH` after them, when the engine's environment holds one and when it holds none, and a Python command imports a module from `a` of the workspace in place of the copy installed elsewhere
- CRE-AC3 (CRE-B4): A call with a `python_path` that holds an absolute path, one that holds a parent path, one that names a folder the workspace does not hold and one that names a symbolic link that leads out of the workspace each start no process and read `not_started` with the reason `python path outside the workspace`, and a call that names an existing folder of the workspace starts
- CRE-AC4 (CRE-B5): The run returned for a call with `python_path`, for one without and for one that reused an earlier run holds the list the call gave, an empty list when it gave none, and the `runs` of the check's record hold the same lists
- CRE-AC5 (CRE-B6): In a scratch repository, with a finished run made with `python_path` `["a"]`, a call with `["a"]` and `reuse=True` is reused and a call with none, one with `["a", "b"]` and one with `["b", "a"]` each start the command, and a call with `["a"]` after a run made with none starts it
- CRE-AC6 (CRE-B7): In a scratch git repository whose folder `lib` holds a module that reads `base` at the base commit and `head` in the workspace, a Python command run at the base with `python_path` `["lib"]` prints `base` and the same command run in the workspace prints `head`; a run at the base that names a folder only the workspace holds starts no process and reads `not_started` with the reason `python path outside the workspace`, and one that names a folder only the base commit holds starts
- CRE-AC7 (CRE-B8): In a fixture check run by the engine whose environment holds a `PYTHONPATH` that names the workspace, a command that lists its environment and is run in the workspace before a call at the base, and the same command run in the workspace after it, list the same variables with the same values, those the engine holds less the credentials of CRE-B1 and with the prompt variables of CRE-B2, and so does the same command in a check that makes no call at the base (a scratch git repository, offline)
