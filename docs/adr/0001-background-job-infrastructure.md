# ADR 0001: Background Job Infrastructure (Celery + Redis)

- **Status:** Accepted
- **Date:** 2026-12-22
- **Issue:** #255

## Context

Several slow or external-I/O operations currently run directly inside the Gunicorn request/response cycle:

- Transactional emails (login OTP, password-reset OTP, password-reset links, security alerts)
- AI flashcard and quiz generation (LLM calls + YouTube transcript fetches)
- Video duration extraction (`mutagen` / `yt-dlp`) and duration sync
- Bulk CSV enrollment imports (up to thousands of rows)
- Server-side PostHog analytics dispatch

`Makefile` and `deploy/.env.backend.example` already reference Redis (`REDIS_URL`), but Django settings have no shared cache or task broker configured. Gunicorn workers can block or time out under load, and transient SMTP/LLM/network failures have no retry or dead-letter logging.

## Decision

Adopt **Celery 5** with **Redis** as both broker and result backend, **Django's built-in `RedisCache`** for shared caching/rate-limiting, and **Flower** for monitoring behind authentication.

### Alternatives Considered

| Option | Strengths | Why not selected |
| --- | --- | --- |
| **Celery + Redis** | Mature Django integration, built-in exponential backoff retries, task routing/queues, `on_failure` hooks for dead-letter logging, Flower dashboard with Basic Auth, native `rediss://` support for Azure Redis Cache. | Selected. Slightly heavier dependency footprint than RQ/Huey, but matches existing Redis infra and operational needs. |
| **RQ (Redis Queue)** | Simpler API and smaller codebase. | Lacks built-in routing/canvas primitives and has a more limited monitoring story (`rq-dashboard` has fewer auth/metrics features than Flower). |
| **Huey** | Lightweight single-dependency task queue. | Smaller ecosystem, no built-in equivalent to Flower with Prometheus metrics and authenticated web UI, fewer retry/signal ergonomics for multi-queue isolation. |

## Design

### Queues

Tasks are routed by workload so a single worker can consume all queues initially and scale independently later:

- `emails` — OTP codes, password reset emails, security alerts
- `ai` — flashcard and quiz generation (with transcript fetch)
- `imports` — bulk CSV enrollment imports
- `media` — video duration extraction and sync
- `default` — analytics events and general tasks

### Reliability & Dead-Letter Logging

- `CELERY_TASK_ACKS_LATE = True` and `CELERY_WORKER_PREFETCH_MULTIPLIER = 1` prevent losing in-flight tasks on worker restarts.
- All tasks inherit from `config.celery.AlgoQuestTask` with bounded retries (`max_retries`), exponential backoff, and jitter for transient failures.
- Exhausted tasks emit structured JSON log entries to the dedicated `dead_letter` logger (`on_failure` hook, plus a `task_failure` signal handler fallback for any task not using `AlgoQuestTask`).

### Security & Sensitive Data

- Email tasks use `ignore_result=True` and `log_args=False` so OTP codes and email payloads are never written to the result backend or dead-letter logs.
- Password-reset link emails pass only `(user_id, reset_token_id)` and load the token in the worker rather than placing the token URL on the broker.
- AI task status polling (`GET /api/curriculum/tasks/<task_id>`) requires authentication and checks task ownership before returning status or results.
- Flower binds strictly to `127.0.0.1:5555`, requires `FLOWER_BASIC_AUTH`, and is served through Nginx over HTTPS at `/flower/`.

### Cache & Local/Test Fallbacks

- When `REDIS_URL` is configured outside tests, `CACHES["default"]` uses `django.core.cache.backends.redis.RedisCache` so DRF throttle counters (`config/throttling.py`) are shared across Gunicorn workers.
- In local development without Redis and in pytest, `CACHES["default"]` falls back to `LocMemCache` and `CELERY_TASK_ALWAYS_EAGER` defaults to `True` during tests.

### Deployment

- Staging and production run `deploy/celery.service` (worker) and `deploy/flower.service` (dashboard) via systemd alongside `gunicorn.service`.
- `deploy/deploy.sh` restarts and health-checks both services on backend deploys.
- `REDIS_URL` supports `rediss://` TLS connections (e.g., Azure Redis Cache) with configurable certificate verification (`REDIS_SSL_CERT_REQS`).

## Consequences

- Request latency drops for email, duration extraction, CSV import, and AI generation endpoints.
- Failed tasks are retried automatically and captured in `dead_letter` logs for alerting and triage.
- Two additional systemd services (`celery`, `flower`) must be enabled and monitored in staging and production.
