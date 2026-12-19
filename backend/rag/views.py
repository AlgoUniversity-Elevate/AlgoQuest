# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import logging

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ai_gateway.exceptions import AiGatewayError
from analytics import events, track
from batches.models import BatchEnrollment
from cohorts.models import Cohort
from config.throttling import AiRateThrottle
from curriculum.models import Lesson
from enrollments.models import Enrollment

from .assistant import answer_question

logger = logging.getLogger(__name__)

MAX_QUESTION_LENGTH = 1000


def _is_enrolled(user, cohort) -> bool:
    if not user.is_authenticated:
        return False
    return Enrollment.objects.filter(user=user, cohort=cohort, status='active').exists()


def _user_batch(user, cohort):
    if not user.is_authenticated:
        return None
    enrollment = (
        BatchEnrollment.objects.filter(user=user, batch__cohort=cohort)
        .select_related('batch')
        .first()
    )
    return enrollment.batch if enrollment else None


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@throttle_classes([AiRateThrottle])
def ask_lesson_assistant(request, cohort_slug):
    """POST /api/rag/<cohort_slug>/ask

    Answers a student's question strictly from their cohort & batch's indexed
    course materials (lessons, video notes, transcripts, KB articles, and their
    own personal video notes), returning inline citations + timestamp links or
    refusing out-of-scope questions.
    """
    try:
        cohort = Cohort.objects.get(slug=cohort_slug, is_active=True)
    except Cohort.DoesNotExist:
        return Response({'error': 'Cohort not found'}, status=status.HTTP_404_NOT_FOUND)

    if not _is_enrolled(request.user, cohort):
        return Response({'error': 'Enrollment required'}, status=status.HTTP_403_FORBIDDEN)

    question = str(request.data.get('question', '') or '').strip()
    if not question:
        return Response({'error': 'question is required'}, status=status.HTTP_400_BAD_REQUEST)
    if len(question) > MAX_QUESTION_LENGTH:
        return Response(
            {'error': f'question too long (max {MAX_QUESTION_LENGTH} characters)'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    batch = _user_batch(request.user, cohort)

    lesson_id = request.data.get('lesson_id')
    strict_lesson = bool(request.data.get('strict_lesson', False))
    if lesson_id is not None:
        try:
            lesson_id = int(lesson_id)
        except (TypeError, ValueError):
            return Response(
                {'error': 'lesson_id must be an integer'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            lesson = Lesson.objects.select_related('module').prefetch_related('module__batches').get(
                id=lesson_id,
                module__cohort=cohort,
                is_published=True,
                module__is_published=True,
            )
        except Lesson.DoesNotExist:
            return Response({'error': 'Lesson not found'}, status=status.HTTP_404_NOT_FOUND)

        module_batches = list(lesson.module.batches.all())
        if module_batches and batch not in module_batches:
            return Response({'error': 'Enrollment required'}, status=status.HTTP_403_FORBIDDEN)

    try:
        result = answer_question(
            question,
            cohort=cohort,
            user=request.user,
            batch=batch,
            lesson_id=lesson_id,
            strict_lesson=strict_lesson,
        )
    except AiGatewayError:
        logger.exception("RAG assistant AI call failed for cohort %s", cohort_slug)
        return Response(
            {'error': 'AI assistant is temporarily unavailable. Please try again.'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    track(
        events.AI_ASSISTANT_ASKED,
        user=request.user,
        request=request,
        properties={
            'cohort_slug': cohort.slug,
            'lesson_id': lesson_id,
            'grounded': result.grounded,
            'refused': result.refused,
            'citation_count': len(result.citations),
        },
    )
    return Response(result.to_dict(), status=status.HTTP_200_OK)
