A change to a page template is merged with its generated pages stale. Make the build step regenerate what a change touches and fail on a stale file.

Acceptance criteria:
1. The project file declares each rebuild with its inputs and its command
2. Changing an input runs the rebuild that lists it
3. The step fails when a rebuild alters a committed file
4. A failing rebuild is named in the failure
5. Each problem a failing rebuild's command reports returns as its own numbered finding
6. A package's build info is regenerated whenever its schema changes
