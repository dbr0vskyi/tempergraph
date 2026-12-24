"""Names that copies leave out."""

SKIPPED = ("private",)


def is_skipped(name):
    return name.lower() in SKIPPED
