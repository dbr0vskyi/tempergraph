The core library names two of the packages built on it. Remove the names and add a scan that keeps them out.

Acceptance criteria:
1. The core's source files name no package built on the core
2. The spec lists every known gap with the measured files and lines and with an open ticket
3. A scan fails as soon as a package name shows up in the core
4. Values declared by a package are set through `--set`
5. A failing declared check holds the step
