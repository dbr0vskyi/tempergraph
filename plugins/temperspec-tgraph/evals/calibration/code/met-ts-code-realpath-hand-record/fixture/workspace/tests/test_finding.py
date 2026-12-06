from tool.finding import count_failed, make_finding


def test_two_failed_findings_are_counted():  # AC 1
    findings = [make_finding("a", "fail"), make_finding("b", "fail"), make_finding("c", "pass")]
    assert count_failed(findings) == 2
