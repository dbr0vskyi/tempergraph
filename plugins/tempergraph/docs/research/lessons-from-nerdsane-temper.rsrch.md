# What tempergraph can take from nerdsane/temper

## Problem statement

The owner asked on 2026-12-02 for a comparison of [nerdsane/temper](https://github.com/nerdsane/temper) ("Temper") with tempergraph: what each is for, how it works, where they overlap, where each is ahead, and what tempergraph could take from it. The two names are close, and this project's own working name is "Temper", so the note also says whether the naming overlap is real.

The note follows the shape of [research `lessons-from-archon`](lessons-from-archon.rsrch.md): findings first, then each idea sorted into adopt, adapt or avoid with a target. The owner asked for the comparison only, so nothing here is filed as an issue or applied to a spec; the ideas are proposals.

## Sources consulted

Both repositories were read directly. Temper's `main` was cloned at `3b999077` (2026-11-30); its v1 was read at the tag `v1-archive`.

| Source | Type | Where |
|---|---|---|
| Temper README (v2) | docs | `README.md` at `3b999077` |
| Temper agent rules | docs | `AGENTS.md` |
| Temper build decisions (225 numbered decisions, Sesh's and the lead's) | docs | `DECISIONS.md` |
| Temper kernel spec, 169 promise ids | docs | `SPEC.md`, section 0 "How to read this" |
| How a promise counts as met | docs | `docs/VERIFICATION.md` |
| What works and fails at the pause (15 November 2026) | docs | `docs/WHAT-IS-BUILT.md` |
| Fresh agents writing an app from a description | docs | `docs/AUTHORING-PILOT.md`, `checks/authoring-pilot/` |
| Built and on no production path | docs | `docs/NOT-WIRED.md`, `docs/used-as-a-user/README.md` |
| Checker and explorer against other tools | docs | `docs/VERIFICATION-BAR.md` |
| Repository layout: 20 crates (about 199,000 lines of Rust), 199 check folders, 73 plant folders | code | `crates/`, `checks/`, `plants/`, `scenarios/`, `models/`, `proofs/` |
| Temper v1 README | docs | `README.md` at tag `v1-archive` |
| Temper v1 evolution engine | code | `crates/temper-evolution/src/lib.rs`, `records.rs`, `gepa/mod.rs` at tag `v1-archive` |
| tempergraph specs this note compares against | docs | `../specs/` (cited by id below) |

Temper's own docs say `WHAT-IS-BUILT.md` is a snapshot of 15 November; nothing here was run, so every claim about what Temper does rests on its docs and source, not on a run.

## Key findings

### What Temper is

| # | Finding | Confidence |
|---|---|---|
| T1 | "A verified, policy-driven runtime for agents that build their own tools." An agent describes a system as a state machine, Temper verifies it and serves it as a typed HTTP API with a durable log. It says plainly that it is not the runtime an agent runs in, not a framework for the agent loop, not a backend-as-a-service and **not a workflow builder** (README, "What Temper is and is not"). | confirmed |
| T2 | v2 is a Rust rewrite (Rust 1.99.1, MIT or Apache-2.0). An app is one Quint file (behaviour, data types, authorization by Cedar policy) plus Rust modules compiled to WebAssembly. Temper's own parser accepts a Quint subset and lowers it to a move table with a content hash; one pure interpreter, `temper-step`, runs that table for the simulator, the node and the prover. Nodes run as actors on a pinned runtime, `temperd`, with SQLite per actor and change files on an S3-compatible bucket. | confirmed |
| T3 | Admission is four layers before a node serves an app: its own parser; rules turned into obligations that cvc5 or Z3 discharge, with every proof re-checked by a small checker (Ethos, Carcara, a Lean checker) rather than taking a solver's "unsat" on trust; Rust modules proved with Verus; and deterministic simulation on fixed seeds under faults. | confirmed |
| T4 | Its deterministic simulation (DST) is the TigerBeetle VOPR and FoundationDB kind: the production crates run whole clusters of 3 to 5 nodes in one thread under one seeded scheduler, with faults (crashes mid-append, partitions, loss, reordering, disk faults, clock skew) drawn from the seed and kept on through recovery. A failing seed replays exactly. `AGENTS.md` lists the ways a simulator stops being one ("a parallel implementation", "a mock or stand-in", "an integration test called DST", "a scenario that can't fail") and says each has already happened in the project. | confirmed |
| T5 | **A check counts only after it has failed once on a planted bug.** `plants/` holds patches, each putting one known bug into the code; `temper-v2 plant` applies it in a throwaway worktree, builds, and requires the named check to fail on an assertion (a build error does not count). The plant's author must not be the check's author. The README reports 358 patches for 73 promise ids; `VERIFICATION.md` reports 46 of 167 rows with a plant folder. | confirmed (rule); supported (counts, which the two docs give differently) |
| T6 | **Red before green.** For each unit, the simulation scenarios for its promise ids are written first, run, and must fail on an assertion because the behaviour is missing. The failure line (`scenario=… seed=… commit=… assertion=…`) is committed to the scenario's `RED.md` before the code, and history may not be rebased so that commit stays an ancestor of the green one. A scenario that never failed counts for nothing. | confirmed |
| T7 | **Progress is computed, not reported.** `temper-v2 status` computes one row per spec id from git and each check's newest result on `main`; a row is met only when a check by the id's route names it, its red was recorded, its plant was caught, and nothing it reads has changed since its last pass. "An agent's report can't move the number, and neither can the lead." | confirmed |
| T8 | **Unit tests do not land.** A check (`50-ledger`) refuses every unit test and test target; correctness comes from the spec, the formal models, simulation and QA agents using a live node as users. | confirmed |
| T9 | **"Built isn't done."** A piece is done when a small model of it passes, it runs in the simulator on its production path, and an agent has used it from outside, recorded in `docs/used-as-a-user/`. Until then it is listed in `docs/NOT-WIRED.md`, computed from rustc's MIR by walking what the production entry points reach (200 public functions reached from no root at one commit). | confirmed |
| T10 | The project was built by agents under a lead session from a hand-off on 7 November 2026 with a one-week target ("UniKon uses it next week"); its decisions record who ruled (owner or lead) and mark every lead ruling reversible. Work paused after 14 November (decision 220): 15 of 125 checks with an answer fail, the run of every plant had not finished on its machine since 11 November, and the list of items waiting on the owner is long. Not built at the pause: messages between apps, the barrier, a release, and a CLI for users and authors. | confirmed |
| T11 | The authoring pilot (9 November) asked fresh agents to write three apps from plain descriptions. Without rules, Quint was about level with v1's TOML on two apps and worse on the third. With two simple rules per app, two of three apps passed in none of the sessions: five of six ran out of admission's search budget with no guidance on what to change. | confirmed |
| T12 | Temper v1 (tag `v1-archive`, version 0.1.0, deployed on Railway, with two named projects built on it) had the same goal with I/O Automata in TOML, OData CSDL and Cedar, an MCP bridge, a `temper decide` queue (an action no policy permits becomes a pending decision; a person approves it at a narrow, medium or broad scope, and the new policy loads without restart), and an evolution engine: an immutable record chain Observation → Problem → Analysis → Decision → Insight → FeatureRequest, each record linking its predecessor, plus GEPA primitives (candidates, a Pareto frontier, reflective triplets, replay scoring). v2 does not carry the evolution engine. | confirmed |

### Where the two overlap

| Theme | Temper | tempergraph | Confidence |
|---|---|---|---|
| Purpose | Make what agents build trustworthy by verifying a declared model before it runs | Make an AI workflow trustworthy by checking every step against a declared good outcome | confirmed |
| What is verified | A state machine's rules, by proof and simulation | A step's artifacts, by deterministic checks and an independent judge ([JDG](../specs/judge-and-verdict.spec.md), [GRD](../specs/independence-guard.spec.md)) | confirmed |
| No self-grading | "No agent grades its own work": scenarios, code, audit and QA come from different agents | The judge is a separate, guarded, read-only session; the verdict is derived by rule (GRD-B1) | confirmed |
| Status not from reports | The promise ledger is computed from git and check results | A gate's verdict is derived from criteria and check results, never from a step's account (JDG brief rules) | confirmed |
| Spec-first, ids everywhere | 169 `S-AREA-NN` promises, each with route and planted defect; `covers = [...]` lines on checks | Behaviour and criterion ids (`JCL-B9`, `EVS-AC…`); tests carry criterion ids (temperspec `ts-code-proof`) | confirmed |
| Owner holds the loosening | Loosening a check, scenario or budget needs the owner's words | Thresholds, budgets and decisions go through pauses and owner rulings ([GAT](../specs/gate-and-human.spec.md)) | confirmed |
| Durable work and schedules | Journaled outside calls replayed after a crash, timers, cron as a next-time function over pinned time-zone rules (S-WORK-10) | Checkpointed resume ([DUR](../specs/durability-and-resume.spec.md)), schedules with timing formats ([SCH](../specs/schedules.spec.md)) | confirmed |
| Built by its own agents | Agents write most of the code under `AGENTS.md` | tempergraph and temperspec are built by temperspec runs | confirmed |

### Where each is ahead

| # | Finding | Confidence |
|---|---|---|
| A1 | **Temper is ahead on the evidence a check must give.** A check counts only once it has been seen failing (a recorded red, or a caught plant written by someone else), and the ledger refuses a pass whose inputs changed since. tempergraph asks for must-pass and must-fail fixtures for each check of a scaffolded package ([`blueprint-and-scaffold`](../specs/blueprint-and-scaffold.spec.md), EVS-B9) and calibrates judges on labelled gold sets ([JCL](../specs/judge-calibration.spec.md)), but a temperspec run's own tests are only required to carry a criterion id, assert what it states and not be skipped (`ts-code-proof`, `ts-code-tests`); nothing shows such a test failed before the code existed or would fail on a bug. | confirmed (Temper); inferred (absence in tempergraph, from the temperspec code spec) |
| A2 | **Temper is ahead on formal depth.** Proofs checked by a small checker, Verus on the core, a simulator of the production code under faults. tempergraph's suite runs offline with stand-in executors; it has no proof and no fault injection. For tempergraph's subject (model sessions whose output is text and code) a proof is not available, so this lead does not transfer. | inferred |
| A3 | **tempergraph is ahead on judging what rules cannot express**: an independent, guarded judge with calibration, acceptance bars and a measured error ([JCL-B16](../specs/judge-calibration.spec.md)). Temper refuses every judgement that is not a proof, a simulation or a structural check; QA by agents is its only non-formal route, and it does not count yet. | confirmed |
| A4 | **tempergraph is ahead on improving itself.** It has a loop that reads sessions, clusters causes, proposes changes and accepts them only through paired trials and promotion ([SRV](../specs/session-review.spec.md), [PRP](../specs/improvement-proposals.spec.md), [PRO](../specs/promotion-check.spec.md)). Temper v2 has none; v1's evolution engine was not carried over. | confirmed |
| A5 | **tempergraph is ahead on shipping and operating.** It has released versions, a CLI with operator verbs (`attention`, `wait`, `resume`), cost and supervision measures, CI, user guides and an authoring interview. Temper v2 lists "a CLI for users and authors" and "a release" as not built, and paused with its heavy checks unable to finish on their machine (T10). | confirmed |
| A6 | **Temper's verification cost stalled delivery.** At the pause the run of every plant had not finished in four days, eight of fourteen storm seeds ended with nothing to judge, and many red checks waited on one-word owner answers (T10). The authoring pilot found agents could not get two simple rules through admission's budget (T11). Strict evidence rules paid for correctness with throughput and with dependence on one owner. | confirmed (facts); inferred (the reading) |

### Naming

| # | Finding | Confidence |
|---|---|---|
| N1 | The overlap is real. "Temper" is nerdsane's product name, used since v1 (version 0.1.0, with a `temper` binary, `temper serve`, `temper mcp`, `temper decide`), a public GitHub project under the same image of tempering steel (its hero image is a "tempering plant"). tempergraph's public name is `tempergraph` (README, PyPI-style package name in `pyproject.toml`, CLI `tempergraph`); "Temper" is only this project's working name. Both are agent-trust tools from the same few weeks of 2026, so a reader searching "Temper agents verification" may land on either. | confirmed |
| N2 | No collision exists today in a command, package or plugin name: tempergraph's CLI is `tempergraph`, its workflow is `temperspec`, and nerdsane's binaries are `temper` (v1) and `temper-v2`. A collision would appear if tempergraph shortened its CLI or a package to `temper`, or used "Temper" as its public product name. | confirmed |
| N3 | Whether either name is a registered trademark was not checked; no source read here says so. | uncertain |

### Adopt, adapt or avoid

| # | Temper practice | Verdict | What tempergraph would do | Target |
|---|---|---|---|---|
| L1 | **Red before green, recorded** (T6) | **Adopt in temperspec** | Before the code row, the run executes each test that carries a criterion id against the base commit, in the run's worktree with only the test rows applied, and records that it failed on an assertion (not an import or collection error). A criterion whose test already passes on the base is named in the plan's proof table as "true before this change" and needs a person or a reason. Model-free; the record is the command, exit and failing line. | temperspec code and expand specs (`ts-code-proof`), plan proof table |
| L2 | **Planted defects: a check counts only once it has caught a bug someone else planted** (T5) | **Adapt, as an opt-in gate** | For each criterion's test, a session that did not write the test (or a model-free mutation tool such as `mutmut`) makes small mutants of the changed lines; the test must fail on at least one. Kept behind a setting with a cap, since mutation runs cost time. The engine part is general: a check kind "must fail on a mutant", stated without temperspec. | engine [CHK](../specs/check-contract-and-command-runs.spec.md) as a capability; temperspec setting |
| L3 | **"A check that never failed counts for nothing"** for the workflow's own checks (T5, T6) | **Adapt** | tempergraph already generates must-fail fixtures for scaffolded packages (EVS-B9). Extend it to every package: an audit rule `check-without-failing-case` fires when a gate's check has no must-fail case in a `check` suite, so hand-written packages meet the bar scaffolded ones meet. | [ARC](../specs/audit-rule-catalog.spec.md) C1 definition rules |
| L4 | **A promise ledger computed from git and check results** (T7) | **Adopt** | A model-free report per acceptance criterion id across the repository's specs: which test carries it, whether that test ran in the newest CI or suite result, and whether it passed, so "how far are we" is a computed table and not a summary. temperspec already makes tests carry ids, so the data exists. The same shape would replace the hand-kept status lines of `live-checks.plan.md`. | temperspec skill or engine `report` section; live checks |
| L5 | **A pass is kept only while nothing it reads has changed** (T7, "reads lines") | **Adapt for CI** | Key a package suite's result by a digest of the files it reads; a CI job whose digest matches a passing run on the same base reuses it, and any change runs it again. This is the speed-up [research `what-would-make-ci-faster`](what-would-make-ci-faster.rsrch.md) looks for on the package-test path, with Temper's guard that a failure is never reused. | CI; [research `what-would-make-ci-faster`](what-would-make-ci-faster.rsrch.md) |
| L6 | **"Built isn't done": used by an agent as a user, and a list of what nothing calls** (T9) | **Adapt** | (a) A scan of engine functions no CLI verb or package entry point reaches, kept as a list that shrinks, like `NOT-WIRED.md` (Python reachability is approximate, so it reports, never fails). (b) A live check row kind "used as a user": a fresh session that never read the source drives the CLI from a guide and records what it saw, a cheap stand-in for the owner's own live checks. | engine checks; [`live-checks.plan.md`](../plans/live-checks.plan.md) |
| L7 | **An authoring pilot with a ratchet** (T11) | **Adopt** | Measure whether fresh sessions can author a working workflow from a plain description: N sessions per description, median tries to pass `author verify`, sessions passed, kept in a ratchet file that may not get worse. tempergraph's authoring ends in one consented trial per workflow; nothing measures the authoring path itself. | [AUT](../specs/workflow-authoring.spec.md), [EVS](../specs/eval-suites.spec.md) `capability` suite |
| L8 | **Approve at a scope, and the answer becomes a standing rule** (v1 `temper decide`, T12) | **Adapt** | When a person answers a pause about a denied command or tool, offer three scopes (this run, this workflow, this repository) and write the wider ones as a standing grant that later runs read. tempergraph has lasting rulings ([RRN](../specs/reruns-and-feedback.spec.md)) and issue #234 (a ruling kept as a lesson); the scope ladder is what it lacks. | [GAT](../specs/gate-and-human.spec.md), [RRN](../specs/reruns-and-feedback.spec.md), issue #234 |
| L9 | **A Pareto frontier of candidates, not one best** (v1 GEPA primitives, T12) | **Adapt for issue #277** | When the loop improves quality, cost, run time and unattended share together, keep every candidate no other candidate beats on all four, and let promotion pick from that set by the workflow's stated priority. Paired trials stay the measure. [research `self-improving-agent-systems`](self-improving-agent-systems.rsrch.md) already notes GEPA's Pareto front; no spec carries it. | [PRP](../specs/improvement-proposals.spec.md), [PRO](../specs/promotion-check.spec.md), issue #277 |
| L10 | **A written list of failure patterns that keep coming back**, read by every reviewer (`AGENTS.md`, T4) | **Adapt** | The loop already finds recurring causes. Keep the top recurring ones, in plain words, in the brief of the independent review unit and in `CONTRIBUTING.md`, each with the issue that found it, so a reviewer looks for them by name. | temperspec review brief; [workflow lessons](../specs/workflow-lessons.spec.md) |
| L11 | **A tempergraph workflow that authors a Temper app** | **Note, not a feature** | Temper admission is a model-free, deterministic verdict with a line and a reason, the best kind of check a tempergraph gate can have. A workflow package could draft a Quint app from a description and gate it on `temper` admission. This is a package, not an engine change (EWB), and would answer Temper's own authoring-pilot gap (T11) with retries driven by the admission message. | a future workflow package, if the owner wants one |
| L12 | **Formal proofs and fault-injecting simulation of the engine** (T3, T4) | **Avoid** | tempergraph's correctness risk is in model sessions and their gates, not in a distributed protocol; a seeded simulator of LangGraph plus stand-in executors would be a large build for little. Keep the offline suite with stand-ins. | none |
| L13 | **No unit tests at all** (T8) | **Avoid** | Temper's rule fits a deterministic kernel whose production code a simulator can run whole. tempergraph orchestrates external model sessions; its stand-in tests are the only offline way to check that orchestration. | none |
| L14 | **Evidence rules that need the owner for every exception** (T10, A6) | **Avoid** | Temper stalled on one-word owner answers and checks that could not finish. Keep tempergraph's budgets, measured switches and the rule that an agent may answer a pause with a recorded reason (`--as-agent --reason`). Any rule taken from L1 to L3 gets a cap and a skip with a reason. | none |

## Conclusions

1. Temper and tempergraph are not competitors. Temper is a verified runtime that agents call into; tempergraph orchestrates agents' work and gates it. Temper's README rules itself out as "a workflow builder" (T1). They share a stance (verify, do not trust an agent's account; no self-grading; status computed, not reported), not a market (findings T1, the overlap table).
2. Temper's strongest idea for tempergraph is its standard for when a check counts: seen failing first, and caught a bug someone else planted (T5, T6). tempergraph applies part of it to workflow checks (must-fail fixtures) and to judges (gold sets), but not to the tests a temperspec run writes (A1). L1 to L3 close that gap at rising cost; L1 is model-free and cheap.
3. Temper's second idea is a progress ledger computed from git and check results (T7). temperspec's criterion ids on tests already hold the data for it (L4).
4. Temper's history is also a caution: very strict evidence rules plus one approver slowed delivery and left heavy checks unfinished (A6, T10, T11). Whatever tempergraph takes should come with caps and recorded skips (L14).
5. The naming overlap is real at the level of the word and the image, not of any command or package today (N1, N2). Keeping "tempergraph" as the public name and never shortening the CLI or a package to `temper` avoids a collision.
6. Proposed order, if the owner wants issues: L1, L4, L3, L7, L8, L9, L5, L2, L6, L10. None is filed.

## Open questions

- Whether "Temper" or "tempergraph" is a registered trademark anywhere (N3). Only a search of trademark registers or a person can answer it.
- Whether Temper work resumes after the pause of 14 November; `main` moved on 30 November, but `WHAT-IS-BUILT.md` was not refreshed (T10).
- How much L2 (mutants per criterion) would cost on a real temperspec run; it needs one measured trial before it becomes a default.
- Whether the owner wants L11, a workflow package that drafts Temper apps; it is a product choice.
