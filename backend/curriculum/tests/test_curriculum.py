from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, RequestFactory
from rest_framework import status
from rest_framework.test import APITestCase

from curriculum.models import Notes, Video
from curriculum.serializers import _absolute_url
from test_support.factories import (
    create_cohort,
    create_enrollment,
    create_lesson,
    create_module,
    create_notes,
    create_user,
    create_video,
)


class VideoModelTests(TestCase):
    def test_effective_video_url_prefers_file(self):
        lesson = create_lesson(create_module(create_cohort()))
        video = Video.objects.create(
            lesson=lesson,
            title='Test',
            video_url='https://example.com/url.mp4',
            video_file=SimpleUploadedFile('v.mp4', b'content', content_type='video/mp4'),
        )
        self.assertTrue(video.effective_video_url.endswith('.mp4'))

    def test_effective_video_url_falls_back_to_url(self):
        lesson = create_lesson(create_module(create_cohort()))
        video = create_video(lesson, video_url='https://example.com/stream.mp4')
        self.assertEqual(video.effective_video_url, 'https://example.com/stream.mp4')

    def test_duration_display(self):
        lesson = create_lesson(create_module(create_cohort()))
        video = create_video(lesson, duration_seconds=3661)
        self.assertEqual(video.duration_display, '1:01:01')

    def test_duration_display_zero(self):
        lesson = create_lesson(create_module(create_cohort()))
        video = create_video(lesson, duration_seconds=0)
        self.assertEqual(video.duration_display, '0:00:00')


class NotesModelTests(TestCase):
    def test_effective_file_url_prefers_upload(self):
        lesson = create_lesson(create_module(create_cohort()))
        notes = Notes.objects.create(
            lesson=lesson,
            title='Notes',
            file_url='https://example.com/remote.pdf',
            file=SimpleUploadedFile('n.pdf', b'pdf', content_type='application/pdf'),
        )
        self.assertTrue(notes.effective_file_url.endswith('.pdf'))

    def test_file_size_display_bytes(self):
        lesson = create_lesson(create_module(create_cohort()))
        notes = create_notes(lesson, file_size_bytes=512)
        self.assertEqual(notes.file_size_display, '512 B')

    def test_file_size_display_kilobytes(self):
        lesson = create_lesson(create_module(create_cohort()))
        notes = create_notes(lesson, file_size_bytes=2048)
        self.assertEqual(notes.file_size_display, '2.0 KB')

    def test_file_size_display_megabytes(self):
        lesson = create_lesson(create_module(create_cohort()))
        notes = create_notes(lesson, file_size_bytes=2 * 1024 * 1024)
        self.assertEqual(notes.file_size_display, '2.0 MB')


class AbsoluteUrlTests(TestCase):
    def test_relative_media_url_becomes_absolute(self):
        factory = RequestFactory()
        request = factory.get('/')
        result = _absolute_url('/media/videos/test.mp4', {'request': request})
        self.assertTrue(result.endswith('/media/videos/test.mp4'))

    def test_absolute_url_unchanged(self):
        url = 'https://cdn.example.com/video.mp4'
        self.assertEqual(_absolute_url(url, None), url)

    def test_empty_url_returns_empty(self):
        self.assertEqual(_absolute_url('', None), '')


class CurriculumViewTests(APITestCase):
    def setUp(self):
        self.cohort = create_cohort(slug='curriculum-cohort')
        self.module = create_module(self.cohort)
        self.lesson = create_lesson(self.module, is_free_preview=False)
        self.user = create_user()

    def test_curriculum_detail_404_unknown_slug(self):
        response = self.client.get('/api/curriculum/unknown-slug')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_lesson_detail_forbidden_without_enrollment(self):
        response = self.client.get(
            f'/api/curriculum/curriculum-cohort/lesson/{self.lesson.id}'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_free_preview_accessible_without_enrollment(self):
        preview = create_lesson(self.module, order=2, is_free_preview=True, title='Preview')
        response = self.client.get(
            f'/api/curriculum/curriculum-cohort/lesson/{preview.id}'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_enrolled_user_can_access_lesson(self):
        create_enrollment(self.user, self.cohort)
        self.client.force_authenticate(user=self.user)
        response = self.client.get(
            f'/api/curriculum/curriculum-cohort/lesson/{self.lesson.id}'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
