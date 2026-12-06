# Proposal judge

## Purpose

The independent judge that grades the change the proposer made to a workflow package, after the engine's class check, and decides whether the proposal stays drafted or is refused `judge_not_met` ([PRP-B4](improvement-proposals.spec.md)): what it can open, what its prompt tells it, when it is asked a second time and what the proposal keeps of its reading. Its reads stay inside the folders named for it ([GRD-B12](independence-guard.spec.md)).

## Depends on

- `improvement-proposals.spec.md`: the proposer's change and the refusal `judge_not_met` (PRP-B4), the print of a record (PRP-B22)
- `proposal-text-growth.spec.md`: the measures of a change (PTG-B2)
- `judge-and-verdict.spec.md`: how a judgement is read, the mark of an unread place and the one re-read (JDG-B13, JDG-B17 to JDG-B20)
- `security.spec.md`: the scrubber a persisted text passes (SEC-B8)
- `independence-guard.spec.md`: the folders a judge reads and the folders its request never names (GRD-B12, GRD-B13)

## Does not own

- The growth criterion the judge grades: `proposal-text-growth.spec.md`
- That a proposal is refused when its judge does not pass it, the criteria of the cause and the general rule, and the rest of a proposal record: `improvement-proposals.spec.md`
- Which paths a judge may read, search and list: `independence-guard.spec.md`
- The re-read of a gate's judge in a run: `judge-and-verdict.spec.md`

## Behaviours

### PJG-B1 The judge opens the package as changed

WHEN the engine launches the proposal judge THE engine SHALL set its working folder to the workflow's package folder in the proposer's worktree, so that the judge can open each changed file as changed and each other file of the package.

- GIVEN a change that rewrites a sentence of a template WHEN the proposal judge opens that template THEN it reads the text after the rewrite
- GIVEN a file of the package that the change leaves alone WHEN the proposal judge opens it THEN it reads the file as the package holds it

### PJG-B2 The judge can open the whole patch and the measures

WHEN the engine launches the proposal judge THE engine SHALL give it the whole patch, whatever its length, and the measures of the change ([PTG-B2](proposal-text-growth.spec.md)), each as a file it can open.

- GIVEN a patch of 100,000 characters WHEN the proposal judge opens the patch file THEN it reads all 100,000 characters
- GIVEN a change that alters one template WHEN the proposal judge opens the measures file THEN it finds that template's characters, prohibitions, reasons and prohibitions per reason before and after
- GIVEN a change that alters no model-facing text WHEN the proposal judge opens the measures file THEN it finds no file listed

### PJG-B3 Files made for the judge lie outside the package folder

WHEN the engine launches the proposal judge THE engine SHALL keep the files it gives the judge in a folder outside the package folder that the judge's request names as its one read root, so that the proposal's patch and its commit hold the proposer's change alone.

- GIVEN a proposal whose judge was given the patch and the measures WHEN the proposal is drafted THEN its patch and the last commit of its branch hold the proposer's change and no file made for the judge
- GIVEN a proposal judge's request WHEN it is built THEN it names no plugin folder and one read root, which is not the state root, a run's folder or a folder above the package folder ([GRD-B13](independence-guard.spec.md))

### PJG-B4 The prompt says where each is

WHEN the engine renders the prompt of the proposal judge THE engine SHALL name in it the package folder as the judge's working folder, the file of the patch and the file of the measures, and say that the paths of the patch are relative to the package folder.

- GIVEN a proposal WHEN its judge's prompt is rendered THEN it names the package folder as the working folder, the patch file and the measures file, and says that the paths of the patch are relative to the package folder

### PJG-B5 One more session before a proposal is refused for an unread place

WHEN the judgement of the proposal judge meets the condition of [JDG-B17](judge-and-verdict.spec.md) THE engine SHALL run one more judge session for the proposal before it decides it, as [JDG-B18](judge-and-verdict.spec.md) says, in the working folder and with the read root of the first session.

- GIVEN a first judgement that grades a criterion PARTIAL, marks it unread and names a file and its lines in its `fix` WHEN the answer is read THEN a second session runs in the same working folder and with the same read root, and its prompt holds that `fix`
- GIVEN a first judgement that grades one criterion UNMET and another PARTIAL marked unread WHEN the answer is read THEN no second session runs and the proposal is refused `judge_not_met`

### PJG-B6 The second session decides

WHEN the second judge session of a proposal ends with a judgement THE engine SHALL decide the proposal from that judgement alone, as [JDG-B19](judge-and-verdict.spec.md) says, drafting it on the verdict PROCEED and refusing it `judge_not_met` ([PRP-B4](improvement-proposals.spec.md)) on any other.

- GIVEN a first judgement with a criterion PARTIAL marked unread and a second judgement that grades every criterion MET with evidence WHEN the proposal is decided THEN it is drafted
- GIVEN the same first judgement and a second judgement that grades one criterion UNMET WHEN the proposal is decided THEN it is refused `judge_not_met`

### PJG-B7 A proposal is judged by two sessions at most

WHEN the judgement of the second judge session of a proposal meets the condition of [JDG-B17](judge-and-verdict.spec.md) THE engine SHALL start no third session, as [JDG-B20](judge-and-verdict.spec.md) says, and decide the proposal from that judgement as PJG-B6 says.

