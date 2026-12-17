# Contributing to AlgoQuest

Thanks for your interest! Contributions of all sizes are welcome.

## Getting started

See the [README](README.md) for setup. In short:

```bash
make install     # backend venv + frontend deps
cp backend/.env.example backend/.env
make db-migrate && make db-seed
make dev
```

## Claiming an issue

Comment `/claim` on an issue to have it assigned to you. Open a PR that
references it (e.g. `Fixes #123`) within **4 days**, or the issue is released
automatically. An assigned issue cannot be claimed by someone else, and you
can hold only **one** claimed issue at a time. Comment
`/unclaim` to give it up early.

## Workflow

1. Fork the repo and create a branch (`feat/...` or `fix/...`).
2. Keep changes small and focused.
3. Run `make lint` and `make test` before opening a PR.
4. Open a pull request against `main` and fill in the template.

## Guidelines

- Add or update tests for behaviour changes. See [TESTING.md](TESTING.md).
- Never commit secrets, real user data, or third-party brand assets or photos.
- New source files should start with:
  ```
  Copyright 2026 AlgoUniversity YC S21
  SPDX-License-Identifier: Apache-2.0
  ```
- Report security issues privately (see [SECURITY.md](SECURITY.md)).

## Licensing of contributions

By submitting a contribution you agree that it is licensed under the
[Apache License 2.0](LICENSE), as described in Section 5 of that license.
The AlgoUniversity name and logos are not licensed for reuse
(see [TRADEMARKS.md](TRADEMARKS.md)).

See [docs/LABELS.md](docs/LABELS.md) for labels and milestones.
