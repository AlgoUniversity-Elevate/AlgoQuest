# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from rest_framework.test import APITestCase

from cohorts.models import Cohort
from curriculum.models import Lesson, Module, Video
from curriculum.transcript_service import TranscriptionError, process_video_transcript, transcribe_with_whisper
from curriculum.transcripts import (
    TranscriptFetchError, cues_to_vtt, format_timestamp, parse_timestamp, parse_vtt,
)
from enrollments.models import Enrollment

VTT = """WEBVTT

NOTE an example

first
00:01.250 --> 00:03.500 align:start
Binary <b>search</b> &amp; trees

00:04.000 --> 00:06.000
Graphs
"""


class WebVTTTests(SimpleTestCase):
    def test_parse_and_round_trip(self):
        cues = parse_vtt('\ufeff' + VTT.replace('\n', '\r\n'))
        self.assertEqual(cues, [
            {'start': 1.25, 'end': 3.5, 'text': 'Binary search & trees'},
            {'start': 4, 'end': 6, 'text': 'Graphs'},
        ])
        self.assertEqual(parse_vtt(cues_to_vtt(cues)), cues)

    def test_invalid_and_empty_cues(self):
        for raw in ('', None, 'not vtt', 'WEBVTT\n\n00:02.000 --> 00:01.000\nBad',
                    'WEBVTT\n\n00:99.000 --> 01:00.000\nBad'):
            self.assertEqual(parse_vtt(raw), [])
        self.assertEqual(parse_vtt(VTT + '\ninvalid\nnot a cue\n'), parse_vtt(VTT))

    def test_timestamp(self):
        self.assertEqual(parse_timestamp('01:02:03.004'), 3723.004)
        self.assertEqual(format_timestamp(3723.004), '01:02:03.004')
        for value in ('00:60.000', '00:00.1', 'bad'):
            with self.assertRaises(ValueError):
                parse_timestamp(value)


    @patch('curriculum.transcripts.requests.get')
    @patch('curriculum.transcripts.yt_dlp.YoutubeDL')
    def test_fetch_timed_youtube_captions(self, downloader, get):
        from curriculum.transcripts import fetch_youtube_vtt
        downloader.return_value.__enter__.return_value.extract_info.return_value = {
            'subtitles': {'en': [{'ext': 'vtt', 'url': 'https://example.com/captions'}]}
        }
        get.return_value.text = VTT
        self.assertEqual(fetch_youtube_vtt('https://youtu.be/example'), VTT)

    @patch('curriculum.transcripts.requests.get')
    @patch('curriculum.transcripts.yt_dlp.YoutubeDL')
    def test_json_caption_timestamps(self, downloader, get):
        from curriculum.transcripts import fetch_youtube_vtt
        downloader.return_value.__enter__.return_value.extract_info.return_value = {
            'automatic_captions': {'en': [{'ext': 'json3', 'url': 'https://example.com/captions'}]}
        }
        get.return_value.text = '{"events":[{"tStartMs":0,"dDurationMs":1000,"segs":null},{"tStartMs":1200,"dDurationMs":800,"segs":[{"utf8":"Hello"}]}]}'
        self.assertEqual(parse_vtt(fetch_youtube_vtt('https://youtu.be/example')),
                         [{'start': 1.2, 'end': 2, 'text': 'Hello'}])


