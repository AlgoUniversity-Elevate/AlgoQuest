#!/bin/bash
# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
# AlgoQuest - Initial Server Setup Script
# Run once on a fresh Ubuntu 22.04/24.04 VM.
#
# Usage: sudo APP_DIR=/home/appuser/AlgoQuest-LMS bash deploy/setup.sh

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() { echo -e "${BLUE}[INFO]${NC} $1"; }
success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
error() { echo -e "${RED}[ERROR]${NC} $1"; exit 1; }

if [[ "${EUID}" -ne 0 ]]; then
    error "Please run with sudo: sudo bash deploy/setup.sh"
fi

APP_DIR="${APP_DIR:-/home/appuser/AlgoQuest-LMS}"
APP_USER="${APP_USER:-${SUDO_USER:-appuser}}"

log "Starting AlgoQuest server setup in ${APP_DIR} for user ${APP_USER}..."

log "Updating system packages..."
apt-get update && apt-get upgrade -y

log "Installing Python 3.13, Node.js dependencies, PostgreSQL client, Nginx, gettext..."
apt-get install -y \
    software-properties-common \
    build-essential \
    libpq-dev \
    postgresql-client \
    nginx \
    gettext-base \
    git \
    curl

if ! command -v python3.13 >/dev/null 2>&1; then
    add-apt-repository -y ppa:deadsnakes/ppa
    apt-get update
    apt-get install -y python3.13 python3.13-venv python3.13-dev
fi

if ! command -v node >/dev/null 2>&1 || [[ "$(node -v | sed 's/v//' | cut -d. -f1)" -lt 22 ]]; then
    curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
    apt-get install -y nodejs
else
    warn "Node.js already installed: $(node --version)"
fi

log "Installing PM2..."
npm install -g pm2

log "Creating release and shared directories..."
mkdir -p \
    "${APP_DIR}/releases" \
    "${APP_DIR}/shared/logs" \
    "${APP_DIR}/shared/media" \
    "${APP_DIR}/shared/backups" \
    "${APP_DIR}/certs"
chown -R "${APP_USER}:${APP_USER}" "${APP_DIR}"

log "Creating Python virtualenv..."
su - "${APP_USER}" -c "python3.13 -m venv '${APP_DIR}/shared/venv'"

log "Configuring firewall..."
ufw allow 'Nginx Full'
ufw allow OpenSSH
ufw --force enable

success "Server setup complete!"
cat <<EOF

Next steps:
  1. Upload SSL certificates to ${APP_DIR}/certs/{fullchain.crt,private.key}
  2. Create environment files:
       cp deploy/.env.backend.example ${APP_DIR}/shared/.env.backend
       cp deploy/.env.frontend.example ${APP_DIR}/shared/.env.frontend
  3. Configure GitHub Actions Environments (staging / production) and run deploy.yml,
     or render configs manually with deploy/scripts/render_configs.sh.
EOF
