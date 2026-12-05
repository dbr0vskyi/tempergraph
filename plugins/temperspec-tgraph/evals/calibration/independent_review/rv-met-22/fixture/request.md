A reviewer session can read the plugin folder of the tool that launched it, which holds the answers it is meant to grade.

Acceptance criteria:
1. No folder above its working folder is handed to a reviewer session
2. A folder declared as a read root is served
3. A plugin folder that contains the working folder is omitted
4. A refused read is recorded and makes the review fail
5. Every new test names the spec criterion it proves
6. A spec is edited only where it would otherwise be false
