# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import datetime
import functools
import math
import time
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError, OperationalError, connection, transaction
from django.db.models import Count, F
from django.utils import timezone
import statistics

from cohorts.models import Cohort
from curriculum.models import Lesson
from enrollments.models import Enrollment
from progress.models import LessonProgress, UserStreak

from .constants import (
    AI_QUIZ_PASS_THRESHOLD_PERCENT,
    LEVEL_TITLES,
    MAX_FREEZE_TOKENS,
    MAX_REWARDED_NOTES_PER_DAY,
    XP_AI_QUIZ_PASS,
    XP_LESSON_COMPLETE,
    XP_STREAK_7D,
    XP_VIDEO_NOTE,
)
from .models import (
    LeaderboardSeason,
    QuestContribution,
    QuestDefinition,
    SeasonStanding,
    StreakFreezeLog,
    UserGamification,
    UserQuest,
    XPEvent,
)


def xp_for_level(level: int) -> int:
    """Minimum cumulative XP required to reach level L: 50 * L * (L - 1)."""
    if level <= 1:
        return 0
    return 50 * level * (level - 1)


def compute_level(total_xp: int) -> dict:
    """Compute level progression details from total XP using 50 * L * (L - 1)."""
    xp = max(0, int(total_xp))
    # Solve 50 * L * (L - 1) <= xp  <=>  (2L - 1)^2 <= 1 + 4 * (xp // 50)
    level = (1 + math.isqrt(1 + 4 * (xp // 50))) // 2
    level = max(1, level)

    current_level_xp = xp_for_level(level)
    next_level_xp = xp_for_level(level + 1)
    span = next_level_xp - current_level_xp
    xp_into_level = xp - current_level_xp
    xp_to_next_level = next_level_xp - xp
    progress_percent = round((xp_into_level / span) * 100, 1) if span > 0 else 0.0

    title_idx = min(level - 1, len(LEVEL_TITLES) - 1)
    return {
        'level': level,
        'title': LEVEL_TITLES[title_idx],
        'total_xp': xp,
        'current_level_xp': current_level_xp,
        'next_level_xp': next_level_xp,
        'xp_into_level': xp_into_level,
        'xp_to_next_level': xp_to_next_level,
        'progress_percent': progress_percent,
    }


def _retry_on_sqlite_lock(fn):
    """
    On SQLite, concurrent transactions that upgrade from a read to a write lock can
    raise OperationalError ('database is locked' / 'database table is locked').
    Retry safely at transaction boundaries when running on SQLite.
    """
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if connection.vendor != 'sqlite' or connection.in_atomic_block:
            return fn(*args, **kwargs)

        max_attempts = 8
        for attempt in range(max_attempts):
            try:
                return fn(*args, **kwargs)
            except OperationalError as exc:
                if 'locked' not in str(exc).lower() or attempt == max_attempts - 1:
                    raise
                time.sleep(0.01 * (2 ** attempt))

    return wrapper


@_retry_on_sqlite_lock
def get_or_create_user_gamification(user) -> UserGamification:
    """Race-safe getter/creator for a user's UserGamification profile."""
    try:
        return UserGamification.objects.get(user=user)
    except UserGamification.DoesNotExist:
        try:
            with transaction.atomic():
                return UserGamification.objects.create(user=user)
        except IntegrityError:
            return UserGamification.objects.get(user=user)


def _lock_user_gamification(user) -> UserGamification:
    """Acquire a row lock on UserGamification, creating it safely on first access."""
    try:
        return UserGamification.objects.select_for_update().get(user=user)
    except UserGamification.DoesNotExist:
        try:
            with transaction.atomic():
                UserGamification.objects.create(user=user)
        except IntegrityError:
            pass
        return UserGamification.objects.select_for_update().get(user=user)


def _lock_user_streak(user) -> UserStreak:
    """Acquire a row lock on UserStreak, creating it safely on first access."""
    try:
        return UserStreak.objects.select_for_update().get(user=user)
    except UserStreak.DoesNotExist:
        try:
            with transaction.atomic():
                UserStreak.objects.create(user=user)
        except IntegrityError:
            pass
        return UserStreak.objects.select_for_update().get(user=user)


def _increment_season_standing(season: LeaderboardSeason, cohort, user, amount: int) -> None:
    """Atomically create/increment a SeasonStanding row for a season and optional cohort."""
    updated = SeasonStanding.objects.filter(
        season=season, cohort=cohort, user=user
    ).update(xp=F('xp') + amount, updated_at=timezone.now())
    if updated:
        return
    try:
        with transaction.atomic():
            SeasonStanding.objects.create(season=season, cohort=cohort, user=user, xp=amount)
    except IntegrityError:
        SeasonStanding.objects.filter(
            season=season, cohort=cohort, user=user
        ).update(xp=F('xp') + amount, updated_at=timezone.now())


@_retry_on_sqlite_lock
def award_xp(
    *,
    user,
    source_type: str,
    amount: int,
    idempotency_key: str,
    cohort=None,
    metadata: dict | None = None,
    awarded_at=None,
) -> dict:
    """
    Atomically record an immutable XPEvent and update UserGamification + active SeasonStandings.

    Idempotency is enforced at the database layer via UniqueConstraint(user, idempotency_key).
    """
    if amount <= 0:
        raise ValueError('XP amount must be positive.')
    if not idempotency_key:
        raise ValueError('idempotency_key is required.')

    now = awarded_at or timezone.now()

    with transaction.atomic():
        gamification = _lock_user_gamification(user)

        try:
            with transaction.atomic():
                event = XPEvent.objects.create(
                    user=user,
                    cohort=cohort,
                    source_type=source_type,
                    amount=amount,
                    idempotency_key=idempotency_key,
                    metadata=metadata or {},
                )
        except IntegrityError:
            if not XPEvent.objects.filter(
                user=user,
                idempotency_key=idempotency_key,
            ).exists():
                raise
            level_info = compute_level(gamification.total_xp)
            return {
                'awarded': False,
                'xp_awarded': 0,
                'total_xp': gamification.total_xp,
                'level': gamification.level,
                'leveled_up': False,
                'level_info': level_info,
                'event': None,
            }

        old_level = gamification.level
        new_total_xp = gamification.total_xp + amount
        level_info = compute_level(new_total_xp)
        new_level = level_info['level']

        gamification.total_xp = new_total_xp
        gamification.level = new_level
        gamification.save(update_fields=['total_xp', 'level', 'updated_at'])

        active_seasons = LeaderboardSeason.objects.filter(
            is_active=True,
            starts_at__lte=now,
            ends_at__gt=now,
        )
        for season in active_seasons:
            _increment_season_standing(season, None, user, amount)
            if cohort is not None:
                _increment_season_standing(season, cohort, user, amount)

        return {
            'awarded': True,
            'xp_awarded': amount,
            'total_xp': new_total_xp,
            'level': new_level,
            'leveled_up': new_level > old_level,
            'level_info': level_info,
            'event': event,
        }


def _grant_freeze_token(gamification: UserGamification, count: int = 1) -> int:
    """Increase freeze_tokens up to MAX_FREEZE_TOKENS. Caller must hold row lock."""
    if count <= 0 or gamification.freeze_tokens >= MAX_FREEZE_TOKENS:
        return 0
    new_balance = min(gamification.freeze_tokens + count, MAX_FREEZE_TOKENS)
    granted = new_balance - gamification.freeze_tokens
    gamification.freeze_tokens = new_balance
    gamification.save(update_fields=['freeze_tokens', 'updated_at'])
    return granted


@_retry_on_sqlite_lock
def record_streak_activity(user, activity_date: datetime.date | None = None) -> dict:
    """
    Update UserStreak using timezone.localdate(), applying freeze tokens for 1-day gaps
    and granting 7-day milestone XP + freeze token idempotently.

    A frozen missed day preserves the streak but is never counted as an active day.
    """
    today = activity_date or timezone.localdate()

    with transaction.atomic():
        gamification = _lock_user_gamification(user)
        streak = _lock_user_streak(user)

        freeze_used = False
        frozen_date = None
        milestone_xp_awarded = 0
        freeze_tokens_granted = 0
        streak_updated = False

        if streak.last_active_date is None:
            streak.current_streak = 1
            streak.total_active_days += 1
            streak.last_active_date = today
            streak_updated = True
        else:
            gap = (today - streak.last_active_date).days
            if gap == 1:
                streak.current_streak += 1
                streak.total_active_days += 1
                streak.last_active_date = today
                streak_updated = True
            elif gap == 2:
                covered_date = today - timedelta(days=1)
                if gamification.freeze_tokens > 0:
                    try:
                        with transaction.atomic():
                            StreakFreezeLog.objects.create(
                                user=user,
                                covered_date=covered_date,
                                source=StreakFreezeLog.SOURCE_AUTO,
                            )
                        gamification.freeze_tokens -= 1
                        gamification.save(update_fields=['freeze_tokens', 'updated_at'])
                        freeze_used = True
                        frozen_date = covered_date
                        streak.current_streak += 1
                    except IntegrityError:
                        # A freeze was already logged for this missed date; preserve streak without double-consuming.
                        streak.current_streak += 1
                else:
                    streak.current_streak = 1
                streak.total_active_days += 1
                streak.last_active_date = today
                streak_updated = True
            elif gap >= 3:
                streak.current_streak = 1
                streak.total_active_days += 1
                streak.last_active_date = today
                streak_updated = True

        if streak_updated:
            streak.longest_streak = max(streak.longest_streak, streak.current_streak)
            now = timezone.now()
            if streak.current_streak >= 7 and not streak.week_unlocked_at:
                streak.week_unlocked_at = now
            if streak.current_streak >= 30 and not streak.month_unlocked_at:
                streak.month_unlocked_at = now
            streak.save()

            if streak.current_streak > 0 and streak.current_streak % 7 == 0:
                milestone_result = award_xp(
                    user=user,
                    source_type=XPEvent.SOURCE_STREAK_7D,
                    amount=XP_STREAK_7D,
                    idempotency_key=f"streak_7d:{today.isoformat()}",
                    metadata={'streak_day': streak.current_streak},
                )
                if milestone_result['awarded']:
                    milestone_xp_awarded = milestone_result['xp_awarded']
                    gamification.refresh_from_db()
                    freeze_tokens_granted = _grant_freeze_token(gamification, 1)

        return {
            'current_streak': streak.current_streak,
            'longest_streak': streak.longest_streak,
            'total_active_days': streak.total_active_days,
            'last_active_date': streak.last_active_date,
            'freeze_tokens': gamification.freeze_tokens,
            'freeze_used': freeze_used,
            'frozen_date': frozen_date,
            'milestone_xp_awarded': milestone_xp_awarded,
            'freeze_tokens_granted': freeze_tokens_granted,
        }


def get_quest_period_bounds(
    period: str, target_date: datetime.date | None = None
) -> tuple[datetime.date, datetime.date]:
    """Return inclusive (period_start, period_end) dates for daily or weekly quests."""
    day = target_date or timezone.localdate()
    if period == QuestDefinition.PERIOD_DAILY:
        return day, day
    if period == QuestDefinition.PERIOD_WEEKLY:
        start = day - timedelta(days=day.weekday())
        return start, start + timedelta(days=6)
    raise ValueError(f'Unknown quest period: {period}')


@_retry_on_sqlite_lock
def materialize_quests_for_user(
    user, target_date: datetime.date | None = None
) -> list[UserQuest]:
    """Safely materialize active daily and weekly UserQuest instances for target_date."""
    day = target_date or timezone.localdate()
    definitions = list(QuestDefinition.objects.filter(is_active=True).order_by('period', 'id'))
    quests = []
    for definition in definitions:
        period_start, period_end = get_quest_period_bounds(definition.period, day)
        try:
            uq = UserQuest.objects.select_related('quest').get(
                user=user, quest=definition, period_start=period_start
            )
        except UserQuest.DoesNotExist:
            try:
                with transaction.atomic():
                    uq = UserQuest.objects.create(
                        user=user,
                        quest=definition,
                        period_start=period_start,
                        period_end=period_end,
                    )
                    uq.quest = definition
            except IntegrityError:
                uq = UserQuest.objects.select_related('quest').get(
                    user=user, quest=definition, period_start=period_start
                )
        quests.append(uq)
    return quests


@_retry_on_sqlite_lock
def record_quest_progress(
    user,
    metric: str,
    contribution_key: str,
    increment: int = 1,
    target_date: datetime.date | None = None,
) -> list[UserQuest]:
    """
    Increment progress on active quests matching `metric` at most once per `contribution_key`.
    """
    if increment <= 0:
        raise ValueError('increment must be positive.')
    if not contribution_key:
        raise ValueError('contribution_key is required.')

    day = target_date or timezone.localdate()
    materialized = materialize_quests_for_user(user, target_date=day)
    matching_ids = [uq.id for uq in materialized if uq.quest.metric == metric]
    if not matching_ids:
        return []

    updated_quests = []
    with transaction.atomic():
        locked_quests = (
            UserQuest.objects.select_for_update()
            .select_related('quest')
            .filter(id__in=matching_ids)
            .order_by('id')
        )
        for uq in locked_quests:
            try:
                with transaction.atomic():
                    QuestContribution.objects.create(
                        user_quest=uq,
                        contribution_key=contribution_key,
                    )
            except IntegrityError:
                updated_quests.append(uq)
                continue

            if uq.progress_value < uq.quest.target_value:
                uq.progress_value = min(uq.progress_value + increment, uq.quest.target_value)
                if uq.progress_value >= uq.quest.target_value and uq.completed_at is None:
                    uq.completed_at = timezone.now()
                uq.save(update_fields=['progress_value', 'completed_at', 'updated_at'])
            updated_quests.append(uq)

    return updated_quests


@_retry_on_sqlite_lock
def claim_quest_reward(user, user_quest_id: int) -> dict:
    """
    Atomically and idempotently claim the XP (and optional freeze token) reward for a completed quest.
    """
    with transaction.atomic():
        uq = (
            UserQuest.objects.select_for_update()
            .select_related('quest')
            .get(id=user_quest_id, user=user)
        )
        if uq.progress_value < uq.quest.target_value:
            raise ValidationError('Quest target has not been reached yet.')

        if uq.claimed_at is not None:
            gamification = _lock_user_gamification(user)
            return {
                'claimed': False,
                'already_claimed': True,
                'xp_awarded': 0,
                'freeze_tokens_granted': 0,
                'total_xp': gamification.total_xp,
                'level': gamification.level,
                'leveled_up': False,
                'user_quest': uq,
            }

        source_type = (
            XPEvent.SOURCE_DAILY_QUEST
            if uq.quest.period == QuestDefinition.PERIOD_DAILY
            else XPEvent.SOURCE_WEEKLY_QUEST
        )
        uq.claimed_at = timezone.now()
        uq.save(update_fields=['claimed_at', 'updated_at'])

        xp_result = award_xp(
            user=user,
            source_type=source_type,
            amount=uq.quest.xp_reward,
            idempotency_key=f"quest_claim:{uq.id}",
            metadata={'quest_slug': uq.quest.slug, 'period': uq.quest.period},
        )

        freeze_tokens_granted = 0
        if xp_result['awarded'] and uq.quest.freeze_token_reward > 0:
            gamification = _lock_user_gamification(user)
            freeze_tokens_granted = _grant_freeze_token(gamification, uq.quest.freeze_token_reward)

        return {
            'claimed': True,
            'already_claimed': False,
            'xp_awarded': xp_result['xp_awarded'],
            'freeze_tokens_granted': freeze_tokens_granted,
            'total_xp': xp_result['total_xp'],
            'level': xp_result['level'],
            'leveled_up': xp_result['leveled_up'],
            'user_quest': uq,
        }


@_retry_on_sqlite_lock
def award_video_note_xp(
    user,
    note=None,
    cohort=None,
    activity_date: datetime.date | None = None,
) -> dict:
    """
    Award 5 XP for creating a video note, capped at 3 rewarded notes per user per local day.

    Uses immutable daily slot keys (video_note:<YYYY-MM-DD>:slot:<1|2|3>) so deleting and
    recreating notes on the same day cannot bypass the daily cap.
    """
    today = activity_date or timezone.localdate()
    day_prefix = f"video_note:{today.isoformat()}:slot:"

    with transaction.atomic():
        gamification = _lock_user_gamification(user)

        if note is not None and XPEvent.objects.filter(
            user=user,
            source_type=XPEvent.SOURCE_VIDEO_NOTE,
            metadata__note_id=note.id,
        ).exists():
            return {
                'awarded': False,
                'xp_awarded': 0,
                'total_xp': gamification.total_xp,
                'level': gamification.level,
                'leveled_up': False,
                'daily_rewards_used': XPEvent.objects.filter(
                    user=user,
                    source_type=XPEvent.SOURCE_VIDEO_NOTE,
                    idempotency_key__startswith=day_prefix,
                ).count(),
                'event': None,
            }

        used_keys = set(
            XPEvent.objects.filter(
                user=user,
                source_type=XPEvent.SOURCE_VIDEO_NOTE,
                idempotency_key__startswith=day_prefix,
            ).values_list('idempotency_key', flat=True)
        )

        next_slot = None
        for slot in range(1, MAX_REWARDED_NOTES_PER_DAY + 1):
            candidate = f"{day_prefix}{slot}"
            if candidate not in used_keys:
                next_slot = candidate
                break

        if next_slot is None:
            return {
                'awarded': False,
                'xp_awarded': 0,
                'total_xp': gamification.total_xp,
                'level': gamification.level,
                'leveled_up': False,
                'daily_rewards_used': MAX_REWARDED_NOTES_PER_DAY,
                'event': None,
            }

        metadata = {'date': today.isoformat()}
        if note is not None:
            metadata['note_id'] = note.id
            metadata['lesson_id'] = note.lesson_id

        target_cohort = cohort if cohort is not None else getattr(note, 'cohort', None)
        result = award_xp(
            user=user,
            source_type=XPEvent.SOURCE_VIDEO_NOTE,
            amount=XP_VIDEO_NOTE,
            idempotency_key=next_slot,
            cohort=target_cohort,
            metadata=metadata,
        )
        result['daily_rewards_used'] = len(used_keys) + (1 if result['awarded'] else 0)
        return result


def award_lesson_completion_xp(user, lesson, cohort=None) -> dict:
    """Award 25 XP once per (user, lesson) for completing a lesson."""
    target_cohort = cohort if cohort is not None else lesson.module.cohort
    return award_xp(
        user=user,
        source_type=XPEvent.SOURCE_LESSON_COMPLETE,
        amount=XP_LESSON_COMPLETE,
        idempotency_key=f"lesson_complete:{lesson.id}",
        cohort=target_cohort,
        metadata={'lesson_id': lesson.id},
    )

def award_ai_quiz_pass_xp(user, lesson, score: int, total_questions: int, cohort=None) -> dict:
    """Award 30 XP once per lesson when a server-evaluated AI quiz passes (>= 60%)."""
    if isinstance(total_questions, bool) or not isinstance(total_questions, int):
        raise ValueError('total_questions must be an integer.')

    if total_questions <= 0:
        raise ValueError('total_questions must be positive.')

    if isinstance(score, bool) or not isinstance(score, int):
        raise ValueError('score must be an integer.')

    if score < 0 or score > total_questions:
        raise ValueError('score must be between 0 and total_questions.')

    if score * 100 < total_questions * AI_QUIZ_PASS_THRESHOLD_PERCENT:
        gamification = get_or_create_user_gamification(user)
        return {
            'awarded': False,
            'xp_awarded': 0,
            'total_xp': gamification.total_xp,
            'level': gamification.level,
            'leveled_up': False,
            'level_info': compute_level(gamification.total_xp),
            'event': None,
        }

    target_cohort = cohort if cohort is not None else lesson.module.cohort

    return award_xp(
        user=user,
        source_type=XPEvent.SOURCE_AI_QUIZ_PASS,
        amount=XP_AI_QUIZ_PASS,
        idempotency_key=f"ai_quiz_pass:{lesson.id}",
        cohort=target_cohort,
        metadata={
            'lesson_id': lesson.id,
            'score': score,
            'total_questions': total_questions,
        },
    )


def public_display_name(user) -> str:
    """Return a display name for public leaderboards without exposing email addresses."""
    if user.first_name:
        return user.first_name
    username = user.username or ''
    if '@' in username:
        return username.split('@', 1)[0]
    return username or f'Learner {user.id}'


def get_active_season(now=None) -> LeaderboardSeason | None:
    """Return the currently active LeaderboardSeason, if any."""
    now = now or timezone.now()
    return (
        LeaderboardSeason.objects.filter(
            is_active=True,
            starts_at__lte=now,
            ends_at__gt=now,
        )
        .order_by('-starts_at')
        .first()
    )


def resolve_season(season_slug: str | None = None, now=None) -> LeaderboardSeason | None:
    """Resolve a season by slug, or fall back to active season, then most recent season."""
    if season_slug:
        return LeaderboardSeason.objects.filter(slug=season_slug).first()
    active = get_active_season(now=now)
    if active is not None:
        return active
    return LeaderboardSeason.objects.filter(is_active=True).order_by('-starts_at').first()


def get_gamification_summary(user) -> dict:
    """Return lightweight XP, level, freeze, streak, and active quest counts for a user."""
    gam = get_or_create_user_gamification(user)
    level_info = compute_level(gam.total_xp)
    streak = UserStreak.objects.filter(user=user).first()
    quests = materialize_quests_for_user(user)

    daily = [q for q in quests if q.quest.period == QuestDefinition.PERIOD_DAILY]
    weekly = [q for q in quests if q.quest.period == QuestDefinition.PERIOD_WEEKLY]
    claimable_count = sum(
        1 for q in quests
        if q.progress_value >= q.quest.target_value and q.claimed_at is None
    )

    return {
        'gamification': {
            'totalXp': gam.total_xp,
            'level': level_info['level'],
            'levelTitle': level_info['title'],
            'currentLevelXp': level_info['current_level_xp'],
            'nextLevelXp': level_info['next_level_xp'],
            'xpIntoLevel': level_info['xp_into_level'],
            'xpToNextLevel': level_info['xp_to_next_level'],
            'progressPercent': level_info['progress_percent'],
            'freezeTokens': gam.freeze_tokens,
            'maxFreezeTokens': MAX_FREEZE_TOKENS,
        },
        'streak': {
            'currentStreak': streak.current_streak if streak else 0,
            'longestStreak': streak.longest_streak if streak else 0,
            'totalActiveDays': streak.total_active_days if streak else 0,
            'lastActiveDate': streak.last_active_date.isoformat() if (streak and streak.last_active_date) else None,
        },
        'questsSummary': {
            'dailyCompleted': sum(1 for q in daily if q.progress_value >= q.quest.target_value),
            'dailyTotal': len(daily),
            'weeklyCompleted': sum(1 for q in weekly if q.progress_value >= q.quest.target_value),
            'weeklyTotal': len(weekly),
            'claimableCount': claimable_count,
        },
    }


def _assign_ranks_and_percentile(entries: list[dict], current_user) -> None:
    """Assign competition ranks (ties share rank) and current user's percentile in place."""
    rank = 1
    for i, entry in enumerate(entries):
        if i > 0 and entry['score'] < entries[i - 1]['score']:
            rank = i + 1
        entry['rank'] = rank

    total_members = len(entries)
    opted_out = bool(current_user and getattr(current_user, 'leaderboard_opt_out', False))
    for entry in entries:
        if current_user and not opted_out and entry['isCurrentUser']:
            users_below = sum(1 for e in entries if e['score'] < entry['score'])
            entry['percentile'] = (
                round(users_below / total_members * 100, 1)
                if total_members > 1
                else 100.0
            )
        else:
            entry['percentile'] = None


def build_relative_context(
    entries: list[dict],
    current_user,
    cohort: Cohort | None = None,
    lessons_map: dict[int, int] | None = None,
    scope: str = 'all_time',
) -> dict | None:
    """
    Build relative-progress ranking context (neighboring peers ±2, gap to next rank / top 10,
    and cohort completion vs median) for an opted-in user.
    """
    if current_user is None or getattr(current_user, 'leaderboard_opt_out', False):
        return None

    if scope == 'season':
        eligible_entries = [entry for entry in entries if entry['score'] > 0]
    elif scope == 'all_time':
        ranked_entries = [entry for entry in entries if entry['score'] >= 3]
        almost_entries = [entry for entry in entries if entry['score'] >= 2]
        any_entries = [entry for entry in entries if entry['score'] >= 1]
        if not (
            ranked_entries
            and len(almost_entries) >= 2
            and len(any_entries) >= 3
        ):
            return None
        eligible_entries = ranked_entries
    else:
        raise ValueError(f'Unknown leaderboard scope: {scope}')

    my_idx = next(
        (i for i, entry in enumerate(eligible_entries) if entry['isCurrentUser']),
        None,
    )
    if my_idx is None:
        return None

    me = eligible_entries[my_idx]
    start = max(0, my_idx - 2)
    end = min(len(eligible_entries), my_idx + 3)
    neighbors = eligible_entries[start:end]

    # Points/XP needed to pass the rank immediately above
    points_to_next_rank = 0
    if me['rank'] > 1:
        above = next(
            (
                entry
                for entry in reversed(eligible_entries[:my_idx])
                if entry['score'] > me['score']
            ),
            None,
        )
        if above is not None:
            points_to_next_rank = above['score'] - me['score'] + 1

    # Points/XP needed to enter Top 10
    if me['rank'] <= 10:
        points_to_top_10 = 0
    elif len(eligible_entries) >= 10:
        tenth_score = eligible_entries[9]['score']
        points_to_top_10 = max(1, tenth_score - me['score'] + 1)
    else:
        points_to_top_10 = None

    cohort_progress = None
    if cohort is not None:
        total_lessons = Lesson.objects.filter(
            module__cohort=cohort,
            module__is_published=True,
            is_published=True,
        ).count()
        if lessons_map is None:
            user_ids = [entry['userId'] for entry in eligible_entries]
            lesson_counts = (
                LessonProgress.objects.filter(
                    user_id__in=user_ids,
                    completed=True,
                    lesson__module__cohort=cohort,
                )
                .values('user_id')
                .annotate(lessons_done=Count('id'))
            )
            lessons_map = {row['user_id']: row['lessons_done'] for row in lesson_counts}

        if total_lessons > 0 and eligible_entries:
            percents = [
                min(100.0, round((lessons_map.get(e['userId'], 0) / total_lessons) * 100, 1))
                for e in eligible_entries
            ]
            my_pct = min(100.0, round((lessons_map.get(me['userId'], 0) / total_lessons) * 100, 1))
            cohort_progress = {
                'userProgressPercent': my_pct,
                'cohortAverageProgressPercent': round(sum(percents) / len(percents), 1),
                'cohortMedianProgressPercent': round(float(statistics.median(percents)), 1),
                'totalLessons': total_lessons,
            }
        else:
            cohort_progress = {
                'userProgressPercent': 0.0,
                'cohortAverageProgressPercent': 0.0,
                'cohortMedianProgressPercent': 0.0,
                'totalLessons': total_lessons,
            }

    return {
        'neighbors': neighbors,
        'pointsToNextRank': points_to_next_rank,
        'pointsToTop10': points_to_top_10,
        'cohortProgress': cohort_progress,
    }


def compute_seasonal_cohort_leaderboard(
    season: LeaderboardSeason,
    cohort: Cohort,
    current_user,
) -> tuple[list[dict], int, dict[int, int]]:
    """Compute cohort seasonal XP leaderboard excluding opted-out users."""
    active_enrollments = list(
        Enrollment.objects.filter(
            cohort=cohort,
            status='active',
            user__leaderboard_opt_out=False,
        ).select_related('user')
    )
    user_ids = [e.user_id for e in active_enrollments]
    users_by_id = {e.user_id: e.user for e in active_enrollments}
    if not user_ids:
        return [], 0, {}

    standings_map = dict(
        SeasonStanding.objects.filter(
            season=season,
            cohort=cohort,
            user_id__in=user_ids,
        ).values_list('user_id', 'xp')
    )
    lesson_counts = (
        LessonProgress.objects.filter(
            user_id__in=user_ids,
            completed=True,
            lesson__module__cohort=cohort,
        )
        .values('user_id')
        .annotate(lessons_done=Count('id'))
    )
    lessons_map = {row['user_id']: row['lessons_done'] for row in lesson_counts}

    streaks_map = {
        row['user_id']: row
        for row in UserStreak.objects.filter(user_id__in=user_ids).values(
            'user_id', 'current_streak', 'longest_streak', 'total_active_days'
        )
    }
    gam_map = {
        row['user_id']: row
        for row in UserGamification.objects.filter(user_id__in=user_ids).values(
            'user_id', 'total_xp', 'level'
        )
    }

    entries = []
    for uid in user_ids:
        user = users_by_id[uid]
        seasonal_xp = standings_map.get(uid, 0)
        lessons_done = lessons_map.get(uid, 0)
        streak_row = streaks_map.get(uid, {})
        gam_row = gam_map.get(uid, {})
        entries.append({
            'userId': uid,
            'name': public_display_name(user),
            'avatar': user.avatar or '',
            'score': seasonal_xp,
            'seasonalXp': seasonal_xp,
            'totalXp': gam_row.get('total_xp', 0),
            'level': gam_row.get('level', 1),
            'lessonsCompleted': lessons_done,
            'currentStreak': streak_row.get('current_streak', 0),
            'longestStreak': streak_row.get('longest_streak', 0),
            'totalActiveDays': streak_row.get('total_active_days', 0),
            'mcqScore': 0,
            'mcqAccuracy': 0.0,
            'isCurrentUser': (
                current_user is not None
                and not getattr(current_user, 'leaderboard_opt_out', False)
                and uid == current_user.id
            ),
        })

    entries.sort(key=lambda e: (-e['score'], -e['lessonsCompleted'], e['userId']))
    _assign_ranks_and_percentile(entries, current_user)
    return entries, len(entries), lessons_map


def compute_seasonal_global_leaderboard(
    season: LeaderboardSeason,
    current_user,
) -> tuple[list[dict], int]:
    """Compute platform-wide seasonal XP leaderboard excluding opted-out users."""
    standings = list(
        SeasonStanding.objects.filter(
            season=season,
            cohort__isnull=True,
            user__leaderboard_opt_out=False,
            user__is_active=True,
        )
        .select_related('user')
        .order_by('-xp', 'user_id')
    )
    user_ids = [s.user_id for s in standings]
    if not user_ids:
        return [], 0

    gam_map = {
        row['user_id']: row
        for row in UserGamification.objects.filter(user_id__in=user_ids).values(
            'user_id', 'total_xp', 'level'
        )
    }
    streaks_map = {
        row['user_id']: row
        for row in UserStreak.objects.filter(user_id__in=user_ids).values(
            'user_id', 'current_streak', 'longest_streak', 'total_active_days'
        )
    }

    entries = []
    for standing in standings:
        uid = standing.user_id
        user = standing.user
        gam_row = gam_map.get(uid, {})
        streak_row = streaks_map.get(uid, {})
        entries.append({
            'userId': uid,
            'name': public_display_name(user),
            'avatar': user.avatar or '',
            'score': standing.xp,
            'seasonalXp': standing.xp,
            'totalXp': gam_row.get('total_xp', 0),
            'level': gam_row.get('level', 1),
            'lessonsCompleted': 0,
            'currentStreak': streak_row.get('current_streak', 0),
            'longestStreak': streak_row.get('longest_streak', 0),
            'totalActiveDays': streak_row.get('total_active_days', 0),
            'mcqScore': 0,
            'mcqAccuracy': 0.0,
            'isCurrentUser': (
                current_user is not None
                and not getattr(current_user, 'leaderboard_opt_out', False)
                and uid == current_user.id
            ),
        })

    _assign_ranks_and_percentile(entries, current_user)
    return entries, len(entries)
