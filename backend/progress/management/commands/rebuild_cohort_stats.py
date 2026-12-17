# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.core.management.base import BaseCommand

from progress.models import CohortUserStats, LessonProgress, MCQAttempt
from progress.stats import refresh_stats


class Command(BaseCommand):
    help = 'Rebuild CohortUserStats from raw activity'

    def handle(self, *args, **options):
        pairs = set(CohortUserStats.objects.values_list('user_id', 'cohort_id'))
        for model in (LessonProgress, MCQAttempt):
            pairs.update(
                model.objects.values_list('user_id', 'lesson__module__cohort_id')
            )
        for user_id, cohort_id in pairs:
            refresh_stats(user_id, cohort_id)
        self.stdout.write(f'Rebuilt {len(pairs)} rows')
