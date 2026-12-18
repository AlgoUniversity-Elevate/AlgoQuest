# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from unittest import mock

import pytest


@pytest.fixture(autouse=True)
def _no_hibp_network():
    """Keep tests offline: the breach check fails open unless a test mocks it."""
    with mock.patch(
        'users.validators.urllib.request.urlopen',
        side_effect=OSError('network disabled in tests'),
    ):
        yield