On a bad day the sender opens dozens of tickets. Cap the number of new tickets per day.

Acceptance criteria:
1. With no file setting it, `settings show` prints `send.daily_cap` as 4, from the `built-in` layer
2. At most the cap of new tickets is opened per day, counting what the host lists plus what the current call has sent
3. A ticket above the cap stays in the queue, marked as kept for the cap
4. A dry run shows which tickets a real send would keep back
5. If the count cannot be read, every new ticket is kept and the note says `count_unknown`
