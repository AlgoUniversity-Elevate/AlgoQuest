#!/bin/bash
# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
# AlgoQuest - Post-deployment /readyz smoke test.
# Usage: HEALTHCHECK_URL=https://staging.example.com/readyz ./deploy/scripts/smoke_test.sh

set -euo pipefail

HEALTHCHECK_URL="${1:-${HEALTHCHECK_URL:-http://127.0.0.1:8000/readyz}}"
FRONTEND_HEALTHCHECK_URL="${2:-${FRONTEND_HEALTHCHECK_URL:-}}"
MAX_ATTEMPTS="${MAX_ATTEMPTS:-12}"
SLEEP_SECONDS="${SLEEP_SECONDS:-5}"

check_readyz() {
    local url="$1"
    local body
    body="$(curl -fsS --max-time 5 "${url}")" || return 1
    if [[ "${body}" != *'"status"'* || "${body}" != *'"ok"'* ]]; then
        echo "[smoke_test] Unexpected /readyz body from ${url}: ${body}" >&2
        return 1
    fi
    return 0
}

check_frontend() {
    local url="$1"
    curl -fsS --max-time 5 -o /dev/null "${url}"
}

echo "[smoke_test] Checking readiness at ${HEALTHCHECK_URL} (max ${MAX_ATTEMPTS} attempts)..."
for attempt in $(seq 1 "${MAX_ATTEMPTS}"); do
    if check_readyz "${HEALTHCHECK_URL}"; then
        if [[ -n "${FRONTEND_HEALTHCHECK_URL}" ]]; then
            if check_frontend "${FRONTEND_HEALTHCHECK_URL}"; then
                echo "[smoke_test] Backend (/readyz) and frontend (${FRONTEND_HEALTHCHECK_URL}) are healthy."
                exit 0
            fi
            echo "[smoke_test] Attempt ${attempt}/${MAX_ATTEMPTS}: /readyz passed, frontend not ready yet..."
        else
            echo "[smoke_test] /readyz passed on attempt ${attempt}."
            exit 0
        fi
    else
        echo "[smoke_test] Attempt ${attempt}/${MAX_ATTEMPTS}: /readyz failed, retrying in ${SLEEP_SECONDS}s..."
    fi
    sleep "${SLEEP_SECONDS}"
done

echo "ERROR: Smoke test failed after ${MAX_ATTEMPTS} attempts." >&2
exit 1
