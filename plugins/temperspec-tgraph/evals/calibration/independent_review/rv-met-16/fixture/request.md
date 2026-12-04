Two timing tests fail on a busy machine because they compare against fixed milliseconds.

Acceptance criteria:
1. Timing tests compare with a time measured in the same test on the same machine
2. The failing-hook test still proves that the failing path costs at most four times the healthy path
3. The shared timing helper is tested itself
