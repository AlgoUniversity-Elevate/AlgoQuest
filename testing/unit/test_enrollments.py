from datetime import timedelta
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone

from cohorts.models import Cohort
from enrollments.models import Enrollment
from enrollments.serializers import EnrollmentSerializer, CreateEnrollmentSerializer

User = get_user_model()

class EnrollmentSerializersTestCase(TestCase):
    def setUp(self):
        # Set up a test user and cohort
        self.user = User.objects.create_user(
            username="student@example.com",
            email="student@example.com",
            password="securepassword123"
        )
        self.cohort = Cohort.objects.create(
            name="Data Structures Cohort",
            slug="dsa-cohort",
            color="red",
            image="https://example.com/cover.png",
            duration="12 weeks",
            level="Advanced",
            price=19999.00,
            original_price=29999.00
        )

        # Create base enrollment instance
        self.enrollment = Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            payment_id="pay_abc123",
            order_id="order_xyz789",
            amount=19999.00,
            status="active",
            expires_at=timezone.now() + timedelta(days=90)
        )

    def test_enrollment_serializer_representation_with_expiration(self):
        """Verifies that EnrollmentSerializer correctly camelCases and formats fields."""
        serializer = EnrollmentSerializer(instance=self.enrollment)
        data = serializer.data

        self.assertEqual(data["id"], str(self.enrollment.id))
        self.assertEqual(data["userId"], str(self.user.id))
        self.assertEqual(data["cohortId"], str(self.cohort.id))
        self.assertEqual(data["cohortSlug"], "dsa-cohort")
        self.assertEqual(data["paymentId"], "pay_abc123")
        self.assertEqual(data["amount"], 19999.0)
        self.assertEqual(data["status"], "active")
        self.assertTrue(data["enrolledAt"].startswith("202"))
        self.assertTrue(data["expiresAt"].startswith("202"))

    def test_enrollment_serializer_representation_without_expiration(self):
        """Verifies that expiresAt is None if the enrollment doesn't expire."""
        self.enrollment.expires_at = None
        self.enrollment.save()

        serializer = EnrollmentSerializer(instance=self.enrollment)
        data = serializer.data
        self.assertIsNone(data["expiresAt"])

    def test_create_enrollment_serializer_validation(self):
        """Verifies schema validation constraints inside CreateEnrollmentSerializer."""
        valid_data = {
            "cohortId": "1",
            "cohortSlug": "dsa-cohort",
            "paymentId": "pay_abc123",
            "orderId": "order_xyz789",
            "amount": 19999.00
        }
        # Verify valid structure
        serializer = CreateEnrollmentSerializer(data=valid_data)
        self.assertTrue(serializer.is_valid())

        # Verify missing required cohortSlug field fails validation
        invalid_data = valid_data.copy()
        del invalid_data["cohortSlug"]
        serializer = CreateEnrollmentSerializer(data=invalid_data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("cohortSlug", serializer.errors)
