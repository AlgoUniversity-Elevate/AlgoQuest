from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth import get_user_model

from users.models import (
    LoginAttempt, 
    MAX_LOGIN_ATTEMPTS, 
    LOCKOUT_DURATION_HOURS,
    LoginOTP, 
    PasswordResetOTP, 
    PasswordResetToken, 
    hash_otp_code
)
from users.serializers import (
    UserSerializer,
    SignupSerializer,
    LoginSerializer,
    RequestOTPSerializer,
    VerifyOTPSerializer
)

class LoginAttemptTestCase(TestCase):
    def test_record_failure_increments_attempts(self):
        """
        Unit Test: Verifies that recording a failed login attempt 
        increments the counter and sets a timestamp, but doesn't lock yet.
        """
        attempt = LoginAttempt.objects.create(email="test@example.com")
        self.assertEqual(attempt.attempts, 0)
        self.assertFalse(attempt.is_locked())

        # Record a single failure
        attempt.record_failure()

        # Check counter went up, timestamp is set, and status is unlocked
        self.assertEqual(attempt.attempts, 1)
        self.assertIsNotNone(attempt.last_attempt_at)
        self.assertFalse(attempt.is_locked())

    def test_lockout_after_max_attempts(self):
        """
        Unit Test: Verifies that reaching the MAX_LOGIN_ATTEMPTS limit
        locks out the email and sets the locked_until timestamp.
        """
        attempt = LoginAttempt.objects.create(email="attacker@example.com")

        # Record failures up to the max limit (5)
        for _ in range(MAX_LOGIN_ATTEMPTS):
            attempt.record_failure()

        # Check that the email is locked and lockout duration is applied
        self.assertEqual(attempt.attempts, MAX_LOGIN_ATTEMPTS)
        self.assertTrue(attempt.is_locked())
        self.assertIsNotNone(attempt.locked_until)

    def test_reset_clears_lockout(self):
        """
        Unit Test: Verifies that calling reset() clears the counter 
        and removes the lockout status.
        """
        # Create a manually locked out record
        attempt = LoginAttempt.objects.create(
            email="locked@example.com",
            attempts=MAX_LOGIN_ATTEMPTS,
            locked_until=timezone.now() + timedelta(hours=LOCKOUT_DURATION_HOURS)
        )
        self.assertTrue(attempt.is_locked())

        # Reset the attempt
        attempt.reset()

        # Assert all fields are reset
        self.assertEqual(attempt.attempts, 0)
        self.assertFalse(attempt.is_locked())
        self.assertIsNone(attempt.locked_until)
        self.assertIsNone(attempt.last_attempt_at)


User = get_user_model()

class LoginOTPTestCase(TestCase):
    def setUp(self):
        # Create a test user needed to link with OTPs
        self.user = User.objects.create_user(
            username="student@example.com", 
            email="student@example.com", 
            password="securepassword123"
        )

    def test_login_otp_valid_when_new(self):
        """Verifies a newly generated, active OTP is valid."""
        otp = LoginOTP.objects.create(
            user=self.user,
            code_hash=hash_otp_code("123456"),
            expires_at=timezone.now() + timedelta(minutes=5)
        )
        self.assertTrue(otp.is_valid())

    def test_login_otp_invalid_when_used(self):
        """Verifies OTP is invalid if it has already been used."""
        otp = LoginOTP.objects.create(
            user=self.user,
            code_hash=hash_otp_code("123456"),
            expires_at=timezone.now() + timedelta(minutes=5),
            used=True
        )
        self.assertFalse(otp.is_valid())

    def test_login_otp_invalid_when_expired(self):
        """Verifies OTP is invalid if its expiration time is in the past."""
        otp = LoginOTP.objects.create(
            user=self.user,
            code_hash=hash_otp_code("123456"),
            expires_at=timezone.now() - timedelta(minutes=1)
        )
        self.assertFalse(otp.is_valid())

    def test_login_otp_matches_correct_code(self):
        """Verifies matches() correctly compares hashed codes."""
        otp = LoginOTP.objects.create(
            user=self.user,
            code_hash=hash_otp_code("123456"),
            expires_at=timezone.now() + timedelta(minutes=5)
        )
        self.assertTrue(otp.matches("123456"))
        self.assertFalse(otp.matches("wrongcode"))


class PasswordResetOTPTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="reset@example.com", 
            email="reset@example.com", 
            password="securepassword123"
        )

    def test_password_reset_session_validation(self):
        """Verifies valid password reset session constraints."""
        otp = PasswordResetOTP.objects.create(
            user=self.user,
            code_hash=hash_otp_code("654321"),
            expires_at=timezone.now() + timedelta(minutes=5),
            used=True,
            reset_session_token="11111111-1111-1111-1111-111111111111",
            reset_session_expires_at=timezone.now() + timedelta(minutes=10)
        )
        self.assertTrue(otp.is_reset_session_valid())


class PasswordResetTokenTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="token@example.com", 
            email="token@example.com", 
            password="securepassword123"
        )

    def test_token_validity_periods(self):
        """Verifies token validity lifetimes (valid within 1 hour, invalid if older)."""
        token = PasswordResetToken.objects.create(user=self.user)
        self.assertTrue(token.is_valid())

        # Set token creation time to more than an hour ago manually
        token.created_at = timezone.now() - timedelta(hours=2)
        token.save()
        self.assertFalse(token.is_valid())


class UserSerializerTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="john@example.com",
            email="john@example.com",
            first_name="John Doe",
            phone="+1234567890",
            avatar="https://example.com/avatar.png"
        )

    def test_user_serializer_to_representation(self):
        """Verifies custom dictionary representation formats keys in camelCase."""
        serializer = UserSerializer(instance=self.user)
        data = serializer.data
        self.assertEqual(data["id"], str(self.user.id))
        self.assertEqual(data["email"], "john@example.com")
        self.assertEqual(data["name"], "John Doe")
        self.assertEqual(data["phone"], "+1234567890")
        self.assertEqual(data["avatar"], "https://example.com/avatar.png")


class SignupSerializerTestCase(TestCase):
    def test_signup_serializer_valid_data(self):
        """Verifies validation succeeds with all correct registration fields."""
        data = {
            "name": "Jane Doe",
            "email": "jane@example.com",
            "phone": "+1987654321",
            "password": "strongpassword123"
        }
        serializer = SignupSerializer(data=data)
        self.assertTrue(serializer.is_valid())

    def test_signup_serializer_missing_required_fields(self):
        """Verifies validation fails when critical fields are missing."""
        data = {
            "phone": "+1987654321"
        }
        serializer = SignupSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("name", serializer.errors)
        self.assertIn("email", serializer.errors)
        self.assertIn("password", serializer.errors)

    def test_signup_serializer_duplicate_email(self):
        """Verifies registration fails if the email already belongs to a user."""
        User.objects.create_user(
            username="duplicate@example.com",
            email="duplicate@example.com",
            password="somepassword123"
        )
        data = {
            "name": "Duplicate User",
            "email": "duplicate@example.com",
            "password": "newpassword123"
        }
        serializer = SignupSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("email", serializer.errors)
        self.assertEqual(
            serializer.errors["email"][0], 
            "A user with this email already exists."
        )

    def test_signup_serializer_password_too_short(self):
        """Verifies validation fails if password has fewer than 6 characters."""
        data = {
            "name": "Jane Doe",
            "email": "jane@example.com",
            "password": "short"
        }
        serializer = SignupSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("password", serializer.errors)

    def test_signup_serializer_creates_user(self):
        """Verifies serializer save() creates and returns a valid User object."""
        data = {
            "name": "Alice Smith",
            "email": "alice@example.com",
            "phone": "+155555555",
            "password": "supersecretpassword"
        }
        serializer = SignupSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        user = serializer.save()
        self.assertIsInstance(user, User)
        self.assertEqual(user.email, "alice@example.com")
        self.assertEqual(user.first_name, "Alice Smith")
        self.assertEqual(user.phone, "+155555555")
        self.assertTrue(user.check_password("supersecretpassword"))


class VerifyOTPSerializerTestCase(TestCase):
    def test_verify_otp_serializer_validation(self):
        """Verifies format validations for verify OTP data inputs."""
        # Valid data
        serializer = VerifyOTPSerializer(data={"email": "student@example.com", "otp": "123456"})
        self.assertTrue(serializer.is_valid())

        # Invalid email format
        serializer = VerifyOTPSerializer(data={"email": "invalid-email", "otp": "123456"})
        self.assertFalse(serializer.is_valid())
        self.assertIn("email", serializer.errors)

        # OTP field too long (max_length is 12)
        serializer = VerifyOTPSerializer(data={"email": "student@example.com", "otp": "1234567890123"})
        self.assertFalse(serializer.is_valid())
        self.assertIn("otp", serializer.errors)

