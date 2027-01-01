from tests.conftest import coverage_summary


def test_critical_paths_are_checked_independently():
    report, failures = coverage_summary({"users": 63.9, "devices": 83, "enrollments": 100})
    assert "| devices | 83.00% | 83% | 90% |" in report
    assert failures == ["users coverage 63.90% is below 64%"]


def test_coverage_at_each_minimum_passes():
    _, failures = coverage_summary({"users": 64, "devices": 83, "enrollments": 90})
    assert not failures
