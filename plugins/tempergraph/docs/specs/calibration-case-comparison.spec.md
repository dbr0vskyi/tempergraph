# Calibration case comparison

## Purpose

How `evals add` decides that an offered fixture holds none of the thread's own text, so that a case from a real run enters a workflow package only as a rewrite. The behaviours CCI-B7 to CCI-B9 are split from [calibration-case-intake](calibration-case-intake.spec.md) by capability, keeping their ids. The **local evidence of a thread** is its request and inputs, the account and the produced values and artifacts of each step attempt, each answer and feedback text a person gave it and each review read for it ([FBK-B15](feedback-and-judge-reliability.spec.md)). The **plain form** of a text is the text in Unicode normalisation form NFKC with its letters case folded, in which each run of characters that are neither letters nor digits is one space and no space stands at either end. The comparison looks for the lines of the thread's local evidence in each file of the fixture and in each name of a file or a folder in it. It sees the same text only: a zero-width character, a look-alike letter of another script, words in another order and a paraphrase make other text, and none is refused. It reads a line break as a space and also, for one or two breaks of a file, as nothing, so that a line broken inside a word is found. Besides the comparison, the engine refuses a line that is nothing but an e-mail address or a token of a known secret shape, whatever its length and whether or not the thread holds it. It is a net for copied text and no proof that a rewrite is neutral: a refusal costs the author a rewrite of the lines it names, a neutral line that spells a line of the thread once breaks are read as nothing, or that is only an identifier shaped like a token, is refused like a copy, and the person who reviews the case before it is committed remains the control. People who calibrate a judge depend on it.

## Depends on

- `ask-unit.spec.md`: answers as the judge was given them (ASK-B3)
- `durability-and-resume.spec.md`: the thread's checkpoint history
- `feedback-and-judge-reliability.spec.md`: review text stays in local evidence (FBK-B15)
- `local-observability-store.spec.md`: the run folder's `evidence/` and `answers/` (LOS-B8)
- Outside: the Unicode standard (UTF-8, normalisation form NFKC and case folding)
- Outside: the JSON and JSON Lines formats

## Does not own

- Building a draft, adding the case and declaring a reach: `calibration-case-intake.spec.md`
- The case set's fields, labels, scores and the acceptance bar: `judge-calibration.spec.md`

## Behaviours

### CCI-B7 A fixture that holds a line of the thread's text is refused

WHEN `evals add` is offered a fixture file that holds a line of the thread's local evidence, unchanged or in the presentation and position that CCI-B15, CCI-B16 or CCI-B24 states, THE engine SHALL exit 2 and write nothing, in the package or under the state root.

- GIVEN a fixture whose `account.md` holds a line of a step's account WHEN it is added THEN the verb exits 2 and writes nothing
- GIVEN a fixture whose `request.md` holds a line of a review read for the thread ([FBK-B15](feedback-and-judge-reliability.spec.md)) WHEN it is added THEN the verb exits 2 and writes nothing
- GIVEN a fixture whose `workspace/` files are the UTF-8 text files of the commit the judge graded and hold no line of the thread's local evidence WHEN it is added THEN the case is added with those files

### CCI-B8 A refusal names places and never text

WHEN `evals add` refuses a fixture THE engine SHALL name each file that holds a refused text with the number of the line on which its first such text begins, and print, log and write no text of the thread, whether it stood in a line, in a string or in a name.

- GIVEN a fixture file whose 7th line holds a line of the request WHEN it is refused THEN the output names the file and 7 and holds none of that line
- GIVEN a thread whose request, account and feedback each carry a canary WHEN a fixture holding each canary is refused and a clean rewrite is then added THEN the canary is in no file of the package and in no output of the verb at any step

### CCI-B9 Lines that identify nothing are not compared

WHEN `evals add` looks for the lines of the thread's local evidence THE engine SHALL look for a line only when its plain form holds at least 20 characters.

