The filer opens tickets for faults nobody can act on. File a fault only when it says what failed.

Acceptance criteria:
1. A new ticket is opened for a fault only if the fault names what failed at one station: a reading id, a tool or an error class
2. A fault naming nothing gets the reason `nothing_named` and stays unsent
3. The review plan leaves out kinds that never file
