# E2E Testing — Progress & Handoff Notes

**Owner:** Akshita  
**Status:** Complete — 24/24 tests passing

---

## How to run

Both servers must be running first:
```bash
# Terminal 1 — backend
cd backend && source venv/bin/activate && python manage.py runserver 8000

# Terminal 2 — frontend
cd frontend && npm run start
```

One-time DB seed (safe to re-run):
```bash
cd backend && source venv/bin/activate && python manage.py create_test_user
```

Run all tests:
```bash
cd testing/e2e
TEST_USER_EMAIL=testuser@algoelevate.ai TEST_USER_PASSWORD=TestPass123! TEST_COHORT_SLUG=system-design npm test
```

---

## What's covered (24 tests)

| File | What it tests |
|---|---|
| `tests/home.spec.ts` | Landing page loads, CTA, FAQ, showcase, signin link |
| `tests/auth.spec.ts` | Login, wrong password error, forgot password, sign out |
| `tests/dashboard.spec.ts` | Dashboard load, unauth redirect, profile nav |
| `tests/curriculum.spec.ts` | Enrolled access, curriculum page, hub, unauth gate |
| `tests/payment.spec.ts` | Order API auth guard, order creation, tampered payment reject |
| `tests/progress.spec.ts` | Mark lesson complete, MCQ submission |

---

## What was needed to make it work

- **Test user** — `testuser@algoelevate.ai` seeded via `create_test_user` management command
  - Must be `is_staff=True` to bypass single-device binding
  - Enrollment must be `status='active'` (not `completed`) for `_is_enrolled()` check to pass
- **Test data** — `create_test_user` seeds a published module + video lesson + MCQ lesson in the `system-design` cohort
- **Auth state** — Playwright saves `localStorage` after login to `fixtures/auth-state.json` and reuses it across all tests

---

## To share with manager

1. Branch: `e2e-testing`
2. Commit: `testing/` folder + `backend/users/management/commands/create_test_user.py` + `docs/azure-video-storage-research.md`
3. Open PR → paste link in team chat with:
   > "E2E done — 24/24 passing. Tool: Playwright. Covers auth, dashboard, curriculum access gating, payment API, lesson progress + MCQ. Setup: `python manage.py create_test_user` then `npm test` in `testing/e2e/`."

---

## Files changed

```
testing/e2e/
  playwright.config.ts
  package.json
  .env.test                        ← fill in real creds before CI
  fixtures/auth.setup.ts           ← login + save session
  tests/home.spec.ts
  tests/auth.spec.ts
  tests/dashboard.spec.ts
  tests/curriculum.spec.ts
  tests/payment.spec.ts
  tests/progress.spec.ts

backend/users/management/commands/create_test_user.py   ← seeds test user + lessons

docs/azure-video-storage-research.md                    ← manager's research ask
```
