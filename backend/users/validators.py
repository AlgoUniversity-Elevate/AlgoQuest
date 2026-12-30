# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import hashlib
import logging
import urllib.request

from django.core.exceptions import ValidationError

logger = logging.getLogger(__name__)

HIBP_RANGE_URL = 'https://api.pwnedpasswords.com/range/'
HIBP_TIMEOUT_SECONDS = 2


class BreachedPasswordValidator:
    """Reject passwords found in known breaches via the HIBP range API.

    Only the first 5 characters of the SHA-1 hash leave the server
    (k-anonymity). If the API is unreachable, the check is skipped.
    """

    def validate(self, password, user=None):
        digest = hashlib.sha1(password.encode('utf-8'), usedforsecurity=False).hexdigest().upper()
        prefix, suffix = digest[:5], digest[5:]
        try:
            req = urllib.request.Request(
                HIBP_RANGE_URL + prefix,
                headers={'Add-Padding': 'true', 'User-Agent': 'AlgoQuest'},
            )
            with urllib.request.urlopen(req, timeout=HIBP_TIMEOUT_SECONDS) as resp:
                body = resp.read().decode('utf-8')
        except Exception:
            logger.warning('HIBP breach check unavailable; skipping', exc_info=True)
            return

        for line in body.splitlines():
            candidate, _sep, count = line.partition(':')
            if candidate.strip() == suffix and count.strip().isdigit() and int(count) > 0:
                raise ValidationError(
                    'This password has appeared in a known data breach. Please choose a different one.',
                    code='password_breached',
                )

    def get_help_text(self):
        return 'Your password must not appear in known data breaches.'