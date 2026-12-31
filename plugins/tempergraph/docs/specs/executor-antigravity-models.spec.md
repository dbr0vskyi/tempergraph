# Antigravity model binding

## Purpose

The models the `antigravity` executor binds. The engine's own size names bind to Gemini models only, by default and by every other way a name is bound, except `inherit`, which passes no model so that the tool's own default runs with no family check, because the tool also lists models of the vendor behind the default executor. The effort is part of a listed model's name, so the engine's effort word picks a name and not a flag. The model a session really ran on is recorded, and a family that differs from the one asked for is said so. Facts about the listing come from [research `antigravity-cli-headless`](../research/antigravity-cli-headless.rsrch.md).

## Depends on

- `executor-interface.spec.md`: the default bindings of `claude` (EXI-B29)
- `executor-antigravity.spec.md`: the model the stream names at its start (EAG-B17)
- `executor-antigravity-command.spec.md`: the model and effort arguments of a session (AGC-B3)
- `executor-antigravity-admission.spec.md`: the closed list of refusal reasons and the line of what to do (EAD-B5)
- `run-settings-and-overrides.spec.md`: the settings `effort` and `fallback_alias` (RST-B18)
- Outside: the `agy models` listing, whose names and effort suffixes are the facts given

## Does not own

- The refusal of a slug the tool does not list: `executor-antigravity.spec.md`
- The form of a refusal and the closed list of its words: `executor-antigravity-admission.spec.md`
- The rows of the bindings file and the prices in them: `executor-interface.spec.md`

## Behaviours

### EAM-B1 Default sizes bind Gemini models

WHEN no bindings file or row binds an alias of `antigravity` THE executor SHALL bind `small` to `gemini-helium-low`, `medium` to `gemini-4-neon-medium` and `large` to `gemini-4-carbon-high`, each a model name of the Gemini family that the tool's own listing holds, and pass no model for `inherit`, so that the tool's own default runs and its family is not checked (the model it ran on is recorded, EAM-B5, with no `family_mismatch`, as EAM-B6 compares only a name asked for).

- GIVEN no bindings file WHEN `large` is bound on `antigravity` THEN the name is `gemini-4-carbon-high`, one the tool lists, and its first word is `gemini`
- GIVEN no bindings file WHEN `inherit` is bound on `antigravity` THEN no model is passed

### EAM-B2 A name of another family is refused

WHEN a model name bound for a session on `antigravity`, by a default, a bindings row, an `antigravity:<name>` alias or a fallback alias, has a first word other than `gemini` THE engine SHALL refuse the start at preflight with the reason `model_family`, naming the family of that first word: `claude` for `claude` and `unknown` for any other.

- GIVEN a bindings row that binds `large` on `antigravity` to a name that begins with `claude-` WHEN it is preflighted THEN it exits 2 with `model_family`, naming `claude`
- GIVEN an `antigravity:` alias of a name that begins with another word WHEN it is preflighted THEN it exits 2 with `model_family`, naming `unknown`
- GIVEN an `antigravity:` alias of a listed name that begins with `gemini-` WHEN it is preflighted THEN no refusal has that reason

### EAM-B3 The effort is part of the name

WHEN a session on `antigravity` has an effort THE executor SHALL pass as the model name the bound name without its suffix `-low`, `-medium`, `-high` or `-xhigh`, followed by `-` and the effort word, and pass no separate effort argument ([AGC-B3](executor-antigravity-command.spec.md)).

- GIVEN `large` bound to a listed name that ends in `-medium` and the effort `high` WHEN the session is launched THEN the model argument is that name ending in `-high` and no effort argument is passed
- GIVEN no effort WHEN the session is launched THEN the model argument is the bound name as it is bound

### EAM-B4 An effort the tool does not list is refused

WHEN the model name of EAM-B3 is not in the tool's listing THE engine SHALL refuse the start at preflight with the reason `effort_unlisted`, naming the bound model and the effort.

- GIVEN a listing whose names end in `-low`, `-medium`, `-high` and `-xhigh` and the effort `max` WHEN the run is preflighted THEN it exits 2 with `effort_unlisted`, naming the model and `max`
- GIVEN the effort `high` and a listing that holds the bound name with `-high` WHEN the run is preflighted THEN no refusal has that reason

### EAM-B5 The model a session ran on is recorded

WHEN the stream's `init` line names a model ([EAG-B17](executor-antigravity.spec.md)) THE engine SHALL record that model in the session's record beside the model the session was asked for.

- GIVEN an `init` line that names a model WHEN the session is recorded THEN the record holds the name asked for and the name the line gives
- GIVEN an `init` line that names no model WHEN the session is recorded THEN the record holds the name asked for and no model the session ran on

### EAM-B6 A family that differs is recorded

WHEN the model a session ran on has another family than the model it was asked for, the family being that of the name's first word (EAM-B2 names them), THE engine SHALL write the mark `family_mismatch`, naming both families, in the session's record and leave the session's outcome as it is.

- GIVEN a session asked for a name that begins with `gemini-` whose `init` line names one that begins with `claude-` WHEN it is recorded THEN its record holds `family_mismatch` naming `gemini` and `claude`
- GIVEN a session whose two names both begin with `gemini-` WHEN it is recorded THEN its record holds no such mark

### EAM-B7 A family that differs is in the status

WHEN the status of a thread is read for a unit that holds a session marked `family_mismatch` THE engine SHALL show the mark and both families in the unit's entry.

- GIVEN a thread whose unit has a session marked `family_mismatch` WHEN its status is read for that unit THEN the entry holds the mark and both families
- GIVEN a thread whose sessions hold no such mark WHEN its status is read THEN no entry holds it

## Acceptance criteria

- EAM-AC1 (EAM-B1): With no bindings file, `small`, `medium` and `large` on `antigravity` bind `gemini-helium-low`, `gemini-4-neon-medium` and `gemini-4-carbon-high`, each a name that a stand-in listing holds, `inherit` passes no model, and `claude` binds as [EXI-B29](executor-interface.spec.md) says
- EAM-AC2 (EAM-B2): A bindings row, an `antigravity:` alias and a fallback alias ([RST-B18](run-settings-and-overrides.spec.md)) that each bind a name of another first word are each refused at exit 2 with `model_family` naming `claude` or `unknown`, and a bindings file that only renames the aliases to listed Gemini names is not refused
- EAM-AC3 (EAM-B3, EAM-B4): For each of the four effort suffixes the model argument is the bound name with that suffix and no effort argument is given, and an effort whose name the listing lacks, `max` among them, exits 2 with `effort_unlisted` ([EAD-B5](executor-antigravity-admission.spec.md)) naming the model and the effort
- EAM-AC4 (EAM-B5): A stand-in stream whose `init` line names a model gives a record that holds the name asked for and the name given, and one whose `init` line names none gives a record with no model the session ran on
- EAM-AC5 (EAM-B6, EAM-B7): A stand-in stream whose `init` line names a model of another family than the one asked for gives a record and a status entry that hold `family_mismatch` and both families with the outcome unchanged, and a stream of one family gives neither
