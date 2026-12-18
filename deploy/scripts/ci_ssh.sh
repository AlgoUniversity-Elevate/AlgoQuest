#!/bin/bash
# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
# AlgoQuest - CI SSH transport helper (uploads optional artifact and executes remote command).

set -euo pipefail

REMOTE_CMD="${1:?Remote command is required}"

: "${DEPLOY_HOST:?DEPLOY_HOST must be set}"
: "${DEPLOY_USER:?DEPLOY_USER must be set}"
: "${DEPLOY_SSH_KEY:?DEPLOY_SSH_KEY must be set}"
DEPLOY_PORT="${DEPLOY_PORT:-22}"

TMP_DIR="$(mktemp -d)"
cleanup() {
    if [[ -n "${SSH_AGENT_PID:-}" ]]; then
        kill "${SSH_AGENT_PID}" >/dev/null 2>&1 || true
    fi
    rm -rf "${TMP_DIR}"
}
trap cleanup EXIT

eval "$(ssh-agent -s)" >/dev/null
printf '%s\n' "${DEPLOY_SSH_KEY}" | tr -d '\r' | ssh-add - >/dev/null

KNOWN_HOSTS_FILE="${TMP_DIR}/known_hosts"
if [[ -n "${DEPLOY_KNOWN_HOSTS:-}" ]]; then
    printf '%s\n' "${DEPLOY_KNOWN_HOSTS}" > "${KNOWN_HOSTS_FILE}"
    STRICT_HOST_KEY="yes"
else
    ssh-keyscan -p "${DEPLOY_PORT}" -H "${DEPLOY_HOST}" > "${KNOWN_HOSTS_FILE}" 2>/dev/null || true
    STRICT_HOST_KEY="accept-new"
fi

SSH_OPTS=(
    -p "${DEPLOY_PORT}"
    -o "UserKnownHostsFile=${KNOWN_HOSTS_FILE}"
    -o "StrictHostKeyChecking=${STRICT_HOST_KEY}"
    -o "BatchMode=yes"
)

if [[ -n "${LOCAL_ARTIFACT:-}" && -n "${REMOTE_ARTIFACT:-}" ]]; then
    scp -P "${DEPLOY_PORT}" \
        -o "UserKnownHostsFile=${KNOWN_HOSTS_FILE}" \
        -o "StrictHostKeyChecking=${STRICT_HOST_KEY}" \
        -o "BatchMode=yes" \
        "${LOCAL_ARTIFACT}" "${DEPLOY_USER}@${DEPLOY_HOST}:${REMOTE_ARTIFACT}"
fi

ssh "${SSH_OPTS[@]}" "${DEPLOY_USER}@${DEPLOY_HOST}" "${REMOTE_CMD}"
