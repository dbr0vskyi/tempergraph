# tempergraph

**Tempered rails for AI workflows.**

tempergraph runs AI work as a fixed graph of steps built on [LangGraph](https://github.com/langchain-ai/langgraph). An agent does each step, a rule checks it first, an independent judge grades what rules cannot, and the verdict decides where the run goes next: on, back with the findings, or to a person. Every run leaves a record, and a self-improvement loop turns those records into proposals that make the workflow better over repeated runs.

This is the engine and its `tempergraph` command. It is delivered with a Claude Code plugin of the same name, which installs the engine and adds skills for running, authoring and improving workflows.

> **Pre-release.** Expect rough edges and breaking changes between releases. The engine needs Python 3.11+, macOS or Linux, and a signed-in [Claude Code](https://docs.claude.com/en/docs/claude-code) for real runs.

## Install

The usual route is the Claude Code plugin, which installs the engine for you:

```sh
claude plugin marketplace add dbr0vskyi/tempergraph
claude plugin install tempergraph@tempergraph
```

The engine alone:

```sh
python -m pip install tempergraph
tempergraph --help
```

## Learn more

- Website: <https://dbr0vskyi.github.io/tempergraph/>
- Guides: [getting started, running, authoring and improving workflows](https://github.com/dbr0vskyi/tempergraph/blob/main/plugins/tempergraph/docs/guides/README.md)
- temperspec, a delivery workflow built on tempergraph: <https://dbr0vskyi.github.io/tempergraph/temperspec/>
- Source and issues: <https://github.com/dbr0vskyi/tempergraph>

Licensed under Apache-2.0.
