from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

from knowledge_base.models import KnowledgeBase, KnowledgeBaseArticle
from test_support.factories import create_cohort, create_enrollment, create_user


class KnowledgeBaseModelTests(TestCase):
    def test_str(self):
        cohort = create_cohort(name='KB Cohort')
        kb = KnowledgeBase.objects.create(cohort=cohort)
        self.assertIn('KB Cohort', str(kb))

    def test_article_str(self):
        cohort = create_cohort()
        kb = KnowledgeBase.objects.create(cohort=cohort)
        article = KnowledgeBaseArticle.objects.create(
            knowledge_base=kb,
            title='Getting Started',
            content='# Hello',
        )
        self.assertIn('Getting Started', str(article))


class KnowledgeBaseSerializerTests(TestCase):
    def test_only_published_articles_included(self):
        from knowledge_base.serializers import KnowledgeBaseSerializer

        cohort = create_cohort()
        kb = KnowledgeBase.objects.create(cohort=cohort)
        KnowledgeBaseArticle.objects.create(
            knowledge_base=kb, title='Published', content='x', is_published=True
        )
        KnowledgeBaseArticle.objects.create(
            knowledge_base=kb, title='Draft', content='x', is_published=False
        )
        data = KnowledgeBaseSerializer(kb).data
        titles = [a['title'] for a in data['articles']]
        self.assertIn('Published', titles)
        self.assertNotIn('Draft', titles)


class KnowledgeBaseViewTests(APITestCase):
    def setUp(self):
        self.cohort = create_cohort(slug='kb-cohort')
        self.kb = KnowledgeBase.objects.create(cohort=self.cohort, is_active=True)
        KnowledgeBaseArticle.objects.create(
            knowledge_base=self.kb,
            title='Article 1',
            content='Content',
        )
        self.user = create_user()
        create_enrollment(self.user, self.cohort)

    def test_requires_auth(self):
        response = self.client.get('/api/knowledge-base/kb-cohort')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_enrolled_user_can_access(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/knowledge-base/kb-cohort')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['knowledgeBase']['articles']), 1)

    def test_non_enrolled_forbidden(self):
        outsider = create_user(email='outsider@example.com')
        self.client.force_authenticate(user=outsider)
        response = self.client.get('/api/knowledge-base/kb-cohort')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_bypass_enrollment(self):
        staff = create_user(email='staff@example.com', is_staff=True)
        self.client.force_authenticate(user=staff)
        response = self.client.get('/api/knowledge-base/kb-cohort')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_404_when_no_knowledge_base(self):
        cohort_no_kb = create_cohort(slug='no-kb', name='No KB')
        create_enrollment(self.user, cohort_no_kb)
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/knowledge-base/no-kb')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_404_inactive_knowledge_base(self):
        self.kb.is_active = False
        self.kb.save()
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/knowledge-base/kb-cohort')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
