"""Shared helpers for creating test data across apps."""
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone

from batches.models import Batch, BatchEnrollment
from cohorts.models import Cohort, PricingPlan
from curriculum.models import Lesson, Module, Notes, Video
from enrollments.models import Enrollment

User = get_user_model()


def create_user(email='test@example.com', password='password123', **kwargs):
    defaults = {
        'username': email,
        'email': email,
        'first_name': 'Test',
        'password': password,
    }
    defaults.update(kwargs)
    password = defaults.pop('password')
    return User.objects.create_user(password=password, **defaults)


def create_cohort(**kwargs):
    defaults = {
        'name': 'Test Cohort',
        'slug': 'test-cohort',
        'description': 'A test cohort',
        'color': 'from-blue-500 to-purple-500',
        'image': 'https://example.com/image.jpg',
        'duration': '12 weeks',
        'level': 'Beginner',
        'start_date': 'Jan 2026',
        'price': Decimal('9999.00'),
        'original_price': Decimal('14999.00'),
        'is_active': True,
    }
    defaults.update(kwargs)
    return Cohort.objects.create(**defaults)


def create_pricing_plan(cohort, **kwargs):
    defaults = {
        'plan_id': 'upfront',
        'name': 'Upfront',
        'total': Decimal('9999.00'),
        'description': 'Pay upfront',
        'display_order': 0,
    }
    defaults.update(kwargs)
    return PricingPlan.objects.create(cohort=cohort, **defaults)


def create_enrollment(user, cohort, **kwargs):
    defaults = {
        'amount': Decimal('9999.00'),
        'status': 'active',
    }
    defaults.update(kwargs)
    return Enrollment.objects.create(user=user, cohort=cohort, **defaults)


def create_batch(cohort, **kwargs):
    defaults = {
        'name': 'Batch A',
        'start_date': date.today(),
    }
    defaults.update(kwargs)
    return Batch.objects.create(cohort=cohort, **defaults)


def create_batch_enrollment(user, batch, **kwargs):
    return BatchEnrollment.objects.create(user=user, batch=batch, **kwargs)


def create_module(cohort, **kwargs):
    defaults = {
        'title': 'Module 1',
        'order': 1,
        'is_published': True,
    }
    defaults.update(kwargs)
    return Module.objects.create(cohort=cohort, **defaults)


def create_lesson(module, **kwargs):
    defaults = {
        'title': 'Lesson 1',
        'order': 1,
        'is_published': True,
        'is_free_preview': False,
    }
    defaults.update(kwargs)
    return Lesson.objects.create(module=module, **defaults)


def create_video(lesson, **kwargs):
    defaults = {
        'title': 'Intro Video',
        'video_url': 'https://example.com/video.mp4',
        'duration_seconds': 312,
    }
    defaults.update(kwargs)
    return Video.objects.create(lesson=lesson, **defaults)


def create_notes(lesson, **kwargs):
    defaults = {
        'title': 'Lesson Notes',
        'file_url': 'https://example.com/notes.pdf',
        'file_size_bytes': 2048,
    }
    defaults.update(kwargs)
    return Notes.objects.create(lesson=lesson, **defaults)
