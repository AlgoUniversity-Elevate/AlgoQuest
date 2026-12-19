# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Indexing pipeline that chunks and embeds course material into KnowledgeChunk."""
from dataclasses import dataclass

from django.db import transaction

from ai_gateway.services import generate_embeddings
from cohorts.models import Cohort
from curriculum.models import Lesson, VideoNote
from curriculum.transcripts import parse_timestamped_transcript
from knowledge_base.models import KnowledgeBaseArticle

from .chunking import ChunkDraft, chunk_markdown, chunk_text, chunk_transcript_segments
from .models import KnowledgeChunk

EMBED_BATCH_SIZE = 32


@dataclass
class IndexStats:
    created: int = 0
    updated: int = 0
    skipped: int = 0
    deleted: int = 0

    def __iadd__(self, other: 'IndexStats') -> 'IndexStats':
        self.created += other.created
        self.updated += other.updated
        self.skipped += other.skipped
        self.deleted += other.deleted
        return self


def _sync_source_chunks(
    *,
    cohort,
    batch_ids: list[int],
    owner=None,
    source_type: str,
    source_id: int,
    drafts: list[ChunkDraft],
    lesson=None,
    kb_article=None,
    base_metadata: dict | None = None,
    force: bool = False,
) -> IndexStats:
    """Upsert all chunks for one logical source and delete any leftover stale chunks."""
    stats = IndexStats()
    existing_by_idx = {
        chunk.chunk_index: chunk
        for chunk in KnowledgeChunk.objects.filter(
            source_type=source_type,
            source_id=source_id,
        ).prefetch_related('batches')
    }

    if not drafts:
        if existing_by_idx:
            deleted_count, _ = KnowledgeChunk.objects.filter(
                source_type=source_type,
                source_id=source_id,
            ).delete()
            stats.deleted += deleted_count
        return stats

    # Determine which chunks actually need fresh embeddings (hash changed or force=True)
    to_embed_indices: list[int] = []
    to_embed_texts: list[str] = []
    for idx, draft in enumerate(drafts):
        existing = existing_by_idx.get(idx)
        needs_embed = (
            force
            or existing is None
            or existing.content_hash != draft.content_hash
            or existing.embedding is None
        )
        if needs_embed:
            to_embed_indices.append(idx)
            to_embed_texts.append(f"{draft.title}\n\n{draft.content}")

    embeddings_by_idx: dict[int, list[float]] = {}
    for offset in range(0, len(to_embed_texts), EMBED_BATCH_SIZE):
        batch_texts = to_embed_texts[offset:offset + EMBED_BATCH_SIZE]
        batch_indices = to_embed_indices[offset:offset + EMBED_BATCH_SIZE]
        vectors = generate_embeddings(batch_texts, input_type='passage')
        for idx, vec in zip(batch_indices, vectors):
            embeddings_by_idx[idx] = vec

    with transaction.atomic():
        for idx, draft in enumerate(drafts):
            merged_meta = dict(base_metadata or {})
            if draft.metadata:
                merged_meta.update(draft.metadata)

            existing = existing_by_idx.get(idx)
            if existing is None:
                chunk = KnowledgeChunk.objects.create(
                    cohort=cohort,
                    owner=owner,
                    source_type=source_type,
                    source_id=source_id,
                    lesson=lesson,
                    kb_article=kb_article,
                    chunk_index=idx,
                    title=draft.title[:400],
                    content=draft.content,
                    content_hash=draft.content_hash,
                    start_seconds=draft.start_seconds,
                    end_seconds=draft.end_seconds,
                    metadata=merged_meta,
                    embedding=embeddings_by_idx[idx],
                )
                if batch_ids:
                    chunk.batches.set(batch_ids)
                stats.created += 1
            else:
                changed = idx in embeddings_by_idx or (
                    existing.cohort_id != cohort.id
                    or existing.owner_id != (owner.id if owner else None)
                    or existing.metadata != merged_meta
                )
                current_batch_ids = sorted(b.id for b in existing.batches.all())
                batches_changed = current_batch_ids != sorted(batch_ids)

                if changed:
                    existing.cohort = cohort
                    existing.owner = owner
                    existing.lesson = lesson
                    existing.kb_article = kb_article
                    existing.title = draft.title[:400]
                    existing.content = draft.content
                    existing.content_hash = draft.content_hash
                    existing.start_seconds = draft.start_seconds
                    existing.end_seconds = draft.end_seconds
                    existing.metadata = merged_meta
                    if idx in embeddings_by_idx:
                        existing.embedding = embeddings_by_idx[idx]
                    existing.save()
                    if batches_changed:
                        existing.batches.set(batch_ids)
                    stats.updated += 1
                elif batches_changed:
                    existing.batches.set(batch_ids)
                    stats.updated += 1
                else:
                    stats.skipped += 1

        # Delete any trailing chunks from an earlier longer version of this source
        stale_qs = KnowledgeChunk.objects.filter(
            source_type=source_type,
            source_id=source_id,
            chunk_index__gte=len(drafts),
        )
        stale_count = stale_qs.count()
        if stale_count:
            stale_qs.delete()
            stats.deleted += stale_count

    return stats


