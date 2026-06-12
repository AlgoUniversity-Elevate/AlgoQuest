# Test Coverage Report

Generated: 2026-06-12

This document summarizes unit test coverage for the AlgoQuest-LMS codebase (Django backend + React frontend).

## Summary

| Area | Test Files | Tests | Line Coverage |
|------|------------|-------|---------------|
| Backend (Django) | 11 apps | 114 | **74%** |
| Frontend (React/Vitest) | 4 files | 18 | **0.86%** |
| **Combined** | 15 | **132** | — |

## How to Run Tests

### Backend

```bash
cd backend
source .venv/bin/activate   # or: python3 -m venv .venv && pip install -r requirements.txt
DATABASE_URL= python manage.py test
```

Use `DATABASE_URL=` to force SQLite for tests (avoids requiring a running PostgreSQL instance).

### Backend coverage

```bash
cd backend
source .venv/bin/activate
DATABASE_URL= coverage run --source='.' manage.py test
coverage report --omit='*/migrations/*,*/test_support/*,*/tests/*,manage.py,*/venv/*,*/.venv/*'
```

### Frontend

```bash
cd frontend
npm test              # run once
npm run test:coverage # with coverage report
```

---

## Backend Coverage by App

| App | Coverage | Key test areas |
|-----|----------|----------------|
| `users` | 93% views, 100% models/serializers | Auth, signup/login, password reset, `PasswordResetToken.is_valid()` |
| `cohorts` | 100% views, 98% models | List/detail, active filtering, pricing plans |
| `enrollments` | 90% views, 100% models/serializers | Create/list/check, slug vs ID lookup, duplicate prevention |
| `payments` | 89% views, 100% serializers | HMAC signature verification, Razorpay order creation (mocked) |
| `batches` | 90% signals, 50% views | Auto cohort enrollment signal, my batches, access control |
| `curriculum` | 92% models, 39% views | Video/Notes properties, lesson access (403/200), `_absolute_url` |
| `content` | 71% views, 95% models | `LandingPageConfig.get_active()`, landing page API |
| `progress` | 57% views, 88% models | `_modules_for_user`, profile GET/PATCH, lesson complete auth |
| `knowledge_base` | 100% views/serializers/models | Enrollment gate, staff bypass, published articles |
| `security` | 94% views, 100% models | Event logging, admin list/filter |
| `showcase` | 65% views, 84% serializers | Tech stack validation, approved-only wall, duplicate URL |

### Backend modules with low/no coverage

| Module | Coverage | Reason |
|--------|----------|--------|
| `cohorts/management/commands/seed_data.py` | 0% | Management command — not unit tested |
| `content/management/commands/seed_landing_content.py` | 0% | Management command — not unit tested |
| `progress/serializers.py` | 0% | Thin wrappers, unused in current API paths |
| `config/asgi.py`, `config/wsgi.py` | 0% | Deployment entry points |
| `curriculum/views.py` | 39% | Calendar, notes diary, admin endpoints |
| `batches/views.py` | 50% | Admin batch assign/remove/CSV import |

---

## Frontend Coverage by Module

| Module | Stmt Coverage | Tests |
|--------|---------------|-------|
| `app/lib/utils.ts` | 100% | 4 tests — `cn()` class merging |
| `app/components/ui/Button.tsx` | 100% | 5 tests — variants, loading, click |
| `app/components/ui/Badge.tsx` | 100% | 4 tests — variants, sizes |
| `app/components/ui/Input.tsx` | 100% | 5 tests — label, error, helper text |
| All other frontend files | 0% | Not yet covered |

Frontend overall statement coverage is low (**0.77%**) because the codebase has ~2,060 statements across routes, API client, auth, and page components. Current tests focus on shared UI primitives and utilities.

### Recommended next frontend test targets

1. `app/lib/api.ts` — API client request/response helpers
2. `app/lib/auth.tsx` — auth context and token handling
3. `app/components/auth/LoginForm.tsx`, `SignupForm.tsx` — form validation
4. Route loaders and data-fetching logic in `app/routes/`

---

## Test File Layout

```
backend/
  test_support/factories.py          # Shared test data helpers
  users/tests/test_users.py
  cohorts/tests/test_cohorts.py
  enrollments/tests/test_enrollments.py
  payments/tests/test_payments.py
  batches/tests/test_batches.py
  curriculum/tests/test_curriculum.py
  content/tests/test_content.py
  progress/tests/test_progress.py
  knowledge_base/tests/test_knowledge_base.py
  security/tests/test_security.py
  showcase/tests/test_showcase.py

frontend/
  vitest.config.ts                   # Vitest config (separate from Vite dev)
  app/test/setup.ts                  # @testing-library/jest-dom setup
  app/lib/utils.test.ts
  app/components/ui/Button.test.tsx
  app/components/ui/Badge.test.tsx
  app/components/ui/Input.test.tsx
```

---

## Known Gaps

1. **`progress/views.py:mark_lesson_complete`** — The view uses `completed` field but migrations may define `lesson_completed`; success-path tests are excluded until schema is aligned.
2. **Admin endpoints** — Batch CSV import, curriculum admin, and batch assign/remove have partial coverage.
3. **Signals** — `curriculum/signals.py` content event creation is not directly tested.
4. **Frontend routes/pages** — Large surface area (~1,800 lines) with no tests yet.

---

## Dependencies Added

- **Backend:** `coverage==7.9.1` in `requirements.txt`
- **Frontend:** Vitest + `@vitest/coverage-v8` already in `package.json`; test scripts added:
  - `npm test`
  - `npm run test:watch`
  - `npm run test:coverage`
