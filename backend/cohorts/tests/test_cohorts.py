from decimal import Decimal

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

from cohorts.serializers import CohortSerializer, PricingPlanSerializer
from test_support.factories import create_cohort, create_pricing_plan


class CohortModelTests(TestCase):
    def test_str(self):
        cohort = create_cohort(name='SDE Cohort')
        self.assertEqual(str(cohort), 'SDE Cohort')

    def test_unique_slug(self):
        create_cohort(slug='unique-slug')
        with self.assertRaises(Exception):
            create_cohort(slug='unique-slug', name='Other')


class PricingPlanModelTests(TestCase):
    def test_unique_together_cohort_plan_id(self):
        cohort = create_cohort()
        create_pricing_plan(cohort, plan_id='monthly')
        with self.assertRaises(Exception):
            create_pricing_plan(cohort, plan_id='monthly', name='Duplicate')


class PricingPlanSerializerTests(TestCase):
    def test_omits_null_optional_prices(self):
        cohort = create_cohort()
        plan = create_pricing_plan(
            cohort,
            original_price=None,
            price=None,
            price_per_month=None,
        )
        data = PricingPlanSerializer(plan).data
        self.assertNotIn('originalPrice', data)
        self.assertNotIn('price', data)
        self.assertNotIn('pricePerMonth', data)

    def test_includes_set_prices(self):
        cohort = create_cohort()
        plan = create_pricing_plan(
            cohort,
            price=Decimal('5000.00'),
            original_price=Decimal('8000.00'),
        )
        data = PricingPlanSerializer(plan).data
        self.assertEqual(data['price'], 5000.0)
        self.assertEqual(data['originalPrice'], 8000.0)


class CohortViewTests(APITestCase):
    def setUp(self):
        self.active = create_cohort(slug='active-cohort', is_active=True)
        self.inactive = create_cohort(slug='inactive-cohort', name='Inactive', is_active=False)
        create_pricing_plan(self.active)

    def test_list_returns_only_active_cohorts(self):
        response = self.client.get('/api/cohorts')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        slugs = [c['slug'] for c in response.data['cohorts']]
        self.assertIn('active-cohort', slugs)
        self.assertNotIn('inactive-cohort', slugs)

    def test_detail_returns_cohort_and_pricing(self):
        response = self.client.get('/api/cohorts/active-cohort')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['cohort']['slug'], 'active-cohort')
        self.assertEqual(len(response.data['pricingPlans']), 1)

    def test_detail_404_for_inactive(self):
        response = self.client.get('/api/cohorts/inactive-cohort')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_detail_404_for_missing(self):
        response = self.client.get('/api/cohorts/does-not-exist')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class CohortSerializerTests(TestCase):
    def test_has_knowledge_base_false_when_absent(self):
        cohort = create_cohort()
        data = CohortSerializer(cohort).data
        self.assertFalse(data['hasKnowledgeBase'])
