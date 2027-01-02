from tests.conftest import coverage_summary


def test_critical_paths_are_checked_independently():
    report, failures = coverage_summary({"users": 63.9, "devices": 83, "enrollments": 100})
    assert "| devices | 83.00% | 83% | 90% |" in report
    assert failures == ["users coverage 63.90% is below 64%"]


def test_coverage_at_each_minimum_passes():
    _, failures = coverage_summary({"users": 64, "devices": 83, "enrollments": 90})
    assert not failures


def test_action_fails_only_the_regressing_app(tmp_path, monkeypatch):
    from unittest.mock import Mock

    import pytest

    from tests import conftest

    summary = tmp_path / "summary.md"
    summary.write_text("Earlier step\n", encoding="utf-8")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    cov = Mock()
    cov.report.side_effect = [65, 82, 96]
    monkeypatch.setattr(conftest, "Coverage", lambda config_file: cov)
    session = Mock()
    session.config.option.collectonly = False
    session.config.getoption.return_value = False
    conftest.pytest_sessionfinish(session, pytest.ExitCode.OK)
    assert session.exitstatus == pytest.ExitCode.TESTS_FAILED
    assert summary.read_text(encoding="utf-8").startswith("Earlier step\n### Backend")
    session.config.get_terminal_writer().line.assert_called_once_with(
        "ERROR: devices coverage 82.00% is below 83%", red=True
    )


def test_local_and_targeted_runs_skip_app_gates(tmp_path, monkeypatch):
    from unittest.mock import Mock

    import pytest

    from tests import conftest

    session = Mock()
    session.config.option.collectonly = False
    session.config.getoption.return_value = False
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    coverage = Mock()
    monkeypatch.setattr(conftest, "Coverage", coverage)
    conftest.pytest_sessionfinish(session, pytest.ExitCode.OK)
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary.md"))
    session.config.getoption.return_value = True
    conftest.pytest_sessionfinish(session, pytest.ExitCode.OK)
    coverage.assert_not_called()
