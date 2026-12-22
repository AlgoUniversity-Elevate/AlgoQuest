# AlgoQuest - Production Deployment Guide

Complete guide for deploying to Azure VM with Nginx, Gunicorn, and PM2.

> **Domain Configuration**: This guide uses `dev.example.com` as the default domain.
> To switch to production (`example.com`), see the [Domain Switching](#switching-domains) section.

## Architecture Overview

```
                    ┌─────────────────────────────────────────┐
                    │              Azure VM                    │
                    │                                          │
Internet ──────────►│  Nginx (443/80)                         │
                    │    │                                     │
                    │    ├── /api/*    ──► Gunicorn (8000)     │
                    │    ├── /admin/*  ──► Gunicorn (8000)     │
                    │    ├── /flower/* ──► Flower (5555, auth) │
                    │    ├── /static/* ──► Static Files        │
                    │    └── /*  ──────► PM2/Node (3000)       │
                    │                                          │
                    │  Celery Worker (celery.service)          │
                    └─────────────────────────────────────────┘
                              │                    │
                              ▼                    ▼
                    ┌─────────────┐      ┌─────────────────┐
                    │ Azure Redis │      │ Azure PostgreSQL │
                    └─────────────┘      └─────────────────┘
```

## Prerequisites

- Azure VM (Ubuntu 22.04 LTS recommended)
- Domain pointed to VM's public IP
- SSL certificates from ZeroSSL
- Azure PostgreSQL database
- Azure Redis Cache

---

## Quick Reference (For Redeployment)

### SSH to Server
```bash
ssh user@your-vm-ip
```

### Deployment Commands
```bash
cd /home/appuser/AlgoQuest-LMS
./deploy/deploy.sh
```

### Service Management
```bash
# Check status
sudo systemctl status nginx
sudo systemctl status gunicorn
sudo systemctl status celery
sudo systemctl status flower
pm2 status

# Restart services
sudo systemctl restart nginx
sudo systemctl restart gunicorn
sudo systemctl restart celery
sudo systemctl restart flower
pm2 restart algoquest-frontend

# View logs
sudo journalctl -u gunicorn -f
sudo journalctl -u celery -f
sudo journalctl -u flower -f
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

### 8. Configure Gunicorn, Celery Worker, and Flower Services

Apply the same service setup in both **staging** and **production** environments (with separate `REDIS_URL` databases/instances and unique `FLOWER_BASIC_AUTH` credentials).

```bash
sudo cp /home/appuser/AlgoQuest-LMS/deploy/gunicorn.service /etc/systemd/system/gunicorn.service
sudo cp /home/appuser/AlgoQuest-LMS/deploy/celery.service /etc/systemd/system/celery.service
sudo cp /home/appuser/AlgoQuest-LMS/deploy/flower.service /etc/systemd/system/flower.service
sudo systemctl daemon-reload
sudo systemctl enable gunicorn celery flower
sudo systemctl start gunicorn celery flower
```

> **Security:** Set `FLOWER_BASIC_AUTH="user:strong-password"` in `.env.backend`. `flower.service` refuses to start without it and binds strictly to `127.0.0.1:5555` behind Nginx HTTPS (`/flower/`). Consider adding IP allowlist rules to `location /flower/` in production.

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
sudo systemctl restart gunicorn celery flower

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
sudo systemctl status celery
sudo systemctl status flower
sudo systemctl status nginx
pm2 status
```

### View Logs
```bash
# Gunicorn/Django logs
sudo journalctl -u gunicorn -f
sudo journalctl -u gunicorn --since "1 hour ago"

# Celery worker & dead-letter logs
sudo journalctl -u celery -f
grep "task_dead_letter" /home/appuser/AlgoQuest-LMS/logs/celery-stderr.log

# Flower dashboard logs
sudo journalctl -u flower -f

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

## Switching Domains

To switch from `dev.example.com` to `example.com` (or any other domain):

### 1. Update SSL Certificates
Upload new certificates for the target domain to `/home/appuser/AlgoQuest-LMS/certs/`.

### 2. Update Nginx Config
```bash
# Replace domain in nginx config
sudo sed -i 's/dev.example.com/example.com/g' /etc/nginx/sites-available/algoquest

# For production, you may want www redirect too:
sudo nano /etc/nginx/sites-available/algoquest
# Add: server_name example.com www.example.com;

# Test and reload
sudo nginx -t && sudo systemctl reload nginx
```

### 3. Update Environment Files
```bash
cd /home/appuser/AlgoQuest-LMS

# Backend
sed -i 's/dev.example.com/example.com/g' .env.backend

# Frontend (requires rebuild)
sed -i 's/dev.example.com/example.com/g' .env.frontend
cd frontend && npm run build
pm2 restart algoquest-frontend
```

---

## Environment Variables Reference

See `.env.backend.example` and `.env.frontend.example` for all required variables.
