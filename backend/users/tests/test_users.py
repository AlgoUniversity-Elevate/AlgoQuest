from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from users.models import PasswordResetToken
from test_support.factories import create_user

User = get_user_model()


class UserModelTests(TestCase):
    def test_str_returns_email(self):
        user = create_user(email='alice@example.com')
        self.assertEqual(str(user), 'alice@example.com')

    def test_str_falls_back_to_username(self):
        user = User.objects.create_user(
            username='bob', email='', first_name='Bob', password='pass123456'
        )
        self.assertEqual(str(user), 'bob')


class PasswordResetTokenTests(TestCase):
    def setUp(self):
        self.user = create_user()

    def test_is_valid_for_fresh_unused_token(self):
        token = PasswordResetToken.objects.create(user=self.user)
        self.assertTrue(token.is_valid())

    def test_is_invalid_when_used(self):
        token = PasswordResetToken.objects.create(user=self.user, used=True)
        self.assertFalse(token.is_valid())

    def test_is_invalid_when_expired(self):
        token = PasswordResetToken.objects.create(user=self.user)
        token.created_at = timezone.now() - timedelta(hours=2)
        token.save(update_fields=['created_at'])
        self.assertFalse(token.is_valid())


class SignupSerializerTests(TestCase):
    def test_rejects_duplicate_email(self):
        create_user(email='dup@example.com')
        from users.serializers import SignupSerializer

        serializer = SignupSerializer(data={
            'name': 'Dup User',
            'email': 'dup@example.com',
            'password': 'secret12',
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn('email', serializer.errors)

    def test_create_user_with_email_as_username(self):
        from users.serializers import SignupSerializer

        serializer = SignupSerializer(data={
            'name': 'New User',
            'email': 'new@example.com',
            'phone': '9876543210',
            'password': 'secret12',
        })
        self.assertTrue(serializer.is_valid(), serializer.errors)
        user = serializer.save()
        self.assertEqual(user.username, 'new@example.com')
        self.assertEqual(user.first_name, 'New User')
        self.assertEqual(user.phone, '9876543210')


class UserSerializerTests(TestCase):
    def test_to_representation_camel_case(self):
        from users.serializers import UserSerializer

        user = create_user(email='ser@example.com', first_name='Ser User')
        data = UserSerializer(user).data
        self.assertEqual(data['name'], 'Ser User')
        self.assertEqual(data['email'], 'ser@example.com')
        self.assertIn('id', data)


class AuthViewTests(APITestCase):
    def test_signup_returns_token(self):
        response = self.client.post('/api/auth/signup', {
            'name': 'Signup User',
            'email': 'signup@example.com',
            'password': 'secret12',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('token', response.data)
        self.assertEqual(response.data['user']['email'], 'signup@example.com')

    def test_signup_rejects_duplicate(self):
        create_user(email='exists@example.com')
        response = self.client.post('/api/auth/signup', {
            'name': 'Exists',
            'email': 'exists@example.com',
            'password': 'secret12',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_with_email(self):
        create_user(email='login@example.com', password='secret12')
        response = self.client.post('/api/auth/login', {
            'email': 'login@example.com',
            'password': 'secret12',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)

    def test_login_invalid_credentials(self):
        create_user(email='bad@example.com', password='secret12')
        response = self.client.post('/api/auth/login', {
            'email': 'bad@example.com',
            'password': 'wrongpass',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_requires_auth(self):
        response = self.client.get('/api/auth/me')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_returns_user(self):
        user = create_user(email='me@example.com')
        self.client.force_authenticate(user=user)
        response = self.client.get('/api/auth/me')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['user']['email'], 'me@example.com')

    def test_logout_success(self):
        user = create_user()
        self.client.force_authenticate(user=user)
        response = self.client.post('/api/auth/logout')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])


class PasswordResetViewTests(APITestCase):
    def test_forgot_password_safe_response_unknown_email(self):
        response = self.client.post('/api/auth/forgot-password', {
            'email': 'unknown@example.com',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('message', response.data)

    def test_forgot_password_creates_token_and_sends_email(self):
        user = create_user(email='reset@example.com')
        response = self.client.post('/api/auth/forgot-password', {
            'email': 'reset@example.com',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(PasswordResetToken.objects.filter(user=user).count(), 1)
        self.assertEqual(len(mail.outbox), 1)

    def test_forgot_password_invalidates_old_tokens(self):
        user = create_user(email='old@example.com')
        PasswordResetToken.objects.create(user=user)
        self.client.post('/api/auth/forgot-password', {'email': 'old@example.com'}, format='json')
        self.assertEqual(PasswordResetToken.objects.filter(user=user, used=False).count(), 1)

    def test_reset_password_success(self):
        user = create_user(email='rp@example.com', password='oldpass12')
        token = PasswordResetToken.objects.create(user=user)
        response = self.client.post('/api/auth/reset-password', {
            'token': str(token.token),
            'password': 'newpass12',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertTrue(user.check_password('newpass12'))
        token.refresh_from_db()
        self.assertTrue(token.used)

    def test_reset_password_invalid_token(self):
        response = self.client.post('/api/auth/reset-password', {
            'token': 'not-a-uuid',
            'password': 'newpass12',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_reset_password_too_short(self):
        user = create_user()
        token = PasswordResetToken.objects.create(user=user)
        response = self.client.post('/api/auth/reset-password', {
            'token': str(token.token),
            'password': '123',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @patch('users.views.send_mail', side_effect=Exception('smtp down'))
    def test_forgot_password_still_returns_safe_response_on_mail_failure(self, _mock_send):
        create_user(email='fail@example.com')
        response = self.client.post('/api/auth/forgot-password', {
            'email': 'fail@example.com',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
