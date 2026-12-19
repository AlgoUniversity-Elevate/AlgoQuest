# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import mutagen
import yt_dlp
import datetime
import logging
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.utils import timezone
from django.db import models

logger = logging.getLogger(__name__)



class Module(models.Model):
    cohort = models.ForeignKey(
        'cohorts.Cohort',
        on_delete=models.CASCADE,
        related_name='modules'
    )
    batches = models.ManyToManyField(
        'batches.Batch',
        blank=True,
        related_name='modules',
        help_text='Leave blank for cohort-wide content visible to all enrolled students. Select one or more batches to restrict this module to those batches only.'
    )
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.cohort.name} — Module {self.order}: {self.title}"


class Lesson(models.Model):
    LESSON_TYPE_CHOICES = [
        ('video', 'Video'),
        ('notes', 'Notes'),
        ('mcq', 'MCQ'),
        ('mixed', 'Mixed'),
    ]

    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='lessons')
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)
    lesson_type = models.CharField(max_length=10, choices=LESSON_TYPE_CHOICES, default='video')
    is_published = models.BooleanField(default=False)
    is_free_preview = models.BooleanField(default=False)
    estimated_duration_seconds = models.PositiveIntegerField(
        default=0,
        help_text="Estimated duration in seconds (e.g., 300 for 5 mins). For videos, this can be synced with the video duration."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order']
        unique_together = ('module', 'order')

    
    def update_estimated_duration(self, save=True):
        total = 0
        if hasattr(self, 'video') and self.video.duration_seconds:
            total += self.video.duration_seconds
        if self.pk:
            total += self.mcqs.count() * 120
        if self.lesson_type == 'notes' and total == 0:
            total = 300
            
        if self.estimated_duration_seconds != total:
            self.estimated_duration_seconds = total
            if save and self.pk:
                self.save(update_fields=['estimated_duration_seconds'])

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new:
            self.update_estimated_duration(save=True)
    def __str__(self):
        return f"{self.module.title} — Lesson {self.order}: {self.title}"


class Video(models.Model):
    PROVIDER_CHOICES = [
        ('bunny', 'Bunny.net'),
        ('cloudflare', 'Cloudflare Stream'),
        ('mux', 'Mux'),
        ('other', 'Other / YouTube / Direct MP4'),
    ]

    lesson = models.OneToOneField(Lesson, on_delete=models.CASCADE, related_name='video')
    title = models.CharField(max_length=300)
    instructor = models.ForeignKey(
        'content.Instructor',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='videos',
        help_text="Pick an existing instructor. If not listed, leave blank and fill 'Instructor name' below."
    )
    instructor_name_override = models.CharField(
        max_length=200,
        blank=True,
        help_text="Fallback instructor name shown when the instructor above is not selected."
    )
    video_url = models.URLField(
        blank=True,
        help_text="Paste a YouTube link, HLS stream URL, or direct MP4 URL. Leave blank if uploading a file below."
    )
    video_file = models.FileField(
        upload_to='videos/',
        null=True,
        blank=True,
        help_text="Upload an MP4 directly. Uploaded file takes priority over the URL above if both are filled."
    )
    content_notes = models.TextField(
        blank=True,
        default='',
        help_text=(
            "What this video covers — a short description, then bullet points ('- ') "
            "of the key topics/concepts. Used as context for AI flashcard/quiz "
            "generation, especially for lessons with no other description or notes. "
            "Fill this in for every video — it's the most reliable content source, "
            "unlike auto-fetched captions which aren't always available."
        ),
    )
    thumbnail_url = models.URLField(blank=True)
    duration_seconds = models.PositiveIntegerField(
        default=0,
        help_text=(
            "Video length in seconds — e.g. 312 = 5 min 12 sec. "
            "This is shown as a duration badge (5:12) next to the lesson in the sidebar. "
            "Enter 0 if you don't know yet; you can update it later."
        )
    )
    provider = models.CharField(
        max_length=20,
        choices=PROVIDER_CHOICES,
        default='other',
        help_text=(
            "Bunny.net / Cloudflare Stream / Mux = paid CDN video hosts that serve HLS streams "
            "(faster, adaptive quality — used in Phase 4). "
            "Other = YouTube links, direct MP4 files, or anything else. "
            "For now, select 'Other' unless you're using a dedicated CDN."
        )
    )
    provider_video_id = models.CharField(
        max_length=255,
        blank=True,
        help_text=(
            "The video's ID on the CDN platform — e.g. the Bunny GUID or Mux playback ID. "
            "Not needed for YouTube or direct MP4 URLs. Used in Phase 4 to build HLS player URLs automatically."
        )
    )
    transcript = models.TextField(
        blank=True,
        default='',
        help_text=(
            "Auto-fetched from YouTube captions the first time AI flashcards/quiz "
            "generation runs on this lesson — used as extra context for the AI so "
            "video-only lessons (no manual notes/description) can still generate. "
            "Leave blank; this is populated automatically."
        ),
    )
    transcript_fetched_at = models.DateTimeField(null=True, blank=True)
    transcript_file = models.FileField(
        upload_to='transcripts/', blank=True, validators=[FileExtensionValidator(['vtt'])],
        help_text='Optional WebVTT (.vtt) captions for this video.',
    )
    transcript_vtt = models.TextField(blank=True, default='', editable=False)
    transcript_status = models.CharField(
        max_length=16, default='pending', editable=False,
        choices=[(value, value.title()) for value in
                 ('pending', 'processing', 'ready', 'unavailable', 'failed')],
    )
    transcript_started_at = models.DateTimeField(null=True, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


    def save(self, *args, **kwargs):
        from .transcripts import parse_vtt

        fields = kwargs.get('update_fields')
        source_fields = {'video_url', 'video_file', 'transcript_file'}
        if fields is None or source_fields.intersection(fields):
            previous = None
            if self.pk:
                previous = type(self).objects.filter(pk=self.pk).values(
                    'video_url', 'video_file', 'transcript_file'
                ).first()
            upload = self.transcript_file and not self.transcript_file._committed
            changed = previous and any(
                str(getattr(self, key) or '') != (previous[key] or '') for key in source_fields
            )
            if upload:
                stream = self.transcript_file
                stream.seek(0)
                try:
                    raw = stream.read().decode('utf-8-sig')
                except UnicodeDecodeError as exc:
                    raise ValidationError('WebVTT must be UTF-8 encoded.') from exc
                finally:
                    stream.seek(0)
                cues = parse_vtt(raw)
                if not cues:
                    raise ValidationError('Provide a WebVTT file with valid timestamped cues.')
                self.transcript_vtt = raw
                self.transcript = ' '.join(cue['text'] for cue in cues)
                self.transcript_status = 'ready'
                self.transcript_fetched_at = timezone.now()
                self.transcript_started_at = None
            elif changed:
                if previous and (self.video_url != previous['video_url'] or
                                 str(self.video_file or '') != (previous['video_file'] or '')):
                    self.transcript_file = ''
                self.transcript_vtt = self.transcript = ''
                self.transcript_status = 'pending'
                self.transcript_fetched_at = self.transcript_started_at = None
            if (upload or changed) and fields is not None:
                kwargs['update_fields'] = set(fields) | {
                    'transcript_vtt', 'transcript', 'transcript_status',
                    'transcript_fetched_at', 'transcript_started_at', 'transcript_file',
                }
        # Extract duration before saving if it is 0
        if not self.duration_seconds or self.duration_seconds == 0:
            try:
                # 1. Check local file upload
                if self.video_file:
                    self.video_file.open()
                    audio_info = mutagen.File(self.video_file, easy=True)
                    if audio_info and audio_info.info:
                        self.duration_seconds = int(audio_info.info.length)
                # 2. Check YouTube URL
                elif self.video_url and ('youtube.com' in self.video_url or 'youtu.be' in self.video_url):
                    ydl_opts = {'quiet': True, 'no_warnings': True}
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        info_dict = ydl.extract_info(self.video_url, download=False)
                        if info_dict and 'duration' in info_dict:
                            self.duration_seconds = int(info_dict['duration'])
            except Exception as e:
                logger.warning(f"Failed to extract video duration for {self.video_url or self.video_file}: {e}")
                

        super().save(*args, **kwargs)
        # Sync duration back to the lesson
        if self.lesson:
            self.lesson.update_estimated_duration(save=True)

    @property
    def effective_video_url(self):
        """Returns uploaded file URL if available, otherwise the manually entered URL."""
        if self.video_file:
            return self.video_file.url
        return self.video_url

    @property
    def duration_display(self):
        hours = self.duration_seconds // 3600
        minutes = (self.duration_seconds % 3600) // 60
        seconds = self.duration_seconds % 60
        return f"{hours}:{minutes:02d}:{seconds:02d}"

    def __str__(self):
        return f"Video: {self.title}"


class Notes(models.Model):
    FILE_TYPE_CHOICES = [
        ('pdf', 'PDF'),
        ('doc', 'DOC'),
        ('docx', 'DOCX'),
        ('ppt', 'PPT'),
        ('pptx', 'PPTX'),
        ('other', 'Other'),
    ]

    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='notes')
    title = models.CharField(max_length=300)
    file_url = models.URLField(
        blank=True,
        help_text="URL to a PDF/doc hosted on S3 or a CDN. Leave blank if uploading a file below."
    )
    file = models.FileField(
        upload_to='notes/',
        null=True,
        blank=True,
        help_text="Upload a file directly. Uploaded file takes priority over the URL above if both are filled."
    )
    file_type = models.CharField(max_length=10, choices=FILE_TYPE_CHOICES, default='pdf')
    file_size_bytes = models.PositiveIntegerField(default=0)
    allow_download = models.BooleanField(
        default=True,
        help_text="Allow students to download this file. Uncheck to make it view-only."
    )
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order']
        verbose_name = 'Notes'
        verbose_name_plural = 'Notes'

    @property
    def effective_file_url(self):
        """Returns uploaded file URL if available, otherwise the manually entered URL."""
        if self.file:
            return self.file.url
        return self.file_url

    @property
    def file_size_display(self):
        size = self.file_size_bytes
        for unit in ('B', 'KB', 'MB', 'GB'):
            if size < 1024:
                return f"{size:.1f} {unit}" if unit != 'B' else f"{size} {unit}"
            size /= 1024
        return f"{size:.1f} TB"

    def __str__(self):
        return f"Notes: {self.title}"


class MCQ(models.Model):
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='mcqs')
    question = models.TextField()
    options = models.JSONField(default=list)
    correct_answer = models.PositiveIntegerField(
        help_text="0 = Option A, 1 = Option B, 2 = Option C, 3 = Option D"
    )
    explanation = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"MCQ: {self.question[:60]}..."


