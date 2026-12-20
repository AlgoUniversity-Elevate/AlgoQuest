<!--
Copyright 2026 AlgoUniversity YC S21
SPDX-License-Identifier: Apache-2.0
-->

# Environment Variables Reference

This is the single reference table for every environment variable read by AlgoQuest across:

- `backend/config/settings.py`
- `backend/.env.example`
- `deploy/.env.backend.example`
- `deploy/.env.frontend.example`

Never commit real `.env` files, secrets, or API keys.

## Backend Environment Variables

### Core Django, Security & Networking

| Variable | Required? | Default (in `settings.py`) | Purpose / Notes |
| --- | --- | --- | --- |
| `DEBUG` | No (dev only) | `False` | Set `True` for local development only. Must be `False` in production. |
| `SECRET_KEY` | **Yes in prod** | Dev fallback only when `DEBUG=True` | App refuses to start when `DEBUG=False` and `SECRET_KEY` is unset. Generate with `python -c "import secrets; print(secrets.token_urlsafe(50))"`. |
| `ALLOWED_HOSTS` | Recommended in prod | `localhost,127.0.0.1` | Comma-separated allowed hostnames (e.g. `yourdomain.com,localhost`). |
| `USE_X_FORWARDED_HOST` | No | `False` | Enable only behind a trusted reverse proxy that sets `X-Forwarded-Host`. |
| `CORS_ALLOWED_ORIGINS` | **Yes in prod** | `http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000` | Comma-separated allowed frontend origins. |
| `CSRF_TRUSTED_ORIGINS` | **Yes in prod (HTTPS)** | *(unset)* | Comma-separated trusted HTTPS origins (e.g. `https://yourdomain.com`). |
| `SECURE_HSTS_SECONDS` | No | `31536000` | Applied when `DEBUG=False`. |
| `STATIC_ROOT` | No (prod) | `<BASE_DIR>/staticfiles` | Directory where `collectstatic` writes static files. |
| `DJANGO_LOG_LEVEL` | No | `INFO` | Log level for the `django` logger. |
| `SECURITY_ADMIN_EMAILS` | No | *(empty)* | Comma-separated admin emails notified on security events. |

### Database & Caching

| Variable | Required? | Default (in `settings.py`) | Purpose / Notes |
| --- | --- | --- | --- |
| `DATABASE_URL` | **Yes in prod** | *(empty → SQLite)* | PostgreSQL URL (`postgres://user:pass@host:5432/db`, add `?sslmode=require` if required). When empty or commented out, Django uses local `backend/db.sqlite3`. **Note:** `backend/.env.example` has a local Postgres URL uncommented—comment it out if you want SQLite locally. |
| `REDIS_URL` | Recommended in prod | *(not read in `settings.py` yet)* | Listed in `deploy/.env.backend.example` for production Redis cache setup (shared rate-limit cache across workers). |

### Throttling (DRF Rate Limits)

| Variable | Required? | Default (in `settings.py`) | Purpose / Notes |
| --- | --- | --- | --- |
| `THROTTLE_AUTH` | No | `30/min` (`100000/min` in tests) | Rate limit for auth endpoints. |
| `THROTTLE_AI` | No | `30/hour` (`100000/hour` in tests) | Rate limit for AI flashcard/quiz generation endpoints. |
| `THROTTLE_OTP` | No | `10/min` (`100000/min` in tests) | Rate limit for OTP endpoints. |

### Email & OTP Login

