#!/bin/bash
# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
# AlgoQuest - Initial Server Setup Script
# Run this once on a fresh Azure VM (Ubuntu 22.04)
#
# Usage: sudo bash deploy/setup.sh

set -e  # Exit on error

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log() { echo -e "${BLUE}[INFO]${NC} $1"; }
success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
error() { echo -e "${RED}[ERROR]${NC} $1"; exit 1; }

# Check if running as root or with sudo
if [ "$EUID" -ne 0 ]; then
    error "Please run with sudo: sudo bash deploy/setup.sh"
fi

APP_DIR="/home/appuser/AlgoQuest-LMS"
APP_USER="${SUDO_USER:-appuser}"

log "Starting AlgoQuest server setup..."

# ===================
# System Updates
# ===================
log "Updating system packages..."
apt update && apt upgrade -y

# ===================
# Install Python 3.11
# ===================
log "Installing Python 3.11..."
apt install -y python3.11 python3.11-venv python3.11-dev python3-pip

# ===================
# Install Node.js 20.x
# ===================
log "Installing Node.js 20.x..."
if ! command -v node &> /dev/null; then
    curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
    apt install -y nodejs
else
    warn "Node.js already installed: $(node --version)"
fi

# ===================
# Install PM2
# ===================
log "Installing PM2..."
npm install -g pm2

# ===================
# Install Nginx
# ===================
log "Installing Nginx..."
apt install -y nginx

# ===================
# Install Build Dependencies
# ===================
log "Installing build dependencies..."
apt install -y build-essential libpq-dev git curl

# ===================
# Create Application Directory
# ===================
log "Setting up application directory..."
mkdir -p $APP_DIR
mkdir -p $APP_DIR/logs
chown -R $APP_USER:$APP_USER $APP_DIR

# Create root-only directory for manual TLS certs (certbot uses /etc/letsencrypt)
mkdir -p /etc/ssl/algoquest
chown root:root /etc/ssl/algoquest
chmod 700 /etc/ssl/algoquest

# ===================
# Configure Firewall
# ===================
log "Configuring firewall..."
ufw allow 'Nginx Full'
ufw allow OpenSSH
ufw --force enable

# ===================
# Summary
# ===================
success "Server setup complete!"
echo ""
echo "Next steps:"
echo "  1. Clone repository:"
echo "     cd $APP_DIR && git clone https://github.com/V4T54L/AlgoQuest-LMS.git ."
echo ""
echo "  2. Provision TLS certificates with Certbot (recommended):"
echo "     sudo apt install -y certbot python3-certbot-nginx"
echo "     sudo certbot certonly --nginx -d your-domain.com"
echo "     (Or place manual certs in /etc/ssl/algoquest/ with chmod 600 on privkey.pem)"
echo ""
echo "  3. Create environment files:"
echo "     cp deploy/.env.backend.example .env.backend"
echo "     cp deploy/.env.frontend.example .env.frontend"
echo "     nano .env.backend  # Edit with your values"
echo ""
echo "  4. Follow remaining steps in deploy/README.md"
echo ""
