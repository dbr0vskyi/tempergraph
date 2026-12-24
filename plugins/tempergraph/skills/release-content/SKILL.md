---
name: release-content
description: Write or improve the release content of one version's change notes, the line and group of each entry and the release object a reader sees, and check it with the repository check. Use when the person says "write the release notes", "make the release content readable" or when the repository check refuses a raised version for its readable parts.
---

# Write the release content of a version

You write the readable parts of one version's change notes: a `line` and a `group` in each entry, and the `release` object. The repository check decides whether they are enough; you read its output, never guess it.

You change only the `line`, the `group` and `release`, and you name a verb, option, field or key only in a code span that the notes' texts hold.

`<notes>` is the version's change-notes file, and `<base>` is the revision the version is raised from (the merge base with the default branch, or the previous tip).

## Never

- Change another field of the notes than those three. Every other field of every entry is the author's.
- Name a verb, option, field or key outside a code span, or in a code span that the notes' texts (`subject`, `note`, `migrate`) do not hold.
- Name a package or a workflow.
- Commit before the person's yes, push, or open a pull request.
- Run a command that is not in the steps below. `tempergraph evals bar` is one of them; never `evals score`, `run` or `replay`, which spend.

## Steps

1. **Read.** Read `<notes>` in full: every entry's `id`, `kind`, `breaking`, `subject`, `note` and `migrate`, and any `line`, `group` or `release` already there. When a note names a verb and you are unsure how it is spelled, read it with `tempergraph help <verb>`; write it in a line only as the note's own text spells it.
2. **Write the entries.** Give each entry a `line`: one sentence a reader understands, at most 25 words and 200 characters, that says what changed for them. Give each a `group`: a short topic heading; entries of one topic share the same words.
3. **Write the release.** Put in `release`: a `summary` of at most 80 words; `highlights`, a list of short texts (at least one); `upgrade`, a list of steps, each with a `text` and the `ids` of the entries it covers, for every `breaking` entry and every entry whose `migrate` action is not `none` (when there is none, leave `upgrade` out). For the engine's notes add a `title` of at most 12 words and an `intro` of at most 60 words. Every code span in a line, summary, highlight, step, title or intro occurs in the texts of the notes.
4. **Show.** Show the person the `line` and `group` of each entry and the `release` as written, and ask one question: shall I save and commit them. Change nothing else in the file.
5. **Commit.** After a yes, write the file and commit it locally with `git add <notes>` and `git commit` (one commit of that file). The check reads revisions, so it needs the commit.
6. **Check.** The check runs only in a repository that holds `.github/check-versions.py`. Where that file exists, run `python .github/check-versions.py --base <base> --head HEAD`. Where it does not, skip this step and run nothing.
7. **Mend.** For each fault the check prints, edit only the `line`, the `group` or `release`, commit the file again and run the check again. Stop when it passes or when a fault needs a change outside those fields. Where the check did not run, there is nothing to mend.
8. **Judge states.** For each workflow package the version ships, run `tempergraph evals bar <workflow>` (free, no model call; with no workflow it prints every registered one) from a checkout of the release commit, and keep its lines as they are. Name each gate that is `unscored`, `stale` or `below_bar`, with one sentence on what is planned for it or "accepted as is for this release". Give these to the person for the pull request section "Judge states" (`CONTRIBUTING.md`); write nothing of them into the notes. A state never makes the check fail.
9. **End.** Where the check ran, say whether it passed. Name each fault you could not mend with the file and the id or span the check printed, and who must change it. Where the check did not run, say that the check cannot run in that repository and the content has not been checked, never that it passed.
