# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from datetime import datetime, time, timedelta

from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from analytics import events, track

from .models import LeaderboardSeason, QuestDefinition, UserQuest, XPEvent
from .serializers import (
    LeaderboardSeasonSerializer,
    UserQuestSerializer,
    XPEventSerializer,
)
from .services import (
    build_relative_context,
    claim_quest_reward,
    compute_level,
    compute_seasonal_global_leaderboard,
    get_gamification_summary,
    materialize_quests_for_user,
    resolve_season,
)


def _pagination_params(request, default_per_page: int = 20, max_per_page: int = 100):
    try:
        page = max(1, int(request.query_params.get('page', 1)))
    except (ValueError, TypeError):
        page = 1
    try:
        per_page = min(max_per_page, max(5, int(request.query_params.get('per_page', default_per_page))))
    except (ValueError, TypeError):
        per_page = default_per_page
    return page, per_page


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def summary_view(request):
    """GET /api/gamification/summary — user's XP, level, freeze tokens, streak & quest counts."""
    return Response(get_gamification_summary(request.user))


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def quests_view(request):
    """GET /api/gamification/quests — active daily and weekly quests for the current user."""
    today = timezone.localdate()
    quests = materialize_quests_for_user(request.user, target_date=today)
    daily = [q for q in quests if q.quest.period == QuestDefinition.PERIOD_DAILY]
    weekly = [q for q in quests if q.quest.period == QuestDefinition.PERIOD_WEEKLY]

    tz = timezone.get_current_timezone()
    daily_reset_dt = timezone.make_aware(datetime.combine(today + timedelta(days=1), time.min), tz)
    week_start = today - timedelta(days=today.weekday())
    weekly_reset_dt = timezone.make_aware(datetime.combine(week_start + timedelta(days=7), time.min), tz)

    return Response({
        'daily': UserQuestSerializer(daily, many=True).data,
        'weekly': UserQuestSerializer(weekly, many=True).data,
        'dailyResetsAt': daily_reset_dt.isoformat(),
        'weeklyResetsAt': weekly_reset_dt.isoformat(),
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def claim_quest_view(request, user_quest_id):
    """POST /api/gamification/quests/<id>/claim — atomically claim a completed quest's reward."""
    try:
        result = claim_quest_reward(request.user, user_quest_id)
    except UserQuest.DoesNotExist:
        return Response({'error': 'Quest not found.'}, status=status.HTTP_404_NOT_FOUND)
    except ValidationError as exc:
        return Response({'error': exc.message}, status=status.HTTP_400_BAD_REQUEST)

    if result['already_claimed']:
        return Response(
            {
                'error': 'Quest reward already claimed.',
                'code': 'ALREADY_CLAIMED',
                'claimed': False,
                'alreadyClaimed': True,
                'xpAwarded': 0,
            },
            status=status.HTTP_409_CONFLICT,
        )

    uq = result['user_quest']
    level_info = compute_level(result['total_xp'])
    track(
        events.QUEST_CLAIMED,
        user=request.user,
        request=request,
        properties={
            'quest_slug': uq.quest.slug,
            'period': uq.quest.period,
            'xp_awarded': result['xp_awarded'],
            'freeze_tokens_granted': result['freeze_tokens_granted'],
        },
    )
    if result['leveled_up']:
        track(
            events.LEVEL_UP,
            user=request.user,
            request=request,
            properties={'level': result['level'], 'total_xp': result['total_xp']},
        )

    return Response({
        'claimed': True,
        'alreadyClaimed': False,
        'xpAwarded': result['xp_awarded'],
        'freezeTokensGranted': result['freeze_tokens_granted'],
        'totalXp': result['total_xp'],
        'level': result['level'],
        'leveledUp': result['leveled_up'],
        'levelInfo': {
            'level': level_info['level'],
            'title': level_info['title'],
            'totalXp': level_info['total_xp'],
            'currentLevelXp': level_info['current_level_xp'],
            'nextLevelXp': level_info['next_level_xp'],
            'xpIntoLevel': level_info['xp_into_level'],
            'xpToNextLevel': level_info['xp_to_next_level'],
            'progressPercent': level_info['progress_percent'],
        },
        'quest': UserQuestSerializer(uq).data,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def xp_history_view(request):
    """GET /api/gamification/xp-history — paginated immutable XP event ledger for request.user."""
    page, per_page = _pagination_params(request)
    qs = XPEvent.objects.filter(user=request.user).select_related('cohort')
    total_count = qs.count()
    total_pages = max(1, -(-total_count // per_page))
    start = (page - 1) * per_page
    items = list(qs[start:start + per_page])
    return Response({
        'events': XPEventSerializer(items, many=True).data,
        'page': page,
        'totalPages': total_pages,
        'hasNextPage': page < total_pages,
        'totalCount': total_count,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def global_seasonal_leaderboard_view(request):
    """GET /api/gamification/leaderboard — global seasonal XP leaderboard with opt-out & relative context."""
    page, per_page = _pagination_params(request)
    season_slug = request.query_params.get('season')
    season = resolve_season(season_slug)
    seasons = list(LeaderboardSeason.objects.filter(is_active=True).order_by('-starts_at'))
    opted_out = bool(request.user.leaderboard_opt_out)

    if season is None:
        return Response({
            'activeSeason': None,
            'seasons': [],
            'optedOut': opted_out,
            'totalMembers': 0,
            'currentUserEntry': None,
            'podium': [],
            'entries': [],
            'page': 1,
            'totalPages': 1,
            'hasNextPage': False,
            'relativeContext': None,
        })

    all_entries, total_members = compute_seasonal_global_leaderboard(season, request.user)
    podium = all_entries[:3]
    table_entries = all_entries[3:]
    total_pages = max(1, -(-len(table_entries) // per_page))
    start = (page - 1) * per_page
    paginated = table_entries[start:start + per_page]

    current_user_entry = (
        None
        if opted_out
        else next((e for e in all_entries if e['isCurrentUser']), None)
    )

    return Response({
        'activeSeason': LeaderboardSeasonSerializer(season).data,
        'seasons': LeaderboardSeasonSerializer(seasons, many=True).data,
        'optedOut': opted_out,
        'totalMembers': total_members,
        'currentUserEntry': current_user_entry,
        'podium': podium,
        'entries': paginated,
        'page': page,
        'totalPages': total_pages,
        'hasNextPage': page < total_pages,
        'relativeContext': build_relative_context(all_entries, request.user, scope='season'),
    })
