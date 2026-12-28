# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.conf import settings
from django.db import models

from .fields import VectorField


class KnowledgeChunk(models.Model):
    """A single indexed chunk of course material for RAG retrieval.

    Access scoping is enforced at the row level:
    - ``cohort``: every chunk belongs to exactly one Cohort (zero cross-cohort leakage).
    - ``batches``: mirrors ``Module.batches``. Empty means cohort-wide (visible to all
      enrolled students in ``cohort``). Non-empty means visible ONLY to students in one
      of those batches (zero cross-batch leakage).
    - ``owner``: ``None`` for shared course material; set to a specific ``User`` for
      personal ``VideoNote`` entries (zero cross-user leakage).
    """

    SOURCE_LESSON = 'lesson'
    SOURCE_VIDEO_NOTES = 'video_notes'
    SOURCE_TRANSCRIPT = 'transcript'
    SOURCE_KB_ARTICLE = 'kb_article'
    SOURCE_STUDENT_NOTE = 'student_note'

    SOURCE_TYPE_CHOICES = [
        (SOURCE_LESSON, 'Lesson'),
        (SOURCE_VIDEO_NOTES, 'Video Content Notes'),
        (SOURCE_TRANSCRIPT, 'Video Transcript'),
        (SOURCE_KB_ARTICLE, 'Knowledge Base Article'),
        (SOURCE_STUDENT_NOTE, 'Student Video Note'),
    ]

    cohort = models.ForeignKey(
        'cohorts.Cohort',
        on_delete=models.CASCADE,
        related_name='rag_chunks',
        db_index=True,
    )
    batches = models.ManyToManyField(
        'batches.Batch',
        blank=True,
        related_name='rag_chunks',
        help_text='Blank = cohort-wide. Non-empty = restricted strictly to these batches.',
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='rag_chunks',
        help_text='Null for shared course material; set for private student notes.',
    )

    source_type = models.CharField(max_length=24, choices=SOURCE_TYPE_CHOICES, db_index=True)
    source_id = models.PositiveBigIntegerField(db_index=True)
    lesson = models.ForeignKey(
        'curriculum.Lesson',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='rag_chunks',
    )
    kb_article = models.ForeignKey(
        'knowledge_base.KnowledgeBaseArticle',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='rag_chunks',
    )

    chunk_index = models.PositiveIntegerField(default=0)
    title = models.CharField(max_length=400)
    content = models.TextField()
    content_hash = models.CharField(max_length=64, db_index=True)

    start_seconds = models.FloatField(
        null=True,
        blank=True,
        help_text='Start timestamp in seconds for transcript or video-note chunks.',
    )
    end_seconds = models.FloatField(
        null=True,
        blank=True,
        help_text='End timestamp in seconds for transcript chunks.',
    )
    metadata = models.JSONField(default=dict, blank=True)

    embedding = VectorField(
        dimensions=getattr(settings, 'RAG_EMBEDDING_DIMENSION', 1024),
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'rag_knowledge_chunks'
        ordering = ['source_type', 'source_id', 'chunk_index']
        constraints = [
            models.UniqueConstraint(
                fields=['source_type', 'source_id', 'chunk_index'],
                name='unique_rag_chunk_per_source',
            ),
        ]
        indexes = [
            models.Index(fields=['cohort', 'source_type'], name='rag_chunk_cohort_src_idx'),
            models.Index(fields=['cohort', 'owner'], name='rag_chunk_cohort_owner_idx'),
        ]

    def __str__(self):
        return f"[{self.source_type}] {self.title} (#{self.chunk_index})"
