#!/bin/bash
# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
# AlgoQuest - Deployment Script
# Run this to deploy latest changes from git
#
# Usage: ./deploy/deploy.sh [--backend-only] [--frontend-only] [--skip-build]

set -e  # Exit on error

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log() { echo -e "${BLUE}[$(date '+%H:%M:%S')]${NC} $1"; }
success() { echo -e "${GREEN}[$(date '+%H:%M:%S')]${NC} $1"; }
warn() { echo -e "${YELLOW}[$(date '+%H:%M:%S')]${NC} $1"; }
error() { echo -e "${RED}[$(date '+%H:%M:%S')]${NC} $1"; exit 1; }

# Parse arguments
BACKEND_ONLY=false
FRONTEND_ONLY=false
SKIP_BUILD=false

for arg in "$@"; do
    case $arg in
        --backend-only)  BACKEND_ONLY=true ;;
        --frontend-only) FRONTEND_ONLY=true ;;
        --skip-build)    SKIP_BUILD=true ;;
        --help)
            echo "Usage: ./deploy/deploy.sh [options]"
            echo ""
            echo "Options:"
            echo "  --backend-only   Only deploy backend"
            echo "  --frontend-only  Only deploy frontend"
            echo "  --skip-build     Skip npm build step"
            echo ""
            exit 0
            ;;
    esac
done

# Configuration
APP_DIR="/home/appuser/AlgoQuest-LMS"
BACKEND_DIR="$APP_DIR/backend"
FRONTEND_DIR="$APP_DIR/frontend"

cd $APP_DIR

echo ""
echo "=========================================="
echo "  AlgoQuest Deployment"
echo "=========================================="
echo ""

# ===================
# Git Pull
# ===================
log "Pulling latest changes from git..."
git fetch origin
git reset --hard origin/main
success "Git pull complete"

# ===================
# Backend Deployment
# ===================
if [ "$FRONTEND_ONLY" = false ]; then
    log "Deploying backend..."

    cd $BACKEND_DIR

    # Activate virtual environment
    source venv/bin/activate

    # Install dependencies
    log "Installing Python dependencies..."
    pip install -q -r requirements.txt

    # Run migrations
    log "Running database migrations..."
    python manage.py migrate --noinput

    # Collect static files
    log "Collecting static files..."
    python manage.py collectstatic --noinput

    deactivate

    # Restart Gunicorn, Celery worker, and Flower dashboard
    log "Restarting Gunicorn..."
    sudo systemctl restart gunicorn

    log "Restarting Celery worker..."
    sudo systemctl restart celery

    log "Restarting Flower dashboard..."
    sudo systemctl restart flower

    success "Backend deployment complete"
fi

# ===================
# Frontend Deployment
# ===================
if [ "$BACKEND_ONLY" = false ]; then
    log "Deploying frontend..."

    cd $FRONTEND_DIR

    # Install dependencies
    log "Installing Node dependencies..."
    npm install --silent

    # Build (unless skipped)
    if [ "$SKIP_BUILD" = false ]; then
        log "Building frontend..."
        npm run build
    else
        warn "Skipping frontend build"
    fi

    # Restart PM2
    log "Restarting PM2..."
    pm2 restart algoquest-frontend

    success "Frontend deployment complete"
fi

# ===================
# Health Check
# ===================
log "Running health checks..."
sleep 3

# Check Gunicorn
if sudo systemctl is-active --quiet gunicorn; then
    success "Gunicorn is running"
else
    error "Gunicorn failed to start! Check: sudo journalctl -u gunicorn -n 50"
fi

# Check Celery worker
if sudo systemctl is-active --quiet celery; then
    success "Celery worker is running"
else
    error "Celery worker failed to start! Check: sudo journalctl -u celery -n 50"
fi

# Check Flower dashboard
if sudo systemctl is-active --quiet flower; then
    success "Flower dashboard is running"
else
    error "Flower failed to start! Check: sudo journalctl -u flower -n 50"
fi

# Check PM2
if pm2 show algoquest-frontend > /dev/null 2>&1; then
    PM2_STATUS=$(pm2 jlist | python3 -c "import sys,json; apps=json.load(sys.stdin); print(apps[0]['pm2_env']['status'] if apps else 'unknown')")
    if [ "$PM2_STATUS" = "online" ]; then
        success "PM2 frontend is running"
    else
        warn "PM2 frontend status: $PM2_STATUS"
    fi
else
    error "PM2 frontend not found! Check: pm2 logs algoquest-frontend"
fi

# Check Nginx
if sudo systemctl is-active --quiet nginx; then
    success "Nginx is running"
else
    error "Nginx failed to start! Check: sudo nginx -t"
fi

echo ""
echo "=========================================="
success "Deployment complete!"
echo "=========================================="
echo ""
echo "Useful commands:"
echo "  View backend logs:  sudo journalctl -u gunicorn -f"
echo "  View celery logs:   sudo journalctl -u celery -f"
echo "  View flower logs:   sudo journalctl -u flower -f"
echo "  View frontend logs: pm2 logs algoquest-frontend"
echo "  View nginx logs:    sudo tail -f /var/log/nginx/algoquest.error.log"
echo ""
