# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from cohorts.models import Cohort
from community.models import CommunityReply, CommunityThread
from enrollments.models import Enrollment

User = get_user_model()


class CohortCommunityAPITests(APITestCase):
    def setUp(self):
        self.cohort = Cohort.objects.create(
            name='Community Cohort',
            slug='community-cohort',
            description='Cohort for community tests',
            color='from-blue-500 to-indigo-500',
            image='https://example.com/cohort.png',
            duration='6 weeks',
            level='Beginner',
            start_date='2026-04-01',
            price=500,
            original_price=1000,
            is_active=True,
        )
        self.staff = User.objects.create_user(
            username='staff@example.com',
            email='staff@example.com',
            password='TestPassword123!',
            is_staff=True,
        )
        self.student = User.objects.create_user(
            username='student@example.com',
            email='student@example.com',
            password='TestPassword123!',
        )
        self.other_student = User.objects.create_user(
            username='other@example.com',
            email='other@example.com',
            password='TestPassword123!',
        )
        self.outsider = User.objects.create_user(
            username='outsider@example.com',
            email='outsider@example.com',
            password='TestPassword123!',
        )
        Enrollment.objects.create(
            user=self.student, cohort=self.cohort, amount=500, status='active'
        )
        Enrollment.objects.create(
            user=self.other_student, cohort=self.cohort, amount=500, status='completed'
        )
        self.threads_url = reverse('community-threads', args=[self.cohort.slug])

    def test_unauthenticated_and_non_enrolled_denied(self):
        res = self.client.get(self.threads_url)
        self.assertIn(res.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))

        self.client.force_authenticate(user=self.outsider)
        res = self.client.get(self.threads_url)
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_student_can_create_question_and_reply(self):
        self.client.force_authenticate(user=self.student)
        res = self.client.post(
            self.threads_url,
            {'title': 'How does BFS work?', 'body': 'Need intuition', 'kind': 'question'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        thread_id = res.data['thread']['id']

        reply_url = reverse('community-replies', args=[self.cohort.slug, thread_id])
        self.client.force_authenticate(user=self.other_student)
        reply_res = self.client.post(reply_url, {'body': 'Use a queue!'}, format='json')
        self.assertEqual(reply_res.status_code, status.HTTP_201_CREATED)

        list_res = self.client.get(self.threads_url)
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data['threads']), 1)
        self.assertEqual(len(list_res.data['threads'][0]['replies']), 1)

    def test_only_staff_can_create_and_pin_announcements(self):
        self.client.force_authenticate(user=self.student)
        res = self.client.post(
            self.threads_url,
            {'title': 'Fake announcement', 'body': 'Nope', 'kind': 'announcement'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.staff)
        res = self.client.post(
            self.threads_url,
            {'title': 'Live session at 7pm', 'body': 'Join on time', 'kind': 'announcement'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        thread_id = res.data['thread']['id']

        pin_url = reverse('community-pin', args=[self.cohort.slug, thread_id])
        self.client.force_authenticate(user=self.student)
        self.assertEqual(self.client.post(pin_url).status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.staff)
        pin_res = self.client.post(pin_url)
        self.assertEqual(pin_res.status_code, status.HTTP_200_OK)
        self.assertTrue(pin_res.data['thread']['isPinned'])

        # Unpin toggle
        unpin_res = self.client.post(pin_url)
        self.assertEqual(unpin_res.status_code, status.HTTP_200_OK)
        self.assertFalse(unpin_res.data['thread']['isPinned'])

    def test_cannot_pin_non_announcement(self):
        thread = CommunityThread.objects.create(
            cohort=self.cohort, author=self.student, title='Q', body='B', kind='question'
        )
        pin_url = reverse('community-pin', args=[self.cohort.slug, thread.id])
        self.client.force_authenticate(user=self.staff)
        self.assertEqual(self.client.post(pin_url).status_code, status.HTTP_400_BAD_REQUEST)

    def test_author_and_staff_can_accept_and_clear_reply(self):
        thread = CommunityThread.objects.create(
            cohort=self.cohort, author=self.student, title='Q', body='B', kind='question'
        )
        reply = CommunityReply.objects.create(
            thread=thread, author=self.other_student, body='Answer'
        )
        accept_url = reverse('community-accepted-reply', args=[self.cohort.slug, thread.id])

        # Another non-staff student cannot accept
        self.client.force_authenticate(user=self.other_student)
        res = self.client.post(accept_url, {'replyId': reply.id}, format='json')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        # Thread author can accept
        self.client.force_authenticate(user=self.student)
        res = self.client.post(accept_url, {'replyId': reply.id}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['thread']['acceptedReplyId'], reply.id)

        # Staff can clear accepted answer
        self.client.force_authenticate(user=self.staff)
        res = self.client.post(accept_url, {'replyId': None}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIsNone(res.data['thread']['acceptedReplyId'])

    def test_accept_rejects_reply_from_another_thread(self):
        thread_a = CommunityThread.objects.create(
            cohort=self.cohort, author=self.student, title='A', body='Body A', kind='question'
        )
        thread_b = CommunityThread.objects.create(
            cohort=self.cohort, author=self.student, title='B', body='Body B', kind='question'
        )
        reply_b = CommunityReply.objects.create(
            thread=thread_b, author=self.other_student, body='Belongs to B'
        )
        accept_url = reverse('community-accepted-reply', args=[self.cohort.slug, thread_a.id])
        self.client.force_authenticate(user=self.student)
        res = self.client.post(accept_url, {'replyId': reply_b.id}, format='json')
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
