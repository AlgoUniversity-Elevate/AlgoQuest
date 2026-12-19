# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

import json
from html import unescape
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


def fetch_youtube_transcript(video_url: str) -> str | None:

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

    text = _captions_to_text(response.text, track.get('ext', ''))
    return text or None


def _pick_caption_track(caption_map: dict, preferred_formats=_PREFERRED_FORMATS) -> dict | None:
    for lang in _PREFERRED_LANGS:
        formats = caption_map.get(lang)
        if not formats:
            continue
        by_ext = {fmt.get('ext'): fmt for fmt in formats}
        for ext in preferred_formats:
            if ext in by_ext:
                return by_ext[ext]
    return None


def _captions_to_text(raw: str, ext: str) -> str:
    if ext == 'json3':
        return _json3_to_text(raw)
    return _vtt_to_text(raw)


def _json3_to_text(raw: str) -> str:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return ''
    words = []
    for event in data.get('events', []):
        for seg in event.get('segs') or []:
            text = seg.get('utf8', '')
            if text:
                words.append(text)
    return ''.join(words).replace('\n', ' ').strip()


_TAG_RE = re.compile(r'<[^>]+>')


def _vtt_to_text(vtt: str) -> str:
    lines = []
    for raw_line in vtt.splitlines():
        line = raw_line.strip()
        if not line or line == 'WEBVTT' or '-->' in line or line.isdigit():
            continue
        lines.append(_TAG_RE.sub('', line))
    deduped = []
    for line in lines:
        if not deduped or deduped[-1] != line:
            deduped.append(line)
    return ' '.join(deduped)


def truncate_transcript(text: str, max_chars: int = MAX_TRANSCRIPT_CHARS) -> str:
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + " …[transcript truncated]"


# WebVTT cue times are represented in seconds at the API boundary.
_TIMESTAMP = r'(?:\d{2,}:)?\d{2}:\d{2}\.\d{3}'
_TIMING_LINE = re.compile(rf'^({_TIMESTAMP})\s+-->\s+({_TIMESTAMP})(?:\s+.*)?$')


def parse_timestamp(value: str) -> float:
    if not re.fullmatch(_TIMESTAMP, value):
        raise ValueError('Invalid WebVTT timestamp')
    parts = value.split(':')
    hours = int(parts[0]) if len(parts) == 3 else 0
    minutes = int(parts[-2])
    seconds, millis = parts[-1].split('.')
    if minutes > 59 or int(seconds) > 59:
        raise ValueError('Invalid WebVTT timestamp')
    return hours * 3600 + minutes * 60 + int(seconds) + int(millis) / 1000


def parse_vtt(raw: str) -> list[dict]:
    """Read valid cues, ignoring metadata and malformed blocks."""
    if not isinstance(raw, str):
        return []
    raw = raw.lstrip('\ufeff').replace('\r\n', '\n').replace('\r', '\n')
    blocks = re.split(r'\n[ \t]*\n', raw.strip())
    if not blocks or not re.fullmatch(r'WEBVTT(?:[ \t].*)?', blocks[0].split('\n')[0]):
        return []
    cues = []
    for block in blocks[1:]:
        lines = block.splitlines()
        if not lines or re.match(r'^(NOTE(?:\s|$)|STYLE$|REGION$)', lines[0]):
            continue
        index = 0 if '-->' in lines[0] else 1
        if index >= len(lines):
            continue
        match = _TIMING_LINE.fullmatch(lines[index].strip())
        if not match:
            continue
        try:
            start, end = map(parse_timestamp, match.groups())
        except ValueError:
            continue
        text = unescape(_TAG_RE.sub('', ' '.join(lines[index + 1:]))).strip()
        if end > start and text:
            cues.append({'start': start, 'end': end, 'text': text})
    return sorted(cues, key=lambda cue: cue['start'])


def format_timestamp(seconds: float) -> str:
    millis = max(0, round(seconds * 1000))
    hours, millis = divmod(millis, 3600000)
    minutes, millis = divmod(millis, 60000)
    seconds, millis = divmod(millis, 1000)
    return f'{hours:02}:{minutes:02}:{seconds:02}.{millis:03}'


def cues_to_vtt(cues: list[dict]) -> str:
    from html import escape
    blocks = []
    for cue in cues:
        try:
            start, end = float(cue['start']), float(cue['end'])
            text = str(cue['text']).strip()
            if end > start >= 0 and text:
                blocks.append(f'{format_timestamp(start)} --> {format_timestamp(end)}\n{escape(text)}')
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
    return 'WEBVTT\n\n' + '\n\n'.join(blocks) + '\n'


def fetch_youtube_vtt(video_url: str) -> str | None:
    """Fetch a timed English caption track using the existing YouTube integration."""
    try:
        with yt_dlp.YoutubeDL({'quiet': True, 'no_warnings': True, 'skip_download': True,
                               'socket_timeout': 15, 'retries': 1}) as ydl:
            info = ydl.extract_info(video_url, download=False)
        formats = ('vtt', 'json3')
        track = (_pick_caption_track((info or {}).get('subtitles') or {}, formats)
                 or _pick_caption_track((info or {}).get('automatic_captions') or {}, formats))
        if not track:
            return None
        response = requests.get(track['url'], timeout=15)
        response.raise_for_status()
        raw = response.text
        if track.get('ext') == 'vtt':
            return raw if parse_vtt(raw) else None
        if track.get('ext') == 'json3':
            events = json.loads(raw).get('events', [])
            cues = []
            for event in events:
                if 'tStartMs' not in event or 'dDurationMs' not in event:
                    continue
                text = ''.join(seg.get('utf8', '') for seg in (event.get('segs') or [])).strip()
                start = event['tStartMs'] / 1000
                cues.append({'start': start, 'end': start + event['dDurationMs'] / 1000, 'text': text})
            vtt = cues_to_vtt(cues)
            return vtt if parse_vtt(vtt) else None
        return None
    except Exception as exc:
        raise TranscriptFetchError('Could not retrieve timed captions') from exc
