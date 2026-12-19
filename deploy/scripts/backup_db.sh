#!/bin/bash
# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
# AlgoQuest - Pre-migration PostgreSQL backup helper.
# Usage: ./deploy/scripts/backup_db.sh [backup_dir]

set -euo pipefail

APP_DIR="${APP_DIR:-/home/appuser/AlgoQuest-LMS}"
ENVIRONMENT="${ENVIRONMENT:-staging}"
BACKUP_DIR="${1:-${BACKUP_DIR:-${APP_DIR}/shared/backups}}"
BACKUP_RETENTION="${BACKUP_RETENTION:-10}"

if [[ -z "${DATABASE_URL:-}" ]]; then
    echo "ERROR: DATABASE_URL is not set; refusing to run migration without backup." >&2
    exit 1
fi

if [[ "${DATABASE_URL}" != postgres* ]]; then
    echo "INFO: Non-PostgreSQL DATABASE_URL detected; skipping pg_dump." >&2
    exit 0
fi

if ! command -v pg_dump >/dev/null 2>&1; then
    echo "ERROR: pg_dump is not installed." >&2
    exit 1
fi

mkdir -p "${BACKUP_DIR}"
TIMESTAMP="$(date -u '+%Y%m%dT%H%M%SZ')"
BACKUP_FILE="${BACKUP_DIR}/algoquest_${ENVIRONMENT}_${TIMESTAMP}.dump"

echo "[backup_db] Backing up ${ENVIRONMENT} database to ${BACKUP_FILE}..." >&2
pg_dump "${DATABASE_URL}" --format=custom --no-owner --no-privileges --file="${BACKUP_FILE}"

if [[ ! -s "${BACKUP_FILE}" ]]; then
    echo "ERROR: Backup file is missing or empty: ${BACKUP_FILE}" >&2
    exit 1
fi

# Prune old backups beyond retention count.
if [[ "${BACKUP_RETENTION}" =~ ^[0-9]+$ ]] && [[ "${BACKUP_RETENTION}" -gt 0 ]]; then
    ls -1t "${BACKUP_DIR}"/algoquest_"${ENVIRONMENT}"_*.dump 2>/dev/null \
        | tail -n +"$((BACKUP_RETENTION + 1))" \
        | xargs -r rm -f
fi

echo "${BACKUP_FILE}"
