# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from unittest.mock import patch

from django.db import OperationalError
from django.test import TestCase


class ReadyzEndpointTests(TestCase):
    def test_readyz_returns_200_when_database_is_reachable(self):
        for path in ("/readyz", "/api/readyz"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {"status": "ok"})
            self.assertIn("no-store", response.headers.get("Cache-Control", ""))

    def test_readyz_rejects_non_get_methods(self):
        response = self.client.post("/readyz")
        self.assertEqual(response.status_code, 405)

    def test_readyz_returns_503_when_database_fails(self):
        with patch("config.views.connection.cursor", side_effect=OperationalError("db down")):
            response = self.client.get("/readyz")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "error"})
