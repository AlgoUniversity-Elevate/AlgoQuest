# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone

from curriculum.models import Video
from curriculum.transcript_service import process_video_transcript


class Command(BaseCommand):
    help = 'Fetch captions or generate Whisper transcripts for pending videos.'

    def add_arguments(self, parser):
        parser.add_argument('--video-id', type=int)
        parser.add_argument('--retry', action='store_true', help='Retry failed and unavailable videos.')
        parser.add_argument('--limit', type=int, default=100)

    def handle(self, *args, **options):
        eligible = Q(transcript_status='pending') | Q(
            transcript_status='processing',
            transcript_started_at__lt=timezone.now() - timedelta(hours=1),
        )
        if options['retry']:
            eligible |= Q(transcript_status__in=['failed', 'unavailable'])
        videos = Video.objects.filter(eligible).order_by('pk')
        if options['video_id'] is not None:
            videos = videos.filter(pk=options['video_id'])
        if options['limit'] < 1:
            from django.core.management.base import CommandError
            raise CommandError('--limit must be positive')
        ids = list(videos.values_list('pk', flat=True)[:options['limit']])
        ready = sum(process_video_transcript(pk, options['retry']) for pk in ids)
        self.stdout.write(f'Processed {len(ids)} videos, {ready} ready.')
