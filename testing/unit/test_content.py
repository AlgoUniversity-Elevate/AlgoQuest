from django.test import TestCase
from django.utils import timezone

from content.models import (
    LandingPageConfig,
    CompanyLogo,
    Instructor,
    Testimonial,
    SalaryReveal,
    Bonus,
    FAQ,
    Transformation
)
from content.serializers import (
    CompanyLogoSerializer,
    InstructorSerializer,
    TestimonialSerializer,
    SalaryRevealSerializer,
    BonusSerializer,
    FAQSerializer,
    TransformationSerializer
)

class LandingPageConfigTestCase(TestCase):
    def test_get_active_config(self):
        """Verifies get_active returns the correct configuration flagged as is_active."""
        # Create an inactive config
        config_inactive = LandingPageConfig.objects.create(
            hero_headline="Old headline",
            hero_subheadline="Old sub",
            hero_cta_text="Old btn",
            hero_cta_href="/old",
            enrollment_deadline=timezone.now(),
            cohort_start_date="June",
            is_active=False
        )

        # Create an active config
        config_active = LandingPageConfig.objects.create(
            hero_headline="New Headline!",
            hero_subheadline="New Sub",
            hero_cta_text="Enroll Now",
            hero_cta_href="/enroll",
            enrollment_deadline=timezone.now(),
            cohort_start_date="July",
            is_active=True
        )

        # Assert active one is retrieved
        active = LandingPageConfig.get_active()
        self.assertEqual(active.id, config_active.id)
        self.assertEqual(active.hero_headline, "New Headline!")


class ContentSerializersTestCase(TestCase):
    def test_company_logo_serializer_representation(self):
        """Verifies company logo mappings are structured correctly."""
        logo = CompanyLogo.objects.create(
            name="Google",
            logo_url="https://example.com/google.png",
            website_url="https://google.com"
        )
        serializer = CompanyLogoSerializer(instance=logo)
        self.assertEqual(serializer.data, {
            "name": "Google",
            "logo": "https://example.com/google.png"
        })

    def test_instructor_serializer_representation(self):
        """Verifies instructor field representations maps camelCase structures."""
        instructor = Instructor.objects.create(
            name="Manohar Paluri",
            role="VP of AI at Meta",
            bio="Meta AI research lead.",
            image_url="https://example.com/manohar.png",
            achievement_badges=[{"text": "VP @ Meta"}],
            experience_logos=[{"name": "Meta"}],
            linkedin_url="https://linkedin.com/manohar"
        )
        serializer = InstructorSerializer(instance=instructor)
        data = serializer.data
        self.assertEqual(data["name"], "Manohar Paluri")
        self.assertEqual(data["achievementBadges"], [{"text": "VP @ Meta"}])
        self.assertEqual(data["experienceLogos"], [{"name": "Meta"}])
        self.assertEqual(data["linkedinUrl"], "https://linkedin.com/manohar")

    def test_testimonial_serializer_representation(self):
        """Verifies testimonial fields are camelCased correctly."""
        testimonial = Testimonial.objects.create(
            name="Aarav",
            role="SDE-2",
            company="Amazon",
            previous_role="Associate Dev",
            image_url="https://example.com/aarav.png",
            content="Great course!",
            rating=5,
            salary_before="12 LPA",
            salary_after="28 LPA",
            testimonial_type="text",
            is_featured=True,
            video_url="https://example.com/video.mp4",
            linkedin_url="https://linkedin.com/aarav"
        )
        serializer = TestimonialSerializer(instance=testimonial)
        data = serializer.data
        self.assertEqual(data["previousRole"], "Associate Dev")
        self.assertEqual(data["salaryBefore"], "12 LPA")
        self.assertEqual(data["salaryAfter"], "28 LPA")
        self.assertEqual(data["videoUrl"], "https://example.com/video.mp4")
        self.assertEqual(data["linkedinUrl"], "https://linkedin.com/aarav")
        self.assertEqual(data["featured"], True)

    def test_salary_reveal_serializer_representation(self):
        """Verifies salary increase metrics formats are output properly."""
        reveal = SalaryReveal.objects.create(
            name="Kabir",
            image_url="https://example.com/kabir.png",
            previous_company="TCS",
            current_company="Microsoft",
            salary_before="6 LPA",
            salary_after="24 LPA",
            percent_increase=300.0,
            timeline="6 months"
        )
        serializer = SalaryRevealSerializer(instance=reveal)
        data = serializer.data
        self.assertEqual(data["previousCompany"], "TCS")
        self.assertEqual(data["currentCompany"], "Microsoft")
        self.assertEqual(data["percentIncrease"], 300.0)

    def test_bonus_serializer_representation(self):
        """Verifies bonus assets keys format mapping."""
        bonus = Bonus.objects.create(
            title="System Design Book",
            description="Guide to Scalability.",
            value=2500,
            features=["PDF Format", "Interactive"],
            icon_name="BookOpen"
        )
        serializer = BonusSerializer(instance=bonus)
        data = serializer.data
        self.assertEqual(data["iconName"], "BookOpen")
        self.assertEqual(data["features"], ["PDF Format", "Interactive"])

    def test_faq_serializer_representation(self):
        """Verifies FAQ properties serialization mapping."""
        faq = FAQ.objects.create(
            question="Is there refund support?",
            answer="Yes, within 7 days.",
            category="payments"
        )
        serializer = FAQSerializer(instance=faq)
        self.assertEqual(serializer.data, {
            "question": "Is there refund support?",
            "answer": "Yes, within 7 days.",
            "category": "payments"
        })

    def test_transformation_serializer_representation(self):
        """Verifies career transition transformations are serialized correctly."""
        transformation = Transformation.objects.create(
            before="L1 Engineer",
            after="L3 Engineer"
        )
        serializer = TransformationSerializer(instance=transformation)
        self.assertEqual(serializer.data, {
            "before": "L1 Engineer",
            "after": "L3 Engineer"
        })