- GIVEN two lines of the request, one of 19 characters and one of 20, each offered alone in a fixture file WHEN they are compared THEN only the file with the line of 20 characters is refused
- GIVEN a line of the request made of 30 characters of punctuation WHEN a fixture file holds it THEN the file is not refused
- GIVEN a line of the request of 19 characters WHEN a fixture file holds it inside a longer line THEN the file is not refused

### CCI-B14 The strings of a JSON file are compared as text

WHEN `evals add` is offered a fixture file whose name ends in `.json` or `.jsonl`, in any letter case, THE engine SHALL look for the lines of the thread's local evidence, besides in the text of the file, in the strings it holds, names of members and values alike at any depth, read in the order they stand as one text in which each string starts a line.

- GIVEN a JSON file whose string holds two lines joined by an escaped line break, the first a line of an answer WHEN it is added THEN the verb exits 2 and names the file and the line on which the string begins
- GIVEN a JSON-lines file whose second document holds, three levels deep, a string that holds a line of the account WHEN it is added THEN the verb exits 2 and names the file and 2
- GIVEN a line of the request of eight words broken over two strings of a list WHEN it is added THEN the verb exits 2

### CCI-B15 A line of the thread's text is refused in any presentation

WHEN a line of a fixture file has the same plain form as a line of the thread's local evidence, so that the two differ only in letter case, in the white space, punctuation or symbols between and around their words (runs of spaces and no-break spaces included), or in a quotation mark or list marker before or after, THE engine SHALL refuse the file as CCI-B7 states.

- GIVEN a line of the request offered in capitals, after `- `, with two spaces between words, a no-break space and a full stop at its end WHEN it is added THEN the verb exits 2 and names the file and the line
- GIVEN a line of the request with one word replaced by another WHEN it is added THEN the verb does not refuse it
- GIVEN a line of the request offered with an accent on a letter that carries none in the thread's line WHEN it is added THEN the verb does not refuse it

### CCI-B16 A line of six words or more is refused inside longer text

WHEN a line of the thread's local evidence of at least six words (a word being what stands between white space in the line) occurs in the plain form of a fixture file's text inside a longer line or across line breaks THE engine SHALL refuse the file as CCI-B7 states.

- GIVEN a line of the account of eight words that a fixture file holds inside a longer line WHEN it is added THEN the verb exits 2 and names the file and the line on which the account's line begins
- GIVEN a line of the account of eight words broken after its fourth word over two lines of a fixture file WHEN it is added THEN the verb exits 2 and names the file and the line of its first half
- GIVEN a line of the account of five words and 30 characters that a fixture file holds inside a longer line WHEN it is added THEN the verb does not refuse it

### CCI-B17 A file that is not UTF-8 text is refused

WHEN `evals add` is offered a fixture file that holds a sequence of bytes that is not valid UTF-8, or a NUL byte, THE engine SHALL exit 2, write nothing and name the file.

- GIVEN a file that holds a line of the request followed by one byte that is not valid UTF-8 WHEN it is added THEN the verb exits 2 and names the file
- GIVEN a UTF-16 file that starts with a byte-order mark, or a file compressed with gzip, WHEN it is added THEN the verb exits 2 and names the file
- GIVEN a file of UTF-8 text with accented letters and no NUL byte WHEN it is added THEN the verb does not refuse it for its encoding

### CCI-B18 A name that holds a line of the thread's text is refused

WHEN the plain form of a line of the thread's local evidence of at least six words occurs in the plain form of the name of a file or of a folder of an offered fixture THE engine SHALL exit 2, write nothing and name the folder that holds the name, printing no part of the name.

- GIVEN a file whose name is a line of the request of eight words joined by hyphens and ended by `.md` WHEN it is added THEN the verb exits 2, names the folder that holds the file and prints none of the name
- GIVEN a folder whose name contains a line of an account of six words or more WHEN it is added THEN the verb exits 2 and names the folder that holds it

### CCI-B19 The records the comparison reads

WHEN `evals add` looks for the lines of the thread's local evidence THE engine SHALL read the values of each checkpoint of the thread's history ([DUR](durability-and-resume.spec.md)) and the files under the run's `evidence/` and `answers/` folders ([LOS-B8](local-observability-store.spec.md)), each answer also as the judge was given it ([ASK-B3](ask-unit.spec.md)), and no other record, the run log and the session logs among them.