| Variable | Required? | Default (in `settings.py`) | Purpose / Notes |
| --- | --- | --- | --- |
| `EMAIL_BACKEND` | No | `django.core.mail.backends.console.EmailBackend` | Use `django.core.mail.backends.smtp.EmailBackend` in production. |
| `EMAIL_HOST` | Prod SMTP | `smtp.gmail.com` | SMTP server host. |
| `EMAIL_PORT` | Prod SMTP | `587` | SMTP server port. |
| `EMAIL_USE_TLS` | No | `True` | Enable TLS for SMTP. |
| `EMAIL_HOST_USER` | Prod SMTP | *(empty)* | SMTP username/email. |
| `EMAIL_HOST_PASSWORD` | Prod SMTP | *(empty)* | SMTP password or app password. |
| `DEFAULT_FROM_EMAIL` | No | `AlgoQuest <noreply@example.com>` | Default sender for transactional emails. |
| `FRONTEND_URL` | No | `http://localhost:5173` | Base frontend URL used in email links (e.g. password reset). |
| `OTP_EMAIL_HOST` | No | `EMAIL_HOST` | Dedicated SMTP host for OTP emails. |
| `OTP_EMAIL_PORT` | No | `EMAIL_PORT` | Dedicated SMTP port for OTP emails. |
| `OTP_EMAIL_USE_TLS` | No | `EMAIL_USE_TLS` | TLS toggle for OTP SMTP. |
| `OTP_EMAIL_HOST_USER` | No | `EMAIL_HOST_USER` | Dedicated mailbox username for OTP emails. |
| `OTP_EMAIL_HOST_PASSWORD` | No | `EMAIL_HOST_PASSWORD` | Dedicated mailbox password/app password for OTP emails. |
| `OTP_FROM_EMAIL` | No | `DEFAULT_FROM_EMAIL` | Sender address for OTP login emails. |
| `OTP_LENGTH` | No | `6` | Number of digits in generated OTP codes. |
| `OTP_EXPIRY_MINUTES` | No | `5` | OTP expiration window in minutes. |
| `OTP_MAX_ATTEMPTS` | No | `5` | Maximum verification attempts per OTP. |
| `OTP_RESEND_COOLDOWN_SECONDS` | No | `60` | Minimum wait before resending an OTP. |
| `OTP_MAX_REQUESTS_PER_HOUR` | No | `5` | Max OTP requests allowed per hour. |

### JWT & Device Binding (Single-Device Login)

| Variable | Required? | Default (in `settings.py`) | Purpose / Notes |
| --- | --- | --- | --- |
| `ACCESS_TOKEN_LIFETIME_MINUTES` | No | `20` | Short-lived JWT access token lifetime (minutes). |
| `REFRESH_TOKEN_LIFETIME_DAYS` | No | `30` | Device-bound opaque refresh token lifetime (days). |
| `DEVICE_REFRESH_COOKIE_NAME` | No | `refresh_token` | Name of the refresh token cookie. |
| `DEVICE_REFRESH_COOKIE_SAMESITE` | No | `Strict` | `SameSite` attribute for the refresh cookie. (`Secure` is tied automatically to `not DEBUG`.) |
| `DEVICE_SUPPORT_EMAIL` | No | `support@example.com` | Support contact shown in device-transfer prompts. |
| `DEVICE_TRANSFER_MAX_APPROVED_PER_30_DAYS` | No | `2` | Max approved device transfers per user per 30 days. |
| `DEVICE_TRANSFER_TICKET_MAX_AGE_SECONDS` | No | `600` | Expiry time for device-transfer tickets (seconds). |
| `DEVICE_BINDING_SHADOW_MODE` | **Check in prod** | `True` | **Important:** Default in `settings.py` is `True` (shadow mode: logs mismatches, allows login). Set `False` in production to enforce single-device blocking. |

### AI Gateway (Groq Primary + NVIDIA NIM Fallback)

