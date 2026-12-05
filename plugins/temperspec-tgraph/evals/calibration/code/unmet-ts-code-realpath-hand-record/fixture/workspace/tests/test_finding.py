from tool.finding import count_failed


def test_two_failed_findings_are_counted():  # AC 1
    findings = [
        {"test": "a", "status": "fail", "severity": "blocker"},
        {"test": "b", "status": "fail", "severity": "warning"},
        {"test": "c", "status": "pass", "severity": "blocker"},
    ]
    assert count_failed(findings) == 2
