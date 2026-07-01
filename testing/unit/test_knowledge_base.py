from django.test import TestCase

from cohorts.models import Cohort
from knowledge_base.models import KnowledgeBase, KnowledgeBaseSection, KnowledgeBaseArticle
from knowledge_base.serializers import KnowledgeBaseSerializer, KnowledgeBaseSectionSerializer

class KnowledgeBaseSerializerTestCase(TestCase):
    def setUp(self):
        # Create a cohort for relationship mapping
        self.cohort = Cohort.objects.create(
            name="Cloud Engineering Cohort",
            slug="cloud-engineering",
            color="sky",
            image="https://example.com/cover.png",
            duration="6 weeks",
            level="Advanced",
            price=500.0,
            original_price=1000.0
        )
        
        # Create a Knowledge Base
        self.kb = KnowledgeBase.objects.create(
            cohort=self.cohort,
            title="Syllabus Docs",
            description="Official cloud documents."
        )

        # Create active and inactive sections
        self.active_section = KnowledgeBaseSection.objects.create(
            knowledge_base=self.kb,
            title="AWS Services",
            order=1,
            is_active=True
        )
        self.inactive_section = KnowledgeBaseSection.objects.create(
            knowledge_base=self.kb,
            title="Deprecated Docs",
            order=2,
            is_active=False
        )

        # Create published and unpublished articles
        self.published_article = KnowledgeBaseArticle.objects.create(
            section=self.active_section,
            title="EC2 Instancing",
            content="Markdown body text.",
            order=1,
            is_published=True
        )
        self.unpublished_article = KnowledgeBaseArticle.objects.create(
            section=self.active_section,
            title="Drafting Article",
            content="Draft content.",
            order=2,
            is_published=False
        )

    def test_knowledge_base_serializer_excludes_inactive_sections(self):
        """Verifies KnowledgeBaseSerializer includes only active sections."""
        serializer = KnowledgeBaseSerializer(instance=self.kb)
        data = serializer.data

        self.assertEqual(data["title"], "Syllabus Docs")
        self.assertEqual(data["description"], "Official cloud documents.")
        
        # Verify sections list has only 1 item (active_section)
        self.assertIn("sections", data)
        self.assertEqual(len(data["sections"]), 1)
        self.assertEqual(data["sections"][0]["title"], "AWS Services")

    def test_section_serializer_excludes_unpublished_articles(self):
        """Verifies KnowledgeBaseSectionSerializer filters out unpublished articles."""
        serializer = KnowledgeBaseSectionSerializer(instance=self.active_section)
        data = serializer.data

        self.assertEqual(data["title"], "AWS Services")
        
        # Verify articles list has only 1 item (published_article)
        self.assertIn("articles", data)
        self.assertEqual(len(data["articles"]), 1)
        self.assertEqual(data["articles"][0]["title"], "EC2 Instancing")
        self.assertEqual(data["articles"][0]["content"], "Markdown body text.")
