from django.core.management.base import BaseCommand
from django.utils import timezone

from announcements.models import Announcement
from announcements.services.delivery import send_announcement


class Command(BaseCommand):
    help = 'Send announcements whose scheduled time has arrived.'

    def handle(self, *args, **options):
        now = timezone.now()

        announcements = Announcement.objects.filter(
            status=Announcement.STATUS_SCHEDULED,
            scheduled_at__lte=now,
        )

        count = 0

        for announcement in announcements:
            result = send_announcement(announcement)

            self.stdout.write(
                self.style.SUCCESS(
                    f"Announcement '{announcement.title}': "
                    f"{result['sent']} sent, "
                    f"{result['failed']} failed."
                )
            )

            count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Processed {count} scheduled announcement(s).'
            )
        )