class HTMLEmbed(models.Model):
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='embeds')
    title = models.CharField(
        max_length=300,
        blank=True,
        help_text="Optional label shown above the embed (e.g. 'Interactive Demo', 'Coding Exercise')."
    )
    embed_html = models.TextField(
        help_text=(
            "Paste raw HTML here — an <iframe> snippet, a CodeSandbox embed, a Figma frame, "
            "a Loom video, a Google Form, etc. The HTML is rendered as-is inside the lesson."
        )
    )
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order']
        verbose_name = 'HTML Embed'
        verbose_name_plural = 'HTML Embeds'

    def __str__(self):
        label = self.title or f"Embed #{self.pk}"
        return f"{label} — {self.lesson.title}"


class ContentEvent(models.Model):
    EVENT_TYPE_CHOICES = [
        ('video', 'Video'),
        ('notes', 'Notes'),
        ('quiz', 'Quiz'),
    ]

    cohort = models.ForeignKey(
        'cohorts.Cohort',
        on_delete=models.CASCADE,
        related_name='content_events',
    )
    batch = models.ForeignKey(
        'batches.Batch',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='content_events',
        help_text='Null = cohort-wide event visible to all enrolled students.',
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name='content_events',
    )
    event_type = models.CharField(max_length=10, choices=EVENT_TYPE_CHOICES)
    title = models.CharField(max_length=400)
    date = models.DateField(default=datetime.date.today)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']
        unique_together = ('lesson', 'event_type')

    def __str__(self):
        return f"{self.get_event_type_display()} — {self.title} ({self.date})"


