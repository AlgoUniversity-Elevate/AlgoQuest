# PostHog analytics

Analytics is **off by default**: with no key configured, every call is a no-op (dev, CI, tests).

## Architecture

| Layer | Owns | Where |
|---|---|---|
| Browser (`posthog-js`) | Page views, autocapture, session replay, CTA/funnel UX events, video behaviour, search, checkout dismissal, client exceptions | `frontend/app/lib/analytics.ts`, `frontend/app/components/AnalyticsProvider.tsx` |
| Django (`posthog`) | Business-truth events: signup, login, payments, enrollment, lesson completion, AI usage, device blocks, admin actions; uncaught exceptions | `backend/analytics/` |

**Identity.** `distinct_id = str(user.pk)` on both sides. The browser calls `identify()` after auth
resolves; the backend uses the same id. Every API request carries `X-POSTHOG-DISTINCT-ID` and
`X-POSTHOG-SESSION-ID`, so anonymous server events (failed login, enrollment) and session
replays line up with the browser. `reset()` runs on logout.

**Privacy & Consent.** Browser analytics (`posthog-js`) is **consent-gated**: it is not imported or
initialised until the user explicitly opts in via the cookie consent banner or preferences modal
(`frontend/app/lib/consent.tsx`, `frontend/app/components/consent/CookieConsentBanner.tsx`).
Zero PostHog network requests are sent before consent. Users can inspect, customize (analytics vs.
masked session replay), or revoke their consent at any time via the footer "Cookie settings" link,
`/privacy`, or Profile → Settings. When revoked, session recording stops, PostHog persistence is
reset, and capturing opts out immediately.

Passwords, OTPs, tokens and phone numbers are never sent. On the frontend, `identify()` sends
only the opaque `user.pk` unless `VITE_POSTHOG_IDENTIFY_PII=true`; on the backend, `email`/`name`
are set only when `POSTHOG_IDENTIFY_PII=True`. Replay masks all inputs (`maskAllInputs: true`),
redacts `[data-ph-mask]` / `.ph-mask` / `[data-pii]` elements, blocks `[data-ph-block]` /
`.ph-no-capture`, and disables recording network headers/bodies. `respect_dnt` and URL personal-data
masking (`mask_personal_data_properties`) are enabled.

## Setup steps

1. **Create a PostHog project** (US or EU cloud). Copy the *Project API key* (`phc_…`).
2. **Backend env** (`backend/.env`):
   ```
   POSTHOG_API_KEY=phc_...
   POSTHOG_HOST=https://us.i.posthog.com      # eu.i.posthog.com for EU
   ```
   `pip install -r backend/requirements.txt` (adds `posthog`). Restart gunicorn.
3. **Frontend env** (`.env` / `.env.frontend`) — build-time, so **rebuild** after changing:
   ```
   VITE_POSTHOG_KEY=phc_...
   VITE_POSTHOG_HOST=/ingest                  # via nginx proxy; use the full URL in local dev
   VITE_POSTHOG_UI_HOST=https://us.posthog.com
   ```
   `npm ci && npm run build && pm2 restart` as usual.
4. **Nginx**: `deploy/nginx.conf` now contains the `/ingest` reverse proxy. Copy it to
   `/etc/nginx/sites-available/algoquest`, then `sudo nginx -t && sudo systemctl reload nginx`.
   (Switch the hosts to `eu.i.posthog.com` / `eu-assets.i.posthog.com` for an EU project.)
5. **Verify**: open the site, then PostHog → *Activity* → live events. You should see `$pageview`,
   then after login an identified person, then `user_logged_in` (source: backend).
6. **In PostHog**: create the funnels/dashboards below; enable *Error tracking* and *Session replay*
   for the project; set person-profile retention/GDPR settings to match your policy.

## Event catalogue

Naming: `object_action`, snake_case, past tense. Backend: `backend/analytics/events.py`.
Frontend: `AnalyticsEvent` in `frontend/app/lib/analytics.ts`.

**Backend (source of truth):** `user_signed_up`, `user_logged_in{method}`, `user_logged_out`,
`login_failed`, `account_locked`, `login_otp_requested`, `login_otp_failed`,
`password_reset_requested|otp_verified|completed`, `session_refresh_failed{reason}`,
`device_login_blocked`, `device_transfer_requested`, `payment_order_created|failed`,
`payment_verified`, `payment_verification_failed`, `enrollment_created{revenue,currency}`,
`lesson_completed|uncompleted`, `lesson_mcq_submitted`, `lesson_bookmark_toggled`,
`lesson_note_created`, `discussion_post_created|reply_created|post_upvoted`,
`ai_flashcards_generated`, `ai_quiz_generated`, `ai_quiz_evaluated`,
`showcase_project_submitted`, `showcase_feedback_added`, `batch_student_assigned|removed`.

**Frontend (UX only):** `$pageview`, `cohort_viewed`, `cta_clicked{cta,location}`, `faq_toggled`,
`video_hero_played`, `auth_modal_opened`, `auth_submitted`, `auth_failed`, `device_blocked_shown`,
`checkout_started|opened|dismissed|failed|completed`, `lesson_viewed`,
`lesson_video_started|paused|completed`, `search_performed`, `search_result_clicked`,
`showcase_project_viewed`, `showcase_submit_opened`, `profile_updated`, `theme_changed`,
`api_error` (5xx/429 only), `security_event_detected`, plus autocapture and `$exception`.

## Recommended insights

- **Acquisition→revenue funnel:** `$pageview` (/cohort/*) → `cta_clicked{cta=enroll}` → `checkout_started` → `checkout_opened` → `payment_verified` → `enrollment_created`.
- **Checkout leak:** breakdown `checkout_failed.stage`, count `checkout_dismissed`.
- **Signup funnel:** `auth_modal_opened` → `auth_submitted{flow=signup}` → `user_signed_up`.
- **Activation:** `enrollment_created` → `lesson_viewed` → `lesson_completed` within 7 days.
- **Retention:** returning on `lesson_viewed`; **engagement:** `lesson_video_*`, AI events.
- **Revenue:** sum of `enrollment_created.revenue`.
- **Health:** `api_error` by endpoint, `$exception` volume, `session_refresh_failed` by reason, `device_login_blocked`.

## Adding a new event

1. Add the constant (`events.py` and/or `AnalyticsEvent`).
2. Backend: `track(events.X, user=request.user, request=request, properties={...})`.
   Frontend: `track(AnalyticsEvent.X, {...})`. Prefer the backend for anything that changes state.
3. Never include secrets/PII in properties. Keep the property names snake_case.

## Notes

- Both wrappers swallow all errors; analytics can't break a request or render.
- Backend events are queued on a background thread and flushed on process exit. If you run
  gunicorn with `preload_app = True`, initialise per-worker (`post_fork`) — current config doesn't preload.
- Tests never send events (`POSTHOG_ENABLED` is false when running `manage.py test`).
- Consent gating is built into `initAnalytics()` / `syncAnalyticsConsent()` via `frontend/app/lib/consent.tsx`.
