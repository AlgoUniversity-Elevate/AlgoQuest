from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail, signing
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from cohorts.models import Cohort
from curriculum.models import Lesson, LessonPost, Module
from enrollments.models import Enrollment
from notifications.channels import CHANNEL_REGISTRY, _build_full_link, register_channel
from notifications.models import (
    Notification,
    NotificationChannel,
    NotificationPreference,
    NotificationType,
)
from notifications.services import make_unsubscribe_token, notify_user

User = get_user_model()


class NotificationsTests(APITestCase):
    def setUp(self):
        self.author = User.objects.create_user(
            username='author@example.com',
            email='author@example.com',
            first_name='Alice',
            last_name='Author',
            password='TestPassword123!',
        )
        self.replier = User.objects.create_user(
            username='replier@example.com',
            email='replier@example.com',
            first_name='Bob',
            last_name='Replier',
            password='TestPassword123!',
        )
        self.cohort = Cohort.objects.create(
            name='System Design',
            slug='system-design-notif',
            description='System design cohort',
            color='from-cyan-500 to-blue-500',
            image='https://example.com/sd.png',
            duration='8 weeks',
            level='Intermediate',
            start_date='2026-03-01',
            price=1000,
            original_price=2000,
            is_active=True,
        )
        self.module = Module.objects.create(
            cohort=self.cohort,
            title='Consistent Hashing',
            order=1,
            is_published=True,
        )
        self.lesson = Lesson.objects.create(
            module=self.module,
            title='Virtual Nodes',
            order=1,
            lesson_type='video',
            is_published=True,
        )
        Enrollment.objects.create(
            user=self.author,
            cohort=self.cohort,
            amount=1000,
            status='active',
        )
        Enrollment.objects.create(
            user=self.replier,
            cohort=self.cohort,
            amount=1000,
            status='active',
        )
        self.post = LessonPost.objects.create(
            user=self.author,
            lesson=self.lesson,
            content='How many virtual nodes per physical server?',
        )

    def _reply_url(self):
        return reverse(
            'lesson-post-reply',
            kwargs={
                'cohort_slug': self.cohort.slug,
                'lesson_id': self.lesson.id,
                'post_id': self.post.id,
            },
        )

    def test_authentication_required_for_protected_endpoints(self):
        notif = Notification.objects.create(
            recipient=self.author,
            notification_type=NotificationType.REMINDER,
            title='Auth check',
        )
        self.assertEqual(
            self.client.get(reverse('notifications-list')).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.get(reverse('notifications-unread-count')).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.post(
                reverse('notifications-mark-read', kwargs={'notification_id': notif.id}),
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.post(reverse('notifications-mark-all-read')).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.get(reverse('notifications-preferences')).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.patch(
                reverse('notifications-preferences'),
                {'preferences': []},
                format='json',
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_discussion_reply_sends_in_app_and_email_notifications(self):
        mail.outbox.clear()
        self.client.force_authenticate(user=self.replier)
        res = self.client.post(
            self._reply_url(),
            {'content': 'Usually 100 to 200 virtual nodes works well.'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        notifications = Notification.objects.filter(recipient=self.author)
        self.assertEqual(notifications.count(), 1)
        notif = notifications.first()
        self.assertEqual(notif.notification_type, NotificationType.DISCUSSION_REPLY)
        self.assertEqual(notif.actor_id, self.replier.id)
        self.assertIn('Bob Replier', notif.title)
        self.assertIn('Virtual Nodes', notif.title)
        self.assertEqual(
            notif.link,
            f'/cohort/{self.cohort.slug}/curriculum?lesson={self.lesson.id}&post={self.post.id}',
        )
        self.assertFalse(notif.is_read)

        self.assertEqual(len(mail.outbox), 1)
        sent_email = mail.outbox[0]
        self.assertEqual(sent_email.to, [self.author.email])
        self.assertIn('/notifications/unsubscribe?token=', sent_email.body)
        self.assertIn('List-Unsubscribe', sent_email.extra_headers)

    def test_self_reply_does_not_notify(self):
        mail.outbox.clear()
        self.client.force_authenticate(user=self.author)
        res = self.client.post(
            self._reply_url(),
            {'content': 'Adding more context to my question.'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Notification.objects.filter(recipient=self.author).count(), 0)
        self.assertEqual(len(mail.outbox), 0)

    def test_discussion_reply_respects_preferences(self):
        mail.outbox.clear()
        NotificationPreference.objects.create(
            user=self.author,
            notification_type=NotificationType.DISCUSSION_REPLY,
            in_app_enabled=True,
            email_enabled=False,
        )
        self.client.force_authenticate(user=self.replier)
        res = self.client.post(
            self._reply_url(),
            {'content': 'Email disabled check.'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Notification.objects.filter(recipient=self.author).count(), 1)
        self.assertEqual(len(mail.outbox), 0)

        NotificationPreference.objects.filter(
            user=self.author,
            notification_type=NotificationType.DISCUSSION_REPLY,
        ).update(in_app_enabled=False, email_enabled=True)
        res = self.client.post(
            self._reply_url(),
            {'content': 'In-app disabled check.'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Notification.objects.filter(recipient=self.author).count(), 1)
        self.assertEqual(len(mail.outbox), 1)

    def test_email_failure_does_not_break_reply_creation(self):
        self.client.force_authenticate(user=self.replier)
        with patch('notifications.channels.EmailMultiAlternatives.send', side_effect=RuntimeError('SMTP down')):
            res = self.client.post(
                self._reply_url(),
                {'content': 'SMTP failure should not fail reply.'},
                format='json',
            )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Notification.objects.filter(recipient=self.author).count(), 1)

    def test_list_mark_read_and_mark_all_read(self):
        n1 = Notification.objects.create(
            recipient=self.author,
            actor=self.replier,
            notification_type=NotificationType.DISCUSSION_REPLY,
            title='First notification',
        )
        n2 = Notification.objects.create(
            recipient=self.author,
            actor=self.replier,
            notification_type=NotificationType.REMINDER,
            title='Second notification',
        )
        other = Notification.objects.create(
            recipient=self.replier,
            notification_type=NotificationType.REMINDER,
            title='Other user notification',
        )

        self.client.force_authenticate(user=self.author)

        list_res = self.client.get(reverse('notifications-list'))
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(list_res.data['unreadCount'], 2)
        self.assertEqual(len(list_res.data['notifications']), 2)
        self.assertEqual(list_res.data['notifications'][0]['id'], n2.id)

        count_res = self.client.get(reverse('notifications-unread-count'))
        self.assertEqual(count_res.status_code, status.HTTP_200_OK)
        self.assertEqual(count_res.data['unreadCount'], 2)

        forbidden_res = self.client.post(
            reverse('notifications-mark-read', kwargs={'notification_id': other.id}),
        )
        self.assertEqual(forbidden_res.status_code, status.HTTP_404_NOT_FOUND)

        read_res = self.client.post(
            reverse('notifications-mark-read', kwargs={'notification_id': n1.id}),
        )
        self.assertEqual(read_res.status_code, status.HTTP_200_OK)
        self.assertTrue(read_res.data['notification']['isRead'])
        self.assertEqual(read_res.data['unreadCount'], 1)

        unread_res = self.client.get(f"{reverse('notifications-list')}?unread_only=true")
        self.assertEqual(len(unread_res.data['notifications']), 1)
        self.assertEqual(unread_res.data['notifications'][0]['id'], n2.id)

        read_all_res = self.client.post(reverse('notifications-mark-all-read'))
        self.assertEqual(read_all_res.status_code, status.HTTP_200_OK)
        self.assertEqual(read_all_res.data['markedCount'], 1)
        self.assertEqual(read_all_res.data['unreadCount'], 0)

    def test_preferences_get_and_patch(self):
        self.client.force_authenticate(user=self.author)

        get_res = self.client.get(reverse('notifications-preferences'))
        self.assertEqual(get_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(get_res.data['preferences']), len(NotificationType.values))

        patch_res = self.client.patch(
            reverse('notifications-preferences'),
            {
                'preferences': [
                    {
                        'notificationType': NotificationType.DISCUSSION_REPLY,
                        'inAppEnabled': True,
                        'emailEnabled': False,
                    },
                    {
                        'notificationType': NotificationType.WEEKLY_SUMMARY,
                        'inAppEnabled': False,
                        'emailEnabled': False,
                    },
                ],
            },
            format='json',
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        prefs_by_type = {p['notificationType']: p for p in patch_res.data['preferences']}
        self.assertFalse(prefs_by_type[NotificationType.DISCUSSION_REPLY]['emailEnabled'])
        self.assertFalse(prefs_by_type[NotificationType.WEEKLY_SUMMARY]['inAppEnabled'])

        invalid_res = self.client.patch(
            reverse('notifications-preferences'),
            {'preferences': [{'notificationType': 'invalid_type', 'emailEnabled': False}]},
            format='json',
        )
        self.assertEqual(invalid_res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unsubscribe_requires_post_and_validates_token(self):
        token = make_unsubscribe_token(
            user_id=self.author.id,
            notification_type=NotificationType.DISCUSSION_REPLY,
            channel=NotificationChannel.EMAIL,
        )

        get_res = self.client.get(f"{reverse('notifications-unsubscribe')}?token={token}")
        self.assertEqual(get_res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        res = self.client.post(
            reverse('notifications-unsubscribe'),
            {'token': token},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data['success'])
        self.assertFalse(res.data['enabled'])

        pref = NotificationPreference.objects.get(
            user=self.author,
            notification_type=NotificationType.DISCUSSION_REPLY,
        )
        self.assertFalse(pref.email_enabled)
        self.assertTrue(pref.in_app_enabled)

        bad_res = self.client.post(
            reverse('notifications-unsubscribe'),
            {'token': f'{token}tampered'},
            format='json',
        )
        self.assertEqual(bad_res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_expired_unsubscribe_token_is_rejected(self):
        token = make_unsubscribe_token(
            user_id=self.author.id,
            notification_type=NotificationType.DISCUSSION_REPLY,
            channel=NotificationChannel.EMAIL,
        )
        with patch('notifications.services.signing.loads', side_effect=signing.SignatureExpired('expired')):
            res = self.client.post(
                reverse('notifications-unsubscribe'),
                {'token': token},
                format='json',
            )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.data['error'], 'Invalid or expired unsubscribe token.')

    def test_build_full_link_rejects_unsafe_schemes(self):
        self.assertFalse(_build_full_link('javascript:alert(1)').startswith('javascript:'))
        self.assertTrue(_build_full_link('/dashboard').endswith('/dashboard'))

    def test_pluggable_channel_registration(self):
        delivered = []

        def deliver_push(**kwargs):
            delivered.append(kwargs['title'])
            return None

        register_channel(NotificationChannel.WEB_PUSH, 'push_enabled', deliver_push)
        try:
            NotificationPreference.objects.create(
                user=self.author,
                notification_type=NotificationType.REMINDER,
                in_app_enabled=False,
                email_enabled=False,
                push_enabled=True,
            )
            notify_user(
                recipient=self.author,
                notification_type=NotificationType.REMINDER,
                title='Finish your module',
            )
            self.assertEqual(delivered, ['Finish your module'])
        finally:
            CHANNEL_REGISTRY.pop(NotificationChannel.WEB_PUSH, None)
