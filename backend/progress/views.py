from datetime import date, timedelta

from django.db.models import (
    Count, Q, Sum, FloatField, IntegerField, Value, Case, When
)
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response


from batches.models import BatchEnrollment
from cohorts.models import Cohort
from curriculum.models import Lesson, Module
from enrollments.models import Enrollment

from .models import DailyActivity, LessonProgress, MCQAttempt, UserStreak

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

    today = timezone.now().date()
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
    # 6. Update streak (only when marking as complete)
    current_streak = 0
    if completed:
        streak, _ = UserStreak.objects.get_or_create(user=request.user)
        if streak.last_active_date != today:
            if streak.last_active_date == today - timedelta(days=1):
                streak.current_streak += 1
            else:
                streak.current_streak = 1
            streak.longest_streak = max(streak.longest_streak, streak.current_streak)
            streak.last_active_date = today
            streak.total_active_days += 1
            streak.save()
            current_streak = streak.current_streak
    return Response({
        'completed': progress.completed,
        'streakDay': current_streak,
    })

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
    return Response({'completed': progress.completed, 'streakDay': current_streak})
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def submit_mcq(request, lesson_id):
    """Record an MCQ attempt — used to unlock the quiz_master badge."""
    try:
        lesson = Lesson.objects.select_related('module__cohort').get(
            id=lesson_id, is_published=True
        )
    except Lesson.DoesNotExist:
        return Response({'error': 'Lesson not found'}, status=status.HTTP_404_NOT_FOUND)
    cohort = lesson.module.cohort
    if not Enrollment.objects.filter(user=request.user, cohort=cohort, status='active').exists():
        return Response({'error': 'Not enrolled in this course'}, status=status.HTTP_403_FORBIDDEN)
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

    return Response({
<<<<<<< HEAD
        'lessonId':       lesson_id,
        'checklist':      checklist,
        'completedCount': completed_count,
        'totalCount':     total_count,
        'lessonComplete': lesson_complete,
    })
=======
        'id': attempt.id,
        'score': attempt.score,
        'total': attempt.total,
        'attemptedAt': attempt.attempted_at.isoformat(),
    }, status=status.HTTP_201_CREATED)
>>>>>>> d3f7d7a (remove patch files modify migration and integrate weekly and monthly unlock)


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

        for module in modules:
            lessons = [l for l in module.lessons.all() if l.is_published]
            m_total = len(lessons)
            m_completed = sum(1 for l in lessons if l.id in completed_lesson_ids)
            cohort_total += m_total
            cohort_completed_count += m_completed

            modules_data.append({
                'id': module.id,
                'title': module.title,
                'order': module.order,
                'lessonsCompleted': m_completed,
                'totalLessons': m_total,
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
            'modules': modules_data,
        })

    # Activity heatmap — last 180 days
    today = date.today()
    start_date = today - timedelta(days=179)
    daily_activities = DailyActivity.objects.filter(
        user=user, date__gte=start_date
    ).order_by('date')
    activity_map = {da.date: da.lessons_completed for da in daily_activities}
    heatmap = [
        {
            'date': (start_date + timedelta(days=i)).isoformat(),
            'count': activity_map.get(start_date + timedelta(days=i), 0),
        }
        for i in range(180)
    ]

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
        'enrollments': enrollment_data,
        'activityHeatmap': heatmap,
        'recentActivity': recent_activity,
        'badges': badges,
    })


def _update_profile(request):
    user = request.user
    data = request.data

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

    user.save()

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
            'dateJoined': user.date_joined.isoformat(),
        }
    })

