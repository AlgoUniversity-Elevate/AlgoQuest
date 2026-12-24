#!/bin/bash
# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
# AlgoQuest - CI wrapper that validates rollback inputs locally and invokes remote_rollback.sh via stdin.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

: "${TARGET_ENV:?TARGET_ENV must be set (staging or production)}"
: "${DOMAIN:?DOMAIN must be set}"

APP_DIR="${APP_DIR:-/home/appuser/AlgoQuest-LMS}"
TARGET_SHA="${TARGET_SHA:-}"
RESTORE_DB_BACKUP="${RESTORE_DB_BACKUP:-}"

if [[ "${TARGET_ENV}" != "staging" && "${TARGET_ENV}" != "production" ]]; then
    echo "ERROR: Invalid TARGET_ENV '${TARGET_ENV}'." >&2
    exit 1
fi

TARGET_SHA="${TARGET_SHA}" RESTORE_DB_BACKUP="${RESTORE_DB_BACKUP}" \
    "${SCRIPT_DIR}/validate_rollback_inputs.sh"

printf '%s\n%s\n%s\n%s\n%s\n' \
    "${TARGET_ENV}" \
    "${DOMAIN}" \
    "${APP_DIR}" \
    "${TARGET_SHA}" \
    "${RESTORE_DB_BACKUP}" \
    | "${SCRIPT_DIR}/ci_ssh.sh" "${APP_DIR}/current/deploy/scripts/remote_rollback.sh --from-stdin"
