#!/bin/bash
# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
# AlgoQuest - Remote rollback entrypoint executed over SSH (reads validated inputs from stdin or env).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEPLOY_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

if [[ "${1:-}" == "--from-stdin" ]]; then
    IFS= read -r TARGET_ENV
    IFS= read -r DOMAIN
    IFS= read -r APP_DIR
    IFS= read -r TARGET_SHA
    IFS= read -r RESTORE_DB_BACKUP
fi

APP_DIR="${APP_DIR:-/home/appuser/AlgoQuest-LMS}"
TARGET_ENV="${TARGET_ENV:-${ENVIRONMENT:-staging}}"
DOMAIN="${DOMAIN:?DOMAIN must be set}"
TARGET_SHA="${TARGET_SHA:-}"
RESTORE_DB_BACKUP="${RESTORE_DB_BACKUP:-}"

TARGET_SHA="${TARGET_SHA}" RESTORE_DB_BACKUP="${RESTORE_DB_BACKUP}" \
    "${SCRIPT_DIR}/validate_rollback_inputs.sh"

ARGS=(--rollback)
if [[ -n "${TARGET_SHA}" ]]; then
    ARGS+=("${TARGET_SHA}")
fi
if [[ -n "${RESTORE_DB_BACKUP}" ]]; then
    ARGS+=(--restore-db "${APP_DIR}/shared/backups/${RESTORE_DB_BACKUP}")
fi

APP_DIR="${APP_DIR}" \
ENVIRONMENT="${TARGET_ENV}" \
DOMAIN="${DOMAIN}" \
HEALTHCHECK_URL="https://${DOMAIN}/readyz" \
FRONTEND_HEALTHCHECK_URL="https://${DOMAIN}/" \
    "${DEPLOY_DIR}/deploy.sh" "${ARGS[@]}"
