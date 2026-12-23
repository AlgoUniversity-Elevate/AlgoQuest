import json
import math
import sys
from pathlib import Path
from typing import Any


HIGH_SEVERITY_SCORE = 7.0


def blocking_findings(report: Any) -> list[str]:
    if not isinstance(report, dict) or not isinstance(report.get("results"), list):
        raise ValueError("OSV-Scanner report must contain a results list")

    findings = []
    for result in report["results"]:
        if not isinstance(result, dict) or not isinstance(result.get("packages"), list):
            raise ValueError("OSV-Scanner report has an invalid results entry")

        for package in result["packages"]:
            if not isinstance(package, dict):
                raise ValueError("OSV-Scanner report has an invalid package entry")

            vulnerabilities = package.get("vulnerabilities", [])
            groups = package.get("groups", [])
            if not isinstance(vulnerabilities, list) or not isinstance(groups, list):
                raise ValueError("OSV-Scanner report has invalid vulnerability data")
            if vulnerabilities and not groups:
                findings.append(f"{_package_label(package)} has vulnerabilities with unknown severity")
                continue

            for group in groups:
                if not isinstance(group, dict):
                    raise ValueError("OSV-Scanner report has an invalid vulnerability group")

                score = group.get("max_severity")
                try:
                    numeric_score = float(score)
                except (TypeError, ValueError):
                    findings.append(
                        f"{_package_label(package)} has an advisory with unknown severity "
                        f"({', '.join(group.get('ids', []))})"
                    )
                    continue

                if not math.isfinite(numeric_score) or not 0 <= numeric_score <= 10:
                    findings.append(
                        f"{_package_label(package)} has an advisory with invalid severity "
                        f"({score})"
                    )
                elif numeric_score >= HIGH_SEVERITY_SCORE:
                    findings.append(
                        f"{_package_label(package)} has high/critical severity "
                        f"(CVSS {numeric_score:g}; {', '.join(group.get('ids', []))})"
                    )

    return findings


def _package_label(package: dict[str, Any]) -> str:
    info = package.get("package", {})
    if not isinstance(info, dict):
        return "Unknown package"
    return f"{info.get('name', 'Unknown package')}@{info.get('version', 'unknown version')}"


def main() -> int:
    if len(sys.argv) != 2:
        print(f"Usage: {Path(sys.argv[0]).name} <osv-scanner-report.json>", file=sys.stderr)
        return 2

    try:
        with Path(sys.argv[1]).open(encoding="utf-8") as report_file:
            findings = blocking_findings(json.load(report_file))
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Unable to validate OSV-Scanner report: {error}", file=sys.stderr)
        return 2

    if findings:
        for finding in findings:
            print(f"::error::{finding}")
        return 1

    print("No high or critical Python advisories found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
