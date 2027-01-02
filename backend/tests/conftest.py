"""Report critical-path coverage in the existing GitHub Actions pytest job."""

import os
from io import StringIO

import pytest
from coverage import Coverage
from coverage.exceptions import CoverageException

# Raise each baseline toward 90% as coverage improves.
MINIMUMS = {"users": 64, "devices": 83, "enrollments": 90}


def coverage_summary(scores):
    rows = [
        "### Backend coverage",
        "",
        "| App | Coverage | Minimum | Target |",
        "| --- | ---: | ---: | ---: |",
    ]
    failures = []
    for app, minimum in MINIMUMS.items():
        score = scores[app]
        rows.append(f"| {app} | {score:.2f}% | {minimum}% | 90% |")
        if score < minimum:
            failures.append(f"{app} coverage {score:.2f}% is below {minimum}%")
    return "\n".join(rows) + "\n", failures


def pytest_sessionfinish(session, exitstatus):
    # pytest-cov finishes writing data during pytest_runtestloop.
    summary_path = os.getenv("GITHUB_STEP_SUMMARY")
    if not summary_path or exitstatus or session.config.option.collectonly:
        return
    if session.config.getoption("--no-cov", default=False):
        return

    cov = Coverage(config_file="pytest.ini")
    try:
        cov.load()
        scores = {
            app: cov.report(include=[f"{app}/*"], file=StringIO())
            for app in MINIMUMS
        }
        summary, failures = coverage_summary(scores)
    except CoverageException as error:
        summary = "Backend coverage report unavailable.\n"
        failures = [str(error)]

    with open(summary_path, "a", encoding="utf-8") as report:
        report.write(summary)
    for failure in failures:
        session.config.get_terminal_writer().line(f"ERROR: {failure}", red=True)
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
