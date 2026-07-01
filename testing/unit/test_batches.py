from datetime import date, datetime
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone

from cohorts.models import Cohort
from batches.models import Batch, BatchEnrollment
from batches.serializers import (
    MyBatchSerializer, 
    BatchSerializer, 
    AdminBatchSerializer, 
    BatchEnrollmentDetailSerializer
)

User = get_user_model()

class BatchSerializersTestCase(TestCase):
    def setUp(self):
        # 1. Set up a base user and cohort
        self.staff_user = User.objects.create_user(
            username="staff@example.com",
            email="staff@example.com",
            password="securepassword123",
            is_staff=True
        )
        self.student_user = User.objects.create_user(
            username="student1@example.com",
            email="student1@example.com",
            first_name="Alice",
            password="securepassword123"
        )
        self.cohort = Cohort.objects.create(
            name="Frontend Engineer Cohort",
            slug="frontend-engineer",
            color="orange",
            image="https://example.com/img.png",
            duration="8 weeks",
            level="Beginner",
            price=9999.00,
            original_price=15000.00
        )

        # 2. Set up a Batch instance with date ranges
        self.batch = Batch.objects.create(
            cohort=self.cohort,
            name="Batch 1",
            description="Our first frontend cohort batch.",
            start_date=date(2026, 6, 1),
            end_date=date(2026, 7, 27),
            is_active=True
        )

        # 3. Create a batch enrollment record
        self.enrollment = BatchEnrollment.objects.create(
            user=self.student_user,
            batch=self.batch,
            assigned_by=self.staff_user,
            notes="Assigned via admin panel during onboarding."
        )

    def test_my_batch_serializer_representation(self):
        """Verifies that MyBatchSerializer formats ISO dates and cohort mappings correctly."""
        serializer = MyBatchSerializer(instance=self.enrollment)
        data = serializer.data

        self.assertEqual(data["id"], self.batch.id)
        self.assertEqual(data["name"], "Batch 1")
        self.assertEqual(data["cohort"]["name"], "Frontend Engineer Cohort")
        self.assertEqual(data["cohort"]["slug"], "frontend-engineer")
        self.assertEqual(data["startDate"], "2026-06-01")
        self.assertEqual(data["endDate"], "2026-07-27")
        self.assertEqual(data["isActive"], True)
        # Verify enrolledAt is in ISO string format
        self.assertTrue(data["enrolledAt"].startswith("2026-"))

    def test_admin_batch_serializer_student_count(self):
        """Verifies AdminBatchSerializer calculates the correct studentCount aggregation."""
        # Create two more student enrollments in this batch
        user2 = User.objects.create_user(username="student2@example.com", email="student2@example.com", password="pass")
        user3 = User.objects.create_user(username="student3@example.com", email="student3@example.com", password="pass")
        BatchEnrollment.objects.create(user=user2, batch=self.batch)
        BatchEnrollment.objects.create(user=user3, batch=self.batch)

        serializer = AdminBatchSerializer(instance=self.batch)
        data = serializer.data

        # Total student count should count all enrollments (3 total)
        self.assertEqual(data["studentCount"], 3)
        self.assertEqual(data["name"], "Batch 1")

    def test_batch_enrollment_detail_serializer_representation(self):
        """Verifies enrollment metadata layouts are mapped properly in camelCase."""
        serializer = BatchEnrollmentDetailSerializer(instance=self.enrollment)
        data = serializer.data

        self.assertEqual(data["id"], self.enrollment.id)
        self.assertEqual(data["userId"], str(self.student_user.id))
        self.assertEqual(data["userEmail"], "student1@example.com")
        self.assertEqual(data["userName"], "Alice")
        self.assertEqual(data["batchName"], "Batch 1")
        self.assertEqual(data["cohortName"], "Frontend Engineer Cohort")
        self.assertEqual(data["assignedBy"], "staff@example.com")
        self.assertEqual(data["notes"], "Assigned via admin panel during onboarding.")
