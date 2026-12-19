#!/bin/bash
# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
# AlgoQuest - Render Nginx and systemd configs from templates using envsubst.
# Usage: DOMAIN=staging.example.com APP_DIR=/opt/algoquest ./deploy/scripts/render_configs.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEPLOY_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

export APP_DIR="${APP_DIR:-/home/appuser/AlgoQuest-LMS}"
export APP_USER="${APP_USER:-appuser}"
export APP_GROUP="${APP_GROUP:-www-data}"
export DOMAIN="${DOMAIN:?DOMAIN must be set (e.g. staging.example.com)}"
export BACKEND_HOST="${BACKEND_HOST:-127.0.0.1}"
export BACKEND_PORT="${BACKEND_PORT:-8000}"
export FRONTEND_HOST="${FRONTEND_HOST:-127.0.0.1}"
export FRONTEND_PORT="${FRONTEND_PORT:-3000}"

NGINX_OUTPUT="${NGINX_OUTPUT:-/etc/nginx/sites-available/algoquest}"
SYSTEMD_OUTPUT="${SYSTEMD_OUTPUT:-/etc/systemd/system/gunicorn.service}"

if ! command -v envsubst >/dev/null 2>&1; then
    echo "ERROR: envsubst (gettext-base) is required." >&2
    exit 1
fi

NGINX_VARS='${DOMAIN} ${APP_DIR} ${BACKEND_HOST} ${BACKEND_PORT} ${FRONTEND_HOST} ${FRONTEND_PORT}'
SYSTEMD_VARS='${APP_USER} ${APP_GROUP} ${APP_DIR}'

echo "[render_configs] Rendering Nginx config -> ${NGINX_OUTPUT}"
envsubst "${NGINX_VARS}" < "${DEPLOY_DIR}/nginx.conf.template" | sudo tee "${NGINX_OUTPUT}" >/dev/null

echo "[render_configs] Rendering Gunicorn systemd service -> ${SYSTEMD_OUTPUT}"
envsubst "${SYSTEMD_VARS}" < "${DEPLOY_DIR}/gunicorn.service.template" | sudo tee "${SYSTEMD_OUTPUT}" >/dev/null

sudo nginx -t
sudo systemctl daemon-reload
echo "[render_configs] Done."
