Generated files are written by whichever copy of the tool is installed on the machine, not by the source in the repository.

Acceptance criteria:
1. A rebuild may declare `import_dirs`, and its command imports from those folders first
2. An `import_dirs` folder outside the workspace is refused before the command runs
3. The generated files in the change come from the repository's own source
4. A failure caused by another source names that source
5. A spec is edited only where it would otherwise be false
