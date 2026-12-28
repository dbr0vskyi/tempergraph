# Workflows, agents and the dial

A workflow and an agent are two ways to get work out of a model. tempergraph is a workflow engine whose steps can be agents. This page explains the difference, what stays the same on every run and what doesn't, and how to choose the freedom of each step.

## The difference

Anthropic draws a [useful line](https://www.anthropic.com/engineering/building-effective-agents) between the two:

- In a **workflow**, code written in advance decides the path.
- An **agent** chooses its own path and its own tools.

LangGraph, which tempergraph is built on, [uses the same split](https://docs.langchain.com/oss/python/langgraph/workflows-agents).

tempergraph is on the workflow side. The order of steps, the limits and the rule at each gate are code, so the agent doing a step can't skip its check or pass its own work. Inside a step it's an agent, with the tools you give it. When a run stops, whoever answers it can still accept the work, and that answer is recorded.

## What stays the same and what doesn't

| Same on every run (code) | Can vary (a model) |
|---|---|
| The order of steps, and which way a run may turn | The agent's work inside a step |
| Script checks | What the judge finds |
| The rule that turns findings into the next move | What an agent answers when a run stops |
| Limits on tries, and on spending if you set one | |

A judge is a model and can be wrong. That's why a script checks first whatever a script can, and the judge gets only the rest.

## The dial

You don't pick one side for the whole job. Every step has its own setting. From most fixed to most free:

| Setting | Kind in the package | What decides | Example |
|---|---|---|---|
| Nothing left to a model | `Script` | Your code | Collect the commits since the last release |
| A narrow agent step | `Step` with few tools | An agent, on one small task | Turn those commits into entries |
| The same step over a list | `Map` | An agent per item, each with its own gate | Read each component of a repository |
| Several agents on one question or task | `Council`, `Contest` | A council's chair sums up or its votes are counted; a contest keeps the best attempt by a fixed rule | Compare three attempts at a hard change |
| A whole task in one step | `Step` with wide tools | An agent plans and works; the gate checks the result | Build a feature, then run the tests |

`Council` and `Contest` have each passed one small live run so far, and the guided authoring doesn't write them yet: you add them by hand.

Some kinds don't change how free an agent is:

- **They choose the path.** `Route`, `Switch` and `ComplexitySwitch` pick the next step in code, and may use a value an agent reported. `Parallel` runs steps side by side, and a step that writes files gets its own copy of the repository. `Subworkflow` runs another workflow as one step.
- **They let someone else in.** `Ask` puts typed questions to a person. `Wait` holds the run until something outside answers. Any gate can also ask for approval.

## How to choose a setting

1. Start as fixed as you can. If a script can do the step, use `Script`: it costs no model call and does the same thing every time.
2. If the step needs judgment, give an agent one narrow task and only the tools it needs.
3. If the same task repeats over a list, use `Map`, so that one bad item doesn't spoil the others.
4. Open a step up only when you can't write the path down in advance. The more freedom a step has, the more its gate has to catch, so write the check before you widen the tools.

If one session does the job and you read the result anyway, you don't need a workflow.

## Where these ideas come from

The parts are common practice: a fixed path, a programmed check between steps, and a second model that reviews the first. tempergraph puts them in one engine.

| Practice | Source | In tempergraph |
|---|---|---|
| A workflow for well-defined work, an agent where it needs flexibility | [Anthropic](https://www.anthropic.com/engineering/building-effective-agents) | A fixed path, with agents inside steps |
| A programmed check between steps | Anthropic, same page | The script half of a gate |
| A second model call that assesses the first and sends findings back | Anthropic, same page | The judge, and a retry with its findings |
| A rule that must always hold doesn't belong in the prompt | [Claude Code docs](https://code.claude.com/docs/en/best-practices) | Gates run outside the agent's session |
| Fast deterministic checks paired with slower model review | [Birgitta Böckeler](https://martinfowler.com/articles/harness-engineering.html) | Script first, then judge |

## Next

[Authoring workflows](authoring-workflows.guide.md) shows how the interview turns a description of a good result into steps, checks and judges.
