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
    """One row per (user, week): cached metrics plus, once available, an AI
    narrative. ai_status: NOT_GENERATED -> GENERATING -> GENERATED/FAILED —
    see weekly_recap_store for the full lifecycle."""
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

    # See weekly_recap_store._metrics_snapshot for the shape.
    metrics = models.JSONField(default=dict)

    ai_insights = models.JSONField(null=True, blank=True)
    # Evidence snapshot at last generation
    # check. Kept separate from `metrics`, which stays live for the current week.
    ai_evidence_snapshot = models.JSONField(null=True, blank=True)
    ai_status = models.CharField(max_length=20, choices=AiStatus.choices, default=AiStatus.NOT_GENERATED)
    # Doubles as "generated at" and the retry-cooldown anchor.
    ai_attempted_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'week_start')
        ordering = ['-week_start']

    def __str__(self):
        return f"{self.user.email} — week of {self.week_start} ({self.ai_status})"
