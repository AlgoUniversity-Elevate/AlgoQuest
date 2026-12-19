# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q


class UserGamification(models.Model):
    """Per-user all-time XP balance, derived level, and streak freeze inventory."""

    MAX_FREEZE_TOKENS = 2

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='gamification',
    )
    total_xp = models.PositiveIntegerField(default=0, db_index=True)
    level = models.PositiveIntegerField(default=1)
    freeze_tokens = models.PositiveSmallIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'User Gamification Profile'
        verbose_name_plural = 'User Gamification Profiles'
        constraints = [
            models.CheckConstraint(
                condition=Q(level__gte=1),
                name='gamification_level_gte_1',
            ),
            models.CheckConstraint(
                condition=Q(freeze_tokens__lte=2),
                name='gamification_freeze_tokens_max_2',
            ),
        ]

    def __str__(self):
        return f"{self.user} — L{self.level} ({self.total_xp} XP)"


class XPEventQuerySet(models.QuerySet):
    """Prevents bulk mutation or deletion of immutable XPEvent ledger rows."""

    def update(self, **kwargs):
        raise ValidationError('XPEvent records are immutable and cannot be updated.')

    def delete(self):
        raise ValidationError('XPEvent records are immutable and cannot be deleted.')


class XPEventManager(models.Manager):
    def get_queryset(self):
        return XPEventQuerySet(self.model, using=self._db)

    def bulk_update(self, objs, fields, batch_size=None):
        raise ValidationError('XPEvent records are immutable and cannot be updated.')


class XPEvent(models.Model):
    """Immutable append-only ledger of every XP award granted to a user."""

    SOURCE_LESSON_COMPLETE = 'lesson_complete'
    SOURCE_AI_QUIZ_PASS = 'ai_quiz_pass'
    SOURCE_VIDEO_NOTE = 'video_note'
    SOURCE_DAILY_QUEST = 'daily_quest'
    SOURCE_WEEKLY_QUEST = 'weekly_quest'
    SOURCE_STREAK_7D = 'streak_7d'
    SOURCE_CHOICES = [
        (SOURCE_LESSON_COMPLETE, 'Lesson Completion'),
        (SOURCE_AI_QUIZ_PASS, 'AI Quiz Pass'),
        (SOURCE_VIDEO_NOTE, 'Video Note'),
        (SOURCE_DAILY_QUEST, 'Daily Quest'),
        (SOURCE_WEEKLY_QUEST, 'Weekly Quest'),
        (SOURCE_STREAK_7D, '7-Day Streak Milestone'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='xp_events',
    )
    cohort = models.ForeignKey(
        'cohorts.Cohort',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='xp_events',
    )
    source_type = models.CharField(max_length=40, choices=SOURCE_CHOICES, db_index=True)
    amount = models.PositiveIntegerField()
    idempotency_key = models.CharField(max_length=160)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    objects = XPEventManager()

    class Meta:
        ordering = ['-created_at', '-id']
        verbose_name = 'XP Event'
        verbose_name_plural = 'XP Events'
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'idempotency_key'],
                name='uniq_xp_event_user_idempotency',
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name='xp_event_amount_positive',
            ),
        ]
        indexes = [
            models.Index(fields=['user', '-created_at'], name='idx_xp_event_user_created'),
            models.Index(fields=['cohort', 'created_at'], name='idx_xp_event_cohort_created'),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError('XPEvent records are immutable and cannot be updated.')
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError('XPEvent records are immutable and cannot be deleted.')

    def __str__(self):
        return f"{self.user} +{self.amount} XP ({self.source_type})"


class StreakFreezeLog(models.Model):
    """Audit log recording each missed calendar day protected by a freeze token."""

    SOURCE_AUTO = 'auto'
    SOURCE_CHOICES = [
        (SOURCE_AUTO, 'Auto Freeze'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='streak_freeze_logs',
    )
    covered_date = models.DateField()
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default=SOURCE_AUTO)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-covered_date', '-id']
        verbose_name = 'Streak Freeze Log'
        verbose_name_plural = 'Streak Freeze Logs'
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'covered_date'],
                name='uniq_streak_freeze_user_date',
            ),
        ]
        indexes = [
            models.Index(fields=['user', '-covered_date'], name='idx_streak_freeze_user_date'),
        ]

    def __str__(self):
        return f"{self.user} freeze on {self.covered_date}"


