# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Background tasks for curriculum media processing and AI generation."""

import json
import logging
import re

import mutagen
import yt_dlp
from celery import shared_task
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.utils import timezone

from ai_gateway.exceptions import AiGatewayError
from ai_gateway.services import generate_completion
from analytics import events, track
from config.celery import AlgoQuestTask

from .models import Flashcard, GeneratedQuizQuestion, Lesson, Video
from .serializers import FlashcardSerializer, GeneratedQuizQuestionSerializer
from .transcripts import (
    TranscriptFetchError,
    fetch_youtube_transcript,
    is_youtube_url,
    truncate_transcript,
)

logger = logging.getLogger(__name__)
User = get_user_model()


def ai_task_cache_key(task_id: str) -> str:
    return f'ai_task:{task_id}'


def set_ai_task_state(task_id: str, payload: dict) -> None:
    cache.set(ai_task_cache_key(task_id), payload, timeout=settings.TASK_STATUS_TTL_SECONDS)


def get_ai_task_state(task_id: str) -> dict | None:
    return cache.get(ai_task_cache_key(task_id))


def _get_lesson_transcript(lesson: Lesson) -> str:
    video = getattr(lesson, 'video', None)
    if video is None:
        return ''
    if video.transcript:
        return video.transcript
    if video.transcript_fetched_at is not None:
        return ''
    if not is_youtube_url(video.video_url):
        return ''

    try:
        transcript = fetch_youtube_transcript(video.video_url) or ''
    except TranscriptFetchError as exc:
        logger.warning(
            'Transcript fetch failed for lesson %s, will retry later: %s',
            lesson.id,
            exc,
        )
        return ''

    logger.info(
        'Fetched and cached YouTube transcript for lesson %s (%d chars).',
        lesson.id,
        len(transcript),
    )
    Video.objects.filter(pk=video.pk).update(
        transcript=transcript,
        transcript_fetched_at=timezone.now(),
    )
    video.transcript = transcript
    return transcript


@shared_task(
    base=AlgoQuestTask,
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=10,
    retry_backoff_max=300,
    retry_jitter=True,
    max_retries=3,
)
def extract_video_duration_task(self, video_id: int) -> int:
    """Extract duration from an uploaded video file or YouTube URL."""
    video = Video.objects.select_related('lesson').filter(pk=video_id).first()
    if video is None:
        return 0
    if video.duration_seconds and video.duration_seconds > 0:
        return video.duration_seconds

    duration = 0
    if video.video_file:
        video.video_file.open()
        try:
            audio_info = mutagen.File(video.video_file, easy=True)
            if audio_info and audio_info.info:
                duration = int(audio_info.info.length)
        finally:
            video.video_file.close()
    elif video.video_url and is_youtube_url(video.video_url):
        ydl_opts = {'quiet': True, 'no_warnings': True}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info_dict = ydl.extract_info(video.video_url, download=False)
            if info_dict and info_dict.get('duration'):
                duration = int(info_dict['duration'])

    if duration > 0:
        Video.objects.filter(pk=video.pk).update(duration_seconds=duration)
        video.duration_seconds = duration
        if video.lesson:
            video.lesson.update_estimated_duration(save=True)
    return duration


@shared_task(
    base=AlgoQuestTask,
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=5,
    retry_backoff_max=60,
    retry_jitter=True,
    max_retries=3,
)
def sync_lesson_duration_task(self, lesson_id: int, duration_seconds: int) -> int:
    """Persist player-reported video duration asynchronously."""
    if duration_seconds <= 0:
        return 0
    lesson = Lesson.objects.select_related('video').filter(pk=lesson_id).first()
    if lesson is None:
        return 0

    video = getattr(lesson, 'video', None)
    if video is not None:
        if video.duration_seconds != duration_seconds:
            Video.objects.filter(pk=video.pk).update(duration_seconds=duration_seconds)
            video.duration_seconds = duration_seconds
        lesson.update_estimated_duration(save=True)
        return lesson.estimated_duration_seconds

    if lesson.estimated_duration_seconds != duration_seconds:
        lesson.estimated_duration_seconds = duration_seconds
        lesson.save(update_fields=['estimated_duration_seconds'])
    return lesson.estimated_duration_seconds


