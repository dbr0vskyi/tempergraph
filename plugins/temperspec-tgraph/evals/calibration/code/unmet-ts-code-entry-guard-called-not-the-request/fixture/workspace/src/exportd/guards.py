"""Checks a request passes before a page is served."""

TOKEN = "s3cret"


def require_token(headers):
    if headers.get("X-Token") != TOKEN:
        return 401
    return None
