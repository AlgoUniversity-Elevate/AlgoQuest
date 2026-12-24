# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from cohorts.models import Cohort
from curriculum.models import Lesson, Module, VideoNote
from enrollments.models import Enrollment
from progress.models import LessonProgress, MCQAttempt
from progress.recommendations import get_ab_variant

User = get_user_model()


def _create_cohort(slug='adaptive-dsa'):
    return Cohort.objects.create(
        name='Adaptive DSA',
        slug=slug,
        description='DSA cohort',
        color='from-blue-500 to-indigo-500',
        image='https://example.com/dsa.png',
        duration='6 weeks',
        level='Intermediate',
        start_date='2026-04-01',
        price=500,
        original_price=1000,
        is_active=True,
    )


class AdaptiveRecommendationsTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='learner@example.com',
            email='learner@example.com',
            password='TestPassword123!',
        )
        self.cohort = _create_cohort()
        self.weak_module = Module.objects.create(
            cohort=self.cohort,
            title='Dynamic Programming',
            order=1,
            is_published=True,
        )
        self.strong_module = Module.objects.create(
            cohort=self.cohort,
            title='Arrays & Hashing',
            order=2,
            is_published=True,
        )
        self.dp_intro = Lesson.objects.create(
            module=self.weak_module,
            title='DP Memoization',
            order=1,
            lesson_type='mixed',
            is_published=True,
            estimated_duration_seconds=600,
        )
        self.dp_next = Lesson.objects.create(
            module=self.weak_module,
            title='DP Tabulation',
            order=2,
            lesson_type='video',
            is_published=True,
            estimated_duration_seconds=900,
        )
        self.arrays_intro = Lesson.objects.create(
            module=self.strong_module,
            title='Two Sum Patterns',
            order=1,
            lesson_type='video',
            is_published=True,
            estimated_duration_seconds=600,
        )

    def test_requires_authentication(self):
        url = reverse('learning-recommendations')
        res = self.client.get(url)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_empty_recommendations_when_not_enrolled(self):
        self.client.force_authenticate(user=self.user)
        url = reverse('learning-recommendations')
        res = self.client.get(url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn(res.data['variant'], ('treatment', 'control'))
        self.assertEqual(res.data['weakTopics'], [])
        self.assertEqual(res.data['revisionQueue'], [])
        self.assertEqual(res.data['nextLessons'], [])
        self.assertEqual(res.data['whatToDoToday'], [])

    def test_identifies_weak_topics_revision_queue_and_next_lessons(self):
        Enrollment.objects.create(user=self.user, cohort=self.cohort, status='active', amount=500)

        # Low quiz score + high time spent without completion + video note on dp_intro
        LessonProgress.objects.create(
            user=self.user,
            lesson=self.dp_intro,
            completed=False,
            time_spent_seconds=950,
        )
        MCQAttempt.objects.create(
            user=self.user,
            lesson=self.dp_intro,
            score=2,
            total=5,
        )
        VideoNote.objects.create(
            user=self.user,
            lesson=self.dp_intro,
            cohort=self.cohort,
            content='Revisit overlapping subproblems',
            timestamp=120.0,
        )

        # Strong lesson completed cleanly
        LessonProgress.objects.create(
            user=self.user,
            lesson=self.arrays_intro,
            completed=True,
            time_spent_seconds=600,
        )
        MCQAttempt.objects.create(
            user=self.user,
            lesson=self.arrays_intro,
            score=5,
            total=5,
        )

        self.client.force_authenticate(user=self.user)
        url = reverse('learning-recommendations')
        res = self.client.get(url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        # Weak topic should be Dynamic Programming
        weak_titles = [t['moduleTitle'] for t in res.data['weakTopics']]
        self.assertEqual(weak_titles, ['Dynamic Programming'])
        self.assertGreaterEqual(res.data['weakTopics'][0]['weaknessScore'], 20)

        # Revision queue should include dp_intro
        revision_ids = [r['lessonId'] for r in res.data['revisionQueue']]
        self.assertIn(self.dp_intro.id, revision_ids)
        self.assertNotIn(self.arrays_intro.id, revision_ids)

        # Next lessons should prioritize dp_next (in weak module) and exclude completed arrays_intro
        next_ids = [n['lessonId'] for n in res.data['nextLessons']]
        self.assertIn(self.dp_next.id, next_ids)
        self.assertNotIn(self.arrays_intro.id, next_ids)

        # What to do today combines revision + next lessons
        today_types = {item['type'] for item in res.data['whatToDoToday']}
        self.assertIn('revision', today_types)
        self.assertIn('next_lesson', today_types)

    def test_cohort_filter_and_forbidden_cohort(self):
        other_cohort = _create_cohort(slug='other-cohort')
        Enrollment.objects.create(user=self.user, cohort=self.cohort, status='active', amount=500)

        self.client.force_authenticate(user=self.user)
        url = reverse('learning-recommendations')

        res_ok = self.client.get(url, {'cohort': self.cohort.slug})
        self.assertEqual(res_ok.status_code, status.HTTP_200_OK)

        res_forbidden = self.client.get(url, {'cohort': other_cohort.slug})
        self.assertEqual(res_forbidden.status_code, status.HTTP_403_FORBIDDEN)

        res_missing = self.client.get(url, {'cohort': 'does-not-exist'})
        self.assertEqual(res_missing.status_code, status.HTTP_404_NOT_FOUND)

    def test_ab_variant_is_deterministic(self):
        v1 = get_ab_variant(self.user.id)
        v2 = get_ab_variant(self.user.id)
        self.assertEqual(v1, v2)
        self.assertIn(v1, ('treatment', 'control'))
