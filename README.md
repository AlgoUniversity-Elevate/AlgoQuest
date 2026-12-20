<p align="center">
  <a href="https://www.algouniversity.com/"><img src="docs/assets/algouniversity-logo.webp" alt="AlgoUniversity, backed by Y Combinator" width="320"></a>
</p>

# AlgoQuest by AlgoUniversity YC S21

An open-source, cohort-based learning platform (LMS). Browse programs, enroll, follow a curriculum with lessons, notes and quizzes, and track progress on a dashboard. Includes AI-generated flashcards and quizzes, a capture-the-flag arena and device-bound logins.

> **Note:** All landing-page content (mentors, testimonials, stats, FAQs) in the seed data is **fake sample content**. Replace it, and the logos and branding, with your own before deploying. See [TRADEMARKS.md](TRADEMARKS.md).

## Features

- Cohort programs with self-service enrollment (no payment integration included).
- Course player with curriculum, notes, bookmarks and a knowledge base.
- Dashboard and leaderboard.
- AI flashcards and quiz generation (Groq, with NVIDIA NIM as fallback).
- Capture-the-flag arena (see [docs/ctf.md](docs/ctf.md))
- Passwordless OTP login and single-device account binding
- Product analytics with PostHog (see [docs/analytics/posthog.md](docs/analytics/posthog.md))

## Tech Stack

- **Frontend**: React Router 7 + Tailwind CSS
- **Backend**: Django REST Framework + SimpleJWT
- **Database**: SQLite (dev) / PostgreSQL (prod)
- **AI**: Groq / NVIDIA NIM (OpenAI-compatible)
- **Analytics**: PostHog

## Architecture

![AlgoQuest architecture](docs/architecture.svg)

A browser talks to nginx, which serves the React Router 7 frontend and proxies `/api` to the Django REST backend. The backend stores data in PostgreSQL (SQLite in dev) and calls out to the AI providers, PostHog and SMTP.

## Prerequisites

- Python 3.12+
- Node.js 20+
- PostgreSQL 16+ (for production)

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 20+
- npm
- GNU Make

### 1. Clone the Repository

```bash
git clone https://github.com/AlgoUniversity-Elevate/AlgoQuest.git
cd AlgoQuest
```

### 2. Install Dependencies

```bash
make install
```

This creates the Python virtual environment, installs backend dependencies from `backend/requirements.txt` and `backend/requirements-test.txt`, and installs frontend dependencies using npm.

### 3. Configure Environment

```bash
cp backend/.env.example backend/.env
```

The example configuration uses SQLite for local development.

### 4. Initialize Database

```bash
make migrate
```

Optionally seed application data:

```bash
make seed
```

### 5. Start Development Servers

Run:

```bash
make dev
```

The command displays instructions for starting the services in separate terminals.

Terminal 1:

```bash
make backend
```

Terminal 2:

```bash
make frontend
```

### 6. Access the Application

- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- Django Admin: http://localhost:8000/admin/

## Using the Makefile

| Command | Description |
|---|---|
| `make help` | Display available commands |
| `make install` | Install all dependencies |
| `make install-backend` | Install Python dependencies |
| `make install-frontend` | Install frontend dependencies |
| `make dev` | Display development instructions |
| `make backend` | Start Django server |
| `make frontend` | Start React Router server |
| `make migrate` | Run database migrations |
| `make seed` | Seed application data |
| `make test` | Run all tests |
| `make test-backend` | Run backend tests |
| `make typecheck` | Run frontend type checking |

## Project Structure

```
AlgoQuest/
├── backend/                 # Django REST API
│   ├── config/             # Project settings
│   ├── users/              # User model & auth
│   ├── cohorts/            # Cohort & pricing models
│   ├── content/            # Landing page content (testimonials, FAQs, etc.)
│   ├── enrollments/        # User enrollments
│   ├── curriculum/         # Modules, lessons, assignments
│   ├── knowledge_base/     # Knowledge base content
│   ├── progress/           # Learning progress and streaks
│   ├── ai_gateway/         # AI provider gateway (flashcards, quizzes)
│   ├── ctf/                # Capture-the-flag arena
│   ├── devices/ security/  # Device binding and security
│   ├── showcase/           # Project showcase
│   ├── analytics/          # PostHog events
│   ├── tests/              # Backend tests
│   └── requirements.txt
├── frontend/               # React Router 7 app
│   ├── app/
│   │   ├── routes/         # Page routes
│   │   ├── components/     # React components
│   │   └── lib/            # API client & utilities
│   └── public/
├── docs/                   # Feature docs (CTF, analytics)
├── testing/e2e/            # Playwright end-to-end tests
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
# Required for production (the app refuses to start without SECRET_KEY when DEBUG is off)
DEBUG=False
SECRET_KEY=<long random string>
DATABASE_URL=postgres://user:pass@localhost:5432/<xxxx>
ALLOWED_HOSTS=yourdomain.com,localhost
CORS_ALLOWED_ORIGINS=https://yourdomain.com

```

### Frontend (.env)

```bash
VITE_API_BASE_URL=http://localhost:8000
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
| `/api/enrollments` | POST | Yes | Enroll in a cohort |
| `/api/enrollments/check` | GET | Optional | Check enrollment status |

## Testing

```bash
make test           # all tests
make test-backend   # backend only
```

See [TESTING.md](TESTING.md) for the full guide. CI runs on every pull request.

## Contributing

Contributions are welcome.

1. Fork the repo and create a branch (`feat/...` or `fix/...`).
2. Keep changes small and focused. Run `make lint` and `make test` before opening a PR.
3. Open a pull request against `main` with a short description of what and why.

See [CONTRIBUTING.md](CONTRIBUTING.md) for details. Never commit real secrets. Use `.env` files (they are gitignored) and copy from the `.env.example` files. To report a security issue, do not open a public issue; see [SECURITY.md](SECURITY.md).


## Analytics and privacy

Analytics (PostHog) are **off by default**. They turn on only if you set `POSTHOG_API_KEY` (backend) or `VITE_POSTHOG_KEY` (frontend). Even then, user identification with PII (`POSTHOG_IDENTIFY_PII`) and session recordings (`VITE_POSTHOG_RECORDINGS`) are off unless you enable them. If you enable analytics, update the privacy policy page (`frontend/app/routes/privacy.tsx`) to reflect your own data practices. The shipped privacy and terms pages describe AlgoUniversity's own service and are **not legal advice** for your deployment.

## Security and deployment

This software is provided as is, without warranty. Before exposing an instance to the internet:

- Set `DEBUG=False`, a strong `SECRET_KEY`, and your own `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS`.
- Serve over HTTPS and use a shared cache (e.g. Redis) so login/OTP rate limits apply across workers.
- Do not run `create_test_user` on production data. It creates a staff user with a known password and refuses to run unless `DEBUG=True`.
- Review [SECURITY.md](SECURITY.md) and the [deployment guide](deploy/README.md) (written for an Azure VM setup; adapt it to your infrastructure).

## License

Licensed under the [Apache License 2.0](LICENSE). Copyright 2026 AlgoUniversity YC S21.

The AlgoUniversity / AlgoQuest names, logos and brand assets are **not** licensed for reuse. See [NOTICE](NOTICE) and [TRADEMARKS.md](TRADEMARKS.md).
