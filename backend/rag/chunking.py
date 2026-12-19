# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Text, Markdown, and timestamped-transcript chunking utilities for RAG."""
import hashlib
import re
from dataclasses import dataclass

DEFAULT_MAX_CHARS = 900
DEFAULT_OVERLAP_CHARS = 150

_HEADING_RE = re.compile(r'^(#{1,3})\s+(.+)$')
_SENTENCE_SPLIT_RE = re.compile(r'(?<=[.!?])\s+')


@dataclass(frozen=True)
class ChunkDraft:
    """An unpersisted chunk ready to be hashed, embedded, and saved."""

    content: str
    title: str
    start_seconds: float | None = None
    end_seconds: float | None = None
    metadata: dict | None = None

    @property
    def content_hash(self) -> str:
        payload = f"{self.title}\n{self.start_seconds}\n{self.end_seconds}\n{self.content}"
        return hashlib.sha256(payload.encode('utf-8')).hexdigest()


def chunk_text(
    text: str,
    *,
    max_chars: int = DEFAULT_MAX_CHARS,
    overlap_chars: int = DEFAULT_OVERLAP_CHARS,
) -> list[str]:
    """Split text into overlapping chunks along paragraph/sentence boundaries."""
    cleaned = re.sub(r'\n{3,}', '\n\n', (text or '').strip())
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    paragraphs = [p.strip() for p in cleaned.split('\n\n') if p.strip()]
    units: list[str] = []
    for para in paragraphs:
        if len(para) <= max_chars:
            units.append(para)
            continue
        sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(para) if s.strip()]
        for sent in sentences:
            if len(sent) <= max_chars:
                units.append(sent)
            else:
                # Hard-wrap very long single sentences/code lines on word boundaries
                words = sent.split()
                buf = []
                buf_len = 0
                for word in words:
                    add_len = len(word) + (1 if buf else 0)
                    if buf and buf_len + add_len > max_chars:
                        units.append(' '.join(buf))
                        buf = [word]
                        buf_len = len(word)
                    else:
                        buf.append(word)
                        buf_len += add_len
                if buf:
                    units.append(' '.join(buf))

    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    for unit in units:
        sep_len = 2 if current else 0
        if current and current_len + sep_len + len(unit) > max_chars:
            chunk_str = '\n\n'.join(current).strip()
            if chunk_str:
                chunks.append(chunk_str)
            # Carry trailing overlap so concepts spanning a boundary aren't lost
            overlap_units: list[str] = []
            overlap_len = 0
            for prev in reversed(current):
                if overlap_len + len(prev) > overlap_chars and overlap_units:
                    break
                overlap_units.insert(0, prev)
                overlap_len += len(prev) + 2
            current = overlap_units
            current_len = sum(len(u) for u in current) + max(0, len(current) - 1) * 2

        current.append(unit)
        current_len += (2 if len(current) > 1 else 0) + len(unit)

    if current:
        chunk_str = '\n\n'.join(current).strip()
        if chunk_str and (not chunks or chunks[-1] != chunk_str):
            chunks.append(chunk_str)

    return chunks


def chunk_markdown(
    markdown_text: str,
    base_title: str,
    *,
    max_chars: int = DEFAULT_MAX_CHARS,
    overlap_chars: int = DEFAULT_OVERLAP_CHARS,
) -> list[ChunkDraft]:
    """Split a Markdown document by headings while preserving section titles."""
    sections: list[tuple[str, list[str]]] = []
    current_heading = ''
    current_lines: list[str] = []

    for line in (markdown_text or '').splitlines():
        match = _HEADING_RE.match(line.strip())
        if match:
            if current_lines:
                sections.append((current_heading, current_lines))
            current_heading = match.group(2).strip()
            current_lines = []
        else:
            current_lines.append(line)

    if current_lines or current_heading:
        sections.append((current_heading, current_lines))

    drafts: list[ChunkDraft] = []
    for heading, lines in sections:
        body = '\n'.join(lines).strip()
        if not body:
            continue
        title = f"{base_title} — {heading}" if heading else base_title
        for piece in chunk_text(body, max_chars=max_chars, overlap_chars=overlap_chars):
            prefix = f"{heading}\n" if heading else ''
            drafts.append(
                ChunkDraft(
                    content=f"{prefix}{piece}".strip(),
                    title=title[:400],
                    metadata={'heading': heading} if heading else {},
                )
            )
    return drafts


def chunk_transcript_segments(
    segments: list[dict],
    base_title: str,
    *,
    max_chars: int = DEFAULT_MAX_CHARS,
    overlap_segments: int = 1,
) -> list[ChunkDraft]:
    """Group timestamped caption segments into chunks with exact start/end seconds."""
    cleaned = [
        {
            'start': float(seg.get('start', 0.0)),
            'end': float(seg.get('end', seg.get('start', 0.0))),
            'text': str(seg.get('text', '')).strip(),
        }
        for seg in (segments or [])
        if str(seg.get('text', '')).strip()
    ]
    if not cleaned:
        return []

    drafts: list[ChunkDraft] = []
    i = 0
    n = len(cleaned)

    while i < n:
        buf: list[dict] = []
        buf_len = 0
        j = i
        while j < n:
            seg = cleaned[j]
            add_len = len(seg['text']) + (1 if buf else 0)
            if buf and buf_len + add_len > max_chars:
                break
            buf.append(seg)
            buf_len += add_len
            j += 1

        content = ' '.join(s['text'] for s in buf).strip()
        start_sec = buf[0]['start']
        end_sec = max(s['end'] for s in buf)
        drafts.append(
            ChunkDraft(
                content=content,
                title=base_title[:400],
                start_seconds=start_sec,
                end_seconds=end_sec,
            )
        )

        if j >= n:
            break
        # Step forward while keeping `overlap_segments` for context continuity
        next_i = max(i + 1, j - overlap_segments)
        i = next_i

    return drafts