- GIVEN a person's feedback that only a value of a checkpoint holds WHEN a fixture that holds it is offered THEN the verb exits 2
- GIVEN an answer that only a file under `answers/` holds WHEN a fixture that holds it is offered THEN the verb exits 2
- GIVEN a line that only the run log holds WHEN a fixture that holds it is offered THEN the verb does not refuse it

### CCI-B20 A refusal says what the comparison is

WHEN `evals add` refuses a fixture for what it holds or cannot read THE engine SHALL say in its message that the comparison is a net for copied text and no proof that a rewrite is neutral, that lines CCI-B9 leaves out and records CCI-B19 leaves out are not compared, that an e-mail address or a token is refused only when it is all that a line holds (CCI-B25 to CCI-B27), and that the person who reviews the case remains the control.

- GIVEN a fixture that holds a line of the request WHEN it is refused THEN the message says that the comparison is a net for copied text and no proof of a neutral rewrite, that the lines and records the comparison leaves out are not compared, that an e-mail address or a token is refused only when it is all that a line holds and that the person who reviews the case remains the control, and it holds none of that line
- GIVEN a fixture file that is not UTF-8 text WHEN it is refused THEN the message says the same
- GIVEN a fixture whose only refused line is an e-mail address of 18 characters WHEN it is refused THEN the message says the same

### CCI-B24 A line of the thread's text broken inside a word is refused

WHEN a line of the thread's local evidence occurs in a fixture file as CCI-B15 or CCI-B16 states once one or two of the file's line breaks are read as nothing instead of as a space, THE engine SHALL refuse the file as CCI-B7 states, a `.json` or `.jsonl` file being read as CCI-B14 states.

- GIVEN a line of the account of eight words broken inside two of its words over three lines of a fixture file WHEN it is added THEN the verb exits 2 and names the file and the line of its first piece
- GIVEN the same line broken inside three of its words over four lines WHEN it is added THEN the verb does not refuse the file for that line
- GIVEN a neutral rewrite whose two lines, joined with no space, spell a line of the thread WHEN it is added THEN the verb refuses it, and the same rewrite with those two lines reworded is added

### CCI-B25 A line that is only an e-mail address is refused

WHEN a line of a fixture file, or a string of a `.json` or `.jsonl` file read as CCI-B14 states, holds nothing but one e-mail address (no white space, one `@` with a character before it, and a `.` with a character on each side of it after the `@`) once the white space, list marker and punctuation at its ends are taken off, THE engine SHALL refuse the file as CCI-B7 states, whatever the length of the line, naming the file and the line and printing none of it.

- GIVEN a line of 18 characters that is only an e-mail address WHEN it is added THEN the verb exits 2, names the file and the line and prints no part of the address, although CCI-B9 leaves the line out
- GIVEN a line that is only `a@b` WHEN it is added THEN the verb does not refuse it
- GIVEN a line that holds a word and then an e-mail address WHEN it is added THEN the verb does not refuse it for that line

### CCI-B26 A line that is only a long mixed token is refused

WHEN a line of the kind CCI-B25 states holds nothing but one token of 16 or more ASCII letters, digits, hyphens and underscores that holds a letter and a digit, THE engine SHALL refuse the file as CCI-B25 states.

- GIVEN a line that is only `release-2026-12-09` WHEN it is added THEN the verb exits 2 and names the file and the line
- GIVEN the same text after a word on its line WHEN it is added THEN the verb does not refuse it for that line
- GIVEN a line that is only a token of 15 letters and digits and a line that is only a token of 20 letters WHEN they are added THEN the verb refuses neither as a secret

### CCI-B27 A line that is only a token with a known credential prefix is refused

WHEN a line of the kind CCI-B25 states holds nothing but one token that begins with `sk-`, `ghp_`, `gho_`, `ghu_`, `ghs_`, `ghr_`, `github_pat_`, `xoxa-`, `xoxb-`, `xoxp-`, `xoxr-`, `xoxs-`, `AKIA` or `AIza` and goes on for at least eight more ASCII letters, digits, hyphens or underscores, THE engine SHALL refuse the file as CCI-B25 states.