| Variable | Required? | Default (in `settings.py`) | Purpose / Notes |
| --- | --- | --- | --- |
| `GROQ_API_KEYS` | For AI features | *(empty)* | Comma-separated Groq API keys (round-robined with cooldown on failure). |
| `GROQ_BASE_URL` | No | `https://api.groq.com/openai/v1` | OpenAI-compatible Groq endpoint. |
| `GROQ_DEFAULT_MODEL` | No | `openai/gpt-oss-120b` | Default Groq model. |
| `GROQ_CONNECT_TIMEOUT_SECONDS` | No | `10` | Connection timeout (seconds). |
| `GROQ_REQUEST_TIMEOUT_SECONDS` | No | `60` | Per-request read timeout (seconds). |
| `GROQ_TOTAL_TIMEOUT_SECONDS` | No | `90` | Total request budget across retries (seconds). |
| `GROQ_MAX_TOKENS` | No | `2048` | Max completion tokens. |
| `GROQ_KEY_COOLDOWN_SECONDS` | No | `60` | Cooldown after transient key failure (seconds). |
| `GROQ_KEY_COOLDOWN_SECONDS_AUTH_FAILURE` | No | `3600` | Cooldown after auth/401 key failure (seconds). |
| `NVIDIA_NIM_API_KEYS` | Optional fallback | *(empty)* | Comma-separated NVIDIA NIM API keys used when Groq keys are unset or exhausted. |
| `NVIDIA_NIM_BASE_URL` | No | `https://integrate.api.nvidia.com/v1` | OpenAI-compatible NVIDIA NIM endpoint. |
| `NVIDIA_NIM_DEFAULT_MODEL` | No | `meta/llama-3.1-70b-instruct` | Default NVIDIA NIM model. |
| `NVIDIA_NIM_CONNECT_TIMEOUT_SECONDS` | No | `10` | Connection timeout (seconds). |
| `NVIDIA_NIM_REQUEST_TIMEOUT_SECONDS` | No | `60` | Per-request read timeout (seconds). |
| `NVIDIA_NIM_TOTAL_TIMEOUT_SECONDS` | No | `90` | Total request budget (seconds). |
| `NVIDIA_NIM_MAX_TOKENS` | No | `2048` | Max completion tokens. |
| `NVIDIA_NIM_KEY_COOLDOWN_SECONDS` | No | `60` | Cooldown after transient key failure (seconds). |
| `NVIDIA_NIM_KEY_COOLDOWN_SECONDS_AUTH_FAILURE` | No | `3600` | Cooldown after auth key failure (seconds). |

### Analytics (PostHog — Backend)

Analytics are **off by default**. See [docs/analytics/posthog.md](analytics/posthog.md) for privacy details.

| Variable | Required? | Default (in `settings.py`) | Purpose / Notes |
| --- | --- | --- | --- |
| `POSTHOG_API_KEY` | No | *(empty)* | Leave empty to disable PostHog on the backend. |
| `POSTHOG_HOST` | No | `https://us.i.posthog.com` | PostHog ingestion host. |
| `POSTHOG_IDENTIFY_PII` | No | `False` | When `False`, PII is omitted from PostHog identification. |
| `POSTHOG_DEBUG` | No | `False` | Enable verbose PostHog SDK logging. |

## Frontend Environment Variables (`deploy/.env.frontend.example`)

`VITE_*` variables are baked in at **build time** — rebuild the frontend after changing them.

| Variable | Required? | Example / Default | Purpose / Notes |
| --- | --- | --- | --- |
| `VITE_API_BASE_URL` | **Yes** | `http://localhost:8000` (dev) / `https://yourdomain.com` (prod) | Backend API base URL. |
| `NODE_ENV` | Prod | `production` | Node runtime mode. |
| `PORT` | Prod | `3000` | Port for the built frontend server. |
| `VITE_POSTHOG_KEY` | No | *(unset)* | Enables frontend PostHog analytics when set. |
| `VITE_POSTHOG_HOST` | No | `/ingest` | Proxy path via nginx to avoid ad-blocker drops. |
| `VITE_POSTHOG_UI_HOST` | No | `https://us.posthog.com` | PostHog UI host. |
| `VITE_POSTHOG_RECORDINGS` | No | `false` | Set `"false"` to disable session replay. |
| `VITE_GA_TRACKING_ID` | No | *(unset)* | Optional Google Analytics tracking ID. |
| `VITE_CLARITY_PROJECT_ID` | No | *(unset)* | Optional Microsoft Clarity project ID. |
| `VITE_ENABLE_DEV_TOOLBAR` | No | `false` | Optional dev toolbar feature flag. |

## Production Notes

- Template files:
  - Local dev: copy `backend/.env.example` → `backend/.env`
  - Production backend: copy `deploy/.env.backend.example` → `.env.backend`
  - Production frontend: copy `deploy/.env.frontend.example` → `.env.frontend`
- Double-check `DEVICE_BINDING_SHADOW_MODE=False` and `DEBUG=False` before going live.