class LessonPost(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='lesson_posts'
    )
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='posts')
    content = models.TextField()
    edit_count = models.PositiveSmallIntegerField(
        default=0,
        help_text='Number of times this post has been edited (max 2).'
    )
    is_pinned = models.BooleanField(default=False)
    upvoted_by = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='upvoted_posts'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_pinned', '-created_at']

    def __str__(self):
        return f"Post by {self.user} on {self.lesson.title}"


class LessonReply(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='lesson_replies'
    )
    post = models.ForeignKey(LessonPost, on_delete=models.CASCADE, related_name='replies')
    content = models.TextField()
    edit_count = models.PositiveSmallIntegerField(
        default=0,
        help_text='Number of times this reply has been edited (max 2).'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Reply by {self.user} on post {self.post_id}"


class VideoNote(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='video_notes'
    )
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='video_notes')
    cohort = models.ForeignKey(
        'cohorts.Cohort',
        on_delete=models.CASCADE,
        related_name='video_notes'
    )
    content = models.TextField()
    timestamp = models.FloatField(help_text="Video position in seconds, e.g. 142.3")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"Note by {self.user} at {self.timestamp:.0f}s on {self.lesson.title}"
class Flashcard(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='flashcards'
    )
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='flashcards')
    front = models.TextField(help_text="The question, concept, or term")
    back = models.TextField(help_text="The answer or definition")
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'created_at']

    def __str__(self):
        return f"Flashcard for {self.lesson.title}: {self.front[:50]}"


