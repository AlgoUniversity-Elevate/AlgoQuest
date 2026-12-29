from decimal import Decimal
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase

from cohorts.models import Cohort
from curriculum.models import Lesson, Module
from progress.models import LessonProgress, MCQAttempt

User = get_user_model()


class InstructorAnalyticsTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username='admin', email='admin@example.com', password='pw'
        )
        self.student = User.objects.create_user(
            username='student', email='student@example.com', password='pw'
        )
        self.student2 = User.objects.create_user(
            username='student2', email='student2@example.com', password='pw'
        )
        self.cohort = Cohort.objects.create(
            name='Test Cohort',
            slug='test-cohort',
            description='Desc',
            color='from-blue-500 to-cyan-500',
            image='https://example.com/img.png',
            duration='8 weeks',
            level='Beginner',
            start_date='Jan 2027',
            price=Decimal('100.00'),
            original_price=Decimal('200.00'),
        )
        self.module = Module.objects.create(cohort=self.cohort, title='Module 1', order=1)
        self.lessons = [
            Lesson.objects.create(module=self.module, title=f'Lesson {i}', order=i)
            for i in range(1, 7)
        ]

        # Lesson 1..5 have 100% drop-off (1 started, 0 completed); Lesson 6 has 0% drop-off
        for lesson in self.lessons[:5]:
            LessonProgress.objects.create(user=self.student, lesson=lesson, completed=False)
        LessonProgress.objects.create(user=self.student, lesson=self.lessons[5], completed=True)

        # MCQ miss rate for Lesson 1: 3/4 correct -> 25.0% miss rate
        MCQAttempt.objects.create(user=self.student, lesson=self.lessons[0], score=3, total=4)

    def test_requires_admin(self):
        url = reverse('admin-cohort-analytics', kwargs={'cohort_slug': self.cohort.slug})
        self.client.force_authenticate(user=self.student)
        res = self.client.get(url)
        self.assertEqual(res.status_code, 403)

    def test_top_dropoff_and_mcq_miss_rate(self):
        url = reverse('admin-cohort-analytics', kwargs={'cohort_slug': self.cohort.slug})
        self.client.force_authenticate(user=self.admin)
        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(len(data['top_dropoff_lessons']), 5)
        self.assertEqual(data['top_dropoff_lessons'][0]['drop_off_rate'], 100.0)
        self.assertEqual(data['mcq_difficulty'][0]['lesson_id'], self.lessons[0].id)
        self.assertEqual(data['mcq_difficulty'][0]['miss_rate'], 25.0)

    def test_export_csv(self):
        url = reverse('admin-cohort-analytics-export', kwargs={'cohort_slug': self.cohort.slug})
        self.client.force_authenticate(user=self.admin)
        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)
        self.assertIn('text/csv', res['Content-Type'])
        body = res.content.decode('utf-8')
        self.assertIn('Lesson 1', body)
        self.assertIn('25.0', body)
