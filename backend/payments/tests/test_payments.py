import hashlib
import hmac
from unittest.mock import MagicMock, patch

from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from test_support.factories import create_user


class VerifyPaymentTests(APITestCase):
    @override_settings(RAZORPAY_KEY_SECRET='test_secret_key')
    def test_valid_signature(self):
        order_id = 'order_abc123'
        payment_id = 'pay_xyz789'
        body = f'{order_id}|{payment_id}'
        signature = hmac.new(
            b'test_secret_key',
            body.encode(),
            hashlib.sha256,
        ).hexdigest()

        response = self.client.post('/api/payment/verify', {
            'razorpay_order_id': order_id,
            'razorpay_payment_id': payment_id,
            'razorpay_signature': signature,
            'applicationId': 'app-1',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])

    @override_settings(RAZORPAY_KEY_SECRET='test_secret_key')
    def test_invalid_signature(self):
        response = self.client.post('/api/payment/verify', {
            'razorpay_order_id': 'order_abc',
            'razorpay_payment_id': 'pay_xyz',
            'razorpay_signature': 'bad_signature',
            'applicationId': 'app-1',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])

    def test_missing_fields(self):
        response = self.client.post('/api/payment/verify', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class CreateOrderTests(APITestCase):
    @patch('payments.views.razorpay_client', None)
    def test_returns_503_when_razorpay_not_configured(self):
        response = self.client.post('/api/order', {
            'cohortId': 'cohort-1',
            'paymentPlan': 'upfront',
            'amount': '9999.00',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

    @patch('payments.views.razorpay_client')
    def test_create_order_success(self, mock_client):
        mock_client.order.create.return_value = {
            'id': 'order_test123',
            'amount': 999900,
            'currency': 'INR',
        }
        user = create_user(email='pay@example.com', first_name='Payer')
        self.client.force_authenticate(user=user)

        response = self.client.post('/api/order', {
            'cohortId': 'cohort-1',
            'paymentPlan': 'upfront',
            'amount': '9999.00',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['orderId'], 'order_test123')
        mock_client.order.create.assert_called_once()
        call_args = mock_client.order.create.call_args[0][0]
        self.assertEqual(call_args['amount'], 999900)
        self.assertEqual(call_args['notes']['email'], 'pay@example.com')

    def test_create_order_validation_error(self):
        response = self.client.post('/api/order', {'amount': '100'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class PaymentSerializerTests(TestCase):
    def test_create_order_serializer_requires_fields(self):
        from payments.serializers import CreateOrderSerializer

        serializer = CreateOrderSerializer(data={})
        self.assertFalse(serializer.is_valid())
        self.assertIn('cohortId', serializer.errors)
        self.assertIn('paymentPlan', serializer.errors)
        self.assertIn('amount', serializer.errors)

    def test_verify_payment_serializer_requires_fields(self):
        from payments.serializers import VerifyPaymentSerializer

        serializer = VerifyPaymentSerializer(data={})
        self.assertFalse(serializer.is_valid())
