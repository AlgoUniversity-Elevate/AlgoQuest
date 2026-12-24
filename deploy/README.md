# AlgoQuest - Deployment & CI/CD Guide

Automated continuous deployment and VM operations guide (Nginx, Gunicorn, PM2, PostgreSQL).

> **Hosting status (#148 / #149):** This guide documents the VM-based deployment pipeline (`deploy.yml` + `rollback.yml`). The backend readiness probe (`/readyz`), same-origin frontend build fix, `backup_db.sh`, and `smoke_test.sh` also carry over directly if hosting transitions to Vercel (#148) + Render (#149).

## Architecture Overview

```
GitHub (merge to main)
  │
  ▼
build-artifact ──► deploy-staging ──► [Manual Approval] ──► deploy-production
                       │                                          │
                       ▼ (pre-migrate pg_dump, migrate, /readyz)  ▼
                   Auto-rollback on failure                  Auto-rollback on failure
```

On each target VM:
- **Nginx (443/80)** proxies `/readyz`, `/api/*`, and `/admin/*` to **Gunicorn (`127.0.0.1:8000`)**, serves `/static/*` and `/media/*`, and proxies `/*` to **PM2/Node (`127.0.0.1:3000`)**.
- Releases are extracted to `${APP_DIR}/releases/<sha>` and activated atomically via `${APP_DIR}/current`, while `${APP_DIR}/shared/` preserves `.env.*`, `venv/`, `media/`, `logs/`, and `backups/`.

## Automated CI/CD Pipeline

### 1. GitHub Environments (`staging` and `production`)

Configure two environments under **Settings → Environments** in GitHub:

| Kind | Name | Staging / Production Value |
|------|------|----------------------------|
| Secret | `DEPLOY_HOST` | Server IP or hostname |
| Secret | `DEPLOY_USER` | SSH user (e.g. `appuser`) |
| Secret | `DEPLOY_SSH_KEY` | Private SSH key for deployment |
| Secret | `DEPLOY_KNOWN_HOSTS` | *(Optional)* `ssh-keyscan` output for strict host checking |
| Variable | `DOMAIN` | e.g. `staging.example.com` / `example.com` |
| Variable | `APP_DIR` | *(Optional)* defaults to `/home/appuser/AlgoQuest-LMS` |
| Variable | `DEPLOY_PORT` | *(Optional)* defaults to `22` |

Under **`production`** environment protection rules, enable **Required reviewers** so every release promoted from `staging` requires manual approval.

### 2. Deployment & Automatic Rollback Flow (`.github/workflows/deploy.yml`)

1. Merging to `main` builds the frontend once with `VITE_API_BASE_URL=""` (same-origin) and packages `algoquest-<sha>.tar.gz`.
2. `deploy-staging` uploads the artifact and runs `deploy/deploy.sh`:
   - Links shared `.env.*`, `media/`, and `logs/`.
   - Runs `deploy/scripts/backup_db.sh` (`pg_dump`) before migrations.
   - Runs `migrate --noinput` and `collectstatic --noinput`.
   - Flips `${APP_DIR}/current` atomically and restarts Gunicorn & PM2.
   - Runs `deploy/scripts/smoke_test.sh` against `https://${DOMAIN}/readyz` and `https://${DOMAIN}/`.
   - If any step fails after switching, `deploy.sh` automatically reverts `${APP_DIR}/current` to `.previous_release` and restarts services.
3. After `staging` passes and a reviewer approves `production`, `deploy-production` deploys the exact same artifact SHA.

### 3. One-Click Rollback (`.github/workflows/rollback.yml`)

In GitHub → **Actions → Rollback → Run workflow**:
1. Select `environment` (`staging` or `production`).
2. Leave `target_sha` blank to revert to the immediately preceding release (or enter a 7–40 lowercase hex release SHA).
3. Optionally specify `restore_db_backup` (a `.dump` filename under `${APP_DIR}/shared/backups/`, no directory paths). **Note:** DB restore runs `pg_restore --clean`, which drops existing database objects before restoring the backup.

Both inputs are validated by `deploy/scripts/validate_rollback_inputs.sh` before SSH connects and again on the target host via `deploy/scripts/remote_rollback.sh`.

---

## Prerequisites

- Ubuntu 22.04/24.04 VM
- Domain pointed to VM's public IP + SSL certs in `${APP_DIR}/certs/{fullchain.crt,private.key}`
- PostgreSQL 16 database (`DATABASE_URL`)
- `gettext-base` (`envsubst`) and `postgresql-client` (`pg_dump` / `pg_restore`) — installed by `deploy/setup.sh`

---

## Quick Reference (Manual VM Operations)

### SSH to Server
```bash
ssh user@your-vm-ip
```

### Deployment Commands
```bash
cd /home/appuser/AlgoQuest-LMS
# Deploy a pre-built release tarball
APP_DIR=/home/appuser/AlgoQuest-LMS ENVIRONMENT=staging DOMAIN=staging.example.com \
  ./current/deploy/deploy.sh --artifact /tmp/algoquest-<sha>.tar.gz --sha <sha> --render-configs

# Manual one-click rollback on the VM
APP_DIR=/home/appuser/AlgoQuest-LMS ENVIRONMENT=staging DOMAIN=staging.example.com \
  ./current/deploy/deploy.sh --rollback
```

### Service Management
```bash
# Check status
sudo systemctl status nginx
sudo systemctl status gunicorn
pm2 status

# Restart services
sudo systemctl restart nginx
sudo systemctl restart gunicorn
pm2 restart algoquest-frontend

# View logs
sudo journalctl -u gunicorn -f
pm2 logs algoquest-frontend
sudo tail -f /var/log/nginx/error.log
```

### Manual Commands
```bash
# Backend
cd /home/appuser/AlgoQuest-LMS/backend
source venv/bin/activate
python manage.py migrate
python manage.py collectstatic --noinput

# Frontend
cd /home/appuser/AlgoQuest-LMS/frontend
npm install
npm run build
pm2 restart algoquest-frontend
```

---

## Initial Server Setup (First Time Only)

### 1. Update System & Install Dependencies

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python
sudo apt install -y python3.11 python3.11-venv python3.11-dev python3-pip

# Install Node.js 20.x
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs

# Install Nginx
sudo apt install -y nginx

# Install PM2 globally
sudo npm install -g pm2

# Install build essentials (for Python packages)
sudo apt install -y build-essential libpq-dev
```

### 2. Create Application Directory

```bash
sudo mkdir -p /home/appuser/AlgoQuest-LMS
sudo chown -R $USER:$USER /home/appuser/AlgoQuest-LMS
cd /home/appuser/AlgoQuest-LMS
```

### 3. Clone Repository

```bash
git clone https://github.com/V4T54L/AlgoQuest-LMS.git .
```

### 4. Setup SSL Certificates

Download certificates from ZeroSSL and place them:

```bash
mkdir -p /home/appuser/AlgoQuest-LMS/certs
# Upload your certificates:
# - certificate.crt (or fullchain.crt)
# - private.key
# - ca_bundle.crt (intermediate certificate)

# Combine certificate with CA bundle
cat certs/certificate.crt certs/ca_bundle.crt > certs/fullchain.crt

# Set permissions
chmod 600 certs/private.key
chmod 644 certs/fullchain.crt
```

### 5. Create Environment Files

```bash
# Backend environment
cp deploy/.env.backend.example .env.backend
nano .env.backend  # Edit with your values

# Frontend environment
cp deploy/.env.frontend.example .env.frontend
nano .env.frontend  # Edit with your values
```

### 6. Setup Backend (Django)

```bash
cd /home/appuser/AlgoQuest-LMS/backend

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
pip install gunicorn

# Create symlink to env file
ln -sf /home/appuser/AlgoQuest-LMS/.env.backend .env

# Run migrations
python manage.py migrate

# Collect static files
python manage.py collectstatic --noinput

# Create superuser (optional)
python manage.py createsuperuser

deactivate
```

### 7. Setup Frontend (React Router)

```bash
cd /home/appuser/AlgoQuest-LMS/frontend

# Install dependencies
npm install

# Create symlink to env file
ln -sf /home/appuser/AlgoQuest-LMS/.env.frontend .env

# Build
npm run build
```

### 8. Configure Gunicorn Service

```bash
sudo cp /home/appuser/AlgoQuest-LMS/deploy/gunicorn.service /etc/systemd/system/gunicorn.service
sudo systemctl daemon-reload
sudo systemctl enable gunicorn
sudo systemctl start gunicorn
```

### 9. Configure PM2

```bash
cd /home/appuser/AlgoQuest-LMS
pm2 start deploy/ecosystem.config.js
pm2 save
pm2 startup  # Follow the instructions it prints
```

### 10. Configure Nginx

```bash
# Copy config
sudo cp /home/appuser/AlgoQuest-LMS/deploy/nginx.conf /etc/nginx/sites-available/algoquest

# Update domain name in config
sudo nano /etc/nginx/sites-available/algoquest

# Enable site
sudo ln -sf /etc/nginx/sites-available/algoquest /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default

# Test and reload
sudo nginx -t
sudo systemctl reload nginx
```

### 11. Configure Firewall

```bash
sudo ufw allow 'Nginx Full'
sudo ufw allow OpenSSH
sudo ufw enable
```

---

## Directory Structure (After Setup)

```
/home/appuser/AlgoQuest-LMS/
├── backend/
│   ├── venv/              # Python virtual environment
│   ├── staticfiles/       # Collected static files
│   ├── .env -> ../.env.backend
│   └── ...
├── frontend/
│   ├── node_modules/
│   ├── build/             # Production build
│   ├── .env -> ../.env.frontend
│   └── ...
├── deploy/                # Deployment configs (this folder)
├── certs/                 # SSL certificates (gitignored)
│   ├── fullchain.crt
│   └── private.key
├── logs/                  # Application logs
├── .env.backend           # Backend environment variables
└── .env.frontend          # Frontend environment variables
```

---

## Routine Deployment

After making changes and pushing to git:

```bash
ssh user@your-vm-ip
cd /home/appuser/AlgoQuest-LMS
./deploy/deploy.sh
```

Or manually:

```bash
# Pull latest code
git pull origin main

# Backend
cd backend
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
deactivate
sudo systemctl restart gunicorn

# Frontend
cd ../frontend
npm install
npm run build
pm2 restart algoquest-frontend
```

---

## Troubleshooting

### Check Service Status
```bash
sudo systemctl status gunicorn
sudo systemctl status nginx
pm2 status
```

### View Logs
```bash
# Gunicorn/Django logs
sudo journalctl -u gunicorn -f
sudo journalctl -u gunicorn --since "1 hour ago"

# PM2/Frontend logs
pm2 logs algoquest-frontend --lines 100

# Nginx logs
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log
```

### Common Issues

**502 Bad Gateway**
- Check if Gunicorn/PM2 is running
- Check socket/port configuration
- Review application logs

**Static files not loading**
- Run `python manage.py collectstatic`
- Check Nginx static file configuration
- Check file permissions

**Database connection failed**
- Verify DATABASE_URL in .env.backend
- Check Azure PostgreSQL firewall rules
- Test connection: `psql $DATABASE_URL`

**Redis connection failed**
- Verify REDIS_URL in .env.backend
- Check Azure Redis firewall/access keys

---

## SSL Certificate Renewal

ZeroSSL certificates expire every 90 days. To renew:

1. Download new certificates from ZeroSSL
2. Upload to server:
```bash
scp certificate.crt ca_bundle.crt private.key user@vm:/home/appuser/AlgoQuest-LMS/certs/
```
3. Combine and reload:
```bash
ssh user@vm
cd /home/appuser/AlgoQuest-LMS/certs
cat certificate.crt ca_bundle.crt > fullchain.crt
sudo systemctl reload nginx
```

---

## Backup & Recovery

### Database Backup
```bash
# Azure PostgreSQL has automated backups
# For manual backup:
pg_dump $DATABASE_URL > backup_$(date +%Y%m%d).sql
```

### Restore
```bash
psql $DATABASE_URL < backup_YYYYMMDD.sql
```

---

## Environment Configuration (No `sed`)

Environments (`dev`, `staging`, `production`) are configured strictly via environment variables and `envsubst` templates:

- [nginx.conf.template](nginx.conf.template) and [gunicorn.service.template](gunicorn.service.template) are rendered via `deploy/scripts/render_configs.sh`.
- Update `${APP_DIR}/shared/.env.backend` and `${APP_DIR}/shared/.env.frontend`, then run:

```bash
APP_DIR=/home/appuser/AlgoQuest-LMS DOMAIN=example.com \
  ./current/deploy/scripts/render_configs.sh
sudo systemctl reload nginx
sudo systemctl restart gunicorn
pm2 restart algoquest-frontend --update-env
```

---

## Environment Variables Reference

See `.env.backend.example` and `.env.frontend.example` for all required variables.
