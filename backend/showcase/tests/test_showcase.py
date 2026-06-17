from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

from showcase.models import ProjectSubmission
from showcase.serializers import ProjectSubmitSerializer
from test_support.factories import create_cohort, create_user


class ProjectSubmitSerializerTests(TestCase):
    def test_tech_stack_must_be_list(self):
        serializer = ProjectSubmitSerializer(data={
            'name': 'Dev',
            'github_id': 'devuser',
            'project_github_url': 'https://github.com/dev/project',
            'tech_stack': 'React',
            'project_title': 'My App',
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn('tech_stack', serializer.errors)

    def test_tech_stack_requires_at_least_one(self):
        serializer = ProjectSubmitSerializer(data={
            'name': 'Dev',
            'github_id': 'devuser',
            'project_github_url': 'https://github.com/dev/project',
            'tech_stack': ['', '  '],
            'project_title': 'My App',
        })
        self.assertFalse(serializer.is_valid())

    def test_tech_stack_max_15(self):
        stack = [f'tech{i}' for i in range(16)]
        serializer = ProjectSubmitSerializer(data={
            'name': 'Dev',
            'github_id': 'devuser',
            'project_github_url': 'https://github.com/dev/project',
            'tech_stack': stack,
            'project_title': 'My App',
        })
        self.assertFalse(serializer.is_valid())

    def test_tech_stack_strips_and_cleans(self):
        serializer = ProjectSubmitSerializer(data={
            'name': 'Dev',
            'github_id': 'devuser',
            'project_github_url': 'https://github.com/dev/project',
            'tech_stack': [' React ', 'Node.js', ''],
            'project_title': 'My App',
        })
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data['tech_stack'], ['React', 'Node.js'])


class ShowcaseViewTests(APITestCase):
    def setUp(self):
        self.user = create_user()
        self.cohort = create_cohort()
        self.approved = ProjectSubmission.objects.create(
            user=self.user,
            name='Alice',
            github_id='alice',
            project_github_url='https://github.com/alice/app',
            tech_stack=['React'],
            project_title='Approved App',
            status=ProjectSubmission.STATUS_APPROVED,
            cohort=self.cohort,
        )
        ProjectSubmission.objects.create(
            user=self.user,
            name='Bob',
            github_id='bob',
            project_github_url='https://github.com/bob/app',
            tech_stack=['Vue'],
            project_title='Pending App',
            status=ProjectSubmission.STATUS_PENDING,
        )

    def test_wall_list_shows_only_approved(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/showcase/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        titles = [p['project_title'] for p in response.data['projects']]
        self.assertIn('Approved App', titles)
        self.assertNotIn('Pending App', titles)

    def test_wall_detail_404_for_pending(self):
        self.client.force_authenticate(user=self.user)
        pending = ProjectSubmission.objects.get(project_title='Pending App')
        response = self.client.get(f'/api/showcase/{pending.id}')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_wall_detail_for_approved(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get(f'/api/showcase/{self.approved.id}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_submit_requires_auth(self):
        response = self.client.post('/api/showcase/submit', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_submit_duplicate_github_url_blocked(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post('/api/showcase/submit', {
            'name': 'Alice',
            'github_id': 'alice',
            'project_github_url': 'https://github.com/alice/app',
            'tech_stack': ['Go'],
            'project_title': 'Duplicate',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