# ---------------------------------------------------------------------------
# COHORT LEADERBOARD
# ---------------------------------------------------------------------------
def _compute_leaderboard_for_cohort(cohort, current_user):
    """
    Returns a sorted list of leaderboard entries for all ACTIVE enrollments
    in a given cohort.
    Score formula (intentionally simple, tunable):
      - 10 pts  per completed lesson
      - 5  pts  per correct MCQ answer (score field on MCQAttempt)
      - 3  pts  per current streak day
      - 1  pt   per total active day
    """
    # 1. Fetch all active-enrolled user IDs for this cohort
    active_enrollments = (
        Enrollment.objects
        .filter(cohort=cohort, status='active')
        .select_related('user')
    )
    user_ids = [e.user_id for e in active_enrollments]
    users_by_id = {e.user_id: e.user for e in active_enrollments}
    if not user_ids:
        return [], 0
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
    # 3. MCQ correct answers per user (lessons in this cohort only)
    mcq_scores = (
        MCQAttempt.objects
        .filter(
            user_id__in=user_ids,
            lesson__module__cohort=cohort,
        )
        .values('user_id')
        .annotate(total_correct=Coalesce(Sum('score'), Value(0)))
    )
    mcq_map = {row['user_id']: row['total_correct'] for row in mcq_scores}
    # 4. Streaks per user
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
    # 5. MCQ total attempts per user (for accuracy display)
    mcq_attempts_count = (
        MCQAttempt.objects
        .filter(user_id__in=user_ids, lesson__module__cohort=cohort)
        .values('user_id')
        .annotate(total_q=Coalesce(Sum('total'), Value(0)))
    )
    mcq_total_map = {row['user_id']: row['total_q'] for row in mcq_attempts_count}
    # 6. Compute scores and build entries
    entries = []
    for uid in user_ids:
        user = users_by_id[uid]
        lessons_done = lessons_map.get(uid, 0)
        correct_mcq = mcq_map.get(uid, 0)
        total_mcq_q = mcq_total_map.get(uid, 0)
        streak_info = streak_map.get(uid, {'current': 0, 'total': 0, 'longest': 0})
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
            'name': user.first_name or user.username,
            'avatar': user.avatar or '',
            'score': score,
            'lessonsCompleted': lessons_done,
            'currentStreak': current_streak,
            'longestStreak': streak_info['longest'],
            'totalActiveDays': total_active_days,
            'mcqScore': correct_mcq,
            'mcqAccuracy': mcq_accuracy,
            'isCurrentUser': (current_user is not None and uid == current_user.id),
        })
    # Sort by score descending, then lessons desc as tiebreaker
    entries.sort(key=lambda e: (-e['score'], -e['lessonsCompleted']))
    # Assign ranks (handle ties: same score → same rank)
    rank = 1
    for i, entry in enumerate(entries):
        if i > 0 and entry['score'] < entries[i - 1]['score']:
            rank = i + 1
        entry['rank'] = rank
    total_members = len(entries)
    # Compute current user's percentile
    if current_user:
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
    return entries, total_members
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def cohort_leaderboard(request, slug):
    """
    GET /api/cohorts/<slug>/leaderboard
    Returns a ranked list of all actively-enrolled users in the cohort.
    Only accessible to enrolled users (or staff).
    Query params:
      page     (int, default 1)  - page number (rows 4+ are paginated)
      per_page (int, default 20, max 100)
    Response:
    {
      "cohort": { "id": 1, "name": "...", "slug": "..." },
      "totalMembers": 42,
      "currentUserEntry": { ...rank, score, percentile... } | null,
      "podium": [ top-3 entries ],
      "entries": [ paginated entries starting from rank 4 ],
      "page": 1,
      "totalPages": 3,
      "hasNextPage": true
    }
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
    # Pagination params
    try:
        page = max(1, int(request.query_params.get('page', 1)))
    except (ValueError, TypeError):
        page = 1
    try:
        per_page = min(100, max(5, int(request.query_params.get('per_page', 20))))
    except (ValueError, TypeError):
        per_page = 20
    all_entries, total_members = _compute_leaderboard_for_cohort(cohort, request.user)
    # Podium = top 3
    podium = all_entries[:3]
    # Table entries = rank 4 onwards, paginated
    table_entries = all_entries[3:]
    total_table = len(table_entries)
    total_pages = max(1, -(-total_table // per_page))  # ceiling division
    start = (page - 1) * per_page
    end = start + per_page
    paginated = table_entries[start:end]
    # Current user's entry (could be in podium or table)
    current_user_entry = next(
        (e for e in all_entries if e['isCurrentUser']), None
    )
    return Response({
        'cohort': {
            'id': cohort.id,
            'name': cohort.name,
            'slug': cohort.slug,
            'icon': cohort.icon,
        },
        'totalMembers': total_members,
        'currentUserEntry': current_user_entry,
        'podium': podium,
        'entries': paginated,
        'page': page,
        'totalPages': total_pages,
        'hasNextPage': page < total_pages,
    })