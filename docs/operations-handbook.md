<!--
Copyright 2026 AlgoUniversity YC S21
SPDX-License-Identifier: Apache-2.0
-->

# Operations & Admin Handbook

This handbook covers local database seeding, Django Admin content management, all CSV bulk-enrollment workflows, and a troubleshooting FAQ for support teams.

> **Security reminder:** Never commit or paste real student emails, passwords, API keys, or production screenshots containing PII into documentation or tickets.

## 1. Local Setup & Database Seeding

### Prerequisites

- **Python 3.12+** (macOS default `/usr/bin/python3` is 3.9 and cannot install `Django==6.0.11`).
- **Node.js 20+** for the frontend.
- SQLite is used locally when `DATABASE_URL` is empty or commented out in `backend/.env`.

### First-Time Backend Setup

```bash
cd backend
cp -n .env.example .env
# Comment out DATABASE_URL in backend/.env if you want local SQLite instead of PostgreSQL
python3.12 -m venv venv          # or python3.14 depending on what is installed
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
```

> **Note:** The root `Makefile` currently contains legacy targets (`requirements/development.txt` in `install-backend` and `loaddata initial_data` in `db-seed`). Prefer the explicit `pip install -r requirements.txt` and `seed_*` management commands below.

### Seed Commands (Order Matters)

Run `seed_landing_content` **before** `seed_data`, because `seed_data` links landing content (instructors, testimonials, FAQs, etc.) to cohorts:

```bash
python manage.py seed_landing_content   # Sample mentors, testimonials, FAQs, logos, config
python manage.py seed_data              # Sample cohorts & pricing plans (links landing content)
python manage.py seed_ctf               # Optional: sample Capture-the-Flag arena data
```

If you ran `seed_data` first and saw `"Content not found. Run seed_landing_content first, then run this command again."`, simply run `seed_landing_content` and then re-run `seed_data` (both commands are safe to re-run).

> **Production warning:** Do **not** run `create_test_user` on production data. It creates a staff user with a known password and refuses to run unless `DEBUG=True`.

### Creating a Local Admin User

```bash
python manage.py createsuperuser
python manage.py runserver
```

Access Django Admin at `http://localhost:8000/admin/`.

---

## 2. Content Management in Django Admin

The Django Admin panel provides import/export (`CSV`, `Excel`, `JSON` via `django-import-export`) and rich content editing:

- **Cohorts** (`/admin/cohorts/cohort/`):
  - Manage basic info, hero video/image, pricing, stats, curriculum JSON, and per-cohort content selections (`mentors`, `testimonials`, `faqs`, `pain_points`, `transformations`, `achievements`, `why_different_cards`, `mentor_insights`).
  - Inline `PricingPlan` records are edited directly inside each Cohort page.
- **Landing Page Content** (`/admin/content/`):
  - Manage `CompanyLogo`, `Instructor`, `Testimonial`, `Bonus`, `FAQ`, `PainPoint`, `Transformation`, `Achievement`, `WhyDifferentCard`, `MentorInsight`, and landing-page config.
  - Note: Seed data is **fake sample content**. Replace it before deploying to production.

<!-- Add screenshot at docs/assets/admin-cohorts.png and uncomment:
![Django Admin Cohorts list](assets/admin-cohorts.png) -->

---

## 3. Bulk Enrollment & CSV Import Guides

AlgoQuest has **three** CSV import workflows in Django Admin. Use the right one for your task:

| Workflow | Where in Django Admin | Required CSV Columns | Optional Columns | Staging / Preview? |
| --- | --- | --- | --- | --- |
| **A. Batch Bulk Enrollment Wizard** *(Recommended for Support)* | `Batches` → `Batch enrollments` → **Bulk Enroll** button (`/admin/batches/batchenrollment/bulk-enroll/`) | `user`, `batch`, `assigned_by` | `notes` | **Yes** — Validate → Preview → Confirm → Error CSV |
| **B. Batch Admin Action** | `Batches` → `Batches` → select **1** batch → **Import students from CSV** | `email` | `notes` | No (immediate import) |
| **C. Cohort Admin Action** | `Cohorts` → `Cohorts` → select **1** cohort → **Import students from CSV** | `email` | *(none)* | No (immediate import) |

### Workflow A: Batch Bulk Enrollment Wizard (Recommended)

This is the safest flow for support teams because it validates every row before writing to the database and gives you a downloadable error report.

