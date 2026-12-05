"""Findings and their count."""


def make_finding(test, status):
    return {"test": test, "status": status}


def count_failed(findings):
    return sum(1 for finding in findings if finding["status"] == "fail")
