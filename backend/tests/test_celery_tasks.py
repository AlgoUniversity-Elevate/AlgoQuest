# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Tests for Celery configuration, retries, dead-letter logging, and tasks."""

import json
import smtplib
from datetime import date
from unittest.mock import MagicMock, patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core import mail
from django.core.cache import cache
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from ai_gateway.exceptions import AiGatewayError
from batches.models import Batch, BatchEnrollment, BulkEnrollmentJob, BulkEnrollmentRow
from batches.tasks import run_bulk_enrollment_import_task
from cohorts.models import Cohort
from config.celery import AlgoQuestTask, app as celery_app
from curriculum.models import Flashcard, GeneratedQuizQuestion, Lesson, Module, Video
from curriculum.tasks import (
    extract_video_duration_task,
    generate_flashcards_task,
    generate_quiz_task,
    set_ai_task_state,
    sync_lesson_duration_task,
)
from enrollments.models import Enrollment
from security.models import SecurityEvent
from security.tasks import send_security_alert_email_task
from users.models import PasswordResetToken
from users.tasks import (
    send_login_otp_email_task,
    send_password_reset_email_task,
    send_password_reset_otp_email_task,
)

User = get_user_model()


class CeleryConfigAndDeadLetterTests(TestCase):
    def test_celery_queues_and_routes_configured(self):
        self.assertEqual(celery_app.main, 'algoquest')
        routes = settings.CELERY_TASK_ROUTES
        self.assertEqual(routes['users.tasks.*']['queue'], 'emails')
        self.assertEqual(routes['security.tasks.*']['queue'], 'emails')
        self.assertEqual(routes['batches.tasks.*']['queue'], 'imports')
        self.assertEqual(routes['curriculum.tasks.extract_video_duration_task']['queue'], 'media')
        self.assertEqual(routes['curriculum.tasks.generate_*']['queue'], 'ai')
        self.assertTrue(settings.CELERY_TASK_ACKS_LATE)
        self.assertEqual(settings.CELERY_WORKER_PREFETCH_MULTIPLIER, 1)

    def test_dead_letter_logs_redacts_sensitive_args(self):
        task = send_login_otp_email_task
        with self.assertLogs('dead_letter', level='ERROR') as cm:
            task.on_failure(
                smtplib.SMTPException('smtp down'),
                'task-123',
                (42, '999111'),
                {},
                None,
            )
        self.assertEqual(len(cm.records), 1)
        log_text = cm.records[0].getMessage()
        self.assertNotIn('999111', log_text)
        payload = json.loads(log_text)
        self.assertEqual(payload['event'], 'task_dead_letter')
        self.assertEqual(payload['task_id'], 'task-123')
        self.assertEqual(payload['args'], '[REDACTED]')
        self.assertEqual(payload['error_type'], 'SMTPException')

    def test_dead_letter_logs_args_for_non_sensitive_task(self):
        class SampleTask(AlgoQuestTask):
            name = 'tests.sample_task'

        task = SampleTask()
        with self.assertLogs('dead_letter', level='ERROR') as cm:
            task.on_failure(ValueError('bad value'), 'task-456', (7,), {'k': 'v'}, None)
        self.assertIn('bad value', cm.output[0])
        self.assertIn('(7,)', cm.output[0])
        self.assertIn('task-456', cm.output[0])


