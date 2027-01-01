# AlgoQuest-LMS Unit Testing Guide

This document outlines the testing architecture, tools, workflows, and guidelines for writing and running unit and integration tests across the AlgoQuest-LMS repository.

---

## 1. Testing Frameworks & Architecture Choices

### Frontend Testing
* **Runner & Framework**: [Vitest](https://vitest.dev/)
  * Native Vite integration for sub-second test start, fast ESM module resolution, and path alias (`~/...`) support.
* **DOM Environment**: `jsdom`
* **Assertion & Component Utilities**:
  * `@testing-library/react` (v16+) & `@testing-library/user-event`
  * `@testing-library/jest-dom` for custom DOM matchers.
  * Focuses on testing observable behavior and accessibility queries (`getByRole`, `getByLabelText`, `getByText`) rather than component implementation details.
* **Coverage Provider**: `@vitest/coverage-v8`

### Backend Testing
* **Runner & Framework**: [pytest](https://docs.pytest.org/) with `pytest-django`
  * Clean fixture management, fast test discovery, and rich assertion introspection.
* **Django Integration**: `django.test.TestCase` & `rest_framework.test.APITestCase`
  * Transaction rollback isolation per test.
  * Native client for REST API endpoints and session/JWT authentication.
* **Coverage Provider**: `pytest-cov` / `coverage.py`

---

## 2. Installation

### Frontend Dependencies
From the `frontend` directory:
```bash
cd frontend
npm install
```

### Backend Dependencies
From the `backend` directory (with active Python virtual environment):
```bash
cd backend
# Windows:
.\venv\Scripts\pip install -r requirements.txt -r requirements-test.txt

# macOS/Linux:
pip install -r requirements.txt -r requirements-test.txt
```

---

## 3. Running Tests

### Frontend Test Commands
From the `frontend/` directory:

* **Run all tests once**:
  ```bash
  npm test
  ```
* **Run in watch mode (interactive development)**:
  ```bash
  npm run test:watch
  ```
* **Run tests with coverage**:
  ```bash
  npm run test:coverage
  ```
* **Run typechecking**:
  ```bash
  npm run typecheck
  ```

### Backend Test Commands
From the `backend/` directory:

* **Run all unit & integration tests**:
  ```bash
  pytest
  ```
* **Run a specific test suite file**:
  ```bash
  pytest --no-cov tests/test_users_auth.py
  pytest --no-cov tests/test_cohorts_curriculum.py
  pytest --no-cov tests/test_enrollments_progress.py
  pytest --no-cov tests/test_devices_security.py
  ```
* **Run with coverage reporting**:
  ```bash
  pytest --cov-report=term-missing
  ```

---

## 4. Coverage Configuration & Exclusions

### Frontend Coverage
Configured in `frontend/vitest.config.ts`:
* **Included**: All production source files in `app/**/*.{ts,tsx}`.
* **Excluded**:
  * Test files (`__tests__/**`, `*.test.ts`, `*.test.tsx`).
  * Remix/React-Router generated routes and entrypoints (`app/routes/**`, `app/root.tsx`, `app/entry.*.tsx`).
  * Third-party wrappers with external API side-effects (`app/lib/analytics.ts`, `app/lib/device.ts`).

### Backend Coverage
The full `pytest` run in CI and locally collects both `tests/` and each app's
`tests.py`. It prints combined statement and branch coverage and writes
`backend/coverage.xml`. Use `--no-cov` for targeted runs so the full-suite
minimum does not apply to a subset.

The 61% minimum in `backend/pytest.ini` was checked with Python 3.13 and
PostgreSQL 16, matching CI, and with Python 3.12 and SQLite. Raise it when the full suite
reliably clears the next percentage point. Check individual apps from `backend/`
after a full run with `coverage report --rcfile=pytest.ini --include='enrollments/*'`.
Replace `enrollments` with `users` or `devices` for the other critical paths.

In GitHub Actions, `tests/conftest.py` writes a table to the job summary and
fails the job if coverage drops below 64% for users, 83% for devices or 90%
for enrollments. These are independent floors, so gains in one app cannot
hide a drop below another app's minimum. Raise the first two toward 90%.
To exercise the same check locally, set `GITHUB_STEP_SUMMARY` to the path
of a writable Markdown file when running the full suite.

Once report uploads are enabled, `codecov.yml` compares project coverage to the base commit with zero tolerance
for decreases. It sets 90% targets for changed code and each critical app.
There is no payments app in this repository. These checks and PR comments
require maintainers to enable Codecov and upload `backend/coverage.xml` from
both main and PR builds. The pytest checks work without that integration.

For maintainers enabling uploads, the Codecov action runs from the repository
root, even though the pytest step runs in `backend/`. After the pytest step,
select `backend/coverage.xml` explicitly with the action's `files` input and
set `disable_search: true`. Configure authentication in the project's CI
settings according to Codecov's public repository policy. Verify a report
on main before relying on PR comparisons. Do not expose secrets to fork builds.

Configured in `backend/pytest.ini`:
* **Included**: All backend apps (`users`, `cohorts`, `curriculum`, `enrollments`, `progress`, `devices`, `security`, etc.).
* **Excluded**:
  * Virtual environment directories (`*/venv/*`).
  * Database migrations (`*/migrations/*`).
  * Test suites (`*/tests/*` and `*/tests.py`).
  * Entry scripts (`manage.py`, `config/asgi.py`, `config/wsgi.py`).

---

## 5. How to Add New Tests

### Adding Frontend Component Tests
1. Create a `__tests__` directory alongside the component or in `app/components/<category>/__tests__/`.
2. Name the file `<ComponentName>.test.tsx`.
3. Wrap tests with necessary context providers if the component depends on auth, toast, theme, or routing:
   ```tsx
   import { describe, it, expect } from "vitest";
   import { render, screen } from "@testing-library/react";
   import { Button } from "~/components/ui/Button";

   describe("Button Component", () => {
     it("handles click events", async () => {
       // test observable user interactions
     });
   });
   ```

### Adding Backend Unit Tests
1. Add test classes to `backend/tests/test_<domain>.py` inheriting from `rest_framework.test.APITestCase` or `django.test.TestCase`.
2. Use `self.client.force_authenticate(user=user)` for authenticated API endpoint testing.
3. Test edge cases such as unauthenticated requests, missing payload fields, invalid tokens, and database uniqueness constraints.

---

## 6. Continuous Integration (GitHub Actions)

Unit tests are automated in `.github/workflows/ci.yml`:
* `backend-tests`: Provisions PostgreSQL, applies migrations, and executes `pytest`.
* `frontend-checks`: Validates TypeScript (`npm run typecheck`), executes `npm test`, and validates production build (`npm run build`).
* `e2e`: Runs end-to-end integration flows using Playwright after unit test jobs succeed.
