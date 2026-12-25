# Can the loop tell from what it reads that a comment's author has write access?

## Problem statement

The third criterion of the task `dc1` counts a closing comment of a person or an agent with write access that names a duplicate. The loop classes an author from what the code host says with each comment (BND-B14). Which accounts the criterion takes in, and what a stricter reading would need, decides whose words bind a cause (gap G6 of that task).

## Sources consulted

| Source | Type | Where |
|---|---|---|
| GitHub REST: get repository permissions for a user | docs | https://docs.github.com/en/rest/collaborators/collaborators#get-repository-permissions-for-a-user |
| GitHub REST: check if a user is a repository collaborator | docs | https://docs.github.com/en/rest/collaborators/collaborators#check-if-a-user-is-a-repository-collaborator |
| The engine's code host client | code | `plugins/tempergraph/engine/src/tempergraph/improve/codehost.py` |

## Key findings

### F1 A comment read gives the author's association and no permission `supported`

The read of an issue's comments keeps each comment's id, text, time and author kind (`codehost.py`, lines 201-208). The kind is a person's for an account of type `User` whose `author_association` is `OWNER`, `MEMBER` or `COLLABORATOR` and that is no bot (lines 83-94). The client has no read of an account's permission.

### F2 The host tells a permission level through a read per account `supported`

The permission read returns `admin`, `write`, `read` or `none` for one account, with the maintain role given as `write` and the triage role as `read`, and it counts every grant of the repository, its teams and its organization.

### F3 A collaborator or a member may hold read only `inferred`

A permission read can answer `read` for a collaborator, since the triage role maps to it (F2), and an association says how an account is tied to the repository and not what it may write (F1).

### F4 The permission read states no access level for its caller `supported`

Its page names no access level or token permission that the caller needs.

### F5 The collaborator check asks push access of its caller `supported`

"The authenticated user must have push access to the repository to use this endpoint." The client uses this check for the authors of a pull request's commits (`codehost.py`, lines 313-319).

## Conclusions

1. Standing as owner, member or collaborator is not the same as write access: it takes in accounts that may hold read only (F1, F3).
2. Counting only accounts with write access needs one more read for each account that names a target (F1, F2).

## Open questions

- Whether the permission read answers a caller with no push access, as on the repository of an upstream report, could not be read from the sources (F4, F5).
