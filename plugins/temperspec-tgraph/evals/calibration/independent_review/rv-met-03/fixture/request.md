A dry run of the reminder sender only says how many reminders it would send. Make it keep the text it would send.

Acceptance criteria:
1. A customer's dry-run record contains the subject and body of the reminder it would create, or the wording of the follow-up note
2. A dry-run draft equals, byte for byte, what a real send would send, and a customer that a real send would silence gets no draft
3. Readers of the old `would_send` records report the same figures as before
4. No spec grows past its size budget
