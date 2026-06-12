from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from content.models import CompanyLogo, LandingPageConfig


class LandingPageConfigTests(TestCase):
    def test_get_active_returns_first_active(self):
        LandingPageConfig.objects.create(
            hero_headline='H1',
            hero_subheadline='H2',
            hero_cta_text='Join',
            hero_cta_href='/signup',
            enrollment_deadline=timezone.now() + timedelta(days=30),
            cohort_start_date='Jan 2026',
            is_active=False,
        )
        active = LandingPageConfig.objects.create(
            hero_headline='Active H1',
            hero_subheadline='Active H2',
            hero_cta_text='Join Now',
            hero_cta_href='/signup',
            enrollment_deadline=timezone.now() + timedelta(days=30),
            cohort_start_date='Feb 2026',
            is_active=True,
        )
        self.assertEqual(LandingPageConfig.get_active(), active)

    def test_get_active_returns_none_when_empty(self):
        self.assertIsNone(LandingPageConfig.get_active())


class LandingPageViewTests(APITestCase):
    def test_landing_page_returns_200(self):
        response = self.client.get('/api/content/landing')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('companies', response.data)

    def test_only_active_logos_returned(self):
        CompanyLogo.objects.create(
            name='Active Co',
            logo_url='https://example.com/logo.png',
            is_active=True,
        )
        CompanyLogo.objects.create(
            name='Inactive Co',
            logo_url='https://example.com/inactive.png',
            is_active=False,
        )
        response = self.client.get('/api/content/landing')
        names = [logo['name'] for logo in response.data['companies']]
        self.assertIn('Active Co', names)
        self.assertNotIn('Inactive Co', names)
