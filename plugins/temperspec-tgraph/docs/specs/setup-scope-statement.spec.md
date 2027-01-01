# Setup scope statement

## Purpose

When the request names none of the component folders of a repository that has no overview spec, the setup step specifies every component and its setup note says that the request named none, so that whoever reads the note sees why no component folder was left without a spec. This spec states where the note says it, the words it says it in, and how the setup check reads them. Part of the [overview](overview.spec.md).

## Depends on

- `setup.spec.md`: the criterion `ts-set-fallback`, and which component folders setup specifies
- `parallel-reading.spec.md`: what a component folder is (PRL-B4)

## Does not own

- Which component folders setup specifies, and the overview's line for each one it lists with no spec yet: `setup.spec.md`

## Behaviours

### SSS-B1 The setup step is told where to state that the request names no component folder

WHEN the setup step is briefed on a repository with no overview spec and one or more component folders ([PRL-B4](parallel-reading.spec.md)), and the request names none of them ([setup](setup.spec.md), `ts-set-fallback`), THE workflow SHALL tell the step to write under `Not covered` in its setup note that the request names no component folder.

- GIVEN a repository with no overview spec, the folders `alpha/` and `beta/`, and a request that names neither WHEN the setup step is briefed THEN its brief tells it to write under `Not covered` that the request names no component folder
- GIVEN the same repository and a request that names `alpha/` WHEN the setup step is briefed THEN its brief does not tell it to write that the request names no component folder
- GIVEN a repository that holds an overview spec WHEN the setup step is briefed THEN its brief does not tell it to write that the request names no component folder

### SSS-B2 The words are found under Not covered in whatever letter case

WHEN the setup check reads the setup note of a repository and a request as SSS-B1 describes, and the `Not covered` section holds the words `the request names no component folder`, in whatever letter case and with whatever white space, a line break included, between them, with or without other words around them, THE setup check SHALL pass the criterion `ts-set-fallback`.

- GIVEN a `Not covered` section whose bullet opens with the words spelled with a capital first letter, followed by a comma and other words WHEN the check reads the note THEN the criterion passes
- GIVEN a `Not covered` section that holds the words in capitals, broken by a line break and an indent after `names` WHEN the check reads the note THEN the criterion passes
- GIVEN a `Not covered` section whose bullet holds the words in lower case, with other words before them and after them WHEN the check reads the note THEN the criterion passes

### SSS-B3 A note without the words under Not covered fails

WHEN the setup check reads the setup note of a repository and a request as SSS-B1 describes, and the `Not covered` section holds no such words (SSS-B2), THE setup check SHALL fail the criterion `ts-set-fallback`, also when another section of the note holds them.

- GIVEN a `Not covered` section that holds `None` and an `Anomalies` section that holds the words WHEN the check reads the note THEN the criterion fails
- GIVEN a note that holds the words in no section WHEN the check reads the note THEN the criterion fails

### SSS-B4 The fix says where and what to write

WHEN the setup check fails the criterion `ts-set-fallback` THE fix of its finding SHALL name the `Not covered` section and the words `the request names no component folder`.

- GIVEN a note that fails the criterion WHEN a step writes under `Not covered` a capitalised sentence that begins with the words the fix names, and the check reads the note again THEN the criterion passes
- GIVEN the same note WHEN a step writes under `Not covered` the words the fix names in lower case, as the fix gives them, and the check reads the note again THEN the criterion passes

## Acceptance criteria

- SSS-AC1 (SSS-B1): The brief of the setup step tells it to write under `Not covered` that the request names no component folder on a repository with no overview spec and two component folders when the request names neither, and does not tell it so when the request names one of them or when the repository holds an overview spec
- SSS-AC2 (SSS-B2): For a request that names no component folder, the setup check passes `ts-set-fallback` on a note whose `Not covered` section holds the words with a capital first letter and other words after them, on a note that holds them in capitals with a line break and an indent after `names`, and on a note that holds them in lower case with other words before and after them
- SSS-AC3 (SSS-B3): For a request that names no component folder, the setup check fails `ts-set-fallback` on a note whose `Not covered` section holds `None` and whose `Anomalies` section holds the words, and on a note that holds the words in no section
- SSS-AC4 (SSS-B4): The fix of the finding for a note that holds the words in no section names `Not covered` and the words `the request names no component folder`, and the same note passes `ts-set-fallback` once its `Not covered` section holds them as the start of a capitalised sentence
