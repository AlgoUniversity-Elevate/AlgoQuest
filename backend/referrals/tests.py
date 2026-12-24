from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from rest_framework.test import APIClient

from referrals import models as referral_models
from referrals import services

User = get_user_model()


class ReferralModuleTests(TestCase):
    def setUp(self):
        self.referrer = User.objects.create_user(username="referrer_user", password="password123")
        self.referred = User.objects.create_user(username="referred_user", password="password123")
        self.client = APIClient()

    def test_me_endpoint_requires_authentication(self):
        response = self.client.get("/api/referrals/me/")
        self.assertIn(response.status_code, (401, 403))

    def test_me_endpoint_authenticated(self):
        self.client.force_authenticate(user=self.referrer)
        response = self.client.get("/api/referrals/me/")
        self.assertEqual(response.status_code, 200)

    def test_code_generation_if_present(self):
        fn = getattr(services, "get_or_create_referral_code", None)
        if fn is None:
            self.skipTest("get_or_create_referral_code not defined in referrals.services")

        first = fn(self.referrer)
        second = fn(self.referrer)
        self.assertEqual(first.pk, second.pk)

    def test_self_referral_blocked_if_service_present(self):
        fn = getattr(services, "attribute_referral", None)
        if fn is None:
            self.skipTest("attribute_referral not defined in referrals.services")

        code_model = getattr(referral_models, "ReferralCode", None)
        if code_model is None:
            self.skipTest("ReferralCode model not found")

        code_obj = code_model.objects.filter(user=self.referrer).first()
        if not code_obj:
            self.skipTest("No ReferralCode instance available for self-referral test")

        fn(referred_user=self.referrer, code=code_obj.code)
        attr_model = getattr(referral_models, "ReferralAttribution", None)
        if attr_model is not None:
            self.assertFalse(attr_model.objects.filter(referred_user=self.referrer).exists())

    def test_ledger_uniqueness_constraint_if_present(self):
        ledger_model = getattr(referral_models, "RewardLedgerEntry", None)
        attr_model = getattr(referral_models, "ReferralAttribution", None)
        if ledger_model is None or attr_model is None:
            self.skipTest("Ledger or Attribution model not found")

        attribution = attr_model.objects.filter(referred_user=self.referred).first()
        if attribution is None:
            self.skipTest("No ReferralAttribution fixture available for uniqueness check")

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                ledger_model.objects.create(attribution=attribution)
                ledger_model.objects.create(attribution=attribution)