- GIVEN a second judgement that marks its `gap` and fails no criterion WHEN the proposal is decided THEN two judge sessions ran and it is drafted
- GIVEN a second judgement that grades a criterion PARTIAL marked unread and sets no `gap` WHEN the proposal is decided THEN two judge sessions ran and it is refused `judge_not_met`

### PJG-B8 The record holds the judge's reading

WHEN the proposal judge has decided a proposal THE engine SHALL record in the proposal's `judge` field the verdict, `statuses` (the number, id and status of each criterion as [JDG-B13](judge-and-verdict.spec.md) reads it) and `summary` (the judge's summary, as one line passed through the scrubber, [SEC-B8](security.spec.md)), the last two taken from the judgement that decided it and empty when the judge gave none.

- GIVEN a judge that grades the first criterion UNMET and the other two MET WHEN the proposal is refused `judge_not_met` THEN `judge` holds the verdict, three entries of `statuses` with those statuses and the judge's `summary`
- GIVEN a judge whose summary holds a line break and a token that matches an API key pattern WHEN the proposal is recorded THEN `summary` is one line and the token is replaced
- GIVEN a judge whose answer holds no judgement block WHEN the proposal is refused THEN `judge` holds the verdict ESCALATE, an empty `statuses` and an empty `summary`
- GIVEN a proposal refused before its judge ran WHEN its record is read THEN it has no `judge` field

### PJG-B9 The record holds the calls the judge was refused

WHEN a call of the proposal judge is refused THE engine SHALL record the name of its tool in the `denied` list of the proposal's `judge` field, one entry for each refused call of each judge session of the proposal, in the order of the calls.

- GIVEN a first session whose read and then search were refused and a second session with no refused call WHEN the proposal is recorded THEN `denied` lists the read tool and then the search tool
- GIVEN a judge none of whose calls was refused WHEN the proposal is recorded THEN `denied` is empty

### PJG-B10 A proposal whose judge could not be started is refused

WHEN the folder of PJG-B3 or a file in it cannot be written THE engine SHALL refuse the proposal as `judge_not_run`, record the class of the error in the proposal's `judge_error` field and no `judge` field, start no judge session, and end the command with the error.

- GIVEN a judge folder whose patch file cannot be written WHEN the proposal is decided THEN no judge session ran, the proposal is refused `judge_not_run`, `judge_error` names the error's class and the record has no `judge` field

## Acceptance criteria

- PJG-AC1 (PJG-B1): Against the stand-in `claude`, a proposal judge's scripted read of a file the change rewrites is served with the text after the change, and its scripted read of a file the change leaves alone is served with the file as the package holds it
- PJG-AC2 (PJG-B2): Against the stand-in `claude`, a proposal judge's scripted read of the patch file of a patch of 100,000 characters is served with all of them, and its read of the measures file is served with the characters, prohibitions, reasons and prohibitions per reason, before and after, of each model-facing file the change alters
- PJG-AC3 (PJG-B3): The request of a proposal judge names the package folder as its working folder, no plugin folder and one read root outside the package folder, and that read root is not the state root, a run's folder or a folder above the package folder ([GRD-B13](independence-guard.spec.md))
- PJG-AC4 (PJG-B3): After a judge that opened the patch file and the measures file, the patch of the proposal and the last commit of its branch hold the proposer's change and no file made for the judge
- PJG-AC5 (PJG-B4): The prompt of a proposal judge names the package folder as the working folder, the patch file and the measures file, and says that the paths of the patch are relative to the package folder
- PJG-AC6 (PJG-B1, PJG-B3): Against the stand-in `claude`, a proposal judge's scripted reads inside the package folder and inside its read root are served, and its scripted read of a path in the proposal's worktree outside both is refused ([GRD-B12](independence-guard.spec.md))
- PJG-AC7 (PJG-B5): A fixture judge whose first answer marks its only failing criterion unread gets exactly one more session before any decision, in the working folder and with the read root of the first session and with the first judgement's `fix` in its prompt, and one whose first answer fails a criterion UNMET beside a criterion marked unread gets none
- PJG-AC8 (PJG-B6): A fixture judge whose first answer marks a criterion unread after a refused read and whose second answer grades every criterion MET leaves the proposal drafted, and one whose second answer grades a criterion UNMET leaves it refused `judge_not_met` with the statuses of the second answer in its record
- PJG-AC9 (PJG-B7): A fixture judge whose second answer marks its `gap` and fails no criterion runs two sessions and no third and leaves the proposal drafted, and one whose second answer marks a criterion PARTIAL unread runs two sessions and no third and leaves it refused `judge_not_met`
- PJG-AC10 (PJG-B8, PJG-B9): The print of `improve show` ([PRP-B22](improvement-proposals.spec.md)) for a proposal refused `judge_not_met` holds under `judge` the verdict, the number, id and status of each criterion, the summary and the tool of each refused call of every judge session, a summary that held a line break and a token that matches an API key pattern is printed as one line with the token replaced, and a proposal refused before its judge ran has no `judge`
- PJG-AC11 (PJG-B10): A fixture proposal whose judge's patch file cannot be written starts no judge session, ends the command with the error, and leaves a record refused `judge_not_run` whose `judge_error` is the class of the error and which `improve show` prints with no `judge` field
