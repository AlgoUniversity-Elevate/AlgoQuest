# Test Coverage Report

Generated: 2026-06-13

## Summary

| Area | Tests | Coverage |
|--------|--------|--------|
| Backend (Django) | 118 | 82% |
| Frontend (Vitest) | 18 | 0.77% |
| Total Tests | 136 | — |

---

## Backend Coverage Highlights

### High Coverage Areas

| Module | Coverage |
|----------|----------|
| Users | 93% |
| Cohorts Views | 100% |
| Enrollments Views | 90% |
| Payments Views | 89% |
| Progress Views | 90% |
| Knowledge Base | 100% |
| Security | 94% |

### Fully Covered Test Suites

- batches/tests/test_batches.py
- cohorts/tests/test_cohorts.py
- curriculum/tests/test_curriculum.py
- enrollments/tests/test_enrollments.py
- knowledge_base/tests/test_knowledge_base.py
- payments/tests/test_payments.py
- progress/tests/test_progress.py
- security/tests/test_security.py
- showcase/tests/test_showcase.py
- users/tests/test_users.py

### Backend Results

```bash
Ran 118 tests in 23.189s

OK
```

Overall backend coverage:

```text
TOTAL 3795 statements
690 missed
82% coverage
```

---

## Frontend Coverage

### Tested Components

- Button
- Badge
- Input
- utils

### Frontend Results

```bash
Test Files: 4 passed
Tests: 18 passed
```

### Coverage

Frontend overall coverage remains low because only shared UI primitives are currently covered while most route and page components are not yet tested.

---

## How to Run

### Backend

```bash
cd backend
python manage.py test
```

### Backend Coverage

```bash
coverage run --source='.' manage.py test
coverage report
coverage html
```

### Frontend

```bash
cd frontend
npm run test:coverage
```
