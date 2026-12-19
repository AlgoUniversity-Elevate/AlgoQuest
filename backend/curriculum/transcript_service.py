# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Prepare timed transcripts outside the student request path."""
import csv
from contextlib import contextmanager
from datetime import timedelta
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess

import requests
import yt_dlp
from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from ai_gateway.key_pool import get_groq_pool
from .models import Video
from .transcripts import (
    TranscriptFetchError, cues_to_vtt, fetch_youtube_vtt, is_youtube_url, parse_vtt,
)

logger = logging.getLogger(__name__)
MAX_AUDIO_BYTES = 25 * 1024 * 1024


class TranscriptionError(Exception):
    pass


@contextmanager
def _audio_file(video):
    if video.video_file:
        with video.video_file.open('rb') as stream:
            yield stream, Path(video.video_file.name).name
        return
    if not video.video_url:
        raise TranscriptionError('No video source')
    with TemporaryDirectory() as directory:
        options = {
            'quiet': True, 'no_warnings': True, 'noplaylist': True,
            'socket_timeout': 15, 'retries': 1, 'max_filesize': 1024 * 1024 * 1024,
            'format': 'bestaudio/best', 'outtmpl': f'{directory}/audio.%(ext)s',
        }
        try:
            with yt_dlp.YoutubeDL(options) as downloader:
                info = downloader.extract_info(video.video_url, download=True)
                path = Path(downloader.prepare_filename(info)) if info else None
            if not path or not path.is_file():
                raise TranscriptionError('Audio unavailable or exceeds download limit')
            with path.open('rb') as stream:
                yield stream, path.name
        except TranscriptionError:
            raise
        except Exception as exc:
            raise TranscriptionError('Could not obtain audio') from exc


@contextmanager
def _audio_chunks(video):
    with _audio_file(video) as (stream, name):
        stream.seek(0, 2)
        size = stream.tell()
        stream.seek(0)
        supported = Path(name).suffix.lower() in {
            '.flac', '.mp3', '.mp4', '.mpeg', '.mpga', '.m4a', '.ogg', '.wav', '.webm'
        }
        if size <= MAX_AUDIO_BYTES and supported:
            yield iter([(stream, name, 0)])
            return
        with TemporaryDirectory() as directory:
            source = Path(directory) / ('source' + Path(name).suffix)
            with source.open('wb') as destination:
                shutil.copyfileobj(stream, destination)
            listing = Path(directory) / 'segments.csv'
            try:
                subprocess.run([
                    'ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(source),
                    '-map', '0:a:0', '-vn', '-ac', '1', '-ar', '16000', '-b:a', '64k',
                    '-f', 'segment', '-segment_time', '600', '-reset_timestamps', '1',
                    '-segment_list', str(listing), '-segment_list_type', 'csv',
                    str(Path(directory) / 'audio-%03d.mp3'),
                ], check=True, timeout=settings.WHISPER_CONVERSION_TIMEOUT_SECONDS,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                with listing.open(newline='') as segment_list:
                    segments = list(csv.reader(segment_list))
            except (OSError, subprocess.SubprocessError, ValueError) as exc:
                raise TranscriptionError('Audio conversion requires ffmpeg and must complete within the timeout') from exc

            def chunks():
                for filename, start, _end in segments:
                    path = Path(directory) / Path(filename).name
                    if path.stat().st_size > MAX_AUDIO_BYTES:
                        raise TranscriptionError('Converted audio segment exceeds upload limit')
                    with path.open('rb') as segment:
                        yield segment, path.name, float(start)

            yield chunks()


def transcribe_with_whisper(video):
    if not settings.GROQ_API_KEYS:
        raise TranscriptionError('Whisper is not configured')
    try:
        pool = get_groq_pool()
        cues = []
        with _audio_chunks(video) as chunks:
            for stream, name, offset in chunks:
                last_error = None
                for key in pool.candidates():
                    stream.seek(0)
                    try:
                        response = requests.post(
                            f"{settings.GROQ_BASE_URL.rstrip('/')}/audio/transcriptions",
                            headers={'Authorization': f'Bearer {key}'},
                            data={'model': settings.WHISPER_MODEL, 'response_format': 'verbose_json',
                                  'timestamp_granularities[]': 'segment'},
                            files={'file': (name, stream)},
                            timeout=(settings.GROQ_CONNECT_TIMEOUT_SECONDS, settings.WHISPER_TIMEOUT_SECONDS),
                        )
                        response.raise_for_status()
                        segments = response.json().get('segments', [])
                        for segment in segments:
                            cues.append({'start': float(segment['start']) + offset,
                                         'end': float(segment['end']) + offset,
                                         'text': segment['text']})
                        pool.mark_success(key)
                        break
                    except requests.RequestException as exc:
                        last_error = exc
                        pool.mark_failed(key, settings.GROQ_KEY_COOLDOWN_SECONDS)
                else:
                    raise TranscriptionError('Whisper request failed') from last_error
        vtt = cues_to_vtt(cues)
        if not parse_vtt(vtt):
            raise TranscriptionError('Whisper returned no timed segments')
        return vtt
    except TranscriptionError:
        raise
    except Exception as exc:
        raise TranscriptionError('Whisper processing failed') from exc


def process_video_transcript(video_id, retry=False):
    """Claim once per video. Expired claims can be recovered after a worker exits."""
    now = timezone.now()
    eligible = Q(transcript_status='pending') | Q(
        transcript_status='processing', transcript_started_at__lt=now - timedelta(hours=1)
    )
    if retry:
        eligible |= Q(transcript_status__in=['failed', 'unavailable'])
    claimed = Video.objects.filter(pk=video_id).filter(eligible).update(
        transcript_status='processing', transcript_started_at=now,
    )
    if not claimed:
        return False
    video = Video.objects.get(pk=video_id)
    vtt = ''
    outcome = 'unavailable'
    try:
        caption_error = False
        if not video.video_file and is_youtube_url(video.video_url):
            try:
                vtt = fetch_youtube_vtt(video.video_url) or ''
            except TranscriptFetchError:
                caption_error = True
        if not parse_vtt(vtt) and (video.video_file or video.video_url):
            if settings.GROQ_API_KEYS:
                vtt = transcribe_with_whisper(video)
            elif caption_error:
                raise TranscriptionError('Caption fetch failed and Whisper is not configured')
        cues = parse_vtt(vtt)
        if cues:
            outcome = 'ready'
        else:
            vtt = ''
    except (TranscriptionError, TranscriptFetchError) as exc:
        logger.warning('Transcript processing failed for video %s: %s', video_id, exc)
        outcome, vtt, cues = 'failed', '', []
    # Do not overwrite an upload or source edit made while processing.
    updates = {'transcript_status': outcome, 'transcript_started_at': None}
    if outcome == 'ready':
        updates.update(transcript_vtt=vtt, transcript=' '.join(cue['text'] for cue in cues),
                       transcript_fetched_at=timezone.now())
    elif outcome == 'unavailable' and not video.transcript_fetched_at:
        updates['transcript_fetched_at'] = timezone.now()
    updated = Video.objects.filter(
        pk=video_id, transcript_status='processing', transcript_started_at=now
    ).update(**updates)
    return bool(updated) and outcome == 'ready'
