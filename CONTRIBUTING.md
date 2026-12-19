# Contributing to AlgoQuest

Thanks for your interest! Contributions of all sizes are welcome.

## Getting started

See the [README](https://github.com/AlgoUniversity-Elevate/AlgoQuest/blob/main/README.md) for setup. In short:

```bash
make install
cp backend/.env.example backend/.env
make db-migrate && make db-seed
make dev
```

## Claiming an issue

Comment `/claim` on an issue to have it assigned to you. Open a PR that references it (e.g. `Fixes #123`) within **4 days**, or the issue is released automatically. An assigned issue cannot be claimed by someone else, and you can hold only **one** claimed issue at a time. Comment `/unclaim` to give it up early.

## Workflow

1. Fork the repo and create a branch (`feat/...` or `fix/...`).
2. Keep changes small and focused.
3. Run `make lint` and `make test` before opening a PR.
4. Open a pull request against `main` and fill in the template.

## Pull Request Best Practices

A good PR should make it easy for a maintainer to understand **what you changed, why you changed it, and how they can verify it works.**

Follow these practices for every PR.

### 1. Write a meaningful PR title

Your title should clearly explain what your contribution does.

**Good examples:**
- `feat: add search functionality to the problems page`
- `fix: resolve incorrect leaderboard rankings`
- `docs: update local setup instructions`
- `ui: improve mobile responsiveness of dashboard`

**Avoid:**
- `Fixed bugs`
- `My contribution`
- `Changes`
- `Final PR`

### 2. Always link the issue

If your PR addresses an existing issue, reference it in the description.

Use GitHub's closing keywords:

```text
Closes #123
Fixes #45
Resolves #67
```

This automatically links the PR to the issue and closes it when the PR is merged into the default branch.

If your PR is related to an issue but does not completely resolve it, use:

```text
Related to #123
```

**Never forget to reference the issue you claimed.**

### 3. Explain what you changed and why

Do not expect maintainers to figure out your contribution just by reading the code.

Your description should cover:

- **Problem:** What was wrong or missing?
- **Solution:** What did you implement or change?
- **Impact:** What does this improve for users or the project?

Avoid generic descriptions such as "Made some UI changes" or "Fixed the issue."

### 4. Provide testing instructions

This is one of the most important parts of a good PR.

Maintainers should be able to reproduce your testing and verify your changes without guessing.

Include:

- What tests you ran.
- What commands you executed.
- Which pages, APIs, or features you tested.
- The steps required to reproduce and verify the change.
- The expected result.

**Example:**

```markdown
### Testing

- Ran `make test` — passed.
- Ran `make lint` — passed.
- Tested the login flow manually.

Steps to verify:
1. Start the application using `make dev`.
2. Navigate to the login page.
3. Enter valid credentials.
4. Click Login.

Expected result:
The user should be redirected to the dashboard.
```

**Important:**
- Never claim tests passed if you did not run them.
- If a test fails, mention it honestly.
- If you cannot test something, explain why.
- Do not write only "Tested locally." Explain what you tested.

### 5. Add screenshots for UI changes

If your PR changes anything visual, screenshots are expected.

Include:
- Before and after screenshots when relevant.
- Screenshots of every important changed screen.
- Screenshots showing responsive behaviour if you changed mobile layouts.
- Screenshots of different states where relevant (loading, empty, error, success).

**Good practice:**

```markdown
### Screenshots

**Before:**
[Attach screenshot]

**After:**
[Attach screenshot]
```

Screenshots should be:
- Clear and readable.
- Relevant to the actual changes.
- Captured from your running application.
- Free of personal information, secrets, or sensitive data.

Do not attach unrelated screenshots just to fill the section.

### 6. Add videos for interactive changes

For changes involving interactions, workflows, animations, or multiple steps, a short screen recording or GIF can be more useful than screenshots.

Examples:
- Login and registration flows.
- Form submissions and validation.
- Navigation between pages.
- Interactive dashboards.
- Drag-and-drop functionality.
- Multi-step user workflows.

The recording should demonstrate the feature working from start to finish.

Keep it short and focused. A 15–30 second recording is usually enough.

### 7. Keep your PR small and focused

A PR should ideally solve one issue or deliver one logically connected improvement.

Avoid:
- Mixing unrelated features.
- Formatting or modifying unrelated files.
- Committing generated files unnecessarily.
- Including debugging code or console logs.
- Making unnecessary changes outside the issue's scope.

If your contribution becomes too large, consider splitting it into multiple PRs.

### 8. Review your own PR before submitting

Before requesting a review, inspect your own changes.

Check:
- Are all changes necessary for the issue?
- Did you accidentally modify unrelated files?
- Are there unnecessary debug statements or commented-out code?
- Are variable names and functions understandable?
- Are tests included where needed?
- Are there any exposed secrets or credentials?
- Does the application still work as expected?

Also open the **Files changed** tab on GitHub and review the complete diff.

### 9. Respond to review feedback

Opening a PR is not the end of your contribution.

- Read every review comment carefully.
- Ask questions if you do not understand feedback.
- Make the requested changes.
- Push updates to the same branch.
- Reply to comments explaining what you changed.
- Request another review when the changes are ready.

Do not ignore maintainer feedback or close a PR simply because changes were requested.

---

### Recommended PR Description Template

Use the following structure when creating your PR. Fill in every relevant section.

```markdown
## Description

Briefly explain what this PR does and why this change is needed.

## Related Issue

Closes #123

## Changes Made

- Describe the first major change.
- Describe the second major change.
- Describe any other relevant improvements.

## Testing

- [ ] `make test` passed.
- [ ] `make lint` passed.
- [ ] Manually tested the changes.

Testing instructions:
1. Step one.
2. Step two.
3. Step three.

Expected result:
Describe what should happen.

## Screenshots / Video

Attach before-and-after screenshots or a short recording
demonstrating the changes.

## Checklist

- [ ] My changes are limited to the scope of this issue.
- [ ] I have reviewed my own code.
- [ ] I have added or updated tests where necessary.
- [ ] I have not committed secrets or sensitive information.
- [ ] I have updated relevant documentation.
```

**Remember:** Remove sections that genuinely do not apply. For example, if your PR does not change the UI, mention `Not applicable – no UI changes` instead of attaching irrelevant screenshots.

---

### What makes a PR good?

Before submitting, ask yourself:

1. Can someone understand my changes without asking me for an explanation?
2. Have I linked the issue I worked on?
3. Have I explained what I changed and why?
4. Can someone reproduce my testing?
5. Have I attached screenshots or a video wherever relevant?
6. Have I reviewed my own code?
7. Have I responded to previous review comments?

If the answer to these questions is yes, you are on the right track.

**A good open-source contributor does not just write code. They make their work easy for others to understand, test, review, and maintain.**

## Guidelines

- Add or update tests for behaviour changes. See [TESTING.md](https://github.com/AlgoUniversity-Elevate/AlgoQuest/blob/main/TESTING.md).
- Never commit secrets, real user data, or third-party brand assets or photos.
- New source files should start with:
  ```
  Copyright 2026 AlgoUniversity YC S21
  SPDX-License-Identifier: Apache-2.0

  ```
- Report security issues privately (see [SECURITY.md](https://github.com/AlgoUniversity-Elevate/AlgoQuest/blob/main/SECURITY.md)).

## Licensing of contributions

By submitting a contribution you agree that it is licensed under the [Apache License 2.0](https://github.com/AlgoUniversity-Elevate/AlgoQuest/blob/main/LICENSE), as described in Section 5 of that license. The AlgoUniversity name and logos are not licensed for reuse (see [TRADEMARKS.md](https://github.com/AlgoUniversity-Elevate/AlgoQuest/blob/main/TRADEMARKS.md)).

## Agent Skills & Non-Product Files (`.agents/skills`)

Local AI agent skill bundles under `.agents/skills/` (previously 298 tracked files / 39,304 lines / ~2.0 MB) are **not tracked** in this repository and are ignored via `.gitignore` (under `.agents/`).

- **Decision:** Ignore (keep locally only; do not commit).
- **Why:** Reduces clone size and avoids noisy diffs from vendored third-party skill bundles that are not part of the AlgoQuest runtime or CI workflows.
- **Note on archives:** No `.zip`/`.tar`/`.gz` archives were found under `.agents/skills/`.
- **Local setup:** Contributors who use agent skills can keep them locally in `.agents/skills/` without affecting Git status.