def _build_lesson_drafts(lesson: Lesson) -> list[ChunkDraft]:
    parts: list[str] = []
    if lesson.description and lesson.description.strip():
        parts.append(lesson.description.strip())

    notes_titles = [n.title.strip() for n in lesson.notes.all() if n.title and n.title.strip()]
    if notes_titles:
        parts.append("Attached lesson notes: " + "; ".join(notes_titles))

    for mcq in lesson.mcqs.all():
        mcq_block = f"Practice Question: {mcq.question.strip()}"
        if mcq.explanation and mcq.explanation.strip():
            mcq_block += f"\nExplanation: {mcq.explanation.strip()}"
        parts.append(mcq_block)

    if not parts:
        return []

    full_text = "\n\n".join(parts)
    return [
        ChunkDraft(content=piece, title=lesson.title)
        for piece in chunk_text(full_text)
    ]


def _build_transcript_drafts(lesson: Lesson, video) -> list[ChunkDraft]:
    if not video:
        return []
    segments = video.transcript_segments or []
    if not segments and video.transcript:
        segments = parse_timestamped_transcript(video.transcript)
    if segments:
        return chunk_transcript_segments(segments, base_title=f"{lesson.title} (Transcript)")
    if video.transcript and video.transcript.strip():
        return [
            ChunkDraft(content=piece, title=f"{lesson.title} (Transcript)")
            for piece in chunk_text(video.transcript)
        ]
    return []


def index_lesson(lesson: Lesson, *, force: bool = False) -> IndexStats:
    """Index a lesson's description/MCQs, video content notes, and timestamped transcript."""
    stats = IndexStats()
    module = lesson.module
    cohort = module.cohort
    batch_ids = list(module.batches.values_list('id', flat=True))
    is_visible = lesson.is_published and module.is_published

    video = getattr(lesson, 'video', None)
    base_meta = {
        'cohort_slug': cohort.slug,
        'module_id': module.id,
        'module_title': module.title,
        'lesson_id': lesson.id,
        'lesson_title': lesson.title,
        'video_url': video.effective_video_url if video else '',
    }

    lesson_drafts = _build_lesson_drafts(lesson) if is_visible else []
    stats += _sync_source_chunks(
        cohort=cohort,
        batch_ids=batch_ids,
        source_type=KnowledgeChunk.SOURCE_LESSON,
        source_id=lesson.id,
        drafts=lesson_drafts,
        lesson=lesson,
        base_metadata=base_meta,
        force=force,
    )

    video_notes_drafts: list[ChunkDraft] = []
    if is_visible and video and video.content_notes and video.content_notes.strip():
        video_notes_drafts = [
            ChunkDraft(content=piece, title=f"{lesson.title} (Video Notes)")
            for piece in chunk_text(video.content_notes)
        ]
    stats += _sync_source_chunks(
        cohort=cohort,
        batch_ids=batch_ids,
        source_type=KnowledgeChunk.SOURCE_VIDEO_NOTES,
        source_id=lesson.id,
        drafts=video_notes_drafts,
        lesson=lesson,
        base_metadata=base_meta,
        force=force,
    )

    transcript_drafts = _build_transcript_drafts(lesson, video) if is_visible else []
    stats += _sync_source_chunks(
        cohort=cohort,
        batch_ids=batch_ids,
        source_type=KnowledgeChunk.SOURCE_TRANSCRIPT,
        source_id=lesson.id,
        drafts=transcript_drafts,
        lesson=lesson,
        base_metadata=base_meta,
        force=force,
    )

    return stats


