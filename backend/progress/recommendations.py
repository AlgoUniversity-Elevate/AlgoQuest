# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Adaptive learning path and personalised recommendation engine."""

import hashlib
from collections import defaultdict
from typing import Any

from django.db.models import Q

from batches.models import BatchEnrollment
from curriculum.models import GeneratedQuizAttempt, Lesson, Module, VideoNote
from enrollments.models import Enrollment

from .models import LessonProgress, MCQAttempt

LOW_QUIZ_THRESHOLD_PCT = 70.0
MAX_REVISION_ITEMS = 10
MAX_NEXT_LESSONS = 6
MAX_TODAY_ITEMS = 5


def get_ab_variant(user_id: int) -> str:
    """Assign a deterministic A/B experiment variant ('treatment' or 'control') per user."""
    digest = hashlib.sha256(str(user_id).encode('utf-8')).hexdigest()
    return 'treatment' if int(digest, 16) % 2 == 0 else 'control'


def _visible_modules_for_user(cohort, user):
    """Return published modules visible to the user in the given cohort."""
    batch_enrollment = (
        BatchEnrollment.objects.filter(user=user, batch__cohort=cohort)
        .select_related('batch')
        .first()
    )
    batch = batch_enrollment.batch if batch_enrollment else None

    query = Q(cohort=cohort, is_published=True, batches__isnull=True)
    if batch is not None:
        query |= Q(cohort=cohort, is_published=True, batches=batch)
    return (
        Module.objects.filter(query)
        .distinct()
        .prefetch_related('lessons')
        .order_by('order')
    )


def _estimated_minutes(lesson: Lesson) -> int:
    seconds = lesson.estimated_duration_seconds or 0
    if seconds <= 0:
        return 5
    return max(1, round(seconds / 60))


def _lesson_url(cohort_slug: str, lesson_id: int) -> str:
    return f'/cohort/{cohort_slug}/curriculum?lesson={lesson_id}'


def _score_lesson(
    lesson: Lesson,
    progress: LessonProgress | None,
    quiz_pcts: list[float],
    notes_count: int,
) -> tuple[int, list[str], float | None]:
    """Compute a 0-100 weakness/revision priority score and human-readable reasons."""
    score = 0
    reasons: list[str] = []
    avg_quiz_pct: float | None = None

    if quiz_pcts:
        avg_quiz_pct = round(sum(quiz_pcts) / len(quiz_pcts), 1)
        if avg_quiz_pct < LOW_QUIZ_THRESHOLD_PCT:
            quiz_penalty = min(50, round((100.0 - avg_quiz_pct) * 0.6))
            score += quiz_penalty
            reasons.append(f'Low quiz score ({round(avg_quiz_pct)}%)')

    time_spent = progress.time_spent_seconds if progress else 0
    completed = progress.completed if progress else False
    est_seconds = lesson.estimated_duration_seconds or 0

    if time_spent > 0 and not completed:
        if (est_seconds > 0 and time_spent >= est_seconds * 1.2) or time_spent >= 900:
            score += 25
            reasons.append('High time spent without completion')
    elif (
        completed
        and est_seconds >= 300
        and time_spent > 0
        and time_spent < est_seconds * 0.25
        and avg_quiz_pct is not None
        and avg_quiz_pct < 80.0
    ):
        score += 15
        reasons.append('Quick completion with quiz gaps')

    if notes_count > 0 and (not completed or (avg_quiz_pct is not None and avg_quiz_pct < 80.0)):
        score += min(20, notes_count * 8)
        noun = 'note' if notes_count == 1 else 'notes'
        reasons.append(f'{notes_count} study {noun} to review')

    return min(100, score), reasons, avg_quiz_pct