# ==============================================================================
# AI QUIZ GENERATOR MODELS
# ==============================================================================

class GeneratedQuizQuestion(models.Model):
    """
    Stores AI-generated quiz questions specific to a User and a Lesson.
    - Deduplication: Ensures questions are generated once per user/lesson.
    - Security: The correct_answer and explanation are stored on the backend 
      and hidden from the initial API response until the student submits their attempt.
    """
    QUESTION_TYPE_CHOICES = [
        ('mcq', 'Multiple Choice'),
        ('true_false', 'True/False'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='generated_quiz_questions',
        help_text="The student for whom this quiz was generated"
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name='generated_quiz_questions',
        help_text="The lesson content analyzed by AI to create this question"
    )
    question = models.TextField(help_text="The question text generated by AI")
    question_type = models.CharField(
        max_length=20, 
        choices=QUESTION_TYPE_CHOICES, 
        default='mcq',
        help_text="Type of question: mcq (4 options) or true_false (2 options)"
    )
    options = models.JSONField(default=list, help_text="List of answer choices")
    correct_answer = models.PositiveIntegerField(help_text="Zero-based index of the correct option (hidden on frontend until submission)")
    explanation = models.TextField(help_text="Detailed explanation of the correct answer")
    order = models.PositiveIntegerField(default=0, help_text="Display order of the question in the quiz")
    generated_at = models.DateTimeField(auto_now_add=True)
    difficulty = models.CharField(max_length=20, default='medium', blank=True)
    version = models.CharField(max_length=20, blank=True)

    class Meta:
        ordering = ['order', 'generated_at']
        constraints = [
            # Prevents duplicate question order per user/lesson combination
            models.UniqueConstraint(
                fields=['user', 'lesson', 'order'],
                name='unique_generated_quiz_question_order'
            )
        ]

    def __str__(self):
        return f"Quiz Q for {self.lesson.title}: {self.question[:50]}"


class GeneratedQuizAttempt(models.Model):
    """
    Records student quiz submissions and scores per user and lesson.
    - Analytics & Retakes: Allows tracking score progression over time across retakes.
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='generated_quiz_attempts'
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name='generated_quiz_attempts'
    )
    score = models.IntegerField(help_text="Number of questions answered correctly")
    total_questions = models.IntegerField(help_text="Total number of questions in the quiz")
    attempted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-attempted_at']

    def __str__(self):
        return f"Attempt by {self.user} on {self.lesson.title} - Score: {self.score}/{self.total_questions}"
