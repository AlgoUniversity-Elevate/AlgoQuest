from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

User = get_user_model()

TEST_EMAIL = "testuser@algoelevate.ai"
TEST_PASSWORD = "TestPass123!"
TEST_NAME = "E2E Test User"
TEST_COHORT_SLUG = "system-design"


class Command(BaseCommand):
    help = "Seed test user + cohort data for e2e tests (idempotent — safe to run multiple times)"

    def handle(self, *args, **options):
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
        user.save()
        verb = "Created" if created else "Updated"
        self.stdout.write(self.style.SUCCESS(f"{verb} test user: {TEST_EMAIL}"))

    def _seed_cohort_data(self):
        from cohorts.models import Cohort
        from enrollments.models import Enrollment
        from curriculum.models import Module, Lesson, Video, MCQ

        try:
            cohort = Cohort.objects.get(slug=TEST_COHORT_SLUG)
        except Cohort.DoesNotExist:
            self.stdout.write(self.style.WARNING(
                f"Cohort '{TEST_COHORT_SLUG}' not found — skipping curriculum seed"
            ))
            return

        user = User.objects.get(email=TEST_EMAIL)

        # Enroll test user
        Enrollment.objects.get_or_create(
            user=user, cohort=cohort,
            defaults={"amount": 0, "status": "active", "payment_id": "e2e_pay", "order_id": "e2e_order"},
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

        Video.objects.get_or_create(
            lesson=video_lesson,
            defaults={
                "title": "[E2E] Test Video",
                "video_url": "https://www.youtube.com/embed/dQw4w9WgXcQ",
                "provider": "other",
            },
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

        self.stdout.write(self.style.SUCCESS(
            f"  Seeded: module + video lesson + MCQ lesson in '{cohort.name}'"
        ))
        self.stdout.write("")
        self.stdout.write(f"  Email:    {TEST_EMAIL}")
        self.stdout.write(f"  Password: {TEST_PASSWORD}")
        self.stdout.write(f"  Cohort:   {TEST_COHORT_SLUG}")
