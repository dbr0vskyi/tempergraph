# Triage: ag7

## Task

`batch-queue/tasks/ag7-the-antigravity-gatekeeper-hook-denies-what-is-not-allowed-fails-closed-and-logs-no-arguments.md`: a standalone gatekeeper hook module for the Antigravity executor that denies tools outside a session's allow-list, fails closed and logs no arguments.

## Acceptance criteria

1. Given a hook call on its standard input, the module answers deny with a fixed reason for a tool outside the session's allow-list, and answers nothing for an allowed one, by the name the call carries. An allow-list written in list names allows the paired step name; a tool with no pair is allowed only by the name the call carries.
2. A never-granted tool is denied whatever the allow-list says.
3. It fails closed: input that is not readable, not the recorded shape, has no tool name, or any internal error gives a deny, never an allow and never silence. What a crash or a timeout of the hook process does on `agy`'s side is not decided here (P-AG-2b in #87); the spec says so.
4. It appends one line per decision to a decision log the session names: the tool's name and the decision word, and no argument, path, prompt or other field of the call. A log it cannot write gives a deny.
5. It runs as a standalone `python -m` entry, reads its allow-list from a file the session gives it, imports nothing beyond the standard library and the engine's own small modules, and starts fast enough to be called on every tool call (the spec states the bound and a test measures it on a stand-in).
6. Tests, generic and model-free, each failing at the base: an allowed tool by its step name and by a paired list name; a tool outside the list; a never-granted tool on the list; each fail-closed case of criterion 3; the log of a call whose arguments hold a planted canary (no canary in the log); an unwritable log; the module run as a process on recorded hook input of #86's shape. No test starts `agy` or a model session or pins a fixed change note id.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

## Intent

- Goal: the isolated Antigravity mode can later be wired on a guard that is tested now: a tool the session may not use is denied, whatever goes wrong, and the log shows no content of a call
- In scope: the gatekeeper module under `executors/`; its spec behaviours (EAG-B5 reworked, new ones beside it) with criteria; generic model-free tests including a start-time measurement on a stand-in; one change note in `0.14.0.json`
- Out of scope: the session home and wiring the hook into it (#89); launching `agy` (ag4); live probes; what `agy` does with a hook that crashes or times out (#87); any model choice; making the executor selectable
- Assumptions:
  - A1: the module reads the `ANTIGRAVITY_TOOL_PAIRS` and `ANTIGRAVITY_NEVER_GRANTED` tables of `executors/capabilities.py` and does not edit them (ag4 must not run beside). If wrong: a pairs change collides with ag4
  - A2: the hook's stdin and answer shapes are those recorded in #86 and the fixtures under `engine/tests/fixtures/agy/`. If wrong: the shape check and the process test are rewritten
  - A3: "answers nothing" means empty standard output and exit 0, and a deny is the JSON `{"decision":"deny","reason":...}`. If wrong: the answer behaviour and its tests change
  - A4: the new rules go into `executor-antigravity.spec.md` or one new spec beside it, depending on its size. If wrong: the spec is split later
  - A5: a name in the allow-list matches the call name exactly, with no patterns. If wrong: matching rules are added to the behaviour

## Existing documents

- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`: EAG-B5 states deny, answer nothing for an allowed call, and a log line with the tool name and decision word; EAG-AC6 covers a stand-in test. It says nothing of the name the call carries, pairs, never-granted precedence, fail-closed input, an unwritable log, the entry point, the allow-list file or the start time. EAG-B10 says the hook is run with a 10 s timeout
- `plugins/tempergraph/docs/specs/executor-antigravity-tools.spec.md`: AGT-B1 to B9 give the list names, the pairs (AGT-B2) and the never-granted tools (AGT-B4)
- `plugins/tempergraph/docs/specs/security.spec.md`: scrubbing and canary behaviours (SEC-B8, SEC-B2) bear on what may be logged
- `plugins/tempergraph/docs/adr/isolated-config-home-for-antigravity.adr.md` and `a-deny-list-given-by-settings-serves-the-operators-own-home.adr.md`: accepted; choose the isolated home with a deny-only gatekeeper hook. No criterion contradicts them
- `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py`: `ANTIGRAVITY`, `ANTIGRAVITY_TOOL_PAIRS` and `ANTIGRAVITY_NEVER_GRANTED`

## Architectural behaviours

- EWB-B2: meets. The module and its tests name no workflow, unit or criterion of a package
- EWB-B6: meets. The guard is a general engine capability, stated in the engine's specs without a workflow

## Uncertainties

- U1 names: how does the session give the module its allow-list file and decision log path (arguments of the hook command, environment, or fixed names in the session home)? Shapes the entry-point behaviour, the criterion for the allow-list file and what #89 must write. Route: code
- U2 limits: criterion 5 says "starts fast enough" and the spec must state a bound; no number is given. Shapes the criterion a test decides, and a measure two readers could take differently. Route: code
- U3 data: what is the allow-list file's format (one name per line, JSON list)? Shapes the allow-list behaviour. Route: code
- U4 failures: what is an unreadable or empty allow-list file (a deny of everything, as with other failures), and what does a never-granted prefix such as `browser_*` match? Shapes the fail-closed and never-granted behaviours. Route: code
- U5 limits: do the spec size limits (30,720 bytes, 400 lines) leave room in `executor-antigravity.spec.md` (296 lines now)? Detail: decides only whether the behaviours go in a new spec. Route: plan
- U6 terms: wording of the fixed deny reason and of the log line layout. Detail: the plan can settle it. Route: plan

## Gaps

- G1 spec update: the decision is made by the name the call carries, with a list name allowing its paired step name and no pair allowed only by the carried name; never-granted tools are denied whatever the list says. Owner capability: `executor-antigravity.spec.md` (EAG-B5 states deny and allowed only by allow-list, with no names or pairs; AGT-B2 and AGT-B4 give the tables). Searched specs for "step name", "pair", "carries": nothing on the gatekeeper's matching. Findable
- G2 spec gap: the gatekeeper fails closed on unreadable input, wrong shape, no tool name or any internal error, and the spec says a hook crash or timeout is undecided (P-AG-2b, #87). Owner: `executor-antigravity.spec.md`. Searched "fail", "closed", "unreadable" in the antigravity specs: nothing. Findable
- G3 spec update: the decision log's content (tool name and decision word only, no argument, path, prompt or other field), and an unwritable log gives a deny. Owner: `executor-antigravity.spec.md` (EAG-B5 states the log line in part; no unwritable-log rule). Searched "log", "unwritable": nothing beyond EAG-B5. Findable
- G4 spec gap: the gatekeeper as a standalone `python -m` entry that reads its allow-list from a given file, imports only the standard library and engine modules, and starts within a stated bound. Owner: `executor-antigravity.spec.md`. Searched "python -m", "allow-list file", "starts": nothing. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
