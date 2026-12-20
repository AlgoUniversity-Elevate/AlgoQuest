# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib.auth import get_user_model
from django.test import TestCase

from curriculum.models import Lesson, Module
from progress import views
from progress.models import LessonProgress, MCQAttempt, UserStreak


class LeaderboardParityTest(TestCase):
    def test_matches_legacy(self):
        cohort = views.Cohort.objects.create(
            name='C', slug='c', description='d', color='c',
            image='https://example.com/a.png', duration='1w',
            level='Beginner', start_date='now', price=0, original_price=0,
        )
        module = Module.objects.create(cohort=cohort, title='M')
        lessons = [
            Lesson.objects.create(module=module, title=f'L{i}', order=i)
            for i in range(3)
        ]
        users = [
            get_user_model().objects.create_user(
                username=f'u{i}', email=f'u{i}@example.com', password='x'
            )
            for i in range(4)
        ]
        for u in users:
            views.Enrollment.objects.create(user=u, cohort=cohort, status='active', amount=0)

        with self.captureOnCommitCallbacks(execute=True):
            for u in users[:2]:  # a tie
                LessonProgress.objects.create(user=u, lesson=lessons[0], completed=True)
            for score in (1, 3, 2):  # retakes
                MCQAttempt.objects.create(user=users[2], lesson=lessons[1], score=score, total=3)
            extra = LessonProgress.objects.create(user=users[2], lesson=lessons[2], completed=True)
        with self.captureOnCommitCallbacks(execute=True):
            extra.delete()
        UserStreak.objects.create(user=users[1], current_streak=2, total_active_days=5)

        for viewer in users:
            self.assertEqual(
                views._compute_leaderboard_for_cohort(cohort, viewer),
                views._compute_leaderboard_legacy(cohort, viewer),
            )
