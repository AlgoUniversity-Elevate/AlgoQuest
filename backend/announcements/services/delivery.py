from django.conf import settings
from django.core.mail import send_mail
from django.utils.html import escape
from django.db.models import Q
from django.utils import timezone

from batches.models import BatchEnrollment
from curriculum.models import Lesson
from progress.models import LessonProgress

from announcements.models import (
    Announcement,
    AnnouncementRecipient,
)


def get_announcement_recipients(announcement):
    batch = announcement.batch

    enrollments = (
        BatchEnrollment.objects
        .filter(batch=batch)
        .select_related('user')
    )

    recipients = []

    lessons = Lesson.objects.filter(
        module__cohort=batch.cohort,
        module__is_published=True,
        is_published=True,
    ).filter(
        Q(module__batches__isnull=True)
        | Q(module__batches=batch)
    ).distinct()

    total_lessons = lessons.count()

    for enrollment in enrollments:
        user = enrollment.user

        if not user.email:
            continue

        if announcement.progress_segment == 'all':
            recipients.append(user)
            continue

        progress_records = LessonProgress.objects.filter(
            user=user,
            lesson__in=lessons,
        )

        completed_count = progress_records.filter(
            completed=True
        ).count()

        started = progress_records.exists()

        if announcement.progress_segment == 'not_started':
            if not started:
                recipients.append(user)

        elif announcement.progress_segment == 'in_progress':
            if started and completed_count < total_lessons:
                recipients.append(user)

        elif announcement.progress_segment == 'completed':
            if total_lessons > 0 and completed_count == total_lessons:
                recipients.append(user)

    return recipients


def send_announcement(announcement):
    if announcement.status == Announcement.STATUS_SENT:
        return {
            'sent': 0,
            'failed': 0,
            'message': 'Announcement has already been sent.',
        }

    users = get_announcement_recipients(announcement)

    sent_count = 0
    failed_count = 0

    for user in users:
        recipient, created = AnnouncementRecipient.objects.get_or_create(
            announcement=announcement,
            user=user,
            defaults={'email': user.email},
        )

        if not created and recipient.delivery_status == AnnouncementRecipient.STATUS_SENT:
            continue

        recipient.email = user.email
        recipient.delivery_status = AnnouncementRecipient.STATUS_PENDING
        recipient.error_message = ''
        recipient.save()

        tracking_open_url = (
            f'{settings.SITE_URL}/api/admin/announcements/'
            f'track/open/{recipient.tracking_token}/'
        )

        tracking_click_url = (
            f'{settings.SITE_URL}/api/admin/announcements/'
            f'track/click/{recipient.tracking_token}/'
        )

        message = announcement.message

        html_message = (
            f'<html><body>'
            f'<p>{escape(announcement.message)}</p>'
        )

        if announcement.target_url:
            message += f'\n\nOpen this link: {tracking_click_url}'

            html_message += (
                f'<p><a href="{escape(tracking_click_url)}">'
                f'Open announcement</a></p>'
            )

        html_message += (
            f'<img src="{escape(tracking_open_url)}" '
            f'width="1" height="1" alt="" />'
            f'</body></html>'
        )
        try:
            send_mail(
                subject=announcement.title,
                message=message,
                html_message=html_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )

            recipient.delivery_status = AnnouncementRecipient.STATUS_SENT
            recipient.delivered_at = timezone.now()
            recipient.save()

            sent_count += 1

        except Exception as error:
            recipient.delivery_status = AnnouncementRecipient.STATUS_FAILED
            recipient.error_message = str(error)
            recipient.save()

            failed_count += 1

    announcement.status = Announcement.STATUS_SENT
    announcement.sent_at = timezone.now()
    announcement.save()

    return {
        'sent': sent_count,
        'failed': failed_count,
        'message': 'Announcement delivery completed.',
    }