class QuestDefinition(models.Model):
    """Template defining a daily or weekly quest and its reward."""

    PERIOD_DAILY = 'daily'
    PERIOD_WEEKLY = 'weekly'
    PERIOD_CHOICES = [
        (PERIOD_DAILY, 'Daily'),
        (PERIOD_WEEKLY, 'Weekly'),
    ]

    METRIC_LESSONS_COMPLETED = 'lessons_completed'
    METRIC_AI_QUIZZES_PASSED = 'ai_quizzes_passed'
    METRIC_NOTES_CREATED = 'notes_created'
    METRIC_CHOICES = [
        (METRIC_LESSONS_COMPLETED, 'Lessons Completed'),
        (METRIC_AI_QUIZZES_PASSED, 'AI Quizzes Passed'),
        (METRIC_NOTES_CREATED, 'Video Notes Created'),
    ]

    slug = models.SlugField(max_length=80, unique=True)
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    period = models.CharField(max_length=16, choices=PERIOD_CHOICES, db_index=True)
    metric = models.CharField(max_length=32, choices=METRIC_CHOICES)
    target_value = models.PositiveIntegerField()
    xp_reward = models.PositiveIntegerField()
    freeze_token_reward = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['period', 'id']
        verbose_name = 'Quest Definition'
        verbose_name_plural = 'Quest Definitions'
        constraints = [
            models.CheckConstraint(
                condition=Q(target_value__gt=0),
                name='quest_def_target_positive',
            ),
            models.CheckConstraint(
                condition=Q(xp_reward__gt=0),
                name='quest_def_xp_positive',
            ),
        ]

    def __str__(self):
        return f"[{self.period}] {self.title}"


class UserQuest(models.Model):
    """Per-user quest progress and claim state for a specific daily/weekly window."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='quests',
    )
    quest = models.ForeignKey(
        QuestDefinition,
        on_delete=models.CASCADE,
        related_name='user_quests',
    )
    period_start = models.DateField(db_index=True)
    period_end = models.DateField()
    progress_value = models.PositiveIntegerField(default=0)
    completed_at = models.DateTimeField(null=True, blank=True)
    claimed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-period_start', 'quest_id']
        verbose_name = 'User Quest'
        verbose_name_plural = 'User Quests'
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'quest', 'period_start'],
                name='uniq_user_quest_period',
            ),
            models.CheckConstraint(
                condition=Q(period_end__gte=F('period_start')),
                name='user_quest_end_gte_start',
            ),
        ]
        indexes = [
            models.Index(fields=['user', 'period_start', 'period_end'], name='idx_user_quest_window'),
        ]

    def __str__(self):
        return f"{self.user} — {self.quest.slug} ({self.period_start})"


class QuestContribution(models.Model):
    """Deduplication log ensuring a single action cannot increment a UserQuest twice."""

    user_quest = models.ForeignKey(
        UserQuest,
        on_delete=models.CASCADE,
        related_name='contributions',
    )
    contribution_key = models.CharField(max_length=160)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Quest Contribution'
        verbose_name_plural = 'Quest Contributions'
        constraints = [
            models.UniqueConstraint(
                fields=['user_quest', 'contribution_key'],
                name='uniq_quest_contribution_key',
            ),
        ]

    def __str__(self):
        return f"{self.user_quest_id}: {self.contribution_key}"


class LeaderboardSeason(models.Model):
    """Time-bounded season for seasonal XP leaderboards."""

    slug = models.SlugField(max_length=80, unique=True)
    name = models.CharField(max_length=160)
    starts_at = models.DateTimeField(db_index=True)
    ends_at = models.DateTimeField()
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-starts_at']
        verbose_name = 'Leaderboard Season'
        verbose_name_plural = 'Leaderboard Seasons'
        constraints = [
            models.CheckConstraint(
                condition=Q(ends_at__gt=F('starts_at')),
                name='season_ends_after_starts',
            ),
        ]

    def __str__(self):
        return self.name


class SeasonStanding(models.Model):
    """Materialized seasonal XP total per user (and optional cohort) for fast rankings."""

    season = models.ForeignKey(
        LeaderboardSeason,
        on_delete=models.CASCADE,
        related_name='standings',
    )
    cohort = models.ForeignKey(
        'cohorts.Cohort',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='season_standings',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='season_standings',
    )
    xp = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-xp', 'user_id']
        verbose_name = 'Season Standing'
        verbose_name_plural = 'Season Standings'
        constraints = [
            # Partial unique constraints enforce uniqueness for both cohort-scoped
            # standings and global (cohort IS NULL) standings on SQLite and PostgreSQL.
            models.UniqueConstraint(
                fields=['season', 'cohort', 'user'],
                condition=Q(cohort__isnull=False),
                name='uniq_season_cohort_user_nonnull',
            ),
            models.UniqueConstraint(
                fields=['season', 'user'],
                condition=Q(cohort__isnull=True),
                name='uniq_season_global_user_null',
            ),
        ]
        indexes = [
            models.Index(fields=['season', 'cohort', '-xp'], name='idx_season_standing_board'),
        ]

    def __str__(self):
        scope = self.cohort.slug if self.cohort_id else 'global'
        return f"{self.season.slug} [{scope}] {self.user}: {self.xp} XP"
