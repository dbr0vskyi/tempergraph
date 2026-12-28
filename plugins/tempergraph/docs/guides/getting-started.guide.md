# Getting started

This guide takes you from nothing to a first run of a workflow. The steps by hand come first, each with what it does and how to see that it worked. [Install with one prompt](#install-with-one-prompt) is an alternative for people who would rather paste a request into Claude Code.

## What you need

- macOS or Linux
- Python 3.11 or newer (`python3 --version`)
- git, and a git repository with at least one commit to run workflows in
- [Claude Code](https://docs.claude.com/en/docs/claude-code), installed and signed in (`claude --version` prints a version; run `claude` once and sign in if it asks)
- For a workflow that ends in a pull request, such as temperspec: a remote named `origin` and the [`gh` command](https://cli.github.com/), signed in. Without them a run still ends, with the branch and the steps to finish by hand.

Every step runs on Claude Code. The other executors are designed but not built yet.

## The parts, in four words

![You ask Claude Code, or type the command yourself. tempergraph reads the workflow folder, walks its graph, starts a fresh Claude Code session for each agent step or judge, and saves state and records in .tempergraph. After the run a review session reads the records.](diagrams/architecture.svg)

- The **engine** is the `tempergraph` command. It runs workflows and keeps the state of every run.
- A **plugin** is a package Claude Code installs. The `tempergraph` plugin carries the engine's installer and the skills that let you drive it in plain words.
- A **workflow package** is a plugin whose name ends in `-tgraph` (`temperspec-tgraph`, `release-notes-tgraph`). It holds one workflow.
- The **registry** is the engine's list of the workflows it can run (`tempergraph list`). Installing a workflow plugin does not put it there. The engine installer does, in step 3. A workflow that is not registered fails with `unknown workflow`.

## 1. Add the plugin marketplace and install the plugins

This repository is a Claude Code plugin marketplace named `tempergraph`.

```sh
claude plugin marketplace add dbr0vskyi/tempergraph
claude plugin install tempergraph@tempergraph
claude plugin install temperspec-tgraph@tempergraph    # or any workflow plugin from the table below
```

Install the workflow plugins you want before step 3, so the installer finds them. If you add one later, run step 3 again; it is safe to repeat.

| Plugin | What it adds |
|---|---|
| `temperspec-tgraph` | The `temperspec` workflow: a task with acceptance criteria to specs, a plan, tested code and a draft pull request ([the temperspec page](https://tempergraph.dev/temperspec/)) |
| `release-notes-tgraph` | Example workflow: one judged step that writes release notes since the last tag |
| `doc-refresh-tgraph` | Example workflow: a script, a route on a value, a trip back, an approval and a finalizer |
| `tempergraph-monitor` | Live runs, alerts, a per-step drill-down and cost, inside Claude Code |

To work from a clone instead, run `git clone https://github.com/dbr0vskyi/tempergraph.git` and add the marketplace with `claude plugin marketplace add ./tempergraph`.

## 2. Install the engine

The plugin does not put a `tempergraph` command on your terminal's `PATH` yet. Its installer is in the plugin's folder, so find it and run it:

```sh
LAUNCHER=$(ls -d ~/.claude/plugins/cache/tempergraph/tempergraph/*/bin/tempergraph | sort -V | tail -1)
"$LAUNCHER" install --check --json       # look, change nothing
"$LAUNCHER" install                      # install and add the shim to PATH; --no-add-to-path to edit PATH yourself
```

(If you keep Claude Code's files elsewhere, replace `~/.claude` with your `CLAUDE_CONFIG_DIR`.) It builds the engine under `~/.tempergraph`, writes a `tempergraph` command there, and adds that folder to your shell's `PATH`. It never installs Claude Code or touches your credentials.

Open a new terminal, then check:

```sh
tempergraph --help          # the verbs
tempergraph list            # the registered workflows: temperspec, release-notes, … whichever plugins you installed
tempergraph executors --probe    # is claude installed, signed in and at a tested version?
```

If `tempergraph list` is empty or lacks a workflow, you installed its plugin after the engine: run `"$LAUNCHER" install` again (or `tempergraph update`), and it registers every workflow plugin Claude Code holds. `tempergraph workflows register <folder>` is for a workflow folder of your own; it refuses a folder inside Claude Code's plugin cache and says so.

If the probe says `signed_out`, run `claude` once, sign in, and probe again.

The engine alone is also on PyPI: `python -m pip install tempergraph` inside a virtual environment. Then register a workflow from a clone: `tempergraph workflows register <clone>/plugins/temperspec-tgraph`. This route gives you the command but not the skills.

## 3. Prepare a repository

Runs keep their state in `.tempergraph/` inside the repository. Make git ignore it once per repository, and commit that:

```sh
echo '.tempergraph/' >> .gitignore
git add .gitignore && git commit -m "chore: ignore tempergraph run state"
```

The `bootstrap` skill does the same and also checks for a negated rule and tracked files (see the prompt below).

## 4. Check a run, then start it

```sh
tempergraph graph release-notes              # what the workflow will do
tempergraph run release-notes --check v1.2   # preflight: spends nothing
tempergraph run release-notes v1.2
```

`--check` prints a JSON status. `ok` means go; `error` lists refusals with their fix (`executor-probe-failed … signed_out` means the sign-in above). The same two commands work for any workflow in `tempergraph list`; for temperspec see [its page](https://tempergraph.dev/temperspec/#start).

A run spends money on Claude Code sessions: one per step attempt plus one per judge. No spending cap is set by default: set one with `--run-cost-cap`, or see `tempergraph config show <workflow>`.

A run that stops with exit 3 is waiting for you: `tempergraph attention` says what waits, and [Running workflows](running-workflows.guide.md) shows how to answer. `tempergraph status <thread>` and `tempergraph report` show how a run ended and what it cost.

## Install with one prompt

This is an alternative to steps 1 to 3 when you work in Claude Code and want one request instead of several commands. Claude carries out the same steps and shows you the plan for the one change that touches your shell (the `PATH` line) before it makes it. Open Claude Code in the repository you want to use and paste:

> Set up tempergraph on this machine from https://github.com/dbr0vskyi/tempergraph, with the temperspec workflow. Do these steps in order, run each command yourself, and stop and tell me if one fails:
>
> 1. `claude plugin marketplace add dbr0vskyi/tempergraph`, then `claude plugin install tempergraph@tempergraph` and `claude plugin install temperspec-tgraph@tempergraph`.
> 2. Find the installer: `ls -d ~/.claude/plugins/cache/tempergraph/tempergraph/*/bin/tempergraph | sort -V | tail -1`. Run it with `install --check --json`, show me what it would do (the Python it found, where the engine goes, the `PATH` line and the file it goes in), and ask me once. On my yes, run it with `install` (or `install --no-add-to-path` if I decline the `PATH` line).
> 3. Using the shim it wrote (`~/.tempergraph/bin/tempergraph`), run `list` and check that `temperspec` is registered, then `executors --probe` and tell me whether `claude` is ready.
> 4. In the current repository, add `.tempergraph/` to `.gitignore` and show me the change without committing it.
> 5. Tell me the command that starts my first run, and that a new terminal is needed before `tempergraph` is on its `PATH`.

Swap `temperspec-tgraph` for `release-notes-tgraph` or `doc-refresh-tgraph` to start with an example. Once the plugin is installed and Claude Code has restarted, "Install tempergraph." and "Prepare this repository for tempergraph." do the same through the `install` and `bootstrap` skills, and "Run the release-notes workflow for v1.2." starts a run through the `run` skill.

## Next

- [Running workflows](running-workflows.guide.md): pauses, reruns, logs and cost.
- [Authoring workflows](authoring-workflows.guide.md): build your own.

## Working on tempergraph itself

```sh
cd plugins/tempergraph/engine
python -m pip install -e '.[dev]'
python -m pytest     # offline, stand-in executors only
ruff check src tests
mypy
```
