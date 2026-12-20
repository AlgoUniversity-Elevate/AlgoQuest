import datetime
from django.db.models import Avg, Count, Q, Sum
from django.utils import timezone

from curriculum.models import Lesson
from progress.models import DailyActivity, LessonProgress, MCQAttempt


def get_cohort_analytics(cohort, days: int = 30):
    lessons = list(
        Lesson.objects.filter(module__cohort=cohort)
        .select_related('module')
        .order_by('module__order', 'order')
    )
    lesson_ids = [lesson.id for lesson in lessons]

    progress_rows = (
        LessonProgress.objects.filter(lesson_id__in=lesson_ids)
        .values('lesson_id')
        .annotate(
            started=Count('id'),
            completed=Count('id', filter=Q(completed=True)),
            avg_time_seconds=Avg('time_spent_seconds'),
        )
    )
    progress_by_lesson = {row['lesson_id']: row for row in progress_rows}

    completion_funnel = []
    for lesson in lessons:
        row = progress_by_lesson.get(lesson.id, {})
        started = row.get('started', 0)
        completed = row.get('completed', 0)
        drop_off_count = max(started - completed, 0)
        drop_off_rate = round((drop_off_count / started) * 100, 2) if started else 0.0
        completion_funnel.append({
            'lesson_id': lesson.id,
            'lesson_title': lesson.title,
            'module_title': lesson.module.title,
            'started': started,
            'completed': completed,
            'drop_off_count': drop_off_count,
            'drop_off_rate': drop_off_rate,
            'avg_time_seconds': round(row.get('avg_time_seconds') or 0, 1),
        })

    top_dropoff_lessons = sorted(
        [item for item in completion_funnel if item['started'] > 0],
        key=lambda x: (x['drop_off_rate'], x['drop_off_count']),
        reverse=True,
    )[:5]

    mcq_rows = (
        MCQAttempt.objects.filter(lesson_id__in=lesson_ids)
        .values('lesson_id')
        .annotate(
            attempts=Count('id'),
            total_correct=Sum('score'),
            total_questions=Sum('total'),
        )
    )
    mcq_by_lesson = {row['lesson_id']: row for row in mcq_rows}

    mcq_difficulty = []
    for lesson in lessons:
        row = mcq_by_lesson.get(lesson.id)
        if not row or not row['total_questions']:
            continue
        correct = row['total_correct'] or 0
        total_q = row['total_questions']
        miss_rate = round(((total_q - correct) / total_q) * 100, 2)
        mcq_difficulty.append({
            'lesson_id': lesson.id,
            'lesson_title': lesson.title,
            'module_title': lesson.module.title,
            'attempts': row['attempts'],
            'miss_rate': miss_rate,
        })
    mcq_difficulty.sort(key=lambda x: x['miss_rate'], reverse=True)

    since = timezone.now().date() - datetime.timedelta(days=days - 1)
    activity_rows = (
        DailyActivity.objects.filter(date__gte=since)
        .values('date')
        .annotate(
            active_learners=Count('user', distinct=True),
            lessons_completed=Sum('lessons_completed'),
            minutes_spent=Sum('minutes_spent'),
        )
        .order_by('date')
    )
    engagement_heatmap = [
        {
            'date': row['date'].isoformat(),
            'active_learners': row['active_learners'],
            'lessons_completed': row['lessons_completed'] or 0,
            'minutes_spent': row['minutes_spent'] or 0,
        }
        for row in activity_rows
    ]

    return {
        'cohort': cohort.slug,
        'days': days,
        'top_dropoff_lessons': top_dropoff_lessons,
        'completion_funnel': completion_funnel,
        'mcq_difficulty': mcq_difficulty,
        'engagement_heatmap': engagement_heatmap,
    }
