#!/bin/bash
# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
# AlgoQuest - CI wrapper that uploads a release tarball and executes deploy.sh remotely.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

: "${ENVIRONMENT:?ENVIRONMENT must be set (staging or production)}"
: "${DOMAIN:?DOMAIN must be set}"
: "${GITHUB_SHA:?GITHUB_SHA must be set}"
: "${LOCAL_ARTIFACT:?LOCAL_ARTIFACT must be set}"

APP_DIR="${APP_DIR:-/home/appuser/AlgoQuest-LMS}"
export REMOTE_ARTIFACT="/tmp/algoquest-${GITHUB_SHA}.tar.gz"

REMOTE_CMD="$(cat <<EOF
set -euo pipefail
BOOTSTRAP_DIR="\$(mktemp -d)"
trap 'rm -rf "\${BOOTSTRAP_DIR}" "${REMOTE_ARTIFACT}"' EXIT
tar -xzf "${REMOTE_ARTIFACT}" -C "\${BOOTSTRAP_DIR}" deploy/
chmod +x "\${BOOTSTRAP_DIR}/deploy/deploy.sh" "\${BOOTSTRAP_DIR}/deploy/scripts/"*.sh
APP_DIR="${APP_DIR}" \
ENVIRONMENT="${ENVIRONMENT}" \
DOMAIN="${DOMAIN}" \
HEALTHCHECK_URL="https://${DOMAIN}/readyz" \
FRONTEND_HEALTHCHECK_URL="https://${DOMAIN}/" \
  "\${BOOTSTRAP_DIR}/deploy/deploy.sh" \
    --artifact "${REMOTE_ARTIFACT}" \
    --sha "${GITHUB_SHA}" \
    --render-configs
EOF
)"

"${SCRIPT_DIR}/ci_ssh.sh" "${REMOTE_CMD}"
