# How tempergraph works

tempergraph is a workflow engine: a command-line tool you install and run on your own machine. You give it a workflow, which is a graph of steps written in Python. It starts Claude Code for the steps that need an agent, checks each result, and decides in code what happens next.

In every drawing here, a box is code, a box with cut corners is an agent, a circle is a judge, a diamond is a choice made by code, and an octagon waits for you.

## What runs where

![You ask Claude Code, or type the command yourself. tempergraph reads the workflow folder, walks its graph, starts a fresh Claude Code session for each agent step or judge, and saves state and records in .tempergraph. After the run a review session reads the records.](diagrams/architecture.svg)

Claude Code is the agent. tempergraph starts it, one fresh session for each attempt and each judge, with your own sign-in. The order of steps, the state and the retries belong to tempergraph, which is built on LangGraph. There is no server and no account of its own.

A run's state and records are in `.tempergraph/` in your repository: the state in SQLite, one log per run, and each session's output. A workflow that changes files works in its own copy of the repository, on its own branch, next to yours.

## A workflow is a graph

Each step is a node. The lines between them say what may happen next, including going back. These are the kinds of step you can use:

![The eleven kinds of step. Step: an agent works. Script: your code runs. Map: one step per item. Council: several agents answer. Contest: several try, one is kept. Parallel: steps side by side. Route: code picks the next step. Switch: code picks a named path. Subworkflow: a workflow as one step. Ask: questions for you. Wait: an event from outside.](diagrams/kinds.svg)

The agent doing a step doesn't choose the next one. A route may read a value the agent reported, but your function picks the path, and only among the targets you declared.

`Step`, `Script`, `Map`, `Route`, `Ask` and the switch by size run in this project's own work. `Council`, `Contest` and `Subworkflow` have each passed one small live check. `Parallel`, `Wait` and the plain `Switch` have only offline tests so far.

## The life of a run

![tempergraph run first checks that everything is ready; if not, it exits with code 2 and nothing is spent. Then each step works, a check and a judge look at the result, and the gate goes to the next step, tries again, goes back or asks you with exit code 3. After the last step a judge reads the whole result, a finalizer in your code delivers it, and the run exits with code 0.](diagrams/run.svg)

The first check costs nothing: `tempergraph run <workflow> --check` stops there. The judge of the whole result runs when the workflow states a final outcome. If that isn't met, the work goes back to the step at fault, or the run asks you.

Exit 0 means the run finished. It doesn't promise that every check passed: whoever answered a pause may have accepted the work as it was, and the record says so.

## Inside a gate

![A step's output goes to a check. If the check fails, no judge runs. If it passes, a judge grades it. A rule in code then picks: the next step, the same step again with the reasons, an earlier step when the fault is there, or asking you when there is no clear answer or the tries are spent.](diagrams/gate.svg)

The check is plain code. The judge is a separate session that can't edit the work and grades each of your criteria. The judge doesn't decide what happens next: a fixed rule reads its grades and a counter limits the tries. By default a step gets three attempts, then the run asks you.

A retry is a new session. It gets the failed criteria, the problem, the suggested fix and what the last attempt reported.

## Pause and resume

![The states of a run. Running, with its state saved after every part, leads to finished with exit 0, to paused with exit 3 when a gate needs an answer, to unfinished after a crash, a stop request or the cost cap, or to stopped with exit 4 or 5 by a stop rule or failed tools. Paused goes on with an answer, unfinished with a plain resume, stopped with a retry.](diagrams/states.svg)

At a pause the process ends, so nothing runs or costs money while it waits. `tempergraph resume` loads the saved state and goes on from there. Finished steps don't run again. A step that a crash interrupted starts over. At the cost cap, resume with a higher cap.

You can answer, or an agent can if you let it. The record keeps who answered and why. See [Answer a pause](running-workflows.guide.md#answer-a-pause).

## What a workflow is made of

![The files of the release-notes package and what each is: the Python file is the graph with its steps, order and limits; the prompt is what the agent is told; checks.py is what a script tests; the judge file is what the judge is told; outcome.json is what a good result is; evals holds cases that test the checks and judges; tempergraph.json gives its name and where it starts.](diagrams/package.svg)

A workflow is a folder of plain files that ships as a Claude Code plugin. The order, the limits and the choices are Python. Only the text inside a step is a prompt. This is the heart of the smallest example, [`release-notes-tgraph`](../../../release-notes-tgraph), shortened:

```python
def workflow():
    return Workflow(
        order=["draft"],
        units={
            "draft": Step(
                prompt=text("prompts/draft.md"),
                tools=["read", "write", "shell"],
                commands=["git describe", "git log"],
                produces={"notes": "file"},
                gate=Gate(check=draft_check,
                          judge=Judge(file="judges/draft.md", references=["notes"])),
            ),
        },
    )
```

You don't have to write it by hand. The authoring skill asks what a good result is and writes the folder with you: [Authoring workflows](authoring-workflows.guide.md).

## How a workflow gets better

![By itself: a run ends, its findings are recorded, sessions review them, and code groups them by cause and files issues on GitHub. When you ask: you pick a cause, an agent proposes a small patch, a trial compares old and new, and you merge a draft pull request, which is the next version.](diagrams/improvement.svg)

After every run tempergraph records what went wrong, without a model. When a run has ended for good, short sessions review what is there. Code then groups the causes and files those that meet its rules as issues, from your GitHub account. Problems in the engine itself go to the public tempergraph repository. `--dry-run` files nothing.

The lower half starts when you ask for it, unless you set a workflow to propose and try patches itself. Nothing merges by itself. So far the upper half runs on its own, one proposed patch has been applied, and no trial has been completed. It isn't shown yet that a workflow improves over time on its own.
