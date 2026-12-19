# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

import json
import logging
import re

import requests
import yt_dlp

logger = logging.getLogger(__name__)

_PREFERRED_LANGS = ('en', 'en-US', 'en-GB', 'en-orig')
_PREFERRED_FORMATS = ('json3', 'vtt', 'srv3')

MAX_TRANSCRIPT_CHARS = 20000


class TranscriptFetchError(Exception):
    """Raised when a caption fetch fails for a transient reason (network
    error, rate limit) — as opposed to the video simply having no captions.
    Callers should NOT cache this as "no transcript"; the same lesson should
    be retried on a future request instead of being stuck permanently."""


def is_youtube_url(url: str) -> bool:
    return bool(url) and ('youtube.com' in url or 'youtu.be' in url)


def fetch_youtube_transcript_segments(video_url: str) -> list[dict] | None:
    """Fetch timestamped caption segments from YouTube.

    Returns a list of ``{"start": float, "end": float, "text": str}`` dicts
    (times in seconds), or ``None`` if the video has no English captions.
    Raises ``TranscriptFetchError`` on transient network/yt-dlp failures.
    """
    ydl_opts = {'quiet': True, 'no_warnings': True, 'skip_download': True}
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(video_url, download=False)
    except Exception as exc:
        raise TranscriptFetchError(f"could not fetch caption metadata: {exc}") from exc

    if not info:
        return None

    track = (
        _pick_caption_track(info.get('subtitles') or {})
        or _pick_caption_track(info.get('automatic_captions') or {})
    )
    if not track:
        logger.info("No captions available for %s.", video_url)
        return None

    try:
        response = requests.get(
            track['url'],
            timeout=15,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                ),
            },
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise TranscriptFetchError(f"could not download caption track: {exc}") from exc

    segments = _captions_to_segments(response.text, track.get('ext', ''))
    return segments or None


def fetch_youtube_transcript(video_url: str) -> str | None:
    segments = fetch_youtube_transcript_segments(video_url)
    if not segments:
        return None
    text = segments_to_text(segments)
    return text or None


def segments_to_text(segments: list[dict]) -> str:
    """Flatten timestamped transcript segments into plain text."""
    return ' '.join(
        seg.get('text', '').strip()
        for seg in segments
        if seg.get('text', '').strip()
    ).strip()


def _pick_caption_track(caption_map: dict) -> dict | None:
    for lang in _PREFERRED_LANGS:
        formats = caption_map.get(lang)
        if not formats:
            continue
        by_ext = {fmt.get('ext'): fmt for fmt in formats}
        for ext in _PREFERRED_FORMATS:
            if ext in by_ext:
                return by_ext[ext]
    return None


def _captions_to_segments(raw: str, ext: str) -> list[dict]:
    if ext == 'json3':
        return _json3_to_segments(raw)
    return _vtt_to_segments(raw)


def _captions_to_text(raw: str, ext: str) -> str:
    if ext == 'json3':
        return _json3_to_text(raw)
    return _vtt_to_text(raw)


def _json3_to_segments(raw: str) -> list[dict]:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return []
    segments = []
    for event in data.get('events', []):
        segs = event.get('segs') or []
        text = ''.join(seg.get('utf8', '') for seg in segs).replace('\n', ' ').strip()
        if not text:
            continue
        start_ms = event.get('tStartMs', 0) or 0
        dur_ms = event.get('dDurationMs', 0) or 0
        start = round(float(start_ms) / 1000.0, 2)
        end = round(float(start_ms + dur_ms) / 1000.0, 2) if dur_ms else start
        segments.append({'start': start, 'end': end, 'text': text})
    return segments


def _json3_to_text(raw: str) -> str:
    return segments_to_text(_json3_to_segments(raw))


_TAG_RE = re.compile(r'<[^>]+>')
_VTT_TIMESTAMP_RE = re.compile(
    r'(?:(\d+):)?(\d{2}):(\d{2})(?:[.,](\d{1,3}))?\s*-->\s*'
    r'(?:(\d+):)?(\d{2}):(\d{2})(?:[.,](\d{1,3}))?'
)
_INLINE_TIMESTAMP_RE = re.compile(
    r'^\s*\[?(?:(\d{1,2}):)?(\d{1,2}):(\d{2})\]?\s*[-:]?\s*(.+)$'
)


def _hms_to_seconds(hours: str | None, minutes: str, seconds: str, millis: str | None = None) -> float:
    total = int(hours or 0) * 3600 + int(minutes) * 60 + int(seconds)
    if millis:
        total += int(millis.ljust(3, '0')) / 1000.0
    return round(float(total), 2)


def _vtt_to_segments(vtt: str) -> list[dict]:
    segments = []
    current_start = None
    current_end = None
    buffer = []

    def _flush():
        nonlocal current_start, current_end, buffer
        if current_start is not None and buffer:
            text = ' '.join(buffer).strip()
            if text and (not segments or segments[-1]['text'] != text):
                segments.append({
                    'start': current_start,
                    'end': current_end if current_end is not None else current_start,
                    'text': text,
                })
        current_start = None
        current_end = None
        buffer = []

    for raw_line in vtt.splitlines():
        line = raw_line.strip()
        if not line:
            _flush()
            continue
        if line == 'WEBVTT' or line.startswith(('NOTE', 'Kind:', 'Language:')):
            continue
        ts_match = _VTT_TIMESTAMP_RE.search(line)
        if ts_match:
            _flush()
            h1, m1, s1, ms1, h2, m2, s2, ms2 = ts_match.groups()
            current_start = _hms_to_seconds(h1, m1, s1, ms1)
            current_end = _hms_to_seconds(h2, m2, s2, ms2)
            continue
        if line.isdigit() and current_start is None:
            continue
        cleaned = _TAG_RE.sub('', line).strip()
        if cleaned:
            if not buffer or buffer[-1] != cleaned:
                buffer.append(cleaned)

    _flush()
    return segments


def _vtt_to_text(vtt: str) -> str:
    return segments_to_text(_vtt_to_segments(vtt))


def parse_timestamped_transcript(text: str) -> list[dict]:
    """Parse manually formatted transcripts with lines like ``[02:15] text`` or ``00:02:15 text``."""
    segments = []
    for raw_line in (text or '').splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = _INLINE_TIMESTAMP_RE.match(line)
        if match:
            hours, minutes, seconds, body = match.groups()
            start = _hms_to_seconds(hours, minutes, seconds)
            segments.append({'start': start, 'end': start, 'text': body.strip()})
        elif segments:
            segments[-1]['text'] = f"{segments[-1]['text']} {line}".strip()
    return segments


def format_timestamp(seconds: float | int | None) -> str:
    """Format seconds as ``MM:SS`` or ``H:MM:SS`` for display in citations."""
    if seconds is None:
        return ''
    total = max(0, int(round(float(seconds))))
    hours = total // 3600
    minutes = (total % 3600) // 60
    secs = total % 60
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def truncate_transcript(text: str, max_chars: int = MAX_TRANSCRIPT_CHARS) -> str:
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + " …[transcript truncated]"