def get_adaptive_recommendations(user, cohort_slug: str | None = None) -> dict[str, Any]:
    """
    Build weak-topic insights, a revision queue, next-lesson suggestions,
    and a 'What to Do Today' action list for the given user.
    """
    variant = get_ab_variant(user.id)

    enrollments_qs = Enrollment.objects.filter(
        user=user,
        status__in=['active', 'completed'],
        cohort__is_active=True,
    ).select_related('cohort')

    if cohort_slug:
        enrollments_qs = enrollments_qs.filter(cohort__slug=cohort_slug)

    enrollments = list(enrollments_qs)
    if not enrollments:
        return {
            'variant': variant,
            'summary': {
                'weakTopicsCount': 0,
                'revisionCount': 0,
                'nextLessonsCount': 0,
            },
            'weakTopics': [],
            'revisionQueue': [],
            'nextLessons': [],
            'whatToDoToday': [],
        }

    modules_info: list[tuple[Any, Module, list[Lesson]]] = []
    all_lesson_ids: list[int] = []

    for enrollment in enrollments:
        cohort = enrollment.cohort
        for module in _visible_modules_for_user(cohort, user):
            published_lessons = [l for l in module.lessons.all() if l.is_published]
            if published_lessons:
                modules_info.append((cohort, module, published_lessons))
                all_lesson_ids.extend(l.id for l in published_lessons)

    if not all_lesson_ids:
        return {
            'variant': variant,
            'summary': {
                'weakTopicsCount': 0,
                'revisionCount': 0,
                'nextLessonsCount': 0,
            },
            'weakTopics': [],
            'revisionQueue': [],
            'nextLessons': [],
            'whatToDoToday': [],
        }

    progress_by_lesson = {
        lp.lesson_id: lp
        for lp in LessonProgress.objects.filter(user=user, lesson_id__in=all_lesson_ids)
    }

    quiz_pcts_by_lesson: dict[int, list[float]] = defaultdict(list)
    for attempt in MCQAttempt.objects.filter(user=user, lesson_id__in=all_lesson_ids):
        if attempt.total > 0:
            quiz_pcts_by_lesson[attempt.lesson_id].append(
                (attempt.score / attempt.total) * 100.0
            )
    for attempt in GeneratedQuizAttempt.objects.filter(user=user, lesson_id__in=all_lesson_ids):
        if attempt.total_questions > 0:
            quiz_pcts_by_lesson[attempt.lesson_id].append(
                (attempt.score / attempt.total_questions) * 100.0
            )

    notes_count_by_lesson: dict[int, int] = defaultdict(int)
    for note in VideoNote.objects.filter(user=user, lesson_id__in=all_lesson_ids).only('lesson_id'):
        notes_count_by_lesson[note.lesson_id] += 1

    weak_topics: list[dict[str, Any]] = []
    revision_queue: list[dict[str, Any]] = []
    weak_module_scores: dict[int, int] = {}
    uncompleted_candidates: list[tuple[int, int, dict[str, Any]]] = []

    for cohort, module, lessons in modules_info:
        module_lesson_scores: list[int] = []
        module_quiz_pcts: list[float] = []
        module_reasons: list[str] = []
        completed_count = 0

        for idx, lesson in enumerate(lessons):
            lp = progress_by_lesson.get(lesson.id)
            if lp and lp.completed:
                completed_count += 1

            quiz_pcts = quiz_pcts_by_lesson.get(lesson.id, [])
            module_quiz_pcts.extend(quiz_pcts)
            notes_count = notes_count_by_lesson.get(lesson.id, 0)

            priority, reasons, avg_quiz_pct = _score_lesson(lesson, lp, quiz_pcts, notes_count)
            if priority > 0:
                module_lesson_scores.append(priority)
                for r in reasons:
                    if r not in module_reasons:
                        module_reasons.append(r)

            if priority >= 20:
                revision_queue.append({
                    'lessonId': lesson.id,
                    'lessonTitle': lesson.title,
                    'moduleId': module.id,
                    'moduleTitle': module.title,
                    'cohortSlug': cohort.slug,
                    'cohortName': cohort.name,
                    'priority': priority,
                    'reason': reasons[0] if reasons else 'Recommended for revision',
                    'quizScorePercent': avg_quiz_pct,
                    'notesCount': notes_count,
                    'timeSpentSeconds': lp.time_spent_seconds if lp else 0,
                    'estimatedMinutes': _estimated_minutes(lesson),
                    'url': _lesson_url(cohort.slug, lesson.id),
                })

            if not (lp and lp.completed):
                uncompleted_candidates.append((
                    module.id,
                    idx,
                    {
                        'lessonId': lesson.id,
                        'lessonTitle': lesson.title,
                        'moduleId': module.id,
                        'moduleTitle': module.title,
                        'cohortSlug': cohort.slug,
                        'cohortName': cohort.name,
                        'estimatedMinutes': _estimated_minutes(lesson),
                        'url': _lesson_url(cohort.slug, lesson.id),
                    },
                ))

        if module_lesson_scores:
            module_weakness = min(100, round(sum(module_lesson_scores) / len(lessons) + max(module_lesson_scores) * 0.4))
            if module_weakness >= 20:
                weak_module_scores[module.id] = module_weakness
                weak_topics.append({
                    'moduleId': module.id,
                    'moduleTitle': module.title,
                    'cohortSlug': cohort.slug,
                    'cohortName': cohort.name,
                    'weaknessScore': module_weakness,
                    'avgQuizScore': (
                        round(sum(module_quiz_pcts) / len(module_quiz_pcts), 1)
                        if module_quiz_pcts
                        else None
                    ),
                    'lessonsCompleted': completed_count,
                    'totalLessons': len(lessons),
                    'reasons': module_reasons[:3],
                })

    weak_topics.sort(key=lambda item: item['weaknessScore'], reverse=True)
    revision_queue.sort(key=lambda item: item['priority'], reverse=True)
    revision_queue = revision_queue[:MAX_REVISION_ITEMS]

    # Prioritize next uncompleted lessons in weak modules, then sequential curriculum order.
    uncompleted_candidates.sort(
        key=lambda item: (-weak_module_scores.get(item[0], 0), item[1])
    )
    next_lessons: list[dict[str, Any]] = []
    seen_next_ids: set[int] = set()
    for mod_id, _idx, payload in uncompleted_candidates:
        if payload['lessonId'] in seen_next_ids:
            continue
        seen_next_ids.add(payload['lessonId'])
        is_weak_mod = mod_id in weak_module_scores
        payload['reason'] = (
            f"Strengthen weak topic: {payload['moduleTitle']}"
            if is_weak_mod
            else f"Next up in {payload['cohortName']}"
        )
        next_lessons.append(payload)
        if len(next_lessons) >= MAX_NEXT_LESSONS:
            break

    what_to_do_today: list[dict[str, Any]] = []
    used_today_ids: set[int] = set()

    for rev in revision_queue[:2]:
        used_today_ids.add(rev['lessonId'])
        what_to_do_today.append({
            'type': 'revision',
            'lessonId': rev['lessonId'],
            'lessonTitle': rev['lessonTitle'],
            'moduleTitle': rev['moduleTitle'],
            'cohortSlug': rev['cohortSlug'],
            'cohortName': rev['cohortName'],
            'reason': rev['reason'],
            'estimatedMinutes': rev['estimatedMinutes'],
            'url': rev['url'],
        })

    for nxt in next_lessons:
        if len(what_to_do_today) >= MAX_TODAY_ITEMS:
            break
        if nxt['lessonId'] in used_today_ids:
            continue
        used_today_ids.add(nxt['lessonId'])
        what_to_do_today.append({
            'type': 'next_lesson',
            'lessonId': nxt['lessonId'],
            'lessonTitle': nxt['lessonTitle'],
            'moduleTitle': nxt['moduleTitle'],
            'cohortSlug': nxt['cohortSlug'],
            'cohortName': nxt['cohortName'],
            'reason': nxt['reason'],
            'estimatedMinutes': nxt['estimatedMinutes'],
            'url': nxt['url'],
        })

    return {
        'variant': variant,
        'summary': {
            'weakTopicsCount': len(weak_topics),
            'revisionCount': len(revision_queue),
            'nextLessonsCount': len(next_lessons),
        },
        'weakTopics': weak_topics,
        'revisionQueue': revision_queue,
        'nextLessons': next_lessons,
        'whatToDoToday': what_to_do_today,
    }
