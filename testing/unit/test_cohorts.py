from django.test import TestCase
from cohorts.models import Cohort, PricingPlan
from cohorts.serializers import CohortSerializer, PricingPlanSerializer
from content.models import Instructor


class CohortSerializerTestCase(TestCase):
    def setUp(self):
        # Create a base cohort instance for testing serialization
        self.cohort = Cohort.objects.create(
            name="System Design Cohort",
            slug="system-design-cohort",
            description="Master scalable architectures.",
            long_description="Deep dive on microservices.",
            icon="server",
            color="from-blue-600-to-indigo-600",
            image="https://example.com/cover.png",
            hero_video_url="https://example.com/promo.mp4",
            duration="10 weeks",
            level="Intermediate",
            price=14999.00,
            original_price=24999.00,
            features=["Live classes", "Mock interviews"],
            curriculum=[{"week": 1, "topic": "Caching"}],
            why_different_video_url="https://youtube.com/embed/123",
            why_different_video_thumbnail="https://example.com/thumb.png",
            why_different_presenter_name="Manohar Paluri",
            why_different_presenter_title="VP of AI @ Meta",
            program_overview_video_url="https://youtube.com/embed/abc",
            program_overview_video_title="Walkthrough Video",
            program_overview_video_subtitle="Review syllabus",
            mentor_insights_headline="Top 1% Mindset",
            mentor_insights_subtitle="Insights from Meta VP",
            is_active=True
        )

        # Create active and inactive Instructors (Mentors) for relation serialization test
        self.active_mentor = Instructor.objects.create(
            name="John Doe",
            role="L6 Software Engineer at Google",
            bio="Google veteran and teacher.",
            image_url="https://example.com/john.png",
            achievement_badges=[{"icon": "Star", "text": "Google Tech Lead"}],
            experience_logos=[{"name": "Google", "url": "https://google.com"}],
            linkedin_url="https://linkedin.com/in/johndoe",
            is_active=True
        )

        self.inactive_mentor = Instructor.objects.create(
            name="Retired Jane",
            role="Ex-Staff Engineer",
            bio="Retired engineer.",
            image_url="https://example.com/jane.png",
            is_active=False
        )

    def test_cohort_serializer_base_representation(self):
        """Verifies the base keys are properly serialized to camelCase formats."""
        serializer = CohortSerializer(instance=self.cohort)
        data = serializer.data

        self.assertEqual(data["name"], "System Design Cohort")
        self.assertEqual(data["slug"], "system-design-cohort")
        self.assertEqual(data["heroVideoUrl"], "https://example.com/promo.mp4")
        self.assertEqual(data["price"], 14999.0)
        self.assertEqual(data["originalPrice"], 24999.0)
        self.assertEqual(data["features"], ["Live classes", "Mock interviews"])
        self.assertEqual(data["curriculum"], [{"week": 1, "topic": "Caching"}])

    def test_cohort_serializer_active_mentors_included(self):
        """Verifies only active instructors are serialized and maps fields correctly."""
        self.cohort.mentors.add(self.active_mentor)
        self.cohort.mentors.add(self.inactive_mentor)

        serializer = CohortSerializer(instance=self.cohort)
        data = serializer.data

        # Check mentors list exists in payload
        self.assertIn("mentors", data)
        # Should only contain 1 mentor (the active one)
        self.assertEqual(len(data["mentors"]), 1)

        serialized_mentor = data["mentors"][0]
        self.assertEqual(serialized_mentor["name"], "John Doe")
        self.assertEqual(serialized_mentor["role"], "L6 Software Engineer at Google")
        self.assertEqual(serialized_mentor["image"], "https://example.com/john.png")
        self.assertEqual(serialized_mentor["achievementBadges"], [{"icon": "Star", "text": "Google Tech Lead"}])
        self.assertEqual(serialized_mentor["experienceLogos"], [{"name": "Google", "url": "https://google.com"}])
        self.assertEqual(serialized_mentor["linkedinUrl"], "https://linkedin.com/in/johndoe")

    def test_cohort_serializer_why_different_section_mapping(self):
        """Verifies custom structure injection for the 'whyDifferent' presentation block."""
        # Setup whyDifferent section requires at least one why_different_cards to be present
        self.cohort.why_different_cards.create(
            icon_name="Zap",
            title="Fast pace",
            description="Accelerate your career.",
            is_active=True
        )

        serializer = CohortSerializer(instance=self.cohort)
        data = serializer.data

        self.assertIn("whyDifferentCards", data)
        self.assertIn("whyDifferent", data)
        self.assertEqual(data["whyDifferent"]["videoUrl"], "https://youtube.com/embed/123")
        self.assertEqual(data["whyDifferent"]["presenterName"], "Manohar Paluri")
        self.assertEqual(data["whyDifferent"]["presenterTitle"], "VP of AI @ Meta")


class PricingPlanSerializerTestCase(TestCase):
    def setUp(self):
        self.cohort = Cohort.objects.create(
            name="Sample Course",
            slug="sample-course",
            color="blue",
            image="https://example.com/img.png",
            duration="4 weeks",
            level="Beginner",
            price=999.00,
            original_price=1999.00
        )

    def test_pricing_plan_serializer_to_representation(self):
        """Verifies PricingPlan fields and optional variables format mapping."""
        plan = PricingPlan.objects.create(
            cohort=self.cohort,
            plan_id="upfront",
            name="Upfront Payment",
            badge="Best Offer",
            original_price=2000.00,
            price=1500.00,
            price_per_month=500.00,
            gst_rate=0.18,
            total=1770.00,
            description="Pay all at once",
            highlight=True,
            display_order=1
        )

        serializer = PricingPlanSerializer(instance=plan)
        data = serializer.data

        self.assertEqual(data["id"], "upfront")
        self.assertEqual(data["name"], "Upfront Payment")
        self.assertEqual(data["badge"], "Best Offer")
        self.assertEqual(data["gstRate"], 0.18)
        self.assertEqual(data["total"], 1770.0)
        self.assertEqual(data["originalPrice"], 2000.0)
        self.assertEqual(data["price"], 1500.0)
        self.assertEqual(data["pricePerMonth"], 500.0)
        self.assertEqual(data["highlight"], True)
