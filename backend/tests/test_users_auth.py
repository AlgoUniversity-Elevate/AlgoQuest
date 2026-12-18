import uuid
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from users.models import (
    LoginAttempt,
    LoginOTP,
    PasswordResetOTP,
    PasswordResetToken,
    generate_otp_code,
    hash_otp_code,
    MAX_LOGIN_ATTEMPTS,
)
from users.serializers import (
    LoginSerializer,
    RequestOTPSerializer,
    SignupSerializer,
    UserSerializer,
    VerifyOTPSerializer,
)

User = get_user_model()


class UserModelAndHelpersTests(APITestCase):
    def test_user_creation_and_str(self):
        user = User.objects.create_user(
            username="student1@example.com",
            email="student1@example.com",
            password="StrongPassword123!",
            first_name="Student One",
        )
        self.assertEqual(str(user), "student1@example.com")
        self.assertTrue(user.check_password("StrongPassword123!"))

    def test_generate_and_hash_otp_code(self):
        code = generate_otp_code()
        self.assertEqual(len(code), 6)
        self.assertTrue(code.isdigit())
        hashed = hash_otp_code(code)
        self.assertEqual(len(hashed), 64)
        self.assertEqual(hashed, hash_otp_code(code))

    def test_login_attempt_lockout_and_reset(self):
        email = "lockout-test@example.com"
        attempt = LoginAttempt.objects.create(email=email)
        self.assertFalse(attempt.is_locked())

        for _ in range(MAX_LOGIN_ATTEMPTS):
            attempt.record_failure()

        self.assertTrue(attempt.is_locked())
        self.assertEqual(attempt.attempts, MAX_LOGIN_ATTEMPTS)
        self.assertIsNotNone(attempt.locked_until)

        attempt.reset()
        self.assertFalse(attempt.is_locked())
        self.assertEqual(attempt.attempts, 0)
        self.assertIsNone(attempt.locked_until)

    def test_login_otp_validity_and_matching(self):
        user = User.objects.create_user(
            username="otp-user@example.com",
            email="otp-user@example.com",
            password="Pass123!",
        )
        raw_code = "123456"
        otp = LoginOTP.objects.create(
            user=user,
            code_hash=hash_otp_code(raw_code),
            expires_at=timezone.now() + timedelta(minutes=5),
        )
        self.assertTrue(otp.is_valid())
        self.assertTrue(otp.matches("123456"))
        self.assertFalse(otp.matches("654321"))

        # Expired OTP
        otp.expires_at = timezone.now() - timedelta(minutes=1)
        otp.save()
        self.assertFalse(otp.is_valid())

    def test_password_reset_token_validity(self):
        user = User.objects.create_user(
            username="reset-user@example.com",
            email="reset-user@example.com",
            password="Pass123!",
        )
        token = PasswordResetToken.objects.create(user=user)
        self.assertTrue(token.is_valid())

        token.used = True
        self.assertFalse(token.is_valid())

    def test_password_reset_otp_session_validity(self):
        user = User.objects.create_user(
            username="reset-otp@example.com",
            email="reset-otp@example.com",
            password="Pass123!",
        )
        otp = PasswordResetOTP.objects.create(
            user=user,
            code_hash=hash_otp_code("654321"),
            expires_at=timezone.now() + timedelta(minutes=5),
        )
        self.assertTrue(otp.is_valid())
        self.assertFalse(otp.is_reset_session_valid())

        # Once verified, session token is populated and marked used
        otp.used = True
        otp.reset_session_token = uuid.uuid4()
        otp.reset_session_expires_at = timezone.now() + timedelta(minutes=15)
        otp.save()
        self.assertTrue(otp.is_reset_session_valid())


class UserSerializersTests(APITestCase):
    def test_signup_serializer_valid_data(self):
        data = {
            "name": "Alex Smith",
            "email": "alex@example.com",
            "phone": "9876543210",
            "password": "SecretPassword123!",
        }
        serializer = SignupSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        user = serializer.save()
        self.assertEqual(user.email, "alex@example.com")
        self.assertEqual(user.first_name, "Alex Smith")
        self.assertEqual(user.phone, "9876543210")

    def test_signup_serializer_omitted_and_blank_phone_allowed(self):
        for phone_payload in ({}, {"phone": ""}):
            with self.subTest(phone_payload=phone_payload):
                data = {
                    "name": "No Phone User",
                    "email": "nophone@example.com",
                    "password": "SecretPassword123!",
                    **phone_payload,
                }
                serializer = SignupSerializer(data=data)
                self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_signup_serializer_invalid_phone_rejected(self):
        for invalid_phone in ("123", "555-0100", "12345678901", "abcdefghij", "٠١٢٣٤٥٦٧٨٩"):
            with self.subTest(phone=invalid_phone):
                data = {
                    "name": "Bad Phone User",
                    "email": "badphone@example.com",
                    "phone": invalid_phone,
                    "password": "SecretPassword123!",
                }
                serializer = SignupSerializer(data=data)
                self.assertFalse(serializer.is_valid())
                self.assertIn("phone", serializer.errors)

    def test_signup_serializer_duplicate_email(self):
        User.objects.create_user(username="dup@example.com", email="dup@example.com", password="pass")
        data = {
            "name": "Duplicate User",
            "email": "dup@example.com",
            "password": "SecretPassword123!",
        }
        serializer = SignupSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("email", serializer.errors)

    def test_user_serializer_camel_case_representation(self):
        user = User.objects.create_user(
            username="rep@example.com",
            email="rep@example.com",
            first_name="Rep User",
            phone="1234567890",
        )
        data = UserSerializer(user).data
        self.assertEqual(data["email"], "rep@example.com")
        self.assertEqual(data["name"], "Rep User")
        self.assertEqual(data["phone"], "1234567890")


