# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.apps import apps
from django.contrib.auth import get_user_model
from django.db.models import Max

from .models import CohortUserStats, LessonProgress, MCQAttempt


def refresh_stats(user_id, cohort_id):
    Cohort = apps.get_model('cohorts', 'Cohort')
    if not (get_user_model().objects.filter(pk=user_id).exists()
            and Cohort.objects.filter(pk=cohort_id).exists()):
        return

    lessons_done = LessonProgress.objects.filter(
        user_id=user_id, completed=True, lesson__module__cohort_id=cohort_id
    ).count()
    best = list(
        MCQAttempt.objects
        .filter(user_id=user_id, lesson__module__cohort_id=cohort_id)
        .values('lesson_id')
        .annotate(best_score=Max('score'), best_total=Max('total'))
    )
    CohortUserStats.objects.update_or_create(
        user_id=user_id,
        cohort_id=cohort_id,
        defaults={
            'lessons_done': lessons_done,
            'mcq_correct': sum(r['best_score'] for r in best),
            'mcq_total': sum(r['best_total'] for r in best),
        },
    )
