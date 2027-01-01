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
                    │    ├── /api/*  ──► Gunicorn (8000)       │
                    │    ├── /admin/* ──► Gunicorn (8000)      │
                    │    ├── /static/* ──► Static Files        │
                    │    └── /*  ──────► PM2/Node (3000)       │
                    │                                          │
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
- TLS certificates managed by Certbot (Let's Encrypt) or stored under `/etc/ssl/algoquest/`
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

Use Certbot (Let's Encrypt) so certificates live under `/etc/letsencrypt/live/<domain>/` and auto-renew:

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot certonly --nginx -d dev.example.com
```

If using manual certificates (e.g. ZeroSSL), store them under `/etc/ssl/algoquest/` (never inside the application repo directory):

```bash
sudo mkdir -p /etc/ssl/algoquest
sudo chmod 700 /etc/ssl/algoquest
# Copy certificate.crt, ca_bundle.crt, and privkey.pem into /etc/ssl/algoquest/
sudo sh -c 'cat /etc/ssl/algoquest/certificate.crt /etc/ssl/algoquest/ca_bundle.crt > /etc/ssl/algoquest/fullchain.pem'
sudo chown root:root /etc/ssl/algoquest/*
sudo chmod 600 /etc/ssl/algoquest/privkey.pem
sudo chmod 644 /etc/ssl/algoquest/fullchain.pem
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
├── logs/                  # Application logs
├── .env.backend           # Backend environment variables
└── .env.frontend          # Frontend environment variables
```

TLS certificates are stored outside the application directory under `/etc/letsencrypt/live/<domain>/` (Certbot) or `/etc/ssl/algoquest/` (manual).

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

Certbot renews Let's Encrypt certificates automatically via systemd timer. Verify renewal with:

```bash
sudo certbot renew --dry-run
```

If using manual certificates in `/etc/ssl/algoquest/`, replace `fullchain.pem` and `privkey.pem` (keeping `root:root` and `600` on `privkey.pem`), then reload Nginx:

```bash
sudo nginx -t && sudo systemctl reload nginx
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
Issue a certificate for the new domain with `sudo certbot certonly --nginx -d example.com` (or update the files in `/etc/ssl/algoquest/`).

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
