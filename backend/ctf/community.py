# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Writeups, a player's own progress, and organizer alerts."""
from django.db.models import Count, Sum
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from .models import CheatAlert, CTFEvent, Solve, Writeup
from .serializers import display_name
from .views import _challenge_access, _err, _get_challenge, _get_event, _is_staff

MAX_WRITEUP_LENGTH = 20_000


@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def writeups(request, slug, challenge_id):
    """Visible to people who solved it; in competitions only after the end, so
    a writeup can never hand out a live answer."""
    event = _get_event(request, slug)
    member, error = _challenge_access(request, event)
    if error:
        return error
    challenge = _get_challenge(request, event, challenge_id)
    staff = _is_staff(request.user)
    solved = bool(member and Solve.objects.filter(team=member.team, challenge=challenge).exists())
    ended = event.phase() == CTFEvent.PHASE_ENDED
    can_read = staff or ended or (event.is_practice and solved)

    mine = Writeup.objects.filter(challenge=challenge, user=request.user).first()
    if request.method == 'PUT':
        if not (solved or staff):
            return _err('Solve the challenge before writing it up.', 403, 'not_solved')
        content = request.data.get('content')
        if not isinstance(content, str) or not 50 <= len(content.strip()) <= MAX_WRITEUP_LENGTH:
            return _err(f'A writeup needs 50 to {MAX_WRITEUP_LENGTH} characters.')
        # Every edit goes back to moderation.
        mine, _ = Writeup.objects.update_or_create(
            challenge=challenge, user=request.user,
            defaults={'content': content.strip(), 'is_approved': False})

    published = []
    if can_read:
        published = [
            {'id': w.id, 'author': display_name(w.user), 'content': w.content}
            for w in challenge.writeups.filter(is_approved=True).select_related('user')[:50]
        ]
    return Response({
        'can_read': can_read, 'can_write': solved or staff, 'writeups': published,
        'mine': {'content': mine.content, 'is_approved': mine.is_approved} if mine else None,
    })


BADGES = [
    ('first-solve', 'First flag', lambda s: s['solved'] >= 1),
    ('ten-solves', 'Ten flags', lambda s: s['solved'] >= 10),
    ('fifty-solves', 'Fifty flags', lambda s: s['solved'] >= 50),
    ('first-blood', 'First blood', lambda s: s['first_bloods'] >= 1),
    ('all-rounder', 'Four categories', lambda s: len(s['by_category']) >= 4),
]


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_progress(request):
    """The signed-in player's summary, for AlgoQuest's dashboard and profile."""
    solves = Solve.objects.filter(user=request.user, challenge__event__is_published=True)
    totals = solves.aggregate(score=Sum('challenge__points'), solved=Count('id'))
    summary = {
        'score': totals['score'] or 0,
        'solved': totals['solved'] or 0,
        'first_bloods': solves.filter(is_first_blood=True).count(),
        'by_category': dict(solves.values_list('challenge__category').annotate(n=Count('id')).order_by()),
    }
    summary['badges'] = [{'id': i, 'label': label} for i, label, earned in BADGES if earned(summary)]
    summary['recent'] = [
        {'title': s.challenge.title, 'event': s.challenge.event.slug, 'solved_at': s.solved_at}
        for s in solves.select_related('challenge__event').order_by('-solved_at')[:5]
    ]
    return Response(summary)


@api_view(['GET'])
@permission_classes([IsAdminUser])
def event_alerts(request, slug):
    event = _get_event(request, slug)
    alerts = CheatAlert.objects.filter(challenge__event=event).select_related('challenge', 'team', 'other_team')
    unsolved = (event.challenges.filter(is_published=True, solves__isnull=True)
                .annotate(attempts=Count('submissions')).order_by('-attempts'))
    return Response({
        'alerts': [{
            'kind': a.kind, 'challenge': a.challenge.title, 'team': a.team.name,
            'other_team': a.other_team.name, 'at': a.created_at,
        } for a in alerts[:200]],
        'unsolved': [{'id': c.id, 'title': c.title, 'attempts': c.attempts} for c in unsolved[:100]],
    })
