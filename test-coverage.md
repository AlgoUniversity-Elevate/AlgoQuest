# Unit Test Coverage

## Scope

The repository test suites cover critical frontend and backend business logic:

- Frontend utility and data-transformation functions
- Roadmap progress, sorting, status, and next-lesson derivation
- CTF countdown and metadata helpers
- Authentication and device/theme utility behavior
- Backend model constraints and REST API behavior
- CTF scoring and submission rules
- Student enrollment, curriculum, progress, and authentication flows
- Bulk CSV enrollment validation and import service behavior

## Commands

Run the complete frontend suite:

```bash
cd frontend
npm test
```

Generate the frontend coverage report:

```bash
cd frontend
npm run test:coverage
```

The HTML, LCOV, and text reports are written to `testing/coverage/frontend`.

Run the complete backend suite:

```bash
cd backend
DEBUG=True venv/bin/python -m pytest
```

The pytest configuration automatically generates:

- A terminal coverage report with missing lines
- An HTML report in `testing/coverage/backend`

## Isolation and determinism

- Frontend time-dependent tests use Vitest fake timers.
- Frontend browser state is reset through the shared test setup.
- Django tests use database transaction rollback and isolated `TestCase`/`APITestCase` fixtures.
- Tests do not depend on external services or network calls.

## Current baseline

The baseline suites pass locally:

- Frontend: 39 test files, 241 tests
- Backend: 93 tests
- Frontend statement coverage: 42.97%
- Backend statement coverage: 68%
