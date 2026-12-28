from unittest.mock import MagicMock, patch

from django.test import TestCase


class HealthCheckTests(TestCase):
    def test_healthz_returns_ok(self):
        response = self.client.get("/healthz")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_readyz_reports_dependencies(self):
        response = self.client.get("/readyz")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "status": "ok",
                "checks": {
                    "database": "ok",
                    "cache": "ok",
                    "queue": "not_configured",
                },
            },
        )

    def test_readyz_returns_503_when_database_fails(self):
        cursor = MagicMock()
        cursor.execute.side_effect = RuntimeError("database unavailable")
        with patch("config.health.connections") as connections:
            connections["default"].cursor.return_value.__enter__.return_value = cursor

            response = self.client.get("/readyz")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["checks"]["database"], "error")

    def test_readyz_returns_503_when_cache_fails(self):
        with patch("config.health.cache.get", return_value=None):
            response = self.client.get("/readyz")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["checks"]["cache"], "error")