class EmailTasksTests(TestCase):
    def setUp(self):
        mail.outbox.clear()
        self.user = User.objects.create_user(
            username='mail-user@example.com',
            email='mail-user@example.com',
            password='Password123!',
            first_name='Maya',
        )

    def test_password_reset_email_task_sends_and_skips_used_token(self):
        token = PasswordResetToken.objects.create(user=self.user)
        send_password_reset_email_task(self.user.id, token.id)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(str(token.token), mail.outbox[0].body)

        token.used = True
        token.save(update_fields=['used'])
        send_password_reset_email_task(self.user.id, token.id)
        self.assertEqual(len(mail.outbox), 1)

    def test_login_and_reset_otp_tasks_send_emails(self):
        send_login_otp_email_task(self.user.id, '123456')
        send_password_reset_otp_email_task(self.user.id, '654321')
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn('123456', mail.outbox[0].body)
        self.assertIn('654321', mail.outbox[1].body)

    def test_email_task_is_configured_with_retries_and_redaction(self):
        self.assertEqual(send_login_otp_email_task.max_retries, 3)
        self.assertTrue(send_login_otp_email_task.ignore_result)
        self.assertFalse(send_login_otp_email_task.log_args)
        self.assertEqual(send_password_reset_email_task.max_retries, 3)
        self.assertFalse(send_password_reset_email_task.log_args)

    def test_security_alert_email_task(self):
        event = SecurityEvent.objects.create(
            user=self.user,
            event_type='devtools_detected',
            cohort_slug='test-cohort',
        )
        with self.settings(SECURITY_ADMIN_EMAILS=['sec@example.com']):
            send_security_alert_email_task(event.id)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['sec@example.com'])


class CurriculumMediaAndAiTasksTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username='curr-task@example.com',
            email='curr-task@example.com',
            password='Password123!',
        )
        self.other_user = User.objects.create_user(
            username='other-task@example.com',
            email='other-task@example.com',
            password='Password123!',
        )
        self.cohort = Cohort.objects.create(
            name='Task Cohort',
            slug='task-cohort',
            price=0,
            original_price=0,
            is_active=True,
        )
        self.module = Module.objects.create(
            cohort=self.cohort,
            title='Module 1',
            is_published=True,
        )
        self.lesson = Lesson.objects.create(
            module=self.module,
            title='Lesson 1',
            description='Lesson description with content',
            is_published=True,
        )
        Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            amount=0,
            status='active',
        )
        self.client.force_authenticate(user=self.user)

    @patch('curriculum.models.transaction.on_commit', side_effect=lambda fn: fn())
    @patch('curriculum.tasks.extract_video_duration_task.delay')
    def test_video_save_enqueues_duration_extraction_without_blocking(self, mock_delay, _mock_commit):
        video = Video.objects.create(
            lesson=self.lesson,
            title='YT Video',
            video_url='https://www.youtube.com/watch?v=dQw4w9WgXcQ',
            duration_seconds=0,
        )
        mock_delay.assert_called_once_with(video.pk)

        mock_delay.reset_mock()
        video.title = 'YT Video Renamed'
        video.save(update_fields=['title'])
        mock_delay.assert_not_called()

    @patch('curriculum.tasks.yt_dlp.YoutubeDL')
    def test_extract_video_duration_task_updates_video_and_lesson(self, mock_ydl_cls):
        mock_ydl = MagicMock()
        mock_ydl.extract_info.return_value = {'duration': 420}
        mock_ydl_cls.return_value.__enter__.return_value = mock_ydl

        video = Video.objects.create(
            lesson=self.lesson,
            title='YT Video 2',
            video_url='https://www.youtube.com/watch?v=abc123',
            duration_seconds=0,
        )
        duration = extract_video_duration_task(video.pk)
        self.assertEqual(duration, 420)
        video.refresh_from_db()
        self.lesson.refresh_from_db()
        self.assertEqual(video.duration_seconds, 420)
        self.assertEqual(self.lesson.estimated_duration_seconds, 420)

    def test_sync_lesson_duration_task_and_view(self):
        Video.objects.create(
            lesson=self.lesson,
            title='Sync Video',
            video_url='https://example.com/v.mp4',
            duration_seconds=100,
        )
        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(
                reverse('sync-lesson-video-duration', args=[self.cohort.slug, self.lesson.id]),
                {'duration_seconds': 300},
                format='json',
            )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['status'], 'queued')
        self.lesson.refresh_from_db()
        self.lesson.video.refresh_from_db()
        self.assertEqual(self.lesson.video.duration_seconds, 300)
        self.assertEqual(self.lesson.estimated_duration_seconds, 300)

        sync_lesson_duration_task(self.lesson.id, 350)
        self.lesson.video.refresh_from_db()
        self.assertEqual(self.lesson.video.duration_seconds, 350)

    def test_ai_task_status_enforces_ownership_and_404(self):
        missing = self.client.get(reverse('ai-task-status', args=['nonexistent-task-id']))
        self.assertEqual(missing.status_code, status.HTTP_404_NOT_FOUND)

        set_ai_task_state(
            'owned-task',
            {'status': 'completed', 'task_type': 'flashcards', 'user_id': self.user.id, 'flashcards': []},
        )
        self.client.force_authenticate(user=self.other_user)
        forbidden = self.client.get(reverse('ai-task-status', args=['owned-task']))
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)

    @patch('curriculum.tasks.generate_completion')
    def test_generate_quiz_async_and_poll(self, mock_generate):
        mock_generate.return_value = json.dumps({
            'questions': [
                {
                    'question': 'What is 2+2?',
                    'question_type': 'mcq',
                    'options': ['3', '4', '5', '6'],
                    'correct_answer': 1,
                    'explanation': 'Basic math',
                }
            ]
        })
        res = self.client.post(reverse('generate-quiz', args=[self.lesson.id]))
        self.assertEqual(res.status_code, status.HTTP_202_ACCEPTED)

        poll = self.client.get(reverse('ai-task-status', args=[res.data['task_id']]))
        self.assertEqual(poll.status_code, status.HTTP_200_OK)
        self.assertEqual(poll.data['status'], 'completed')
        self.assertEqual(len(poll.data['questions']), 1)
        self.assertEqual(GeneratedQuizQuestion.objects.filter(user=self.user, lesson=self.lesson).count(), 1)

    @patch('curriculum.tasks.generate_completion')
    def test_flashcards_only_returns_requesting_users_cards(self, mock_generate):
        Flashcard.objects.create(
            user=self.other_user,
            lesson=self.lesson,
            front='Other F',
            back='Other B',
            order=0,
        )
        mock_generate.return_value = json.dumps({
            'flashcards': [
                {'front': f'F{i}', 'back': f'B{i}'} for i in range(5)
            ]
        })
        state = generate_flashcards_task(self.user.id, self.lesson.id)
        self.assertEqual(state['status'], 'completed')
        self.assertEqual(len(state['flashcards']), 5)
        self.assertTrue(all(card['front'].startswith('F') for card in state['flashcards']))

    @patch('curriculum.tasks.generate_completion', side_effect=AiGatewayError('down'))
    def test_generate_flashcards_retries_on_ai_gateway_error(self, _mock_generate):
        with self.assertLogs('dead_letter', level='ERROR') as cm:
            result = generate_flashcards_task.apply(args=(self.user.id, self.lesson.id))
        self.assertTrue(result.failed())
        self.assertIn('task_dead_letter', cm.output[0])
        self.assertIn('AiGatewayError', cm.output[0])

    @patch('curriculum.tasks.generate_completion', side_effect=AiGatewayError('down'))
    def test_generate_quiz_retries_and_dead_letters(self, _mock_generate):
        with self.assertLogs('dead_letter', level='ERROR') as cm:
            result = generate_quiz_task.apply(args=(self.user.id, self.lesson.id))
        self.assertTrue(result.failed())
        self.assertIn('task_dead_letter', cm.output[0])

    @patch('curriculum.tasks.generate_completion')
    def test_generate_quiz_handles_concurrent_integrity_error(self, mock_generate):
        GeneratedQuizQuestion.objects.create(
            user=self.user,
            lesson=self.lesson,
            question='Existing?',
            question_type='mcq',
            options=['A', 'B', 'C', 'D'],
            correct_answer=0,
            explanation='Already saved',
            order=0,
        )
        mock_generate.return_value = json.dumps({
            'questions': [
                {
                    'question': 'Race question?',
                    'question_type': 'mcq',
                    'options': ['1', '2', '3', '4'],
                    'correct_answer': 0,
                    'explanation': 'Race',
                }
            ]
        })
        orig_filter = GeneratedQuizQuestion.objects.filter
        calls = {'count': 0}

        def _fake_filter(*args, **kwargs):
            calls['count'] += 1
            if calls['count'] == 1:
                return orig_filter(pk=-1)
            return orig_filter(*args, **kwargs)

        with patch.object(GeneratedQuizQuestion.objects, 'filter', side_effect=_fake_filter), \
             patch.object(GeneratedQuizQuestion.objects, 'bulk_create', side_effect=IntegrityError('duplicate')):
            state = generate_quiz_task(self.user.id, self.lesson.id)

        self.assertEqual(state['status'], 'completed')
        self.assertEqual(len(state['questions']), 1)
        self.assertEqual(state['questions'][0]['question'], 'Existing?')


class BulkEnrollmentTaskTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin-bulk@example.com',
            email='admin-bulk@example.com',
            password='Password123!',
            is_staff=True,
        )
        perm = Permission.objects.get(codename='add_batchenrollment')
        self.admin.user_permissions.add(perm)
        self.student = User.objects.create_user(
            username='student-bulk@example.com',
            email='student-bulk@example.com',
            password='Password123!',
        )
        self.cohort = Cohort.objects.create(
            name='Bulk Cohort',
            slug='bulk-cohort',
            price=0,
            original_price=0,
            is_active=True,
        )
        self.batch = Batch.objects.create(
            cohort=self.cohort,
            name='bulk-batch',
            start_date=date(2026, 1, 1),
        )
        self.job = BulkEnrollmentJob.objects.create(created_by=self.admin)
        BulkEnrollmentRow.objects.create(
            job=self.job,
            row_number=1,
            user_email=self.student.email,
            batch_name=self.batch.name,
            assigned_by_email=self.admin.email,
            status=BulkEnrollmentRow.STATUS_VALID,
            message='Ready',
        )

    def test_bulk_import_task_completes_and_is_idempotent(self):
        res = run_bulk_enrollment_import_task(str(self.job.id))
        self.assertEqual(res['status'], BulkEnrollmentJob.STATUS_COMPLETED)
        self.assertEqual(res['enrolled'], 1)

        self.job.refresh_from_db()
        self.assertTrue(self.job.is_imported)
        self.assertEqual(self.job.status, BulkEnrollmentJob.STATUS_COMPLETED)
        self.assertEqual(BatchEnrollment.objects.filter(user=self.student, batch=self.batch).count(), 1)

        res_again = run_bulk_enrollment_import_task(str(self.job.id))
        self.assertEqual(res_again['status'], BulkEnrollmentJob.STATUS_COMPLETED)
        self.assertEqual(BatchEnrollment.objects.filter(user=self.student, batch=self.batch).count(), 1)

    def test_bulk_import_task_marks_failed_on_terminal_error(self):
        with self.assertLogs('dead_letter', level='ERROR'):
            run_bulk_enrollment_import_task.on_failure(
                RuntimeError('boom'),
                'tid-1',
                (str(self.job.id),),
                {},
                None,
            )
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, BulkEnrollmentJob.STATUS_FAILED)
        self.assertEqual(self.job.error_message, 'boom')

    def test_bulk_import_on_failure_logs_dead_letter_for_invalid_job_id(self):
        with self.assertLogs('dead_letter', level='ERROR') as cm:
            run_bulk_enrollment_import_task.on_failure(
                RuntimeError('bad id'),
                'tid-2',
                ('not-a-uuid',),
                {},
                None,
            )
        self.assertIn('task_dead_letter', cm.output[0])

    def test_admin_bulk_confirm_enqueues_task(self):
        self.client.force_login(self.admin)
        confirm_url = reverse('admin:batches_bulk_enroll_confirm', kwargs={'job_id': self.job.id})
        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(confirm_url)
        self.assertEqual(res.status_code, 302)
        self.job.refresh_from_db()
        self.assertTrue(self.job.is_imported)
        self.assertEqual(self.job.status, BulkEnrollmentJob.STATUS_COMPLETED)
        self.assertTrue(bool(self.job.task_id))
