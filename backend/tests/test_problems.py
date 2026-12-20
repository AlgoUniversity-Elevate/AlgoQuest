# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import time

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from cohorts.models import Cohort
from curriculum.models import Lesson, Module
from enrollments.models import Enrollment
from problems.judge import normalize_output
from problems.models import Problem, ProblemSheet, ProblemSheetItem, ProblemSolve, Submission, TestCase
from problems.plagiarism import compute_similarity
from progress.models import DailyActivity, UserStreak

User = get_user_model()


@override_settings(CODE_JUDGE_BACKEND='local', CODE_JUDGE_LOCAL_ENABLED=True, PLAGIARISM_CHECK_ENABLED=True)
class CodingProblemsAPITests(APITestCase):
    def setUp(self):
        self.cohort = Cohort.objects.create(
            name='DSA Cohort',
            slug='dsa-cohort',
            description='Algorithms cohort',
            color='from-blue-500 to-indigo-500',
            image='https://example.com/dsa.png',
            duration='8 weeks',
            level='Intermediate',
            start_date='2026-04-01',
            price=100,
            original_price=200,
            is_active=True,
        )
        self.module = Module.objects.create(
            cohort=self.cohort,
            title='Arrays & Hashing',
            order=1,
            is_published=True,
        )
        self.lesson = Lesson.objects.create(
            module=self.module,
            title='Hash Map Basics',
            order=1,
            lesson_type='video',
            is_published=True,
        )

        self.student = User.objects.create_user(
            username='student@example.com',
            email='student@example.com',
            password='TestPassword123!',
            first_name='Alice',
        )
        self.other_student = User.objects.create_user(
            username='other@example.com',
            email='other@example.com',
            password='TestPassword123!',
            first_name='Bob',
        )
        self.outsider = User.objects.create_user(
            username='outsider@example.com',
            email='outsider@example.com',
            password='TestPassword123!',
        )
        self.staff = User.objects.create_user(
            username='staff@example.com',
            email='staff@example.com',
            password='TestPassword123!',
            is_staff=True,
        )

        Enrollment.objects.create(user=self.student, cohort=self.cohort, amount=100, status='active')
        Enrollment.objects.create(user=self.other_student, cohort=self.cohort, amount=100, status='active')

        self.problem = Problem.objects.create(
            cohort=self.cohort,
            lesson=self.lesson,
            title='Double Number',
            slug='double-number',
            statement='Read integer `n` and print `2 * n`.',
            constraints='-1000 <= n <= 1000',
            editorial='Simply multiply `n` by 2 and print the result.',
            difficulty='easy',
            tags=['math', 'implementation'],
            time_limit_ms=1000,
            order=1,
            is_published=True,
        )
        TestCase.objects.create(
            problem=self.problem,
            input_data='5\n',
            expected_output='10',
            explanation='2 * 5 = 10',
            is_sample=True,
            order=1,
        )
        TestCase.objects.create(
            problem=self.problem,
            input_data='42\n',
            expected_output='84',
            is_sample=False,
            order=2,
        )

        self.hard_problem = Problem.objects.create(
            cohort=self.cohort,
            title='Hard Graph',
            slug='hard-graph',
            statement='Print ok.',
            difficulty='hard',
            tags=['graphs'],
            order=2,
            is_published=True,
        )
        TestCase.objects.create(
            problem=self.hard_problem,
            input_data='',
            expected_output='ok',
            is_sample=True,
            order=1,
        )

        self.draft_problem = Problem.objects.create(
            cohort=self.cohort,
            title='Unpublished Draft',
            slug='unpublished-draft',
            statement='Hidden from students.',
            difficulty='medium',
            is_published=False,
        )

        self.sheet = ProblemSheet.objects.create(
            cohort=self.cohort,
            lesson=self.lesson,
            title='Week 1 Sheet',
            slug='week-1-sheet',
            description='Warmup problems',
            is_published=True,
        )
        ProblemSheetItem.objects.create(sheet=self.sheet, problem=self.problem, order=1)

    def test_auth_and_enrollment_required(self):
        url = reverse('problems-list', args=[self.cohort.slug])
        self.assertEqual(self.client.get(url).status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.outsider)
        self.assertEqual(self.client.get(url).status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.student)
        res = self.client.get(url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        slugs = [p['slug'] for p in res.data['problems']]
        self.assertIn('double-number', slugs)
        self.assertNotIn('unpublished-draft', slugs)

    def test_filters_and_sheets(self):
        self.client.force_authenticate(user=self.student)
        url = reverse('problems-list', args=[self.cohort.slug])

        res_diff = self.client.get(url, {'difficulty': 'hard'})
        self.assertEqual([p['slug'] for p in res_diff.data['problems']], ['hard-graph'])

        res_tag = self.client.get(url, {'tag': 'math'})
        self.assertEqual([p['slug'] for p in res_tag.data['problems']], ['double-number'])

        res_sheet = self.client.get(url, {'sheet': 'week-1-sheet'})
        self.assertEqual([p['slug'] for p in res_sheet.data['problems']], ['double-number'])

        res_sheets = self.client.get(reverse('problems-sheets', args=[self.cohort.slug]))
        self.assertEqual(res_sheets.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_sheets.data['sheets']), 1)
        self.assertEqual(res_sheets.data['sheets'][0]['problemCount'], 1)

    def test_detail_redacts_hidden_tests_and_locks_editorial(self):
        self.client.force_authenticate(user=self.student)
        url = reverse('problems-detail', args=[self.cohort.slug, self.problem.slug])
        res = self.client.get(url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        p = res.data['problem']
        self.assertEqual(len(p['sampleTests']), 1)
        self.assertEqual(p['hiddenTestCount'], 1)
        self.assertNotIn('42\n', str(p['sampleTests']))
        self.assertNotIn('84', str(p['sampleTests']))
        self.assertIsNone(p['editorial'])
        self.assertTrue(p['editorialLocked'])

        # Staff can see editorial before solving
        self.client.force_authenticate(user=self.staff)
        res_staff = self.client.get(url)
        self.assertIsNotNone(res_staff.data['problem']['editorial'])
        self.assertFalse(res_staff.data['problem']['editorialLocked'])

    def test_run_samples_does_not_persist_submission(self):
        self.client.force_authenticate(user=self.student)
        url = reverse('problems-run', args=[self.cohort.slug, self.problem.slug])
        res = self.client.post(url, {'language': 'python', 'code': 'n = int(input())\nprint(n * 2)\n'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['verdict'], 'AC')
        self.assertEqual(res.data['totalTests'], 1)
        self.assertEqual(Submission.objects.count(), 0)
        self.assertEqual(ProblemSolve.objects.count(), 0)

    def test_submit_verdicts_and_sla(self):
        self.client.force_authenticate(user=self.student)
        url = reverse('problems-submit', args=[self.cohort.slug, self.problem.slug])

        # 1. Wrong Answer (hidden test fails without leaking hidden I/O)
        t0 = time.monotonic()
        res_wa = self.client.post(
            url,
            {'language': 'python', 'code': 'input()\nprint(10)\n'},
            format='json',
        )
        self.assertLess(time.monotonic() - t0, 10.0)
        self.assertEqual(res_wa.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res_wa.data['submission']['verdict'], 'WA')
        self.assertEqual(res_wa.data['submission']['passedTests'], 1)
        self.assertEqual(res_wa.data['submission']['totalTests'], 2)
        hidden_res = res_wa.data['submission']['testResults'][1]
        self.assertFalse(hidden_res['isSample'])
        self.assertNotIn('input', hidden_res)
        self.assertNotIn('expectedOutput', hidden_res)
        self.assertNotIn('actualOutput', hidden_res)

        # 2. Compilation / Syntax Error
        res_ce = self.client.post(url, {'language': 'python', 'code': 'def broken(:\n    pass\n'}, format='json')
        self.assertEqual(res_ce.data['submission']['verdict'], 'CE')

        # 3. Runtime Error
        res_re = self.client.post(url, {'language': 'python', 'code': 'raise ValueError("boom")\n'}, format='json')
        self.assertEqual(res_re.data['submission']['verdict'], 'RE')

        # 4. Time Limit Exceeded
        self.problem.time_limit_ms = 300
        self.problem.save(update_fields=['time_limit_ms'])
        res_tle = self.client.post(
            url,
            {'language': 'python', 'code': 'while True:\n    pass\n'},
            format='json',
        )
        self.assertEqual(res_tle.data['submission']['verdict'], 'TLE')

        # 5. Accepted (unlocks editorial, records solve, updates streak & leaderboard)
        self.problem.time_limit_ms = 1000
        self.problem.save(update_fields=['time_limit_ms'])
        t1 = time.monotonic()
        ac_code = 'import sys\nn = int(sys.stdin.read().strip())\nprint(n * 2)\n'
        res_ac = self.client.post(url, {'language': 'python', 'code': ac_code}, format='json')
        self.assertLess(time.monotonic() - t1, 10.0)
        self.assertEqual(res_ac.data['submission']['verdict'], 'AC')
        self.assertTrue(res_ac.data['submission']['firstSolve'])
        self.assertEqual(res_ac.data['submission']['pointsAwarded'], 15)
        self.assertTrue(res_ac.data['submission']['editorialUnlocked'])
        self.assertNotIn('plagiarismStatus', res_ac.data['submission'])

        # DailyActivity & UserStreak created
        self.assertTrue(DailyActivity.objects.filter(user=self.student).exists())
        self.assertEqual(UserStreak.objects.get(user=self.student).current_streak, 1)

        # Re-submit AC does not double-award points
        res_ac2 = self.client.post(url, {'language': 'python', 'code': ac_code}, format='json')
        self.assertEqual(res_ac2.data['submission']['verdict'], 'AC')
        self.assertFalse(res_ac2.data['submission']['firstSolve'])
        self.assertEqual(res_ac2.data['submission']['pointsAwarded'], 0)
        self.assertEqual(ProblemSolve.objects.filter(user=self.student, problem=self.problem).count(), 1)

        # Editorial is now unlocked on detail endpoint
        detail = self.client.get(reverse('problems-detail', args=[self.cohort.slug, self.problem.slug]))
        self.assertIsNotNone(detail.data['problem']['editorial'])
        self.assertFalse(detail.data['problem']['editorialLocked'])

        # Leaderboard reflects coding problem points
        lb = self.client.get(reverse('cohort-leaderboard', args=[self.cohort.slug]))
        self.assertEqual(lb.status_code, status.HTTP_200_OK)
        alice = next(e for e in lb.data['podium'] if e['userId'] == self.student.id)
        self.assertEqual(alice['problemsSolved'], 1)
        self.assertEqual(alice['problemPoints'], 15)
        self.assertGreaterEqual(alice['score'], 15)

        # Submission history returns student's own submissions
        hist = self.client.get(reverse('problems-submissions', args=[self.cohort.slug, self.problem.slug]))
        self.assertEqual(hist.status_code, status.HTTP_200_OK)
        self.assertEqual(len(hist.data['submissions']), 6)

    def test_plagiarism_hook_and_privacy(self):
        code = (
            'import sys\n'
            'def read_value():\n'
            '    raw = sys.stdin.read().strip()\n'
            '    return int(raw)\n'
            'def compute_double(value):\n'
            '    result = value * 2\n'
            '    return result\n'
            'print(compute_double(read_value()))\n'
        )
        url = reverse('problems-submit', args=[self.cohort.slug, self.problem.slug])

        self.client.force_authenticate(user=self.student)
        self.client.post(url, {'language': 'python', 'code': code}, format='json')

        # Second student submits identical logic with different comments
        copied_code = '# copied comment\n' + code
        self.client.force_authenticate(user=self.other_student)
        res = self.client.post(url, {'language': 'python', 'code': copied_code}, format='json')
        sub_id = res.data['submission']['id']
        self.assertNotIn('plagiarismStatus', res.data['submission'])

        sub = Submission.objects.get(pk=sub_id)
        self.assertEqual(sub.plagiarism_status, Submission.PLAGIARISM_FLAGGED)
        self.assertGreaterEqual(sub.plagiarism_score, 0.90)

        # First student cannot view second student's submission
        self.client.force_authenticate(user=self.student)
        detail_url = reverse('problems-submission-detail', args=[sub_id])
        self.assertEqual(self.client.get(detail_url).status_code, status.HTTP_404_NOT_FOUND)

        # Staff can inspect plagiarism metadata
        self.client.force_authenticate(user=self.staff)
        staff_res = self.client.get(detail_url)
        self.assertEqual(staff_res.status_code, status.HTTP_200_OK)
        self.assertEqual(staff_res.data['submission']['plagiarismStatus'], 'flagged')

    def test_helpers(self):
        self.assertEqual(normalize_output('hello  \r\nworld\n\n'), 'hello\nworld')
        self.assertGreater(
            compute_similarity('x = 1\n# a\nprint(x)', 'x = 1\n# b\nprint(x)', 'python'),
            0.99,
        )

    def test_unsupported_language_rejected_in_local_mode(self):
        self.client.force_authenticate(user=self.student)
        url = reverse('problems-submit', args=[self.cohort.slug, self.problem.slug])
        res = self.client.post(url, {'language': 'cpp', 'code': 'int main(){}'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.data.get('code'), 'judge_unavailable')

    def test_seed_problems_command_is_idempotent(self):
        from django.core.management import call_command

        call_command('seed_problems', cohort=self.cohort.slug)
        first_count = Problem.objects.filter(cohort=self.cohort).count()
        call_command('seed_problems', cohort=self.cohort.slug)
        second_count = Problem.objects.filter(cohort=self.cohort).count()
        self.assertEqual(first_count, second_count)
        self.assertGreaterEqual(first_count, 5)
