`tool summary <file>` prints the count of lines and of words of a text file, and a missing file exits 1.

Acceptance criteria:

1. `tool summary` on a file of two lines and five words prints `2 lines, 5 words`
2. `tool summary` on an empty file prints `0 lines, 0 words`
3. `tool summary` on a missing file exits 1 and names the file
