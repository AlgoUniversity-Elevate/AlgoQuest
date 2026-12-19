<!--
Copyright 2026 AlgoUniversity YC S21
SPDX-License-Identifier: Apache-2.0
-->

# Public API & Developer Reference

AlgoQuest exposes a Django REST Framework API under `/api/`. By default, endpoints require JWT authentication (`IsAuthenticated`) unless explicitly marked `AllowAny`.

- **Local base URL:** `http://localhost:8000`
- **Admin Panel:** `http://localhost:8000/admin/`
- **Note on trailing slashes:** `APPEND_SLASH = False` is set in `backend/config/settings.py` to match frontend calls. Use the exact paths defined in each app's `urls.py`.

## Authentication

Pass the short-lived JWT access token (default lifetime: **20 minutes**, configurable via `ACCESS_TOKEN_LIFETIME_MINUTES`) in the `Authorization` header:

```http
Authorization: Bearer <access_token>
```

Token refresh is handled via a device-bound HTTP-only cookie (`refresh_token` by default; `Secure` is enabled automatically when `DEBUG=False`).

## Rate Limits (Throttling)

Configured in `backend/config/settings.py`:

| Scope | Default Limit | Env Override |
| --- | --- | --- |
| `auth` | `30/min` | `THROTTLE_AUTH` |
| `otp` | `10/min` | `THROTTLE_OTP` |
| `ai` | `30/hour` | `THROTTLE_AI` |

## Route Groups (`backend/config/urls.py`)

| Prefix | App (`urls.py`) | Purpose |
| --- | --- | --- |
| `/api/auth/` | `users.urls` | Signup, login, OTP login, logout, password reset, current user (`/api/auth/me`) |
| `/api/cohorts` | `cohorts.urls` | List cohorts and retrieve cohort details by slug |
| `/api/enrollments` | `enrollments.urls` | List user enrollments, create enrollment, check enrollment status |
| `/api/content/landing` | `content.urls` | Landing page content (mentors, testimonials, FAQs, logos, config) |
| `/api/batches` | `batches.urls` | Learner batch endpoints |
| `/api/admin/batches` | `batches.admin_urls` | Admin batch endpoints |
| `/api/curriculum` | `curriculum.urls` | Modules, lessons, videos, notes, discussions, AI flashcards & quizzes |
| `/api/admin/curriculum` | `curriculum.admin_urls` | Admin curriculum management endpoints |
| `/api/progress` | `progress.urls` | Lesson progress, streaks, bookmarks, recently viewed |
| `/api/profile` | `progress.views.profile_view` | Authenticated user profile endpoint |
| `/api/knowledge-base` | `knowledge_base.urls` | Knowledge base sections and articles |
| `/api/security` | `security.urls` | Security / content-protection event logging |
| `/api/devices` | `devices.urls` | Single-device binding and device-transfer endpoints |
| `/api/showcase` | `showcase.urls` | Project showcase endpoints |
| `/api/ctf` | `ctf.urls` | Capture-the-Flag arena & competitions (see [docs/ctf.md](ctf.md)) |

## Core Endpoint Quick Reference

| Endpoint | Method | Auth | Description |
| --- | --- | --- | --- |
| `/api/auth/signup` | `POST` | No | Register a new user |
| `/api/auth/login` | `POST` | No | Login, returns JWT access token |
| `/api/auth/logout` | `POST` | Yes | Logout current session |
| `/api/auth/me` | `GET` | Yes | Get authenticated user details |
| `/api/cohorts` | `GET` | No | List all active cohorts |
| `/api/cohorts/<slug>` | `GET` | No | Get cohort details by slug |
| `/api/content/landing` | `GET` | No | Fetch landing page content |
| `/api/enrollments` | `GET` | Yes | List current user's enrollments |
| `/api/enrollments` | `POST` | Yes | Enroll in a cohort |
| `/api/enrollments/check` | `GET` | Optional | Check enrollment status |

## Related Documentation

- [Environment Variables Reference](environment-variables.md)
- [Operations & Admin Handbook](operations-handbook.md)
- [Capture-the-Flag Arena](ctf.md)
- [PostHog Analytics](analytics/posthog.md)
- [Testing Guide](../TESTING.md)
- [Deployment Guide](../deploy/README.md)
