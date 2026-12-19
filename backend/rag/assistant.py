# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Grounded RAG Lesson Assistant: prompt building, citation verification, timestamp links, and refusal."""
import re
from dataclasses import dataclass, field
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from ai_gateway.services import generate_completion
from curriculum.transcripts import format_timestamp, is_youtube_url

from .models import KnowledgeChunk
from .retriever import RetrievedChunk, retrieve_chunks

_CITATION_RE = re.compile(r'\[(\d+)\]')
_REFUSAL_PREFIX = 'OUT_OF_SCOPE:'

DEFAULT_REFUSAL_MESSAGE = (
    "I can only answer questions grounded in your enrolled course materials "
    "(lessons, transcripts, notes, and knowledge base). I couldn't find relevant "
    "material in this cohort to answer that question."
)

SYSTEM_PROMPT = (
    "You are AlgoQuest's Grounded Lesson Assistant. Answer the student's question "
    "STRICTLY and EXCLUSIVELY using the numbered course excerpts provided below.\n\n"
    "Hard rules:\n"
    "1. NEVER use outside knowledge or invent facts not explicitly supported by the excerpts.\n"
    "2. Cite every factual claim inline using the excerpt number in brackets, e.g. [1] or [1][2].\n"
    "3. When citing a transcript or timestamped note excerpt, mention its timestamp (e.g., at 02:15 [1]).\n"
    "4. If the provided excerpts do NOT contain enough information to answer the question, "
    "you MUST refuse by starting your response with `OUT_OF_SCOPE:` followed by one brief sentence "
    "explaining that the topic is not covered in the available course materials.\n"
    "5. Keep your answer clear, accurate, and concise."
)


@dataclass
class AssistantResponse:
    answer: str
    citations: list[dict] = field(default_factory=list)
    grounded: bool = False
    refused: bool = False
    refusal_reason: str = ''
    retrieved_count: int = 0

    def to_dict(self) -> dict:
        return {
            'answer': self.answer,
            'citations': self.citations,
            'grounded': self.grounded,
            'refused': self.refused,
            'refusal_reason': self.refusal_reason,
            'retrieved_count': self.retrieved_count,
        }


def _append_query_param(url: str, key: str, value: str) -> str:
    parsed = urlparse(url)
    query = dict(parse_qsl(parsed.query))
    query[key] = value
    return urlunparse(parsed._replace(query=urlencode(query)))


def build_citation(index: int, retrieved: RetrievedChunk) -> dict:
    """Build a structured citation dict with clickable lesson/KB and timestamp links."""
    chunk = retrieved.chunk
    meta = chunk.metadata or {}
    cohort_slug = meta.get('cohort_slug') or chunk.cohort.slug

    ts_seconds = int(round(chunk.start_seconds)) if chunk.start_seconds is not None else None
    ts_display = format_timestamp(ts_seconds) if ts_seconds is not None else ''

    url = ''
    if chunk.source_type == KnowledgeChunk.SOURCE_KB_ARTICLE and chunk.kb_article_id:
        url = f"/cohort/{cohort_slug}/knowledge-base?article={chunk.kb_article_id}"
    elif chunk.lesson_id:
        url = f"/cohort/{cohort_slug}/curriculum?lesson={chunk.lesson_id}"
        if ts_seconds is not None:
            url += f"&t={ts_seconds}"

    video_timestamp_url = ''
    video_url = meta.get('video_url', '')
    if video_url and ts_seconds is not None and is_youtube_url(video_url):
        video_timestamp_url = _append_query_param(video_url, 't', f'{ts_seconds}s')

    snippet = chunk.content.strip().replace('\n', ' ')
    if len(snippet) > 240:
        snippet = snippet[:237].rstrip() + '...'

    return {
        'index': index,
        'chunk_id': chunk.id,
        'source_type': chunk.source_type,
        'title': chunk.title,
        'snippet': snippet,
        'score': round(float(retrieved.score), 4),
        'lesson_id': chunk.lesson_id,
        'kb_article_id': chunk.kb_article_id,
        'timestamp_seconds': ts_seconds,
        'timestamp_display': ts_display,
        'url': url,
        'video_timestamp_url': video_timestamp_url,
    }


def _format_context_block(retrieved: list[RetrievedChunk]) -> str:
    blocks = []
    for idx, item in enumerate(retrieved, start=1):
        chunk = item.chunk
        header = f"[{idx}] ({chunk.get_source_type_display()}) {chunk.title}"
        if chunk.start_seconds is not None:
            header += f" @ {format_timestamp(chunk.start_seconds)}"
        blocks.append(f"{header}\n{chunk.content.strip()}")
    return '\n\n---\n\n'.join(blocks)


def _extract_valid_citation_indices(answer_text: str, max_index: int) -> list[int]:
    seen = set()
    ordered = []
    for match in _CITATION_RE.finditer(answer_text or ''):
        idx = int(match.group(1))
        if 1 <= idx <= max_index and idx not in seen:
            seen.add(idx)
            ordered.append(idx)
    return ordered


def answer_question(
    question: str,
    *,
    cohort,
    user,
    batch=None,
    lesson_id: int | None = None,
    strict_lesson: bool = False,
    top_k: int | None = None,
    min_similarity: float | None = None,
    completion_fn=None,
) -> AssistantResponse:
    """Run scoped retrieval, generate a grounded answer, verify citations, or refuse out-of-scope."""
    retrieved = retrieve_chunks(
        question,
        cohort=cohort,
        user=user,
        batch=batch,
        lesson_id=lesson_id,
        strict_lesson=strict_lesson,
        top_k=top_k,
        min_similarity=min_similarity,
    )

    if not retrieved:
        return AssistantResponse(
            answer=DEFAULT_REFUSAL_MESSAGE,
            citations=[],
            grounded=False,
            refused=True,
            refusal_reason='no_relevant_context',
            retrieved_count=0,
        )

    context_block = _format_context_block(retrieved)
    messages = [
        {'role': 'system', 'content': SYSTEM_PROMPT},
        {
            'role': 'user',
            'content': (
                f"Course Excerpts:\n\n{context_block}\n\n"
                f"Student Question:\n{question.strip()}"
            ),
        },
    ]

    llm_call = completion_fn or generate_completion
    raw_reply = (llm_call(messages) or '').strip()

    if not raw_reply or raw_reply.upper().startswith(_REFUSAL_PREFIX):
        cleaned_refusal = raw_reply[len(_REFUSAL_PREFIX):].strip() if raw_reply.upper().startswith(_REFUSAL_PREFIX) else ''
        return AssistantResponse(
            answer=cleaned_refusal or DEFAULT_REFUSAL_MESSAGE,
            citations=[],
            grounded=False,
            refused=True,
            refusal_reason='out_of_scope',
            retrieved_count=len(retrieved),
        )

    cited_indices = _extract_valid_citation_indices(raw_reply, len(retrieved))
    if not cited_indices:
        # Refuse rather than returning an uncited (potentially hallucinated) answer
        return AssistantResponse(
            answer=DEFAULT_REFUSAL_MESSAGE,
            citations=[],
            grounded=False,
            refused=True,
            refusal_reason='missing_citations',
            retrieved_count=len(retrieved),
        )

    citations = [build_citation(idx, retrieved[idx - 1]) for idx in cited_indices]
    return AssistantResponse(
        answer=raw_reply,
        citations=citations,
        grounded=True,
        refused=False,
        refusal_reason='',
        retrieved_count=len(retrieved),
    )
