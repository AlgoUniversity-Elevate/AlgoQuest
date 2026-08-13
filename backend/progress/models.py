from django.db import models
from django.conf import settings


class LessonProgress(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='lesson_progress'
    )
    lesson = models.ForeignKey('curriculum.Lesson', on_delete=models.CASCADE)
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    time_spent_seconds = models.IntegerField(default=0)

    # Per-task checklist fields (already present in the DB schema)
    video_completed      = models.BooleanField(default=False)
    notes_completed      = models.BooleanField(default=False)
    mcq_completed        = models.BooleanField(default=False)
    assignment_completed = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'lesson')

    def __str__(self):
        status = '✓' if self.completed else '○'
        return f"{self.user.email} — {self.lesson.title} ({status})"


class MCQAttempt(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='mcq_attempts'
    )
    lesson = models.ForeignKey('curriculum.Lesson', on_delete=models.CASCADE)
    score = models.IntegerField()
    total = models.IntegerField()
    attempted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.email} — {self.lesson.title} ({self.score}/{self.total})"


class UserStreak(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='streak'
    )
    current_streak = models.IntegerField(default=0)
    longest_streak = models.IntegerField(default=0)
    last_active_date = models.DateField(null=True, blank=True)
    total_active_days = models.IntegerField(default=0)

    # Timestamps for streak-based badge unlockedAt
    week_unlocked_at = models.DateTimeField(null=True, blank=True)
    month_unlocked_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.email} — streak: {self.current_streak}"


class DailyActivity(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='daily_activity'
    )
    date = models.DateField()
    lessons_completed = models.IntegerField(default=0)
    minutes_spent = models.IntegerField(default=0)

    class Meta:
        unique_together = ('user', 'date')

    def __str__(self):
        return f"{self.user.email} — {self.date} ({self.lessons_completed} lessons)"

class RecentlyViewedLesson(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='recent_lessons'
    )
    lesson = models.ForeignKey('curriculum.Lesson', on_delete=models.CASCADE)
    cohort = models.ForeignKey('cohorts.Cohort', on_delete=models.CASCADE)
    viewed_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-viewed_at']
        unique_together = ('user', 'lesson', 'cohort')

    def __str__(self):
        return f"{self.user.email} - {self.lesson.title} ({self.viewed_at})"


class BookmarkedLesson(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookmarked_lessons'
    )
    lesson = models.ForeignKey('curriculum.Lesson', on_delete=models.CASCADE, related_name='bookmarks')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'lesson')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.email} bookmarked {self.lesson.title}"


class WeeklyRecap(models.Model):
    """
    One persisted row per (user, week) — the cached deterministic weekly
    metrics (progress.weekly_recap.compute_weekly_metrics) plus, once
    available, a validated AI Learning Coach narrative
    (progress.ai_learning_coach.get_weekly_ai_insights).

    ai_status drives the generation lifecycle (see
    progress.weekly_recap_store for the orchestration logic):

        NOT_GENERATED -> GENERATING -> GENERATED   success. For a HISTORICAL
                                                     week this is terminal —
                                                     at most one successful AI
                                                     call ever. For the
                                                     CURRENT week it is not
                                                     terminal: GENERATED is
                                                     re-claimable once fresh
                                                     evidence has drifted
                                                     meaningfully from
                                                     ai_evidence_snapshot (see
                                                     progress.weekly_recap_staleness)
                                                     — the student explicitly
                                                     triggers that via
                                                     generate_weekly_recap_insight,
                                                     never automatically.
                                     -> FAILED       immediately retryable —
                                                     an explicit "Try Again"
                                                     click may attempt a fresh
                                                     generation no matter how
                                                     recently the previous one
                                                     failed. A row stuck in
                                                     GENERATING (e.g. the
                                                     process died mid-request)
                                                     is retried only once it's
                                                     older than the cooldown —
                                                     that protection is
                                                     unchanged.

    Only the current week is ever mutable in this sense — a week stops being
    eligible for any (re)generation attempt, first or subsequent, the moment
    it's no longer the current week; see get_or_compute_weekly_recap.
    """
    class AiStatus(models.TextChoices):
        NOT_GENERATED = 'not_generated', 'Not generated'
        GENERATING = 'generating', 'Generating'
        GENERATED = 'generated', 'Generated'
        FAILED = 'failed', 'Failed'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='weekly_recaps'
    )
    week_start = models.DateField()
    week_end = models.DateField()

    # Deterministic output of compute_weekly_metrics(), as plain JSON — see
    # progress.weekly_recap_store._metrics_snapshot for the exact shape.
    metrics = models.JSONField(default=dict)

    # Validated 6-field AI Learning Coach output, or null until/unless a
    # generation attempt succeeds.
    ai_insights = models.JSONField(null=True, blank=True)
    # The module-performance evidence (progress.module_performance
    # .ModulePerformance.as_dict(), same shape as metrics['module_performance'])
    # exactly as it stood at the moment ai_insights was last successfully
    # generated. This is what "stale" is computed against on every read of
    # the current week (progress.weekly_recap_staleness) — deliberately a
    # separate field from `metrics`, which keeps refreshing on every request
    # for the current week regardless of AI state, so comparing against
    # "the live metrics" would always show "no change" (comparing a value
    # against itself). Internal bookkeeping only — never exposed by
    # serialize_recap. Null until the first successful generation.
    ai_evidence_snapshot = models.JSONField(null=True, blank=True)
    ai_status = models.CharField(max_length=20, choices=AiStatus.choices, default=AiStatus.NOT_GENERATED)
    # Timestamp of the most recent generation attempt, successful or not —
    # doubles as both "generated at" (once ai_status == GENERATED) and the
    # anchor for the retry cooldown (when FAILED, or stuck GENERATING).
    ai_attempted_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'week_start')
        ordering = ['-week_start']

    def __str__(self):
        return f"{self.user.email} — week of {self.week_start} ({self.ai_status})"
