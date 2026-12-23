import unittest

from check_osv_severity import blocking_findings


def report_for(score: str | None) -> dict:
    group = {"ids": ["GHSA-test"]}
    if score is not None:
        group["max_severity"] = score
    return {
        "results": [
            {
                "packages": [
                    {
                        "package": {"name": "example", "version": "1.0"},
                        "vulnerabilities": [{"id": "GHSA-test"}],
                        "groups": [group],
                    }
                ]
            }
        ]
    }


class SeverityThresholdTests(unittest.TestCase):
    def test_low_and_moderate_findings_do_not_block(self) -> None:
        for score in ("3.9", "6.9"):
            with self.subTest(score=score):
                self.assertEqual(blocking_findings(report_for(score)), [])

    def test_high_and_critical_findings_block(self) -> None:
        for score in ("7.0", "9.0"):
            with self.subTest(score=score):
                self.assertTrue(blocking_findings(report_for(score)))

    def test_unknown_severity_fails_closed(self) -> None:
        self.assertTrue(blocking_findings(report_for(None)))

    def test_clean_report_passes(self) -> None:
        self.assertEqual(blocking_findings({"results": []}), [])


if __name__ == "__main__":
    unittest.main()