1. Log in to Django Admin (`/admin/`).
2. Go to **Batches → Batch enrollments**.
3. Click the **Bulk Enroll** button (top right), or open `/admin/batches/batchenrollment/bulk-enroll/`.
4. *(Optional)* Download the template via **sample.csv** (`/admin/batches/batchenrollment/bulk-enroll/sample.csv`).
5. Prepare your `.csv` file:
   - **Encoding:** UTF-8 (Excel UTF-8 BOM is handled automatically).
   - **File type:** `.csv` only (`.xlsx` / `.xls` files are rejected).
   - **Max file size:** **10 MB**.
   - **Columns** (header names are case-insensitive, extra spaces trimmed):
     - `user` — required (student's account identifier/email matching an existing user).
     - `batch` — required (exact batch name matching an existing batch).
     - `assigned_by` — required (staff/admin identifier).
     - `notes` — optional.
6. Upload the CSV and submit to create a staged `BulkEnrollmentJob`.
7. **Preview page:** Review valid vs. invalid rows (`BulkEnrollmentRow`). Fix any errors in your CSV if needed, or proceed with valid rows.
8. **Confirm:** Click Confirm to write valid enrollments to the database (this also triggers cohort auto-enrollment).
9. **Result & Error Report:** Check the summary counts and download `errors.csv` (`/admin/batches/batchenrollment/bulk-enroll/<job_id>/errors.csv`) to review skipped/invalid rows.

Example CSV:

```csv
user,batch,assigned_by,notes
student1@example.com,AI Cohort Batch 1,admin@example.com,Paid via bank transfer
student2@example.com,AI Cohort Batch 1,admin@example.com,Scholarship
```

<!-- Add screenshot at docs/assets/admin-batches.png and uncomment:
![Batch Bulk Enrollment page](assets/admin-batches.png) -->

### Workflow B: Batch Admin Action (Single Batch)

Use when adding existing students to **one** specific batch quickly:

1. Go to **Batches → Batches**.
2. Tick the checkbox for **exactly one** batch.
3. From the **Action** dropdown, choose **Import students from CSV** and click **Go**.
4. Upload a UTF-8 `.csv` with an `email` column (and optional `notes`).
5. Click **Import Students**. `assigned_by` is automatically set to your logged-in admin user.
6. Review the banner summary (`enrolled`, `skipped (not found)`, `skipped (already enrolled)`).

### Workflow C: Cohort Admin Action (Single Cohort)

Use when granting **cohort-level** access without assigning a batch:

1. Go to **Cohorts → Cohorts**.
2. Tick the checkbox for **exactly one** cohort.
3. From the **Action** dropdown, choose **Import students from CSV** and click **Go**.
4. Upload a UTF-8 `.csv` with an `email` column:

```csv
email
student1@example.com
student2@example.com
```

5. Click **Import Students**. New enrollments are created with `amount=0` and `status='active'`.
6. Review the summary message showing how many users were enrolled vs. skipped (`not found` / `already enrolled`).

<!-- Add screenshot at docs/assets/admin-cohort-csv-import.png and uncomment:
![Cohort CSV import page](assets/admin-cohort-csv-import.png) -->

---

## 4. Support & Operations FAQ

### CSV / Bulk Enrollment Errors

- **"Invalid file type. Only .csv files are accepted."**
  - Save/export the spreadsheet from Excel or Google Sheets as **CSV UTF-8 (.csv)** — `.xlsx` and `.xls` files are rejected.
- **"The file could not be decoded as UTF-8."**
  - Re-save the file using **UTF-8** encoding (in Excel: *Save As → CSV UTF-8 (Comma delimited)*).
- **"Missing required column(s): ..."**
  - Make sure row 1 is the exact header row. Workflow A requires `user`, `batch`, `assigned_by` (`notes` is optional). Workflows B & C require `email`.
- **"File too large (... MB). Maximum allowed size is 10 MB."**
  - Split the CSV into smaller batches under 10 MB and upload them one by one.
- **"Please select exactly one cohort/batch to import students into."**
  - Workflows B & C only work with **1** checkbox selected at a time.
- **Rows skipped as `not found`:**
  - The user must already have an account in AlgoQuest before CSV enrollment. Check for typos or extra spaces in the email, or ask the student to sign up first.
- **Rows skipped as `already enrolled`:**
  - Safe to ignore — the student already has an active enrollment in that cohort/batch.

### Setup & Login Issues

- **`connection to server at "localhost", port 5432 failed` during local dev:**
  - `backend/.env.example` has `DATABASE_URL=postgres://...` uncommented. Comment out `DATABASE_URL` in `backend/.env` to use local SQLite, or start your local PostgreSQL server.
- **`Could not find a version that satisfies the requirement Django==6.0.11`:**
  - You are likely using Python < 3.12 (macOS default `/usr/bin/python3` is 3.9). Install Python 3.12+ and recreate `backend/venv`.
- **`Content not found. Run seed_landing_content first`:**
  - Run `python manage.py seed_landing_content` first, then run `python manage.py seed_data` again.
- **Student blocked by single-device login / device transfer:**
  - Check `DEVICE_BINDING_SHADOW_MODE` in the environment (`True` logs mismatches without blocking; `False` enforces blocking). Support transfer limits are controlled by `DEVICE_TRANSFER_MAX_APPROVED_PER_30_DAYS` (default `2`).