class TranscriptAPITests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='reader', email='reader@example.com')
        self.cohort = Cohort.objects.create(name='Course', slug='course', price=0, original_price=0)
        self.module = Module.objects.create(cohort=self.cohort, title='Module', is_published=True)
        self.lesson = Lesson.objects.create(module=self.module, title='Lesson', is_published=True)
        self.video = Video.objects.create(lesson=self.lesson, title='Lecture', duration_seconds=60)
        Enrollment.objects.create(user=self.user, cohort=self.cohort, amount=0, status='active')
        self.url = reverse('lesson-transcript', args=[self.cohort.slug, self.lesson.pk])

    def test_upload_retrieval_and_access(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            self.video.transcript_file = SimpleUploadedFile('captions.vtt', VTT.encode())
            self.video.save()
            self.assertEqual(self.client.get(self.url).status_code, 403)
            self.client.force_authenticate(self.user)
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data['status'], 'ready')
            self.assertEqual(response.data['entries'][0]['start'], 1.25)
            self.assertIn('Binary search', self.video.transcript)

    def test_missing_transcript(self):
        self.client.force_authenticate(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.data['entries'], [])
        self.assertEqual(response.data['vtt'], '')

    def test_search_preserves_titles_and_finds_spoken_words(self):
        self.video.transcript_vtt = VTT
        self.video.transcript = 'Binary search & trees Graphs'
        self.video.save(update_fields=['transcript_vtt', 'transcript'])
        self.client.force_authenticate(self.user)
        url = reverse('search-index', args=['all'])
        original = self.client.get(url).data['items']
        results = self.client.get(url, {'q': 'search'}).data['items']
        self.assertEqual(results[:len(original)], original)
        match = next(item for item in results if 'timestamp' in item)
        self.assertEqual(match['timestamp'], 1.25)
        self.assertEqual(match['lessonId'], self.lesson.pk)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(url, {'q': 'search'}).data['items'], [])

    @override_settings(GROQ_API_KEYS=['test'])
    @patch('curriculum.transcript_service.transcribe_with_whisper')
    @patch('curriculum.transcript_service.fetch_youtube_vtt', return_value=None)
    def test_fallback_and_no_duplicate_jobs(self, fetch, whisper):
        self.video.video_url = 'https://www.youtube.com/watch?v=example'
        self.video.save(update_fields=['video_url'])
        whisper.return_value = VTT
        self.assertTrue(process_video_transcript(self.video.pk))
        self.assertFalse(process_video_transcript(self.video.pk))
        whisper.assert_called_once()
        self.video.refresh_from_db()
        self.assertEqual(self.video.transcript_status, 'ready')
        self.assertIn('Binary search', self.video.transcript)

    @override_settings(GROQ_API_KEYS=['test'])
    @patch('curriculum.transcript_service.transcribe_with_whisper', side_effect=TranscriptionError('timeout'))
    @patch('curriculum.transcript_service.fetch_youtube_vtt', side_effect=TranscriptFetchError())
    def test_failed_job_requires_explicit_retry(self, fetch, whisper):
        self.video.video_url = 'https://www.youtube.com/watch?v=example'
        self.video.save(update_fields=['video_url'])
        self.assertFalse(process_video_transcript(self.video.pk))
        self.video.refresh_from_db()
        self.assertEqual(self.video.transcript_status, 'failed')
        self.assertFalse(process_video_transcript(self.video.pk))
        self.assertFalse(process_video_transcript(self.video.pk, retry=True))
        self.assertEqual(whisper.call_count, 2)

    @override_settings(GROQ_API_KEYS=[])
    def test_missing_whisper_configuration(self):
        with self.assertRaises(TranscriptionError):
            transcribe_with_whisper(self.video)

    @override_settings(GROQ_API_KEYS=['test'])
    @patch('curriculum.transcript_service.requests.post')
    @patch('curriculum.transcript_service.get_groq_pool')
    def test_whisper_segments_are_timed(self, pool, post):
        from io import BytesIO
        from contextlib import contextmanager

        @contextmanager
        def audio(_video):
            yield BytesIO(b'audio'), 'audio.mp3'

        pool.return_value.candidates.return_value = iter(['test'])
        post.return_value.json.return_value = {'segments': [{'start': 2, 'end': 4, 'text': 'Hello'}]}
        with patch('curriculum.transcript_service._audio_file', audio):
            result = transcribe_with_whisper(self.video)
        self.assertEqual(parse_vtt(result), [{'start': 2, 'end': 4, 'text': 'Hello'}])
        self.assertEqual(post.call_args.kwargs['data']['response_format'], 'verbose_json')

    @override_settings(GROQ_API_KEYS=['test'])
    @patch('curriculum.transcript_service.requests.post')
    @patch('curriculum.transcript_service.get_groq_pool')
    def test_whisper_timeout_is_reported(self, pool, post):
        from contextlib import contextmanager
        from io import BytesIO
        import requests

        @contextmanager
        def audio(_video):
            yield BytesIO(b'audio'), 'audio.mp3'

        pool.return_value.candidates.return_value = iter(['test'])
        post.side_effect = requests.Timeout()
        with patch('curriculum.transcript_service._audio_file', audio):
            with self.assertRaises(TranscriptionError):
                transcribe_with_whisper(self.video)
        pool.return_value.mark_failed.assert_called_once()

    @override_settings(GROQ_API_KEYS=['test'])
    @patch('curriculum.transcript_service.requests.post')
    @patch('curriculum.transcript_service.get_groq_pool')
    def test_converted_segments_keep_absolute_timestamps(self, pool, post):
        from contextlib import contextmanager
        from io import BytesIO
        from pathlib import Path

        @contextmanager
        def audio(_video):
            yield BytesIO(b'video'), 'video.mov'

        def convert(args, **kwargs):
            listing = Path(args[args.index('-segment_list') + 1])
            segment = listing.parent / 'audio-000.mp3'
            segment.write_bytes(b'audio')
            listing.write_text(f'{segment},600,610\n')

        pool.return_value.candidates.return_value = iter(['test'])
        post.return_value.json.return_value = {'segments': [{'start': 1, 'end': 2, 'text': 'Hello'}]}
        with patch('curriculum.transcript_service._audio_file', audio), \
             patch('curriculum.transcript_service.subprocess.run', side_effect=convert):
            result = transcribe_with_whisper(self.video)
        self.assertEqual(parse_vtt(result), [{'start': 601, 'end': 602, 'text': 'Hello'}])

    def test_invalid_upload_is_rejected(self):
        from django.core.exceptions import ValidationError
        self.video.transcript_file = SimpleUploadedFile('empty.vtt', b'WEBVTT\n\n')
        with self.assertRaises(ValidationError):
            self.video.save()

    @patch('curriculum.transcript_service.fetch_youtube_vtt', return_value=VTT)
    @patch('curriculum.transcript_service.transcribe_with_whisper')
    def test_captions_take_precedence(self, whisper, fetch):
        self.video.video_url = 'https://www.youtube.com/watch?v=example'
        self.video.save(update_fields=['video_url'])
        self.assertTrue(process_video_transcript(self.video.pk))
        fetch.assert_called_once()
        whisper.assert_not_called()
        self.video.refresh_from_db()
        self.assertEqual(self.video.transcript_vtt, VTT)

    @override_settings(GROQ_API_KEYS=[])
    @patch('curriculum.transcript_service.fetch_youtube_vtt', return_value=None)
    def test_unavailable_keeps_existing_ai_text(self, fetch):
        self.video.video_url = 'https://www.youtube.com/watch?v=example'
        self.video.transcript = 'Existing AI context'
        self.video.save(update_fields=['video_url'])
        self.video.transcript = 'Existing AI context'
        self.video.save(update_fields=['transcript'])
        self.assertFalse(process_video_transcript(self.video.pk))
        self.video.refresh_from_db()
        self.assertEqual(self.video.transcript, 'Existing AI context')
        self.assertEqual(self.video.transcript_status, 'unavailable')
