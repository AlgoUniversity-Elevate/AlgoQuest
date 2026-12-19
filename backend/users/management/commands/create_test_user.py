import os
from datetime import datetime, timezone
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model

User = get_user_model()

TEST_EMAIL = os.getenv("TEST_USER_EMAIL", "testuser@example.com")
TEST_PASSWORD = os.getenv("TEST_USER_PASSWORD", "TestPass123!")
TEST_NAME = "E2E Test User"
TEST_COHORT_SLUG = "system-design"
TEST_FIXED_DATE = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)

class Command(BaseCommand):
    help = "Seed test user + cohort data for e2e tests (idempotent — safe to run multiple times)"

    def add_arguments(self, parser):
        parser.add_argument(
            '--i-know-this-creates-a-staff-user', action='store_true', dest='force',
            help='Allow running with DEBUG=False. NEVER use this in production.',
        )

    def handle(self, *args, **options):
        if not settings.DEBUG and not options['force']:
            raise CommandError(
                'Refusing to create a staff test user with a known password when DEBUG is False.'
            )
        self._seed_user()
        self._seed_cohort_data()

    def _seed_user(self):
        user, created = User.objects.get_or_create(
            email=TEST_EMAIL,
            defaults={
                "username": TEST_EMAIL,
                "first_name": TEST_NAME,
                "is_active": True,
                "is_staff": True,  # staff flag bypasses single-device binding for e2e
            },
        )
        user.set_password(TEST_PASSWORD)
        user.is_active = True
        user.is_staff = True
        user.date_joined = TEST_FIXED_DATE
        user.save()
        verb = "Created" if created else "Updated"
        self.stdout.write(self.style.SUCCESS(f"{verb} test user: {TEST_EMAIL}"))

    def _seed_cohort_data(self):
        from cohorts.models import Cohort, PricingPlan
        from enrollments.models import Enrollment
        from curriculum.models import Module, Lesson, Video, MCQ

        cohort, created = Cohort.objects.get_or_create(
            slug=TEST_COHORT_SLUG,
            defaults={
                "name": "System Design Cohort",
                "description": "Seeded for e2e tests.",
                "color": "from-blue-500 to-purple-500",
                "image": "https://example.com/cohort.png",
                "duration": "10 weeks",
                "level": "Intermediate",
                "start_date": "2026-01-01",
                "price": 0,
                "original_price": 0,
            },
        )
        if created:
            self.stdout.write(f"  Created cohort '{cohort.name}' ({TEST_COHORT_SLUG})")

        # The cohort landing page assumes at least one pricing plan exists
        # (it indexes pricingPlans[0] directly) — without this the page
        # throws on render before it ever gets to show enrollment state.
        PricingPlan.objects.get_or_create(
            cohort=cohort,
            plan_id="e2e-test-plan",
            defaults={
                "name": "Test Plan",
                "total": 0,
                "description": "Seeded for e2e tests.",
                "display_order": 0,
            },
        )

        user = User.objects.get(email=TEST_EMAIL)

        # Enroll test user
        enrollment, _ = Enrollment.objects.get_or_create(
             user=user, cohort=cohort,
             defaults={"amount": 0, "status": "active"},
        )

        Enrollment.objects.filter(pk=enrollment.pk).update(
             enrolled_at=TEST_FIXED_DATE
        )
        self.stdout.write(f"  Enrolled {TEST_EMAIL} in '{cohort.name}'")

        # Create or get test module
        module, _ = Module.objects.get_or_create(
            cohort=cohort,
            title="[E2E] Test Module",
            defaults={"order": 999, "is_published": True},
        )
        if not module.is_published:
            module.is_published = True
            module.save()

        # Create video lesson
        video_lesson, _ = Lesson.objects.get_or_create(
            module=module,
            title="[E2E] Test Video Lesson",
            defaults={"order": 1, "lesson_type": "video", "is_published": True},
        )
        if not video_lesson.is_published:
            video_lesson.is_published = True
            video_lesson.save()

        video, _ = Video.objects.get_or_create(
             lesson=video_lesson,
             defaults={
                  "title": "[E2E] Test Video",
                  "video_url": "https://www.youtube.com/embed/dQw4w9WgXcQ",
                  "provider": "other",
            },
        )

        Video.objects.filter(pk=video.pk).update(
            created_at=TEST_FIXED_DATE,
            duration_seconds=60,
        )

        # Create MCQ lesson
        mcq_lesson, _ = Lesson.objects.get_or_create(
            module=module,
            title="[E2E] Test MCQ Lesson",
            defaults={"order": 2, "lesson_type": "mcq", "is_published": True},
        )
        if not mcq_lesson.is_published:
            mcq_lesson.is_published = True
            mcq_lesson.save()

        MCQ.objects.get_or_create(
            lesson=mcq_lesson,
            question="[E2E] Which of the following is a valid HTTP status code for success?",
            defaults={
                "options": ["200 OK", "404 Not Found", "500 Internal Server Error", "301 Moved Permanently"],
                "correct_answer": 0,
                "explanation": "200 OK is the standard success response.",
                "order": 1,
            },
        )

        video_lesson.refresh_from_db()
        mcq_lesson.refresh_from_db()
        video_lesson.update_estimated_duration()
        mcq_lesson.update_estimated_duration()

        self.stdout.write(self.style.SUCCESS(
            f"  Seeded: module + video lesson + MCQ lesson in '{cohort.name}'"
        ))
        self.stdout.write("")
        self.stdout.write(f"  Email:    {TEST_EMAIL}")
        self.stdout.write(f"  Password: {TEST_PASSWORD}")
        self.stdout.write(f"  Cohort:   {TEST_COHORT_SLUG}")
