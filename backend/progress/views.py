# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from datetime import timedelta

from django.db.models import (
    Count, Q, Sum, Max, FloatField, IntegerField, Value, Case, When
)
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from analytics import events, track
from batches.models import BatchEnrollment
from cohorts.models import Cohort
from curriculum.models import Lesson, Module, VideoNote
from enrollments.models import Enrollment
from gamification.constants import MAX_FREEZE_TOKENS
from gamification.models import LeaderboardSeason, QuestDefinition, StreakFreezeLog, UserGamification, XPEvent
from gamification.serializers import LeaderboardSeasonSerializer, XPEventSerializer
from gamification.services import (
    award_lesson_completion_xp,
    build_relative_context,
    compute_level,
    compute_seasonal_cohort_leaderboard,
    get_or_create_user_gamification,
    public_display_name,
    record_quest_progress,
    record_streak_activity,
    resolve_season,
)

from .models import DailyActivity, LessonProgress, MCQAttempt, UserStreak, RecentlyViewedLesson, BookmarkedLesson

def _modules_for_user(cohort, user):
    """Returns visible published modules for a user in a given cohort."""
    batch_enrollment = BatchEnrollment.objects.filter(
        user=user, batch__cohort=cohort
    ).select_related('batch').first()
    batch = batch_enrollment.batch if batch_enrollment else None

    q = Q(cohort=cohort, is_published=True, batches__isnull=True)
    if batch is not None:
        q |= Q(cohort=cohort, is_published=True, batches=batch)
    return (
        Module.objects.filter(q)
        .distinct()
        .prefetch_related('lessons')
        .order_by('order')
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def continue_learning_view(request, cohort_slug):
    """Next lesson after the user's most recently completed lesson in this cohort."""
    user = request.user
    try:
        cohort = Cohort.objects.get(slug=cohort_slug, is_active=True)
    except Cohort.DoesNotExist:
        return Response({'error': 'Cohort not found'}, status=status.HTTP_404_NOT_FOUND)

    if not Enrollment.objects.filter(
        user=user, cohort=cohort, status__in=['active', 'completed']
    ).exists():
        return Response({'error': 'Enrollment required'}, status=status.HTTP_403_FORBIDDEN)

    modules = _modules_for_user(cohort, user)
    lesson_ids = [
        l.id for module in modules for l in module.lessons.all() if l.is_published
    ]

    completed_ids = set(
        LessonProgress.objects.filter(
            user=user, completed=True, lesson_id__in=lesson_ids
        ).values_list('lesson_id', flat=True)
    )
    total = len(lesson_ids)
    progress_percent = round(len(completed_ids) / total * 100, 1) if total > 0 else 0.0

    most_recent_completed = (
        LessonProgress.objects.filter(user=user, completed=True, lesson_id__in=lesson_ids)
        .order_by('-completed_at')
        .first()
    )

    next_lesson_id = None
    if most_recent_completed:
        idx = lesson_ids.index(most_recent_completed.lesson_id)
        if idx + 1 < total:
            next_lesson_id = lesson_ids[idx + 1]
    elif lesson_ids:
        next_lesson_id = lesson_ids[0]

    return Response({
        'nextLessonId': next_lesson_id,
        'progressPercent': progress_percent,
    })


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def mark_lesson_complete(request, lesson_id):
    # 1. Validate the request body first
    completed = request.data.get('completed')
    if not isinstance(completed, bool):
        return Response(
            {'error': 'completed must be boolean'},
            status=status.HTTP_400_BAD_REQUEST
        )
    # 2. Fetch the lesson
    try:
        lesson = Lesson.objects.select_related('module__cohort').get(
            id=lesson_id, is_published=True
        )
    except Lesson.DoesNotExist:
        return Response({'error': 'Lesson not found'}, status=status.HTTP_404_NOT_FOUND)
    
    
    # 3. Check enrollment
    cohort = lesson.module.cohort
    if not Enrollment.objects.filter(user=request.user, cohort=cohort, status='active').exists():
        return Response({'error': 'Not enrolled in this course'}, status=status.HTTP_403_FORBIDDEN)
    
    completed = request.data.get('completed')
    if not isinstance(completed, bool):
        return Response(
            {'error': 'completed must be boolean'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # 4. Get or create progress record
    progress, _ = LessonProgress.objects.get_or_create(
        user=request.user,
        lesson=lesson,
        defaults={'completed': False}
    )

    today = timezone.localdate()
    was_completed = progress.completed

    # 5. Update completion state
    progress.completed = completed
    if completed:
        progress.completed_at = timezone.now()

        # Track daily activity only when marking as complete (not uncomplete)
        daily, _ = DailyActivity.objects.get_or_create(
            user=request.user, date=today, defaults={'lessons_completed': 0})
        daily.lessons_completed += 1
        daily.save()

    else:
        progress.completed_at = None

    progress.save()
    # 6. Update streak, XP, and quests (only when marking as complete)
    current_streak = 0
    xp_awarded = 0
    total_xp = None
    level = None
    leveled_up = False
    level_info = None
    freeze_used = False
    milestone_xp_awarded = 0
    freeze_tokens_granted = 0

    if completed:
        streak_res = record_streak_activity(request.user, activity_date=today)
        current_streak = streak_res['current_streak']
        freeze_used = streak_res['freeze_used']
        milestone_xp_awarded = streak_res['milestone_xp_awarded']
        freeze_tokens_granted = streak_res['freeze_tokens_granted']

        xp_res = award_lesson_completion_xp(request.user, lesson, cohort=cohort)
        xp_awarded = xp_res['xp_awarded']
        total_xp = xp_res['total_xp']
        level = xp_res['level']
        leveled_up = xp_res['leveled_up']
        level_info = xp_res['level_info']

        record_quest_progress(
            request.user,
            QuestDefinition.METRIC_LESSONS_COMPLETED,
            f"lesson:{lesson.id}",
            target_date=today,
        )

    track(
        events.LESSON_COMPLETED if completed else events.LESSON_UNCOMPLETED,
        user=request.user,
        request=request,
        properties={'lesson_id': lesson.id, 'cohort_slug': cohort.slug, 'module_id': lesson.module_id, 'was_completed': was_completed, 'streak_day': current_streak},
    )
    if freeze_used:
        track(events.STREAK_FREEZE_USED, user=request.user, request=request, properties={'streak_day': current_streak})
    if leveled_up:
        track(events.LEVEL_UP, user=request.user, request=request, properties={'level': level, 'total_xp': total_xp})

    payload = {
        'completed': progress.completed,
        'streakDay': current_streak,
        'xpAwarded': xp_awarded,
        'freezeUsed': freeze_used,
        'milestoneXpAwarded': milestone_xp_awarded,
        'freezeTokensGranted': freeze_tokens_granted,
        'leveledUp': leveled_up,
    }
    if total_xp is not None and level_info is not None:
        payload['totalXp'] = total_xp
        payload['level'] = level
        payload['levelInfo'] = {
            'level': level_info['level'],
            'title': level_info['title'],
            'totalXp': level_info['total_xp'],
            'currentLevelXp': level_info['current_level_xp'],
            'nextLevelXp': level_info['next_level_xp'],
            'xpIntoLevel': level_info['xp_into_level'],
            'xpToNextLevel': level_info['xp_to_next_level'],
            'progressPercent': level_info['progress_percent'],
        }
    return Response(payload)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def security_log(request):
    """POST /api/security/log — silently log security events."""
    import logging
    logger = logging.getLogger('security')
    logger.info(
        'Security event | user=%s type=%s lesson=%s cohort=%s',
        request.user.email,
        request.data.get('event_type', 'unknown'),
        request.data.get('lesson_id'),
        request.data.get('cohort_slug'),
    )
    return Response({'logged': True})

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def security_log(request):
    """POST /api/security/log — silently log security events."""
    import logging
    logger = logging.getLogger('security')
    logger.info(
        'Security event | user=%s type=%s lesson=%s cohort=%s',
        request.user.email,
        request.data.get('event_type', 'unknown'),
        request.data.get('lesson_id'),
        request.data.get('cohort_slug'),
    )
    return Response({'logged': True})


@api_view(['GET', 'PATCH'])
@permission_classes([IsAuthenticated])
def lesson_checklist(request, lesson_id):
    """
    GET  /api/progress/lesson/<id>/checklist  — fetch checklist state
    PATCH /api/progress/lesson/<id>/checklist  — mark one item done/undone
      body: { "type": "video"|"notes"|"mcq"|"assignment", "completed": bool }
    """
    try:
        lesson = Lesson.objects.select_related('module__cohort').prefetch_related(
            'video', 'notes', 'mcqs'
        ).get(id=lesson_id, is_published=True)
    except Lesson.DoesNotExist:
        return Response({'error': 'Lesson not found'}, status=status.HTTP_404_NOT_FOUND)

    cohort = lesson.module.cohort
    if not Enrollment.objects.filter(user=request.user, cohort=cohort, status='active').exists():
        return Response({'error': 'Not enrolled'}, status=status.HTTP_403_FORBIDDEN)

    # Determine which items are applicable for this lesson
    try:
        has_video = lesson.video is not None
    except Exception:
        has_video = False
    has_notes      = lesson.notes.exists()
    has_mcq        = lesson.mcqs.exists()
    has_assignment = False  # No assignment model yet

    # Get or create the progress row — model now has all four fields with default=False
    progress, _ = LessonProgress.objects.get_or_create(
        user=request.user,
        lesson=lesson,
        defaults={
            'completed':           False,
            'video_completed':      False,
            'notes_completed':      False,
            'mcq_completed':        False,
            'assignment_completed': False,
        }
    )

    if request.method == 'PATCH':
        type_to_field = {
            'video':      'video_completed',
            'notes':      'notes_completed',
            'mcq':        'mcq_completed',
            'assignment': 'assignment_completed',
        }
        item_type      = request.data.get('type')
        item_completed = request.data.get('completed')

        if item_type not in type_to_field:
            return Response({'error': 'Invalid type'}, status=status.HTTP_400_BAD_REQUEST)
        if not isinstance(item_completed, bool):
            return Response({'error': 'completed must be boolean'}, status=status.HTTP_400_BAD_REQUEST)

        field = type_to_field[item_type]
        setattr(progress, field, item_completed)
        progress.save(update_fields=[field])

    # Build the checklist dict — null means "not applicable for this lesson"
    checklist = {
        'videoCompleted':      progress.video_completed      if has_video      else None,
        'notesCompleted':      progress.notes_completed      if has_notes      else None,
        'mcqCompleted':        progress.mcq_completed        if has_mcq        else None,
        'assignmentCompleted': progress.assignment_completed if has_assignment else None,
    }

    applicable      = {k: v for k, v in checklist.items() if v is not None}
    completed_count = sum(1 for v in applicable.values() if v)
    total_count     = len(applicable)
    lesson_complete = (total_count > 0 and completed_count == total_count)

    # Update streak — only once per calendar day
    streak, _ = UserStreak.objects.get_or_create(user=request.user)
    current_streak = streak.current_streak
    if completed and streak.last_active_date != today:
        if streak.last_active_date == today - timedelta(days=1):
            streak.current_streak += 1
        else:
            streak.current_streak = 1
        streak.longest_streak = max(streak.longest_streak, streak.current_streak)
        streak.last_active_date = today
        streak.total_active_days += 1
        # Record streak milestone timestamps for week_warrior / month_champion badge unlockedAt
        if streak.current_streak >= 7 and not getattr(streak, 'week_unlocked_at', None):
            streak.week_unlocked_at = timezone.now()
        if streak.current_streak >= 30 and not getattr(streak, 'month_unlocked_at', None):
            streak.month_unlocked_at = timezone.now()
        streak.save()
        current_streak = streak.current_streak
        
    is_bookmarked = BookmarkedLesson.objects.filter(user=request.user, lesson=lesson).exists()
    return Response({'completed': progress.completed, 'streakDay': current_streak, 'isBookmarked': is_bookmarked})
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def submit_mcq(request, lesson_id):
    """Record an MCQ attempt (POST) or retrieve the latest attempt (GET)."""
    try:
        lesson = Lesson.objects.select_related('module__cohort').get(
            id=lesson_id, is_published=True
        )
    except Lesson.DoesNotExist:
        return Response({'error': 'Lesson not found'}, status=status.HTTP_404_NOT_FOUND)
    cohort = lesson.module.cohort
    if not Enrollment.objects.filter(user=request.user, cohort=cohort, status='active').exists():
        return Response({'error': 'Not enrolled in this course'}, status=status.HTTP_403_FORBIDDEN)

    if request.method == 'GET':
        attempt = MCQAttempt.objects.filter(user=request.user, lesson=lesson).order_by('-attempted_at').first()
        if attempt is None:
            return Response(None, status=status.HTTP_204_NO_CONTENT)
        return Response({
            'id': attempt.id,
            'score': attempt.score,
            'total': attempt.total,
            'attemptedAt': attempt.attempted_at.isoformat(),
        })

    score = request.data.get('score')
    total = request.data.get('total')
    if score is None or total is None:
        return Response({'error': 'score and total are required'}, status=status.HTTP_400_BAD_REQUEST)
    try:
        score = int(score)
        total = int(total)
    except (TypeError, ValueError):
        return Response({'error': 'score and total must be integers'}, status=status.HTTP_400_BAD_REQUEST)
    if total <= 0:
        return Response({'error': 'total must be > 0'}, status=status.HTTP_400_BAD_REQUEST)
    attempt = MCQAttempt.objects.create(
        user=request.user,
        lesson=lesson,
        score=score,
        total=total,
    )
    track(events.LESSON_MCQ_SUBMITTED, user=request.user, request=request, properties={'lesson_id': lesson.id, 'cohort_slug': cohort.slug, 'score': score, 'total': total, 'percentage': round(score / total * 100)})

    return Response({
        'id': attempt.id,
        'score': attempt.score,
        'total': attempt.total,
        'attemptedAt': attempt.attempted_at.isoformat(),
    }, status=status.HTTP_201_CREATED)


@api_view(['GET', 'PATCH'])
@permission_classes([IsAuthenticated])
def profile_view(request):
    if request.method == 'GET':
        return _get_profile(request)
    return _update_profile(request)


def _get_profile(request):
    user = request.user
    enrollments = list(Enrollment.objects.filter(user=user).select_related('cohort'))

    try:
        streak = UserStreak.objects.get(user=user)
    except UserStreak.DoesNotExist:
        streak = UserStreak(current_streak=0, longest_streak=0, total_active_days=0)

    completed_progress = list(
        LessonProgress.objects.filter(user=user, completed=True)
        .select_related('lesson__module__cohort')
    )
    completed_lesson_ids = {lp.lesson_id for lp in completed_progress}

    mcq_attempts = list(MCQAttempt.objects.filter(user=user))
    total_score = sum(a.score for a in mcq_attempts)
    total_questions = sum(a.total for a in mcq_attempts)
    mcq_accuracy = round(total_score / total_questions * 100, 1) if total_questions > 0 else 0.0

    enrollment_data = []
    for enrollment in enrollments:
        cohort = enrollment.cohort
        batch_enrollment = BatchEnrollment.objects.filter(
            user=user, batch__cohort=cohort
        ).select_related('batch').first()

        modules = _modules_for_user(cohort, user)

        modules_data = []
        cohort_total = 0
        cohort_completed_count = 0

        cohort_total_duration = 0
        cohort_completed_duration = 0

        for module in modules:
            lessons = [l for l in module.lessons.all() if l.is_published]
            m_total = len(lessons)
            m_completed = sum(1 for l in lessons if l.id in completed_lesson_ids)
            
            m_total_duration = sum(l.estimated_duration_seconds for l in lessons)
            m_completed_duration = sum(l.estimated_duration_seconds for l in lessons if l.id in completed_lesson_ids)
            
            cohort_total += m_total
            cohort_completed_count += m_completed
            cohort_total_duration += m_total_duration
            cohort_completed_duration += m_completed_duration

            modules_data.append({
                'id': module.id,
                'title': module.title,
                'order': module.order,
                'lessonsCompleted': m_completed,
                'totalLessons': m_total,
                'totalDuration': m_total_duration,
                'completedDuration': m_completed_duration,
                'remainingDuration': m_total_duration - m_completed_duration,
                'lessons': [
                    {
                        'id': l.id,
                        'title': l.title,
                        'lessonType': l.lesson_type,
                        'completed': l.id in completed_lesson_ids,
                        'completedAt': next(
                            (
                                lp.completed_at.isoformat()
                                for lp in completed_progress
                                if lp.lesson_id == l.id and lp.completed_at
                            ),
                            None,
                        ),
                    }
                    for l in lessons
                ],
            })

        progress_pct = (
            round(cohort_completed_count / cohort_total * 100, 1) if cohort_total > 0 else 0.0
        )

        enrollment_data.append({
            'cohortSlug': cohort.slug,
            'cohortName': cohort.name,
            'cohortIcon': cohort.icon,
            'cohortColor': cohort.color,
            'status': enrollment.status,
            'enrolledAt': enrollment.enrolled_at.isoformat(),
            'batchName': batch_enrollment.batch.name if batch_enrollment else None,
            'batchStartDate': (
                batch_enrollment.batch.start_date.isoformat()
                if batch_enrollment and batch_enrollment.batch.start_date
                else None
            ),
            'lessonsCompleted': cohort_completed_count,
            'totalLessons': cohort_total,
            'progressPercent': progress_pct,
            'totalDuration': cohort_total_duration,
            'completedDuration': cohort_completed_duration,
            'remainingDuration': cohort_total_duration - cohort_completed_duration,
            'modules': modules_data,
        })

    # Activity heatmap — last 180 days (local date)
    today = timezone.localdate()
    start_date = today - timedelta(days=179)
    daily_activities = DailyActivity.objects.filter(
        user=user, date__gte=start_date
    ).order_by('date')
    activity_map = {da.date: da.lessons_completed for da in daily_activities}

    # Get MCQ attempts by local date
    mcq_attempts_by_date = {}
    for attempt in MCQAttempt.objects.filter(user=user, attempted_at__date__gte=start_date - timedelta(days=1)):
        attempt_date = timezone.localtime(attempt.attempted_at).date()
        if attempt_date >= start_date:
            mcq_attempts_by_date[attempt_date] = mcq_attempts_by_date.get(attempt_date, 0) + 1

    # Get video notes by local date
    notes_by_date = {}
    for note in VideoNote.objects.filter(user=user, created_at__date__gte=start_date - timedelta(days=1)):
        note_date = timezone.localtime(note.created_at).date()
        if note_date >= start_date:
            notes_by_date[note_date] = notes_by_date.get(note_date, 0) + 1

    heatmap = []
    for i in range(180):
        current_date = start_date + timedelta(days=i)
        lessons_watched = activity_map.get(current_date, 0)
        mcq_answered = mcq_attempts_by_date.get(current_date, 0)
        notes_taken = notes_by_date.get(current_date, 0)
        total_count = lessons_watched + mcq_answered + notes_taken

        heatmap.append({
            'date': current_date.isoformat(),
            'count': total_count,
            'lessonsWatched': lessons_watched if lessons_watched > 0 else None,
            'mcqAnswered': mcq_answered if mcq_answered > 0 else None,
            'notesTaken': notes_taken if notes_taken > 0 else None,
        })

    # Recent activity — last 10 completed lessons
    recent_progress = sorted(
        [lp for lp in completed_progress if lp.completed_at],
        key=lambda lp: lp.completed_at,
        reverse=True,
    )[:10]
    recent_activity = [
        {
            'lessonTitle': lp.lesson.title,
            'cohortName': lp.lesson.module.cohort.name,
            'completedAt': lp.completed_at.isoformat(),
        }
        for lp in recent_progress
    ]

    # Badge conditions
    first_lp = next(
        (
            lp for lp in sorted(
                [lp for lp in completed_progress if lp.completed_at],
                key=lambda x: x.completed_at,
            )
        ),
        None,
    )

    half_way = any(ed['progressPercent'] >= 50 for ed in enrollment_data)
    course_complete = any(ed['progressPercent'] >= 100 for ed in enrollment_data)
    quiz_master = len(mcq_attempts) >= 10 and mcq_accuracy >= 90.0

    # Early Bird: enrolled on or before (batch start date + 7 days), directional

    early_bird = False
    early_bird_at = None
    for enrollment in enrollments:
        batch_e = BatchEnrollment.objects.filter(
            user=user, batch__cohort=enrollment.cohort
        ).select_related('batch').first()
        if batch_e and batch_e.batch.start_date:
            enrolled_date = enrollment.enrolled_at.date()
            deadline = batch_e.batch.start_date + timedelta(days=7)
            if enrolled_date <= deadline:
                early_bird = True
                early_bird_at = enrollment.enrolled_at.isoformat()
                break
    
    # Streak milestone timestamps (new fields — graceful fallback if migration not yet run)
    week_unlocked_at = getattr(streak, 'week_unlocked_at', None)
    month_unlocked_at = getattr(streak, 'month_unlocked_at', None)

    badges = [
        {
            'id': 'first_step',
            'name': 'First Step',
            'description': 'Completed your first lesson',
            'icon': '🎯',
            'unlocked': bool(completed_lesson_ids),
            'unlockedAt': first_lp.completed_at.isoformat() if first_lp else None,
        },
        {
            'id': 'week_warrior',
            'name': 'Week Warrior',
            'description': 'Maintained a 7-day learning streak',
            'icon': '🔥',
            'unlocked': streak.longest_streak >= 7,
            'unlockedAt': week_unlocked_at.isoformat() if week_unlocked_at else None,
        },
        {
            'id': 'month_champion',
            'name': 'Month Champion',
            'description': 'Maintained a 30-day learning streak',
            'icon': '🏆',
            'unlocked': streak.longest_streak >= 30,
            'unlockedAt': month_unlocked_at.isoformat() if month_unlocked_at else None,
        },
        {
            'id': 'quiz_master',
            'name': 'Quiz Master',
            'description': 'Achieved 90%+ MCQ accuracy with 10+ attempts',
            'icon': '🧠',
            'unlocked': quiz_master,
            'unlockedAt': None,
        },
        {
            'id': 'half_way',
            'name': 'Half Way There',
            'description': '50% progress in any course',
            'icon': '⭐',
            'unlocked': half_way,
            'unlockedAt': None,
        },
        {
            'id': 'course_complete',
            'name': 'Course Complete',
            'description': 'Completed 100% of a course',
            'icon': '🎓',
            'unlocked': course_complete,
            'unlockedAt': None,
        },
        {
            'id': 'early_bird',
            'name': 'Early Bird',
            'description': 'Enrolled within the first week of cohort start',
            'icon': '🌅',
            'unlocked': early_bird,
            'unlockedAt': early_bird_at,
        },
        {
            'id': 'dedicated_learner',
            'name': 'Dedicated Learner',
            'description': '50+ total active learning days',
            'icon': '💪',
            'unlocked': streak.total_active_days >= 50,
            'unlockedAt': None,
        },
    ]

    gamification = get_or_create_user_gamification(user)
    level_info = compute_level(gamification.total_xp)
    recent_xp_events = list(
        XPEvent.objects.filter(user=user).select_related('cohort')[:10]
    )
    freeze_logs = [
        {'coveredDate': fl.covered_date.isoformat(), 'source': fl.source}
        for fl in StreakFreezeLog.objects.filter(user=user)[:10]
    ]

    return Response({
        'user': {
            'id': str(user.id),
            'name': user.first_name or user.username,
            'email': user.email,
            'phone': user.phone or '',
            'avatar': user.avatar or '',
            'bio': getattr(user, 'bio', '') or '',
            'linkedinUrl': getattr(user, 'linkedin_url', '') or '',
            'githubUrl': getattr(user, 'github_url', '') or '',
            'location': getattr(user, 'location', '') or '',
            'websiteUrl': getattr(user, 'website_url', '') or '',
            'leaderboardOptOut': bool(getattr(user, 'leaderboard_opt_out', False)),
            'dateJoined': user.date_joined.isoformat(),
        },
        'stats': {
            'totalEnrollments': len(enrollments),
            'lessonsCompleted': len(completed_lesson_ids),
            'totalLessons': sum(ed['totalLessons'] for ed in enrollment_data),
            'currentStreak': streak.current_streak,
            'longestStreak': streak.longest_streak,
            'totalActiveDays': streak.total_active_days,
            'mcqAccuracy': mcq_accuracy,
            'totalMcqAttempts': len(mcq_attempts),
        },
        'gamification': {
            'totalXp': gamification.total_xp,
            'level': level_info['level'],
            'levelTitle': level_info['title'],
            'currentLevelXp': level_info['current_level_xp'],
            'nextLevelXp': level_info['next_level_xp'],
            'xpIntoLevel': level_info['xp_into_level'],
            'xpToNextLevel': level_info['xp_to_next_level'],
            'progressPercent': level_info['progress_percent'],
            'freezeTokens': gamification.freeze_tokens,
            'maxFreezeTokens': MAX_FREEZE_TOKENS,
        },
        'recentXpEvents': XPEventSerializer(recent_xp_events, many=True).data,
        'freezeLogs': freeze_logs,
        'enrollments': enrollment_data,
        'activityHeatmap': heatmap,
        'recentActivity': recent_activity,
        'badges': badges,
    })


def _update_profile(request):
    user = request.user
    data = request.data

    if 'leaderboardOptOut' in data and not isinstance(data['leaderboardOptOut'], bool):
        return Response(
            {'error': 'leaderboardOptOut must be a boolean'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if 'name' in data:
        user.first_name = data['name']
    if 'phone' in data:
        user.phone = data['phone']
    if 'bio' in data:
        user.bio = data['bio']
    if 'linkedinUrl' in data:
        user.linkedin_url = data['linkedinUrl']
    if 'githubUrl' in data:
        user.github_url = data['githubUrl']
    if 'location' in data:
        user.location = data['location']
    if 'websiteUrl' in data:
        user.website_url = data['websiteUrl']
    opt_out_changed = False
    if 'leaderboardOptOut' in data:
        opt_out_changed = (user.leaderboard_opt_out != data['leaderboardOptOut'])
        user.leaderboard_opt_out = data['leaderboardOptOut']

    user.save()
    if opt_out_changed:
        track(
            events.LEADERBOARD_OPT_OUT_TOGGLED,
            user=user,
            request=request,
            properties={'opted_out': user.leaderboard_opt_out},
        )

    return Response({
        'user': {
            'id': str(user.id),
            'name': user.first_name or user.username,
            'email': user.email,
            'phone': user.phone or '',
            'avatar': user.avatar or '',
            'bio': user.bio or '',
            'linkedinUrl': user.linkedin_url or '',
            'githubUrl': user.github_url or '',
            'location': user.location or '',
            'websiteUrl': user.website_url or '',
            'leaderboardOptOut': bool(user.leaderboard_opt_out),
            'dateJoined': user.date_joined.isoformat(),
        }
    })

# ---------------------------------------------------------------------------
# COHORT LEADERBOARD
# ---------------------------------------------------------------------------
def _compute_leaderboard_for_cohort(cohort, current_user):
    """
    Returns (entries, total_members, lessons_map) for all ACTIVE, opted-in
    enrollments in a given cohort.
    Score formula (intentionally simple, tunable):
      - 10 pts  per completed lesson
      - 5  pts  per correct MCQ answer (score field on MCQAttempt)
      - 3  pts  per current streak day
      - 1  pt   per total active day
    """
    # 1. Fetch all active-enrolled, non-opted-out user IDs for this cohort
    active_enrollments = list(
        Enrollment.objects
        .filter(cohort=cohort, status='active', user__leaderboard_opt_out=False)
        .select_related('user')
    )
    user_ids = [e.user_id for e in active_enrollments]
    users_by_id = {e.user_id: e.user for e in active_enrollments}
    if not user_ids:
        return [], 0, {}
    # 2. Lesson completions per user (only lessons belonging to this cohort)
    lesson_counts = (
        LessonProgress.objects
        .filter(
            user_id__in=user_ids,
            completed=True,
            lesson__module__cohort=cohort,
        )
        .values('user_id')
        .annotate(lessons_done=Count('id'))
    )
    lessons_map = {row['user_id']: row['lessons_done'] for row in lesson_counts}
    # 3. MCQ correct answers per user — best attempt per lesson only (prevents
    #    score inflation from retakes: only the highest score per lesson counts)
    best_attempts = (
        MCQAttempt.objects
        .filter(user_id__in=user_ids, lesson__module__cohort=cohort)
        .values('user_id', 'lesson_id')
        .annotate(best_score=Max('score'), best_total=Max('total'))
    )
    mcq_map = {}
    mcq_total_map = {}
    for row in best_attempts:
        uid = row['user_id']
        mcq_map[uid] = mcq_map.get(uid, 0) + row['best_score']
        mcq_total_map[uid] = mcq_total_map.get(uid, 0) + row['best_total']
    # 4. Streaks & gamification profiles per user (bulk, no N+1)
    streaks = (
        UserStreak.objects
        .filter(user_id__in=user_ids)
        .values('user_id', 'current_streak', 'total_active_days', 'longest_streak')
    )
    streak_map = {
        row['user_id']: {
            'current': row['current_streak'],
            'total': row['total_active_days'],
            'longest': row['longest_streak'],
        }
        for row in streaks
    }
    gam_map = {
        row['user_id']: row
        for row in UserGamification.objects.filter(user_id__in=user_ids).values(
            'user_id', 'total_xp', 'level'
        )
    }
    opted_out = bool(current_user and getattr(current_user, 'leaderboard_opt_out', False))
    # 5. Compute scores and build entries
    entries = []
    for uid in user_ids:
        user = users_by_id[uid]
        lessons_done = lessons_map.get(uid, 0)
        correct_mcq = mcq_map.get(uid, 0)
        total_mcq_q = mcq_total_map.get(uid, 0)
        streak_info = streak_map.get(uid, {'current': 0, 'total': 0, 'longest': 0})
        gam_info = gam_map.get(uid, {'total_xp': 0, 'level': 1})
        current_streak = streak_info['current']
        total_active_days = streak_info['total']
        score = (
            lessons_done * 10
            + correct_mcq * 5
            + current_streak * 3
            + total_active_days * 1
        )
        mcq_accuracy = (
            round(correct_mcq / total_mcq_q * 100, 1) if total_mcq_q > 0 else 0.0
        )
        entries.append({
            'userId': uid,
            'name': public_display_name(user),
            'avatar': user.avatar or '',
            'score': score,
            'totalXp': gam_info['total_xp'],
            'level': gam_info['level'],
            'lessonsCompleted': lessons_done,
            'currentStreak': current_streak,
            'longestStreak': streak_info['longest'],
            'totalActiveDays': total_active_days,
            'mcqScore': correct_mcq,
            'mcqAccuracy': mcq_accuracy,
            'scoreBreakdown': {
                'lessons': lessons_done * 10,
                'mcq': correct_mcq * 5,
                'streak': current_streak * 3,
                'activeDays': total_active_days * 1,
            },
            'isCurrentUser': (
                current_user is not None and not opted_out and uid == current_user.id
            ),
        })
    # Sort by score descending, then lessons desc as tiebreaker
    entries.sort(key=lambda e: (-e['score'], -e['lessonsCompleted'], e['userId']))
    # Assign ranks (handle ties: same score → same rank)
    rank = 1
    for i, entry in enumerate(entries):
        if i > 0 and entry['score'] < entries[i - 1]['score']:
            rank = i + 1
        entry['rank'] = rank
    total_members = len(entries)
    # Compute current user's percentile
    if current_user and not opted_out:
        for entry in entries:
            if entry['isCurrentUser']:
                users_below = sum(
                    1 for e in entries if e['score'] < entry['score']
                )
                entry['percentile'] = (
                    round(users_below / total_members * 100, 1)
                    if total_members > 1
                    else 100.0
                )
            else:
                entry['percentile'] = None
    else:
        for entry in entries:
            entry['percentile'] = None
    return entries, total_members, lessons_map
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def cohort_leaderboard(request, slug):
    """
    GET /api/cohorts/<slug>/leaderboard
    Returns a ranked list of all actively-enrolled, opted-in users in the cohort.
    Only accessible to enrolled users (or staff).
    Query params:
      scope    ('all_time' | 'season', default 'all_time')
      season   (optional season slug when scope='season')
      page     (int, default 1)  - page number (rows 4+ are paginated)
      per_page (int, default 20, max 100)
    """
    try:
        cohort = Cohort.objects.get(slug=slug, is_active=True)
    except Cohort.DoesNotExist:
        return Response({'error': 'Cohort not found'}, status=status.HTTP_404_NOT_FOUND)
    # Must be enrolled or staff
    is_enrolled = Enrollment.objects.filter(
        user=request.user, cohort=cohort, status='active'
    ).exists()
    if not (is_enrolled or request.user.is_staff):
        return Response(
            {'error': 'You must be enrolled in this cohort to view its leaderboard.'},
            status=status.HTTP_403_FORBIDDEN,
        )
    scope = request.query_params.get('scope', 'all_time')
    if scope not in ('all_time', 'season'):
        return Response({'error': 'Invalid scope. Must be all_time or season.'}, status=status.HTTP_400_BAD_REQUEST)
    # Pagination params
    try:
        page = max(1, int(request.query_params.get('page', 1)))
    except (ValueError, TypeError):
        page = 1
    try:
        per_page = min(100, max(5, int(request.query_params.get('per_page', 20))))
    except (ValueError, TypeError):
        per_page = 20

    opted_out = bool(getattr(request.user, 'leaderboard_opt_out', False))
    seasons = list(LeaderboardSeason.objects.filter(is_active=True).order_by('-starts_at'))
    active_season = resolve_season(request.query_params.get('season'))

    if scope == 'season':
        if active_season is None:
            all_entries, total_members, lessons_map = [], 0, {}
        else:
            all_entries, total_members, lessons_map = compute_seasonal_cohort_leaderboard(
                active_season, cohort, request.user
            )
    else:
        all_entries, total_members, lessons_map = _compute_leaderboard_for_cohort(cohort, request.user)

    # Podium = top 3
    podium = all_entries[:3]
    # Table entries = rank 4 onwards, paginated
    table_entries = all_entries[3:]
    total_table = len(table_entries)
    total_pages = max(1, -(-total_table // per_page))  # ceiling division
    start = (page - 1) * per_page
    end = start + per_page
    paginated = table_entries[start:end]
    # Current user's entry (None if opted out or not ranked)
    current_user_entry = (
        None
        if opted_out
        else next((e for e in all_entries if e['isCurrentUser']), None)
    )
    return Response({
        'cohort': {
            'id': cohort.id,
            'name': cohort.name,
            'slug': cohort.slug,
            'icon': cohort.icon,
        },
        'scope': scope,
        'optedOut': opted_out,
        'activeSeason': LeaderboardSeasonSerializer(active_season).data if active_season else None,
        'seasons': LeaderboardSeasonSerializer(seasons, many=True).data,
        'totalMembers': total_members,
        'currentUserEntry': current_user_entry,
        'podium': podium,
        'entries': paginated,
        'page': page,
        'totalPages': total_pages,
        'hasNextPage': page < total_pages,
        'relativeContext': build_relative_context(
            all_entries,
            request.user,
            cohort=cohort,
            lessons_map=lessons_map,
            scope=scope,
        ),
    })


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def recent_lessons_view(request):
    if request.method == 'GET':
        recent = RecentlyViewedLesson.objects.filter(user=request.user).select_related(
            'lesson__module__cohort', 'cohort'
        ).order_by('-viewed_at')[:5]
        
        data = []
        for r in recent:
            lesson = r.lesson
            cohort = r.cohort
            data.append({
                'lessonId': lesson.id,
                'lessonTitle': lesson.title,
                'lessonUrl': f"/cohort/{cohort.slug}/curriculum?lesson={lesson.id}",
                'moduleId': lesson.module_id,
                'cohortSlug': cohort.slug,
                'cohortName': cohort.name,
                'type': lesson.lesson_type,
                'viewedAt': int(r.viewed_at.timestamp() * 1000)
            })
        return Response(data)

    if request.method == 'POST':
        lesson_id = request.data.get('lessonId')
        cohort_slug = request.data.get('cohortSlug')
        
        if not lesson_id or not cohort_slug:
            return Response({'error': 'lessonId and cohortSlug required'}, status=status.HTTP_400_BAD_REQUEST)
            
        try:
            lesson = Lesson.objects.get(id=lesson_id)
            cohort = Cohort.objects.get(slug=cohort_slug)
        except (Lesson.DoesNotExist, Cohort.DoesNotExist):
            return Response({'error': 'Invalid lesson or cohort'}, status=status.HTTP_404_NOT_FOUND)
            
        obj, created = RecentlyViewedLesson.objects.get_or_create(
            user=request.user,
            lesson=lesson,
            cohort=cohort
        )
        if not created:
            obj.save() # updates auto_now viewed_at
            
        # Enforce max 5 limit per user
        user_recent_count = RecentlyViewedLesson.objects.filter(user=request.user).count()
        if user_recent_count > 5:
            # Keep the top 5, delete the rest
            ids_to_keep = RecentlyViewedLesson.objects.filter(user=request.user).order_by('-viewed_at').values_list('id', flat=True)[:5]
            RecentlyViewedLesson.objects.filter(user=request.user).exclude(id__in=list(ids_to_keep)).delete()
            
        return Response({'success': True})

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_bookmarks(request):
    """GET /api/progress/bookmarks"""
    bookmarks = BookmarkedLesson.objects.filter(user=request.user).select_related('lesson__module__cohort')
    data = [
        {
            'id': b.id,
            'lessonId': b.lesson.id,
            'lessonTitle': b.lesson.title,
            'cohortName': b.lesson.module.cohort.name,
            'cohortSlug': b.lesson.module.cohort.slug,
            'cohortIcon': b.lesson.module.cohort.icon,
            'bookmarkedAt': b.created_at.isoformat(),
        }
        for b in bookmarks
    ]
    return Response({'bookmarks': data})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def toggle_bookmark(request, lesson_id):
    """POST /api/progress/lesson/<id>/bookmark"""
    try:
        lesson = Lesson.objects.get(id=lesson_id, is_published=True)
    except Lesson.DoesNotExist:
        return Response({'error': 'Lesson not found'}, status=status.HTTP_404_NOT_FOUND)

    bookmark, created = BookmarkedLesson.objects.get_or_create(user=request.user, lesson=lesson)
    if not created:
        bookmark.delete()
        is_bookmarked = False
    else:
        is_bookmarked = True

    track(events.LESSON_BOOKMARK_TOGGLED, user=request.user, request=request, properties={'lesson_id': lesson.id, 'is_bookmarked': is_bookmarked})
    return Response({'isBookmarked': is_bookmarked})