def index_kb_article(article: KnowledgeBaseArticle, *, force: bool = False) -> IndexStats:
    """Index a Knowledge Base article scoped strictly to its Cohort (cohort-wide)."""
    section = article.section
    kb = section.knowledge_base
    cohort = kb.cohort
    is_visible = article.is_published and section.is_active and kb.is_active

    drafts = chunk_markdown(article.content, base_title=article.title) if is_visible else []
    base_meta = {
        'cohort_slug': cohort.slug,
        'kb_section_id': section.id,
        'kb_section_title': section.title,
        'kb_article_id': article.id,
        'kb_article_title': article.title,
    }
    return _sync_source_chunks(
        cohort=cohort,
        batch_ids=[],
        source_type=KnowledgeChunk.SOURCE_KB_ARTICLE,
        source_id=article.id,
        drafts=drafts,
        kb_article=article,
        base_metadata=base_meta,
        force=force,
    )


def index_video_note(note: VideoNote, *, force: bool = False) -> IndexStats:
    """Index a personal student VideoNote, scoped strictly to that owner + cohort + batch."""
    lesson = note.lesson
    module = lesson.module
    batch_ids = list(module.batches.values_list('id', flat=True))
    is_visible = bool(note.content and note.content.strip()) and lesson.is_published and module.is_published

    drafts = []
    if is_visible:
        for piece in chunk_text(note.content):
            drafts.append(
                ChunkDraft(
                    content=piece,
                    title=f"My Note — {lesson.title}",
                    start_seconds=float(note.timestamp),
                    end_seconds=float(note.timestamp),
                )
            )

    video = getattr(lesson, 'video', None)
    base_meta = {
        'cohort_slug': note.cohort.slug,
        'lesson_id': lesson.id,
        'lesson_title': lesson.title,
        'video_url': video.effective_video_url if video else '',
    }
    return _sync_source_chunks(
        cohort=note.cohort,
        batch_ids=batch_ids,
        owner=note.user,
        source_type=KnowledgeChunk.SOURCE_STUDENT_NOTE,
        source_id=note.id,
        drafts=drafts,
        lesson=lesson,
        base_metadata=base_meta,
        force=force,
    )


def index_cohort(
    cohort: Cohort,
    *,
    force: bool = False,
    include_student_notes: bool = True,
) -> IndexStats:
    """Index all lessons, KB articles, and optionally student video notes for a cohort."""
    stats = IndexStats()

    lessons = (
        Lesson.objects.filter(module__cohort=cohort)
        .select_related('module', 'module__cohort', 'video')
        .prefetch_related('module__batches', 'notes', 'mcqs')
    )
    for lesson in lessons:
        stats += index_lesson(lesson, force=force)

    articles = KnowledgeBaseArticle.objects.filter(
        section__knowledge_base__cohort=cohort
    ).select_related('section', 'section__knowledge_base', 'section__knowledge_base__cohort')
    for article in articles:
        stats += index_kb_article(article, force=force)

    if include_student_notes:
        notes = VideoNote.objects.filter(cohort=cohort).select_related(
            'user', 'cohort', 'lesson', 'lesson__module', 'lesson__video'
        ).prefetch_related('lesson__module__batches')
        for note in notes:
            stats += index_video_note(note, force=force)

    return stats


def index_all_cohorts(*, force: bool = False, include_student_notes: bool = True) -> IndexStats:
    stats = IndexStats()
    for cohort in Cohort.objects.filter(is_active=True):
        stats += index_cohort(cohort, force=force, include_student_notes=include_student_notes)
    return stats
