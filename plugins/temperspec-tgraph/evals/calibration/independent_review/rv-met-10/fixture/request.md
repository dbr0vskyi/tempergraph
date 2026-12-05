The test suite of each package runs as one slow case. Split it into one case per test file.

Acceptance criteria:
1. Every test file of a package becomes a case of its own
2. A failing case names its file
3. Taken together, the cases collect exactly the test ids that a single collection of the package's test folder collects
4. A file that a running job owns in the state folder does not fail the session
5. Every new test names the spec criterion it proves
