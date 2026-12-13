"""The changelog package: one entry per merged change."""


def entries(changes: list[dict]) -> list[dict]:
    return [{"title": c["title"], "date": c["date"]} for c in changes]
