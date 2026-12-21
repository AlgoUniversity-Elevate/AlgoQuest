# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Send upcoming 1:1 mentorship session reminders (24h and 1h before start)."""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from mentorship.emails import send_session_reminder_emails
from mentorship.models import MentorSession


class Command(BaseCommand):
    help = 'Send 24-hour and 1-hour reminder emails for upcoming scheduled 1:1 mentorship sessions.'

    def handle(self, *args, **options):
        now = timezone.now()
        sent_24h = 0
        sent_1h = 0

        # 24-hour window: sessions starting between 1h and 24h from now that haven't received 24h reminder
        upcoming_24h = MentorSession.objects.filter(
            status='scheduled',
            start_time__gt=now + timedelta(hours=1),
            start_time__lte=now + timedelta(hours=24),
            reminder_24h_sent_at__isnull=True,
        ).select_related('mentor__user', 'mentor__instructor', 'student', 'cohort')

        for session in upcoming_24h:
            if send_session_reminder_emails(session, window_label='24 hours') > 0:
                session.reminder_24h_sent_at = now
                session.save(update_fields=['reminder_24h_sent_at', 'updated_at'])
                sent_24h += 1

        # 1-hour window: sessions starting between now and 1h from now that haven't received 1h reminder
        upcoming_1h = MentorSession.objects.filter(
            status='scheduled',
            start_time__gt=now,
            start_time__lte=now + timedelta(hours=1),
            reminder_1h_sent_at__isnull=True,
        ).select_related('mentor__user', 'mentor__instructor', 'student', 'cohort')

        for session in upcoming_1h:
            if send_session_reminder_emails(session, window_label='1 hour') > 0:
                session.reminder_1h_sent_at = now
                session.save(update_fields=['reminder_1h_sent_at', 'updated_at'])
                sent_1h += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Sent reminders for {sent_24h} session(s) (24h) and {sent_1h} session(s) (1h).'
            )
        )