@shared_task(
    base=AlgoQuestTask,
    bind=True,
    retry_backoff=5,
    retry_backoff_max=60,
    retry_jitter=True,
    max_retries=2,
)
def generate_flashcards_task(self, user_id: int, lesson_id: int) -> dict:
    """Generate and persist AI flashcards for a (user, lesson) pair."""
    task_id = self.request.id or f'flashcards-{user_id}-{lesson_id}'
    base_state = {
        'task_type': 'flashcards',
        'user_id': user_id,
        'lesson_id': lesson_id,
    }
    set_ai_task_state(task_id, {**base_state, 'status': 'processing'})

    user = User.objects.filter(pk=user_id).first()
    lesson = Lesson.objects.select_related('video').filter(pk=lesson_id, is_published=True).first()
    if user is None or lesson is None:
        state = {**base_state, 'status': 'failed', 'error': 'Lesson not found', 'status_code': 404}
        set_ai_task_state(task_id, state)
        return state

    existing = Flashcard.objects.filter(lesson=lesson, user=user).order_by('order')
    if existing.exists():
        state = {
            **base_state,
            'status': 'completed',
            'flashcards': FlashcardSerializer(existing, many=True).data,
        }
        set_ai_task_state(task_id, state)
        return state

    context_parts = [f'Title: {lesson.title}']
    if lesson.description:
        context_parts.append(f'Description: {lesson.description}')
    for note in lesson.notes.all():
        context_parts.append(f'Notes attached: {note.title}')
    for mcq in lesson.mcqs.all():
        context_parts.append(f'MCQ Question: {mcq.question}\nAnswer Explanation: {mcq.explanation}')

    video = getattr(lesson, 'video', None)
    content_notes = video.content_notes.strip() if video and video.content_notes else ''
    if content_notes:
        context_parts.append(f'Video Content Notes:\n{content_notes}')

    transcript = _get_lesson_transcript(lesson)
    if transcript:
        context_parts.append(f'Video Transcript:\n{truncate_transcript(transcript)}')

    has_real_content = bool(
        (lesson.description and lesson.description.strip())
        or lesson.notes.exists()
        or lesson.mcqs.exists()
        or content_notes
        or transcript
    )
    if not has_real_content:
        state = {
            **base_state,
            'status': 'failed',
            'error': "This lesson doesn't have enough content yet to generate flashcards.",
            'status_code': 422,
        }
        set_ai_task_state(task_id, state)
        return state

    system_prompt = (
        'You are an expert teaching assistant. Based on the lesson content provided below, '
        'generate 5 to 10 high-yield flashcards. IMPORTANT: DO NOT just generate questions. '
        'I need core concepts, principles, and bullet-point summaries.\n\n'
        'Ensure the flashcards strictly follow these types:\n'
        '1. Concept Breakdown (Front: Name of concept, Back: A detailed bulleted list of 3-4 key points)\n'
        '2. Architecture/Flow (Front: How does X work?, Back: Step-by-step 3-4 bullet points)\n'
        '3. Technology Definition (Front: Term, Back: 1 sentence definition + 3-4 bullet point use-cases or features)\n'
        '4. Interview Question (Front: Question, Back: Direct answer with 3-4 supporting bullet points)\n\n'
        'CRITICAL INSTRUCTION: You MUST use at least 3 to 4 bullet points (`-`) on the back of EVERY card. Do not return a single bullet point.\n'
        "Return strictly a JSON object with a single 'flashcards' array, where each item has a 'front' and a 'back' property."
    )

    context_text = '\n\n'.join(context_parts)
    try:
        reply = generate_completion([
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': f'Lesson Content:\n{context_text}'},
        ])
    except AiGatewayError as exc:
        if self.request.retries >= self.max_retries:
            logger.exception('Flashcard generation failed for lesson %s', lesson_id)
            set_ai_task_state(
                task_id,
                {**base_state, 'status': 'failed', 'error': 'AI generation failed', 'status_code': 503},
            )
            raise
        raise self.retry(
            exc=exc,
            countdown=min(60, 5 * (2 ** self.request.retries)),
        ) from exc

    try:
        cleaned_reply = reply.strip()
        match = re.search(r'```(?:json)?\s*(.*?)\s*```', cleaned_reply, re.DOTALL)
        if match:
            cleaned_reply = match.group(1).strip()
        else:
            start = next((i for i, c in enumerate(cleaned_reply) if c in '{['), -1)
            if start != -1:
                end = next(
                    (i + 1 for i in range(len(cleaned_reply) - 1, -1, -1) if cleaned_reply[i] in '}]'),
                    -1,
                )
                if end != -1 and end > start:
                    cleaned_reply = cleaned_reply[start:end]

        data = json.loads(cleaned_reply, strict=False)
        if isinstance(data, list):
            flashcards_data = data
        elif isinstance(data, dict):
            flashcards_data = data.get('flashcards', [])
        else:
            flashcards_data = []

        if not isinstance(flashcards_data, list):
            raise ValueError("Expected 'flashcards' to be a list")
        if not (5 <= len(flashcards_data) <= 10):
            raise ValueError(f'Expected 5 to 10 flashcards, got {len(flashcards_data)}')

        valid_flashcards = []
        for item in flashcards_data:
            front = item.get('front', '')
            if isinstance(front, list):
                front = '\n'.join(str(f) for f in front)
            front = str(front).strip()

            back = item.get('back', '')
            if isinstance(back, list):
                back = '\n'.join(str(b) for b in back)
            back = str(back).strip()

            if not front or not back:
                raise ValueError('Flashcard missing front or back text')
            valid_flashcards.append({'front': front, 'back': back})
    except Exception:
        logger.exception(
            'Malformed AI response for flashcards on lesson %s. Raw reply: %r',
            lesson_id,
            reply,
        )
        state = {
            **base_state,
            'status': 'failed',
            'error': 'Malformed AI response',
            'status_code': 500,
        }
        set_ai_task_state(task_id, state)
        return state

    created = [
        Flashcard(
            user=user,
            lesson=lesson,
            front=card['front'],
            back=card['back'],
            order=idx,
        )
        for idx, card in enumerate(valid_flashcards)
    ]
    with transaction.atomic():
        User.objects.select_for_update().filter(pk=user.pk).exists()
        existing = Flashcard.objects.filter(user=user, lesson=lesson).order_by('order')
        if existing.exists():
            saved = existing
            was_created = False
        else:
            Flashcard.objects.bulk_create(created)
            saved = Flashcard.objects.filter(user=user, lesson=lesson).order_by('order')
            was_created = True

    if was_created:
        track(
            events.AI_FLASHCARDS_GENERATED,
            user=user,
            properties={'lesson_id': lesson.id, 'count': len(created)},
        )
    state = {
        **base_state,
        'status': 'completed',
        'flashcards': FlashcardSerializer(saved, many=True).data,
    }
    set_ai_task_state(task_id, state)
    return state


