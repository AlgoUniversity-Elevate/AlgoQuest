from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase

from batches.bulk_enrollment.import_service import run_import
from batches.bulk_enrollment.validators import _classify_row, validate_rows
from batches.models import Batch, BatchEnrollment, BulkEnrollmentJob, BulkEnrollmentRow
from batches.services import can_assign_students
from cohorts.models import Cohort
from enrollments.models import Enrollment


User = get_user_model()


class BulkEnrollmentLogicTests(TestCase):
    def setUp(self):
        self.cohort = Cohort.objects.create(
            name="Bulk Test Cohort",
            slug="bulk-test-cohort",
            description="Test cohort",
            color="from-blue-500 to-purple-500",
            image="https://example.com/bulk.png",
            duration="4 weeks",
            level="Intermediate",
            start_date="2026-01-01",
            price=0,
            original_price=0,
        )
        self.batch = Batch.objects.create(
            cohort=self.cohort,
            name="Morning Batch",
            start_date=date(2026, 1, 1),
        )
        self.student = User.objects.create_user(
            username="bulk-student@example.com",
            email="bulk-student@example.com",
            password="TestPass123!",
        )
        self.admin = User.objects.create_user(
            username="bulk-admin@example.com",
            email="bulk-admin@example.com",
            password="TestPass123!",
            is_staff=True,
        )

    def row(self, **overrides):
        row = {
            "row_num": 2,
            "user": self.student.email,
            "batch": self.batch.name,
            "assigned_by": self.admin.email,
            "notes": "Imported in test",
        }
        row.update(overrides)
        return row

    def test_assign_permission_requires_active_staff(self):
        inactive_admin = User(
            username="inactive-admin",
            email="inactive@example.com",
            is_active=False,
            is_staff=True,
        )
        regular_user = User(username="regular", email="regular@example.com", is_active=True)

        self.assertTrue(can_assign_students(self.admin))
        self.assertFalse(can_assign_students(inactive_admin))
        self.assertFalse(can_assign_students(regular_user))
        self.assertFalse(can_assign_students(None))

    def test_validate_rows_handles_required_format_and_duplicate_conditions(self):
        already_enrolled = BatchEnrollment.objects.create(
            user=self.student,
            batch=self.batch,
            assigned_by=self.admin,
        )
        rows = [
            self.row(),
            self.row(row_num=3),
            self.row(row_num=4, user=""),
            self.row(row_num=5, user="not-an-email"),
            self.row(row_num=6, batch="Missing Batch"),
        ]

        result = validate_rows(rows)

        self.assertEqual(result[0]["status"], "skipped")
        self.assertEqual(result[0]["message"], "Already enrolled")
        self.assertEqual(result[1]["status"], "skipped")
        self.assertEqual(result[1]["message"], "Already enrolled")
        self.assertEqual(result[2]["status"], "error")
        self.assertIn("required", result[2]["message"])
        self.assertEqual(result[3]["status"], "error")
        self.assertIn("Invalid email format", result[3]["message"])
        self.assertEqual(result[4]["status"], "error")
        self.assertIn("Batch not found", result[4]["message"])

    def test_classify_row_marks_duplicate_in_csv_before_database_duplicate(self):
        row = self.row()
        seen = {(row["user"].lower(), row["batch"].lower())}

        status, message = _classify_row(
            row,
            {row["user"].lower(): self.student},
            {row["assigned_by"].lower(): self.admin},
            {row["batch"].lower(): self.batch},
            set(),
            seen,
        )

        self.assertEqual(status, "skipped")
        self.assertEqual(message, "Duplicate row in CSV")

    def test_run_import_creates_enrollment_and_cohort_enrollment(self):
        job = BulkEnrollmentJob.objects.create(created_by=self.admin)
        BulkEnrollmentRow.objects.create(
            job=job,
            row_number=2,
            user_email=self.student.email,
            batch_name=self.batch.name,
            assigned_by_email=self.admin.email,
            notes="Imported in test",
            status=BulkEnrollmentRow.STATUS_VALID,
            message="Ready to import",
        )

        run_import(job)

        job.refresh_from_db()
        self.assertTrue(job.is_imported)
        self.assertEqual(job.enrolled_count, 1)
        self.assertEqual(job.skipped_count, 0)
        self.assertTrue(BatchEnrollment.objects.filter(user=self.student, batch=self.batch).exists())
        self.assertTrue(Enrollment.objects.filter(user=self.student, cohort=self.cohort, status="active").exists())

    def test_run_import_is_not_reentrant(self):
        job = BulkEnrollmentJob.objects.create(created_by=self.admin, is_imported=True)

        with self.assertRaises(ValueError):
            run_import(job)
