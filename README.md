# AlgoElevate

A cohort-based learning platform where users can browse programs, enroll via integrated payments, and track their progress through a personalized dashboard.

**Repository**: https://github.com/V4T54L/AlgoQuest-LMS

## Tech Stack

- **Frontend**: React Router 7 + Tailwind CSS
- **Backend**: Django REST Framework + SimpleJWT
- **Database**: SQLite (dev) / PostgreSQL (prod)
- **Payments**: Razorpay

## Prerequisites

- Python 3.12+
- Node.js 20+
- PostgreSQL 16+ (for production)

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/V4T54L/AlgoQuest-LMS.git
cd AlgoQuest-LMS
```

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Setup environment (optional for dev - uses SQLite by default)
cp .env.example .env

# Run migrations
python manage.py migrate

# Seed data
python manage.py seed_data           # Cohorts & pricing
python manage.py seed_landing_content # Landing page content

# Create admin user
python manage.py createsuperuser

# Start server
python manage.py runserver
```

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

### 4. Access the App

- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000/api
- **Admin Panel**: http://localhost:8000/admin

## Using the Makefile

For convenience, you can use the Makefile:

```bash
# Start both backend and frontend
make dev

# Backend only
make backend

# Frontend only
make frontend

# Run migrations
make migrate

# Seed all data
make seed
```

## Setup

```bash
# Install frontend dependencies
cd frontend && npm install

# Install backend dependencies
cd ../backend && . venv/bin/activate && pip install -r requirements.txt

# Register pre-commit hooks (runs tests on every commit)
git config core.hooksPath .husky
```

## Project Structure

```
AlgoQuest-LMS/
├── backend/                 # Django REST API
│   ├── config/             # Project settings
│   ├── users/              # User model & auth
│   ├── cohorts/            # Cohort & pricing models
│   ├── content/            # Landing page content (testimonials, FAQs, etc.)
│   ├── enrollments/        # User enrollments
│   ├── payments/           # Razorpay integration
│   └── requirements.txt
├── frontend/               # React Router 7 app
│   ├── app/
│   │   ├── routes/         # Page routes
│   │   ├── components/     # React components
│   │   └── lib/            # API client & utilities
│   └── public/
├── deploy/                 # Production deployment configs
│   ├── README.md           # Deployment guide
│   ├── nginx.conf
│   ├── gunicorn.conf.py
│   └── ecosystem.config.js
└── Makefile
```

## Environment Variables

### Backend (.env)

```bash
# Required for production
DEBUG=False
SECRET_KEY=your-secret-key
DATABASE_URL=postgres://user:pass@localhost:5432/elevate
ALLOWED_HOSTS=yourdomain.com,localhost
CORS_ALLOWED_ORIGINS=https://yourdomain.com

# Razorpay
RAZORPAY_KEY_ID=rzp_test_xxxxx
RAZORPAY_KEY_SECRET=your-secret
```

### Frontend (.env)

```bash
VITE_API_BASE_URL=http://localhost:8000
VITE_RAZORPAY_KEY_ID=rzp_test_xxxxx
```

## Admin Features

The Django admin panel includes:

- **Import/Export**: CSV, Excel, JSON export for all models
- **Content Management**: Testimonials, FAQs, Instructors, etc.
- **Per-Cohort Content**: Assign specific content to each cohort
- **Landing Page Config**: Hero, countdown, stats, and more

## API Endpoints

### Authentication

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/api/auth/signup` | POST | No | Register new user |
| `/api/auth/login` | POST | No | Login, returns JWT |
| `/api/auth/logout` | POST | Yes | Logout |
| `/api/auth/me` | GET | Yes | Get current user |

### Cohorts

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/api/cohorts` | GET | No | List all cohorts |
| `/api/cohorts/<slug>` | GET | No | Get cohort details |

### Content

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/api/content/landing` | GET | No | Landing page content |

### Enrollments

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/api/enrollments` | GET | Yes | List user's enrollments |
| `/api/enrollments` | POST | Yes | Create enrollment |
| `/api/enrollments/check` | GET | Optional | Check enrollment status |

### Payments

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/api/order` | POST | Optional | Create Razorpay order |
| `/api/payment/verify` | POST | No | Verify payment |

## Production Deployment

See [deploy/README.md](deploy/README.md) for detailed instructions on deploying to a production server with:

- Gunicorn (Django)
- PM2 (React Router SSR)
- Nginx (reverse proxy)
- PostgreSQL
- SSL/TLS certificates

## License

Proprietary - AlgoUniversity