- GIVEN a line that is only `AKIA` and eight capital letters WHEN it is added THEN the verb exits 2 and names the file and the line
- GIVEN a line that is only `AKIA` and seven capital letters WHEN it is added THEN the verb does not refuse it
- GIVEN a line that holds a word and then a token that begins with `ghp_` and goes on for twelve letters and digits WHEN it is added THEN the verb does not refuse it for that line

## Acceptance criteria

- CCI-AC6 (CCI-B7, CCI-B8): A fixture thread whose request, account and feedback each carry a canary refuses a fixture that holds each canary line with exit 2, names the file and the line number and prints no line, and after a clean rewrite is added the canary is in no file of the package and in no output of the verb, before and after
- CCI-AC7 (CCI-B7): A fixture whose `workspace/` files are the UTF-8 text files of the commit the judge graded, and whose files hold no line of the thread's local evidence, is added as a case that holds those files
- CCI-AC8 (CCI-B9): A request line of 19 characters is accepted and the same line of 20 characters is refused, and a line of punctuation only is accepted
- CCI-AC11 (CCI-B14): A fixture thread whose answer, request, account, feedback and review each carry a canary refuses a `.json` file and a `.jsonl` file that hold each canary in a string, escaped and nested three deep, with exit 2, the file and the line the string begins on named and no text printed; it refuses a `.json` file that does not parse and holds a canary line as the text it is, and it refuses the draft's own `references.json` and `subject.json`, kept as drafted, when they hold a canary
- CCI-AC12 (CCI-B15, CCI-B16): A canary line of the request of eight words is refused when a fixture file holds it with other capitals, with doubled spaces, with a no-break space, after a list marker, after a quotation mark, before a full stop, broken over two lines and inside a longer line, one form to a file; a copy with one word replaced and a copy with an accent added are not refused, and a line of five words inside a longer line is not refused
- CCI-AC13 (CCI-B17): A fixture file in UTF-16 with a byte-order mark, a gzip file, a file with a NUL byte and a file that holds a canary line followed by a byte that is not UTF-8 are each refused with exit 2, nothing written and the file named, and a UTF-8 file with accented letters is not refused for its encoding
- CCI-AC14 (CCI-B18): A canary line of the request of eight words used as the name of a file and as the name of a folder is refused with exit 2, nothing written, the folder that holds the name named and no part of the canary printed
- CCI-AC15 (CCI-B19): A canary that only a value of a checkpoint of the thread holds, one that only a file of its `evidence/` folder holds and one that only a file of its `answers/` folder holds are each refused, and a canary that only the run log holds is not
- CCI-AC16 (CCI-B20): The message of a refusal for a line, for a name, for a file that is not UTF-8 text and for a line that is only an e-mail address of 18 characters says that the comparison is a net for copied text and no proof of a neutral rewrite, that the lines CCI-B9 leaves out and the records CCI-B19 leaves out are not compared, that an e-mail address or a token is refused only when it is all that a line holds and that the person who reviews the case remains the control, and holds no text of the thread
- CCI-AC20 (CCI-B24): A canary line of the request of eight words, broken inside one of its words over two lines and inside two of its words over three lines of a fixture file, one form to a file, is refused with exit 2, the file and the line of its first piece named and no text printed, the same line broken inside three of its words is not refused for it, and the same breaks between two strings of a `.json` file are refused
- CCI-AC21 (CCI-B25, CCI-B26, CCI-B27): A fixture file with a line that is only an e-mail address of 18 characters, only a token of 16 letters and digits, only `AKIA` and eight capital letters, one form to a file, is refused with exit 2, the file and the line named and no part of the line printed, and `a@b`, a token of 15 letters and digits, a token of 20 letters, `AKIA` and seven capital letters and an address or a token after a word on its line are not refused for it, and the same lines as strings of a `.json` file are refused
