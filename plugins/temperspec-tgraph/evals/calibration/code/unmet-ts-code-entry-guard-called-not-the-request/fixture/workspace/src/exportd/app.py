"""The request handler of the service."""

from exportd.guards import require_token


def handle(path, headers):
    if path == "/export":
        refused = require_token(headers)
        if refused:
            return refused, ""
        return 200, "a,b\n1,2\n"
    return 404, ""
