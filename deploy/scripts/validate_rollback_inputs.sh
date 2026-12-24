#!/bin/bash
# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
# AlgoQuest - Validate rollback workflow inputs before SSH or remote execution.

set -euo pipefail

TARGET_SHA="${TARGET_SHA:-}"
RESTORE_DB_BACKUP="${RESTORE_DB_BACKUP:-}"

if [[ -n "${TARGET_SHA}" && ! "${TARGET_SHA}" =~ ^[0-9a-f]{7,40}$ ]]; then
    echo "ERROR: Invalid target_sha '${TARGET_SHA}'. Expected 7-40 lowercase hex characters or empty." >&2
    exit 1
fi

if [[ -n "${RESTORE_DB_BACKUP}" ]]; then
    if [[ "${RESTORE_DB_BACKUP}" == *".."* || ! "${RESTORE_DB_BACKUP}" =~ ^[a-zA-Z0-9._-]+\.dump$ ]]; then
        echo "ERROR: Invalid restore_db_backup '${RESTORE_DB_BACKUP}'. Expected a .dump filename with no directory paths." >&2
        exit 1
    fi
fi
