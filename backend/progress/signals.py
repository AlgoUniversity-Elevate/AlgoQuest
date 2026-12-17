# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.apps import apps
from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import LessonProgress, MCQAttempt
from .stats import refresh_stats


@receiver([post_save, post_delete], sender=LessonProgress)
@receiver([post_save, post_delete], sender=MCQAttempt)
def update_cohort_stats(sender, instance, **kwargs):
    Lesson = apps.get_model('curriculum', 'Lesson')
    cohort_id = (
        Lesson.objects.filter(pk=instance.lesson_id)
        .values_list('module__cohort_id', flat=True)
        .first()
    )
    if cohort_id:
        user_id = instance.user_id
        transaction.on_commit(lambda: refresh_stats(user_id, cohort_id))
