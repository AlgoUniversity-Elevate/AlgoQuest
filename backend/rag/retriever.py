# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Cohort-, batch-, and user-scoped vector retrieval over KnowledgeChunk."""
import math
from dataclasses import dataclass

from django.conf import settings
from django.db import connection
from django.db.models import Q

from ai_gateway.services import generate_embeddings

from .fields import format_vector_literal, pgvector_is_enabled
from .models import KnowledgeChunk


@dataclass(frozen=True)
class RetrievedChunk:
    chunk: KnowledgeChunk
    score: float


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute exact cosine similarity between two equal-length float vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = 0.0
    norm_a = 0.0
    norm_b = 0.0
    for x, y in zip(a, b):
        dot += x * y
        norm_a += x * x
        norm_b += y * y
    denom = math.sqrt(norm_a) * math.sqrt(norm_b)
    if denom == 0.0:
        return 0.0
    return dot / denom


def build_scoped_queryset(*, cohort, user, batch=None, lesson_id: int | None = None, strict_lesson: bool = False):
    """Return ONLY the KnowledgeChunks a student is authorized to see.

    Enforces three hard isolation boundaries:
    1. Cohort boundary: ``cohort=cohort`` (no cross-cohort leakage).
    2. Batch boundary: cohort-wide chunks (``batches__isnull=True``) OR chunks
       assigned to the student's own ``batch`` (no cross-batch leakage).
    3. Owner boundary: shared course chunks (``owner__isnull=True``) OR the
       student's own private ``VideoNote`` chunks (no cross-user leakage).
    """
    batch_q = Q(batches__isnull=True)
    if batch is not None:
        batch_q |= Q(batches=batch)

    owner_q = Q(owner__isnull=True)
    if user is not None and getattr(user, 'is_authenticated', False):
        owner_q |= Q(owner=user)

    qs = (
        KnowledgeChunk.objects.filter(cohort=cohort, embedding__isnull=False)
        .filter(batch_q)
        .filter(owner_q)
        .select_related('cohort', 'lesson', 'lesson__module', 'kb_article', 'kb_article__section')
        .distinct()
    )

    if strict_lesson and lesson_id is not None:
        qs = qs.filter(lesson_id=lesson_id)

    return qs


def _retrieve_via_pgvector(
    scoped_qs,
    query_vec: list[float],
    *,
    top_k: int,
    min_similarity: float,
    lesson_id: int | None = None,
) -> list[RetrievedChunk]:
    """Use native PostgreSQL pgvector ``<=>`` cosine distance (backed by HNSW index)."""
    candidate_ids = list(scoped_qs.values_list('id', flat=True))
    if not candidate_ids:
        return []

    vec_literal = format_vector_literal(query_vec)
    # Fetch slightly more than top_k before optional lesson boost & threshold filter
    fetch_limit = max(top_k * 2, top_k)
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT id, 1.0 - (embedding <=> %s::vector) AS similarity
            FROM rag_knowledge_chunks
            WHERE id = ANY(%s)
              AND embedding IS NOT NULL
            ORDER BY embedding <=> %s::vector ASC
            LIMIT %s
            """,
            [vec_literal, candidate_ids, vec_literal, fetch_limit],
        )
        rows = cursor.fetchall()

    if not rows:
        return []

    sim_by_id = {row[0]: float(row[1]) for row in rows}
    chunks_by_id = {
        c.id: c
        for c in KnowledgeChunk.objects.filter(id__in=list(sim_by_id.keys())).select_related(
            'cohort', 'lesson', 'lesson__module', 'kb_article', 'kb_article__section'
        )
    }

    scored: list[RetrievedChunk] = []
    for chunk_id, sim in sim_by_id.items():
        if sim < min_similarity:
            continue
        chunk = chunks_by_id.get(chunk_id)
        if chunk is None:
            continue
        boosted = min(1.0, sim + 0.03) if (lesson_id and chunk.lesson_id == lesson_id) else sim
        scored.append(RetrievedChunk(chunk=chunk, score=boosted))

    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:top_k]


def _retrieve_via_python(
    scoped_qs,
    query_vec: list[float],
    *,
    top_k: int,
    min_similarity: float,
    lesson_id: int | None = None,
) -> list[RetrievedChunk]:
    """Exact cosine similarity fallback for SQLite or Postgres without pgvector."""
    scored: list[RetrievedChunk] = []
    for chunk in scoped_qs:
        emb = chunk.embedding
        if not emb:
            continue
        sim = cosine_similarity(query_vec, emb)
        if sim < min_similarity:
            continue
        boosted = min(1.0, sim + 0.03) if (lesson_id and chunk.lesson_id == lesson_id) else sim
        scored.append(RetrievedChunk(chunk=chunk, score=boosted))

    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:top_k]


def retrieve_chunks(
    query: str,
    *,
    cohort,
    user,
    batch=None,
    lesson_id: int | None = None,
    strict_lesson: bool = False,
    top_k: int | None = None,
    min_similarity: float | None = None,
) -> list[RetrievedChunk]:
    """Retrieve the top-k most relevant, authorized chunks for a student's question."""
    cleaned = (query or '').strip()
    if not cleaned:
        return []

    k = top_k if top_k is not None else getattr(settings, 'RAG_TOP_K', 6)
    threshold = (
        min_similarity
        if min_similarity is not None
        else getattr(settings, 'RAG_MIN_SIMILARITY_THRESHOLD', 0.28)
    )

    vectors = generate_embeddings([cleaned], input_type='query')
    if not vectors or not vectors[0]:
        return []
    query_vec = vectors[0]

    scoped_qs = build_scoped_queryset(
        cohort=cohort,
        user=user,
        batch=batch,
        lesson_id=lesson_id,
        strict_lesson=strict_lesson,
    )

    if pgvector_is_enabled(connection):
        return _retrieve_via_pgvector(
            scoped_qs,
            query_vec,
            top_k=k,
            min_similarity=threshold,
            lesson_id=lesson_id,
        )

    return _retrieve_via_python(
        scoped_qs,
        query_vec,
        top_k=k,
        min_similarity=threshold,
        lesson_id=lesson_id,
    )
