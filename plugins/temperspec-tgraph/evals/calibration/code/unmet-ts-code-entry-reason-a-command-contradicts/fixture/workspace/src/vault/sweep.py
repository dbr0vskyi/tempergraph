"""Which archives are old enough to go."""

LIMIT_DAYS = 30


def is_stale(age_days):
    return age_days > LIMIT_DAYS