class UserAuthViewsTests(APITestCase):
    def setUp(self):
        self.password = "ValidPassword123!"
        self.user = User.objects.create_user(
            username="auth-test@example.com",
            email="auth-test@example.com",
            password=self.password,
            first_name="Auth Tester",
        )

    def test_signup_view_success(self):
        response = self.client.post(reverse("signup"), {
            "name": "Jane Doe",
            "email": "jane@example.com",
            "phone": "9998887777",
            "password": "Password123!",
            "device_uuid": "00000000-0000-0000-0000-000000000001",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("token", response.data)
        self.assertEqual(response.data["user"]["email"], "jane@example.com")

    def test_signup_view_duplicate_email_fails(self):
        response = self.client.post(reverse("signup"), {
            "name": "Auth Tester Copy",
            "email": self.user.email,
            "password": "Password123!",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)

    def test_login_view_success(self):
        response = self.client.post(reverse("login"), {
            "email": self.user.email,
            "password": self.password,
            "device_uuid": "00000000-0000-0000-0000-000000000002",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("token", response.data)
        self.assertEqual(response.data["user"]["email"], self.user.email)

    def test_login_view_invalid_password(self):
        response = self.client.post(reverse("login"), {
            "email": self.user.email,
            "password": "WrongPassword!",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIn("error", response.data)

    def test_login_lockout_after_max_attempts(self):
        for _ in range(MAX_LOGIN_ATTEMPTS):
            self.client.post(reverse("login"), {
                "email": self.user.email,
                "password": "WrongPassword!",
            }, format="json")

        locked_response = self.client.post(reverse("login"), {
            "email": self.user.email,
            "password": "WrongPassword!",
        }, format="json")
        self.assertEqual(locked_response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertTrue(locked_response.data["locked"])

    def test_me_view_requires_authentication(self):
        unauth_response = self.client.get(reverse("me"))
        self.assertEqual(unauth_response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.user)
        auth_response = self.client.get(reverse("me"))
        self.assertEqual(auth_response.status_code, status.HTTP_200_OK)
        self.assertEqual(auth_response.data["user"]["email"], self.user.email)

    def test_logout_view(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(reverse("logout"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["success"])

    def test_forgot_and_reset_password_flow(self):
        forgot_res = self.client.post(reverse("forgot-password"), {
            "email": self.user.email,
        }, format="json")
        self.assertEqual(forgot_res.status_code, status.HTTP_200_OK)

        token = PasswordResetToken.objects.filter(user=self.user, used=False).first()
        self.assertIsNotNone(token)

        reset_res = self.client.post(reverse("reset-password"), {
            "token": str(token.token),
            "password": "BrandNewPassword123!",
        }, format="json")
        self.assertEqual(reset_res.status_code, status.HTTP_200_OK)

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("BrandNewPassword123!"))

    def test_reset_password_invalid_token(self):
        reset_res = self.client.post(reverse("reset-password"), {
            "token": str(uuid.uuid4()),
            "password": "BrandNewPassword123!",
        }, format="json")
        self.assertEqual(reset_res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_otp_request_and_verify_flow(self):
        req_res = self.client.post(reverse("request-otp"), {
            "email": self.user.email,
        }, format="json")
        self.assertEqual(req_res.status_code, status.HTTP_200_OK)

        otp_record = LoginOTP.objects.filter(user=self.user).first()
        self.assertIsNotNone(otp_record)

        # Set a known code
        known_code = "777888"
        otp_record.code_hash = hash_otp_code(known_code)
        otp_record.save()

        # Verify with wrong code
        wrong_res = self.client.post(reverse("verify-otp"), {
            "email": self.user.email,
            "otp": "000000",
        }, format="json")
        self.assertEqual(wrong_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Verify with correct code
        correct_res = self.client.post(reverse("verify-otp"), {
            "email": self.user.email,
            "otp": known_code,
            "device_uuid": "00000000-0000-0000-0000-000000000003",
        }, format="json")
        self.assertEqual(correct_res.status_code, status.HTTP_200_OK)
        self.assertIn("token", correct_res.data)