@shared_task(
    base=AlgoQuestTask,
    bind=True,
    retry_backoff=5,
    retry_backoff_max=60,
    retry_jitter=True,
    max_retries=2,
)
def generate_quiz_task(self, user_id: int, lesson_id: int) -> dict:
    """Generate and persist AI quiz questions for a (user, lesson) pair."""
    task_id = self.request.id or f'quiz-{user_id}-{lesson_id}'
    base_state = {
        'task_type': 'quiz',
        'user_id': user_id,
        'lesson_id': lesson_id,
    }
    set_ai_task_state(task_id, {**base_state, 'status': 'processing'})

    user = User.objects.filter(pk=user_id).first()
    lesson = Lesson.objects.select_related('video').filter(pk=lesson_id).first()
    if user is None or lesson is None:
        state = {**base_state, 'status': 'failed', 'error': 'Lesson not found', 'status_code': 404}
        set_ai_task_state(task_id, state)
        return state

    existing = GeneratedQuizQuestion.objects.filter(user=user, lesson=lesson).order_by('order')
    if existing.exists():
        state = {
            **base_state,
            'status': 'completed',
            'questions': GeneratedQuizQuestionSerializer(existing, many=True).data,
        }
        set_ai_task_state(task_id, state)
        return state

    context_text = f'Lesson Title: {lesson.title}\n'
    if lesson.description:
        context_text += f'Description: {lesson.description}\n'
    for note in lesson.notes.all():
        context_text += f'Notes Title: {note.title}\n'
    for mcq in lesson.mcqs.all():
        context_text += f'MCQ Question: {mcq.question}\nAnswer Explanation: {mcq.explanation}\n'

    video = getattr(lesson, 'video', None)
    content_notes = video.content_notes.strip() if video and video.content_notes else ''
    if content_notes:
        context_text += f'Video Content Notes:\n{content_notes}\n'

    transcript = _get_lesson_transcript(lesson)
    if transcript:
        context_text += f'Video Transcript:\n{truncate_transcript(transcript)}\n'

    has_real_content = bool(
        (lesson.description and lesson.description.strip())
        or lesson.notes.exists()
        or lesson.mcqs.exists()
        or content_notes
        or transcript
    )
    if not has_real_content:
        state = {
            **base_state,
            'status': 'failed',
            'error': "This lesson doesn't have enough content yet to generate a quiz.",
            'status_code': 422,
        }
        set_ai_task_state(task_id, state)
        return state

    system_prompt = (
        'You are an expert AI teaching assistant. Your task is to generate exactly 10 quiz questions '
        'based on the provided lesson context. Prioritize the lecture transcript, notes, lesson content, and learning objectives.\n'
        'Include an appropriate mix of Multiple Choice (exactly 4 options) and True/False (exactly 2 options) questions.\n\n'
        'Return ONLY a valid JSON object matching this exact schema, with no surrounding text or markdown blocks:\n'
        '{\n'
        '  "questions": [\n'
        '    {\n'
        '      "question": "Question text here",\n'
        '      "question_type": "mcq" OR "true_false",\n'
        '      "options": ["Option 1", "Option 2", ...],\n'
        '      "correct_answer": <integer index of correct option>,\n'
        '      "explanation": "Brief explanation of the answer"\n'
        '    }\n'
        '  ]\n'
        '}'
    )

    try:
        reply = generate_completion([
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': f'Here is the lesson content:\n\n{context_text}'},
        ])
    except AiGatewayError as exc:
        if self.request.retries >= self.max_retries:
            logger.exception('Quiz generation failed for lesson %s', lesson_id)
            set_ai_task_state(
                task_id,
                {
                    **base_state,
                    'status': 'failed',
                    'error': 'Unable to generate quiz. Please try again.',
                    'status_code': 503,
                },
            )
            raise
        raise self.retry(
            exc=exc,
            countdown=min(60, 5 * (2 ** self.request.retries)),
        ) from exc

    cleaned_reply = reply.strip()
    if cleaned_reply.startswith('```json'):
        cleaned_reply = cleaned_reply[7:]
    if cleaned_reply.startswith('```'):
        cleaned_reply = cleaned_reply[3:]
    if cleaned_reply.endswith('```'):
        cleaned_reply = cleaned_reply[:-3]
    cleaned_reply = cleaned_reply.strip()

    try:
        parsed = json.loads(cleaned_reply, strict=False)
        questions_data = parsed.get('questions', [])
        if not questions_data:
            raise ValueError('No questions found in AI response')

        valid_questions = []
        for q in questions_data:
            if not isinstance(q, dict):
                continue
            question_text = q.get('question') or q.get('title') or q.get('prompt')
            if not question_text:
                continue

            q_type = str(q.get('question_type', '')).lower()
            options = q.get('options')
            if not isinstance(options, list):
                options = []
            options = [str(o) for o in options]

            if q_type in ('true_false', 'true/false', 'tf', 'boolean'):
                q_type = 'true_false'
                if len(options) != 2:
                    options = ['True', 'False']
            else:
                q_type = 'mcq'
                if len(options) < 2:
                    continue

            correct = q.get('correct_answer')
            correct_idx = 0
            if isinstance(correct, int):
                correct_idx = correct
            elif isinstance(correct, str):
                if correct.isdigit():
                    correct_idx = int(correct)
                else:
                    for o_idx, opt in enumerate(options):
                        if opt.strip().lower() == correct.strip().lower():
                            correct_idx = o_idx
                            break

            if correct_idx < 0 or correct_idx >= len(options):
                correct_idx = 0

            explanation = q.get('explanation') or 'Based on lecture content.'
            valid_questions.append({
                'question': question_text,
                'question_type': q_type,
                'options': options,
                'correct_answer': correct_idx,
                'explanation': explanation,
            })

        if not valid_questions:
            raise ValueError('No valid questions could be extracted from AI response')
    except Exception:
        logger.exception(
            'Malformed AI response for quiz on lesson %s. Raw reply: %r',
            lesson_id,
            reply,
        )
        state = {
            **base_state,
            'status': 'failed',
            'error': 'Unable to generate quiz. Please try again.',
            'status_code': 500,
        }
        set_ai_task_state(task_id, state)
        return state

    created = [
        GeneratedQuizQuestion(
            user=user,
            lesson=lesson,
            question=q_data['question'],
            question_type=q_data['question_type'],
            options=q_data['options'],
            correct_answer=q_data['correct_answer'],
            explanation=q_data['explanation'],
            order=idx,
        )
        for idx, q_data in enumerate(valid_questions)
    ]
    try:
        with transaction.atomic():
            GeneratedQuizQuestion.objects.bulk_create(created)
        was_created = True
    except IntegrityError:
        logger.info(
            'Concurrent quiz generation detected for user_id=%s lesson_id=%s; returning existing questions',
            user.pk,
            lesson.id,
        )
        was_created = False

    saved = GeneratedQuizQuestion.objects.filter(user=user, lesson=lesson).order_by('order')
    if was_created:
        track(
            events.AI_QUIZ_GENERATED,
            user=user,
            properties={'lesson_id': lesson.id, 'count': len(created)},
        )
    state = {
        **base_state,
        'status': 'completed',
        'questions': GeneratedQuizQuestionSerializer(saved, many=True).data,
    }
    set_ai_task_state(task_id, state)
    return state
