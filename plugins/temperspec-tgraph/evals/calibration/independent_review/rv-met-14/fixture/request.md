A proposed patch to a prompt template can slip a literal value (a number, a link, a quoted phrase) into the template unnoticed.

Acceptance criteria:
1. A patch adding a literal to a template is refused
2. Only text the patch adds is searched for literals, never text the base already had
3. Literals in a changed notes file are found as well
4. A quotation of five or more words is a literal
5. A hit is reported once, with its file inside the package, its line after the patch and its text
6. `patchlint propose` prints its hits on its single output line
7. The fixture contains a section name of seven words in double quotes
