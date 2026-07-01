from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.exceptions import ValidationError

from cohorts.models import Cohort
from showcase.models import ProjectSubmission, ProjectFeedback
from showcase.serializers import ProjectFeedbackSerializer, ProjectSubmitSerializer

User = get_user_model()

class ProjectFeedbackSerializerTestCase(TestCase):
    def setUp(self):
        # Create a student user with full name
        self.student = User.objects.create_user(
            username="student@example.com",
            email="student@example.com",
            first_name="Jane",
            last_name="Doe",
            password="pass"
        )
        # Create a staff user without full name
        self.staff = User.objects.create_user(
            username="staff@example.com",
            email="staff@example.com",
            password="pass",
            is_staff=True
        )

        self.cohort = Cohort.objects.create(
            name="Showcase Cohort",
            slug="showcase-cohort",
            color="purple",
            image="https://example.com/cover.png",
            duration="4 weeks",
            level="Beginner",
            price=100.0,
            original_price=200.0
        )

        self.project = ProjectSubmission.objects.create(
            user=self.student,
            name="Jane Doe",
            github_id="janedoe",
            project_github_url="https://github.com/janedoe/project",
            tech_stack=["React"],
            project_title="Awesome App"
        )

    def test_author_name_formatting(self):
        """Verifies get_author_name falls back to email if name is empty."""
        # Feedback by student with name
        feedback_1 = ProjectFeedback.objects.create(project=self.project, author=self.student, content="Nice")
        serializer_1 = ProjectFeedbackSerializer(feedback_1)
        self.assertEqual(serializer_1.data["author_name"], "Jane Doe")

        # Feedback by staff without name
        feedback_2 = ProjectFeedback.objects.create(project=self.project, author=self.staff, content="Ok")
        serializer_2 = ProjectFeedbackSerializer(feedback_2)
        self.assertEqual(serializer_2.data["author_name"], "staff@example.com")

    def test_author_initials_calculation(self):
        """Verifies get_author_initials handles names vs email prefixes correctly."""
        # Full name "Jane Doe" -> "JD"
        feedback_1 = ProjectFeedback.objects.create(project=self.project, author=self.student, content="Nice")
        serializer_1 = ProjectFeedbackSerializer(feedback_1)
        self.assertEqual(serializer_1.data["author_initials"], "JD")

        # Email prefix fallback "staff@..." -> "ST"
        feedback_2 = ProjectFeedback.objects.create(project=self.project, author=self.staff, content="Ok")
        serializer_2 = ProjectFeedbackSerializer(feedback_2)
        self.assertEqual(serializer_2.data["author_initials"], "ST")

    def test_is_mentor_flag(self):
        """Verifies is_mentor is true if and only if author is staff."""
        feedback_1 = ProjectFeedback.objects.create(project=self.project, author=self.student, content="Nice")
        serializer_1 = ProjectFeedbackSerializer(feedback_1)
        self.assertFalse(serializer_1.data["is_mentor"])

        feedback_2 = ProjectFeedback.objects.create(project=self.project, author=self.staff, content="Ok")
        serializer_2 = ProjectFeedbackSerializer(feedback_2)
        self.assertTrue(serializer_2.data["is_mentor"])


class ProjectSubmitSerializerTestCase(TestCase):
    def test_validate_tech_stack_valid(self):
        """Verifies clean list of technology tags parses successfully."""
        data = {
            "name": "Jane",
            "github_id": "janedoe",
            "project_github_url": "https://github.com/janedoe/project",
            "project_title": "Project Title",
            "tech_stack": [" React  ", "Node.js  ", "   "]  # contains spaces and empty element
        }
        serializer = ProjectSubmitSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        # Should strip whitespace and filter out empty elements
        self.assertEqual(serializer.validated_data["tech_stack"], ["React", "Node.js"])

    def test_validate_tech_stack_invalid_types(self):
        """Verifies serializer rejects non-list structures for tech_stack."""
        data = {
            "name": "Jane",
            "github_id": "janedoe",
            "project_github_url": "https://github.com/janedoe/project",
            "project_title": "Project Title",
            "tech_stack": "React"  # String instead of list
        }
        serializer = ProjectSubmitSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("tech_stack", serializer.errors)

    def test_validate_tech_stack_empty_after_cleaning(self):
        """Verifies serializer requires at least one valid tech tag."""
        data = {
            "name": "Jane",
            "github_id": "janedoe",
            "project_github_url": "https://github.com/janedoe/project",
            "project_title": "Project Title",
            "tech_stack": ["   ", ""]  # Empty strings only
        }
        serializer = ProjectSubmitSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("tech_stack", serializer.errors)

    def test_validate_tech_stack_too_many_items(self):
        """Verifies validation error is raised if tech tags exceed 15 items."""
        data = {
            "name": "Jane",
            "github_id": "janedoe",
            "project_github_url": "https://github.com/janedoe/project",
            "project_title": "Project Title",
            "tech_stack": [f"tag_{i}" for i in range(16)]  # 16 tags
        }
        serializer = ProjectSubmitSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("tech_stack", serializer.errors)
